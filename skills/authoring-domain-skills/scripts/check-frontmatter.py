#!/usr/bin/env python3
"""Check that every SKILL.md's frontmatter is strictly valid YAML.

`claude plugin validate` isn't enough for this: which SKILL.md files it
reads depends on the repo layout and the CLI version, and Claude Code
itself tolerates YAML that stricter parsers reject (e.g. an unquoted
": " inside a description). See authoring-domain-skills' "Keep
frontmatter strictly valid YAML".

Usage:
    check-frontmatter.py [PATH ...]

Each PATH is a SKILL.md file or a directory searched recursively for
SKILL.md files (symlinked directories aren't followed; in-repo targets
are checked at their real path). Defaults to the current directory.
Exits 1 if any file fails or if no SKILL.md is found, 0 otherwise.

Requires PyYAML (`pip install pyyaml`).
"""
import os
import re
import sys
from pathlib import Path

try:
    import yaml
except ImportError:
    sys.exit("check-frontmatter.py needs PyYAML: pip install pyyaml")

# Same delimiter tolerance as Claude Code: trailing spaces/tabs on the
# --- lines, and no newline required after the closing one. CRLF is
# already normalised by read_text().
FRONTMATTER_RE = re.compile(r"\A---[ \t]*\n(.*?)\n---[ \t]*(?:\n|\Z)", re.DOTALL)


def find_skill_files(paths):
    for path in paths:
        if path.is_file():
            yield path
            continue
        for root, dirs, files in os.walk(path):
            dirs[:] = [d for d in dirs if d != ".git"]
            if "SKILL.md" in files:
                yield Path(root) / "SKILL.md"


def check(path):
    """Return an error message for one file, or None if it's valid."""
    try:
        text = path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as e:
        return f"can't read as UTF-8: {e}"
    if text.startswith("﻿"):
        return "starts with a UTF-8 byte-order mark; remove it (some Claude Code versions then miss the frontmatter)"
    m = FRONTMATTER_RE.match(text)
    if not m:
        return "no frontmatter block (expected the file to start with a --- line and close with another)"
    block = m.group(1)
    if "---" in block:
        return "contains '---' inside the frontmatter; Claude Code ends the frontmatter at the first '---', truncating it"
    try:
        data = yaml.safe_load(block)
    except yaml.YAMLError as e:
        return "not valid YAML: " + " ".join(str(e).split())
    if not isinstance(data, dict):
        return "frontmatter is not a mapping of keys to values"
    return None


def main(argv):
    paths = [Path(a) for a in argv] or [Path(".")]
    missing = [p for p in paths if not p.exists()]
    if missing:
        sys.exit(f"no such file or directory: {', '.join(map(str, missing))}")
    files = sorted(set(find_skill_files(paths)))
    if not files:
        sys.exit("no SKILL.md files found")
    failed = 0
    for f in files:
        error = check(f)
        if error:
            print(f"FAIL {f}: {error}")
            failed += 1
    print(f"{len(files) - failed}/{len(files)} SKILL.md files have valid frontmatter")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
