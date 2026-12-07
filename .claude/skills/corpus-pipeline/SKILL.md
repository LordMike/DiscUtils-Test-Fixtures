---
name: corpus-pipeline
description: Main skill and entry point for the disk format conformance corpus in this repository - it holds the phases as designed (Phase 1 discover the scenarios, Phase 2 build them and observe the official programs, Phase 3 build the images, Phase 4 describe them, Phase 5 consume) and says which corpus-* skill to run next. Use this whenever someone asks to add test images or test cases for a filesystem or disk format (ext4, Btrfs, XFS, NTFS, VHDX, ...), asks where a format's corpus stands, asks "what's next" for the corpus, asks how the corpus phases fit together, or mentions the feature catalog, image plan, manifests or evidence report without naming a specific phase.
---

# Corpus pipeline: the phases, and what to run next

The corpus is a set of disk images, each with an independent description of what it holds, that any parser can be tested against. It
is a reader test plan for disk formats, not an encyclopedia of them. It is built in five phases; each produces one artefact that the
next reads. This skill holds the phases as designed, works out how far a format has come, and names the next skill. It builds nothing.

Read [DESIGN.md](../../../DESIGN.md) for the reasoning, and [../_shared/conventions.md](../_shared/conventions.md) for roles, layout,
the record and the default scope.

## The phases

| Phase | Skills | What it does | Artefact |
|---|---|---|---|
| 1. Discover | `corpus-discover`, `corpus-invariants`, `corpus-version-survey` | Find every scenario a reader can meet, from the sources, with enough structure to build each one | `catalog/<fs>/`: cases, invariants, version ledger |
| 2. Construct and observe | `corpus-prove-case`, `corpus-plan` | **The building part.** Build each scenario with the official programs on a running system, observe what the official reader and checker do, record the result; then pack the built cases into as few images as possible | Cases `proven` or `could-not-trigger` with triggers, proofs and observed behaviour; `plan.json` |
| 3. Build images | `corpus-build` | Assemble the proven triggers into the planned images on the official driver | Images and build records |
| 4. Describe | `corpus-describe` | Dump each image with independent oracles and check every planned case is present | Manifests and evidence |
| 5. Consume | `corpus-consume` | Run a parser against the images and compare with the manifests | Deviation list, snapshots |

**The goal of Phase 1: no image in the wild falls outside the case set.** Cases are designed so that when we cover all of them, we
can reasonably say we will not meet an image with a longer file name, a casing, a directory tree format or any other variation we
have never seen. For every structure, Phase 1 lists its dimensions of variation (lengths and counts, encoding and casing, alternative
representations, nesting, ordering, holes, layout-changing versions and feature combinations, redundant copies, damaged and
interrupted states), partitions each into classes, and gives each class a case. That table, not the number of sources read, is the
measure of completeness, and review asks of it: could a real image fall outside every class listed here? The goal has a limit:
classes come from what the specification, the reference reader and writers and known writers define or produce. A variant nothing
documents and no known writer produces is not hunted for, and nobody searches the wild for sample images; it may be treated as
corruption, an invariant (the reader rejects or ignores it), not a case.

**Phase 1 discovers; Phase 2 builds and establishes the truth.** Every fact the corpus finally asserts about a case (that the form
exists, how to produce it, what the official reader and checker do with it) comes from Phase 2's observation on a running system,
not from Phase 1's reading. So:

- **A Phase 1 error is cheap.** Phase 2 builds the scenario, observes, and corrects the record.
- **A missed Phase 1 scenario is expensive.** Nothing downstream finds it, until a parser fails on a real volume.

Phase 1 therefore spends its effort on recall: two independent enumerations, a pass that asks what a reader must decide, coverage of
every source file. It is exact only where Phase 2 runs the record as written: field-edit offsets and sizes, option keys, the files an
image consists of. It does not prove claims from sources, verify quotes, or date every form to a release; review asks what scenario
is missing and whether each record can be built.

**Default scope of Phase 1** (conventions section 7): every on-disk form a reader can meet, whoever wrote it, with crash,
interrupted and corrupt states and migrated volumes; cases come from on-disk meaning (structures, fields, flags and enum values a
reader interprets), while tool options, mount options and configuration are build recipes, not cases; other formats that wrap or carry
this one are out, and payload is opaque blocks; operations and invisible writer behaviour are writer recipes, not cases; reserved
fields are one invariant per field group; time runs from the first release that could write the format to the pinned latest.

## How every phase runs

