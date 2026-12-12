# Corpus skills

Skills for building a disk format conformance corpus: disk images written by the format's own programs, each with an independent
description of what it holds. The design is in [DESIGN.md](../../DESIGN.md); read it once before using these.

Start with `corpus-pipeline`: it is the main skill. It holds the phases as designed and names the next skill to run.

| Order | Skill | Phase | Produces |
|---|---|---|---|
| 0 | `corpus-pipeline` | Main skill | The phases, where a format stands, and which skill to run next |
| 1 | `corpus-discover` | 1 Discover | Scenario catalog: cases with build recipes, the variation table, anchor mapping |
| 2 | `corpus-version-survey` | 1 Discover | Version ledger, and the past forms with the older writer that builds each |
| 2b | `corpus-invariants` | 1 Discover | Failure scenarios: the rules structures obey, the exact edit that breaks each, the expected reader and checker result |
| 3 | `corpus-prove-case` | 2 Construct and observe | One case built on a running system, proven on disk, and the official reader and checker observed |
| 4 | `corpus-plan` | 2 Construct and observe | Image plan and not-covered list |
| 5 | `corpus-build` | 3 Build images | Images and build records |
| 6 | `corpus-describe` | 4 Describe | Manifests and the evidence report |
| 7 | `corpus-consume` | 5 Consume | Parser-side tests, deviation list |

**Phase 1 discovers, Phase 2 builds** and observes the official programs on a running system, which is where the corpus's facts are
established. The goal of Phase 1 and its limit are at the top of [_shared/conventions.md](_shared/conventions.md).

Shared reference material, read by several skills:

- [_shared/conventions.md](_shared/conventions.md): the goal, roles, running the queue and the review pipeline, repository layout,
  IDs, where cases come from, script contracts, the default scope of Phase 1.
- [_shared/record-format.md](_shared/record-format.md): the one source for the case and invariant records, their vocabulary with
  the test for each value, placement, writers, what Phase 2 observes, the variation table and the pre-flight known questions;
  versioned, with a change log.
- [_shared/rules-template.md](_shared/rules-template.md): the start of each run's frozen rules file: only the format-specific
  sections (writers, checker verdict mapping, key mapping, reference kinds, objects and granularity).
- [_shared/glossary.md](_shared/glossary.md): the corpus's words outside the record.
- [_shared/brief-template.md](_shared/brief-template.md): the text every worker brief starts from.
- [_shared/environments.md](_shared/environments.md): how to get an origin driver to run (WSL2, LKL, QEMU, Windows VMs).
- [IMPROVEMENTS.md](IMPROVEMENTS.md): issues found while running the skills, and the decision on each.

The tools the skills name are in `tools/corpus/common/`, listed in `tools/corpus/README.md`.

Phase 1 has been run on ext4 (twice) and VHDX, and the skills were revised from those runs (IMPROVEMENTS.md). Phases 2 to 5 have not
been run yet.
