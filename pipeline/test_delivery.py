"""uv run --no-project --python 3.13 python pipeline/test_delivery.py"""
from hashlib import sha256
import json
from pathlib import Path
from subprocess import run
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import incremental
from manifest import checked_manifest, digest

LAB = Path(__file__).resolve().parents[1] / 'lab'


class Delivery(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory(prefix='lab example ')
        self.addCleanup(tmp.cleanup)
        self.project = Path(tmp.name) / 'arm'
        self.project.mkdir()
        self.stamp = self.project / incremental.STAMP
        self.doc = {'schema': 1, 'variant': 'arm', 'summary': {}, 'stages': {'generation': {
            'key': 'a' * 64, 'files': {'assembly.step': sha256(b'demo').hexdigest()}}}}
        self.product = self.project / 'assembly.step'
        self.product.write_bytes(b'demo')
        self.stamp.write_text(json.dumps(self.doc))

    def test_delivery_is_opt_in(self):
        (self.project / 'Makefile').write_text('deliver:\n\t@echo delivered\n')
        cmd = run([LAB, 'deliver', self.project], check=True, capture_output=True)
        self.assertIn(b'delivered', cmd.stdout)
        bad = run([LAB, 'build', self.project, '--incremental'], capture_output=True)
        self.assertEqual(bad.returncode, 2)

    def test_summary_verifies_and_fails_closed(self):
        self.stamp = self.stamp.rename(self.project / 'manifest.json')
        cmd = [LAB, 'summary', self.project]
        data = json.loads(run(cmd, check=True, capture_output=True).stdout)
        self.assertTrue(data['artifacts_verified'])
        self.assertEqual(data['files'], 1)
        self.product.write_bytes(b'old')
        self.assertNotEqual(run(cmd, capture_output=True).returncode, 0)

    def test_reject_incomplete_duplicate_or_escaping(self):
        outside = self.project.parent / 'outside'
        outside.write_bytes(b'demo')
        (self.project / 'link').symlink_to(outside)
        content = self.stamp.read_text()
        pending = self.doc.copy()
        del pending['summary']
        for invalid in [json.dumps(pending), '{}', 'null', '{"schema":1,"stages":{}}', '{"schema":1,"schema":1}',
                        content.replace('assembly.step', '../outside'),
                        content.replace('assembly.step', 'link'),
                        content.replace('assembly.step', str(outside)),
                        content.replace('assembly.step', 'missing')]:
            with self.subTest(doc=invalid):
                self.stamp.write_text(invalid)
                with self.assertRaises((OSError, ValueError)):
                    checked_manifest(self.stamp)

    def test_missing_and_stale_items_force_regeneration(self):
        self.assertFalse(incremental.reusable(self.stamp, 'a'*64))
        files = self.doc['stages']['generation']['files']
        for rel in incremental.generated('arm'):
            dest = self.project / rel
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes(b'demo')
            files[rel] = digest(dest)
        self.stamp.write_text(json.dumps(self.doc))
        self.assertTrue(incremental.reusable(self.stamp, 'a'*64))
        self.assertFalse(incremental.reusable(self.stamp, 'b'*64))
        (self.project / 'assets/model.glb').unlink()
        self.assertFalse(incremental.reusable(self.stamp, 'a'*64))

    def test_dirty_source_and_lock_invalidate(self):
        src = self.project / 'spec.py'
        src.write_text('size=1')
        root = self.project.parent
        (root / 'pipeline').mkdir()
        for path in ('lab', 'pyproject.toml', 'uv.lock', 'pipeline/hwparts'):
            (root / path).write_text('original')
        with patch.object(incremental, 'ROOT', root):
            def key():
                return incremental.inputs(self.project)
            initial = key()
            src.write_text('size=2')
            self.assertNotEqual(key(), initial)
            src.write_text('size=1')
            self.assertEqual(key(), initial)
            (root / 'uv.lock').write_text('changed')
            self.assertNotEqual(key(), initial)


if __name__ == '__main__':
    unittest.main()
