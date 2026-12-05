# check-read journal (written by orchestrator from the worker's report)

413 citations, 74 cases, 11 found false:
FASTCOMMIT-003 #5, -004 #2, -011 #1, -019 #1 (1da177e4c3f4 predates fast commit); FASTCOMMIT-018 #0 (journal.rst no INODE tag row);
FASTCOMMIT-024 #2 (fs flush is da0c5d269526, v5.10); FASTCOMMIT-025 #2 (6ba495e9259c is mballoc debugging), #3 (Opt_fc_debug_force is 0f0672ffb61a, v5.10);
JOURNAL-008 #3 (2.6.12 has no ".journal"); JOURNAL-011 #3 (a9c473178054 not external journal); JOURNAL-040 #5 (commit csums 818d276ceb83, v2.6.25).

Notes:
- wrap(): kernel v7.3 wraps at j_last; e2fsck at j_fc_last when fast commit set. Kernel fix 2dfba3bb40ad (v6.6).
- HEAD tid mismatch: e2fsck -EINVAL, kernel STOP; logdump compares fc tid with `<`.
- csum v2 vs v3: jbd2_journal_set_features turns V2 request into V3 since db9ee220361d (v3.17); kernel never creates V2 now; both set rejected; debugfs `journal_open -v 2` still writes V2.
- journal.rst tag-size list (8/12/24/28) omits +2 bytes for CSUM_V2 (c390087591dc, v3.5).
- Tag checksum: crc32c over seed, sequence, whole data block; be16 truncation V2, be32 V3.
- debugfs journal_add_blocks_to_trans memcpy offset scaled by tag struct size (tool oddity).
- e2fsprogs: mkjournal sets no journal feature bits; ext2fs_check_ext3_journal moves s_errno to ERROR_FS; REVOKE set lazily on first revoke.
- figure_journal_size half-free-blocks limit only when size requested.
- Citation text mismatch: JOURNAL-032 #2 (code in journal_submit_commit_record, commit.c:140); JOURNAL-033 #8 (56316a0d28f2 predicate cleanup); JOURNAL-029 #7 (4-byte revoke record only); JOURNAL-027 #0 (fuse2fs rechecks flags after replay); JOURNAL-050 #5 (v1.42 note is superblock journal backup zeroing).
