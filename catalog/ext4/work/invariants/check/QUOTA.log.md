# inv-check QUOTA log

15 packets, 15 lines (`QUOTA.jsonl`; IDs 001, 002, 004-016, no 003). Read: linux v7.3 fs/ext4/super.c (ext4_check_quota_inum, ext4_quota_enable, ext4_enable_quotas, ext4_fill_super, ext4_quota_read, *_dquot), orphan.c, inode.c; fs/quota/quota_v2.c, quota_tree.c, dquot.c (vfs_setup_quota_inode, dquot_load_quota_sb); e2fsprogs v1.47.4 e2fsck/quota.c, pass1.c, unix.c, problem.c; lib/support/quotaio.c, quotaio_v2.c, quotaio_tree.c, mkquota.c.
Read from the Windows cache, no libclang.

Key finding: the kernel reads quota files only on a read-write mount (`ext4_fill_super` under `!sb_rdonly`, remount-rw, and orphan cleanup where a failure is only logged). So every kernel refusal for quota inodes and quota file headers is `refuse-rw-only`, and the class follows the e2fsck action. Tree-walk checks (012-015) run lazily on dquot acquire/write/release (rw mounts): `kernel_path` `lazy-init` (014: `alloc`, insert/delete only).

Reading applied for e2fsck_action on quota file damage (flag for review): when e2fsprogs cannot open or scan the file, `PR_6_UPDATE_QUOTAS` re-creates it from usage computed in pass 1 and the limits and grace times are not carried over (`scan_dquots_callback` copies limits only on a successful scan), so recorded `fix-discards-data` (-> strict): 008-012, 015. For 016 the scan succeeds and limits are kept: `fix-no-data-loss`.

Open points
- QUOTA-006: `PR_0_QUOTA_INIT_CTX` is the allocation failure of `quota_init_context` (no file read); not a check for this rule. e2fsprogs `v2_check_file` does not compare the magic with the expected value (only the big-endian magic and version 0/1), so e2fsck_action `none` -> lenient; a big-endian magic would take the rewrite path.
- QUOTA-007: e2fsprogs accepts version 0 (kernel rejects it for QFMT_VFS_V1); versions above 1 fail `v2_check_file` and take the rewrite path. Recorded `none` (cited site), lenient.
- QUOTA-004: cited iget site covers undefined types only; the full check is `vfs_setup_quota_inode` (`S_ISREG`, -EACCES) in fs/quota/dquot.c.
- QUOTA-002: e2fsck's list does not include inodes 3 and 4, which the kernel rejects for project quota (< 11).
- QUOTA-005: class strict only because `memset(inode, 0)` discards the unused inode's content (table row 4); the kernel never reads it. Candidate for review: a reader rejecting such an image would reject something no reader consults.
- QUOTA-013: strict by the loop row; kernel detects (lazy), e2fsprogs does not (depth-bounded walk), e2fsck_action none.
- QUOTA-014: no e2fsck site searched beyond `quotaio_tree.c` and `quotaio_v2.c` (free-list links not read by the scan).
- QUOTA-015: e2fsck path inferred from `quota_compare_and_update` (Missing quota entry); low confidence on `fix-discards-data`.
- QUOTA-010/011: kernel also rejects free_blk/free_entry <= QT_TREEOFF; e2fsprogs tests only the upper bound.
