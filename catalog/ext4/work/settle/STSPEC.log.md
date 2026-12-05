# Settle log: STSPEC (areas state, special)

Inputs: work/check/{state,special}.jsonl and packets, work/dispatch-queue.md and wave2-notes.md lines for ORPHAN, STATE, SPECIAL, SYMLINK.
Output: work/settle/STSPEC.patch.jsonl (44 set, 26 append, 3 new; every op has `why`). Self-check: patch applied to a scratch copy of cases.jsonl,
`lint-catalog.py` on the copy: 0 problems (whole file). cases.jsonl untouched. Sources read in the cache (linux v7.3, e2fsprogs v1.47.4, full history).

Check lines found false: STATE-005 #13 and SYMLINK-015 #2 (two of 289). Both fixed below. The check lines for the other 287 citations agree with the cases;
where "agree" is written, the check line was compared with the case wording and nothing contradicts it.

## Per case

### ORPHAN
- ORPHAN-001 agree.
- ORPHAN-002 fixed: the notes claim "ext4_orphan_get rejects a next pointer above s_inodes_count" had no citation; appended `fs/ext4/ialloc.c: ext4_orphan_get`.
- ORPHAN-003 fixed: same for the `ext4_can_truncate` requirement (appended the ialloc.c citation).
- ORPHAN-004 agree.
- ORPHAN-005 fixed, new past form. Settle item "ext3 symlink has no orphan add" (check line 3): at 1da177e4c3f4 `ext3_symlink` has no `ext3_orphan_add`;
  the citation stays for `ext3_unlink`, its ref now says so, and the creation paths are cited: df5e6223407e (slow symlink on the list while `__page_symlink` runs, first contained in v3.0-rc1),
  9b88f9fb0d2f (`err_drop_inode` clear_nlink + orphan add, v5.5-rc1), 84e21e3fb8fd (the `EXT4_ORPHAN_FS` branch in `__ext4_iget`, v7.0-rc6).
  Found while checking: `ext4_evict_inode` zeroes `i_data` of a fast symlink only from 407cd7fb83c0 (v4.13-rc1); at v2.6.28 `ext4_delete_inode` set only `i_size = 0`.
  So the form the case names (size 0, i_block not the target) is written from v4.13: `since` set to v4.13 (was `<= v2.6.28`), and the earlier form is NEW-SETTLE-STSPEC-001
  (since `<= v2.6.28`, written_by.to v4.12, i_size 0 with the target still in i_block). ORPHAN-005 `supersedes` it.
  The notes reference "Merged EXT4-SYMLINK-015" was stale (that ID now names the xattr-block case): reworded.
- ORPHAN-006 fixed: dropped citation f710b4b96ba2 (v2.6.34, only reserves the EA_INODE codepoints; shows no orphan EA inode form and no writer). `since` v4.13 stands on e50e5129f384 (first contained in v4.13-rc1; the same commit has `clear_nlink(ea_inode)` and `ext4_orphan_add(handle, ea_inode)`).
- ORPHAN-008, -009, -012, -013 fixed (`since`): check lines name "kernel 5.15; e2fsprogs 1.47.0". No Linux code sets the `orphan_file` compat feature or creates the file
  (fs/ext4 only defines the feature and sets `orphan_present`); mke2fs/tune2fs create it, first in e2fsprogs v1.47.0 (1d551c68 v1.47.0~42, 818da4a9 v1.47.0~41, tag v1.47.0).
  By the rule (earliest release, kernel or tool, that writes the form) `since` is `e2fsprogs v1.47.0` (was v5.15), `written_by.from` is `e2fsprogs 1.47.0`, citations and a notes sentence added. Same rule ORPHAN-019 and -010/-011/-021 already follow.
- ORPHAN-014 .. -018 agree, `since` v5.15 kept: the kernel is the writer of the entries and of `orphan_present` (commit 02f310fcf47f, v5.15-rc1), in a file an e2fsprogs tool created (see version-dependent).
- ORPHAN-010, -011 agree (the code read at v1.47.4 matches: `ext2fs_default_orphan_file_blocks`, the unparenthesised `2 << 20` / `8 << 20` macros, the cap at orphan.c:167).
- ORPHAN-019 fixed: `written_by.from` was "Linux 5.15 / e2fsprogs 1.47.0" while `since` is e2fsprogs v1.47.0; now `e2fsprogs 1.47.0`.
- ORPHAN-021 agree.

### STATE
- STATE-001 fixed (doc/code conflict): notes now name both: journal.rst says s_start == 0 does not imply a clean journal; the comment in `jbd2_journal_recover` says s_start is zero iff the journal was cleanly unmounted, and the code follows the comment. The case follows the code.
- STATE-002, -004 fixed: the check line shows the ext3 revision (1da177e4c3f4) keeps VALID_FS under `#if 0`, i.e. contradicts "Linux clears VALID_FS at mount". Replaced by `ext2_write_super` / `ext2_put_super` at the same revision
  (ext2 has no journal and clears the bit on a writable mount), and cited 0390131ba84f (ext4 without a journal, first contained in v2.6.29-rc1). `since` `<= v2.6.28` stays (ext2 writes the bytes); notes say ext4 itself cannot write the form before v2.6.29.
