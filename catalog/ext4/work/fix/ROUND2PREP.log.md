# Round 2 preparation (lost citations, scope, packets)

Not committed. `cases.jsonl` untouched. Output: `work/fix/ROUND2PREP.patch.jsonl` (38 ops: 7 retire, 28 set, 3 append; each with `why`),
`work/check/packets-r2/<area>.jsonl`. Scratch: `<scratchpad>/R2PREP/` (scripts `rem.py`, `an.py`, `fz.py`, `cls2.py`, `mkpatch.py`; `removed.json`, `rem3.json`).

## 1. Lost citations

Pre-merge-3 state: no copy was kept in the repository; `<scratchpad>/VREAD-v5.15/scratch-cases.jsonl` (818 records, a scratch copy of the catalog
before merge 3) reproduces the merge-3 figures exactly (227 citations removed from 191 cases) when its `source` lists are compared with
today's by (kind, ref, at). Result per removed citation:

| Class | n | Decision |
|---|---|---|
| reworded, not lost: same commit or same file+symbol is in the case's list again with changed wording (BIGALLOC-001..010 and GROUPS-038 c6ed60cd and the v1.42 RELEASE-NOTES line, INLINE-012, JOURNAL-017/-029 `super.c:2289-2290`, ...) | 57 | (a) kept as is |
| check line `found: false` for this citation (initial-import commit 1da177e4c3f4 and 0.5b/1.05 imports that name no feature, wrong symbol, wrong file, RelNotes line about something else) | 74 | (a) dropped on purpose |
| the settle op's `why` names the citation's index ("citation 3 ...", "check line 7 ...") | 37 | (a) dropped on purpose |
| none of the above: settle `why` read one by one (list in `rem3.json`, class `other`) | 59 | (a) all: duplicate of another citation, ext2-only or rename-only commit, doc table without the row, citation moved to a split case (STATE-013 -> STATE-028, which carries the FC_REPLAY citations), RelNotes line in a 1.42.12 section that is a repair fix |

No citation was dropped by accident: **no `append` op is needed**. Checks behind that:
- All 49 citations that SINCE / SINCE4 / CLAMP / HTREE / EXTENTS had added fall in the classes above (SINCE4's c6ed60cd and v1.42 RELEASE-NOTES
  lines are reworded in place; the SINCE RelNotes lines of EXTENTS-020, INODE-026, JOURNAL-050, QUOTA-001/-002/-003/-005/-011, SUPER-060/-061,
  XATTR-024 are dropped because the check or the settle `why` says the line is a later-release fix or a test/build fix and does not show the claim;
  CRYPT-032/-037 `9bd8212f981e` is "citation 2" in the settle `why`; IFLAGS-018 `EXT4_FL_USER_VISIBLE` at v2.6.28 belongs to the past form IFLAGS-019,
  which still cites it).
- Sole version-naming rule: for every case with a removal, `since` and `written_by.from`/`.to` (when not `<=`) are still named by a remaining citation
  (`at` or `ref` holds the release as a whole token, not a prefix of a longer release). No removed citation was the only one naming its version. Gaps that
  were not caused by merge 3 and are not touched: GROUPS-005 `since` e2fsprogs v1.42.10, CSUM-010 / PROJECT-002 / PROJECT-009 `written_by.from`
  e2fsprogs v1.43, INLINE-001 / INLINE-031 `since` e2fsprogs v1.43 (both cite `doc/RelNotes/v1.43.0.txt`, which names 1.43.0; the strict token test does not match it): round 2 sees these cases only if in the id list.
- Multi-set cases (read set by set):
  - INODE-025: set 1 reworded the xattr.c citation, set 2 reworded the extents.c one, set 3 appended mballoc.c; the one "lost" entry is the old wording of set 1. Nothing dropped.
  - INODE-026: set 1 drops the `ext4_da_update_reserve_space` wording (reworded), set 2 drops bigalloc.rst (check: no i_blocks), set 3 drops `d5b8f31007a9` (bitmap init, not i_blocks), set 4 drops the v1.42.txt line (1.42.12 repair fix). Each has its reason in the `why`. Nothing to restore.
  - INODE-033: set 1 drops `ext4_free_inode` (no i_dtime reference), set 2 drops a duplicate `ext4_evict_inode (i_dtime)`. Nothing to restore.
  - OWNER-004: set 1 drops `2f6f0654ab61` (ACL id conversion, not the inode uid fields), set 2 rewords `uidgid.h` (KUIDT_INIT(-1)). Nothing to restore.
- Packets are therefore generated for the 89 IDs of `round2-ids.txt` only (no restored case).

## 2. Scope (cut-off: kernel before v2.6.28, e2fsprogs before v1.41.3; the ext3 driver counts)

