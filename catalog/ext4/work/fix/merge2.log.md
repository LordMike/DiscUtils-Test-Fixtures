# Merge run 2 (interaction, checkpoint, clamp, refs patches)

Run by `python tools/corpus/ext4/apply_patches.py` (dry run, then `--apply --rebase`); full per-op detail is in run 3 of `merge.log.md`
(appended by the script, including the tool outputs). Not committed.

## Script changes (tools/corpus/ext4/apply_patches.py)

- Input glob now covers `work/fix/*.patch.jsonl` and `work/version/*.patch.jsonl` (read in place, not copied). Order: area patches, SINCE*,
  version patches, CLAMP last. `area_of` strips `.patch.jsonl` (was `split('.')[0]`, which named `v2.6.28.patch.jsonl` "v2").
  Idempotence is unchanged (hashes of applied files in `merge-state.json`).
- `merge-decisions.json` key `drop_new`: a `new` op and every op that mentions the dropped id are skipped and logged (patch files untouched).
- Invariant leads: `INTERACT-*` leads go to `work/invariants/leads-interact.jsonl` (9 rows), the others stay in `leads.jsonl` (54 rows).
  `invariants.jsonl` not touched.
- A second predecessor of one current case: the current case keeps the first in `supersedes`, the second is named in the current case's
  `notes`, and the second's own `superseded_by` is left empty so `check_refs.py` (reciprocity) passes.

## Ops per input file (read; changed in brackets, new records)

| File | set | append | new |
|---|---|---|---|
| INTERACT-DIRENT | 0 | 1 | 3 |
| INTERACT-GROUPS | 0 | 2 | 7 |
| INTERACT-IBLOCK | 0 | 12 | 4 |
| INTERACT-IEXTRA | 1 | 30 | 3 |
| INTERACT-SBJOURNAL | 2 | 13 | 4 |
| INTERACT-XBLOCK | 3 | 3 | 7 |
| REFS | 23 | 0 | 0 |
| v1.41.3 | 15 (14) | 38 | 1 |
| v1.42.11 | 1 (0) | 20 | 0 |
| v1.43.9 | 12 (11) | 21 | 0 |
| v1.45.0 | 7 (3) | 12 | 1 |
| v2.6.28 | 17 (16) | 33 | 2 (3rd skipped, see decisions) |
| v3.16 | 6 (3) | 33 | 1 |
| v6.1 | 15 (14) | 21 | 0 |
| CLAMP | 37 (37) | 76 | 0 |

No retirements. Cases 784 -> 817 (33 new, 260 records changed or added). No ledger files were pending (ledger rows 221 -> 221).

## New IDs

INTERACT-DIRENT-001..003 -> EXT4-CASEFOLD-028, -029, EXT4-DIR-026. INTERACT-GROUPS-001..007 -> EXT4-GROUPS-039, EXT4-RESIZE-021, EXT4-BITMAPS-015,
-016, -017, EXT4-RESIZE-022, EXT4-BIGALLOC-013. INTERACT-IBLOCK-001..004 -> EXT4-SYMLINK-016, EXT4-INLINE-036, EXT4-FASTCOMMIT-029, EXT4-INLINE-037.
INTERACT-IEXTRA-001..003 -> EXT4-INODE-037, EXT4-EAINODE-013, -014. INTERACT-SBJOURNAL-001..004 -> EXT4-JOURNAL-055, -056, EXT4-SUPER-080,
EXT4-JOURNAL-057. INTERACT-XBLOCK-001..007 -> EXT4-EAINODE-015..020, EXT4-XATTR-033. NEW-V1413-001 -> EXT4-GROUPS-040,
NEW-V1450-001 -> EXT4-CASEFOLD-030, NEW-V316-001 -> EXT4-INODE-038, NEW-Vv2.6.28-001 -> EXT4-NAMES-018, NEW-Vv2.6.28-002 -> EXT4-STATE-026.
(Mapping stored in `merge-state.json` `new_ids`; per-record lines in `merge.log.md` "New cases".)

## Decisions (all in merge-decisions.json)

- `drop_new` NEW-Vv2.6.28-003 (bit 0x800 as `EXT4_ECOMPR_FL`): per CLAMP.log.md nothing ever wrote it. Skipped: its `new` op and
  `set EXT4-CRYPT-005 supersedes NEW-Vv2.6.28-003`. Patch files unedited.
- `since` conflicts between CLAMP and the checkpoint patches: none. Only FASTCOMMIT-003/-004 get `since` from two files (v2.6.28 and v3.16
  patches) and both say v5.10; CLAMP sets none of the same cases to a different value. No checkpoint log needed to override CLAMP.
