# Decide, change points 80 to 98 (version survey step 5)

Unit: `catalog/ext4/briefs/survey-decide.md`, FROM 80, TO 98 (0-based line numbers of `work/version/change-points.jsonl`, 19 entries).
Outputs: `decide-80-98.jsonl` (19 records, one per index), `decide-80-98.patch.jsonl` (2 `new` ops), this log. `cases.jsonl` not touched; nothing committed.
Source: the pinned cache (`git show <tag>:<path>`, `git describe --contains`, no checkout), linux v7.3 and e2fsprogs v1.47.4 as latest, older tags for the older form.
Scratch: `<scratchpad>/DECIDE-80/` (generator scripts, patched copy `cases-scratch.jsonl`, copies of v7.3 xattr.c, fast_commit.c, inode.c).

## Method and conventions
- Five questions in order, per change point. Where the checkpoint logs and the case notes already hold the version facts they were taken as read, and the
  decision-relevant code was re-read at v7.3 and at one older tag.
- `driver_needed` is a checkpoint release (`checkpoints.json` now lists linux v2.6.28, v3.8, v3.16, v4.19, v5.10, v6.12) that wrote the past form; the newest
  release that wrote it is in `newest_writer` where it differs. (The v5.15 and v6.1 checkpoint logs exist but those releases are no longer in `checkpoints.json`.)
