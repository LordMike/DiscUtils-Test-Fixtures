# EXTENTS invariants log

Output: EXTENTS.jsonl (30 invariants), EXTENTS.map.tsv (211 rows: 79 mapped, 132 set aside). Lint clean.
Scratch scripts: the scratchpad subfolder EXTENTS (g0-g2.py, map.py).

## Read
Linux v7.3: fs/ext4/extents.c (header checks, ext4_valid_extent*, find_extent, map_blocks, binsearch, csum), ext4_extents.h, block_validity.c, indirect.c (get_branch, free_data, ind_map_blocks), inode.c (__check_block_validity, __ext4_iget block validation, ext4_map_blocks, ext4_inode_is_fast_symlink, ext4_getblk), namei.c (read_dirblock), dir.c (readdir hole), super.c/ext4.h (block_validity default, feature_set_ok, RO_COMPAT_SUPP).
e2fsprogs v1.47.4: e2fsck/pass1.c (scan_extent_node, check_blocks_extents, process_block, process_bad_block, mark_block_used, extent flag checks), pass1b.c (pass1d, dup passes), problem.c entries, super.c (64bit), lib/ext2fs/extent.c (header_verify, extent_get, max_extent_depth), debugfs set_fields.c and debug_cmds.ct, tests expect files (f_extents, f_extents2, f_ext_zero_len, f_extent_too_deep, f_eofblocks, f_uninit_ext_past_eof*, f_holedir3, f_extent_interior_start_lblk, f_shared_blocks_ok, f_badcluster).
`since` values come from git log -S and git tag --contains in the cache clones (kernel-history / e2fsprogs-history entries in `source`).

## Class decisions where kernel and e2fsck differ
- 006 (eh_max >= capacity - 2): kernel accepts, e2fsck clears (data loss): strict by the checker.
- 016, 019: kernel refuses, e2fsck repairs harmlessly: strict by the kernel.
- 017, 018: only e2fsck checks, fix discards the extent: strict by the checker.
- 004: only e2fsck bound (rebuild is lossless), kernel allows up to 5: lenient.

## Class not settled
- 022 (EXTENTS_FL missing with a valid header): lenient from the e2fsck fix; the kernel has no check and reads the i_block as a block map, so what a lenient reader does is not settled by the references.
- 025 (unwritten extents in a directory): lenient from the e2fsck fix; kernel behaviour for such directory blocks was not read (ext4_ext_handle_unwritten_extents lookup path).
- 028 (self-referencing indirect block): strict by the loop rule; the only kernel site is the truncate path.

## Notes
- PR_1_BLOCK_OVERLAPS_METADATA is defined but emitted nowhere in e2fsprogs v1.47.4; set aside.
- Kernel block-map checks: ext4_ind_check_inode covers i_block[0..11] only; i_block[12..14] get the upper-bound test in ext4_get_branch (key > blocks count, not >=).
- Kernel system-zone check is on by default (noblock_validity turns it off), so 013 is strict for a default mount.
- Directory block 0 hole (kernel namei.c read_dirblock) belongs to the DIR worker; not duplicated here.
- Bigalloc rule "bigalloc requires extents" (super.c ext4_feature_set_ok) and "block-mapped inode on bigalloc" (e2fsck message in f_badcluster) belong to SUPER/BIGALLOC workers.
- No unverified version claims; nothing added to ledger-candidates.
- Shared /tmp/w was never used. No scratch script from the scratchpad root was run; g0/g1 were moved into the EXTENTS subfolder before first run.
