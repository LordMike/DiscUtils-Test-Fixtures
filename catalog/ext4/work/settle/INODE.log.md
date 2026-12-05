# settle INODE (areas: inode): log

Inputs: work/check/inode.jsonl (402 citations), packets/inode.jsonl (71 cases: IFLAGS 19, INODE 32, OWNER 12, LINKS 8), inode.log.md, dispatch-queue.md and wave2-notes.md lines naming these IDs.
Sources: linux v7.3 and e2fsprogs v1.47.4 caches (git show on tags and commits; git describe --contains; git merge-base --is-ancestor). WSL ~/csrc has no history and was not used.
Output: work/settle/INODE.patch.jsonl (75 set ops, 5 new records, each with `why`). cases.jsonl was not written. Self-check: patch applied to a scratch copy, lint-catalog.py reports 0 problems.

## Per case

- EXT4-IFLAGS-013: fixed: citation to the inodes.rst table dropped (no DAX row); gap written into notes; since v5.8 stands on b383a73f2b83
- EXT4-IFLAGS-017: fixed: written_by.from now v4.5 (040cb3786d9b)
- EXT4-IFLAGS-018: fixed: since <= v2.6.28 -> v2.6.30; wrong ext2 citation dropped; past form NEW-SETTLE-INODE-003 added
- EXT4-IFLAGS-019: fixed: pf.c citation dropped (no entry for these flags); doc citation added for the 'not in mainline' statement in notes
- EXT4-INODE-001: fixed: written_by.from 'ext2 1.0' (uncited) replaced by '<= v2.6.12' from the existing 1da177e4c3f4 citation
- EXT4-INODE-002: fixed: 1da177e4c3f4 citation dropped (shows the 4-byte form, now NEW-SETTLE-INODE-002)
- EXT4-INODE-003: fixed: since <= v2.6.28 -> v2.6.25 (i_version_hi added by 25ec56b51825); written_by; past form NEW-SETTLE-INODE-001 added
- EXT4-INODE-005: fixed: false e2fsprogs 0.5c citation replaced by the 1da177e4c3f4 ext3 super.c check
- EXT4-INODE-007: fixed: S0 ref reworded (0 is replaced by the default, not 'no extra fields'); case wording already followed the code
- EXT4-INODE-011: fixed: notes wording about the lower bound (kernel none, e2fsck reports nonzero below 4, tolerates 0); version-dependent kernel check noted
- EXT4-INODE-014: fixed: since <= v2.6.28 -> v5.5 (refusal added by 9803387c55f7); older behaviour in notes
- EXT4-INODE-015: fixed: false citation dropped; since and written_by.from -> e2fsprogs v1.41.0
- EXT4-INODE-022: fixed: added 1da177e4c3f4 citation (32-bit i_blocks only)
- EXT4-INODE-023: fixed: since <= v2.6.28 -> v2.6.25; 1da177e4c3f4 citation (shows absence) replaced by 0fc1b451471d
- EXT4-INODE-024: fixed: since <= v2.6.28 -> v2.6.25 (8180a5627d12 already cited)
- EXT4-INODE-025: fixed: both kernel refs reworded; mballoc.c citation added (review item)
- EXT4-INODE-026: fixed: kernel ref reworded; three citations dropped (doc without i_blocks, bitmap commit, 1.42.12 fix line); since e2fsprogs v1.42 stands on b2e6c86d and the v1.42 RELEASE-NOTES
- EXT4-INODE-028: fixed: false ef7f38359ea8 citation dropped; since <= v2.6.28 -> v2.6.25 (past form EXT4-INODE-038 already linked)
- EXT4-INODE-029: fixed: false citation replaced by 25ec56b51825; since <= v2.6.28 -> v2.6.25
- EXT4-INODE-031: fixed: false doc-escaping commit citation dropped; since <= v2.6.28 stands on the v2.6.28 ext4.h hurd2 citation
- EXT4-INODE-033: fixed: false ext4_free_inode citation and a duplicate dropped; doc/code conflict (signed vs unsigned dtime) in notes
- EXT4-INODE-034: fixed: doc citation moved to group_descr.rst, blockgroup.rst kept for INODE_ZEROED
- EXT4-INODE-035: fixed: doc citation reworded; group_descr.rst added
- EXT4-INODE-036: fixed: false citation dropped; since stands on the v2.6.28 s_inodes_count citation
- EXT4-LINKS-005: fixed: since <= v2.6.28 -> v2.6.23; 2.6.12 citation (32000) moved to the past form NEW-SETTLE-INODE-004
- EXT4-LINKS-006: fixed: since <= v2.6.28 -> v2.6.23; past form NEW-SETTLE-INODE-005 added
- EXT4-LINKS-007: fixed: since <= v2.6.28 -> v2.6.23
- EXT4-LINKS-008: fixed: since <= v2.6.28 -> v2.6.23; 2.6.12 citation dropped (shows the absence)
- EXT4-OWNER-004: fixed: false userns commit dropped; uidgid.h ref reworded; notes cite the source instead of 'the brief'
- EXT4-OWNER-005: fixed: citations added for the claim that Linux maps 0xFFFFFFFF to an invalid kuid; kernel/user.c is outside the pinned paths (see for the user)
- EXT4-OWNER-008: fixed: v1.07 RelNotes citation (past default) dropped; since e2fsprogs v1.42.8 stands on dc9cc7006a61
- EXT4-OWNER-010: fixed: duplicate doc citation with octal values dropped
- EXT4-OWNER-011: fixed: kernel ref reworded (setgid handling is in the VFS helper); fs/inode.c is outside the pinned paths (see for the user)
- EXT4-OWNER-012: fixed: since <= v2.6.28 -> e2fsprogs v1.07

