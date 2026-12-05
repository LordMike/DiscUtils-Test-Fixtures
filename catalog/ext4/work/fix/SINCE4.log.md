# SINCE4: last `since` traces (EXTENTS-031/032, bigalloc and 64bit rows citing only an e2fsck bugfix line)

Output: work/fix/SINCE4.patch.jsonl (47 ops: 3 `set since`, 44 `append source`). cases.jsonl not touched by this unit's tracing; the rebase run applies it.
Method: `git log -S`, `git describe --contains`, `git tag --contains`, `git show <tag>:<path>` in the cache (linux v7.3, e2fsprogs v1.47.4, full clones). Generator and why text: scratchpad REBASE/gen.py.
Rule: since = earliest release, kernel or tool, that writes the form on disk.

## Values
| Item | Was | Now | Basis |
|---|---|---|---|
| EXTENTS-031 | v3.0 | v7.0-rc1 (normalised to v7.0 by the merge script) | Before a985e07c2645 (v7.0-rc1~127^2~2) ext4_split_convert_extents set EXT4_EXT_MAY_ZEROOUT only for EXT4_GET_BLOCKS_UNWRIT_EXT / EXT4_GET_BLOCKS_CONVERT (unwritten to written); the CONVERT_UNWRITTEN branch set only EXT4_EXT_DATA_ENTIRE_VALID1, and ext4_split_extent_at has BUG_ON for a written extent with MAY_ZEROOUT. Commit message: "written to unwritten: Zeroout only the mapped range". The EXTENTS worker's written_by.from v7.0-rc1 agrees. |
| EXTENTS-032 | v3.0 | <= v2.6.28 | v2.6.28 ext4_ext_convert_to_initialized: on -ENOSPC from ext4_ext_insert_extent it calls ext4_ext_zeroout on the whole original extent and stores it initialized (5 sites). Same on-disk shape (one written extent, stored zeros outside the written range). 47ea3bb59cf4 (v3.0-rc1) and a985e07c2645 only moved the code. |
| BIGALLOC-001..007, -010, GROUPS-038 | e2fsprogs v1.42 (kept) | e2fsprogs v1.42 | c6ed60cd "mke2fs: support creating bigalloc file systems" (first contained in v1.42): -C option, s_log_cluster_size default block+4, first data block 0 when cluster log non-zero, block count masked to a cluster, fix_cluster_bg_counts, ratio 1 accepted; RELEASE-NOTES at tag v1.42 names bigalloc. Kernel bigalloc is v3.2 (281b59959707, 2012-01-04), after v1.42 (2011-11-29). Per-case: 001 b12a0bc3 (16 blocks default), 003 v1.42 mke2fs has no 16x warning (that is v1.46.4), 004 v1.42 EXT2_MAX_CLUSTER_LOG_SIZE 29, 005 25567a7b (1 KiB blocks), 006 94968e74 (cluster bitmaps). |
| EXTENTS-020/-035/-036 | e2fsprogs v1.42 (kept) | e2fsprogs v1.42 | 8e8a190f "teach ext2fs_bmap2() about bigalloc" (implied_cluster_alloc, v1.42); 020 also b2e6c86d. Writer is the libext2fs mapping used by debugfs/e2fsck/resize2fs; mke2fs -d is later. |
| INODE-026 | e2fsprogs v1.42 (kept) | e2fsprogs v1.42 | b2e6c86d (ext2fs_iblk_* multiply by EXT2FS_CLUSTER_RATIO, v1.42 i_block.c). |
| GROUPS-009, SUPER-060 | e2fsprogs v1.42 (kept) | e2fsprogs v1.42 | 02d6f47e "mke2fs: Fix up mke2fs to be able to make 64-bit file systems" (v1.42); v1.42 initialize.c sets s_desc_size 64; v1.41.14 initialize.c has no INCOMPAT_64BIT; kernel has no mkfs. |
| XATTR-024 | e2fsprogs v1.42 | v3.9-rc1 (normalised to v3.9) | Case requires bigalloc and says the xattr block is charged as one cluster. Kernel v3.2-v3.8 charged one block (dquot_alloc_block(inode, 1)); 1231b3a1eb57 (v3.9-rc1~64^2~2) charges EXT4_C2B. libext2fs has no xattr block writer before 2077c208 (v1.43); accounting fix 6eae35c0 is v1.43.5. The v1.42 RelNotes line cited before is an e2fsck bugfix. |

## Checked, no op needed
QUOTA-005/-011/-016/-019 (v1.42) already cite commits (f239fefc, 624e4a64 first contained in v1.42, quota RelNotes); QUOTA-001..003 done in SINCE3. RESIZE-007, SUPER-061 cite 493024ea (v1.42). v1.42.x rows (GROUPS-005..007, -018, -019, SUPER-058, OWNER-008) cite commits and were not reopened.

## Not resolved / for the coordinator
- XATTR-024 merges several forms (notes mention SYMLINK-008 non-bigalloc fast symlink with xattr block, i_blocks = blocksize/512, which is much older). I took the case's requires (bigalloc) and name (one cluster) as the form. If the case should cover the non-bigalloc one-block form, since is "<= v2.6.28".
- EXTENTS-032: written_by.from stays v7.0-rc1 (EXTENTS worker); since is now <= v2.6.28. Same pattern as EXTENTS-027 (since <= v2.6.28, from v3.7-rc1) left by SINCE3.
- BIGALLOC-004 written_by.from is null; not touched.
