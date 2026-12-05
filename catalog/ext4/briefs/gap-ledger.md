# Unit: close Phase 1 gaps (ledger records for past forms, stale files, invariant wording)

Include `_common.md`. Read `briefs/survey-decide.md`, `work/fix/merge7.log.md`, `.claude/skills/corpus-version-survey/SKILL.md`.
No commit. Do not edit cases.jsonl, invariants.jsonl or ledger.jsonl directly; write patches/records for the merge.

1. Eight live past-form cases have no ledger record: EXT4-CRYPT-041, -IFLAGS-016, -JOURNAL-053, -ORPHAN-021, -SUPER-072,
   -TIME-021, -TIME-025, -XATTR-011. For each: find why (which change point should name it; was the candidate row missing?).
   Then either (a) add the case to an existing change point's record — write the amended record to
   `work/ledger/gap.records.jsonl` with the same EXT4-V id and a `why`, or (b) if no change point covers it, write a new
   candidate row to `work/ledger/gap.candidates.jsonl` (ledger-candidates format) AND the decided record (survey-decide format,
   id "EXT4-V-NEW-n") in `gap.records.jsonl`. Decide recorded_as/driver_needed/option per the writer rules in `_common.md`
   (fuse2fs and env vars of latest tools count; debugfs pokes do not). driver_needed must be a checkpoint release or latest;
   if it must be a non-checkpoint release, say so and stop for that item. Also run a script over cases.jsonl + ledger.jsonl
   for ANY other live case with `superseded_by` or `supersedes` or a past-form note that no ledger record names; handle the same way.
2. Audit `written_by.from` vs `since` for the 38 live cases where they differ (script it). Convention: `since` = earliest release,
   kernel or tool, that writes the form. List each as: convention-only (no change) or real error; for real errors write a fix op to
   `work/fix/GAP.patch.jsonl` (patch format, `why`). Look closely at EXTENTS-034, JOURNAL-058, OWNER-005.
3. Invariants INLINE-008 and EXTENTS-028 carry `remount-ro` kernel_action wording. Check against source what the kernel does and
   whether the class is consistent with the reading "remount-ro is strict". Write any fix as an S7 patch
   `work/invariants/settle/S7.patch.jsonl` (format of S6; do not apply).
4. Regenerate stale docs: `catalog/ext4/not-covered.md` from anchor-map.tsv and cases.jsonl (213 not-relevant anchors, current
   not-relevant and retired cases; keep the file's existing structure); fix the case count in `briefs/_common.md` to the real one.
   These two you may edit directly.

Done: `work/fix/GAP.log.md`. Return: per-item outcome for the 8 (+ any others), the written_by audit result, invariant outcome.
