# INTERACT-GROUPS log

Resource GROUPS: block group layout and descriptors (64bit desc size, meta_bg, flex_bg, sparse_super/sparse_super2, resize_inode reserved GDT, bigalloc cluster bitmaps, gdt_csum/metadata_csum descriptor checksums, 1 KiB blocks, MMP block and journal placement, orphan file).
Sources read on the pinned trees (cache on /mnt/c, not the WSL copy; no libclang used): e2fsprogs `lib/ext2fs/{closefs,alloc_sb,alloc_tables,initialize,res_gdt,rw_bitmaps,alloc_stats,csum,mmp,orphan,mkjournal}.c`, `misc/mke2fs.c` (refusals, table allocation), `resize/resize2fs.c` (adjust_fs_info), `e2fsck/super.c` (check_resize_inode); kernel `fs/ext4/balloc.c`, `super.c` (descriptor_loc, ext4_check_descriptors, count_overhead, group_desc_csum), `resize.c`.

Output: `INTERACT-GROUPS.patch.jsonl` (7 new records `NEW-INTERACT-GROUPS-001..007`, 2 `interacts_with` appends), `INTERACT-GROUPS.invariant-leads.jsonl` (1 lead). New records pass `lint-catalog.py` (0 problems) and all `interacts_with` IDs exist in cases.jsonl. `apply_patches.py` was not run (it writes cases.jsonl).

## Pair table

| Pair | Site | Result |
|---|---|---|
| meta_bg x sparse_super2 | closefs.c `ext2fs_super_and_bgd_loc2` (`new_desc_blk = group_block + has_super`), `ext2fs_bg_has_super` | NEW-INTERACT-GROUPS-001 (EXT4-GROUPS) |
| resize_inode x sparse_super2 | res_gdt.c `ext2fs_list_backups`; e2fsck `check_resize_inode`; kernel `ext4_list_backups` | NEW-INTERACT-GROUPS-002 (EXT4-RESIZE) |
| flex_bg x uninit_bg (group whose tables are in another group) | kernel `ext4_init_block_bitmap` (`ext4_block_in_group`); e2fsprogs `mark_uninit_bg_group_blocks` | NEW-INTERACT-GROUPS-003 (EXT4-BITMAPS) |
| flex_bg x uninit_bg (host group flags) | alloc_tables.c `ext2fs_allocate_group_table` (`ext2fs_bg_flags_clear`) | NEW-INTERACT-GROUPS-004 (EXT4-BITMAPS) |
| bigalloc x uninit_bg | kernel `ext4_init_block_bitmap` (`ext4_num_base_meta_clusters`, `EXT4_B2C`) | NEW-INTERACT-GROUPS-005 (EXT4-BITMAPS) |
| bigalloc (1 KiB) x resize_inode | res_gdt.c `sb_blk`; e2fsck `pblk++` | NEW-INTERACT-GROUPS-006 (EXT4-RESIZE) |
| bigalloc x flex_bg | alloc_tables.c (block-granular allocation), mke2fs.c `ext2fs_convert_subcluster_bitmap`, kernel `count_overhead` comment | NEW-INTERACT-GROUPS-007 (EXT4-BIGALLOC) |
| meta_bg x 64bit / s_desc_size | `EXT2_DESC_PER_BLOCK`, kernel `s_desc_per_block` in `descriptor_loc`, `ext4_bg_num_gdb_meta` | existing EXT4-GROUPS-020 (dpb in its effect) and -011 (desc_size 1024); the link GROUPS-020 <-> GROUPS-009 was missing: appended both ways |
| meta_bg x 1 KiB | kernel `descriptor_loc` (`has_super++` when first_data_block 0), closefs.c | EXT4-GROUPS-023, EXT4-BIGALLOC-012 (links present) |
| meta_bg x sparse_super off | closefs.c | EXT4-GROUPS-025 |
| meta_bg x flex_bg | alloc_tables.c skips used blocks | EXT4-GROUPS-024 |
| meta_bg x resize_inode | mke2fs.c PRS refusal; kernel `ext4_resize_fs`; e2fsck `PR_0_DISABLE_RESIZE_INODE` | EXT4-RESIZE-006 (past form) and invariant EXT4-INV-SUPER-016; no new case |
| meta_bg (s_first_meta_bg > 0) x reserved GDT | kernel `ext4_num_base_meta_blocks` adds `s_reserved_gdt_blocks` in the old-style region; e2fsprogs `ext2fs_super_and_bgd_loc2` uses `s_first_meta_bg` only | reachable only with resize_inode set, which RESIZE-006 covers; the two drivers' layouts differ there (see "for other resources") |
| resize_inode x non-sparse | mke2fs.c refuses ("reserved online resize blocks not supported on non-sparse filesystem"; refusal present since the resize inode patch d323f8fb, 2004-12); kernel `ext4_list_backups` handles it | no case (no driver writes it); lead in INTERACT-GROUPS.invariant-leads.jsonl |
| resize_inode x 64bit / 1 KiB (reserved count) | initialize.c `calc_reserved_gdt_blocks` | no on-disk form change, only the count value: EXT4-RESIZE-002, -004, -007 |
| uninit_bg (crc16) x 64bit | kernel `ext4_group_desc_csum` (crc16 continues past bg_checksum only with 64bit) | EXT4-CSUM-003 |
| uninit_bg x metadata_csum (both set) | mke2fs.c clears gdt_csum; kernel `ext4_init_metadata_csum` warning, metadata_csum branch wins | EXT4-CSUM-006 |
| metadata_csum x s_desc_size | kernel hashes `s_desc_size - offset` bytes | EXT4-CSUM-005 |
| sparse_super2 x BLOCK_UNINIT on a backup group | kernel commit 1beeef1b5643 (v3.16) | no case: mke2fs flags only groups with no superblock/descriptor blocks (initialize.c `numblocks == 0`); `ext2fs_set_gdt_csum` flags only fully free groups; resize2fs `adjust_fs_info` sets the flag then `ext2fs_block_alloc_stats2` clears it for a group with a superblock or descriptor copy (alloc_stats.c:78); the kernel online resize that could leave it is refused on sparse_super2 since v5.14 (EXT4-GROUPS-005 note). Only a pre-v5.14 kernel resize writes it |
| flex_bg x RAID stride | alloc_tables.c `if (fs->stride && !flexbg_size)` | no on-disk effect: stride is ignored under flex_bg (EXT4-GROUPS-031 requires ^flex_bg) |
| sparse_super2 x flex_bg | alloc_tables.c FIXME comments (backup descriptors not considered) | no on-disk effect beyond EXT4-GROUPS-015/-005 |
| sparse_super2 x last partial group | initialize.c drops a last group smaller than overhead + 50 blocks, overhead depends on `has_bg` | creator-side sizing rule; the result is an ordinary smaller filesystem (EXT4-GROUPS-026/-027) |
| 1 KiB x bigalloc | kernel `ext4_feature_set_ok`, `ext4_check_geometry` | EXT4-BIGALLOC-005 |
| 1 KiB x resize_inode cap | `calc_reserved_gdt_blocks` cap `EXT2_ADDR_PER_BLOCK` | EXT4-RESIZE-004 |
| 1 KiB x orphan file | `EXT4_MAX_ORPHAN_FILE_SIZE`, entries per block | EXT4-ORPHAN-009, -018 (links to BLOCKSIZE-001 present) |
| MMP block placement x flex_bg / bigalloc / 1 KiB | mmp.c `ext2fs_mmp_init`: `ext2fs_alloc_block2(fs, 0, ...)`, first free block; kernel reads `s_mmp_block` as an absolute number | no on-disk effect on reading: the field is an absolute block address wherever it lands. Under bigalloc the allocation takes a whole cluster; nothing else changes |
| journal placement x flex_bg | mkjournal.c `get_midpoint_journal_block` (picks a group by free count, flex-aware) | no on-disk effect: the journal is found through `s_journal_inum` and the inode's extents; goal choice only |
| orphan file x bigalloc / placement | orphan.c `ext2fs_create_orphan_file`: ordinary inode from `ext2fs_new_inode`, blocks by `ext2fs_block_iterate3` append | EXT4-ORPHAN-010 already links BIGALLOC-001; no group-layout effect |
| flex_bg x bigalloc x BLOCK_UNINIT free counts | alloc_tables.c lowers `bg_free_blocks_count` per block | creator-side bookkeeping, final counts come from mke2fs's later summary pass (not read); not recorded |

