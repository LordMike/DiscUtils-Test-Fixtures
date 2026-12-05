# Wave 2 fix log: SUPER group (SUPER, FEATURES, MMP, RESIZE, BLOCKSIZE; 122 cases)

Method: lint, wave2-notes, ledger rows, variants, retire/invariant split. Source checks in the pinned caches (linux v7.3, e2fsprogs v1.47.4), `git log -S` + `git describe --contains` for versions.

## Item 1: lint (28 hits on these prefixes)
All cleared (patch ops `set` on name/logical_effect/proof/notes). Checked on a scratch copy: lint reports nothing for these IDs.
Content corrections made while removing hedges: RESIZE-013 (resize2fs does use `EXT4_IOC_GROUP_ADD` as fallback for kernels below 3.3, online.c); RESIZE-015 (update_backups runs in its own handle after the batch handle stops); SUPER-021 (restated from `ext4_hash_info_init`: signed unless `__CHAR_UNSIGNED__`, flag persisted only on rw mount); SUPER-023 (`PR_0_CLEAR_TESTFS_FLAG`, `clear_test_fs_flag`); SUPER-034 (`ext4_ioctl_setlabel`, no encoding check); SUPER-072 (dropped an uncited statement).

## Item 2: wave2-notes
- NEW-R02-001/002 (big-endian variant): SUPER-077 retired, reason "not covered". v1.47.4 `ext2fs_open2`: `WORDS_BIGENDIAN` swaps to native in memory (disk stays little-endian); on little-endian hosts `EXT2_FLAG_SWAP_BYTES` gives `EXT2_ET_UNIMPLEMENTED`; e2fsck/unix.c has no byte-swap option; Linux ext4 reads `le` fields only. Proposed line for catalog/ext4/not-covered.md: "SUPER: historical big-endian ext2 variant (m68k/PowerPC, SUPER-077): no read or write path in Linux v7.3 or e2fsprogs v1.47.4". NEW-R02-002 (native-endian bitmaps) is a BITMAPS case, not in this group: the GROUPS fix worker must apply the same finding (`rw_bitmaps.c` has no `WORDS_BIGENDIAN` branch in v1.47.4).
- Control: SUPER-003/007 notes on `mke2fs -r` verified: `-r` exits with "has been removed" since e2fsprogs 1.47.2 (commit 3fffe9dd, v1.47.2-rc1~11).
- Orchestrator since normalisation (e2fsprogs older than cut-off -> "<= v2.6.28") left untouched.

## Item 3: ledger (13 replacement rows, all verified; none dropped)
Rows 10 (v6.19), 57 (v2.6.34 codepoint), 58 (v5.14), 88 (1.46.4; from-memory 1.43 text removed), 122 (RESIZE_FS v3.3, not "around 3.7": online.c `kvers < 3.3`; meta_bg conversion v3.7), 126 (v2.6.36 + debugfs 1.42), 132 (-r removed in 1.47.2), 137 (v2.6.36), 138/139 (v4.19; row 138 narrowed to SUPER-045: the `i_crtime`/extra-epoch part of TIME-020 is not settled here, INODE worker), 142 (v5.18), 145 (s_jnl_blocks backup 1.35; kernel never references `s_jnl_blocks`), 201 (1.12).
Past forms: NEW-SUPER-001 (backup superblock before e2fsprogs 1.12, `s_block_group_nr` 0; `written_by.to` 1.11; SUPER-073 supersedes it); RESIZE-005 supersedes RESIZE-006 (verified row 121); SUPER-055 supersedes SUPER-054 (row 143); RESIZE-010 supersedes RESIZE-020 (written_by.to v3.2, resize2fs uses the old ioctls below kernel 3.3); SUPER-019 supersedes SUPER-021 (row 136; field is single-valued so SUPER-020 is not linked).
Since corrections (evidence names the version): FEATURES-006/007 v5.19 -> "<= v2.6.28" (v5.19 was a doc-escaping commit; v1.12 / v1.39 notes); FEATURES-011 -> v4.0 (2cb5cc8b09c9); SUPER-034 v5.17 -> "<= v2.6.28" (field since e2fsprogs 1.05; v5.17 is the label ioctl); SUPER-065 -> v6.18 (12c84dd4d308). Citations appended for SUPER-031/045/048, MMP-001, BLOCKSIZE-004.
Not made into past forms: s_max_mnt_count 0 meaning "check always" before 1.20 (row 169) and the mke2fs revision defaults (row 163) change tool semantics, not an on-disk form.

## Item 4: variants/splits
Variants added: BLOCKSIZE-005 (8/16/32 KiB), SUPER-011 (creator OS), SUPER-018 (s_errors 0 / above 3), SUPER-024 (def hash version 0..2; lib/e2p/hashstr.c names legacy, half_md4, tea), SUPER-029 (journal mode default). No splits needed.

## Item 5: duplicates: none named for these prefixes.

## Item 6: retired as failure cases (leads in SUPER.invariant-leads.jsonl): MMP-009, MMP-010, MMP-012, SUPER-006, SUPER-026, SUPER-032, SUPER-058. SUPER-007 (rev above 1, kernel forces read-only) kept: the kernel mounts it.

## Unsettled
- NEW-R02-002 handling and the crtime part of ledger row 138 (other groups).
- RESIZE-016/017/018 trigger/proof text left as the research worker wrote it (not hedges; no check pass in this unit).
