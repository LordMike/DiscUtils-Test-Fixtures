# Settle log: INTEGRITY (areas: integrity; features CSUM, PROJECT, QUOTA, VERITY)

Inputs read: `work/check/integrity.jsonl` (390 citation lines), `work/check/packets/integrity.jsonl` (61 cases), the integrity lines of
`work/dispatch-queue.md` and `work/wave2-notes.md`, `catalog/ext4/cases.jsonl` (read only; the patch was applied to a scratch copy and
`lint-catalog.py` gave 0 problems for these IDs), the ledger rows for CSUM/QUOTA/PROJECT. There is no `work/check/integrity.log.md`.
Source checks done in the cache (linux v7.3, e2fsprogs v1.47.4 with history): `git show <tag>:<path>`, `git log -S`, `git describe --contains`.
Patch: `work/settle/INTEGRITY.patch.jsonl` (72 ops: 14 set source, 14 set notes, 5 set since, 15 set written_by, 22 append source,
2 append interacts_with; 0 new, 0 retire). Several packet cases have later-added citations (13 cases; index shift): those were read too.

## Five found-false citations

| Case | Citation | Outcome |
|---|---|---|
| CSUM-006 #6 | 3103084afcf2 (doc escaping cleanup) | dropped; claim stands on super.rst, `ext4_init_metadata_csum`, mke2fs.c |
| CSUM-024 #1 | `ext4_init_inode_bitmap` (not in v7.3) | replaced by `fs/ext4/ialloc.c: ext4_read_inode_bitmap` |
| PROJECT-009 #3 | 885bf6b83252 (predates project) | dropped; tune2fs.c FEATURE_OFF and kernel citations stand |
| QUOTA-013 #5 | `vfs_load_quota_inode` (not in v7.3) | dropped; #6 `vfs_setup_quota_inode` shows the S_NOQUOTA claim |
| VERITY-007 #1 | fsverity.rst Merkle tree (no level order) | replaced by `ext4/verity.rst: Verity files` (root to leaf) |

## Per case

CSUM
- CSUM-001 agree. 002 agree. 003 agree (see version-dependent: kernel crc16 over the 64bit tail is already in v2.6.28). 004 agree. 005 agree. 007 agree. 008 agree.
- CSUM-006 fixed: #6 dropped; "whether debugfs can produce it is unverified" settled from `debugfs.c: do_features` (no consistency check) and `tune2fs.c update_feature_set` (clears gdt_csum when metadata_csum is on); written_by option corrected; two citations appended.
- CSUM-009 fixed (note): creator-OS skip is kernel only.
- CSUM-010 fixed: #3 ef7f38359ea8 dropped (no checksum field; states-contradicts claim); 814525f4df50 already cited.
- CSUM-018 fixed (note + citation): bit 0x2000 was `EXT4_FEATURE_INCOMPAT_BG_USE_META_CSUM` before v4.4 and never written (e2fsprogs v1.42.11 ext2_fs.h:727), so no past-form case.
- CSUM-019 agree. 021 agree. 023 agree.
- CSUM-020 fixed (note + citation): kernel skips the inode checksum for a non-Linux creator OS; libext2fs `csum.c` has no `s_creator_os` test.
- CSUM-022 fixed: `since` v5.6 -> v3.5 (the form is a wrong checksum on a metadata_csum volume; v5.6 only adds the recorded errcode, kept in notes); citation for extent block EFSBADCRC added (`__ext4_ext_check`, extents.c:497-499).
- CSUM-024 fixed: #1 replaced; "needs proof" removed from notes (stated from pass5.c and `ext4_init_block_bitmap`).

