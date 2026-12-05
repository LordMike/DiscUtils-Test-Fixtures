# Corpus skills

Skills for building a filesystem conformance corpus: disk images written by the filesystem's own driver, each with an independent
description of what it holds. The design is in [DESIGN.md](../../DESIGN.md); read it once before using these.

| Order | Skill | Phase | Produces |
|---|---|---|---|
| 0 | `corpus-pipeline` | Entry point | Tells you where a filesystem stands and which skill to run next |
| 1 | `corpus-discover` | 1 Discover | Feature catalog: cases, anchor mapping |
| 2 | `corpus-version-survey` | 1 Discover | Version ledger, and the cases that come from format history |
| 2b | `corpus-invariants` | 1 Discover | Failure-case catalog: the rules structures obey, how to break each, what the official driver and checker do |
| 3 | `corpus-prove-case` | 2 Prove and plan | One case taken from hypothesis to proven (trigger + proof), or to could-not-trigger |
| 4 | `corpus-plan` | 2 Prove and plan | Image plan and not-covered list |
| 5 | `corpus-build` | 3 Build | Images and build records |
| 6 | `corpus-describe` | 4 Describe | Manifests and the evidence report |
| 7 | `corpus-consume` | 5 Consume | Parser-side tests, deviation list |

Shared reference material, read by several skills:

- [_shared/conventions.md](_shared/conventions.md): repository layout, case IDs, the case record, script contracts, the rules that keep
  agent work honest.
- [_shared/environments.md](_shared/environments.md): how to get an origin driver to run (WSL2, LKL, QEMU, Windows VMs).
- [_shared/brief-template.md](_shared/brief-template.md): the text every worker brief starts from.
- [IMPROVEMENTS.md](IMPROVEMENTS.md): issues found while running the skills, and the decision on each.

Phase 1 has been run once, on ext4, and the skills were revised from it (IMPROVEMENTS.md). Phases 2 to 5 have not been run yet.