Agree (check lines support the case, no change): IFLAGS-001, IFLAGS-002, IFLAGS-003, IFLAGS-004, IFLAGS-005, IFLAGS-006, IFLAGS-007, IFLAGS-008, IFLAGS-009, IFLAGS-010, IFLAGS-011, IFLAGS-012, IFLAGS-014, IFLAGS-015, IFLAGS-016, INODE-004, INODE-009, INODE-010, INODE-012, INODE-013, INODE-016, INODE-017, INODE-018, INODE-020, INODE-021, INODE-027, INODE-032, LINKS-001, LINKS-002, LINKS-003, LINKS-004, OWNER-001, OWNER-002, OWNER-003, OWNER-006, OWNER-007, OWNER-009.

Agree notes on items the dispatch queue listed for review:
- IFLAGS-014 (review): agree. Notes already state 0x800 was EXT4_ECOMPR_FL until 3edc18d84540 (v4.0-rc1) and that no kernel function set it; no case NEW-Vv2.6.28-003 exists in cases.jsonl, so there is no conflicting writer claim to settle. e2fsprogs never writes it.
- INODE-007 (review): fixed, see above. - INODE-025, OWNER-004, IFLAGS-018 (review): fixed, see above.

## New past-form cases

- NEW-SETTLE-INODE-001 i_extra_isize 24 (v2.6.23-v2.6.24; e2fsprogs v1.40-v1.40.11); superseded_by EXT4-INODE-003; supersedes NEW-SETTLE-INODE-002
- NEW-SETTLE-INODE-002 i_extra_isize 4 (ext3-era struct, ext3 driver to v4.2, ext4 driver to v2.6.22); superseded_by NEW-SETTLE-INODE-001
- NEW-SETTLE-INODE-003 (feature EXT4-IFLAGS) flag inheritance = parent flags minus INDEX and EXTENTS, to v2.6.29; superseded_by EXT4-IFLAGS-018
- NEW-SETTLE-INODE-004 (feature EXT4-LINKS) file link count max 32000; superseded_by EXT4-LINKS-005
- NEW-SETTLE-INODE-005 (feature EXT4-LINKS) directory with 31998 subdirectories; superseded_by EXT4-LINKS-006

The current-form cases carry the matching `supersedes` (INODE-003, IFLAGS-018, LINKS-005, LINKS-006). INODE-002 keeps `supersedes` INODE-003 (chain 4 -> 24 -> 28 -> 32).

## Version-dependent