- STATE-003 fixed: the "jo; jw; jc (e2fsprogs 1.43 and later)" claim had no citation; appended 463eb921 (first release v1.43).
- STATE-005 fixed: dropped the false citation #13 (1da177e4c3f4 has no error-count or first/last-error fields). The correct ref 1c13d5c08728 (v2.6.36-rc1) was already cited.
- STATE-006, -007 agree. STATE-007 duplicates two citations of 878520ac45f9; left.
- STATE-008 fixed: `since <= v2.6.28` for the journal-recorded form had no kernel citation; appended `ext3_clear_journal_err` at 1da177e4c3f4 (sets ERROR_FS from the journal errno).
- STATE-009 fixed, new past form. Found: ext4_handle_error passes `-error` to `jbd2_journal_abort` only from 80d05f640a51 (v6.19-rc1); up to v6.18 and at v2.6.28 it passed `-EIO`, so the journal superblock s_errno differs. The case notes said "-EFSCORRUPTED" without a version.
  Notes and citations added; NEW-SETTLE-STSPEC-002 is the past form (since `<= v2.6.28`, written_by.to v6.18). At v2.6.28 the journal is aborted for every errors= policy except continue (remount-ro and panic both), same as v7.3. At v2.6.12 (ext3) errors=remount-ro did not abort (kept in version-dependent; before the cut-off).
- STATE-010, -011 agree.
- STATE-012 fixed (settle item): ext3 (2.6.12) and ext4 (v2.6.28) cleared `s_last_orphan` without a read-only test; c25f9bc6143f (first contained in v3.7-rc1) restricted it to a read-write mount. Cited and written into notes.
- STATE-013 fixed, split (settle item): the case mixed `ORPHAN_FS` and undefined bits (kernel preserves them, since `<= v2.6.28`) with `EXT4_FC_REPLAY` (only e2fsck writes it to disk, kernel never). Split:
  STATE-013 keeps ORPHAN_FS and undefined bits (name, notes, sources, `written_by.option` = debugfs set_super_value state); NEW-SETTLE-STSPEC-003 is the e2fsck-written FC_REPLAY case (since e2fsprogs v1.46.0, 3ba3ec0b is v1.46.0~22).
  Checked: no e2fsprogs or kernel code writes ORPHAN_FS to disk (e2fsprogs only defines `EXT3_ORPHAN_FS`).
- STATE-014, -015 agree (both carry the v6.1 reading and the 5bc27f4d73d3 note already).
- STATE-017, -023, -025 agree.

### SPECIAL
- SPECIAL-001, -002, -004, -005 agree.
- SPECIAL-003 fixed (settle item, tool-specific form): notes + citation: fuse2fs `op_mknod` stores the given `dev_t` raw (`i_block[1] = dev` when `dev & ~0xFFFF`), no `new_encode_dev`, unlike kernel and `do_mknod_internal`.
- SPECIAL-006 fixed: dropped citation 1da177e4c3f4 (check line: the import has no whiteouts; it shows only the device-number pattern, already shown by `__ext4_iget` at v7.3). Notes say what `since` names (cd808deced43, first contained in v3.18-rc2) and that the bytes equal any char device 0:0 with mode 0.
- SPECIAL-007 fixed: the ref named an `S_ISFIFO` branch that does not exist (shared branch with CHR/BLK/SOCK); reworded. The notes claim about e2fsck had no citation: added `e2fsck_pass1_check_device_inode` (used for char, block, FIFO, socket). Added the `do_mknod_internal` FIFO guard (always true) to notes; with st_rdev 0 both i_block words stay 0, no visible effect.
- SPECIAL-008 fixed: same wrong branch name in the ref.
- SPECIAL-009 fixed: notes said "debugfs ls -l -p or htree/ls shows the type"; debugfs `ls -l` prints `(file_type)` (debugfs/ls.c), `htree/ls` is not a command. Reworded and cited.
- SPECIAL-011 fixed: e2fsck claim in notes had no citation; appended `e2fsck_pass1_check_device_inode`. The v2.6.28 citation tests the `extents` mount option, not the feature flag; the on-disk statement is the same.
- SPECIAL-013 agree.

