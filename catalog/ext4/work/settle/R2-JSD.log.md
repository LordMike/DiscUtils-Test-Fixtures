# R2 settle log, group JSD (areas: journal, state, dir), briefs/case-settle-r2.md

Inputs: work/check-r2/{journal,state,dir}.jsonl and work/check/packets-r2/ for the same areas (28 cases, 0 found-false), the dispatch-queue lines from "round2-prep done" onward, cases.jsonl after merge run 4 (838 cases, read only). Citation indexes in the check files match the current `source` lists (checked by script); citations appended after the packets were cut (v3.8, v6.12 reads) were not in the R2 check and are untouched.
Sources read in this unit: linux v7.3 history (`git log -S`, `git describe --contains`, `git show` on 6c0912739699, afa6d5a16bf2, cab8cbcb923a, 709f0f1f1bf5, d99748ef1695; v7.3 and v6.12 fs/ext4/ioctl.c). Everything else is taken from the check lines.
Self-check: patch applied to a scratch copy of cases.jsonl, lint-catalog.py over the copy: 0 problems.
Patch: work/settle/R2-JSD.patch.jsonl: 26 ops, all `set` (19 `source`, 4 `notes`, 1 `proof`, 1 `logical_effect`, 1 `since`), 19 cases changed, 0 new, 0 retired. Source drops are written as a `set source` with the full new list.

