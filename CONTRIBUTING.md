# Contributing

Skill-authoring, placement, and licensing conventions here apply to any
domain repo built on this system — another repo's CONTRIBUTING.md can
point here for these rather than repeating them, and only needs to state
what's specific to its own domain.

Collaborators with push access commit directly instead of opening a PR;
see [AGENTS.md](AGENTS.md).

This particular repo is itself single-subdomain — see
[structuring-domain-repos](skills/structuring-domain-repos/SKILL.md) for
what that means.

## Adding or changing a skill

1. Decide whether this is a new skill or belongs in an existing one — see
   [placing-new-skills](skills/placing-new-skills/SKILL.md), specifically
   "New skill or extend an existing one?".
2. Create `skills/<name>/SKILL.md`. Don't guess the frontmatter fields or
   naming/trigger conventions — [authoring-domain-skills](skills/authoring-domain-skills/SKILL.md)
   is the source of truth for both.
3. Adding a supporting file (`scripts/`, `references/`) that isn't
   obviously `.md`? See [licensing-new-files](skills/licensing-new-files/SKILL.md)
   for how it should be categorized in `REUSE.toml`.
4. PR title: `Add skill: <name>` (or `Update skill: <name>` for changes).

## Before opening a PR

Run `scripts/setup.sh` once per clone (from Git Bash on Windows): it
enables the pre-commit hook in `.githooks/`, which refuses Python that
opens a text file, or decodes a subprocess's output, without naming its
encoding (`scripts/check_encoding.py`; CI runs it too). The default is
UTF-8 on Linux and macOS but cp1252 on Windows, so the mistake is
invisible where it is usually made.

- `claude plugin validate .`
- `python3 skills/authoring-domain-skills/scripts/check-frontmatter.py`
  (needs PyYAML; see
  [authoring-domain-skills](skills/authoring-domain-skills/SKILL.md)'s
  "Keep frontmatter strictly valid YAML")
- `reuse lint`
- Audit the content per [authoring-domain-skills](skills/authoring-domain-skills/SKILL.md)'s
  "Audit before shipping" — the checks above cover structure and
  licensing, not whether the skill's claims are actually true.

## Licensing your contribution

By submitting a PR, your contribution is licensed under the terms declared
in `REUSE.toml` for whichever files you touch (full texts in `LICENSES/`).
No separate agreement.

## Response time

Presently maintained by one person alongside other work — no committed
review turnaround. Slower than a funded project, but every PR gets read.
