# Unit: invariants, final pass

Include `_common.md`. Same method as `briefs/inv-leads2.md` (patch applied with `tools/corpus/ext4/invariants/apply_settle.py`;
**never** `merge.py --apply`). No commit.

Inputs:
- `work/fix/WRITER.invariant-leads.jsonl` (10 leads: cases retired as "no automatic writer: see invariants", plus the SUPER-004
  revision-0 half). WRITER.log.md names the 21 retired cases already covered by an existing invariant: confirm each.
- v5.10 leads (`work/version/v5.10.log.md`): a journal shorter than 1280 blocks with fast commit fails the mount at v5.10; a block
  size above PAGE_SIZE refused by set_blocksize; `s_log_cluster_size` > 20 (SUPER-002 covers it: confirm).
- `catalog/ext4/cases.jsonl` after merge run 6 (84 retired cases).

Steps: each lead becomes a new invariant (full fields from source, class by the table and the readings in `briefs/inv-check.md`) or is
covered (name it; add version range if needed). Then every `applies_to_cases` must name only live cases: redirect references to
retired cases to the kept or replacing case, or drop them; an invariant whose structure has a live feature case must still name one.
Rerun invariants `check_map.py`, lint on `catalog/ext4/invariants.jsonl`, `compare_check.py`; fix until clean.

Output: `work/invariants/settle/S6.patch.jsonl`, `S6.log.md` (each lead, outcome, applies_to_cases changes, counts by area and class
after). Return a short summary with counts by area and class.
