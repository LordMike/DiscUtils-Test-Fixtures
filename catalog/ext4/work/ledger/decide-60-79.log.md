# survey-decide 60-79 (DECIDE-60)

Range: indexes 60..79 of `work/version/change-points.jsonl` (0-based, checked against `checkpoints.json` covers). Inputs read: the change points, `cases.jsonl` (841 lines), checkpoint logs (v4.19, v5.10, v5.15 for context), linux v7.3 and e2fsprogs v1.47.4 in the cache, git history of the linux clone (`git show <tag>:<path>`, `git describe --contains`). Nothing was tried on a running kernel. Scratch: `<scratchpad>/DECIDE-60/` (`gen.py`, `cases-scratch.jsonl`).

Outputs: `decide-60-79.jsonl` (20 records, one per index, ids EXT4-V-060..079), `decide-60-79.patch.jsonl` (1 `new`), this log. `cases.jsonl` untouched, no commit. Each record carries a `note` field (reason, beyond the skill's format) and `new_cases` where a patch case applies.

Self-check: 20 records, ids EXT4-V-060..079 each once; patch record applied to a scratch copy of `cases.jsonl` as EXT4-STATE-029 (next free id of the feature): `lint-catalog.py` reports 0 problems.

## Outcomes

| Outcome | Indexes |
|---|---|
| none (9) | 60, 61, 62, 63, 64, 69, 70, 71, 72 |
| latest-with-option (2) | 65 (ioctl with a v1 policy), 66 (`mke2fs -d` on 128-byte inodes) |
| older-driver (9) | 67, 68 (v4.19), 73, 74, 75 (v5.10), 76 (v5.10), 77, 78 (v5.10), 79 (v5.10) |
| older-driver-both (0) | none: every past form is still readable by v7.3 |

New case: `NEW-DECIDE-60-001` (EXT4-STATE, mixed error record, links EXT4-STATE-025 and -007; indexes 67 and 68).
Driver releases needed: linux v4.19, linux v5.10. No e2fsprogs release.

## Reasoning per group

- 60, 61, 62 (superblock `*_hi` bytes, v4.19): the bytes were inside `s_reserved[98]` at v4.18 and are written as `upper_32_bits(now)` at v7.3, which is 0 before 2106; the two forms are byte-identical for any reachable time. Closed as `none`. The `i_crtime`/extra-epoch half of the ledger row is v2.6.23-rc1, before the cut-off.
- 63 (verity, v5.4): an introduction; v5.3 `ext4.h` has no verity symbol; no older form.
- 64 (epoch bits 3 decode, v5.4-rc1): `cd2d99229dc9` changes only `ext4_decode_extra_time`; the written form changed at v4.4-rc5 (`a4dad1ae24f8`), which is another change point.
- 65 (fscrypt context v2): v7.3 `fscrypt_new_context` still builds a version 1 context for a version 1 policy; the ioctl is the "option". The kernel never converts a context.
- 66 (EA inode hash): kernel clamps from v5.4-rc1 (`4881c4971df0`); libext2fs `ext2fs_set_ea_inode_hash` stores the raw hash, and `mke2fs -d` copies host xattrs (`set_inode_xattr`) into an EA inode when `ea_inode` is on and the value is above `EXT4_XATTR_MIN_LARGE_EA_SIZE`. Whether a value with bit 31 set can be produced and whether the host filesystem keeps the xattr is for Phase 2.
- 67, 68 (errcode byte, v5.6): v7.3 never writes 0 (`ext4_errno_to_code` falls back to `EXT4_ERR_UNKNOWN`); mke2fs/tune2fs write no error record. Reader side: ls.c prints the line only for non-zero. Newest writer is v5.5; v4.19 is the newest checkpoint in range. Migration `on-first-write`: `ext4_update_super` fills the first record only while `s_first_error_time` and its `_hi` are 0, which gives the mixed case.
- 69-72 (fast commit and jbd2): fast commit does not exist before v5.10 (`jbd2.h` at v5.9 has no `FAST_COMMIT` or `s_num_fc_blks`), so there is no older form; `e029c5f27987` (v5.10-rc2) and `9bd23c31f392` (v5.11-rc1, a rename plus helper) leave v5.10 and v7.3 with the same meaning of 0 (256 blocks); `fc750a3b44bd` is a scan-pass rule, no byte written.
- 73-75 (delete entry wipe, `6c0912739699`, first release v5.13): no option; v7.3 reads the form. v5.10 is the newest checkpoint in the range ending v5.12.
- 76 (DAX inline): `4811d9929cda` (v5.13-rc1); `EXT4_DAX_MUT_EXCL` includes `EXT4_INLINE_DATA_FL`, so the latest refuses `chattr +x` on an inline file and gates creation in `ialloc.c`.
- 77, 78 (FC inode tag): `6c31a689b2e9` (v5.16-rc1). v7.3 replays any tag length. Migration `on-mount` (replay); no extra case because the pre-mount image is EXT4-FASTCOMMIT-030.
- 79 (test_dummy_encryption): `5f41fdaea63d` (v5.19-rc1); `s_encrypt_algos` is never read or written by any v7.3 kernel code; mke2fs/tune2fs always write the algorithms.

## Unresolved, for the caller

1. The past-form writers that exist in v1.47.4 but are not options: `ext2fs_unlink` (debugfs `rm`/`unlink`, fuse2fs, used for 73-75) and the fuse2fs error log (no errcode, 67/68). I recorded those indexes as `older-driver` because the brief excludes debugfs and asks for an option. If fuse2fs counts as a second driver, 67, 68 and 73-75 could be built with e2fsprogs v1.47.4 alone; Phase 2 decides.
2. Indexes 60-62: a pre-4.19 kernel mounting an image whose superblock times lie beyond 2106 (hi byte non-zero, from `mke2fs` with `E2FSPROGS_FAKE_TIME`) would update only the low 32 bits. I did not record that as a case: it needs a clock past 2106 on the old kernel and no source I read describes it as a supported form. Raise it if such a mixed superblock is wanted.
3. `checkpoints.json` has no v5.15 release although `work/version/v5.15.*` exists (an earlier version of the checkpoint list). Indexes 77 and 78 name v5.10 (in `checkpoints.json`); v5.15 (the newest writer) would also be valid and is already read.
4. Index 66 depends on a value whose seeded crc32c has bit 31 set; Phase 2 picks the value.
