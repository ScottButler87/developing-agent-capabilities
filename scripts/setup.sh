#!/bin/sh
# One-time setup for a clone: enables the pre-commit hook in .githooks/,
# which checks every commit (see the hook for what). Safe to re-run.
set -eu
cd "$(git rev-parse --show-toplevel)"
git config core.hooksPath .githooks
echo "ready: pre-commit checks enabled"