Writers checked in the pinned trees (git objects at the named tags):
- DIR-022 retired. `56c8c592` (2007-03-31) sets the type; first contained in v1.40; `fix_dotdot_proc` at v1.41.3 sets `EXT2_FT_DIR << 8` when `filetype` is on. Only e2fsck pass 3 writes the form; last writer v1.39.
- DIR-025 retired. `fe5b72d1` first contained in e2fsprogs v1.30; `copy_dir_entries` at v1.41.3 adds the remainder to the previous `rec_len`; `link_proc` at v1.47.4 puts a new name into the split remainder; kernel `ext4_delete_entry` / `add_dirent_to_buf` at v2.6.28 never leave a separate trailing empty entry. Last writer v1.29.
- HTREE-033 retired. `e2fsck_rehash_dir` at v1.41.3 sets `fd.compress` for directories under two blocks and then clears `EXT2_INDEX_FL`; fs/ext4/namei.c at v2.6.28 sets `EXT4_INDEX_FL` only in `make_indexed_dir`. Last writer v1.29.
- SPECIALINO-020 retired. `64aecc4d` first contained in v1.30; pass3.c at v1.41.3 sets `i_mode = 040700` and mke2fs sets `fs->umask = 077`. Last writer v1.29. (A user `mkdir lost+found` with umask 022 produces the same bytes; the case is defined as the e2fsck-recreated one.)
- SPECIALINO-022 retired. `6fdc7a32` first contained in v1.19; `e2fsck_reconnect_file` at v1.41.3 passes `ext2_file_type(inode.i_mode)`. Last writer v1.17.
- SPECIALINO-025 retired. Only mke2fs 0.2b wrote it (pass1.c root inode check and `e2fsck/CHANGES` entry of 1993).
- SUPER-021 retired. `ext2fs_initialize` sets one hash flag on every new filesystem (`c = (char) 255` test; same lines at v1.41.3 and v1.47.4) since `f77704e4` (v1.40); fs/ext4 at v2.6.28 has no hash-flag code in super.c. Last writer v1.39. **It is also the only record of the read-side "neither bit set" state** (merge 3 called it "also a read case"); v7.3 `ext4_hash_info_init` still handles it. If the orchestrator wants that read case kept, drop the SUPER-021 retire op and the SUPER-019/-020/NAMES-018/HTREE-006..008 edits.
- **SUPER-079 kept.** In-scope writer: kernel online resize. `update_backups` (fs/ext4/resize.c at v2.6.28; fs/ext3/resize.c at v4.2) `memcpy`s the primary superblock over every backup copy, `s_block_group_nr` 0. The first line that sets the group number is `9a8c5b0d0615` (first in v6.1, `git describe --contains` v6.1-rc4~8^2~4; v6.0 resize.c has no `s_block_group_nr`). Patch appends two citations and a notes sentence; `written_by.to` is left at `e2fsprogs v1.11` (one release string; the kernel writer to v6.0 is in notes). Setting it to `v6.0` would add a change point at v6.1 in `change_points.py`: orchestrator's call.

Links: each retired case gets `interacts_with` `[]` and its `supersedes` / `superseded_by` null (retired cases keep no unreciprocated links, as in `REFS.patch.jsonl`).
Neighbours: DIR-021, DIR-005, HTREE-001, SPECIALINO-019, SPECIALINO-021, SUPER-019 `supersedes` null (no older in-scope past form exists for any of them);
`interacts_with` / `excludes` entries dropped in HTREE-001, -006, -007, -008, -016, DIR-009, INODE-033, NAMES-018, SUPER-019, SUPER-020; notes reworded in
SUPER-020 and NAMES-018 (they named SUPER-021). `anchor-map.tsv` rows still list the retired IDs (as for earlier retired cases; `check_map.py` passes).

Self-check on a scratch copy of repo + catalog (`<scratchpad>/R2PREP/copy2`, ROUND2PREP applied with `apply_patches.py --apply --rebase`): `lint-catalog.py` 0 problems,
`check_refs.py` RESULT: OK, `check_map.py` clean (837 cases), 7 cases retired, 22 records changed. (The first scratch copy also picked up another unit's pending
`work/version/v6.12.patch.jsonl`; it was removed for the second run, which is the one reported.) Real `cases.jsonl` unchanged.

## 3. Round-2 packets

`tools/corpus/ext4/make_check_packets.py` got two options (default behaviour unchanged): `--ids FILE` (only these cases) and `--out DIR` (only `*.jsonl` of that
directory are replaced). Run: `python tools/corpus/ext4/make_check_packets.py --ids catalog/ext4/work/check/round2-ids.txt --out catalog/ext4/work/check/packets-r2`.
Fields: `id`, `feature`, `subject`, `citations` (the case's `source`). 89 of 89 IDs packed, none retired. Per area: blockmap 0, crypt 9, dir 6, extents 2, inline 3,
inode 9, integrity 3, journal 14, layout 9, names 1, special 2, state 8, super 6, time 2, xattr 15 (total 89). 56 of the 89 are placed by the prefix table (not in a research file), printed by the script.
The packets were made before ROUND2PREP is applied; it changes the citations of SUPER-079 only, which is not in the list.

## Unresolved

- SUPER-021: retire (as the brief says) versus keep as the read-side case: orchestrator decides (see above).
- SUPER-079 `written_by.to`: kept at e2fsprogs v1.11 on purpose.
- Gaps in version-naming citations that predate merge 3 (GROUPS-005, CSUM-010, PROJECT-002/-009, INLINE-001/-031) are listed, not changed.
