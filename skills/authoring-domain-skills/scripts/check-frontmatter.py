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
SKILL.md files, following symlinks (each real file is checked once).
Defaults to the current directory. Exits 1 if any file fails or if no
SKILL.md is found, 0 otherwise.

Beyond strict YAML, it rejects duplicate keys (which some parsers keep
silently) and requires non-empty `name` and `description` plain
strings. That last rule comes from the Agent Skills spec
(https://agentskills.io/specification), not from Claude Code, which
defaults a missing name to the directory name.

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
OPENING_RE = re.compile(r"\A---[ \t]*\n")
FRONTMATTER_RE = re.compile(r"\A---[ \t]*\n(?:(.*?)\n)??---[ \t]*(?:\n|\Z)", re.DOTALL)


class UniqueKeyLoader(yaml.SafeLoader):
    """SafeLoader that rejects a key repeated within one mapping."""

    def construct_mapping(self, node, deep=False):
        seen = set()
        for key_node, _ in node.value:
            if key_node.tag == "tag:yaml.org,2002:merge":
                continue  # merge-key nodes have no constructor; super() resolves them
            key = self.construct_object(key_node, deep=deep)
            try:
                hash(key)
            except TypeError:
                continue  # let SafeLoader report the unhashable key
            if key in seen:
                raise yaml.constructor.ConstructorError(
                    None, None, f"duplicate key {key!r}", key_node.start_mark)
            seen.add(key)
        return super().construct_mapping(node, deep=deep)


def find_skill_files(paths):
    """Yield SKILL.md files under paths, following symlinks, each real file once."""
    seen_files, seen_dirs = set(), set()
    for path in paths:
        if path.is_file():
            candidates = [path]
        else:
            candidates = []
            for root, dirs, files in os.walk(path, followlinks=True):
                real = os.path.realpath(root)
                if real in seen_dirs:  # symlink cycle or already walked
                    dirs[:] = []
                    continue
                seen_dirs.add(real)
                dirs[:] = [d for d in dirs if d != ".git"]
                if "SKILL.md" in files:
                    candidates.append(Path(root) / "SKILL.md")
        for c in candidates:
            real = os.path.realpath(c)
            if real not in seen_files:
                seen_files.add(real)
                yield c


def check(path):
    """Return an error message for one file, or None if it's valid."""
    try:
        text = path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as e:
        return f"can't read as UTF-8: {e}"
    if text.startswith("﻿"):
        return "starts with a UTF-8 byte-order mark; remove it (some Claude Code versions then miss the frontmatter)"
    if not OPENING_RE.match(text):
        return "no frontmatter (the file must start with a line that is exactly ---)"
    m = FRONTMATTER_RE.match(text)
    if not m:
        return "frontmatter isn't closed by a line that is exactly --- (trailing spaces allowed)"
    block = m.group(1) or ""
    if "---" in block:
        return ("contains '---' inside the frontmatter; Claude Code ends the frontmatter "
                "at the first '---', dropping everything after it")
    try:
        data = yaml.load(block, Loader=UniqueKeyLoader)
    except yaml.YAMLError as e:
        return "not valid YAML (per PyYAML): " + " ".join(str(e).split())
    if not isinstance(data, dict):
        return "frontmatter is empty or not a mapping of keys to values"
    for key in ("name", "description"):
        if key not in data:
            return f"missing {key!r} (required by the Agent Skills spec)"
        if not isinstance(data[key], str):
            return f"{key!r} must be a plain string, got {type(data[key]).__name__}"
        if not data[key].strip():
            return f"{key!r} is empty"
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
