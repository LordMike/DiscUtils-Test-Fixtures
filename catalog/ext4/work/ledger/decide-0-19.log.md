# Decide, change points 0 to 19 (survey step 5)

Inputs read: `work/version/change-points.jsonl` lines 0-19, `checkpoints.json`, `cases.jsonl` (after merge run 6, read only), the
checkpoint logs v1.41.3 and v1.42.11 (their index numbers are shifted against the current file; I matched by content), the e2fsprogs
cache at v1.47.4 (worktree, plus `git show <tag>:<path>` and `git describe --contains` for other tags) and linux v7.3. Nothing was run.
Scratch: `<scratchpad>/DECIDE-0/` (gen.py, genpatch.py, cases-scratch.jsonl).

Output: `decide-0-19.jsonl` (20 records, one per index, ids EXT4-V-000 to EXT4-V-019), `decide-0-19.patch.jsonl` (2 `new` ops).
Self-check: every index once; every case ID exists; patch applied to a scratch copy of `cases.jsonl` (new IDs would be EXT4-STATE-029 and
EXT4-INODE-040) and `lint-catalog.py` reports 0 problems.

## Conventions I used (extra fields on the records)

- `recorded_as`: none | latest-with-option | older-driver | older-driver-both. For a composite row the record carries the outcome of the
  hardest past form; `per_case` (extra field) gives the outcome per case where they differ. `note` and `new_cases` are extra fields.
- `driver_needed` for e2fsprogs is written "e2fsprogs vX" and is the newest checkpoint release inside the range that wrote the past form
  (checkpoints: v1.41.3, v1.42.4, v1.43.9, v1.45.0).
- A past-form record is `latest-with-option` only when the latest tool writes the same bytes through an option or a profile/e2fsck.conf
  relation. A default that moved (a profile list, a journal length, a flex size accepted by -G) is `none` when it changes no form.
- New case only when the conversion by a newer driver leaves a state that no existing case describes. Where the migrated side is already
  a case (e2fsck -fD, e2fsck hiding quota inodes, e2fsck adding system.data, e2fsck clearing resize_inode, lazy init flags, large_file
  flag) I recorded `migration` and wrote no case.

## Per change point

- 0 htree slack: latest e2fsck with `indexed_dir_slack_percentage = 0` in e2fsck.conf gives slack = min_rec_len (12), the same close rule as
  v1.41.3 `left < 12`. latest-with-option.
- 1 flex_bg last-group corner case (GROUPS-040, <= v1.41.9): no option in v1.47.4 alloc_tables.c; v1.41.3 writes it; latest kernel accepts
  (ext4_check_descriptors bounds flex_bg tables by the filesystem). older-driver, v1.41.3. GROUPS-037 itself is row 9.
- 2 -G 1: RelNotes put it in the 1.41.12 section; same bytes through the profile at v1.41.3. none.
- 3 error fields: v1.41.13 e2fsck clears them (993988f6, unix.c); earlier e2fsck has no code for them. Past form is a migrated volume:
  new case NEW-DECIDE-0-001. older-driver, v1.41.3 (kernel v7.3 writes the fields).
- 4 large_file default: the ledger row says 1.42; commit c6889a64 and the RelNotes line are in v1.42.13 (`git describe --contains`:
  v1.42.13~31; `base_features` of v1.42.4 has no large_file, v1.42.13 has). I set `at` to v1.42.13. latest `-O ^large_file`.
  The kernel sets the feature on the first inode above 0x7fffffff (inode.c ext4_do_update_inode); both states are EXT4-INODE-021.
  bigalloc, quota and error-field parts of the row: introductions, no past form.
- 5 quota visible file: latest tune2fs always creates hidden inodes (50277515, v1.42.5~18); latest kernel needs inode 3/4 for read-write
  (ext4_enable_quotas fails, read-only mount skips quotas). older-driver, v1.42.4.
- 6 root_owner: `-E root_owner` without value stores getuid()/getgid(); equals the v1.42.7 bytes for a non-zero uid. latest-with-option.
- 7 quota fixes in 1.42.10: e2fsck behaviour and warning text; none.
- 8 lazy_itable_init: `-E lazy_itable_init=0|1` writes both values; kernel lazy init thread sets EXT4_BG_INODE_ZEROED on a read-write mount.
  latest-with-option, migration on-mount, no new case (EXT4-BITMAPS-008 covers both values).
- 9, 10 last flex group spacing (b1988056, v1.42.12~38): unconditional in v1.47.4; v1.42.4 has the old spacing. older-driver, v1.42.4.
  Row 10 repeats row 9.
- 11 v1.43.0 defaults and i_extra_isize: defaults are profile lists (64bit in v1.43 conf, metadata_csum in v1.44.0 conf; uninit_bg missing
  v1.43 to v1.43.3) reachable by -O. The 28-byte extra size has no latest writer (initialize.c and inode.c use the struct size, no
  option). Kernel v7.3 creates inodes with at least 32 and expands dirtied inodes: mixed volume, new case NEW-DECIDE-0-002.
  older-driver, v1.42.4. Kernel up to v4.3 (checkpoint v3.16) would be needed for regular files with 28 written by a mount; not decided
  further because e2fsprogs-written inodes (root, lost+found) already carry the form.
- 12 journal default length: a number, not a form; none.
- 13 e2fsck requires system.data (v1.43.4): checking rule; the byte form is INLINE-035 (row 16). none.
- 14 huge_file letter in libe2p: display only; none.
- 15 metadata_csum default in profile at v1.44.0 (v1.43.9 conf has uninit_bg only); large_dir introduction. latest-with-option.
- 16 60-byte inline symlink without system.data: no latest writer; latest kernel fails iget with -EFSCORRUPTED ("invalid fast symlink length":
  INLINE_DATA_FL without i_inline_off, i_blocks 0, size 60). older-driver-both, v1.43.9. Latest e2fsck repairs (migration explicit).
- 17 automatic meta_bg with resize_inode: latest mke2fs refuses the explicit pair and clears resize_inode in ext2fs_initialize; latest
  kernel mounts it and refuses only online resize (resize.c ext4_resize_fs). older-driver, v1.43.9.
- 18, 19 casefold of v1.45.0: latest map has one magic (utf8 12.1, flags 0); latest kernel accepts only magic 1 and stores any flags.
  EXT4-CASEFOLD-030 (ascii, magic 0, refused at mount) added to the cases of both rows. Only the kernel has ever defined magic 1 as
  12.1 (one commit adds the encoding to ext4.h), so no kernel release ever matched the 1.45.0 NFKD form. older-driver-both, v1.45.0.

## Unresolved / for the orchestrator

- Row 4: the change point's own version (v1.42.0) and the ledger text "announced in 1.42" are wrong for large_file; correct is v1.42.13.
  The ledger-candidates row (area layout, bigalloc/large_file) should be corrected by whoever owns it. Release range of the old default
  is v1.41.3 to v1.42.12, so checkpoint coverage by v1.41.3 and v1.42.4 holds.
- Row 11: kernel release that writes regular files with i_extra_isize 28 on a volume with s_want_extra_isize 28 is any kernel up to v4.3
  (EXT4-INODE-003 `written_by.to`); not re-derived here from kernel history.
- Row 3: whether e2fsck v1.41.3 can open a volume carrying features of a v7.3 kernel is a proving question (Phase 2); the build has to
  use an old-compatible feature set.
- The patch uses `NEW-DECIDE-0-001` and `NEW-DECIDE-0-002`; `NEWREF` in `apply_patches.py` accepts hyphenated names, checked by reading
  the regex only (apply_patches was not run).
