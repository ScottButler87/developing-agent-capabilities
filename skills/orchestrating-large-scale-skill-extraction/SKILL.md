---
name: orchestrating-large-scale-skill-extraction
license: CC-BY-SA-4.0
description: Running a fan-out/fan-in pipeline that turns one large documentation source (a whole doc site or doc-tree section) into many small skills -- clustering pages into skill-sized units before any drafting, batching parallel draft-and-audit agents, and the specific operational gotchas (a validation command's exit code getting masked by a pipe, a recurring frontmatter bug, cross-skill contradictions an audit needs to actively look for) that only surface at this scale. Use when a single source is large enough that one skill per source page would produce dozens of skills, and the boundaries between skills aren't obvious from the source's own table of contents.
---

# Orchestrating large-scale skill extraction

This is about the *process* of turning one large source into many skills,
not about what makes an individual `SKILL.md` good -- see
[authoring-domain-skills](../authoring-domain-skills/SKILL.md) and
[auditing-domain-skills](../auditing-domain-skills/SKILL.md) for that.
This skill is for the layer above: how to partition the source, how to
run dozens of drafting/auditing agents without losing track of any of
them, and the specific failure modes that only show up once the scale
passes "a handful of skills."

This playbook so far reflects one real run of this pipeline (a
docs.ficsit.app extraction, 2026-09) -- treat any example below with a
specific number, tool, or language attached as one illustration of a
general point, not as the general point itself, and generalize before
applying it somewhere the specifics obviously don't fit. A skill run
through this same pipeline against a second, unrelated source is the
kind of change that would be worth folding back in here as a second
data point.

## Cluster before drafting, and do the clustering itself as fan-out/fan-in

Don't map source pages to skills 1:1, and don't decide the skill
boundaries yourself by skimming a table of contents -- a doc site's own
folder structure is not the same thing as where an agent's task actually
needs to land, and a single page can span multiple genuinely distinct
entry points (or several thin pages can be one entry point). Run the
clustering itself as a fan-out/fan-in pass, symmetric with the drafting
pass that follows it:

1. **Fan out**: split the source into balanced slices (by folder, by
   page count, whatever's convenient) and give each slice to a separate
   agent whose only job is to propose skill boundaries *within its
   slice* -- explicitly tell it to test boundaries by entry point
   (concrete task/situation), not by topic-label similarity, and to flag
   (not silently resolve) anything that looks like it belongs with
   content outside its own slice.
2. **Fan in**: with full context of every slice's proposal at once,
   reconcile them yourself (or in a dedicated consolidation pass) rather
   than shipping each slice's proposal independently. This is the step
   that catches fragmentation no single fan-out agent could see: in one
   run, two agents working on completely different parts of the doc tree
   each independently proposed folding the *same* underlying "which
   implementation approach" content into a new skill -- from two
   different source pages that used different words for the same
   decision. Neither agent could have caught this alone; only a pass
   with visibility into both proposals could.
3. **Checkpoint before spending the drafting budget.** Present the
   consolidated map to whoever's directing the work, and name the
   non-obvious judgment calls explicitly (merges, drops, boundary calls
   that could reasonably go the other way) rather than only the final
   count. Drafting and auditing dozens of skills is the expensive part
   of this pipeline; a wrong cluster boundary caught before that starts
   costs one conversation turn, caught after costs a rewrite.

## The per-skill pipeline: draft, then an independently-derived audit, then fix, then commit

For each skill in the consolidated map:

1. **A drafting agent writes the skill**, fetching the primary source
   itself (don't hand it pre-summarized text if you can avoid it -- see
   below) and grounding every claim in what it actually reads. Tell it
   explicitly **not** to audit its own work and **not** to commit --
   both are a separate step, by a separate actor.
2. **A fresh audit agent, with no memory of the drafting conversation,**
   re-fetches the same primary source independently and checks the
   draft's claims against it -- per
   [auditing-domain-skills](../auditing-domain-skills/SKILL.md). The
   independence is the entire point: an agent re-reading its own recent
   reasoning mostly re-confirms it, because it already believes its own
   reasoning was sound. A genuinely fresh agent has no such bias.
3. **The orchestrator (not the drafting or auditing agent) applies the
   audit's findings and commits.** This keeps a human-legible record of
   what was found and fixed in the commit message, and stops an agent
   from silently absorbing a correction it wrote for itself into a
   commit whose message no longer says why the change was made.

Batch this into waves rather than firing every agent at once. There's no
single right wave size -- pick one per run based on what's actually
binding:
- **The orchestrator's own tracking capacity.** Losing track of which of
  twenty simultaneous notifications belongs to which skill is a real
  failure mode; a wave should stay small enough that each result can
  actually be read and reacted to individually, not skimmed.
- **Blast radius of a bad wave.** A problem shared across a wave (a bad
  clustering assumption, a stale shared reference, a misread primary
  source) is cheaper to catch and fix when it only affects a handful of
  skills rather than the whole run.
- **Dependency structure within the wave.** Skills that cross-reference
  each other (see "stale cross-reference" below) are safer drafted in
  different waves, or in the same wave with an explicit reconciliation
  pass after, than assumed independent when they aren't.
- **Whatever quota or capacity ceiling the environment actually
  imposes** -- this varies by setup and isn't a property of the
  extraction task itself, so check what applies before picking a
  number rather than carrying one over from a previous run's
  environment.

## Point verification at ground truth beyond the rendered docs, when it exists

Rendered documentation for a live, evolving system goes stale in ways
the docs' own authors don't always catch. If an independently-checkable
ground truth exists -- a local source-code checkout, a running tool, an
API you can actually call -- tell drafting and auditing agents
explicitly that it exists and when to reach for it, rather than assuming
prose-vs-prose comparison is the ceiling of what's checkable. Checking
claims against an actual local source checkout (not just the rendered
docs site) can surface real defects invisible to prose-vs-prose
comparison: a documented C++ macro name that didn't exist in the actual
header (the *official docs* had it wrong, not just the drafted skill), a
function whose real behavior was the opposite of what its own one-line
doc comment plainly implied (traced to a genuine missing `return`
statement in the function itself, not a documentation typo), and a
struct's real field list differing from what the docs page enumerated.
None of these would have surfaced from re-reading the doc page more
carefully, because the doc page itself was the thing that was wrong.

**A source being real and being uniformly trustworthy are different
claims -- verify both before citing one specific part of it.** Large
sources routinely mix hand-authored, currently-maintained content with
mechanically-generated, superseded, or placeholder content, and the two
kinds can be structurally indistinguishable at a glance -- same file
type, similar length, same directory. A source's overall legitimacy
(it's the real, sanctioned repo/site/corpus) says nothing about which
category any specific part of it falls into. Before treating one part as
verified ground truth, check what *kind* of content that specific part
is, using whatever provenance signal that source format actually offers
-- a generator banner, a "stub"/"auto-generated"/"deprecated" marker,
commit-authorship patterns, an explicit attribution note -- and treat the
*absence* of such a signal as inconclusive, not as proof of authenticity.
This isn't specific to source code: a Python checkout can have `.pyi`
stub files that are hand-maintained in some packages and mechanically
stale in others; a docs corpus can have pages that are current prose
alongside auto-generated API-reference stubs nobody has filled in; a
legal corpus can mix in-force text with superseded clauses retained for
history. The check is the same shape every time -- don't let a source's
overall realness stand in for checking the specific part.

One worked example, from a C++ game-engine checkout: it had real,
current header declarations throughout (confirming the repo's own
legitimacy), but out of nearly a thousand `.cpp` implementation files,
all but a handful were auto-generated compiler-satisfying stubs with no
actual logic in them at all -- and one of the few files with real logic
had a commit history that never stated where that implementation came
from, while a sibling file's real logic was explicitly attributed to a
named maintainer and corroborated by the repo's own credits file.
Declarations (headers, signatures, field lists) and implementation
(function bodies) had entirely different trust levels within the same
checkout, and a file's presence and line count didn't tell you which
category it was in -- only checking for auto-generation markers and
attribution in commit history did.

## Failure modes specific to this scale

These either don't come up at all when writing one or two skills by
hand, or are too rare there to be worth a standing warning -- at dozens
of skills drafted across many agent turns, each of these recurred enough
to be worth naming explicitly.

- **A validation command piped into something else silently loses its
  own exit code.** `some_validate_command | tail -20 && git commit ...`
  gates the commit on `tail`'s exit status, not the validator's -- `tail`
  almost always succeeds even when the thing it's displaying failed, so
  a broken commit can slip through this kind of gate undetected. Run the
  validation step un-piped, or capture and check `$?` immediately after
  it, before letting anything gate a commit on its result.
- **An unquoted colon-followed-by-a-space inside a YAML frontmatter
  string breaks strict parsers, and it's easy to reintroduce.** A
  `description:` field written as free-flowing prose will eventually
  contain "word: word" somewhere in the sentence, which a strict YAML
  parser reads as a nested mapping key rather than plain text, so it
  rejects the frontmatter. Claude Code currently tolerates it and
  `claude plugin validate` doesn't flag it, so neither will catch it for
  you; check with a strict parser instead (see
  [authoring-domain-skills](../authoring-domain-skills/SKILL.md)'s "Keep
  frontmatter strictly valid YAML"). This isn't a one-time mistake to
  fix and forget: the same skill directory can trip it more than once,
  including from the very fix meant to correct the first occurrence.
  Treat every frontmatter edit as a candidate for this bug, not just the
  first draft, and run the check, un-piped, after *every* edit to a
  `description` field. Frontmatter no parser can read (an unclosed
  quote, broken indentation) drops the skill from Claude Code entirely;
  `claude plugin validate` reports that as an error when run on the
  plugin's own directory.
- **Two skills can each check out fine individually and still
  contradict each other.** Single-skill fact-checking (is this claim
  true against the source?) doesn't catch two skills asserting
  incompatible mechanisms for a fact they both touch -- e.g. one skill
  claiming a file "isn't included in the package without step X" while
  a sibling it cross-references had already established (via deeper
  verification) that the file *is* included either way, and step X
  changes a different property of it. When a skill cross-references a
  sibling for a mechanism, explicitly instruct its auditor to open that
  sibling and check for exactly this, not just to confirm the link
  target resolves.
- **A skill's own completeness claim needs the same scrutiny as its
  factual claims, and isn't caught by checking the claims that are
  there.** A scope statement like "here's what this doc-tree section
  covers" can silently under-report real sibling pages that exist and
  are simply out of this particular skill's scope -- nothing about
  fact-checking the content that *is* present catches a hole in what's
  claimed to have been surveyed. An auditor needs to independently walk
  the actual source (a live nav tree, a directory listing) and diff it
  against the skill's own completeness claim, not just verify each
  individual fact in isolation.

## Decide the attribution/licensing posture up front, not as a final cleanup pass

If the source carries its own license (a copyleft documentation site, a
third-party wiki), decide before drafting starts -- not after 40 skills
already exist -- what attribution each derived skill needs and how the
repo's own license metadata should reflect it. See
[licensing-new-files](../licensing-new-files/SKILL.md) for the general
per-file categorization mechanics; the specific wrinkle here is that
retrofitting accurate per-file source attribution across dozens of
already-written skills means reconstructing which source page(s) each
one actually drew from after the fact, which is far more error-prone
and expensive than recording it as each skill is drafted. If a
clustering map already exists (see above), it's the natural place to
carry the source-page mapping forward into the drafting step.

`REUSE.toml` is the authoritative record of which license applies to
which file, but a skill's own frontmatter `license:` field is a second
copy of that fact for a reader who only has the skill folder -- copied
out of the repo, `REUSE.toml` doesn't travel with it. Don't hand-type
that second copy: when a source's license means a skill needs something
other than this repo's plain default, add it to `REUSE.toml` as part of
drafting that skill, then run
[licensing-new-files](../licensing-new-files/SKILL.md)'s
`sync-skill-license.py` against it so the frontmatter is derived from
`REUSE.toml`, not independently retyped and free to drift from it.

## Preserve the clustering artifacts and audit findings somewhere durable

A session's scratchpad directory doesn't survive past that session. The
consolidated cluster map is a genuinely useful project-tracking record
on its own -- what's covered, what's deliberately deferred, why a
boundary was drawn where it was -- and is worth committing into the
target repo (even as a plain markdown file, not a skill itself) if the
extraction spans more than one sitting or might need a retrospective
later. The same applies to audit findings: they exist only in whichever
conversation produced them unless something explicitly persists them.
If a later retrospective, a written-up set of lessons, or a compliance
audit trail is a plausible future need, save each audit's findings to a
file as it comes back rather than relying on conversational memory
staying intact and in-context indefinitely.

These artifacts are for repo maintainers -- the people and agents doing
extraction, auditing, and retrospectives -- not for whoever later loads
the finished skill to do its actual job. Keep that boundary sharp: a
`SKILL.md` or any reference file it points readers to is content a
task-executing agent will actually load and act on, so nothing in that
path should link to, `cat`, or summarize a cluster-map or audit-findings
file -- not even to cite it as evidence a claim was checked. State the
verified fact itself in the skill; leave the record of *how* it was
verified in the maintainer-only artifact. A task-executing agent has no
reason to open `docs/` (or wherever these live) at all, and a stray link
inviting it to is scope creep the same way an audit's own verification
step silently expanding into an unrelated check would be.

Persisting a finding is not license to persist a new file every time.
When a later pass re-audits the *same* subject a prior pass already
covered -- a second round triggered by new evidence, a correction, a
narrower or deeper follow-up -- update that subject's existing findings
file in place rather than adding `-round2`/`-v2`/a new dated filename
alongside it. `git log`/`git show` on that one file is already a
complete, correctly-ordered, diffable record of every prior round --
better than parallel files, which force a reader to work out supersession
from filenames and dates themselves. Worse, a stale round left sitting in
the tree keeps asserting whatever it originally concluded, including
anything a later round retracted -- a future reader (human or agent) who
opens it without also finding and reading every later round gets
confidently wrong context, silently. Treat the working tree as the
current understanding and git history as the record of the past, not two
overlapping copies of both. Start a genuinely new file only when the
scope is genuinely new -- a different subject, a different skill's
extraction -- not for another lap on one already-covered question.