## Per case
- EXT4-ORPHAN-022: agree (all 3 citations true; v4.13-rc1 407cd7fb83c0 as cited).
- EXT4-STATE-007: fixed. #2 repeats #1 and #4 repeats #3: dropped; #3 now names v5.6-rc1 (git describe v5.6-rc1~113^2~44); #1 ref states the UNKNOWN fallback, the error-0 default and where the code is stored; #5 (v4.19): s_last_error_ino and s_last_error_block are set by callers, __save_error_info only copies them into s_first_error_*; line numbers of the time_hi bytes corrected (1316-1318).
- EXT4-STATE-014: fixed. #1: ext4_unfreeze returns early on any `ext4_emergency_state` (shutdown or emergency read-only); #7 `at` "cp 74/75" replaced by v5.15 (the check read it at v5.15).
- EXT4-STATE-015: fixed. #7 `at` v5.15 with the line numbers of the jbd2 parts corrected (1853-1866, abort at 2582, comment 2593-2597). LOGFLUSH order: v7.3 commits first, v4.19/v5.15/v6.12 set the flag first; d99748ef1695 (v7.2-rc1) added as citation and the order written into notes (see version-dependent).
- EXT4-STATE-025: fixed. #3: dumpe2fs prints the errcode lines only for a nonzero errcode inside the `if (tm)` block (so also only with a nonzero error time); #5 same correction as STATE-007 #5.
- EXT4-STATE-026: fixed. #1 lists the two pad fields (s_reserved_char_pad2, s_reserved_pad) before s_reserved[162].
- EXT4-STATE-027: fixed. #3: j_errno is stored with its sign (it is not negated); proof now "-EIO as a signed 32-bit value" (0xFFFFFFFB unchanged), logical_effect "-EIO (-5)".
- EXT4-STATE-028: agree (5 citations true; e2fsck is the only on-disk writer, in the notes).
- EXT4-DIR-007: fixed. #5 (1da177e4c3f4) shows the rule only in ext3/ext2: replaced by ext4_delete_entry at v2.6.28 (namei.c:1625-1658, verified in the DIR-023 check); #7 range 2320-2325 (2319 is the `de == de_del` test).
- EXT4-DIR-008: fixed. #3 same replacement; #5 same range correction.
- EXT4-DIR-015: fixed. #0/#1 now say the helpers are unconditional at v7.3 (the `#if (PAGE_SIZE >= 65536)` was removed by afa6d5a16bf2, v6.19-rc1); both added as citations with cab8cbcb923a. #9: 709f0f1f1bf5 is v6.19-rc1 (the citation is at v7.3), ref says so. #6 (v2.6.28): see "past form considered" below. #7 range 1692-1721; #11 `at` "cp 77" replaced by v5.15 with range 2386-2415. Notes: the "needs a v7.3 large-folio kernel" sentence replaced by the v6.19-rc1 statement; helper code by version written in.
- EXT4-DIR-023: fixed. #3 range ends at 2140; #4 range 1643-1646; #5 range 2320-2325.
- EXT4-DIR-024: fixed. #3 range ends at 2140; #4 is line 1647 only; #5 range 2320-2325.
- EXT4-DIR-026: fixed. #5/#6 refs state what the code does: e2fsprogs recognises the tail by position, rec_len and the 16-bit name_len together; pass2 check_filetype does not see the tail. Notes add the kernel's full tail test (zero1 0, rec_len 12, zero2 0, ft 0xDE) and that the tail writer does not test the filetype feature. #7 (e61539189606, v3.5-rc1~16^2~42) agrees.
- EXT4-FASTCOMMIT-001, -002, -004, -026, -029, -030: agree (all citations true; FASTCOMMIT-004 #5 ff780b91efe9 adds the clear-and-set-again in jbd2_mark_journal_empty as cited).
- EXT4-FASTCOMMIT-003: fixed. #7 ref states what e2fsck v1.47.4 does (wrap at j_fc_last with the feature on) against the kernel (j_last since 2dfba3bb40ad, v6.6-rc1). Already in notes; see version-dependent.
- EXT4-FASTCOMMIT-027: fixed. #4 test line is 1983 (v6.1); #5 (v5.10) `end` of ext4_fc_replay_scan is line 1914 (2044 is in ext4_fc_replay); #6/#7 `at` "cp 66/69/71" replaced by v5.15, the v5.15 reader-side difference moved into the ref text.
- EXT4-JOURNAL-041: agree (9 citations true).
- EXT4-JOURNAL-050: fixed. #2 (v7.3) states the test is on j_tail, the in-memory copy of s_start; #6 (v1.42.11) profile-entry lines 2144-2145. The dispatch "#7 lines" refers to the v1.42.11 citation (index 6); the v2.6.28 citation (index 7, recovery.c:242) is correct.
- EXT4-JOURNAL-055: fixed. #5 and notes: tune2fs -U leaves an internal journal's jsb s_uuid alone, and on a journal_dev device overwrites it (tune2fs.c 3677-3680), which changes that journal's seed (see JOURNAL-056).
- EXT4-JOURNAL-056: agree (the tune2fs path fs_update_journal_user only updates the s_users entry; check line 5 confirms).
- EXT4-JOURNAL-057: fixed. #0 ref lists the EA_INODE trigger and the delalloc condition of EXT4_JOURNAL_DATA_FL.
- EXT4-JOURNAL-058: fixed. #3: CSUM_V3 returns tag3 size whatever 64BIT says, so "8-byte tags without 64BIT" holds only without CSUM_V3 (the case already requires ^metadata_csum); #5 ref reworded to what the files show (no 64bit handling in initialize.c/mke2fs.c at v1.41.3), da3fc25b carries the version of `since`.
- EXT4-JOURNAL-033: `since` v3.5 -> v3.11 by decision; citation eee06c567844 (v3.11-rc1) appended. v3.5..v3.10 stays in EXT4-JOURNAL-059.

## Decisions of the brief applied to my IDs
- JOURNAL-033 since v3.11 (above); JOURNAL-059 untouched (holds v3.5..v3.10).
- Manual debugfs pokes do not count as a writer: STATE-007 and STATE-025 mention `ssv first_error_errcode` only as the "synthetic form (manipulation)"; their `written_by`/`since` come from kernel writers (v5.6, v2.6.36), so no change.
- CRYPT-001, GROUPS-012 and the huge_file `i_blocks` high-bit decision (INODE-022/-023/-024, BLOCKMAP-021) concern other groups' IDs: not touched here.

## Past form considered, none written
- DIR-015 #6, rec_len helpers at v2.6.28: no blocksize parameter, no handling of 0, no (len & 3) bits. For every entry an ext4 directory can hold (rec_len up to 65536) the stored value is the same (65536 as 0xFFFF, any other length as is), so there is no earlier on-disk form and no case; the code difference is in notes. (The (len & 3) bits matter only for lengths of 65536 and more, which need a block size above 64 KiB.)
- STATE-015 LOGFLUSH order, FASTCOMMIT-003 e2fsck wrap: tool or code behaviour, not an on-disk byte form; recorded under version-dependent.

## version-dependent
- STATE-015: LOGFLUSH. v4.11..v7.1 set EXT4_FLAGS_SHUTDOWN, then `ext4_force_commit`, then abort the journal with -ESHUTDOWN (read at v4.19, v5.15, v6.12); from d99748ef1695 (v7.2-rc1) the commit comes first, because in data=ordered mode the commit starts data writeback, which fails when the flag is already set (comment in the code), aborting the journal before the commit succeeds. journal s_errno (0) and needs_recovery are the same; whether the last transaction reached the journal can differ. Also unchanged: put_super commits the superblock for every writable mount until 5bc27f4d73d3 (v6.15-rc1), already in the notes.
- FASTCOMMIT-003: the log wraps at j_last in the kernel from 2dfba3bb40ad (v6.6-rc1), before that at j_fc_last; e2fsck v1.47.4 still wraps at j_fc_last when the feature is on (kernel versus tool).
- DIR-015: rec_len helpers: `#if (PAGE_SIZE >= 65536)` v3.8..v6.12 (PAGE_CACHE_SIZE in v3.8 and v3.16), unconditional from v6.19-rc1; 64 KiB-block mounts on a 4 KiB-page host from v6.19-rc1. Bytes on disk the same.
- DIR-007/-008: removed entries are wiped from 6c0912739699 (v5.13-rc1); earlier kernels leave header and name (DIR-023/-024).
- STATE-027 / STATE-009: journal s_errno is -EIO whatever the error through v6.18, the errno of the error from 80d05f640a51 (v6.19-rc1) (already modelled as past form).
- FASTCOMMIT-027/-009: v5.10..v6.1 fill blocks one byte short, v6.2 (48a6a66db82b) fills them completely (already modelled).

## for the user
- Nothing new. The earlier "for the user" items of these IDs are unchanged.

## Not settled / notes
- Citations appended after the packets were cut (the v3.8 and v6.12 reads: e.g. DIR-015 #12/#13, STATE-014/-015 #8/#9, STATE-027 #4-#6) were not checked in round 2; left as they are.
