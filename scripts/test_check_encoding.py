"""Tests for check_encoding.py, and the check itself over the repo.

    python3 -m unittest discover -s scripts
"""

import io
import sys
import tempfile
import unittest
from contextlib import redirect_stderr
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import check_encoding as C  # noqa: E402


class ViolationsTest(unittest.TestCase):
    def flagged(self, line):
        return C.violations(line) == [1]

    def test_text_mode_open_without_encoding(self):
        self.assertTrue(self.flagged("open(p)"))
        self.assertTrue(self.flagged('open(p, "w")'))
        self.assertTrue(self.flagged('open(p, mode="a", newline="\\n")'))
        self.assertTrue(self.flagged("open(p, mode)"))

    def test_open_with_encoding_or_binary(self):
        self.assertFalse(self.flagged('open(p, encoding="utf-8")'))
        self.assertFalse(self.flagged('open(p, "w", encoding="locale")'))
        self.assertFalse(self.flagged('open(p, "rb")'))
        self.assertFalse(self.flagged('open(p, mode="wb")'))
        self.assertFalse(self.flagged('open(p, "r", -1, "utf-8")'))
        self.assertFalse(self.flagged("open(p, **kw)"))

    def test_path_text_methods(self):
        self.assertTrue(self.flagged("p.read_text()"))
        self.assertTrue(self.flagged("p.write_text(s)"))
        self.assertFalse(self.flagged('p.read_text(encoding="utf-8")'))
        self.assertFalse(self.flagged('p.read_text("utf-8")'))
        self.assertFalse(self.flagged('p.write_text(s, "utf-8")'))

    def test_subprocess_text_mode(self):
        self.assertTrue(self.flagged("subprocess.run(cmd, capture_output=True, text=True)"))
        self.assertTrue(self.flagged("subprocess.check_output(cmd, universal_newlines=True)"))
        self.assertTrue(self.flagged("Popen(cmd, stdout=PIPE, text=flag)"))
        self.assertFalse(self.flagged('subprocess.run(cmd, text=True, encoding="utf-8")'))
        self.assertFalse(self.flagged("subprocess.run(cmd, capture_output=True)"))
        self.assertFalse(self.flagged("subprocess.run(cmd, text=False)"))

    def test_other_calls_are_ignored(self):
        self.assertFalse(self.flagged("tarfile.open(fileobj=f)"))
        self.assertFalse(self.flagged("urllib.request.urlopen(req)"))
        self.assertFalse(self.flagged("p.read_bytes()"))


class MainTest(unittest.TestCase):
    def test_reports_and_fails(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            (root / "pkg").mkdir()
            (root / "pkg" / "bad.py").write_text("x = 1\nopen('f')\n", encoding="utf-8")
            (root / ".venv").mkdir()
            (root / ".venv" / "lib.py").write_text("open('f')\n", encoding="utf-8")
            err = io.StringIO()
            with redirect_stderr(err):
                code = C.main(["check_encoding.py", d])
        self.assertEqual(code, 1)
        self.assertIn("pkg/bad.py:2", err.getvalue())
        self.assertNotIn(".venv", err.getvalue())

    def test_the_repo_is_clean(self):
        err = io.StringIO()
        with redirect_stderr(err):
            code = C.main(["check_encoding.py"])
        self.assertEqual(code, 0, err.getvalue())


if __name__ == "__main__":
    unittest.main()
