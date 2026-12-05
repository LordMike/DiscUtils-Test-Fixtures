# Merge run 3 (settle patches, v4.19/v5.15 reads, catalog-wide normalisation)

Not committed. Tools: `tools/corpus/ext4/apply_patches.py` (extended), new `tools/corpus/ext4/normalise_catalog.py`
(idempotent; per-case change log in `work/fix/merge3-normalise.log.jsonl` and `merge3-normalise2.log.jsonl`).
Full per-op detail of the apply is in `merge.log.md` (last run section). Cases 817 -> 837 (20 new records, 436 records changed or added).

## Script changes (apply_patches.py)

- Reads `work/settle/*.patch.jsonl`. Order: area patches, SINCE*, settle, version reads, CLAMP. All `set` ops of a run are applied
  before all `append` ops, so a later `append` to a case whose `source` a settle patch sets as a whole still lands (v4.19 and v5.15 contribute 57 appends, all applied).
- `merge-state.json` key bug fixed: `CRYPT/DIR/INODE/JOURNAL/SUPER/XATTR.patch.jsonl` exist in both `work/fix` and `work/settle`, so the bare
  file name collided and the apply would have re-applied the old fix patches on the next run. Settle files are now keyed `settle/<name>`; state
  repaired (a rerun says "nothing pending").
- New decisions keys: `drop_form` (out-of-scope past form: skip its `new` op and the ops that set a link to it, replace other mentions by
  text, redirect a link of a kept record via `link_replace`) and `extra_ops` (ops a decision adds). The old `drop_new` skips every op that
  mentions the id, which would have dropped kept records that mention the dropped form.

## Ops per input file (read; changed in brackets)

| File | set | append | new |
|---|---|---|---|
| settle/BTN | 31 (31) | 10 (10) | 1 |
| settle/CRYPT | 58 (58) | 0 | 1 |
| settle/DIR | 41 (41) | 0 | 0 (1 dropped) |
| settle/EXTINL | 53 (53) | 0 | 1 |
| settle/INODE | 74 (74) | 0 | 4 (1 dropped) |
| settle/INTEGRITY | 104 (104) | 24 (22) | 0 |
| settle/JOURNAL | 46 (46) | 23 (23) | 1 |
| settle/LAYOUT | 70 (70) | 0 | 1 |
| settle/STSPEC | 44 (44) | 26 (26) | 3 |
| settle/SUPER | 131 (129) | 0 | 5 |
| settle/XATTR | 21 (21) | 1 (1) | 1 |
| decisions (extra_ops) | 1 (1) | 0 | 0 |
| version/v4.19 | 2 (1) | 39 (39) | 1 |
| version/v5.15 | 3 (3) | 18 (18) | 1 |

Ledger: no pending ledger files (221 rows unchanged). Invariant leads: 63 collected (unchanged set).

## New IDs (20)

BTN-001 -> EXT4-TIME-031; CRYPT-001 -> EXT4-CASEFOLD-031; EXTINL-001 -> EXT4-INLINE-038; INODE-002 -> EXT4-INODE-039, INODE-003 -> EXT4-IFLAGS-020,
INODE-004 -> EXT4-LINKS-009, INODE-005 -> EXT4-LINKS-010; JOURNAL-001 -> EXT4-JOURNAL-058; LAYOUT-001 -> EXT4-SPECIALINO-028;
STSPEC-001 -> EXT4-ORPHAN-022, -002 -> EXT4-STATE-027, -003 -> EXT4-STATE-028; SUPER-001 -> EXT4-FEATURES-015, -002 -> EXT4-FEATURES-016,
-003 -> EXT4-SUPER-081, -004 -> EXT4-SUPER-082, -005 -> EXT4-SUPER-083; XATTR-001 -> EXT4-XATTR-034; v4.19 NEW-Vv4.19-001 -> EXT4-CRYPT-041;
v5.15 NEW-Vv5.15-001 -> EXT4-FASTCOMMIT-030. (Stored in `merge-state.json` `new_ids`.)

## Dropped as out of scope (cut-off rule, decisions `drop_form`)