Every phase skill runs as an orchestrator with workers (conventions section 0). The session that loads it coordinates on Opus;
`driver.py` runs the queue, locks, tallies and gates; Sonnet and Haiku workers do the reading, scripting and building, with the model
named on every dispatch. Say so when you name the next skill, so the session starts in that mode.

Each step has a fixed pipeline per output (produce, gates, one review, one settle, gates, one re-review of the changed records), fix
units with explicit record lists instead of redos, and a budget per step in the run plan. A run ends when its steps are done or their
budgets are reached, with an honest report of what is left. Phase 1 starts with a pre-flight: the default scope, a short pilot for
format-specific exceptions, every scope question to the user at once, then one frozen rules file.

## Work out the state

| Check | Where | Means |
|---|---|---|
| Sources and rules | `catalog/<fs>/sources.json`, `rules.md` | Phase 1 has started; pre-flight done when `rules.md` is frozen |
| Variation table | `catalog/<fs>/variation.tsv` | Structures without a table, and classes without a case, are holes in the catalog |
| Anchor mapping | `catalog/<fs>/anchors/`, `anchor-map.tsv`, `unmapped-anchors.py` | Unmapped on-disk anchor keys are holes in the catalog |
| Cases | `catalog/<fs>/cases.jsonl` | Count by `status` and by `confidence` |
| Lint and pointers | `lint-catalog.py --done`, `check-citations.py` | Phase 1 is not done while either reports anything |
| Coverage (recall aid) | `coverage.py` | Source files not yet triaged |
| Invariants | `catalog/<fs>/invariants.jsonl` | Count, and invariant list items not mapped |
| Version ledger | `catalog/<fs>/ledger.jsonl` | Change points without a row |
| Run state | `.corpus-work/<fs>/STATE.md`, `driver.py` tables | A paused run: steps done, open units and gated items, open questions, budget used |
| Built and observed | `cases.jsonl` `proven`, `could-not-trigger` | Phase 2 progress |
| Image plan | `catalog/<fs>/plan.json`, `not-covered.md` | Every `proven` case is in an image or listed |
| Images | `dataset/<fs>/*.build.json` | Phase 3; compare against the plan |
| Manifests and evidence | `dataset/<fs>/*.logical.jsonl`, `*.physical.jsonl`, `*.evidence.json` | Phase 4; cases not present in the built image |

If `STATE.md` exists, read it first and resume from it and the driver's tables. Report the state as a short table: phase, state, the
one number that matters. The headline figure is **cases proven in a built image / cases in the catalog**.

## Choose the next step

Take the first line that applies:

1. No `sources.json`, no frozen `rules.md`, a structure without its variation table or a class without a case, unmapped on-disk
   anchor keys, source files not yet triaged, or an open discover unit: `corpus-discover`.
2. No ledger, or change points without a row: `corpus-version-survey`. No `invariants.jsonl`, or unmapped invariant list items:
   `corpus-invariants`. The two can run at once.
3. Cases in `hypothesis` or `reader-only`: `corpus-prove-case`, one worker per case, in parallel.
4. Proven cases not in the plan: `corpus-plan`.
5. Planned images not built: `corpus-build`.
6. Built images without manifests or evidence: `corpus-describe`.
7. Evidence shows a case not present in its image: back to `corpus-build` for that image.
8. Everything above is clean: `corpus-consume`, in the parser's own repository.

Phase 2 may start on an area as soon as Phase 1 is done for it; Phase 1 does not wait for perfect records, only for the scenarios.

## Things only a person decides

Raise these as questions, as soon as they come up; do not settle them yourself, not even by taking your own recommended option. While
one is unanswered, carry on with work that does not depend on it:

- scope exceptions found by the pilot, and anything else outside the default scope
- a later cut-off than the first release of the format
- the budget per step, and how many images per format are acceptable
- records still disputed after the one re-review
- whether a `not-relevant` or `could-not-trigger` case can be dropped
- which view of dirty or old-version images a parser is held to
- which policy a parser applies to broken volumes (the corpus records what the official programs do; it sets no policy)

Settled for every format, so not asked again: the default scope; writers by role (reference writer, common writer, reference reader);
a form no writer produces goes by what the reference reader does with it; versions are mainline and upstream release tags, with no
back-ports; no whole-area redos.

## Starting a new format

Start small and go end to end before going wide: one kitchen-sink image and one dirty-state image through all phases, so every skill,
including the two-manifest handling of dirty state, is exercised before much effort goes into catalog breadth.
