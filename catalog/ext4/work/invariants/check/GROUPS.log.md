# inv-check GROUPS log

Sources read from the Windows-mount cache (v7.3 kernel, v1.47.4 e2fsprogs); no libclang.

Judgement calls (for review):
- 004: ext4_check_descriptors exempts read-only mounts for overlaps, but ext4_setup_system_zone (block_validity default on) fails the mount for all mounts, so refuse-mount.
- 006: refuse-rw-only; class follows PR_0_GDT_CSUM (flags cleared, count zeroed, checksum rewritten: no data lost) -> lenient.
- 009, 010: no group-0-specific e2fsck code found (searched e2fsck/*.c and lib/ext2fs/rw_bitmaps.c for UNINIT); e2fsck_action none; kernel acts on bitmap load only (alloc) -> lenient by the orchestrator reading.
- 014: the cited e2fsck site does not test the condition; e2fsck_action none; kernel lazy-init only -> lenient.
- 021, 023, 026, 027: packets cite no kernel site; recorded none-on-read from the e2fsck-only citation plus a grep of ialloc.c uses (026, 027); 021 and 023 not searched in the kernel.
- 030: cited kernel sites check a different condition (bitmap overflow on BLOCK_UNINIT init; bigalloc overhead log). Real check is super.c ext4_check_geometry (reserved_gdt_blocks > blocksize/4, mount fails). Class strict from that site. e2fsck: check_super_value aborts (report-only).
- 031: cited site only covers the journal inode at mount; read path for other inodes goes through ext4_valid_extent. e2fsck at the cited site only reports; pass 1b not read, so report-only.
- 034: e2fsck clears an indirect reference of the bad-block inode, dropping all entries below it; recorded fix-discards-data (the entries are not file data, so this is a judgement) -> strict.
- 036: no kernel check found; searched extents.c/inode.c/mballoc.c/super.c by grep for alignment terms only. e2fsck fix per prompt text 'Will fix in pass 1B' (pass1b clone_file exists; not read in full).
- 020: a draft ref to mballoc.c line 6844 was dropped; it is ext4_group_add_blocks (resize), not the free path.
- Kernel paths: bitmap reads (block/inode) are recorded as alloc (they are reached from allocation, freeing and orphan lookup); ext4_error follows the errors= mount option (remount-ro by default) but is recorded as error-return.
