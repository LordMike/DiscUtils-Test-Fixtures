# INTERACT-IBLOCK: features that share the 60-byte inode i_block area

Sources read (pinned trees; WSL copy ~/csrc for grep, Windows cache for git history): linux v7.3 fs/ext4/{inode.c (ext4_inode_is_fast_symlink, __ext4_iget, ext4_do_update_inode, ext4_setattr, ext4_should_use_dax, ext4_change_inode_journal_flag), ialloc.c (__ext4_new_inode), namei.c (ext4_symlink), symlink.c, inline.c (destroy/convert/prepare), extents.c (ext4_ext_tree_init), ioctl.c (setflags, dax_compatible, swap_inode_boot_loader), verity.c, crypto.c, migrate.c, fast_commit.c (snapshot_inode, replay_inode), ext4_jbd2.c/.h, super.c, ext4.h}; e2fsprogs v1.47.4 lib/ext2fs/{symlink.c, valid_blk.c}, e2fsck/pass1.c (check_device_inode, check_symlink). Git history: e65187e6d0d5, 4811d9929cda, 90c764b4b7f6, 8016e29f4362, 3c47d54170b6.

Result: 4 new cases (NEW-INTERACT-IBLOCK-001..004), 10 interacts_with appends, 1 invariant lead. Lint of the new records: 0 problems.

## Pair table

| Pair (features sharing i_block) | Site | Result |
|---|---|---|
| fast symlink x extents feature (header written by tree init, then target copied over it) | ialloc.c __ext4_new_inode (ext4_ext_tree_init for S_ISLNK), namei.c ext4_symlink (memcpy len bytes) | NEW-INTERACT-IBLOCK-001 (byte 4 = 0x04 after the NUL for 1-3 byte targets) |
| fast symlink x EXTENTS_FL left set | namei.c ext4_symlink clears it; e2fsck check_symlink rejects | EXT4-SYMLINK-011 (retired, invariant EXT4-INV-EXTENTS-023) |
| fast symlink x external xattr block | inode.c ext4_inode_is_fast_symlink (ea_blocks); valid_blk.c heuristic | EXT4-SYMLINK-015 |
| fast symlink x ea_inode feature (i_size rule) | inode.c ext4_inode_is_fast_symlink | EXT4-SYMLINK-010 |
| fast symlink x inline_data feature | ext4_inode_is_fast_symlink returns 0 when has_inline_data; ext4_symlink never sets INLINE_DATA_FL; e2fsprogs ext2fs_symlink fast for target < 60 | no on-disk effect: a fast symlink on an inline_data filesystem has the form of EXT4-SYMLINK-001 (kernel and e2fsprogs both); inline symlinks (target >= 60, e2fsprogs only) are EXT4-INLINE-030/-031/-035 |
| fast symlink x orphan list | __ext4_iget (orphan symlink check) | EXT4-ORPHAN-005 |
| fast symlink x ext4_ext_migrate | migrate.c: `S_ISLNK && i_blocks == 0` returns 0 without converting | no on-disk effect: the inode is left unchanged |
| fast symlink x fast commit replay | fast_commit.c ext4_fc_replay_inode | NEW-INTERACT-IBLOCK-003 |
| slow symlink extents vs block map | ext4_symlink, ext4_init_symlink_block; e2fsck check_symlink | EXT4-SYMLINK-003 / -004 (link appended) |
| encrypted symlink fast / slow / max | ext4_symlink (IS_ENCRYPTED branch, same 60-byte threshold on disk_link.len), symlink.c ext4_encrypted_get_link | EXT4-CRYPT-023 / -024 / -025 |
| encrypted symlink x ea_inode i_size rule | ext4_inode_is_fast_symlink: i_size < 60; encrypted i_size = len - 1 where len <= 60 | no on-disk effect: same i_size bound |
| encrypted symlink x inline_data | ialloc.c excludes ENCRYPT_FL from MAY_INLINE_DATA; ext4_symlink has no inline branch | no on-disk effect (encrypted inodes are never inline: EXT4-CRYPT-022) |
| device number (i_block[0]/[1]) x extents feature | ialloc.c: EXTENTS_FL only for dir/reg/lnk | EXT4-SPECIAL-011; link to EXT4-BLOCKMAP-024 appended |
| device number x stale i_block[2..14] | ext4_do_update_inode writes only [0..1] or [0..2]; e2fsck_pass1_check_device_inode | EXT4-SPECIAL-013 |
| device number x whiteout 0:0 | inode.c __ext4_iget decode branch | EXT4-SPECIAL-006 |
| device/fifo/socket x inline_data feature | __ext4_iget: INLINE_DATA_FL on such an inode is bogus (e2fsck PR_1_SPECIAL_EXTENTS_IDATA) | no on-disk effect for a valid inode: ialloc sets MAY_INLINE_DATA state but nothing writes system.data for special inodes; invariant EXT4-INV-INLINE-006 |
| device node x encrypted directory | fscrypt only encrypts reg/dir/lnk | EXT4-CRYPT-026 |
| device node x fast commit replay | fast_commit.c | NEW-INTERACT-IBLOCK-003 |
| extent tree root x inline data conversion (file) | inline.c ext4_destroy_inline_data_nolock | EXT4-INLINE-006 (link to EXT4-EXTENTS-001 appended) |
| extent tree root x empty file on inline_data fs | ialloc.c tree init, then inline.c ext4_create_inline_data clears EXTENTS_FL on first write | EXT4-INLINE-008 / -009 (link to EXT4-EXTENTS-001 appended) |
| block map x inline data conversion (file) | same function, no extents feature | EXT4-INLINE-007 |
| block map x inline directory conversion | same function, S_ISDIR; ext4_convert_inline_data_nolock | NEW-INTERACT-IBLOCK-004; EXT4-EXTENTS-019 <-> EXT4-INLINE-023 link appended for the extents side |
| block map x verity | verity.c: enable returns -EOPNOTSUPP, descriptor read returns EFSCORRUPTED | refusal; EXT4-VERITY-016 retired; leads already in VERITY.invariant-leads.jsonl |
| block map x bigalloc | super.c ext4_feature_set_ok | refusal; invariant EXT4-INV-SUPER-027 |
| block map x migrate (both directions) | migrate.c ext4_ext_migrate / ext4_ind_migrate | EXT4-BLOCKMAP-023, EXT4-EXTENTS-022 |
| block map x data=journal / JOURNAL_DATA_FL | ext4_jbd2.h ext4_inode_journal_mode has no extents test; ext4_should_dioread_nolock requires extents | no on-disk effect on i_block (EXT4-IFLAGS-012 notes) |
| block map x quota / orphan file / resize / journal / bad blocks inodes | special inodes use the block map | EXT4-QUOTA-017, EXT4-ORPHAN-019, EXT4-RESIZE-001, EXT4-JOURNAL-002..004, EXT4-SPECIALINO-003/-004 |
| inline data x encryption | ialloc.c, crypto.c | EXT4-CRYPT-022 |
| inline data x verity | verity.c ext4_begin_enable_verity converts first | EXT4-VERITY-015 |
| inline data x DAX flag | ialloc.c MAY_INLINE_DATA condition; ioctl.c dax_compatible | NEW-INTERACT-IBLOCK-002 (files); inline directories keep their form with the flag (S_ISDIR exemption): no on-disk effect on i_block |
| inline data x EA_INODE_FL | ialloc.c same condition; commit 90c764b4b7f6 says EA inodes never use ext4_write_begin | no on-disk effect: the exclusion only drops a state flag that EA inodes never consult (commit message), noted in NEW-INTERACT-IBLOCK-002 |
| inline data x JOURNAL_DATA_FL / data=journal | inline.c:642 only journals the buffer after conversion; no form change | no on-disk effect |
| inline data x O_DIRECT first write | file.c ext4_dio_write_iter clears MAY_INLINE_DATA | no on-disk marker; result is an ordinary extent file (EXT4-INLINE-009 / -006 forms); write-path only |
| inline data x truncate | inode.c ext4_setattr | EXT4-INLINE-010 / -011 / -012 / -013 |
| inline data x fast commit | fast_commit.c: tag carries the whole inode for inline inodes | EXT4-FASTCOMMIT-026 |
| inline symlink | symlink.c ext4_get_link reads inline links | EXT4-INLINE-030 / -031 / -035 |
| i_block x JOURNAL_DATA_FL on encrypted files | ext4_inode_journal_mode returns ordered mode for encrypted regular files | no on-disk effect on i_block (affects journal contents only; for the JOURNAL worker) |
| DAX flag x verity / encryption / journal data / inline | ioctl.c dax_compatible, ext4_should_use_dax | refusal at FS_IOC_SETFLAGS only; leads written to INTERACT-IBLOCK.invariant-leads.jsonl |
| swap boot loader x i_block | ioctl.c swap_inode_boot_loader refuses encrypted, journal-data, inline inodes | EXT4-SPECIALINO-008 (refusal; i_block of the boot loader inode is swapped whole) |

