# Merge run 6 (WRITER decisions, WRITER-verify, v5.10)

Not committed. Cases 841 -> 841 (no new records; 131 records changed). Retired 47 -> 84 (+37), non-retired 794 -> 757 (755 hypothesis, 2 not-relevant status).

## Decisions (merge-decisions.json, key `skip_ops`; patch files untouched)

`apply_patches.py` gained a `skip_ops` decision (entries `{area, op, id, field?, reason}`; matched per patch file, logged under "Skipped ops (decisions.skip_ops)").
Skipped, all from WRITER.patch.jsonl: `retire` of EXT4-BLOCKMAP-022, EXT4-JOURNAL-040, EXT4-OWNER-005, EXT4-SUPER-004, EXT4-INODE-011 (WRITER-verify found a writer for each), and WRITER's `set EXT4-SUPER-004 interacts_with []` (WRITER-verify:24 restores `["EXT4-FEATURES-001"]` and was applied).
Invariant leads for the other half of a narrowed case:
- EXT4-SUPER-004 (verify keeps the feature-flags half; the other half is non-default `s_inode_size` / `s_first_ino` on revision 0): no rule existed. Added to WRITER.invariant-leads.jsonl: on revision 0 both fields are not read (EXT4_INODE_SIZE / EXT4_FIRST_INO, EXT2_INODE_SIZE / EXT2_FIRST_INO return 128 and 11). Sources read: ext4.h and ext2_fs.h.
- EXT4-INODE-011 (verify keeps the not-multiple-of-4 half; other half is i_extra_isize past the inode): already invariants EXT4-INV-INODE-003 (past the inode) and EXT4-INV-INODE-004 (multiple of 4); nothing added.

## Apply

Dry run: 3 patch files (WRITER, WRITER-verify, v5.10), new ids 0, conflicts between patches 0, retired now 37. `--apply --rebase` done. Ops (set/append/new/retire): WRITER 72/59/0/37, WRITER-verify 22/21/0/0, v5.10 4/27/0/0. `normalise_catalog.py`: `{}`.

## Anchor map

- `apply_map.py` gained `--decisions FILE` with actions `map` (replace the cases of every row of an item; `cases || reason` also replaces the reason) and `not-relevant` on existing rows. WRITER-map.tsv (62 items, 63 rows; EXT4_MMP_SEQ_MAX has two): 14 rows mapped to live cases, 49 not-relevant.
- The 5 rows that pointed only at earlier-wave retirements (merge6-map.tsv):
  - `DX_HASH_LAST` -> EXT4-CASEFOLD-016: ext4.h defines it as an alias of DX_HASH_SIPHASH, so the value is the siphash 6 form.
  - `EXT2_HASH_FLAG_INCOMPAT` -> not-relevant: bit 0 of `unused_flags` is written by no code (e2fsck rehash.c and the kernel store 0); only the refusal exists (invariant EXT4-INV-HTREE-007).
  - `EXT4_FT_MAX` (file-types and limits) -> not-relevant: compile-time bound 8, not stored; valid codes map through the EXT4_FT_* rows.
  - `ext4_super_block.s_encryption_level` -> EXT4-CRYPT-001: field is 0 on every written filesystem and sits beside `s_encrypt_algos`; a non-zero value is refused (EXT4-INV-SUPER-048).
- Scripted check: no other row maps only to retired cases. not-relevant rows 161 -> 213 (+52: 49 from WRITER-map, 3 here).

## Tool outputs

- lint-catalog.py: 0 problem(s) (it now flags null `since`).
- check_map.py: unmapped 0, missing case 0, no row 0, extra row 0, duplicate row 0; 1197 anchor items, 213 not-relevant, 841 cases.
- check_refs.py: RESULT: OK (841 cases).
- coverage.py: uncited rows 651, set aside 651, neither 0.
- `lint-catalog.py --final`: `--final` is not a flag of the script (it is ignored; output "0 problem(s)"). The flag that applies the final checks is `--proved`: 755 problem(s), every one "still a hypothesis after proving" (755 hypothesis cases; the 2 not-relevant cases and 84 retired are not flagged; no "without producible_by"). Not fixed (Phase 2 job).

## Checkpoints

99 change points (was 98), unparsed 0. Set: linux v2.6.28, v3.8, v3.16, v4.19, v5.10, v6.12; e2fsprogs v1.41.3, v1.42.4, v1.43.9, v1.45.0. Diff from {linux v2.6.28, v3.8, v3.16, v4.19, v5.10, v6.12; e2fsprogs v1.41.3, v1.43.9, v1.45.0}: added e2fsprogs v1.42.4, covering change-point indexes 5..15, 17, 20..26 (19). Reason: WRITER set EXT4-QUOTA-019 `written_by.to` to e2fsprogs v1.42.4 (past form v1.42..v1.42.4, change point [5] with QUOTA-001); no existing checkpoint lies inside that range. `checkpoints.json` rewritten by the script.
