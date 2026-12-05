# Merge run 7 (change-point decisions, v1.42.4, ledger assembly)

Not committed. `invariants.jsonl` not touched, `merge.py --apply` not run. Cases 841 -> 847 (+6 new). Status: 761 hypothesis, 2 not-relevant, 84 retired (763 non-retired).
Scratch (copies of the files before the run, id map): `<scratchpad>/merge7/`.

## Inputs and ops (`apply_patches.py`, merge-state.json run 8)

`apply_patches.py` now reads `work/ledger/*.patch.jsonl` (state key `ledger/<name>`, ranked with the version-survey patches). Dry run, then `--apply --rebase`, then `normalise_catalog.py` (`{}`).

| input | set (changed) | append (changed) | new | retire |
|---|---|---|---|---|
| ledger/decide-0-19 | 0 | 0 | 1 (0-001 kept; 0-002 dropped) | 0 |
| ledger/decide-20-39 | 0 | 0 | 1 dropped (20-002), 1 kept (20-001) | 0 |
| ledger/decide-40-59 | 0 | 0 | 1 kept (40-002); 40-001 and 40-003 dropped | 0 |
| ledger/decide-60-79 | 0 | 0 | 1 | 0 |
| ledger/decide-80-98 | 0 | 0 | 2 | 0 |
| v1.42.4 | 1 (1) | 33 (33) | 0 | 0 |
| decisions (`extra_ops`, new this run) | 4 | 26 | 0 | 0 |

New case ids (6): EXT4-STATE-029 (error fields left set by an e2fsck before v1.41.13, state VALID_FS), EXT4-STATE-030 (mixed error record: first record without errcode, later records with), EXT4-INODE-040 (mixed i_extra_isize on one volume, see below), EXT4-NAMES-019 (indexed directory hashed with both signednesses), EXT4-XATTR-035 (xattr block with signed and unsigned entry hashes), EXT4-CASEFOLD-032 (casefold htree directory with names placed by two foldings of ignorable code points). All hypothesis, `since` spelled by the script (the long `since` text of XATTR-035 and CASEFOLD-032 went into a source entry). Reverse `interacts_with` links added: 18.

## 1. Duplicates (merge-decisions.json `drop_new`; patch files untouched)

- NEW-DECIDE-20-002 vs NEW-DECIDE-80-001: same form. 80-001 kept (EXT4-XATTR-035); 20-002 dropped.
- NEW-DECIDE-0-002 vs NEW-DECIDE-40-002: read both. 0-002 is a volume made by e2fsprogs v1.42.4 (28-byte extra fields) and then written by a kernel from v4.4; 40-002 is the inode raised from 28 (or 4) to 32 on its first write. The bytes on disk are the same state: a volume holding inodes of i_extra_isize 28 (or 4) next to inodes of 32, created or raised by a kernel from v4.4. 40-002 kept as EXT4-INODE-040 (it also covers the ext3-era 4 and the `debug_want_extra_isize` exclusion); its name was reworded to the volume mix, and 0-002's notes, sources and `interacts_with` (INODE-009, INODE-012) were merged in through `extra_ops`. 0-002 dropped.
- Checked every other NEW-DECIDE-* against live cases (keyword scans over name/notes/trigger of non-retired cases) and against each other. Two more are not forms of their own, by the rule the decide step already used for index 31 and the 0-19 batch ("the migrated side is an existing case, so `migration` is recorded and no case"):
  - NEW-DECIDE-40-001 (CSUM_V2 journal after a read-write mount): the result (CSUM_V3 set, V2 clear, valid checksum, empty log after recovery) is the existing EXT4-JOURNAL-034. Dropped; sources and notes merged into EXT4-JOURNAL-034; ledger records 46..48 keep `migration: on-mount` and name EXT4-JOURNAL-034 in `new_cases`.
  - NEW-DECIDE-40-003 (pre-1970 time after e2fsck pass 1): epoch bits cleared, bit 31 of the base time kept, which is the existing EXT4-TIME-013. Dropped; sources and notes merged into EXT4-TIME-013; records 52 and 54 name EXT4-TIME-013.
  Contrast, kept: the cases where the old and the new form coexist in one structure or on one volume (NAMES-019, XATTR-035, CASEFOLD-032, STATE-030, INODE-040) and STATE-029 (no existing case has VALID_FS with error fields set).
  This is a judgement against the skill table ("Migrated volume: keep before and after"); the before and after images are kept in the ledger `migration` field. If the two dropped cases are wanted, remove their `drop_new` entries and the matching `extra_ops`.
