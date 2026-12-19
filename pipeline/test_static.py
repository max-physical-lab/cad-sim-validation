"""uv run --no-project python pipeline/test_static.py (needs khana and make)."""
import hashlib
import json
from pathlib import Path
from subprocess import run
from tempfile import TemporaryDirectory
import unittest

LAB = Path(__file__).resolve().parents[1] / 'lab'


class StaticWorkflow(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory(prefix='static device ')
        self.addCleanup(tmp.cleanup)
        self.device = Path(tmp.name)

    def test_stop_before_physics(self):
        (self.device / 'Makefile').write_text(
            '.PHONY: cad kinematics model verify\n'
            'cad kinematics:\n\t@echo $@ >> stages\n'
            'model verify:\n\t@exit 1\n'
        )
        for action, expected in [('cad', ['cad']), ('kinematics', ['cad', 'kinematics'])]:
            run([LAB, action, self.device], check=True)
            log = self.device / 'stages'
            self.assertEqual(log.read_text().splitlines(), expected)
            log.unlink()
        (self.device / 'Makefile').write_text('cad:\n\t@exit 1\nkinematics:\n\ttouch ran\n')
        self.assertNotEqual(run([LAB, 'kinematics', self.device], capture_output=True).returncode, 0)
        self.assertFalse((self.device / 'ran').exists())

    def test_placed_occurrences(self):
        fixture = self.device / 'fixture.py'
        fixture.write_text("""
from build123d import Box, Compound, Pos, Rot, export_step
from pathlib import Path
a = Pos(3,0,0) * Box(2,4,6)
b = Pos(-3,0,0) * Box(2,4,6)
pair = Pos(10,5,0) * Rot(Z=90) * Compound(children=[a,b], label='pair')
export_step(Compound(children=[pair, Box(1,1,1)]), Path(__file__).with_name('input.step'))
""")
        run(['khana', 'run', fixture], check=True)
        source = self.device / 'input.step'
        def inspect(*args):
            data = json.loads(run([LAB, 'inspect', source.name, *args], cwd=self.device,
                                  capture_output=True, check=True).stdout)
            self.assertEqual(data['sha256'], hashlib.sha256(source.read_bytes()).hexdigest())
            return {row['path']: row for row in data['occurrences']}
        self.assertEqual(set(inspect()), {'/', '/0', '/1'})
        rows = inspect('2')
        self.assertEqual(rows['/']['solids'], 3)
        for key, expected in [('/0/0', [10,8,0]), ('/0/1', [10,2,0])]:
            for actual, target in zip(rows[key]['center_mm'], expected, strict=True):
                self.assertAlmostEqual(actual, target, places=5)


if __name__ == '__main__':
    unittest.main()