## Appended interacts_with links (existing cases)

BLOCKMAP-024 <-> SPECIAL-011, BLOCKMAP-024 <-> SYMLINK-001, SYMLINK-004 <-> SYMLINK-003, EXTENTS-019 <-> INLINE-023, INLINE-006 <-> EXTENTS-001, INLINE-009 <-> EXTENTS-001. Both directions are written; links from existing cases to the NEW-INTERACT-IBLOCK ids are not appended (the new records carry the links to the existing ids and the merge symmetrises them).

## For other resources

- FASTCOMMIT: NEW-INTERACT-IBLOCK-003 is filed under EXT4-FASTCOMMIT.
- JOURNAL: ext4_inode_journal_mode forces ordered mode for encrypted regular files even under data=journal or JOURNAL_DATA_FL (a journal-contents effect, not an i_block effect); inline.c:642 journals the data buffer on conversion when data journaling applies.
- INLINE/XATTR (shared i_extra_isize area, not i_block): not examined here.
- Mount-time: super.c:4821 refuses dax=always on a filesystem with the inline_data feature (a mount option x feature refusal, no image form).

## Unresolved

- NEW-INTERACT-IBLOCK-002 `since` is v5.13: commit 4811d9929cda added the DAX test to the condition. Whether files created before it under a DAX-flagged directory were inline is not stated by that commit; the record claims the form only from v5.13.
- NEW-INTERACT-IBLOCK-003 states the replay rule; it does not state what a filesystem looks like after replaying a fast symlink or device inode (left to Phase 2).
- No ledger candidates were produced: every version claim in the new records has a commit and `git tag --contains` result.