## Not settled (left out of the records)

- NEW-INTERACT-GROUPS-006: for backup groups j above 0 on a bigalloc 1 KiB filesystem, `ext2fs_create_resize_inode` and `check_resize_inode` expect the reserved GDT block of group j at (group 0's block) + j * `s_blocks_per_group`, while `ext2fs_super_and_bgd_loc2` puts group j's superblock at j * `s_blocks_per_group` (the `group_block = 1` adjustment applies to group 0 only) and so the reserved blocks of group j start one block earlier than that formula. Not decidable from the source alone; the record states group 0 only. Phase 2 can read the real image.
- Where `s_first_meta_bg > 0` together with `s_reserved_gdt_blocks > 0`, the kernel (`ext4_num_base_meta_blocks`) and e2fsprogs (`ext2fs_super_and_bgd_loc2`, `ext2fs_reserve_super_and_bgd`) compute different numbers of blocks at the start of the old-style groups.

## Findings in existing records (not patched, belong to other workers)

- EXT4-BITMAPS-010 logical_effect says the synthesised bitmap must mark "those of other groups hosted here under flex_bg". Neither reader does that: the kernel `ext4_init_block_bitmap` marks the group's own descriptor locations only when they lie in the group, and e2fsprogs `mark_uninit_bg_group_blocks` marks group i's own tables; a group that hosts other groups' tables is not BLOCK_UNINIT (NEW-INTERACT-GROUPS-004). Its notes also say resize2fs `adjust_fs_info` sets BLOCK_UNINIT on groups with backups; the same function reserves the superblock with `ext2fs_block_alloc_stats2`, which clears the flag (alloc_stats.c:78). The kernel online resize path (`ext4_setup_next_flex_gd`) does leave BLOCK_UNINIT on a backup group.
- EXT4-RESIZE-009 and EXT4-GROUPS-005 already state the kernel's sparse_super2 resize refusal; NEW-INTERACT-GROUPS-002 refers to it.

## For other resources

- `s_overhead_clusters` (SUPER): computed by kernel `count_overhead` from bigalloc + flex_bg + journal layout; shared by bigalloc, flex_bg, journal.
- Resize (RESIZE): resize2fs `adjust_fs_info` moves `s_backup_bgs[1]` to the new last group when growing a sparse_super2 filesystem and `clear_sparse_super2_last_group` removes the old copy; stale old-last-group backups are a RESIZE-015 style form.
- Orphan file size under bigalloc and 1 KiB blocks: ORPHAN-010, -018 (already linked).