- Ledger records that named dropped ids: `dropped_to_kept` in merge-decisions.json (`ledger` section) maps them (20-002 -> XATTR-035 through 80-001, 0-002 -> INODE-040, 40-001 -> JOURNAL-034, 40-003 -> TIME-013). The decide records for 24, 27, 29 and 84 did not name their mixed case in the JSON (only the logs did); `new_cases` was added there (XATTR-035, NAMES-019, XATTR-035).

## 2. Decisions on ledger records

- **fuse2fs** (e2fsprogs v1.47.4 source read: `misc/fuse2fs.c`, `lib/ext2fs/unlink.c`):
  - 73, 74, 75: `unlink_file_by_name` (called by `__op_unlink`, `__op_rmdir`, `op_rename`) calls `ext2fs_unlink`; `unlink_proc` adds the entry's rec_len to the previous entry's, or sets only `inode = 0` for the first entry of a block, and clears nothing. That is the old delete-entry form (DIR-023, DIR-024). A plain unlink through fuse2fs writes it. Recorded `latest-with-option`, option "fuse2fs (e2fsprogs v1.47.4): ...", `driver_needed` latest; the kernel up to v5.12 (checkpoint v5.10) stays in `notes` as the alternative. DIR-023 and DIR-024 `written_by.option` set (their `to` v5.12 is kept: it is the last kernel).
  - 67, 68: `__translate_error` writes `s_last_error_*` and, when `s_first_error_time` is 0, `s_first_error_*`, increments `s_error_count`, sets ERROR_FS, and never assigns `s_first_error_errcode` / `s_last_error_errcode` (the libext2fs error code is stored in `s_*_error_block`). It runs on I/O errors (EIO, EILSEQ, EUCLEAN), libext2fs corruption codes and `EXT2_ET_DIR_NO_SPACE`; other failures (missing file and so on) record nothing. So it is an automatic writer of the errcode-less record, but only when such an error occurs, not on every operation (the kernel is the same). Recorded `latest-with-option`, kernel v2.6.36..v5.5 (checkpoint v4.19) in `notes`. STATE-025 `written_by.option` set.
  - debugfs `rm` was not counted.
- **Indexes 40, 41, 43 (zero-fill threshold, "v3.6")**: read `ext4_ext_convert_to_initialized` at v2.6.28, v3.6, v3.8, v3.16. v2.6.28 writes the same 7-block form for the shapes of EXT4-EXTENTS-030: whole extent when `ee_len <= 14` (2412), tail when `allocated <= 7` (2443); a default fallocate raises i_size there (2986-2990), so the trigger's extents lie inside i_size. Differences that do not touch that shape: v2.6.28 also zero-fills beyond i_size (21ca087a3891 came in v2.6.35), v3.6 also has a head rule for extents above 14 blocks that v2.6.28 lacks. v3.8: `max_zeroout = s_extent_max_zeroout_kb >> s_blocksize_bits` is 0 at every block size (4f42f80a8f08), so it never zero-fills by threshold. v3.16: the KiB form (EXTENTS-027). Decision: `driver_needed` v2.6.28 (a checkpoint), `newest_writer` v3.6. **No v3.6 checkpoint added, no `work/version/v3.6.log.md`, no v3.6 patch.**
- **Index 4**: `at` is e2fsprogs v1.42.13 (c6889a64 first contained in v1.42.13~31; the 1.42.13 section of RelNotes v1.42.txt names it; `base_features` of v1.42.4 has no large_file). Row 7 of `ledger-candidates.jsonl` corrected (`versions` "e2fsprogs v1.42.13", `what`, sources). Consequence: the change point split. The large_file default is now change point 11 (v1.42.13, range v1.41.3..v1.42.12); the 1.42 introductions that the other ledger rows put at v1.42.0 (bigalloc rows 1, hidden quota inodes row 118) keep index 4 (recorded `none`, no past form: neither feature exists in v1.41.14, ext2_fs.h). The error-field row 128 no longer says "from 1.42" (see index 8), so STATE-005/006 and SUPER-049 left index 4.
- **Index 8**: rows 127, 128, 129 of `ledger-candidates.jsonl` now say debugfs `set_super_value` can set the error fields from e2fsprogs v1.42.11 only (RelNotes 1.42.11 section, a5116959 = v1.42.11~45); v1.42.4 and earlier cannot. The same wording went into the notes of the ledger record. EXT4-SUPER-049 notes were fixed by the v1.42.4 patch (e2fsck v1.47.4 does clear the error area).
- **Index 42** (ORPHAN-001, v3.7): row 108 corrected. v3.6 already wrote no orphan list on a no-journal mount (`ext4_orphan_add` returns 0 on `!ext4_handle_valid(handle)`, namei.c:2365 at v3.6); c9b92530a723 changed only the test. `versions` is now v2.6.29 only (the v3.7 mention moved into `what`), so the v3.7 change point is gone (99 -> 98) and the large_file split added one (98 -> 99). The decision text is folded into the record for the v2.6.29 point of the same row (decide index 28, final id EXT4-V-029, recorded `none`).
- **`work/version/v3.8.log.md`**: the claim that v3.8 zero-fills directly at the 32 KiB default is corrected (shift of 4f42f80a8f08: the value is 0 at every block size, `max_zeroout &&` is false).
- Extra record keys kept (`per_case`, `parts`, `notes`, `new_cases`, `newest_writer`); `note` merged into `notes`; `n/a` and missing values of a `none` record became `not-applicable` (migration `none`); the text of decide index 49 no longer points at the dropped NEW-Vv2.6.28-003.

