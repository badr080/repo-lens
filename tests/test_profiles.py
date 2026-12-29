import contextlib
import io
import tempfile
import unittest
from pathlib import Path

from repo_lens import inspect, main, markdown


class ProfileTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)

    def write(self, name):
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("test", encoding="utf-8")

    def test_community_profile(self):
        for name in ("CONTRIBUTING.md", "docs/CODE_OF_CONDUCT.md",
                     ".github/SECURITY.md", ".github/ISSUE_TEMPLATE/bug.md",
                     ".github/PULL_REQUEST_TEMPLATE.md"):
            self.write(name)
        checks = inspect(self.root, profile="community")["checks"]
        for name in ("contributing", "code_of_conduct", "security_policy",
                     "issue_templates", "pull_request_template"):
            self.assertTrue(checks[name])
        self.assertNotIn("contributing", inspect(self.root)["checks"])

    def test_extra_ci_and_tests(self):
        self.write(".circleci/config.yml")
        self.write("src/app.test.ts")
        checks = inspect(self.root)["checks"]
        self.assertTrue(checks["ci"])
        self.assertTrue(checks["tests"])

    def test_exclude_directory(self):
        self.write("vendor/data.txt")
        self.write("keep/data.txt")
        self.assertEqual(inspect(self.root, exclude=("vendor",))["file_count"], 1)
        with self.assertRaises(ValueError):
            inspect(self.root, exclude=("../bad",))

    def test_markdown_report(self):
        self.write("with|pipe.txt")
        output = markdown(inspect(self.root, limit=1, profile="community"))
        self.assertIn("- [ ] contributing", output)
        self.assertIn("with&#124;pipe.txt", output)
        buffer = io.StringIO()
        with contextlib.redirect_stdout(buffer):
            result = main([str(self.root), "--markdown", "--profile", "community"])
        self.assertEqual(result, 0)
        self.assertIn("Repository hygiene report", buffer.getvalue())

    def test_markdown_and_json_mutually_exclusive(self):
        with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit) as exc:
            main([str(self.root), "--json", "--markdown"])
        self.assertEqual(exc.exception.code, 2)


if __name__ == "__main__":
    unittest.main()
