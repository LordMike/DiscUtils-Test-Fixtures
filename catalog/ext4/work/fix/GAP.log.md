# GAP: ledger gaps, written_by audit, invariant wording, stale docs

Not committed. `cases.jsonl`, `invariants.jsonl`, `ledger.jsonl` untouched. Files written:
`work/ledger/gap.records.jsonl` (6 records), `work/ledger/gap.candidates.jsonl` (4 rows), `work/fix/GAP.patch.jsonl` (13 ops),
`work/invariants/settle/S7.patch.jsonl` (3 ops), `not-covered.md` (regenerated), `briefs/_common.md` (case count). Scratch: `<scratchpad>/gap-ledger/`
(patch applied to a copy of `cases.jsonl`: `lint-catalog.py` 0 problems; hedge-word scan of the four new files: none).
Sources read this unit: linux v7.3 and tags v2.6.28, v3.16, v4.19, v5.6, v5.7-rc1 (git show/grep in the cache); e2fsprogs v1.47.4 and tags v1.41.3, v1.43.9, v1.45.0, v1.47.2, v1.47.3.

## 1. The eight live past-form cases without a ledger record

Scan: every non-retired case in `cases.jsonl` with `written_by.to`, `supersedes`, `superseded_by`, or a past-form phrase in `name`/`notes`,
against every `EXT4-*-NNN` id named anywhere in `ledger.jsonl`. Result: the eight plus EXT4-ORPHAN-010 (current form of ORPHAN-021). The keyword
hits on 21 other cases (HTREE-006..008/021/027, SUPER-024/028/080/081, INODE-023, QUOTA-015, RESIZE-012/013, SPECIAL-004/013, SPECIALINO-008,
BLOCKMAP-017, CASEFOLD-002/020, CRYPT-012/016) were read: none has an older form of its own that a release stopped writing, so none needs a record.

Why each was missing (cause is in the pipeline, `tools/corpus/common/change_points.py`, which I did not touch):

| case | why no change point | outcome |
|---|---|---|
| EXT4-CRYPT-041 | no ledger-candidates row for the Speck removal | new candidate row + record `EXT4-V-NEW-1` |
| EXT4-IFLAGS-016 | row 69 exists but has kind `old-only`; the script counts only `format-change` and `default-change` | new candidate row (format-change, v5.7-rc1) + `EXT4-V-NEW-2` |
| EXT4-JOURNAL-053 | no row of its own; it is the 64-bit twin of JOURNAL-052, which EXT4-V-047 names with JOURNAL-035 | (a) amended `EXT4-V-048` (adds JOURNAL-053; same v3.17 change, same checkpoint v3.16) |
| EXT4-ORPHAN-021 / -010 | row 219 (default-change, "e2fsprogs 1.47.4") names both, but the script skips a version equal to a pinned tag ("current as of the survey"); the change was made in the pinned release | record `EXT4-V-NEW-5`; no new row (row 219 stands, a second row would be a duplicate) |
| EXT4-SUPER-072 | rows 149 (tool-only) and 178 (format-change at 1.35, before the cut-off) name the backup's introduction, not the resize2fs fix | new candidate row (v1.41.7) + `EXT4-V-NEW-3` |
| EXT4-TIME-021, -025 | no row; and the recorded writer is wrong, see below | no ledger record; fix ops in `GAP.patch.jsonl` |
| EXT4-XATTR-011 | no row for the fuse2fs name filter | new candidate row (v1.47.3) + `EXT4-V-NEW-4` |

Decisions (id, at, recorded_as, driver_needed):

- `EXT4-V-NEW-1` CRYPT-041 (+CRYPT-016 linked): v4.20-rc1, `older-driver-both`, `v4.19`. v7.3 `fscrypt_valid_enc_modes_v1` has no Speck pair and
  `fscrypt_get_encryption_info` returns -EINVAL for an unsupported policy, so the latest cannot use the directory (names and contents need the
  older kernel); the context xattr is an ordinary v1 context. Kernel v4.18 to v4.19 write it; v4.19 is a checkpoint and the newest writer. No option of
  v7.3 writes it. Not checked: whether e2fsck or debugfs of v1.47.4 comment on modes 7 and 8 (not read).
- `EXT4-V-NEW-2` IFLAGS-016: v5.7-rc1, `older-driver`, `v4.19` (newest checkpoint inside v2.6.34..v5.6; v5.6 is the newest writer and not a
  checkpoint; v5.10 is past the removal). v7.3 and e2fsprogs v1.47.4 have no code for the flag (only a mask bit and "was here" comments), so the latest
  reads the volume without comment.
