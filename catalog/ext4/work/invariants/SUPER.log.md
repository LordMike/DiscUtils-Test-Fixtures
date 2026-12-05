# SUPER invariants log

Read: assign.tsv rows for SUPER (234 primary plus 11 tests with SUPER as second area = 245), kernel fs/ext4/super.c (ext4_load_super, ext4_check_feature_compatibility, ext4_feature_set_ok, ext4_block_group_meta_init, ext4_handle_clustersize, ext4_check_geometry, ext4_group_desc_init, ext4_inode_info_init, ext4_hash_info_init, ext4_setup_super, ext4_init_metadata_csum), mmp.c, resize.c, ioctl.c; e2fsprogs e2fsck/super.c (check_super_block, check_resize_inode), e2fsck/unix.c MMP and feature paths, lib/ext2fs/openfs.c, lib/ext2fs/mmp.c, and the test scripts/expects cited.
Scratch: scratchpad subfolder `SUPER` (inv.py, map.py), WSL copy not used (git log -S and greps on the Windows cache).

Output: 47 invariants, all 245 items mapped (62 to invariants, 183 set aside), lint clean.

## Set aside (for review)
- 112 e2fsprogs tests that exercise tool behaviour (u_* e2undo, m_* mke2fs, r_* resize2fs, t_* tune2fs, i_*, d_*, j_*) with no violated superblock rule; reasons per row in the map.
- Resize request validation (verify_group_input and the ext4_group_add/extend/resize_fs argument checks): validate an ioctl request, not stored structures.
- Error-code plumbing rows in super.c (EFSCORRUPTED/EFSBADCRC translation, ext4_handle_error), forced shutdown, kmmpd runtime rows.
- PR_0_NO_FRAGMENTS and PR_0_BLOCKS_PER_GROUP: defined in problem.c, no call site in e2fsck v1.47.4.
- PR_1_TREAT_AS_DIRECTORY: inode-level, assigned to SUPER by name; belongs to INODE/DIR.
- PR_0_SB_CORRUPT, PR_0_OPEN_FAILED: wrapper messages for open failures.

## Class not settled
- EXT4-INV-SUPER-010: the kernel refuses only first_data_block 0 with 1 KiB blocks; e2fsck aborts on any mismatch, without a fix. Classed strict.
- EXT4-INV-SUPER-013: only e2fsck checks s_r_blocks_count, and it aborts without a fix; the kernel carries on. Classed lenient.
- EXT4-INV-SUPER-025, -027, -028: the kernel refuses only read-write mounts; a read-only mount is tolerated. Classed strict.
- EXT4-INV-SUPER-026 (unsupported compat bits): the kernel tolerates, e2fsck refuses without a fix. Classed lenient.
- EXT4-INV-SUPER-040, -041 (MMP magic and checksum): kernel refuses read-write mounts, e2fsck repairs without data loss. Classed strict by the kernel.

## Notes
- Cases missing from cases.jsonl (SUPER-012..014, 050..052, 056, 057) were not referenced.
- Since values: INV-003/004 cite the bigalloc commit 281b59959707 (v3.2-rc1), which first added the cluster checks (the non-bigalloc size mismatch was then a warning, now -EINVAL; when it became an error was not traced). INV-005 cites the older v2.6.28 form of the blocks-per-group bound only. INV-035 (hash default) cites a2187431c395, a message fix; the commit that introduced the `s_def_hash_version` bound was not found. INV-036 `since` is the e2fsck commit; the kernel's `s_want_extra_isize` bound commit was not traced (9803387c55f7 v5.5-rc3 is a mount-option fix, not cited). INV-010 and INV-014 e2fsck-only forms are cited at v1.41.3 (2008-10-12). INV-041 cites the metadata_csum introduction for the MMP checksum; the MMP checksum commit itself was not traced.
- Disagreements between versions: MMP interval floor, sequence domain (MMP-005, MMP-007, MMP-008) are runtime/state behaviour, not written as invariants.
- Not written (outside my list, other owners): PR_0_64BIT_WITHOUT_EXTENTS (EXTENTS), PR_0_DIRHASH_HINT (HTREE), group descriptor rules (GROUPS).