- NEW-SETTLE-INODE-001 (i_extra_isize 24): kernel v2.6.23..v2.6.24, e2fsprogs v1.40..v1.40.11 (v1.41.0 has the 28-byte struct); every writer
  before the cut-off. Skipped: its `new`, `INODE-003 supersedes` it. INODE-002 (4-byte form, ext3 driver to v4.2, in scope) is now the direct
  predecessor of EXT4-INODE-003 (extra op); notes of INODE-003 and EXT4-INODE-039 say the 24-byte form exists and has no case.
- NEW-SETTLE-DIR-001 (e2fsck -fD name-sorted linear dir): e2fsprogs v1.28..v1.40.4 only. Skipped; `HTREE-027 supersedes` it skipped; HTREE-027
  notes say the form has no case.
- Checked and kept: INODE-002/-004/-005 (ext3 driver wrote them to v4.2, after v2.6.28; the ext3 driver is in scope as a writer of volumes the
  ext4 driver mounts, `fs/ext3` removed in v4.3-rc1), BTN-001 (kernel to v2.6.31), INODE-003 form IFLAGS-020 (to v2.6.29), CRYPT/EXTINL/
  JOURNAL/LAYOUT/STSPEC/SUPER/XATTR/v4.19/v5.15 new forms (all have a writer after the cut-off).
- Existing (older) past-form cases whose `written_by.to` is before the cut-off, not part of this merge, listed for the orchestrator:
  DIR-022 (e2fsprogs v1.39), DIR-025 (v1.29), HTREE-033 (v1.29), SPECIALINO-020 (v1.29), SPECIALINO-022 (v1.17), SPECIALINO-025 (mke2fs 0.2b
  only), SUPER-079 (v1.11), SUPER-021 (v1.39; also a read case). HTREE-026 (to e2fsprogs v1.41.3) and NAMES-018 (to v2.6.28) end at the
  cut-off release itself, so they are in scope. No decision taken.

## Conflicts (merge-decisions.json)

