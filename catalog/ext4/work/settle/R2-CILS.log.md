# R2 settle CILS (areas crypt, integrity, layout, super)

Patch: `work/settle/R2-CILS.patch.jsonl`, 45 ops (31 set, 1 new, 9 append, 4 retire) on 21 IDs (amended after the first delivery, see "Amendments"). Self-check: applied to a scratch copy of cases.jsonl (839 cases incl. the new one, the new ID renamed for the check), `lint-catalog.py` 0 problems, `check_refs.py` RESULT: OK. Sources read: linux and e2fsprogs git history in the cache (`git show`, `git grep`, `git describe --contains`).
Inputs: 89 check-r2 lines of 27 IDs in the four areas, plus the dispatch-queue lines from "round2-prep done".

## Per case

### crypt
- CASEFOLD-028, -029, -030, -031: agree (all 21 citations found; no version contradiction).
- CRYPT-001: fixed (decision). `since` e2fsprogs v1.43 back to v4.1; `written_by` from v4.1 with both routes; name, trigger, proof, notes updated; three citations appended (v4.1 ext4_fill_super, v5.18 __ext4_fill_super, 5f41fdaea63d). Re-read the source: at v4.1 `ext4_fill_super` sets INCOMPAT_ENCRYPT when `EXT4_MF_TEST_DUMMY_ENCRYPTION` is set, the mount is not read-only and the bit is clear; the same at v5.18 (`ext4_set_feature_encrypt`); 5f41fdaea63d is first contained in v5.19-rc1~172^2. `git grep` at v4.1, v5.18 and v7.3 finds no other writer of the bit and no use of `s_encrypt_algos` except the struct member. See "for the user" 1.
- CRYPT-004: fixed: `written_by.from` null to v5.4 (5dae460c2292, v5.4-rc1; the `since` was already v5.4).
- CRYPT-005: agree (9 citations found, v4.19 form already written into the case).
- CRYPT-006: fixed: `at` of source[10] held "cp 73: v5.15 writes zero ..." (a checkpoint note merged into the field); `at` is now v5.15 and the ref carries the statement; source[11] ref lost its leading "at v3.8"; `written_by.from` v6.7; notes say v5.4 to v6.6 write zero in bytes 4..7, the bytes v6.7 names `log2_data_unit_size`, so no past form (check lines #7, #8, #10). e2fsprogs `__reserved[4]` (check #4) is already in the notes.
- CRYPT-036: fixed: `written_by.from` v6.7; notes state the earlier IV unit (block or page index, equal to the data unit number for log2_data_unit_size 0): no past form.
- CRYPT-041: agree (6 citations found, Speck form already the past-form case v4.18..v4.19).

### integrity
- VERITY-001: agree. Doc/code conflict on the e2fsprogs version (v1.45.2 in fsverity.rst, v1.44.4 in feature.c and the RelNotes) is already in the notes and follows the code; "tune2fs can set, not clear" is already in the notes.
- VERITY-002: agree.
- VERITY-010: fixed: `at` of source[9] held "cp 72: at v5.15 ..." and is now v5.15 with the statement in the ref; db85d14dc5c5 (v6.3-rc1~214^2~3, removes the mount check `s_blocksize == PAGE_SIZE`) added as the citation of check line #7; notes say the pre-v6.3 form (Merkle block size = page size = filesystem block size) is the EXT4-VERITY-002 form: no past form. The removal of the blocksize==PAGE_SIZE check in v6.3 is therefore recorded.

### layout
- BIGALLOC-013: fixed (wording, check #0): bitmaps are allocated one block each, the inode table as a range, placement by block number without cluster rounding.
- BITMAPS-015: agree. Check #4 says `git describe --contains` fails for 0bf7e8379ce7 and the first tag is v2.6.26-rc6; the ref already says that. `since` stays "<= v2.6.28".
- BITMAPS-016: agree.
- BITMAPS-017: fixed (wording, check #3): `mark_uninit_bg_group_blocks` does not divide by the cluster ratio; the cluster bitmap collapses blocks of one cluster onto one bit.
- GROUPS-039: agree.
- GROUPS-040: fixed (check #0): at v1.41.3 `last_grp` is capped at `group_desc_count` (one past the last index), not "unlimited"; the ref says so. Cap off by one noted; the past form and its range (v1.41.9 last writer, bbb60e4f in v1.41.10) hold.
- GROUPS-012: fixed (decision), see below and "version-dependent" 2.
- RESIZE-021: fixed (wording, check #2): sparse_super2 enters `ext2fs_reserve_super_and_bgd` through `ext2fs_super_and_bgd_loc2` and `ext2fs_bg_has_super`.
- RESIZE-022: agree. SPECIALINO-028: agree (d23f88eb, v1.45.5, as cited).

### super
- FEATURES-015, FEATURES-016: agree on the doc/code conflict (both already in the notes, the code is followed). `written_by.option` now states that no tool or kernel writes the bit and only a manual debugfs `feature` command sets it (decision: a manual poke is not a writer). `since` is unchanged (the release that defines the bit). See "for the user" 2.
- SUPER-080: agree (7 citations found, v1.46.0 and v3.19-rc1 as cited).
- SUPER-081: fixed: notes add the doc/code conflict (super.rst "enabled by default on 3.18, hopefully" against the unconditional `set_opt` since 45f1a9c3f63d, v3.18-rc2) and the version range in which the kernel reads `EXT4_DEFM_BLOCK_VALIDITY` (v2.6.36 to v3.17; read at v3.16 super.c:3525); 45f1a9c3f63d appended as citation. The existing logical_effect already says v7.3 does not test the bit.
- SUPER-082: agree on version (check #3: first upstream release v1.41.13, as written). `written_by.option` as for FEATURES-015; trigger and proof rewritten to name only this case's fields (they listed `algorithm_usage_bitmap`, `prealloc_blocks`, `lpf_ino` copied from the split source case).
- SUPER-083: `written_by.option` as above; trigger rewritten; notes repaired (the old text ended in a fragment "Also covers stated the same") and now give the kernel v4.1 and e2fsprogs v1.43 definitions with the fc898cb9 message.

## Decisions applied

- CRYPT-001: since v4.1 (decision as dispatched, verified above).
- GROUPS-012: since e2fsprogs v1.43; `written_by` resize2fs -s. Read: `resize_group_descriptors` (fe12931f, first contained in v1.43, same code at v1.47.4:311) sets `s_desc_size = EXT2_MIN_DESC_SIZE` after clearing 64bit; mke2fs rejects `-E desc_size` without `-O 64bit` (also at v1.42, v1.43, v1.44.3) and `ext2fs_initialize` stores 0 without the feature; the kernel has no writer. Trigger, proof (superblock offset 0xFE, 0x0020 with the 64bit bit clear), notes and three citations updated. The old since "<= v2.6.28" described the kernel reader rule, which stays in the notes.
- JOURNAL-033/-059: not in my areas.
- huge_file i_blocks high bits (INODE-023, INODE-024, outside my four areas but assigned to me): see below.

### huge_file decision: no past-form case
Facts read: e2fsprogs 1ca1059f (first release v1.41.0): `ext2fs_iblk_add_blocks`, `ext2fs_iblk_sub_blocks` and `ext2fs_iblk_set` write `l_i_blocks_hi` only when the inode has `EXT4_HUGE_FILE_FL` (then the count is in filesystem blocks); otherwise `i_blocks += (blocksize / 512) * n` on the 32-bit field. 5d108070 (first release v1.41.10): on a huge_file filesystem they always write `l_i_blocks_hi` (512-byte units without the flag, filesystem blocks with it) and return EOVERFLOW without the feature. Kernel v2.6.28 `ext4_inode_blocks_set` (0fc1b451471d / 8180a5627d12, v2.6.25): high 16 bits written without the flag up to 2^48 sectors, flag and filesystem-block units above.
- Flagged form (INODE-024): bytes identical in v1.41.0 and v1.41.10; the kernel writes it automatically (above 2^48 sectors), so the old "debugfs only" was wrong and `written_by` now says kernel and e2fsprogs, with `from` "<= v2.6.28".
- Unflagged high bits (INODE-023): the kernel has written them since v2.6.25, so `since` stays "<= v2.6.28". The only difference in v1.41.3..v1.41.9 is that e2fsprogs library code on an unflagged inode adds to the 32-bit `i_blocks_lo` and wraps past 2^32 sectors without touching the high half. That is a miscount (a damaged value), not a defined form a reader must decode, and no release before v1.41.10 writes a different valid layout, so no past-form case is written; the facts are in INODE-023's notes with citations 1ca1059f (v1.41.0), 5d108070 (v1.41.10) and the kernel v2.6.28 function.

## Version-dependent (kernel vs e2fsprogs, or release ranges)

1. CRYPT-001: kernel v4.1 to v5.18 sets the encrypt bit alone under `test_dummy_encryption` (no `s_encrypt_algos`); e2fsprogs v1.43 writes the bit plus `s_encrypt_algos` {1, 4}. since follows the kernel.
2. GROUPS-012: kernel reads s_desc_size without 64bit as 32 since v2.6.28 or earlier; e2fsprogs reads it so from v1.44.3; the only automatic writer of a nonzero value is resize2fs -s (v1.43, value 32).
3. INODE-023 / INODE-024: kernel writes the high bits from v2.6.25, e2fsprogs from v1.41.0 (flagged inodes only) and v1.41.10 (every inode on a huge_file filesystem).
4. SUPER-081: kernel reads the `block_validity` default bit v2.6.36 to v3.17, ignores it from v3.18.
5. CRYPT-006 / CRYPT-036: context bytes 4..7 and IV unit differ from v6.7 only for nonzero `log2_data_unit_size`.
6. VERITY-010: Merkle block size = page size before v6.3 (equals the filesystem block size, as ext4 mounted verity only then).

## For the user

1. CRYPT-001 byte form: the dispatched decision (since v4.1) rests on the kernel setting the bit. The kernel route leaves `s_encrypt_algos` at 0 whereas the case's name and proof describe `{1, 4}` (mke2fs/tune2fs, v1.43). I applied the decision and widened name, trigger and proof to name both routes. Alternative if the corpus wants one case per byte form: keep CRYPT-001 at e2fsprogs v1.43 and add a past-form case "bit set, `s_encrypt_algos` 0" (v4.1 to v5.18, superseded by CRYPT-001). Not done, since it contradicts the decision as dispatched.
2. Cases with no automatic writer at all (FEATURES-015 `snapshot_bitmap`, FEATURES-016 `replica`, SUPER-082 `s_snapshot_*`, SUPER-083 `s_lpf_ino`): under the decision that manual debugfs pokes are not writers there is no writer release, so `since` remains the release that defines the bit or field (v1.42, v1.42.1, v1.41.13, v4.1). If `since` must be a writer release, these four have none; the alternative is to retire them as "reserved, never written" (the invariants side already treats unknown bits). Left as cases.

## Amendments (these replace the CRYPT-001 text, the FEATURES-015/-016 and SUPER-082/-083 text and "for the user" items 1 and 2 above) (orchestrator decisions after delivery; each op's `why` names them)

1. CRYPT-001 amended: the kernel route writes different bytes (bit set, `s_encrypt_algos` 0). CRYPT-001 is back to the mke2fs/tune2fs form: `since` e2fsprogs v1.43, original name, `written_by`, trigger and proof (no ops on those fields now); it gains `supersedes` NEW-SETTLE-CILS-001 and a notes text that names the kernel form. NEW-SETTLE-CILS-001 (past form, `since` v4.1, `written_by` v4.1 to v5.18, `superseded_by` EXT4-CRYPT-001) carries the kernel route with citations v4.1 `ext4_fill_super`, v5.18 `__ext4_fill_super`, 6ddb2447846a, 5f41fdaea63d. The earlier "for the user" item 1 is closed. The version-dependent item 1 now reads: kernel v4.1 to v5.18 writes the bit alone (NEW-SETTLE-CILS-001); e2fsprogs v1.43 writes the bit and `s_encrypt_algos` {1, 4} (CRYPT-001).
2. FEATURES-015, FEATURES-016, SUPER-082, SUPER-083 retired, reason "defined, never written by kernel or e2fsprogs (manual debugfs pokes do not count)". My earlier ops that edited their `written_by`, trigger, proof and notes were dropped. Link fixes: `interacts_with` of FEATURES-016 and SUPER-082 emptied; EXT4-FEATURES-016 removed from SUPER-076's and EXT4-SUPER-082 from FEATURES-009's `interacts_with`; notes of FEATURES-007, FEATURES-009 and SUPER-076 no longer name the retired IDs. The earlier "for the user" item 2 is closed. CSUM-018 and CSUM-019 notes mention "Merged EXT4-FEATURES-015/-016" for unrelated, older merged IDs and are left alone.

Anchor items that now need a not-relevant row in anchor-map.tsv (not edited by me):
- `EXT4_FEATURE_RO_COMPAT_REPLICA` (feature-flags, was FEATURES-016 only)
- `e2p:replica` (feature-flags, was FEATURES-016 only)
- `ext4_super_block.s_snapshot_inum`, `.s_snapshot_id`, `.s_snapshot_r_blocks_count`, `.s_snapshot_list` (struct-fields, were SUPER-082 only)
- `ext4_super_block.s_lpf_ino` (struct-fields, was SUPER-083 only)
- `EXT2_FEATURE_COMPAT_EXCLUDE_BITMAP` and `e2p:snapshot_bitmap` (feature-flags) list FEATURES-007,FEATURES-015: the 015 entry must drop and the rows stay mapped to FEATURES-007.
