# STATE fix worker log

Cases: EXT4-STATE-001..015, 017, 023, 024 (ORPHAN-* belongs to the other worker). since / requires / excludes untouched.
Sources read (v7.3 unless noted): fs/ext4/super.c (save_error_info, ext4_handle_error, ext4_update_super, ext4_commit_super, ext4_put_super, ext4_setup_super, ext4_freeze/unfreeze, ext4_mark_recovery_complete, ext4_clear_journal_err, err_translation), fs/ext4/ioctl.c ext4_force_shutdown, fs/ext4/orphan.c ext4_orphan_cleanup, fs/ext4/namei.c ext4_lookup, fs/jbd2/journal.c (jbd2_journal_abort, jbd2_journal_update_sb_errno, jbd2_journal_flush); e2fsprogs v1.47.4 e2fsck/unix.c, e2fsck/super.c, e2fsck/journal.c, misc/tune2fs.c, lib/e2p/ls.c, RelNotes v1.23/v1.42/v1.45.0.

Findings of the earlier worker verified: commits 878520ac45f9 v5.6-rc1, 1c13d5c08728 v2.6.36-rc1, 783d94854499 v4.11-rc1, fb7c02445c49 v4.17-rc1, 0a1b2f5ea987 v6.15-rc1, 982c3b305843 v6.8-rc1; STATE-013 stays; STATE-024 retired.

Substantive corrections found while reading the source:
- STATE-015 / -008: jbd2_journal_update_sb_errno writes -ESHUTDOWN as 0, so a shutdown leaves journal s_errno 0 (not -108) and no ERROR_FS at the next mount. Proof, logical_effect, trigger of STATE-008, interacts_with of STATE-015 corrected. Before v4.17 errno 0 was passed and s_errno was 0 too: same bytes, no past-form case.
- STATE-009: journal s_errno is -errno of the error (ext4_handle_error); remount,abort goes through ext4_abort(ESHUTDOWN): errcode 16, s_errno 0.
- STATE-017: e2fsck -n never writes; trigger corrected; "interrupt e2fsck" claim dropped (no source).
- STATE-005 / -006: citation said ext4_commit_super; in v7.3 the copy and the s_error_count increment are in ext4_update_super.

Ledger: rows 127, 128, 129, 130, 131, 132 verified with version-naming commits / RelNotes (row 127 was 1.41.13/1.42: the debugfs feature is in the E2fsprogs 1.42.11 section). Row 99 was already verified. Rows 108/110 (ORPHAN cases) left to the ORPHAN worker.
Past form: NEW-STATE-001 (error record without errcode, written v2.6.36-rc1..v5.5). Direction of supersedes: the current case (STATE-007) carries `supersedes`, the past form `superseded_by`, as existing cases (CASEFOLD-001/018, DIR-021/022) do; the brief text says the reverse.
Unresolved: none for STATE. STATE-001..004 etc. still lack `since` (other worker).