- `EXT4-V-NEW-3` SUPER-072: v1.41.7 (8a6ede8b, `git describe --contains` v1.41.7~13), `older-driver`, `e2fsprogs v1.41.3`. v1.47.4 resize2fs calls
  `fix_sb_journal_backup`; v1.41.3 resize2fs has no journal code, so the generic block mover leaves the backup stale when it moves inode 8's blocks.
  Migration: explicit e2fsck (PR_0_BACKUP_JNL).
- `EXT4-V-NEW-4` XATTR-011: v1.47.3 (010a73cd), `older-driver`, `e2fsprogs v1.45.0` (checkpoint inside v1.43..v1.47.2; v1.43.9 is one too). v1.47.4
  fuse2fs `validate_xattr_name` returns -EINVAL; the kernel has no handler; `mke2fs -d` (host files, or tar: only security.capability and gnu.translator)
  cannot write it. Read by the latest: kernel does not list it, e2fsck reports PR_1_EA_BAD_NAME, libext2fs reads the whole name.
- `EXT4-V-NEW-5` ORPHAN-021/-010: v1.47.4, `latest-with-option` (`mke2fs -O orphan_file -E orphan_file_size=<blocks>`: v1.47.4 honours an explicit
  size up to 8 MiB, so the old default sizes 32, num_blocks/4096 and 512 blocks are reproducible for block sizes up to 16 KiB; `orphan.c` differs
  between v1.47.3 and v1.47.4 only in the cap and the default sizing). **Stopped for one part**: an orphan file above 8 MiB (the old 512-block default at
  block sizes above 16 KiB, or an explicit size above 8 MiB) is written only by e2fsprogs v1.47.0..v1.47.3, none a checkpoint. Not recorded as built;
  kept in the record's `not_recorded` key. Orchestrator: add a v1.47.3 checkpoint, or drop that part (it is the trigger's "larger than 8 MiB" clause).
- `EXT4-V-048` amended: `cases` gains EXT4-JOURNAL-053, `change` and `notes` extended, two sources added (`journal_tag_bytes` at v3.16 and v7.3: 12 plus
  2 for CSUM_V2 gives 14 with 64BIT); the rest of the record is unchanged. Write-side check: ext4 sets the journal 64BIT bit for a 64bit filesystem
  (super.c:3984 at v3.16), so v3.16 with metadata_csum writes the 14-byte form; v7.3 reads and replays it.

TIME-021 and TIME-025 (no ledger record, written_by fixed): `WRITER.log.md` read the ext3 driver as creating files with `i_extra_isize` 0. The source says
otherwise: `ext3_new_inode` stores 4 for `ino >= s_first_ino + 1` and 0 only for `ino == s_first_ino` (fs/ext3/ialloc.c:514-522 at v3.16), and
`ext3_do_update_inode` zero-fills a new inode's raw bytes, so ext3 never writes the non-zero bytes at 0x84.. that TIME-021 is about; the only source
of non-zero bytes under `i_extra_isize` 0 is the reserved inodes of an mke2fs that left the bytes above 128 unzeroed (the `ext3_iget` comment, present
at v2.6.28 and v3.16; its release range is not given by anything read). TIME-025 is still written by v7.3: an inode with `i_extra_isize` 4 (ext3 form,
or `debug_want_extra_isize=4`, where `i_crtime` does not fit) that a kernel dirties is expanded by `__ext4_expand_extra_isize` (v2.6.28:
`ext4_expand_extra_isize`), which zero-fills, and `ext4_do_update_inode` stores crtime 0 (EXT4-INODE-040 path). So neither is a past form that a
release removed; `GAP.patch.jsonl` replaces both `written_by` values. TIME-021 now has no kernel or tool writer by the WRITER rule (only an old mke2fs):
whether it should be retired as "no automatic writer" is the orchestrator's call; I did not retire it.

Candidate rows hold `version_citation` entries that name the version (describe results for 578bdaabd015 v4.20-rc1, 4337ecd1fe99 v5.7-rc1, 8a6ede8b
v1.41.7, 010a73cd v1.47.3-rc1). Merge note: `change_points.py` should be fixed so that a `default-change` row at a pinned version with a past-form case
(`superseded_by` set) counts, and `old-only` rows whose case has `written_by.to` count; until then the three NEW records have no change-point index and
`check_ledger.py` (ids in order, `at` equals the change point) will need a rule for `EXT4-V-NEW-n`.

