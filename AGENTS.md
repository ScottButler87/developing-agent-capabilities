# AGENTS.md

Instructions for any agent changing this repo. This repo's skills are the
conventions for writing, placing, auditing and licensing skills in any
domain repo, so a change here changes the rules other repos follow.

## Adding or changing a skill

Follow [CONTRIBUTING.md](CONTRIBUTING.md), which points to
[placing-new-skills](skills/placing-new-skills/SKILL.md) (where it goes),
[authoring-domain-skills](skills/authoring-domain-skills/SKILL.md) (how to
write it, and "Audit before shipping") and
[licensing-new-files](skills/licensing-new-files/SKILL.md) (new files that
aren't Markdown). Audits also use
[auditing-domain-skills](skills/auditing-domain-skills/SKILL.md), the
catalogue of what to look for.

## Checks

The full set [.github/workflows/ci.yml](.github/workflows/ci.yml) runs on
every push, from the repo root. They need PyYAML and `reuse`
(`pip install pyyaml "reuse[charset-normalizer]"`; plain `reuse` crashes on
Windows) and the Claude Code CLI:

```
claude plugin validate .
reuse lint
python3 -m unittest discover -s skills/authoring-domain-skills/scripts -p test_check_frontmatter.py
python3 skills/authoring-domain-skills/scripts/check-frontmatter.py
python3 -m unittest discover -s scripts
python3 scripts/check_encoding.py
python3 -m unittest discover -s skills/licensing-new-files/scripts -p test_license_scripts.py
python3 skills/licensing-new-files/scripts/audit-skill-licensing.py
```

On Windows, use `python` (or `py -3`) for `python3`. If `claude` isn't on
PATH, it's at `%USERPROFILE%\.local\bin\claude.exe`.

## Committing

**Collaborators with push access** commit straight to `master`, after:

1. `git pull --ff-only`; more than one person pushes here.
2. Running the checks. `scripts/setup.sh` (once per clone, before the
   first commit, from Git Bash on Windows) enables the pre-commit
   encoding check; never bypass it with `--no-verify`.
3. For substantive changes, an independent audit: a fresh agent with
   none of the authoring conversation, pointed at the diff and the
   conventions above, reviewing cold. Resolve what it finds before
   committing. A mechanical rename or typo fix doesn't need one.
4. Committing under the git identity of the person you're working for
   (ask them if none is configured), then pushing. If the push is
   rejected, pull, re-run the checks and push again; never force-push.

**Everyone else** opens a pull request, as CONTRIBUTING.md describes.