### SYMLINK
- SYMLINK-001 fixed: "Fast link dest" claim cited (debugfs.c `internal_dump_inode`); version history of the kernel's fast-symlink test written into notes (reading only): i_blocks based to v4.12, i_size based from 407cd7fb83c0 (v4.13-rc1), i_blocks again for inodes without EXT4_EA_INODE_FL from fc82228a5e38 (v4.15-rc4), feature test from b4cc4a407726 (v6.17-rc3).
- SYMLINK-002, -003, -004, -014 agree. (SYMLINK-003: extent-mapped symlinks come from e65187e6d0d5, v2.6.26-rc1, which is before the cut-off, so `<= v2.6.28` stands.)
- SYMLINK-005 fixed: the PATH_MAX (4095) and "e2fsck: len >= buflen invalid" claims in notes had no citation; appended `getname_long` and `e2fsck_pass1_check_symlink`.
- SYMLINK-010 agree on `since` v4.13 (e50e5129f384; the old "(since unknown)" is already gone). The notes claim "e2fsprogs always uses i_size since 1.44.0" had no citation: cf0be234 (v1.44.0) added; also ae7370a5 (v1.47.4) and fc82228a5e38.
- SYMLINK-015 fixed (check line false): 617ba13b31fb is the ext3-to-ext4 rename; the `ea_blocks` subtraction is already in `ext3_inode_is_fast_symlink` at 1da177e4c3f4, so it is older than the cut-off. Citation replaced, notes rewritten.
  e2fsprogs: the EA-block branch came with 0684a4f3 (2002-08-17), but its condition `i_size > 4 && i_block[1] == 0` is from ee504128 (2002-08-20; the earlier text was `i_size > 3 && i_block[1] != 0`); both are first contained in E2FSPROGS-1_28. ae7370a5 (v1.47.4) changed the no-EA-block branch. `since` `<= v2.6.28` stands.

## Version-dependent (kernel vs tool, or release vs release)

- orphan_file (ORPHAN-008/-009/-012/-013/-019): created only by e2fsprogs (mke2fs, tune2fs) from v1.47.0; the kernel (v5.15) reads and fills it and sets `orphan_present`. ORPHAN-014..018 keep v5.15 because the kernel writes their content.
- Orphan file size cap: kernel none before v6.18-rc1, 8 MiB (0a6ce20c1564) in v6.18, 512 blocks (7c11c56eb32e) from v6.19-rc1; e2fsprogs v1.47.0-v1.47.3 no cap and a 32..512 block default, v1.47.4 cap and default through unparenthesised macros (already in ORPHAN-010/-011/-021).
- Orphan fast symlink: i_data zeroed by `ext4_evict_inode` from v4.13-rc1 (new past form -001). `__ext4_iget` orphan-symlink exemption from v7.0-rc6 (reading only).
- Journal s_errno after an error abort: -EIO up to v6.18, the negated error from v6.19-rc1 (new past form -002). At v2.6.12 (ext3) errors=remount-ro remounted read-only without aborting the journal; the other policies aborted. At v2.6.28 ext4 aborts for every policy except continue.
- Orphan clearing on an errored fs: unconditional up to v3.6, read-write mount only from v3.7-rc1 (STATE-012).
- No-journal clean/dirty forms: ext4 without a journal from v2.6.29-rc1; the same s_state bytes written by ext2 before (STATE-002/-004).
- s_state FC_REPLAY: kernel in memory only (v5.10 onward), e2fsck persists it from v1.46.0 (NEW-SETTLE-STSPEC-003).
- Device numbers: kernel `new_encode_dev` and e2fsprogs `do_mknod_internal` agree; fuse2fs `op_mknod` stores the raw `dev_t` (SPECIAL-003). `do_mknod_internal` encodes FIFOs too (no visible effect, SPECIAL-007).
- Whiteout: ext4 writes it from v3.18 (RENAME_WHITEOUT); the bytes are those of a plain `mknod c 0 0` with mode 0 (SPECIAL-006).
- Fast-symlink test: see SYMLINK-001/-015 (reading only; bytes unchanged). e2fsprogs: i_size based from v1.44.0, valid_blk.c EA-block condition from E2FSPROGS-1_28 (ee504128), no-EA-block branch uses `ext2fs_is_fast_symlink` from v1.47.4.

## For the user

- ORPHAN-001..005, -007 class reading (from dispatch-queue, inv-check ORPHAN): the strict/lenient class depends on `errors=` (continue, remount-ro, panic); readers recorded warn-continue / error-return, not remount-ro; the classes would flip to strict under a remount-ro reading. Not decided here (invariants step, not a case question).
- `since` for the orphan_file forms: I applied the rule "earliest release, kernel or tool, that writes the form" literally and moved ORPHAN-008/-009/-012/-013 to e2fsprogs v1.47.0 while ORPHAN-014..018 stay at v5.15. If the intent is that `since` names the first release that defines the format (kernel v5.15), these four go back to v5.15 and `written_by.from` keeps the e2fsprogs release.
- ORPHAN-005 `since` moved from `<= v2.6.28` to v4.13 because the case's named form (zeroed i_block) starts there; the generic orphan symlink (unlink, creation failure) is the same bytes as ORPHAN-001 with a symlink inode. If the case should stay the broad "any orphan symlink", `since` goes back to `<= v2.6.28` and only the new past form is needed for the split.

## Not settled / left alone

- STATE-007 and STATE-025 note the `_hi` time bytes (v4.19, 6a0678a79bb3) with no case of their own; the TIME group owns them.
- SYMLINK-015 and SYMLINK-001: a commit message (fc82228a5e38) says ext3 filesystems made by 2.6.17 have fast symlinks created "in a specific way"; the source does not say how, so no case was written.
- Duplicate citations inside STATE-001/-007 (same file and symbol twice) left as they are.
