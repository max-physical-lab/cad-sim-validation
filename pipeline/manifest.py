"""Read-only release integrity check. Only the producer can establish input freshness."""
from hashlib import file_digest
import json
from pathlib import Path
import re
import sys


def digest(path):
    with path.open('rb') as f:
        return file_digest(f, 'sha256').hexdigest()


def unique(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError('duplicate JSON key')
    return obj


def table(value, field):
    if not isinstance(value, dict) or not value:
        raise ValueError(f'empty or invalid {field}')
    return value


def checked_manifest(path):
    if path.is_symlink() or not path.is_file():
        raise ValueError('missing or invalid manifest')
    doc = table(json.loads(path.read_bytes(), object_pairs_hook=unique), 'manifest')
    if type(doc.get('schema')) is not int or doc['schema'] != 1:
        raise ValueError('unsupported manifest schema')
    if not isinstance(doc.get('summary'), dict) or not isinstance(doc.get('variant'), str):
        raise ValueError('missing final summary or variant')
    root = path.parent.resolve(strict=True)
    seen = set()
    for label, stage in table(doc.get('stages'), 'stages').items():
        table(stage, label)
        if not label or not isinstance(stage.get('key'), str) or not re.fullmatch('[0-9a-f]{64}', stage['key']):
            raise ValueError(f'invalid stage key: {label}')
        for name, expected in table(stage.get('files'), f'{label}.files').items():
            item = root / name
            if (not name or Path(name).is_absolute() or name != Path(name).as_posix()
                    or '..' in Path(name).parts or name in seen or item == path
                    or not isinstance(expected, str)
                    or item.resolve(strict=True) != item or not item.is_file()):
                raise ValueError(f'invalid or duplicate artifact: {name}')
            if digest(item) != expected:
                raise ValueError(f'changed artifact: {name}')
            seen.add(name)
    return doc


def summary(directory):
    path = directory / 'manifest.json'
    if not path.exists() and not path.is_symlink() and (directory / '.lab-build.json').is_file():
        path = directory / '.lab-build.json'
    doc = checked_manifest(path)
    stages = doc['stages']
    print(json.dumps(dict(variant=doc['variant'], artifacts_verified=True,
                          stages=len(stages), files=sum(len(s['files']) for s in stages.values()),
                          reused=sum(s.get('reused') is True for s in stages.values()),
                          summary=doc['summary']), ensure_ascii=False))


if __name__ == '__main__':
    try:
        summary(Path(sys.argv[1]).resolve())
    except (OSError, ValueError, RuntimeError) as exc:
        sys.exit(f'invalid release: {exc}')
