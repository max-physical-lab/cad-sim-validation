"""Opt-in local reuse of generated files. Both example verification suites always run."""
import fcntl
from hashlib import sha256
import json
import os
import py_compile
from pathlib import Path
from shutil import which
from subprocess import run
import sys
import time

from manifest import checked_manifest, digest

ROOT = Path(__file__).resolve().parents[1]
STAMP = '.lab-build.json'


def generated(name):
    # A new output must be explicitly admitted, including those normally gitignored.
    bearing, *extra = {
        'arm': ('vendor', 'meshes/link.stl', 'arm.xml'),
        'stewart': ('components', 'hwc.json', 'actuators.json', 'view.xml', 'physics.xml'),
    }[name]
    return {'assembly.step', *extra,
            *(f'{bearing}/bearing.{ext}' for ext in ('step', 'stl', 'json')),
            *(f'assets/{file}' for file in ('robot.json', 'catalog.json', 'model.glb', 'provenance.json'))}


def inputs(project):
    # hwparts' pinned git archive and the simulation lock are already content IDs.
    files = [ROOT / rel for rel in ('lab', 'pyproject.toml', 'uv.lock', 'pipeline/hwparts')]
    files.extend((ROOT / 'pipeline').glob('*.py'))
    outputs = generated(project.name)
    for parent, dirs, names in os.walk(project):
        dirs[:] = [d for d in dirs if d not in ('node_modules', '__pycache__', 'outputs')]
        for name in names:
            path = Path(parent) / name
            if name not in (STAMP, '.DS_Store') and str(path.relative_to(project)) not in outputs:
                files.append(path)
    tools = [Path(which(n)) for n in ('uv', 'make', 'khana')]
    # khana is a separate uv tool, outside this repo's lockfile.
    with tools[-1].open('rb') as script:
        interpreter = Path(script.readline().decode().strip().removeprefix('#!'))
    env = interpreter.parent.parent
    metadata = list(env.glob('lib/python*/site-packages/*.dist-info/RECORD'))
    if not metadata or not (env / 'uv-receipt.toml').is_file():
        raise ValueError('incremental build requires the uv tool installation of khana')
    files.extend([*tools, interpreter, env / 'uv-receipt.toml', *metadata])
    state = dict(files={str(p): digest(p) for p in files}, python=sys.version,
                 env={k: v for k, v in os.environ.items()
                      if k.startswith(('KHANA_', 'HW_', 'UV_PYTHON')) or k in
                      ('ASSETS', 'PATH', 'MAKEFLAGS', 'PYTHONPATH', 'UV_PROJECT_ENVIRONMENT')})
    return sha256(json.dumps(state, sort_keys=True).encode()).hexdigest()


def reusable(stamp, key):
    try:
        doc = checked_manifest(stamp)
        stage = doc['stages']['generation']
        if (doc['variant'] == stamp.parent.name and stage['key'] == key
                and set(stage['files']) == generated(stamp.parent.name)):
            return stage['files']
    except (OSError, ValueError, KeyError, RuntimeError):
        pass


def build(project):
    start = time.monotonic()
    stamp = project / STAMP
    key = inputs(project)
    previous = reusable(stamp, key)
    hit = previous is not None
    stamp.unlink(missing_ok=True)
    # Never reuse timestamp-based bytecode across same-size edits in the same second.
    for src in project.glob('*.py'):
        py_compile.compile(str(src), doraise=True, invalidation_mode=py_compile.PycInvalidationMode.CHECKED_HASH)
    if hit:
        run(['uv', 'run', '--project', ROOT, 'hwc', 'check', project], check=True)
        run(['make', '-C', project, f'ROOT={ROOT}', 'verify'], check=True)
    else:
        run([ROOT / 'lab', 'build', project.name], check=True)
    if inputs(project) != key:
        raise RuntimeError('inputs changed during build, retry')
    files = {n: digest(project / n) for n in sorted(generated(project.name))}
    if hit and previous != files:
        raise RuntimeError('generated files changed during verification, rebuild')
    stage = dict(files=files, key=key, reused=hit, seconds=round(time.monotonic() - start, 3))
    record = dict(schema=1, variant=project.name, stages=dict(generation=stage),
                  summary={'hwc_check': 'passed', 'verify': 'passed'})
    tmp = project / 'outputs' / STAMP
    tmp.write_text(json.dumps(record, indent=2) + '\n')
    tmp.replace(stamp)
    print(f"{project.name}: generation {'reused' if hit else 'rebuilt'}, "
          f"{len(files)} files, hwc check and verify passed")


if __name__ == '__main__':
    if not __debug__ or os.environ.get('PYTHONOPTIMIZE'):
        sys.exit('validation requires Python assertions')
    project = ROOT / sys.argv[1]
    (project / 'outputs').mkdir(exist_ok=True)
    with (project / 'outputs' / 'build.lock').open('a') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        build(project)
