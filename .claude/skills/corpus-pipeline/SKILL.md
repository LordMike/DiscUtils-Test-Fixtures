---
name: corpus-pipeline
description: Entry point for the filesystem conformance corpus in this repository. Use this whenever someone asks to add test images or test cases for a filesystem (ext4, ext3, Btrfs, XFS, NTFS, ...), asks where a filesystem's corpus stands, asks "what's next" for the corpus, or mentions the feature catalog, image plan, manifests or evidence report without naming a specific phase. It reports the state of each phase for one filesystem and names the next corpus-* skill to run.
---

# Corpus pipeline

The corpus is built in five phases, each with one artefact that the next phase reads. This skill works out how far a filesystem has
come and what to do next. It does no building itself.

Read [DESIGN.md](../../../DESIGN.md) if you have not, and [../_shared/conventions.md](../_shared/conventions.md) for the file layout.

Every phase skill runs as an orchestrator with workers (conventions section 0). When you hand over to one, the session that loads it
becomes the orchestrator: it coordinates, and subagents do the reading, scripting and building. Say so when you name the next skill,
so the session starts in that mode instead of doing the first steps itself. The orchestrating session runs on Opus, and it dispatches
every unit to Sonnet or Haiku workers, naming the model on each dispatch (conventions section 0, "Models and parallelism").

## Work out the state

For the filesystem in question, check which artefacts exist and how complete they are:

| Check | Where | Means |
|---|---|---|
| Sources | `catalog/<fs>/sources.json` | Phase 1 has started |
| Anchor lists and mapping | `catalog/<fs>/anchors/`, `anchor-map.tsv` | Count unmapped anchor items: each is a hole in the catalog |
| Cases by status | `catalog/<fs>/cases.jsonl` | Count `hypothesis`, `reader-only`, `proven`, `could-not-trigger`, `not-relevant`, `retired` |
| Open gaps | `lint-catalog.py --done` and `check-citations.py` on `cases.jsonl` and `invariants.jsonl` | Count records with `incomplete` entries and problems reported; Phase 1 is not done while either is above 0 |
| Invariants | `catalog/<fs>/invariants.jsonl` | Count invariants, and list items not mapped |
| Version ledger | `catalog/<fs>/ledger.jsonl` | Count rows with no decision on "driver needed" |
| Image plan | `catalog/<fs>/plan.json` | Phase 2 done; check every `proven` case is in an image or in `not-covered.md` |
| Images and build records | `dataset/<fs>/*.build.json` | Phase 3; compare against the plan |
| Manifests and evidence | `dataset/<fs>/*.logical.jsonl`, `*.physical.jsonl`, `*.evidence.json` | Phase 4; count cases not proven in the built image |

If `.corpus-work/<fs>/STATE.md` exists, a run was paused or interrupted: read it first. It names the steps done, the queue, the
user's decisions and the open questions, and the next session resumes from it (conventions section 0, "State and budget").

Report it as a short table: phase, state, the one number that matters. The headline figure for a filesystem is
**cases proven in a built image / cases in the catalog**.

## Choose the next step

Take the first line that applies:

Steps 1-2 are Phase 1. Its output is the complete, definite scenario list: Phase 2 does not start while either applies,
`lint-catalog.py --done` or `check-citations.py` reports anything, or a review round is unfinished. Phase 1 ends with the questions
for the user answered and the answers in the records; then the catalog and the kept scripts are committed (conventions section 1).
Steps 3-4 are Phase 2.

1. No `sources.json`, unmapped anchor items, unread source files, or `incomplete` entries in `cases.jsonl`: `corpus-discover`.
2. No ledger, or ledger rows undecided: `corpus-version-survey`. No `invariants.jsonl`, or unmapped invariant list items:
   `corpus-invariants` (independent of the version survey; both can run at once).
3. Cases in `hypothesis`: `corpus-prove-case`, one worker per case. These are independent, so several run in parallel. Done when
   `lint-catalog.py --proved` reports nothing.
4. Proven cases not in the plan: `corpus-plan`.
5. Planned images not built: `corpus-build`.
6. Built images without manifests or evidence: `corpus-describe`.
7. Evidence shows a case not proven in its image: back to `corpus-build` for that image.
8. Everything above is clean: `corpus-consume`, in the parser's own repository.

## Things only a person decides

Raise these as questions; do not settle them yourself, not even by taking your own recommended option when no answer comes. While
one is unanswered, carry on with work that does not depend on it, and ask again when you report:

- how many images per filesystem are acceptable
- how far back the filesystem's version history is in scope
- whether a `not-relevant` or `could-not-trigger` case can really be dropped, and the anchor items set aside as not-relevant
- which view of dirty or old-version images a parser is held to
- which policy a parser applies to broken volumes (the corpus records what the official programs do; it sets no policy)

Settled once for every filesystem, so not asked again: only official writers count (conventions section 3, "Writers"); versions
are mainline and upstream release tags, with no back-ports; a form no official writer produces goes by what the official driver does
with it ("Where a form goes").

## Starting a new filesystem

Start small and go end to end before going wide: one kitchen-sink image and one dirty-state image through all phases. That exercises
every skill, including the two-manifest handling of dirty state, before much effort is spent on catalog breadth.
