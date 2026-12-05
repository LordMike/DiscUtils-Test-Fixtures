# Merge run 4 (round-2 prep, v3.8 and v6.12 reads)

Not committed. Per-op detail is in `merge.log.md` (section "Run 5"). Cases 837 -> 838 (1 new record, 87 records changed or added).

## Ops per input file (read; changed in brackets)

| File | set | append | new | retire |
|---|---|---|---|---|
| ROUND2PREP | 28 (28) | 3 (3) | 0 | 7 |
| version/v3.8 | 12 (12) | 62 (62) | 1 | 0 |
| version/v6.12 | 1 (1) | 17 (17) | 0 | 0 |
| decisions (extra_ops) | 2 (see below) | 0 | 0 | 0 |

Conflicts between patches: 0. Sets applied before appends (script rule).

## New ID

NEW-Vv3.8-001 -> EXT4-JOURNAL-059 (journal checksum v2 as written before v3.11; `since` v3.5, `written_by` v3.5..v3.10; past form of JOURNAL-033, reverse
`interacts_with` links added on JOURNAL-033, -052, -053). Cut-off rule: kernel writer v3.5..v3.10, after v2.6.28: in scope, kept.

## Retirements (ROUND2PREP, out of scope: every writer before the cut-off)

DIR-022, DIR-025, HTREE-033, SPECIALINO-020, SPECIALINO-022, SPECIALINO-025, SUPER-021. Note for the orchestrator: ROUND2PREP.log.md says SUPER-021 is also
the only record of the read-side "neither hash bit set" state (v7.3 `ext4_hash_info_init` still handles it); it was retired as the patch says. The edits to
SUPER-019/-020, NAMES-018, HTREE-006..008 are applied with it. To keep the read case, reverse the SUPER-021 retire.

## Decision: SUPER-079 (orchestrator override)

Added to `merge-decisions.json` `extra_ops` (the key under `conflicts` only applies where a patch sets the field): `set EXT4-SUPER-079 written_by` =
`{from null, to "v6.0", option null}`, with the reason: kernel online resize `update_backups` (fs/ext4/resize.c at v2.6.28; fs/ext3/resize.c to v4.2) copies the
primary superblock, `s_block_group_nr` 0, over every backup until 9a8c5b0d0615 (first in v6.1, `git describe --contains` v6.1-rc4~8^2~4) sets the group number.
The citations (kernel `update_backups` at v2.6.28, kernel-history 9a8c5b0d0615 at v6.1-rc4) were already appended by ROUND2PREP. The ROUND2PREP notes sentence said
"`written_by.to` names the e2fsprogs writer only"; that became false, so I replaced it by hand (one record edit) with "`written_by.to` is the last release of the kernel
writer; the e2fsprogs writer ends at v1.11 (doc/RelNotes/v1.11.txt)". The e2fsprogs side stays in notes. Effect: change point 79 (linux v6.1 past-form
INODE-028, INODE-038, SUPER-073, SUPER-079, older form to v6.0).

## Normalisation and cut-off rule

`normalise_catalog.py` rerun after the apply: no change (`{}`). Cut-off rule on EXT4-JOURNAL-059: kept (above). No past form was dropped in this run.

## Tool outputs (final state)

- `lint-catalog.py catalog/ext4/cases.jsonl`: 0 problem(s).
- `tools/corpus/ext4/anchors/check_map.py`: unmapped 0, missing case 0, no row 0, extra row 0, duplicate row 0; 1197 anchor items, 154 not-relevant, 838 cases.
  No row was added for JOURNAL-059 and none was needed (the check passes; its structure is covered by rows of JOURNAL-033).
- `check_refs.py`: RESULT: OK (838 cases).
- `coverage.py`: exit 0; uncited rows 649, all set aside, 0 neither cited nor set aside.
- `apply_patches.py` dry run before apply: pending ROUND2PREP, v3.8, v6.12 only; applied once.

## Checkpoints (`python tools/corpus/common/change_points.py --catalog catalog/ext4`)

95 change points (was 93), unparsed 0. Checkpoints 9: linux v2.6.28 (cut-off), v3.8, v3.16, v4.19, v5.15, v6.12; e2fsprogs v1.41.3 (cut-off), v1.43.9, v1.45.0.
Diff from {linux v2.6.28, v3.8, v4.19, v5.15, v6.12; e2fsprogs v1.41.3, v1.43.9, v1.45.0}: one checkpoint added, linux v3.16; e2fsprogs set unchanged; nothing removed.
v3.16 covers change-point indexes 46..63, 65..74, 76, 77, 79, 80, 82, 84, 85, 86, 88..94 (43). The first two (46: JOURNAL-035/-052 past form v3.5..v3.16; 47: JOURNAL-034/-033 past form v3.11..v3.16) have older forms that end at v3.16, which none of the old checkpoints sits on, so the minimal cover now needs v3.16 (JOURNAL-059 adds the v3.11 change point, index 45, whose older form v3.5..v3.10 v3.8 covers). `checkpoints.json` rewritten (key `checkpoints`).