The script's own conflict check lists only disagreements among patches applied in one run (0). The three below are disagreements with an
earlier-applied patch (CLAMP), found by comparing every pending `set since/written_by` with the applied patches (also listed: SINCE-vs-settle
differences, which are the settle workers' deliberate corrections and were taken).
- EXT4-TIME-029 `since`: `<= v2.6.28` (BTN) over `v4.19` (CLAMP). The case is the 32-bit low field with a zero `_hi` byte; every kernel writes the
  low fields (`s_mkfs_time` from bd81d8eec043 v2.6.19-rc2), the `_hi` bytes are reserved zeros before v4.19. The non-zero `_hi` byte is a variant of
  the case (added by `normalise_catalog.py`: setting `_hi byte`, values zero / non-zero from v4.19, 6a0678a79bb3) and is in the notes.
- EXT4-MMP-006 `since`: `e2fsprogs v1.42` (SUPER) over `v3.0` (CLAMP). The kernel only reads `s_mmp_update_interval` (git grep at v3.0: `ext4.h` declares
  it, `mmp.c` reads it); the first writer of a custom value is mke2fs/tune2fs, 0f5eba75, first in v1.42.
- EXT4-FEATURES-009 `since`: `e2fsprogs v1.41.13` (SUPER) over `e2fsprogs v1.42.1` (CLAMP). After the split the case is `has_snapshot` (0x80) only,
  reserved by 6d0ed678 (v1.41.13); v1.42.1 is the replica bit, now EXT4-FEATURES-016 (since e2fsprogs v1.42.1).
- Not conflicts but recorded earlier and still applied: XATTR-010 `written_by` and `notes`, SUPER-054/-067, INODE-001, RESIZE-006 (v4.19 sets XATTR-010
  `written_by.from <= v2.6.28`; the earlier decision `{from null, to v6.1}` was kept, `from` null because `<= v2.6.28` is not a release; the
  v4.19 reader's value would also be valid and could replace it).
- Settle patches that set one field twice in one file (last wins, logged by the script): IFLAGS-019, INODE-005/-023/-025/-026/-029/-033/-034/-035,
  LINKS-005/-006/-008, OWNER-004 `source`; TIME-015, CSUM-022/-024, QUOTA-009/-013/-015 `notes`. For `source` the last list lost entries of an earlier
  list in INODE-025 (1), -026 (3), -033 (1), OWNER-004 (1); the INODE worker's log is the place to check that these were intended.
- Citations removed by the settle sets: 227 citations from 191 cases (settle workers drop `found=false` citations); 49 of them had been added by
  earlier patches (SINCE 27, SINCE4 18, CLAMP 2, HTREE 1, EXTENTS 1). 368 citations added. Two files lost their last citation (`debugfs/extent_inode.c`
  from EXTENTS-008/-034, `e2fsck/emptydir.c` from DIR-009): set aside in `sources-skipped.tsv` with the reason from the settle logs.

## Normalisation (normalise_catalog.py; per-case log in the two jsonl files)

- `written_by.from`: 109 changed; `.to`: 13 changed. Respelled (`1.42` -> `e2fsprogs v1.42`, `kernel v5.13-rc1` -> `v5.13`, `-rcN` dropped = first
  release containing it, `e2fsprogs 1.47.0` -> `e2fsprogs v1.47.0`). `from` at or before the cut-off -> `<= v2.6.28` (v2.6.23, v2.6.25, v2.6.26-rc1,
  e2fsprogs 0.5b, 1.05, 1.07, 1.19, 1.28, 1.30, 1.39, 1.40, 1.40.5, 1.41, 1.41.0, `<= v2.6.12`, mke2fs 0.2b). `to` stays an exact release.
- Set to null, text moved into `notes`: QUOTA-018 `from` (`any`); SPECIALINO-025 `to` (`mke2fs 0.2b`, a pre-1.0 release, not a release string).
  No other value was set to null.
- Hand spellings with a note: CASEFOLD-031 `from` `kernel v6.12-rc3` -> `v6.12`, `to` `kernel v6.13-rc2` -> `v6.12` (the last release containing the form;
  v6.13-rc1/-rc2 are tags only); ORPHAN-014..018 `from` `Linux 5.15 / e2fsprogs 1.47.0` -> `v5.15` (the e2fsprogs v1.47.0 writer is in the notes);
  EAINODE-014 `from` `v1.44.0-rc1` -> `e2fsprogs v1.44.0`.
- `since` `<= v2.6.12` -> `<= v2.6.28`: INODE-039, LINKS-009, LINKS-010 (3). `since` of INODE-038: `<= v2.6.28`, `written_by.from` now `<= v2.6.28`
  (was v2.6.25-rc1): consistent.
- Notes naming a case ID that is not in the catalog: 70 rewritten from "Merged EXT4-xxx-nnn:" to "Also covers:" (ID dropped). No ID in any record is missing from the catalog.
- `mkfs.ext4:-O` -> `mke2fs:-O`: 2 records (2 entries; the third text hit is a note).
- DIR-023: `requires mke2fs:-O ^dir_index` dropped; its trigger (create five files, unlink the third, kernel up to v5.12) does not need it.
- SUPER-021: two successors (SUPER-019, -020): `superseded_by` holds SUPER-019, the notes name SUPER-020 (already worded so); `check_refs.py` passes.
- QUOTA hidden-inode forms: after the INTEGRITY pass QUOTA-004/-005 `from` v2.6.33 (kernel), QUOTA-006..008/-011 `from` `<= v2.6.28`; the e2fsprogs v1.42
  hidden-inode writer (QUOTA-001..003, `mke2fs -O quota`) was no longer recorded. Appended one sentence naming it to the notes of QUOTA-004..008 and -011
  (6 records); `written_by.from` keeps the earliest release of either writer.
- Out-of-scope wording: INODE-003 and INODE-039 notes, HTREE-027 notes (3 edits).
- Anchor map rows extended (by hand, listed): TIME-031 (`EXT4_EPOCH_BITS`), INODE-039 (`ext4_inode.i_extra_isize`), LINKS-009/-010 (`EXT4_LINK_MAX`),
  JOURNAL-058 (`JBD2_FEATURE_INCOMPAT_64BIT`, `e2p:journal_64bit`, `journal_block_tag_s.t_blocknr`, `journal_superblock_s.s_feature_incompat`),
  SPECIALINO-028 (`EXT4_BAD_INO`, `mke2fs:-l`), ORPHAN-022 (`s_last_orphan`), STATE-027 (`EXT4_ERRORS_RO`, `mount:abort`, `journal_superblock_s.s_errno`),
  STATE-028 (`EXT4_FC_REPLAY`), FEATURES-015 (`EXT2_FEATURE_COMPAT_EXCLUDE_BITMAP`, `e2p:snapshot_bitmap`), FEATURES-016 replaces -009 on
  `EXT4_FEATURE_RO_COMPAT_REPLICA`, `e2p:replica`; SUPER-081 replaces -030 on the four `EXT4_DEFM_*` items; SUPER-082 replaces -076 on
  `s_snapshot_*`; SUPER-083 replaces -076 on `s_lpf_ino`; XATTR-034 (`h_blocks`); FASTCOMMIT-030 (`EXT4_FC_TAG_INODE`); CRYPT-041
  (`fscrypt_context_v1.{contents,filenames}_encryption_mode`). No row without a case. No row for IFLAGS-020, INLINE-038, CASEFOLD-031 (no anchor item of their own).

## Flagged for round 2 (not decided)

Cases of FASTCOMMIT, VERITY, CRYPT (fscrypt v2), EAINODE, CASEFOLD with `since` `<= v2.6.28`: none. ORPHAN: no orphan_file case has `since`
`<= v2.6.28` (ORPHAN-001 and -003 are the classic orphan list and only mention the file in their notes). `written_by.from` `<= v2.6.28` in those
features: none either.
Other items the settle logs leave to the user or round 2 (copied from the dispatch queue, unchanged): CRYPT-001 (did v4.1..v4.x set INCOMPAT_ENCRYPT
in the ioctl), GROUPS-012 `since` `<= v2.6.28` on a reader behaviour, EXTENTS-034 v4.18 vs `<= v2.6.28`, ORPHAN-008/-009/-012/-013 e2fsprogs v1.47.0
vs v5.15, EAINODE-009 v4.13/v4.14, CRYPT-004 supersedes CRYPT-005, INODE-011/-014 damaged-volume cases, the older all-writers-before-cut-off
cases listed above.

## Tool outputs (final state)

- `lint-catalog.py`: 0 problem(s) (no free-text `written_by`, no `unknown`, no missing `since`; `since` of retired FASTCOMMIT-023 / JOURNAL-046 is null).
- `anchors/check_map.py`: unmapped 0, missing case 0, no row 0, extra row 0, duplicate row 0; 1197 anchor items, 154 not-relevant, 837 cases.
- `check_refs.py`: RESULT: OK (1156 requires/excludes uses that are not IDs, 212 distinct values: informational).
- `coverage.py`: exit 0 (two rows added to `sources-skipped.tsv`, see above; 649 uncited rows all set aside).
- `apply_patches.py` dry run: "nothing pending".

## Checkpoints (`python tools/corpus/common/change_points.py --catalog catalog/ext4`)

93 change points, unparsed 0. Checkpoints now 8: linux v2.6.28 (cut-off), v3.8, v4.19, v5.15, v6.12; e2fsprogs v1.41.3 (cut-off), v1.43.9, v1.45.0.
Against {linux v2.6.28, v3.16, v4.19, v5.15; e2fsprogs v1.41.3, v1.43.9, v1.45.0}: v3.16 -> v3.8 (past-form ranges now start at v3.8, for example
INLINE-038 v3.8..v6.19 and the v3.2..v3.8 bigalloc xattr charge); v6.12 added (CASEFOLD-031 range v6.12..v6.12). e2fsprogs set unchanged.
`checkpoints.json` rewritten (key `checkpoints` only).

## Round 2

`work/check/round2-ids.txt`: 89 IDs = 53 non-retired cases with no line in any `work/check/packets/*.jsonl` (merge-2's 33 new cases and this merge's
20) plus the 37 cases whose `source` the v4.19/v5.15 reads changed (some overlap). Cases whose `source` the settle patches set or the settle
workers already checked are not in the list.
