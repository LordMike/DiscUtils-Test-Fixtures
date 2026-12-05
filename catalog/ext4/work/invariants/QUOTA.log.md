# QUOTA invariants log

Read: assign.tsv QUOTA rows (19 items), kernel fs/ext4/super.c quota paths, fs/ext4/inode.c __ext4_iget, fs/quota/quota_v2.c, quota_tree.c, quotaio_v2.h, dquot.c dquot_load_quota_sb; e2fsprogs e2fsck/quota.c, pass1.c, unix.c, super.c, lib/support/quotaio_v2.c, quotaio_tree.c, mkquota.c, tests f_quota*, m_quota, t_quota_*. Version data from `git log -S` / `git describe --contains` in the cache clones (no WSL copy used).

Output: 16 invariants (14 strict, 2 lenient), all 19 list items mapped or set aside, lint clean.

## Set aside
- PR_1_QUOTA_INODE_NOT_HIDDEN: no caller in e2fsck at v1.47.4.
- PR_6_WRITE_QUOTAS: write error report.
- ext4_enable_quotas:7310: warning aggregating the enable-time rules (listed in the map).
- m_quota, t_quota_1on, t_quota_2off, t_quota_add: clean-result feature toggle tests.

## Class not settled
- EXT4-INV-QUOTA-004: the kernel rejects an invalid mode type only; a directory-typed quota inode is not traced through the kernel quota code. e2fsck repairs by setting S_IFREG.
- EXT4-INV-QUOTA-005: lenient because the kernel never reads an unnamed reserved inode, but the e2fsck fix zeroes the inode.

## Notes
- The e2fsprogs reader is more permissive than the kernel on version (accepts 0 and 1) and on dqi_free_blk 1 (accepts it); the kernel's `QFMT_VFS_V1` and QT_TREEOFF checks set the class.
- e2fsprogs-only rule: quota file larger than 2 GiB rejected (v2_init_io); folded into INV-009's evidence, not its rule.
- Versions: INV-001/002 since v6.2-rc1 (helper commit); an earlier kernel loaded whatever number the superblock held. INV-003 since v6.3-rc1 is the commit adding the iget error; the pre-v6.3 behaviour for an unallocated quota inode was not traced.
- INV-008 `since` cites the earliest `git log -S` hit for the message text (v2.6.33-rc1 ancestor); not traced whether the 32-byte requirement predates it implicitly.
- e2fsck_validate_quota_inodes handed over by wave2-notes: written as INV-002.
- No quota checksum exists (checksums.tsv has no quota row).
