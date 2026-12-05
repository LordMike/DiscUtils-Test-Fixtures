# Findings from the first ORPHAN fix worker (ran out of context before writing outputs; relayed verbatim in substance)

- ORPHAN-011: the 512-block kernel cap (EXT4_MAX_ORPHAN_FILE_BLOCKS, fs/ext4/orphan.c) since 7c11c56eb32e (v6.19-rc1); before it an 8 MiB limit, 0a6ce20c1564 (v6.18-rc1). Fix the note; ledger row 112 can be verified with these two commits. (Note: INV-ORPHAN gives the 512-block cap as Linux 6.18; reconcile.)
- Ledger row 132 (shutdown): EXT4_IOC_SHUTDOWN 783d94854499 (v4.11); LOGFLUSH/NOLOGFLUSH aborted with errno 0 until fb7c02445c49 (v4.17, -ESHUTDOWN); ext4_emergency_state 0a1b2f5ea987 (v6.15); bdev_freeze rename 982c3b305843 (v6.8).
- Ledger row 129: EXT4_ERR_* error codes 878520ac45f9 (v5.6); first/last error fields 1c13d5c08728 (v2.6.36).
- Ledger row 108: ext4_orphan_add returns early when !sbi->s_journal; "all ext4 kernels" needs a citation or a drop.
- Failure cases to retire ("failure case: see invariants") with invariant leads: ORPHAN-007 (bad orphan list head/link; ext4_orphan_get bad_orphan), ORPHAN-020 (bad orphan block tail; ext4_init_orphan_info magic/csum), STATE-024 (dangling dirent).
- STATE-013 stays: v7.3 never writes ORPHAN_FS or FC_REPLAY to disk (in-memory s_mount_state, super.c ~5347, 5734, 5736); e2fsck writes FC_REPLAY. Fix only the "unknown" wording in the name.
- Orphan-file checksum order: i_csum_seed of the orphan inode, le64 block number, inodes_per_ob*4 bytes; matches ORPHAN-012.
- Hedge sites still to fix: ORPHAN-002, -004 (proof, logical_effect, notes), -005, -006, -011, -014, -017, -019 (forecast "record could-not-trigger"); STATE-003, -004, -007 (trigger, notes), -009, -010 (two fields), -013 (name), -014 ("Source-reading prediction"), -017 ("may be dropped after trial").
- Not yet checked: e2fsprogs side (lib/ext2fs/orphan.c, mke2fs orphan_file for ledger row 110, e2fsck VALID_FS for STATE-017); ledger rows 111, 113, 127, 130, 131; STATE-005/-006/-008/-012 vs kernel error-saving paths; ORPHAN-005 (inode.c symlink branch); patch self-check.
