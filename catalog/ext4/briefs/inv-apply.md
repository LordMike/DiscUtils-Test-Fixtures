# Unit: apply the invariant settle patches

Include `_common.md`. Read `.claude/skills/corpus-invariants/SKILL.md` (record, Done means), `work/invariants/settle/S{1,2,3}.log.md`
and the "inv" lines of `work/dispatch-queue.md`.

1. Extend `tools/corpus/ext4/invariants/merge.py` (or add `apply_settle.py`; dry-run by default, `--apply`, idempotent) to apply
   `work/invariants/settle/S*.patch.jsonl` to `catalog/ext4/invariants.jsonl`. Refuse ops on unknown IDs or fields. List any two
   ops that set the same field differently (none expected).
2. Items the settle workers could not patch (write them as a fourth patch `work/invariants/settle/S4.patch.jsonl` with `why`):
   - HTREE-002 and HTREE-004 `break`: the kernel refusal needs a `metadata_csum` image; make `break.how` (and `expected`) say so.
   - HTREE-002 duplicates INODE-041 (same `__ext4_iget` refusal): fold one into the other as in the merge step (alias in
     `work/invariants/merge-decisions.json`, map rows rewritten, `applies_to_cases` merged).
   - CRYPT-003: the rule text says a reader "can list and delete" next to class strict: make the rule and `expected` state the
     split exactly (lookup/readdir/unlink proceed; open/read fails), class strict stays.
   - JOURNAL-017: the `noload` mount option skips the check: add to `expected`/notes.
3. Run the map check (`tools/corpus/ext4/invariants/check_map.py`), `python tools/corpus/common/lint-catalog.py
   catalog/ext4/invariants.jsonl`, and `compare_check.py` again (disagreements left must be exactly those the settle logs decided
   against the checker, each listed).

Log in `work/invariants/settle/apply.log.md`: ops applied, final counts by area and class, the tool outputs. Do not commit. Return a
short summary with the final strict/lenient totals.
