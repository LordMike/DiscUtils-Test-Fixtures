# Unit: apply the coverage reading results to the catalog (corpus-discover step 6a, end)

Include `_common.md`. Read `.claude/skills/_shared/conventions.md` sections 3 and 5, `catalog/ext4/work/wave2-notes.md`, and
`tools/corpus/ext4/merge_research.py` (reuse its helpers; it must keep the `status` and `version_citation` fields of ledger rows,
fix that if it does not).

Inputs in `catalog/ext4/work/coverage/`: `R01..R19.{jsonl,cites.jsonl,skips.tsv,ledger.jsonl}`, `citation-fixes.jsonl`; and
`catalog/ext4/work/xref/restore.jsonl` (EXT4-TIME-021, to restore with symmetric `interacts_with` to EXT4-INODE-007).

Write `tools/corpus/ext4/merge_coverage.py` (idempotent; dry-run by default, `--apply` writes) that:

1. **New cases.** Collects every `NEW-*` record. Normalises `feature` to the area prefix (`EXT4-RESIZE` -> `RESIZE`). Resolves
   duplicates: the pairs named in wave2-notes.md (NEW-R04-010 / NEW-R07-003; NEW-R04-011, NEW-R04-012 / NEW-R05-002; NEW-R05-001 vs
   R04), plus any pair the script finds with the same `feature` and overlapping `source` refs and anchor symbols; for each pair you
   decide by reading both records, keep one, merge the other's `source` into it, and write the decision with a reason to
   `catalog/ext4/work/coverage/apply-decisions.json` (the script reads that file; no hand edits of cases.jsonl). Assigns real IDs
   continuing each area's numbering (`EXT4-<AREA>-NNN`, never reusing an ID). Rewrites every `NEW-*` reference
   (`interacts_with`, `supersedes`, `superseded_by`, `requires`, `excludes`) to the real ID. Adds the reverse link for every
   `supersedes`/`superseded_by`/`interacts_with` that points at an existing case (e.g. QUOTA-001 <- NEW-R05-003, XATTR-025 ->
   NEW-R16-003). Writes `since` older than v2.6.28 as `"<= v2.6.28"`, including e2fsprogs releases older than Dec 2008
   (<= 1.41.x; the e2fsprogs release stays in the citation). Prints old -> new ID map to `apply-idmap.tsv`.
2. **Citations.** Appends each `source_add` to the case's `source` (no duplicate refs). Applies `citation-fixes.jsonl`
   (old_ref -> new_ref). Applies the XATTR-025 citation correction from wave2-notes.md.
3. **Restore** EXT4-TIME-021 from restore.jsonl with the symmetric `interacts_with`.
4. **Skips.** Appends every group's skip rows to `catalog/ext4/sources-skipped.tsv` (no duplicate paths; a file that also has a
   case or citation is not skipped).
5. **Ledger.** Appends every group's ledger rows to `catalog/ext4/ledger-candidates.jsonl` (both statuses; no duplicates).

Run it dry, review the diff summary, then `--apply`. Then run `tools/corpus/ext4/coverage.py` and confirm: every file under
`paths` is cited, set aside in `sources-skipped.tsv`, or under the e2fsprogs `tests/` row; exit non-zero otherwise. Then run
`tools/corpus/ext4/anchors/check_map.py` and `python tools/corpus/common/lint-catalog.py catalog/ext4/cases.jsonl` and record their
counts (do not fix those here; the next wave does).

Done: `catalog/ext4/work/coverage/apply.log.md` with: new cases per area, duplicates resolved (with reasons), citations added,
skips and ledger rows appended, coverage reconciliation (must be complete), check_map and lint counts. Return a short summary.
