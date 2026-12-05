# Unit: wave 2, apply the area patches to the catalog

Include `_common.md`. Read `.claude/skills/_shared/conventions.md` sections 3 and 5 and the patch format in `briefs/wave2-area.md`.
Run only after the global worker (`since`, `requires`/`excludes`) has applied its changes; you are then the only writer of
`catalog/ext4/cases.jsonl` and `catalog/ext4/ledger-candidates.jsonl`.

Inputs: `catalog/ext4/work/fix/*.patch.jsonl`, `*.ledger.jsonl`, `*.invariant-leads.jsonl`, `*.log.md`;
`catalog/ext4/work/wave2-notes.md` (the merge items: retired-case references, ledger dedupe).

Write `tools/corpus/ext4/apply_patches.py` (dry-run by default, `--apply`; idempotent; refuses to run if cases.jsonl changed since
its dry run unless `--rebase`) that:

1. Checks every op: target ID exists (or is a `NEW-*` defined in the same or another patch), field exists in section 3, no two
   patches set the same field of the same case to different values (list conflicts; resolve each by reading both workers' logs and
   the source, and record the decision in `catalog/ext4/work/fix/merge-decisions.json`, which the script reads).
2. Assigns real IDs to `op: new` records (continuing each area's numbering, never reusing an ID), rewrites `NEW-*` references
   everywhere, adds reverse links for `supersedes`/`superseded_by`/`interacts_with`.
3. Applies `set`/`append`/`retire`. A retired case keeps its record with `status: "retired"` and the reason; every reference to it in
   another case's `requires`/`excludes`/`interacts_with` is removed or redirected to the kept case (log each).
4. Clamps any `since` older than v2.6.28 to `"<= v2.6.28"` (evidence kept in the citation).
5. Applies ledger replacements and additions, deduplicating rows that several areas emitted.
6. Collects all invariant leads into `catalog/ext4/work/invariants/leads.jsonl` for the invariants merge.

Then run `python tools/corpus/common/lint-catalog.py catalog/ext4/cases.jsonl`, `tools/corpus/ext4/anchors/check_map.py`
(retired or new cases may need map rows: list them; do not edit the map) and `tools/corpus/ext4/coverage.py`.

Done: `catalog/ext4/work/fix/merge.log.md` with ops applied per area, new IDs, retirements, conflicts and decisions, ledger rows
changed, and the three tool outputs (lint must show no hedges, forecasts, `unknown` values, missing `since` or free-text
`requires`; list anything left by ID). Return a short summary.

**Direction of `supersedes` / `superseded_by`.** Workers used both directions. Normalise every pair by script to the English
direction (conventions section 3, as fixed): the newer, current case carries `supersedes: <past case>`; the past-form case carries
`superseded_by: <current case>`. Decide which of a pair is the past form by `written_by.to` set / older `since` / the worker's log,
list every pair you flipped in the log, and flag any pair where neither is clearly the past form.

**Inputs present (orchestrator, after wave 2).** 14 area patches (VERITY, QUOTA, CRYPT, FASTCOMMIT, INLINE, HTREE, EXTENTS, STATE,
ORPHAN, XATTR, JOURNAL, INODE, SUPER, DIR, GROUPS) plus `SINCE.patch.jsonl` (363 ops, log `SINCE.log.md`). ORPHAN has no worker
log of its own beyond `ORPHAN.log.md` written from its report. Read the "From wave-2 fix reports" lines at the end of
`work/wave2-notes.md`: they list the merge items (shared ledger rows, retired cases still referenced, the NAMES-015 / SUPER-019..021
overlap between DIR and SUPER, the new ledger status `dropped` with `drop_reason`, not-covered.md lines from SUPER-077 and
BITMAPS-012).

**`since` conflicts.** Where an area patch and SINCE set different `since` values on one case, the notes name the area values to
prefer (each carries a version-naming citation). For any other conflict (expected: CASEFOLD-015..019, where HTREE says kernel
v5.13-rc1 and SINCE says e2fsprogs v1.45.7), apply the rule "the earliest release, kernel or tool, that writes the form on disk"
by reading both logs and the cited commits, and record the decision in merge-decisions.json. A retired case keeps whatever since
it has. Normalise release spelling by script: `vX.Y-rcN` -> `vX.Y` (the first release containing it); e2fsprogs as `e2fsprogs vX.Y[.Z]`.

**Second since pass.** A worker is tracing the items SINCE left unsettled and will write `work/fix/SINCE3.patch.jsonl`. Make the
script accept it in a later rerun (`--rebase`) so it can be applied after this merge.
