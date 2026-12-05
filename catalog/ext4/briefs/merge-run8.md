# Unit: merge run 8 (gap closing) and checkpoint delta

Include `_common.md`. Read `briefs/merge-run7.md`, `work/fix/merge7.log.md`, `work/fix/GAP.log.md`, `work/check-r3/compare.log.md`,
`briefs/survey-decide.md`. Same scripts, rules and checks. No commit. Never run `merge.py --apply`; invariants only via
`tools/corpus/ext4/invariants/apply_settle.py`.

Inputs: `work/fix/R3CHECK.patch.jsonl`, `work/fix/GAP.patch.jsonl`, `work/ledger/gap.records.jsonl`, `work/ledger/gap.candidates.jsonl`,
`work/invariants/settle/S7.patch.jsonl`.

1. Decisions (record in merge-decisions.json or the log; do not edit input patch files; add your own ops as a new patch
   `work/fix/MERGE8.patch.jsonl` / `work/invariants/settle/S8.patch.jsonl`, each op with `why`):
   a. EXT4-INODE-040: the wrong citation 040cb3786d9b (source[8]) is removed/replaced by 8b4953e13f4c, not only appended.
   b. Since rule is fixed (earliest release, kernel or tool, that automatically writes the form; clamp `<= v2.6.28`). Apply it to
      CSUM-018, CSUM-019, PROJECT-002, PROJECT-003, PROJECT-009, FASTCOMMIT-001, INLINE-018, BLOCKMAP-022: verify the earliest
      writer from source and set `since` / `written_by.from` consistently. Record each change.
   c. EXT4-TIME-021: no automatic writer. If an invariant covers its form, retire with "no automatic writer: see invariants" and
      name the invariant in notes; otherwise add an invariant (lenient/strict per the class rules) via S8, then retire. Anchors
      pointing only at TIME-021 must be remapped (check_map stays clean).
   d. Invariants DIR-025 and SUPER-022: their check lines say remount-ro. Check the kernel action from source (ext4_error* with
      errors=continue default is warn-continue) and that the class is consistent with the class readings in `_common.md`; fix
      via S8 (`class_evidence`, `kernel_action`, class only if the readings demand it, with why). Then apply S7 and S8.
   e. EXT4-CRYPT-041: check what e2fsck and debugfs v1.47.4 do with contents/filenames modes 7 and 8 (Speck); add to the case's
      notes/invariant lead as appropriate.
2. Fix `tools/corpus/common/change_points.py` so rows of kind `old-only` and rows whose version equals a pinned tag are counted
   (with a test or a before/after diff of change-points.jsonl). Merge `gap.candidates.jsonl` into `ledger-candidates.jsonl`.
   Rerun change_points.py. Report the checkpoint set and diff from {linux v2.6.28, v3.8, v3.16, v4.19, v5.10, v6.12; e2fsprogs
   v1.41.3, v1.42.4, v1.43.9, v1.45.0}.
3. For each new checkpoint: delta read only its change points at that tag (as `briefs/survey-read.md`, extractors `--at-tag`),
   write `work/version/<tag>.log.md` (+ patch if needed, applied here). Decide any change point that has no ledger record yet
   (survey-decide format). ORPHAN-021's part above 8 MiB (written only by e2fsprogs v1.47.0..v1.47.3) must end with a record.
4. Dry run, `--apply --rebase`, `normalise_catalog.py`, apply_settle (S7, S8).
5. Reassemble `ledger.jsonl` with `assemble_ledger.py` from the decide files plus `gap.records.jsonl` plus step-3 records: one
   record per change point, ids EXT4-V-000.. in change-point order (keep `decide_id`); no `EXT4-V-NEW-*` ids remain. Every live
   case with a past form, `supersedes` or `superseded_by` is named by some record (add that check to `check_ledger.py`).
6. Run until clean: lint-catalog.py (cases and invariants), anchors/check_map.py, check_refs.py, coverage.py, check_ledger.py,
   invariants/check_map.py, invariants/compare_check.py.

Done: `work/fix/merge8.log.md`. Return a short summary: case counts (total / live / retired / not-relevant), invariant counts
(strict/lenient), ledger counts by recorded_as, drivers needed (union), checkpoint diff and what the new ones cover, every since
change, outcomes of 1a-1e, check outputs.