- Added optional fields beyond the skill's format: `newest_writer`, `note`.
- New case criterion: a mixed or migrated case is written when the newer driver leaves existing bytes in place and adds bytes of the current form inside the
  same structure (one xattr block, one directory), a state no existing case states. A newer driver that only changes a value in a separate object (an
  inode's counter, a backup copy) or that consumes the past form (journal replay) gives no new case.

## Per change point
- [80] i_version option ignored (INODE-028/029). v7.3 forces `SB_I_VERSION` in `ext4_init_fs_context`, `i_version` is `Opt_removed`, and `alloc_fs_context` runs `init_fs_context`
  after the mount flags are set, so no mount option gives the unmaintained counter. v5.10 maintains it only under `IS_I_VERSION`. older-driver v5.10 (newest writer v6.0),
  readable yes, migration on-first-write (the inode's own field), no new case.
- [81] [84] [86] XATTR-010 signed char hash. v7.3 and e2fsprogs v1.47.4 write unsigned only (`ext4_xattr_hash_entry`, `ext2fs_ext_attr_hash_entry`); the signed form needs a kernel
  before v6.2-rc1 on x86. Readable by v7.3: the either-variant check is in `ext4_xattr_inode_verify_hashes` for EA-inode entries; block entries are not hash-checked on read; e2fsprogs
  accepts either for every entry. older-driver v5.10 (newest writer v6.1). `ext4_xattr_set_entry` sets `e_hash` only for the entry being set, so a v7.3 write into such a block
  leaves signed entries beside unsigned ones: new case NEW-DECIDE-80-001 (to become EXT4-XATTR-035).
- [82] [85] [87] FASTCOMMIT-009/027 block filling. No option in v7.3 (`ext4_fc_reserve_space` fills to the block end). v7.3 `ext4_fc_replay_scan` accepts old blocks (tags end inside its bound, TAIL needs
  only len >= sizeof(tail), PAD any length) and e2fsprogs replay has no bounds check, so readable yes. The past form lives only in an unreplayed fast commit area; the v7.3 mount replays and
  consumes it (migration on-mount, keep the pre-mount image). No state holds both forms: no new case. older-driver v5.10 (newest writer v6.1).
- [83] INODE-038 and SUPER-079. INODE-038 as [80]. SUPER-079: `update_backups` copies the primary (group number 0) until v6.0; 9a8c5b0d0615 (v6.1-rc4) sets the group number; v7.3 online resize rewrites every backup
  copy, `ext4_update_backup_sb` edits in place without touching the field, no reader of the field in lib/e2fsck/misc/resize of v1.47.4 except findsuper. older-driver v5.10 (newest writer v6.0); migration on-first-write and explicit online resize. No new case.
- [88] VERITY-010. The change relaxes an ioctl check (`block_size` must equal the page size before v6.3). The bytes of a PAGE_SIZE Merkle tree are what v7.3 writes for block_size 4096 on a 4 KiB-page host; recorded none, option noted.
- [89] CRYPT-006/036. Nonzero `log2_data_unit_size` is new; value 0 gives the old bytes and IVs (`fscrypt_policy_v2_du_bits`). none.
- [90] [92] STATE-014/015. v6.8 is a helper rename; `ext4_force_shutdown` is identical at v6.14 and v6.15. 5bc27f4d73d3 (v6.15-rc1) stops the put_super superblock commit after shutdown, which differs only in
  fields `ext4_update_super` refreshes (write time, kilobytes written, counts); the journal errno and needs_recovery outcome are the same. none for both.
- [91] CASEFOLD-031. No option; v6.12 is the release that wrote it. v7.3 reaches the names by the linear fallback (9e28059d5664) unless `SB_ENC_NO_COMPAT_FALLBACK_FL`, so readable yes, but the hash placement is the old driver's to describe.
  older-driver v6.12. A v7.3 write adds names under the other folding in the same htree directory: new case NEW-DECIDE-80-002 (to become EXT4-CASEFOLD-032).
- [93] SYMLINK-010/XATTR-024. Reading-side change only (the case notes say so; `ext4_inode_is_fast_symlink` v7.3 read). none.
- [94] DIR-015. Directory block bytes are identical in all releases; v6.19-rc1 changes mountability on 4 KiB-page hosts only. none (mke2fs -b 65536 builds it).
- [95] STATE-009/027. v7.3 `ext4_handle_error` stores `-error`; v6.12 stores -EIO. older-driver v6.12 (newest writer v6.18). First mount moves the journal error into the superblock via
  `ext4_clear_journal_err` (state of EXT4-STATE-008), migration on-mount, no new case.
- [96] EXTENTS-031/032. -032 has the same on-disk shape before and after a985e07c2645; -031's operation failed with an error before, so no older form. none.
- [97] INLINE-038. v7.3 converts in `ext4_setattr`; v6.12 has no such check. ed9356a30e59 is first contained in v7.0-rc6 (the change point says v7.0; the release v7.0 has it). older-driver v6.12 (newest writer v6.19). v7.3 reads the inode (`ext4_read_inline_folio` bounds the read); its write paths assert on the size.
- [98] XATTR-025/030. Before dc0876b9846d the absence of the attribute is the older form; no bytes. none. The XATTR-025 citation named in the change point was already moved to `xattr_permission` in the checkpoint patches (v6.12 and v5.10 citations).

## Counts
none 8 (88, 89, 90, 92, 93, 94, 96, 98); latest-with-option 0; older-driver 11 (80, 81, 82, 83, 84, 85, 86, 87, 91, 95, 97); older-driver-both 0. New cases 2.
Driver releases needed: linux v5.10 (80-87), v6.12 (91, 95, 97). Hosts: x86 (signed char) for the v5.10 xattr build.

## Unresolved / for the orchestrator
- Change point 81 gives the last older release as v6.0 while 84 and 86 and the case EXT4-XATTR-010 say v6.1 (the v6.1 checkpoint read confirms `char *name` at xattr.c:3080). Taken as v6.1; the entry in `change-points.jsonl` for 81 is off by one release.
- Stable branches: 48a6a66db82b (fast commit, `Cc: stable v5.10+`), 1ff20307393e and ed9356a30e59 (`Cc: stable`) may sit in stable point releases of v5.10 to v6.12; the tags used here do not contain them. Point releases were not traced.
- EXT4-INODE-038 vs the generic `iversion` mount flag: at v5.10 the flag gives the same counter as `-o i_version` (existing note); the builder must mount without either.
- The two new cases are `hypothesis` with `producible_by` null; they need a build in two steps (old driver, then v7.3), which Phase 2 must record as an image sequence.
- Patch applied to a scratch copy (`DECIDE-80/cases-scratch.jsonl`): lint-catalog.py reports 0 problems; new IDs would be EXT4-XATTR-035 and EXT4-CASEFOLD-032.