## 2. written_by.from against since: 38 live cases

Convention: `since` is the earliest release (kernel or tool) that writes the form. Rule I applied: a differing `from` is **convention-only** when `since`
names the release that introduced the structure, flag or feature the case describes (kernel or tool) and `from` is where the option listed in the
record first works (typically the first tool that creates the volume), or when the record shows an earlier writer or a documented pre-cut-off
occurrence; it is a **real error** when `since` is earlier than every writer the source shows (the value is only a value of an older field), or later than a
writer, or `from` names a writer that cannot exist yet.

Convention-only, no change (27): BLOCKMAP-022 (since e2fsprogs v1.42 = first 64bit filesystem; `from` v3.10 = the migrate route), CASEFOLD-004,
CASEFOLD-006 (kernel v5.2 flag; chattr +F of v1.45.1), CSUM-004, -005, -007, -008, -009, -010, -020, -023 (kernel metadata_csum v3.5; mke2fs v1.43),
CSUM-018, -019 (kernel csum_seed v4.4; mke2fs/tune2fs v1.43), EAINODE-014 (kernel ea_inode v4.13; the record shows 32-bit kernels v4.13 to v4.18 write
the same bytes), EXTENTS-005 (v3.5; v1.43), FASTCOMMIT-001 (v5.10; mke2fs v1.46.0), INLINE-018 (v3.8; v1.43), INLINE-031 and INLINE-035 (same release,
spelled "v1.43", "v1.43.0"; INLINE-035's `from` lacks the "e2fsprogs" prefix, a spelling only), PROJECT-001, -002, -003, -009 (v4.5; v1.43),
SPECIALINO-018 (RelNotes v1.06 documents a boot loader setting inode 5's mode; the in-tree writer is the v3.10 ioctl), SUPER-004 (RelNotes v1.20
documents revision-0 volumes with feature bits; the post-cut-off writer is the v6.18 ioctl), TIME-016 (ext3 driver writes `i_extra_isize` 4 up to v4.2,
EXT4-INODE-039; `from` v4.11 is the mount option), XATTR-014 (index constants from v2.6.12 and v2.6.19, Lustre writes index 5; e2fsprogs writes
index 8 from v1.43). Judgement items inside this group: CSUM-018/019, PROJECT-002/003/009, FASTCOMMIT-001, INLINE-018 and BLOCKMAP-022 name a kernel
release at which the kernel does not itself create the form; under a strict reading ("first release that writes the form") their `since` would move
to the tool release (v1.43, v1.43, v1.46.0, v1.43, v3.10). Left as they are; say if you want them moved.

Real errors (11), fixed in `work/fix/GAP.patch.jsonl` (each op has a `why`):

| case | was | fix | reason |
|---|---|---|---|
| EXTENTS-034 | since v4.18, from <= v2.6.28 | since `<= v2.6.28` | v4.18 is the depth bound (bc890a602471); `ext4_ext_grow_indepth` at v2.6.28 has no depth test, so the kernel wrote depth 5 before |
| JOURNAL-058 | since e2fsprogs v1.42, from <= v2.6.28 | from `e2fsprogs v1.42` (to v3.4 kept) | a 64bit filesystem needs mke2fs v1.42 (da3fc25b; v1.41.3 has no 64bit handling); the kernel range of the form ends at v3.4 |
| OWNER-005 | since <= v2.6.28, from e2fsprogs v1.42.8 | since `e2fsprogs v1.42.8` | the only writer is `mke2fs -E root_owner` (dc9cc7006a61); the kernel cannot store -1; the other citations are readers |
| INODE-011 | since <= v2.6.28, from v4.11 | since `v4.11` | only `debug_want_extra_isize` (670e9875eb14) writes a value that is not a multiple of 4 |
| TIME-017, -018, -019, -030 | since <= v2.6.28, from v4.11 | since `v4.11` | same option; every earlier writer stores 4, 24, 28 or 32 |
| SUPER-018, SUPER-042 | since <= v2.6.28, from v6.18 | since `v6.18` | only the tune ioctl (04a91570ac67) stores them; mke2fs/tune2fs -e validate, tune2fs -c 0 maps to -1 |
| XATTR-011 | since <= v2.6.28, from e2fsprogs v1.43 | since `e2fsprogs v1.43` | only fuse2fs setxattr (unfiltered until v1.47.2) writes index 0; the kernel has no handler |

OWNER-005, EXTENTS-034 and JOURNAL-058 (the three named in the brief) are all real errors, of the three kinds above. SUPER-004's "non-default
`s_inode_size` / `s_first_ino`" half still has no writer (WRITER-verify note); not changed here.

## 3. Invariants INLINE-008 and EXTENTS-028 (`remount-ro`)

The wording is in the check lines (`work/invariants/check/INLINE.jsonl`, `EXTENTS.jsonl`, `compare.jsonl`), not in `invariants.jsonl`.
Source: both sites call `ext4_error_inode`, which calls `ext4_handle_error(sb, force_ro = false, ...)`; `continue_fs = !force_ro && test_opt(sb, ERRORS_CONT)`.
With `errors=continue` it sets ERROR_FS, records the error and returns; the "Remounting filesystem read-only" step runs only for `errors=remount-ro`
(or an `s_errors` other than continue and panic, `ext4_set_def_opts`). `ext2fs_initialize` stores `EXT2_ERRORS_DEFAULT` = continue and `mke2fs` has no
default for `-e`/`errors`. Neither site returns an error code: `ext4_free_data` is void (EXTENTS-028; the message is in `ext4_free_data`, not
`ext4_free_branches`); `ext4_read_inline_dir` leaves ret 0 and the listing stops (readdir returns no error), `empty_inline_dir` warns and returns false
(INLINE-008). So the kernel action is warn-continue under the reading already used for EXTENTS-028's own class evidence and for the ORPHAN
invariants (S1: "flip to strict under a remount-ro reading"), not remount-ro.

Class: unchanged, both stay **strict**, which is also what the literal "remount-ro is strict" reading gives; but the basis differs. EXTENTS-028 rests on the
table row "a structure that contains itself is strict, always". INLINE-008 rests on "only the checker notices, and its fix discards data": e2fsck
`check_dir_block` raises PR_2_DIR_CORRUPTED (PROMPT_SALVAGE) and `salvage_directory` has the previous entry absorb the damaged one. `S7.patch.jsonl`
(3 ops, format of S6, not applied): INLINE-008 `class_evidence` (+4 entries: inline.c behaviour, `ext4_handle_error`, default `s_errors`, the e2fsck salvage with
the reading stated) and `checker` (PR_2_DIR_CORRUPTED, was empty); EXTENTS-028 `class_evidence` (+2 entries: `ext4_handle_error`, default `s_errors`).
Not changed: the two check lines still say `remount-ro` (a worker output, not patched here); correct them to `warn-continue` if they are regenerated.
Same wording found on two other check lines, outside the brief: EXT4-INV-DIR-025 (`ext4_empty_dir`, kernel_action remount-ro, class lenient,
write path: consistent only with the warn-continue reading, so under "remount-ro is strict" it would be a contradiction) and EXT4-INV-SUPER-022
(strict; the kernel forces a read-only mount with -EROFS, so the correct word is `refuse-rw-only`/forced read-only, class strict is from the e2fsck
report-only row, not from remount). Neither is patched.

## 4. Stale docs

- `not-covered.md` regenerated from `anchor-map.tsv` and `cases.jsonl` (the two hand-written top sections kept byte for byte; the previous file is
  at `<scratchpad>/gap-ledger/not-covered.before.md`): not-relevant cases 3 -> 2 (JOURNAL-051 is no longer not-relevant), anchor items 152 -> 213 (lists
  inode-flags and feature-flags are new), retired section 2 -> 84 retired cases in two subsections (25 not covered or out of scope, 59 covered by an
  invariant instead). `apply_patches.py write_not_covered` still works on it (it skips ids already present). The file says "Generated by
  merge_research.py", which no longer rebuilds it by itself since the later merges; this regeneration is a one-off script in the scratchpad.
- `briefs/_common.md`: "693 cases" -> "847 cases: 763 not retired, 84 retired".

## Unresolved, for the orchestrator

1. ORPHAN-021 part above 8 MiB needs e2fsprogs v1.47.3 (not a checkpoint): add a checkpoint or drop the part.
2. `change_points.py` gaps (old-only rows, pinned-version rows) and `check_ledger.py` handling of `EXT4-V-NEW-n` ids (see section 1).
3. TIME-021: no automatic writer after the fix; retire or keep.
4. The 8 judgement items in section 2 (convention-only group) if a strict "first writer" reading is wanted.
5. Check-line wording for INLINE-008, EXTENTS-028, DIR-025, SUPER-022 (section 3).
6. CRYPT-041: whether e2fsck/debugfs v1.47.4 report modes 7 and 8 was not read.
