#!/usr/bin/env python3
"""Fail on any text-mode file access that relies on the platform's default
encoding.

Python opens text files in the locale's encoding unless told otherwise:
UTF-8 on Linux and macOS, cp1252 on most Windows installs. Skill files
and their frontmatter can carry characters that cp1252 can't hold (or
decodes differently), so a script that works on one machine produces
mojibake or crashes on another, and the tests only show it on Windows. Every open() in text mode, every
Path.read_text()/write_text(), and every subprocess call that decodes
the child's output (text=True or universal_newlines=True) must therefore
name its encoding. Pass encoding="utf-8", or encoding="locale" where the
locale's encoding is really what's wanted. For a subprocess, also make
sure the child writes that encoding: a JVM, for one, writes its own
stdout in the console's code page unless started with
-Dstdout.encoding=UTF-8 -Dstderr.encoding=UTF-8.

    python3 scripts/check_encoding.py [ROOT]

Checks every .py file under ROOT (default: the repo root), skipping hidden
directories and __pycache__. Exits 1 and lists the calls if any lack an
encoding. Run by the pre-commit hook (.githooks/pre-commit) on the staged
snapshot.
"""

import ast
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TEXT_METHODS = {"read_text", "write_text"}
# subprocess functions that take text=/universal_newlines= and then decode
# the child's output in the locale's encoding unless given encoding=.
SUBPROCESS_CALLS = {"run", "Popen", "check_output", "check_call", "call"}
TEXT_FLAGS = {"text", "universal_newlines"}


def _keyword(call: ast.Call, name: str):
    return next((k.value for k in call.keywords if k.arg == name), None)


def _needs_encoding(call: ast.Call) -> bool:
    if any(k.arg == "encoding" or k.arg is None for k in call.keywords):
        return False  # named, or possibly passed through **kwargs
    func = call.func
    name = func.attr if isinstance(func, ast.Attribute) else func.id if isinstance(func, ast.Name) else None
    if name in SUBPROCESS_CALLS:
        flag = next((k.value for k in call.keywords if k.arg in TEXT_FLAGS), None)
        return flag is not None and not (isinstance(flag, ast.Constant) and not flag.value)
    if isinstance(func, ast.Attribute) and func.attr in TEXT_METHODS:
        # Path.read_text(encoding, errors) / write_text(data, encoding, ...)
        positional_encoding = 0 if func.attr == "read_text" else 1
        return len(call.args) <= positional_encoding
    if isinstance(func, ast.Name) and func.id == "open":
        if len(call.args) > 3 or any(isinstance(a, ast.Starred) for a in call.args):
            return False  # encoding passed positionally, or can't tell
        mode = call.args[1] if len(call.args) > 1 else _keyword(call, "mode")
        if isinstance(mode, ast.Constant) and isinstance(mode.value, str):
            return "b" not in mode.value
        return True  # no mode (text) or a computed one: be explicit anyway
    return False


def violations(source: str, filename: str = "<string>") -> list[int]:
    """Line numbers of calls in source that rely on the default encoding."""
    tree = ast.parse(source, filename)
    return sorted(n.lineno for n in ast.walk(tree)
                  if isinstance(n, ast.Call) and _needs_encoding(n))


def python_files(root: Path):
    for path in sorted(root.rglob("*.py")):
        rel = path.relative_to(root).parts
        if not any(p.startswith(".") or p == "__pycache__" for p in rel[:-1]):
            yield path


def main(argv: list[str]) -> int:
    root = Path(argv[1]) if len(argv) > 1 else ROOT
    found = []
    for path in python_files(root):
        source = path.read_text(encoding="utf-8")
        found += [f"{path.relative_to(root).as_posix()}:{line}" for line in violations(source, str(path))]
    for where in found:
        print(f"{where}: text-mode file or subprocess I/O without encoding=", file=sys.stderr)
    if found:
        print('Pass encoding="utf-8" (or encoding="locale" if the locale\'s encoding is meant): '
              "the default is cp1252 on Windows.", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
