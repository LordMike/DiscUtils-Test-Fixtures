# Unit: invariants check packets and compare script (corpus-invariants step 4 prep)

Include `_common.md`. Read `briefs/inv-check.md` (what check workers receive and write).

1. Fix `tools/corpus/ext4/invariants/tests.py`: the `tests/f_expand` row of `catalog/ext4/invariants/tests.tsv` holds decompressed
   gzip binary in `e2fsck_output` (NULs, CRs). Read expected outputs as text only (skip or mark binary/compressed `expect` files as
   `<binary>`), regenerate tests.tsv, and confirm a standard CSV read (quoting off) gives the same row count as a tab/LF split.
   Rerun `tools/corpus/ext4/invariants/check_map.py`: it must stay clean (map rows key on list+item, so the row set must not change;
   if it does, list the differences).
2. Write `tools/corpus/ext4/invariants/make_check_packets.py`: from `catalog/ext4/invariants.jsonl`, one file per area
   `catalog/ext4/work/invariants/check-packets/<AREA>.jsonl`, each line `{"id", "sites": [<class_evidence and checker refs>],
   "break_target": "<the structure/field the break modifies, no wording of the rule>"}`. No rule text, class, expected or examples.
3. Write `tools/corpus/ext4/invariants/compare_check.py`: joins `work/invariants/check/<AREA>.jsonl` with the invariants and writes
   `work/invariants/check/compare.jsonl` (`{"id", "class", "class_by_table", "agree": bool, "kernel_action", "kernel_path",
   "e2fsck_action", "not_at_cited_site": bool}`) and a summary (counts per area of disagreements and not-at-cited-site), and
   lists separately the invariants marked "not settled" in section 7 of `work/invariants/merge.log.md`.
4. Run make_check_packets.py; report counts per area (must total 383).

Log in `work/invariants/check-prep.log.md`. Do not commit. Return a short summary.