- Default i_extra_isize follows sizeof(struct inode) - 128: 4 (ext3 struct; ext3 driver to v4.2, ext4 driver to v2.6.22), 24 (ext4 v2.6.23-v2.6.24; e2fsprogs v1.40-v1.40.11), 28 (kernel v2.6.25-v4.3; e2fsprogs v1.41.0 to before v1.43, bb767b2f / 080e09b4), 32 (kernel v4.4-rc1, e2fsprogs v1.43+). Kernel and e2fsprogs switch at different releases (INODE-002/-003, NEW-001/-002).
- Flag inheritance (IFLAGS-018): kernel to v2.6.29 inherits all but INDEX/EXTENTS; v2.6.30 uses EXT4_FL_INHERITED + ext4_mask_flags (8fa43a81b978, 2dc6b0d48ca0).
- Link limits (LINKS-005/-006/-007/-008): 32000 in the ext4 driver to v2.6.22 and in the ext3 driver to v4.2; 65000 plus dir_nlink from v2.6.23 (f8628a14a27e). e2fsprogs: e2fsck pass 4 stores link count 1 for a directory whose computed count exceeds EXT2_LINK_MAX, and fuse2fs decrements a parent count only above 1.
- i_version (INODE-028/-029): counter and i_version_hi exist from v2.6.25 (mount option i_version); always maintained from v6.1 (1ff20307393e). EXT4-INODE-038 (not in this packet, past form) still has since '<= v2.6.28' while its written_by.from is v2.6.25-rc1: same correction as INODE-028 applies (since v2.6.25).
- huge_file i_blocks (INODE-023/-024): kernel form from v2.6.25 (0fc1b451471d, 8180a5627d12); e2fsprogs v1.40 defines the field; the first e2fsprogs release that writes it was not traced.
- INODE-011: kernel rejects 128 + i_extra_isize > inode size from v2.6.28 (-EIO); the multiple-of-4 test is in v4.13, not in v4.4; v7.3 returns -EFSCORRUPTED. e2fsck: nonzero below 4 reported, 0 tolerated.
- INODE-014: kernel refuses the mount only from v5.5; v5.4 and earlier reset s_want_extra_isize and mount. e2fsck check from v1.43.3.
- INODE-015: tune2fs -I first released in e2fsprogs v1.41.0; v1.47.2 upgrades a revision 0 filesystem first.
- INODE-026 bigalloc i_blocks: e2fsprogs v1.42 (b2e6c86d in v1.42-WIP-0702); kernel cluster accounting follows d5b8f31007a9 (v3.2-rc1) and later.
- OWNER-008/-012 and INODE-001/-002: tool-only forms (mke2fs root owner default to v1.42.7, root_owner from v1.42.8; 256-byte default from v1.46.4).
- INODE-033 dtime: kernel sets it in ext4_evict_inode; debugfs kill_file_by_inode also sets it; documented as signed, coded as __u32 (doc/code conflict in notes).

## For the user (not decided)

- Source paths: OWNER-011 (S_ISGID parent rule lives in inode_init_owner, fs/inode.c) and OWNER-005 (init_user_ns uid_map in kernel/user.c) rest on files outside sources.json `paths`. Notes name them; no citation points at them. Decision: add fs/inode.c and kernel/user.c to the kernel paths and cite them, or leave as is.
- INODE-011 and INODE-014 describe damaged volumes the driver never writes (extra_isize past the inode; superblock fields above inode_size - 128). They stay cases here (their notes call them corrupt-state / negative tests); wave2 rule 6 would send such cases to invariants. Evidence: both rest on kernel refusals (-EFSCORRUPTED, v5.5 mount refusal) and e2fsck repairs.
- INODE-005: kept as a boundary case (inode size == block size) although the check for it is a rejection of larger sizes; citation now the 1da177e4c3f4 ext3 check.

## Not settled / limits

- The check files were taken as the reading of each cited place. For cases marked agree I compared the case wording with the check lines but did not re-read the source myself except where noted above (git history for versions and the lines I quoted).
- Past-form `written_by.to` values for NEW-SETTLE-INODE-002/-004/-005 rely on fs/ext3 being present through v4.2 and removed by c290ea01abb7 (v4.3-rc1); read from v4.2 ext3 ialloc.c, ext3.h and the commit's describe.
- NEW-SETTLE-INODE-003: the intermediate v2.6.30 masks differ from v7.3 (CASEFOLD, PROJINHERIT, DAX, VERITY-related flags added later); not split further.
