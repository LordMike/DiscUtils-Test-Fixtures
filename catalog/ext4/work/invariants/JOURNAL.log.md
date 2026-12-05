# JOURNAL invariants: log

Output: JOURNAL.jsonl (43 invariants), JOURNAL.map.tsv (120 rows), lint clean. Sources read from the Windows cache (no libclang use).
Files read: linux fs/jbd2/{journal,recovery}.c, include/linux/jbd2.h, fs/ext4/super.c (journal functions, ext4_fill_super journal branch), fs/ext4/inode.c (__ext4_iget, __check_block_validity), fs/jbd2/{checkpoint,commit,transaction}.c (check sites only);
e2fsprogs e2fsck/{journal,recovery,pass1}.c, debugfs/journal.c, tests/{j_*,f_*jour*,f_jnl_errno,f_bad_local_jnl,d_corrupt_journal_nr_users} name and expect files.
Version evidence: git log -S and git show v2.6.28 in the linux cache; e2fsprogs git log -S for problem-code commits.

## Class not settled
- EXT4-INV-JOURNAL-030 (inode 8 not clear when the journal is elsewhere): the kernel never reads it; e2fsck zeroes it. Written strict by the table row "only the checker notices, fix discards data"; the discarded data is residual.
- EXT4-INV-JOURNAL-024 (journal blocks inside the filesystem): kernel evidence is derived from reading that `EXT4_SB(sb)->s_journal` is NULL during ext4_load_journal, so `__check_block_validity` applies; not observed on an image.
- EXT4-INV-JOURNAL-017 (external journal sb checksum): kernel refuses (strict), e2fsck fixes without data loss (lenient); kernel taken as the class.
- EXT4-INV-JOURNAL-020 `since` v5.0 is the commit that introduced the `illegal inode #` message in __ext4_iget; an earlier range test existed in another form that was not traced.

## Notes
- Tests j_corrupt_revoke_csum and j_corrupt_descr_tid expect exit status 0 from e2fsck v1.47.4 on those images; the scan-pass logic in e2fsck/recovery.c reads as an error for a revoke checksum failure with a non-decreasing commit time. The test image was not examined, so 035 cites the test as an example only.
- d_corrupt_journal_nr_users: image has s_journal_inum 8 and a nonzero s_journal_uuid, so the test does not settle internal versus external; mapped to both 014 and 015.
- PR_0_BACKUP_JNL also fires when s_jnl_backup_type is 0 (no backup yet); folded into 025, which states the rule for type 1 only.
- Wave2 notes handled: journal sb validity rules from ext2fs_journal_load (V1 with feature fields, nr_users, s_maxlen, csum v1 with v2/v3) are 013, 014, 015, 004, 010. External journal length cap 2^32-1 blocks (e2fsck_get_journal) has no kernel counterpart in v7.3 and is not written as an invariant. findsuper.c superblock copies in the journal: not examined here.
- Fast-commit space rule (043) overlaps the FASTCOMMIT area; the kernel site journal_check_superblock was assigned to JOURNAL.
- kernel-checks rows in transaction.c, checkpoint.c, commit.c and ext4_jbd2.c are runtime guards or I/O reports and are set aside.