PROJECT
- PROJECT-001 agree. 003 agree. 005 agree. 006 agree (#3 1da177e4c3f4 is true but weak: it shows the 32-bit qid, kept).
- PROJECT-002 fixed: citation #4 text said the project inode is "only bounded by s_inodes_count and reserved inodes"; the function checks all three types the same way, text corrected; citation for the project magic 0xd9c03f14 added (effect text named it).
- PROJECT-007 fixed: `since` v4.5 -> e2fsprogs v1.43 (first release that sets the feature on an existing filesystem); written_by prose "old e2fsprogs/kernels wrote i_extra_isize 28" replaced by versions (kernel up to v4.3 sets s_want_extra_isize 28; v4.4 8b4953e13f4c adds i_projid; e2fsprogs v1.42.13 ext2_fs.h ends at i_version_hi).
- PROJECT-008 fixed: check line: `version_named` v1.43.6 contradicts `since` `e2fsprogs v1.43.6`: v1.43.6 is the release that stopped mke2fs writing the form. 66aae965 (v1.43.6~11): "it was possible to create file systems with a 128 byte inode and the project feature enabled" (the check ran before s_inode_size was set). New since `e2fsprogs v1.43` (080e09b4, v1.43-WIP-2016-03-15~36); written_by option names mke2fs v1.43..v1.43.5 and debugfs.
- PROJECT-009 fixed: #3 dropped.

QUOTA
- QUOTA-001 fixed: #13 (v1.42 RelNotes f_quota test line, names no feature) dropped; doc/code conflict on `usrquota`/`grpquota` mount options written into notes (ext4.rst says ignored by the filesystem, `ext4_enable_quotas` enables limits per option; case follows the code); `quota_inode_init_new` cited for the inode fields. `supersedes` QUOTA-019 is in place (symmetric with QUOTA-019 `superseded_by`).
- QUOTA-002 fixed (#6 dropped). QUOTA-003 fixed (#5 dropped): same f_quota test line.
- QUOTA-004 fixed (notes, 3 citations, interacts_with QUOTA-013): settles the clamp-audit item "version-0 container past form has no case": no past-form case. Evidence: kernel enables hidden inodes with `QFMT_VFS_V1` only; e2fsprogs v1.42 `v2_new_io` writes `version = 1`; version 0 is read (converted) from v1.46.5 (b30df8c3, v1.46.5~29); version 0 containers on disk are visible files = QUOTA-013 (ledger row "Hidden quota files must be version 1" says the same). `since` v2.6.33 kept.
- QUOTA-005 fixed: #7 dropped; `since` e2fsprogs v1.42 -> v2.6.33 (notes describe the version 1 tree, 72-byte entries, 14 per leaf; first writer is kernel 498c60153ebb, v2.6.33-rc1~311^2~4; the version-agnostic tree stays QUOTA-006/-007 at <= v2.6.28).
- QUOTA-006 agree. QUOTA-008 agree (#2 1da177e4c3f4 shows get/put_free_dqblk exist; kept).
- QUOTA-007 fixed: #3 884d179dff3a (pure file move) dropped.
- QUOTA-009 fixed: doc/code conflict on mount options written into notes naming both; `ext4_enable_quotas` cited.
- QUOTA-010 agree. QUOTA-012 agree. QUOTA-014 agree. QUOTA-016 agree.
- QUOTA-011 fixed: #7 dropped; `since` e2fsprogs v1.42 -> `<= v2.6.28` (kernel v2.6.28 `v2_write_file_info` already writes dqi_bgrace/dqi_igrace; same clamp as QUOTA-009); citation added.
- QUOTA-013 fixed: #5 dropped; notes say the header version is 0 (this is the version 0 container form); interacts_with QUOTA-004.
- QUOTA-015 fixed: notes said the entry is 48 bytes on 64-bit kernels; `struct v1_disk_dqblk` is 6 x u32 + 2 x unsigned long = 40 bytes on 64-bit (32 on 32-bit).
- QUOTA-017 fixed: #2 8fe81a3d53fb (flag rename, no quota content) dropped.
- QUOTA-019 agree with the record; `written_by.to` stays null (see unresolved).

VERITY
- VERITY-001 fixed: doc/code conflict in notes: fsverity.rst says "e2fsprogs v1.45.2", `lib/e2p/feature.c` has `verity` from v1.44.4 (absent v1.44.3) and the v1.44.4 RelNotes say mke2fs creates such filesystems; case follows the code; citation added.
- VERITY-002..009, -011, -012, -013, -015 fixed (written_by): `from` `e2fsprogs 1.44.4` -> `v5.4`. A verity file is written by the kernel ioctl (c93d8f885809, v5.4-rc1~125^2~3); e2fsprogs v1.44.4 only accepts and creates the feature flag. `since` v5.4 unchanged.
- VERITY-007 fixed: #1 replaced (above).
- VERITY-010 agree (since v6.3; the v6.1 constraint, Merkle block size == PAGE_SIZE == fs block size, is the ordinary 4K form already covered by -002..-009, so no past-form case). VERITY-014, -017, -019, -020 agree. (-008 notes already settled from `build_merkle_tree` data_size == 0; -016/-018 are retired.)

## Past forms added

None. Checked and not needed: bit 0x2000 `BG_USE_META_CSUM` (never written), QUOTA-004 version-0 container (QUOTA-013), VERITY-010 v6.1 form (ordinary 4K form), CSUM-004 e2fsprogs profile defaults (ledger rows already cover v1.43/v1.44.0).

## Version-dependent

- Kernel vs e2fsprogs, creator OS: kernel `ext4_inode_csum_verify/_set` skip inodes of a non-Linux creator OS (814525f4df50, v3.5); libext2fs `csum.c` does not (CSUM-009, -020).
- CSUM-022: EFSBADCRC recorded in `s_last_error_errcode` from v5.6 (878520ac45f9); earlier kernels return the error without recording.
- CSUM-003: kernel `ext4_group_desc_csum` covers the 64bit tail with gdt_csum already at v2.6.28 (64bit incompat since 0d1ee42f27d3, 2006); `since` stays e2fsprogs v1.42 because mke2fs first creates 64bit filesystems there (v1.41.3 has no 64bit handling).
- CSUM-004: `ext4.5.in` KERNEL SUPPORT table says metadata_csum "ext4 3.18"; code: feature accepted in the supported mask from v3.5 (e93376c20b70) with the checksum commits in the same series (e61539189606, 814525f4df50, 41a246d1ff75). Case follows the code (v3.5).
- PROJECT-007: kernel up to v4.3 writes i_extra_isize 28, v4.4+ 32 (INODE-002 owns the field).
- PROJECT-008: mke2fs v1.43 to v1.43.5 creates 128-byte inodes with the project feature; v1.43.6+ refuses.
- QUOTA-004/-013: hidden quota inodes are version 1 only; version 0 only as visible files; e2fsprogs reads version 0 from v1.46.5.
- QUOTA-001/-009: doc says the quota mount options are ignored; code uses them for limit enforcement.
- QUOTA-015: `v1_disk_dqblk` size is 32 bytes on 32-bit, 40 on 64-bit kernels.
- VERITY-001: doc names e2fsprogs v1.45.2, code v1.44.4; VERITY-010: Merkle block size below PAGE_SIZE from v6.3 (5306892a50bf, v6.3-rc1~214^2~8); v6.1 accepts only PAGE_SIZE.

## For the user

None of the dispatch-queue or wave2-notes lines for these IDs is marked for the user. Settled by evidence but a person may want to review: QUOTA-004 (no version-0 past-form case), QUOTA-005 since v2.6.33, QUOTA-011 since `<= v2.6.28`, PROJECT-007/-008 since `e2fsprogs v1.43`, CSUM-022 since v3.5.

## Not settled (source gaps, not decisions)

- QUOTA-019 `written_by.from/to`: the source read names no release that wrote a quota inode field pointing at an ordinary inode; `e2fsck_hide_quota` exists from 624e4a64 (v1.42-WIP-0916~29) and the reserved numbers 3/4 were fixed by the kernel in v3.6; the writer of the visible form before that was not found.
- `written_by.from` spellings in other cases of these features ("any", "Linux with CONFIG_QFMT_V2", "Linux (project quota support)", PROJECT-005/-006, QUOTA-009/-010/-012/-013/-014/-015, VERITY-014/-017/-019/-020) carry no version; left unchanged (not a contradiction of `since`; normalisation is a merge-time matter).
- Weak but true citations kept: e93376c20b70 (feature mask only) in CSUM-004..009; RelNotes v1.45.2 (e2fsck fix) in VERITY-002.

Files read in the cache: fs/ext4/{super,inode,ialloc,balloc,extents,verity,ioctl,ext4.h}, fs/quota/{quotaio_v1.h,quotaio_v2.h,quota_v2.c,dquot.c}, fs/verity/*, include/linux/projid.h, Documentation/admin-guide/ext4.rst (v7.3); kernel tags v2.6.28, v4.3, v4.4, v4.5, commit 814525f4df50; e2fsprogs misc/{mke2fs,tune2fs}.c, debugfs/debugfs.c, lib/ext2fs/{csum.c,ext2_fs.h,blknum.c}, lib/support/{quotaio.c,quotaio_v2.c}, lib/quota/quotaio_v2.{c,h} (v1.42), lib/e2p/feature.c (v1.44.3/4), commits 080e09b4, 66aae965, b30df8c3.

## written_by pass (added by orchestrator from the worker's follow-up report)
56 ops added (41 set written_by, 15 set notes); patch now 128 ops. Free-text written_by values replaced with a release or null; condition text (CONFIG_QFMT_V1/V2, CONFIG_FS_VERITY) moved to notes. QUOTA-019 stays null.
Judgement calls to review: QUOTA-004/-005 written_by.from e2fsprogs v1.42 -> v2.6.33; QUOTA-006..008/-011 -> <= v2.6.28 (follow since; e2fsprogs v1.42 no longer recorded). Releases taken from existing citations, no fresh git describe.