## 3. Ledger (`catalog/ext4/ledger.jsonl`)

`tools/corpus/ext4/assemble_ledger.py` builds it (decide records + the `ledger` section of merge-decisions.json + merge-state `new_ids`); `tools/corpus/ext4/check_ledger.py` checks it (count against change-points.jsonl, ids `EXT4-V-000`..`EXT4-V-098` in order and unique, `at` equals the change point version, every case id exists, no NEW-* left, `recorded_as` values, an option for each latest-with-option record, `driver_needed` null / "latest" / a release in checkpoints.json).

- 99 records for 99 change points. Ids follow the index in the new change-points.jsonl. The corrections moved decide indexes 11..41 up by one (the large_file point at 11 is new, the v3.7 point 42 is gone, 43 and later keep their number): final id = decide id + 1 for decide 11..41; a record whose number changed carries `decide_id` (32 records: decide 11..41 shifted by one, and decide 004 -> 011 for the large_file record). References `EXT4-V-NNN` in record texts were remapped; the notes of the cases that cite decision records (V-003, V-050, V-051, V-053, V-067, V-068, V-081, V-091) name numbers that did not move.
- Counts by `recorded_as`: none 33, latest-with-option 22, older-driver 40, older-driver-both 4.
- Drivers needed (union): linux v2.6.28, v3.8, v3.16, v5.10, v6.12; e2fsprogs v1.41.3, v1.42.4, v1.43.9, v1.45.0; the latest driver (kernel v7.3, e2fsprogs v1.47.4, fuse2fs) for the latest-with-option records. Not needed any more: linux v3.6 (decided as v2.6.28) and linux v4.19 (67/68 now fuse2fs; v4.19 stays a checkpoint for the change points it covers).
- Case ids named: 159 distinct, all exist. Retired case named: EXT4-IFLAGS-014 (index 49; its change point names it and the record says it is retired).

## 4. Checks (all after the last change)

- `lint-catalog.py`: 0 problem(s). `lint-catalog.py --proved`: 761 problem(s), each "still a hypothesis after proving" (the 761 hypothesis cases; Phase 2 job).
- `anchors/check_map.py`: unmapped 0, missing case 0, no row 0, extra row 0, duplicate row 0; 1197 anchor items, 213 not-relevant, 847 cases. No map rows added: the new cases describe structures already mapped to live cases (error fields, i_extra_isize, hash fields, xattr hash, casefold).
- `check_refs.py`: RESULT: OK (847 cases). `coverage.py`: uncited rows 651, set aside 651, neither 0. `check_ledger.py`: RESULT: OK.
- `change_points.py` rerun after the ledger-candidates corrections: 99 change points, unparsed 0.
- Checkpoint set: linux v2.6.28, v3.8, v3.16, v4.19, v5.10, v6.12; e2fsprogs v1.41.3, v1.42.4, v1.43.9, v1.45.0. Diff from the set named in the brief: none (no checkpoint added or removed, no v3.6). Coverage counts changed only for v2.6.28 (52 -> 51: the v3.7 point left), v1.41.3 (22 -> 23) and v1.42.4 (19 -> 20): the v1.42.13 point (index 11).

## Not resolved / for the orchestrator

- The two dropped migrated-volume records (JOURNAL, TIME) are a judgement call, see section 1.
- The fuse2fs error log is written only for the errors listed above; whether a build wants to provoke one (a corrupted directory block, a full directory) is Phase 2.
- The `written_by` of the cases keeps one `to`; the fuse2fs writer is stated in `written_by.option` and in the notes of DIR-023, DIR-024 and STATE-025.
- Stable kernels and e2fsprogs point releases between the checkpoints were not traced (as in the decide logs).
