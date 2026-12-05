# Unit: merge run 6 (writer decisions, verify, v5.10)

Include `_common.md`. Read `briefs/merge-run3.md`, `work/fix/merge5.log.md`, `work/fix/WRITER.log.md`, `work/fix/WRITER-verify.md`.
Same script, rules, checks. No commit.

Inputs: `work/fix/WRITER.patch.jsonl`, `work/fix/WRITER-verify.patch.jsonl`, `work/version/v5.10.patch.jsonl`.

1. Decisions (record in merge-decisions.json; do not edit patch files): skip WRITER's `retire` ops for EXT4-BLOCKMAP-022, -JOURNAL-040,
   -OWNER-005, -SUPER-004, -INODE-011, and its `set EXT4-SUPER-004 interacts_with []` op (verify restores it). Where verify narrows a
   case to one half (SUPER-004, INODE-011), the other half's rule goes to `work/fix/WRITER.invariant-leads.jsonl` if it is not there.
2. Dry run, `--apply --rebase`, `normalise_catalog.py`.
3. Anchor map: apply `work/fix/WRITER-map.tsv` (62 rows) through the map tooling. Then decide the 5 rows that point only at cases
   retired in earlier waves (`DX_HASH_LAST`, `EXT2_HASH_FLAG_INCOMPAT`, `EXT4_FT_MAX` (two lists), `ext4_super_block.s_encryption_level`):
   map to a live case whose structure has it, or `not-relevant` with a specific reason. Any other row that maps only to retired cases:
   same treatment. A field that real filesystems carry must map to a live case.
4. Run until clean: lint-catalog.py (now flags null `since`), anchors/check_map.py, check_refs.py, coverage.py. Then
   `lint-catalog.py --final` on cases.jsonl and report its full output (do not fix what it reports unless trivial; list it).
5. Rerun change_points.py; report checkpoint set and diff from {linux v2.6.28, v3.8, v3.16, v4.19, v5.10, v6.12; e2fsprogs v1.41.3,
   v1.43.9, v1.45.0}; for any new checkpoint list its change-point indexes.

Done: `work/fix/merge6.log.md`. Return a short summary: case counts (total / live / retired), not-relevant count, checkpoint diff,
`--final` output.
