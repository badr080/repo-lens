import contextlib
import io
import json
from pathlib import Path
import tempfile
import unittest
from repo_lens import inspect, main


class RepoLensTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)

    def write(self, name, data=b'hello'):
        file = self.root / name
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_bytes(data)

    def test_empty(self):
        report = inspect(self.root)
        self.assertEqual(report['file_count'], 0)
        self.assertFalse(any(report['checks'].values()))

    def test_all_hygiene_checks(self):
        for name in ['README.md', 'LICENSE', '.gitignore', 'tests/test_app.py', '.github/workflows/check.yml']:
            self.write(name)
        self.assertTrue(all(inspect(self.root)['checks'].values()))

    def test_large_files_and_excluded_dirs(self):
        self.write('big.bin', b'x' * 12)
        self.write('small.txt', b'123')
        self.write('.git/ignored', b'x' * 100)
        self.write('node_modules/pkg/data', b'x' * 100)
        report = inspect(self.root, 12)
        self.assertEqual(report['large_files'], [{'path': 'big.bin', 'bytes': 12}])
        self.assertEqual(report['total_bytes'], 15)

    def test_symlink_skipped(self):
        self.write('real.txt')
        try:
            (self.root / 'alias.txt').symlink_to(self.root / 'real.txt')
        except OSError:
            self.skipTest('Symlinks unavailable')
        self.assertEqual(inspect(self.root)['file_count'], 1)

    def test_json_and_strict_exit(self):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            result = main([str(self.root), '--json', '--strict'])
        self.assertEqual(result, 1)
        self.assertEqual(json.loads(out.getvalue())['file_count'], 0)

    def test_invalid_inputs(self):
        with self.assertRaises(ValueError):
            inspect(self.root / 'missing')
        with self.assertRaises(ValueError):
            inspect(self.root, 0)


if __name__ == '__main__':
    unittest.main()
