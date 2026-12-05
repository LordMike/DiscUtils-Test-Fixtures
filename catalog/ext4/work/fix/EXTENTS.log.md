# wave 2 fix: EXTENTS, BLOCKMAP, SPARSE

Self-check: patch applied to a scratch copy, lint run on it for EXT4-EXTENTS/BLOCKMAP/SPARSE (including the four new records): clean.
Lint hits in the original that are mine: BLOCKMAP-001/002 ("Since unknown"), -016, -021, -022 (forecasts), EXTENTS-021 ("Since unknown"). All fixed. The `since`/`requires` lint hits belong to the since worker and were not touched.

## Items
- BLOCKMAP-023 vs chattr man page: settled from `ext4_ioctl_setflags` (EXT4_EXTENTS_FL is in EXT4_FL_USER_MODIFIABLE; a changed flag calls `ext4_ext_migrate` / `ext4_ind_migrate`) and `ext4_ind_migrate` preconditions. Man page limits the tool, the ioctl accepts the clear. Notes rewritten, man page cited.
- Forecasts removed from BLOCKMAP-016/021/022 notes, BLOCKMAP-016/022 trigger, EXTENTS-008 trigger, EXTENTS-015 notes. Replaced by what the source does (`all_zeroes` in `ext4_ind_remove_space`, `ext4_max_bitmap_size`, `ext4_mb_use_preallocated`).
- Splits: EXTENTS-003 -> 003 (2 or 3 extents) + NEW-EXTENTS-001 (root full, 4); EXTENTS-008 -> 008 (depth 3 and 4) + NEW-EXTENTS-002 (depth 5, EXT4_MAX_EXTENT_DEPTH, cited to ifork.rst); EXTENTS-020 -> 020 (short extent in a cluster) + NEW-EXTENTS-003 (mid-cluster start) + NEW-EXTENTS-004 (two extents in one cluster). New records copy requires/excludes/since/written_by from their parent; proof/trigger rewritten.
- Variants: block size (1024/2048/4096) on BLOCKMAP-006 and -007, whose boundary block numbers depend on N. Not added to 002-004, 020 (ranges per block size are in notes; 020 requires 1 KiB).
- Duplicates: none found in my area (SPARSE-004 vs EXTENTS-001 differ by i_size; BLOCKMAP-017 reaches the forms of 009/012/013 by punching and stays as the FALLOC_FL_PUNCH_HOLE mapping).
- Case vs invariant: none retired. BLOCKMAP-016 (empty indirect block) breaks no rule, kept as a case.
- No invariant leads written. The notes' EXTENTS-022/-025/-028 invariant-class items belong to the invariants step.

## Ledger (all in EXTENTS.ledger.jsonl)
- metadata_csum extent tail row: verified; kernel v3.5-rc1 (7ac5990d5a3e), e2fsprogs v1.43 line (41275efe). The remembered "Linux 3.18" was wrong.
- eh_max-below-capacity row: verified, but the "older kernels wrote it" claim is unsupported: no writer in v7.3 or v1.47.4 except kernel `AGGRESSIVE_TEST` builds; e2fsprogs has accepted capacity-2 since 3eb07f64 (v1.41-WIP-0427). Row rewritten to that, kind tool-only.
- FALLOC_FL_WRITE_ZEROES row: verified, v6.17-rc1 (f4265b8d32c4).
- EXT4_IOC_MIGRATE row: kernel version added, v2.6.25-rc1 (c14c6fd5c56a).
- ext3 indirect-block placement row (no case, no version): replaced by a v7.3 statement that it is an allocator choice, not format.
- a985e07c2645 row (031/032): no separate past-form case. Before it, `ext4_split_extent_at` (EXT4_EXT_MAY_ZEROOUT, v3.0-rc1) zero-filled for unwritten extents only and left one written extent with stored zeros: same on-disk shape as 032. 031 (written to unwritten) is new in v7.0-rc1.

## Not settled / for other workers
- EXTENTS-032 has `since` v7.0-rc1, but the same shape was written from v3.0-rc1 (47ea3bb59cf4). The since worker should reconsider.
- EXTENTS-005 `since`/`written_by.from` is e2fsprogs 1.43; the kernel side is v3.5-rc1 (citation appended to source, fields not changed).
- Version citation for `eh_max < capacity` writers other than AGGRESSIVE_TEST builds: none found.
