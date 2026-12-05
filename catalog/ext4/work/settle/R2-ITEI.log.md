# R2 settle ITEI (areas inode, time, extents, inline): log

Inputs: work/check-r2/{inode,time,extents,inline}.jsonl (110 citations, 0 not found), packets-r2 (16 IDs), dispatch-queue.md from "round2-prep done", cases.jsonl after merge run 4. Sources: linux v7.3 and e2fsprogs v1.47.4 caches (git show, git log -S, git describe --contains).
Output: work/settle/R2-ITEI.patch.jsonl (20 set ops, 1 new record, each with `why`). cases.jsonl not written. Self-check: patch applied to a scratch copy, lint-catalog.py reports 0 problems.

## Per case
- EXTENTS-031: fixed: BUG_ON quote completed (MAY_ZEROOUT, MARK_UNWRIT1, MARK_UNWRIT2) in three citations; cite 'at' label "cp 78" replaced by v5.15.
- EXTENTS-032: fixed: notes. The BUG_ON for written extents is not in v3.8 and is in v3.16: added by 357b66fdc8ad (first v3.9-rc4, release v3.9). The same commit message describes the extent marked unwritten again after the zero-out fallback (v3.0..v3.8). Citation added; 'at' label fixed. `since`/`written_by` unchanged.
- IFLAGS-016, IFLAGS-020: agree.
- INODE-028: fixed: notes state the EA_INODE exception exactly (doc: upper 32 bits of the xattr value refcount); 'at' label fixed.
- INODE-029: fixed: v4.19 function is `ext4_do_update_inode`; RelNotes v1.40 citation replaced by ext2_fs.h (doc/code conflict: RelNotes say l_i_iversion holds the high half, header and kernel keep the low half in l_i_version and the high half in i_version_hi; recorded in notes). written_by: from "<= v2.6.28" (kernel writes i_version_hi, 25ec56b51825 v2.6.25, v2.6.28 inode.c:4333-4337), option "debugfs set_inode_field" only for the small-counter case.
- INODE-037: fixed: citation states the in-memory extra_isize becomes nonzero. written_by stays null (no automatic writer: ext3 `ext3_xattr_ibody_set` refuses when i_extra_isize is 0; debugfs pokes do not count).
- INODE-038: fixed: v4.19 function `ext4_do_update_inode`; v5.15 fs/inode.c:1995 is in `file_update_time`; 'at' labels fixed.
- INODE-039: fixed: citation and notes carry the `ino >= EXT3_FIRST_INO + 1` condition.
- LINKS-009: agree.
- LINKS-010: fixed: `EXT3_DIR_LINK_MAX` is unused; ext3_mkdir tests the plain link count, so the 32000 limit applies to htree directories too (v2.6.12-rc2 and v4.2).
- TIME-015: fixed: v2.6.28 citation says the whole extra word is ones (no epoch mask), not "3 in the epoch bits". The encoding change that gives epoch 0 for pre-1970 values is a4dad1ae24f8 (v4.4-rc5), matching written_by.to v4.3.
- TIME-031: agree.
- INLINE-036: fixed: citation lists the ENCRYPT_FL exclusion and the directory exemption; new past form NEW-SETTLE-ITEI-001 (supersedes link set).
- INLINE-037: fixed: citation states system.data removal and the file-type condition.
- INLINE-038: agree.

## New past forms
- NEW-SETTLE-ITEI-001 (feature EXT4-INLINE): regular file created under a DAX-flagged directory on an inline_data fs is inline and carries DAX_FL; v5.8 (b383a73f2b83) to v5.12; superseded_by EXT4-INLINE-036. Before 4811d9929cda (v5.13) the ialloc.c MAY_INLINE_DATA state had no DAX test; EXT4_FL_INHERITED has included DAX_FL since v5.8. The commit has Cc: stable; backports were not checked.

## Decisions applied to other IDs in my areas (not in packets-r2)
- INLINE-018: written only by debugfs `feature inline_data` (manual poke): written_by.from null; since "v3.8" (flag defined by 67cf5b09a46f, already cited) instead of e2fsprogs v1.42.3.
- Other "debugfs set_inode_field only" cases in these areas (IFLAGS-014/-015/-019, INODE-011/-014/-020/-031/-032, OWNER-005, TIME-016) already have written_by.from null and a since not derived from the poke: no change.
- huge_file i_blocks high bits: handled by R2-CILS per the coordinator; INODE-022/-023/-024 not changed, no past form written here. (Data for that worker: e2fsprogs v1.41.0 1ca1059f, v1.41.10 5d108070; kernel v2.6.28 `ext4_inode_blocks_set` writes the high half without HUGE_FILE_FL and sets the flag only above 2^48 sectors; e2fsprogs never sets HUGE_FILE_FL.)
- CRYPT-001, GROUPS-012, JOURNAL-033/-059: not my IDs.

## Version-dependent
- EXTENTS-032 split-failure zero-out: v2.6.28 in `ext4_ext_convert_to_initialized`; v3.0..v3.8 in `ext4_split_extent_at` without the BUG_ON; v3.9 adds the BUG_ON; written-to-unwritten fallback (EXTENTS-031) only from v7.0.
- i_version (INODE-028/-029/-038): maintained only under `-o i_version` through v6.0, always from v6.1.
- Pre-1970 times (TIME-031/-015/-013): unmasked all-ones extra word to v2.6.31, epoch 3 v2.6.32..v4.3, epoch 0 from v4.4-rc5.
- Inline + DAX (INLINE-036 and NEW-SETTLE-ITEI-001): v5.8..v5.12 inline with DAX_FL, v5.13+ not inline for regular files; EA inodes also excluded from v6.15-rc1 (90c764b4b7f6), ENCRYPT_FL excluded in v7.3.

## For the user
- None decided for you. Open: stable-branch backports (4811d9929cda carries Cc: stable) would move NEW-SETTLE-ITEI-001's written_by.to for those branches; not checkable from the pinned tags.
