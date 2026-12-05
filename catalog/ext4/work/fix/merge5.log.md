# Merge run 5 (round-2 settle R2-JSD/XNS/CILS/ITEI, v3.16 delta)

Not committed. Per-op detail is in `merge.log.md`. Cases 838 -> 841 (3 new records, 77 records changed or added); non-retired 794.

## Ops per input file (read; changed in brackets)

| File | set | append | new | retire |
|---|---|---|---|---|
| settle/R2-CILS | 31 (31) | 9 (9) | 1 | 4 |
| settle/R2-ITEI | 20 (20) | 0 | 1 | 0 |
| settle/R2-JSD | 26 (26) | 0 | 0 | 0 |
| settle/R2-XNS | 20 (19) | 0 | 1 | 0 |
| version/v3.16-delta | 0 | 12 (12) | 0 | 0 |

Conflicts between patches: 0. Dry run first, then `--apply --rebase` (sets before appends). Decisions file unchanged.

## New IDs and cut-off rule

- NEW-SETTLE-CILS-001 -> EXT4-CRYPT-042 (encrypt bit with `s_encrypt_algos` zero, set on a read-write `test_dummy_encryption` mount; kernel v4.1..v5.18): kept.
- NEW-SETTLE-ITEI-001 -> EXT4-INLINE-039 (inline regular file under a DAX directory, kernel v5.8..v5.12): kept.
- NEW-SETTLE-XNS-001 -> EXT4-EAINODE-021 (EA inode hash in `i_atime` without clamp, kernel v4.13..v5.3): kept.
All three have kernel writers after v2.6.28, so none is out of scope; nothing dropped.

## Retirements (all four from R2-CILS, "defined, never written by kernel or e2fsprogs")

EXT4-FEATURES-015, EXT4-FEATURES-016, EXT4-SUPER-082, EXT4-SUPER-083.

## Anchor map (edited in place with a script; `work/map/map-decisions.tsv` not used)

- `not-relevant` ("defined, never written by kernel or e2fsprogs"): `EXT4_FEATURE_RO_COMPAT_REPLICA`, `e2p:replica`, `ext4_super_block.s_snapshot_inum`, `.s_snapshot_id`, `.s_snapshot_r_blocks_count`, `.s_snapshot_list`, `.s_lpf_ino` (7 rows; not-relevant total 154 -> 161).
- `EXT2_FEATURE_COMPAT_EXCLUDE_BITMAP` and `e2p:snapshot_bitmap`: FEATURES-015 dropped, FEATURES-007 kept.
- `EXT4_REPLICA_INO` keeps EXT4-SPECIALINO-009 (not in the list; untouched).
- FEATURES-007 (lazy_bg 0x40): NO automatic writer. `written_by.option` is `debugfs feature lazy_bg`, trigger is debugfs; the e2fsprogs citations are definitions (ext2_fs.h, feature.c), e2fsck's feature word and RelNotes v1.39 (feature added "for testing purposes"). Reported, not changed.

## Coverage side effect

R2-XNS replaced the XATTR-024 source list and dropped its only citation of `e2fsprogs doc/RelNotes/v1.36.txt`; coverage.py then reported it "neither cited nor set aside". I appended a row to `catalog/ext4/sources-skipped.tsv` (reason: released 2005, before the cut-off, resize_inode support and tool changes, no case cites it after XATTR-024). Read the file to write the reason; revisit if you want it read as a cited source instead.

## Tool outputs (final state)

- `normalise_catalog.py`: `{}` (no change).
- `lint-catalog.py catalog/ext4/cases.jsonl`: 0 problem(s).
- `anchors/check_map.py`: unmapped 0, missing case 0, no row 0, extra row 0, duplicate row 0; 1197 anchor items, 161 not-relevant, 841 cases.
- `check_refs.py`: RESULT: OK (841 cases).
- `coverage.py`: uncited rows 651, set aside 651, neither 0.

## Writer audit (`work/fix/writer-audit.tsv`)

564 of 794 non-retired cases have `written_by.from` null. Classification is from the case record only (`written_by.option`, trigger, notes, name), not re-derived from the source: yes 495, no 53, unclear 16.
- yes: option names mke2fs/tune2fs/e2fsck/resize2fs/mount/kernel/ioctl/chattr/fallocate, or the option is null and the trigger is an ordinary operation (mkfs, mount, touch, setfacl, chown, fsync, crash).
- no: option is debugfs-only (set_super_value, set_inode_field, feature, set_mmp_value), or the trigger says crafted/by hand/not written by the kernel (list in the TSV evidence column; includes JOURNAL-022, -040, -042, TIME-007, -021, EXTENTS-009, -010, XATTR-014, EAINODE-009, INODE-037, CASEFOLD-026, -027, SPECIALINO-018, CSUM-006, INLINE-018).
- unclear: SUPER-004, -025, -042, -065, -071, FEATURES-006, TIME-017, -018, -019, -025, -030, XATTR-009, -011, EXTENTS-008, -034, RESIZE-019.
- 389 of the 564 have `since` "<= v2.6.28"; JOURNAL-046 has `since` null (negative case).
- Note: some "yes" rows are classified yes only because the trigger names a tool; the record's citations were not rechecked.

## Checkpoints (`python tools/corpus/common/change_points.py --catalog catalog/ext4`)

98 change points (was 95), unparsed 0. Checkpoints 9: linux v2.6.28 (cut-off), v3.8, v3.16, v4.19, v5.10, v6.12; e2fsprogs v1.41.3 (cut-off), v1.43.9, v1.45.0.
Diff from {linux v2.6.28, v3.8, v3.16, v4.19, v5.15, v6.12; e2fsprogs v1.41.3, v1.43.9, v1.45.0}: linux v5.15 replaced by v5.10; nothing else changed. Reason: INLINE-039's older form was written v5.8..v5.12, which v5.15 is outside; v5.10 sits inside it (and inside the other new ranges' coverage). New checkpoint v5.10 covers change-point indexes 71..89, 91..97 (26).
`checkpoints.json` rewritten by the script.
