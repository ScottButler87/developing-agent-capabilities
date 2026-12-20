#!/usr/bin/env python3
"""Black-box tests for check-frontmatter.py.

Runs the real script as a subprocess against small synthetic SKILL.md
files and asserts on exit code and output.

Run with: python3 -m unittest test_check_frontmatter -v
"""
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).parent / "check-frontmatter.py"

VALID = "---\nname: ok\ndescription: Does a thing -- with a dash\n---\nbody\n"


def run(*args, cwd=None, env=None):
    # The script prints UTF-8 whatever the platform's default encoding.
    env = {**(os.environ if env is None else env), "PYTHONIOENCODING": "utf-8"}
    return subprocess.run(
        [sys.executable, str(SCRIPT), *[str(a) for a in args]],
        cwd=cwd, capture_output=True, text=True, encoding="utf-8", env=env,
    )


def _can_symlink() -> bool:
    """False on Windows without Developer Mode or admin rights (WinError 1314)."""
    with tempfile.TemporaryDirectory() as d:
        try:
            (Path(d) / "link").symlink_to(d, target_is_directory=True)
        except OSError:
            return False
    return True


needs_symlinks = unittest.skipUnless(_can_symlink(), "this platform or user can't create symlinks")


class CheckFrontmatterTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def skill(self, name, content, binary=False):
        d = self.root / "skills" / name
        d.mkdir(parents=True)
        p = d / "SKILL.md"
        if binary:
            p.write_bytes(content)
        else:
            p.write_text(content, encoding="utf-8", newline="")
        return p

    def assert_passes(self, content, **kw):
        p = self.skill("s", content, **kw)
        r = run(p)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)

    def assert_fails(self, content, message, **kw):
        p = self.skill("s", content, **kw)
        r = run(p)
        self.assertEqual(r.returncode, 1, r.stdout + r.stderr)
        self.assertIn(message, r.stdout)

    # Valid forms Claude Code accepts must pass.
    def test_valid(self):
        self.assert_passes(VALID)

    def test_crlf(self):
        self.assert_passes(VALID.replace("\n", "\r\n"))

    def test_trailing_spaces_on_delimiters(self):
        self.assert_passes("--- \nname: ok\ndescription: d\n---\t\nbody\n")

    def test_no_body_no_final_newline(self):
        self.assert_passes("---\nname: ok\ndescription: d\n---")

    def test_quoted_colon(self):
        self.assert_passes('---\nname: ok\ndescription: "Does a thing: quoted"\n---\n')

    # Invalid forms must fail with a specific message.
    def test_closing_with_extra_dash_is_unclosed(self):
        self.assert_fails("---\nname: x\ndescription: d\n----\n", "isn't closed")

    def test_truly_empty_frontmatter(self):
        self.assert_fails("---\n---\nbody\n", "empty or not a mapping")

    def test_empty_frontmatter_with_rule_in_body(self):
        self.assert_fails("---\n---\n# T\n\nbody\n\n---\n\nmore\n", "empty or not a mapping")

    def test_rule_in_body_is_fine(self):
        self.assert_passes(VALID + "\n---\n\nmore\n")

    def test_merge_keys_allowed(self):
        self.assert_passes("---\nname: ok\ndescription: d\nbase: &b {a: 1}\nmetadata:\n  <<: *b\n  k: 2\n---\n")

    def test_unhashable_key_reported_not_crashed(self):
        p = self.skill("s", "---\nname: x\ndescription: d\n? [1, 2]\n: v\n---\n")
        self.skill("t", VALID)
        r = run(self.root)
        self.assertEqual(r.returncode, 1, r.stdout + r.stderr)
        self.assertIn("not valid YAML", r.stdout)
        self.assertNotIn("Traceback", r.stderr)
        self.assertIn("1/2", r.stdout)

    def test_empty_description(self):
        self.assert_fails("---\nname: x\ndescription: \"\"\n---\n", "'description' is empty")

    def test_whitespace_only_description(self):
        self.assert_fails("---\nname: x\ndescription: \"   \"\n---\n", "'description' is empty")

    def test_empty_name(self):
        self.assert_fails("---\nname: \"\"\ndescription: d\n---\n", "'name' is empty")

    def test_duplicate_key_beside_merge_key(self):
        self.assert_fails("---\nname: x\ndescription: d\nbase: &b {a: 1}\nmetadata:\n  <<: *b\n  k: 2\n  k: 3\n---\n", "duplicate key 'k'")

    def test_duplicate_key(self):
        self.assert_fails("---\nname: x\ndescription: one\ndescription: two\n---\n", "duplicate key")

    def test_list_description(self):
        self.assert_fails("---\nname: x\ndescription:\n  - a\n  - b\n---\n", "'description' must be a plain string")

    def test_missing_description(self):
        self.assert_fails("---\nname: x\n---\n", "missing 'description'")

    def test_unquoted_colon_space(self):
        self.assert_fails("---\nname: x\ndescription: Does a thing: oops\n---\n", "not valid YAML")

    def test_unclosed_quote(self):
        self.assert_fails('---\nname: x\ndescription: "unclosed\n---\n', "not valid YAML")

    def test_triple_dash_inside_value(self):
        self.assert_fails("---\nname: x\ndescription: Before---after\n---\n", "'---' inside the frontmatter")

    def test_no_frontmatter(self):
        self.assert_fails("# Just a heading\n", "no frontmatter (")

    def test_scalar_frontmatter(self):
        self.assert_fails("---\njust a string\n---\n", "not a mapping")

    def test_empty_frontmatter(self):
        self.assert_fails("---\n\n---\n", "not a mapping")

    def test_bom(self):
        self.assert_fails(b"\xef\xbb\xbf" + VALID.encode(), "byte-order mark", binary=True)

    def test_not_utf8(self):
        self.assert_fails(b"---\nname: x\ndescription: caf\xe9\n---\n", "can't read as UTF-8", binary=True)

    # Directory mode and loud failure on an empty or missing target.
    def test_directory_reports_each_bad_file(self):
        self.skill("good", VALID)
        self.skill("bad", "---\nname: x\ndescription: a: b\n---\n")
        r = run(cwd=self.root)
        self.assertEqual(r.returncode, 1, r.stdout + r.stderr)
        self.assertIn("bad", r.stdout)
        self.assertNotIn("FAIL skills/good", r.stdout)
        self.assertIn("1/2", r.stdout)

    @needs_symlinks
    def test_follows_symlinked_skill_directory(self):
        target = self.root / "shared" / "real"
        target.mkdir(parents=True)
        (target / "SKILL.md").write_text("---\nname: x\ndescription: a: b\n---\n", encoding="utf-8")
        plugin = self.root / "plugins" / "p" / "skills"
        plugin.mkdir(parents=True)
        (plugin / "linked").symlink_to(target, target_is_directory=True)
        r = run(self.root / "plugins" / "p")
        self.assertEqual(r.returncode, 1, r.stdout + r.stderr)
        self.assertIn("linked", r.stdout)

    @needs_symlinks
    def test_symlinked_file_checked_once(self):
        good = self.skill("good", VALID)
        other = self.root / "skills" / "alias"
        other.mkdir()
        (other / "SKILL.md").symlink_to(good)
        r = run(self.root)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn("1/1", r.stdout)

    @needs_symlinks
    def test_symlink_cycle_terminates(self):
        self.skill("good", VALID)
        (self.root / "skills" / "good" / "loop").symlink_to(self.root, target_is_directory=True)
        r = run(self.root)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)

    def test_no_skill_files_is_an_error(self):
        r = run(self.root)
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("no SKILL.md files found", r.stderr)

    def test_missing_path_is_an_error(self):
        r = run(self.root / "nope")
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("no such file or directory", r.stderr)

    def test_python_optimize_still_checks(self):
        p = self.skill("s", "---\nname: x\ndescription: a: b\n---\n")
        r = subprocess.run([sys.executable, "-O", str(SCRIPT), str(p)], capture_output=True, text=True,
                           encoding="utf-8", env={**os.environ, "PYTHONIOENCODING": "utf-8"})
        self.assertEqual(r.returncode, 1, r.stdout + r.stderr)


if __name__ == "__main__":
    unittest.main()
