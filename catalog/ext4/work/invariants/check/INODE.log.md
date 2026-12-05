# INODE check log

Sources read from the Windows-mount cache (linux v7.3, e2fsprogs v1.47.4); no libclang scan, no WSL copy needed.
Read: inode.c (__ext4_iget, __ext4_get_inode_loc, _noio, __ext4_expand_extra_isize, ext4_inode_blocks), super.c (root/journal/quota iget),
orphan.c, ialloc.c ext4_orphan_get, block_validity.c, ext4.h (ext4_isize, ext4_decode_extra_time, ext4_get_maxbytes), namei.c ext4_inc_count;
e2fsck pass1/pass2/pass3/pass4, problem.c, lib/ext2fs inode.c and csum.c.

Judgement calls:
- 005: e2fsck has two fixes (csum recompute: no loss; garbage clear: discards). Recorded the csum recompute; class is strict from the kernel either way.
- 006: root with i_links_count 0 is skipped before inode_used_map is marked, so pass 3 allocates a new root; old root dir content is not kept. Recorded fix-discards-data; class strict from the kernel anyway.
- 008: kernel refuses only for the root inode; other zero-block directories are not checked on read.
- 011: kernel i_dtime-as-orphan-link check (ext4_orphan_get) is a different condition (chain walk at mount); not used for the class.
- 023: no e2fsck site cited; my reading of check_blocks bad_size 4/6 (EXT2_I_SIZE is unsigned) is recorded as fix-no-data-loss. Class unaffected.
- 035: kernel errors the iget; orphan cleanup stops, mount continues. No e2fsck site found (searched problem.h symlink codes, pass1 symlink checks, grep of orphan). Recorded e2fsck_action none.
- 041: kernel check applies only with metadata_csum and without dir_index; flag test is not restricted to directories.
- 045, 046: no kernel site cited; kernel_action none-on-read (I did not find a read-path check; namei.c ext4_append is write-only). Class strict from e2fsck discarding.
- 019/020: the device-inode test returns 0 on INDEX_FL/EXTENTS_FL; the i_block[4..] test applies only when immutable/append is set.
- 013/014: clearing the bad-block inode discards the bad-block list.
- Unresolved: none.