- Conflicts on `notes` (5 values) resolved by combining the compatible sentences from the readers (no fact dropped, the
  v1.42.11 "before 1.40.9" clause of RESIZE-006 not kept because no citation names those releases):
  EXT4-INODE-001, EXT4-RESIZE-006, EXT4-SUPER-054, EXT4-SUPER-067, EXT4-XATTR-010.
- EXT4-XATTR-010 `written_by`: v2.6.28 reader `{from "<= v2.6.28", to "v6.1"}`, v1.41.3 reader `to` = free text "kernel v6.1; e2fsprogs v1.46.5".
  Decided `{from null, to "v6.1", option null}` (release string; the e2fsprogs side up to v1.46.5 is in the notes, extended from the v1.45.0 reader).
  The brief's "release string or null" is met; `from` is null because `<= v2.6.28` is not a release (`since` carries it).
- Supersedes direction: every pair checked by the script (see `merge.log.md` run 3, "supersedes / superseded_by direction"): no flips, no flagged pairs.
  New pairs: CASEFOLD-001/-030, GROUPS-037/-040, INODE-028/-038, NAMES-015/-018, STATE-005/-026 (written_by.to or the readers agree).
  Second predecessors: EXT4-CASEFOLD-001 also supersedes EXT4-CASEFOLD-030 (named in its notes; link field holds -018); EXT4-JOURNAL-034 also supersedes
  EXT4-JOURNAL-053 (notes already named it; -053 `superseded_by` cleared). `check_refs.py` passes. Both fixes were applied to cases.jsonl directly
  (post-merge) and the script now produces the same result on a rerun.
- `since` text of EXT4-CASEFOLD-030, EXT4-EAINODE-013/-014 carried free text; respelled to `e2fsprogs v1.45.0` / `v4.13` with the text moved into a source entry.
- CASEFOLD-030 `interacts_with` listed retired CASEFOLD-014; the reference was removed (logged).

## Anchors

- `check_map.py` clean (unmapped 0, no row 0, extra 0). I extended three existing rows with the new cases whose structure is the anchor item:
  `ext4_super_block.s_encoding` += EXT4-CASEFOLD-030; `ext4_super_block.s_overhead_clusters` += EXT4-SUPER-080;
  `ext4_inode.osd1.linux1.l_i_version` += EXT4-INODE-038.
- ECOMPR: there is no `EXT4_ECOMPR_FL` / `EXT4_INODE_ECOMPR` item in `anchors/inode-flags.tsv` (the anchors are the v7.3 pin, where bit 0x800 is
  `EXT4_ENCRYPT_FL`), so there is no row to change to `not-relevant`; a row for a missing item would be an "extra row". Not added. The text the brief wants
  (`defined, never written by kernel or e2fsprogs (git grep at v2.6.28, v3.19, e2fsprogs v1.41.3, v1.42.11)`) is for the version-anchor lists
  if the orchestrator adds them; the evidence is in CLAMP.log.md and EXT4-IFLAGS-014's notes. Unresolved for the orchestrator.
- Cases dropped: none from the catalog (the dropped one never became a record).

## Tool outputs

- `lint-catalog.py`: 0 problem(s). `check_map.py`: all counts 0, 1197 anchor items, 154 not-relevant, 817 cases. `check_refs.py`: RESULT: OK
  (1132 requires/excludes uses that are not IDs, 214 distinct values: informational line, pre-existing). `coverage.py`: exit 0 (see merge.log.md).

## Checkpoints (`python tools/corpus/common/change_points.py --catalog catalog/ext4`)

79 change points, unparsed 0. Checkpoints: 7 before, 7 after, but not the same set.
- Before: linux v2.6.28 (cut-off), v3.16, v6.1; e2fsprogs v1.41.3 (cut-off), v1.42.11, v1.43.9, v1.45.0.
- After: linux v2.6.28 (cut-off), v3.16, v4.19, v5.15; e2fsprogs v1.41.3 (cut-off), v1.43.9, v1.45.0.
- Removed: v6.1, v1.42.11. Added: v4.19, v5.15. (Change-point numbering shifted: the new range starts for past forms, new ledger rows, and the
  CLAMP `since` changes.) `checkpoints.json` written (key `checkpoints` only).

## Unresolved

- ECOMPR anchor item (see Anchors).
- CASEFOLD-030 `logical_effect` still says "compare EXT4-CASEFOLD-014", which is retired (text, not a reference field).
- CASEFOLD-001 notes still say `s_encoding` value 1 is the only value any known e2fsprogs accepts; the 1.45.0 ascii form (0) is now covered by the added notes sentence.
