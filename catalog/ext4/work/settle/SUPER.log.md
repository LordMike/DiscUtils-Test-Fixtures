# settle SUPER (areas: super): FEATURES, MMP, SUPER cases in work/check/packets/super.jsonl

Sources: linux v7.3 and e2fsprogs v1.47.4 from the Windows cache `C:/Users/MichaelBisbjerg/.cache/corpus-src` (git history for `git log -S`, `git describe --contains`, `git tag --contains`; the e2fsprogs cache lacks some tags such as v1.39, so those releases are taken from RelNotes). Inputs: work/check/super.jsonl, work/check/packets/super.jsonl, dispatch-queue.md, wave2-notes.md.

Check result: 89 cases, 504 citations, 13 found=false. Each is dropped or replaced below (FEATURES-009 #3, -010 #6, MMP-011 #5, SUPER-019 #11, -020 #8, -021 #5, -023 #8, -038 #2, -044 #1/#5, -053 #2, -065 #2, -066 #1).

## per case

- EXT4-FEATURES-001: agree. Citations found; states match the case wording.
- EXT4-FEATURES-002: agree. Citations found; states match the case wording.
- EXT4-FEATURES-003: fixed. Citation [3] named the ext2-only mask EXT2_FEATURE_COMPAT_SUPP (0); replaced by EXT2_LIB_FEATURE_COMPAT_SUPP in ext2fs.h. Notes claimed the ext2/ext3 mount paths test unknown compat bits; ext2_feature_set_ok / ext3_feature_set_ok (super.c v7.3) test only incompat and ro_compat, and the generated ext4_has_unknown_ext{2,3,4}_compat_features functions have no caller. Notes rewritten.
- EXT4-FEATURES-004: agree. Citations found; states match the case wording.
- EXT4-FEATURES-005: agree. Citations found; states match the case wording.
- EXT4-FEATURES-006: fixed. Dropped citation [7] (3103084afcf2: doc escaping only, names no feature version). Doc/code conflict on DIR_PREALLOC (doc: prealloc only when the bit is on; pass1.c check_blocks tests s_prealloc_dir_blocks regardless) written to notes. imagic_inodes and dir_prealloc not split: same reader-visible behaviour and both older than the cut-off.
- EXT4-FEATURES-007: fixed + split. Split candidate from the clamp audit settled as a split: lazy_bg (e2fsprogs 1.39, RelNotes v1.39 + f5fa2007 2006-05-08, older than the cut-off) and exclude_bitmap (89efc88e 2011-09-15, first release v1.42) have different introducing releases. The case keeps lazy_bg; NEW-SETTLE-SUPER-001 holds exclude_bitmap. Doc/code conflict for 0x100 (doc: not defined in kernel or e2fsprogs; ext2_fs.h defines it, feature.c names it snapshot_bitmap) written into the new case notes.
- EXT4-FEATURES-008: agree. Citations found; states match the case wording.
- EXT4-FEATURES-009: fixed + split. Citation [3] (1da177e4c3f4) found=false: dropped. Since v1.42.1 belonged to replica only; has_snapshot was reserved in 6d0ed678 (first release v1.41.13), so since is e2fsprogs v1.41.13; replica split into NEW-SETTLE-SUPER-002 (991211f6, v1.42.1). Not in the dispatch list of split candidates; split because the two bits have different introducing releases and different doc rows.
- EXT4-FEATURES-010: fixed. Citation [6] (1da177e4c3f4) found=false: dropped; added 611d3413 (v1.44.3-rc1~53) so since e2fsprogs v1.44.3 has a version-naming citation. Notes said no case covers sharing between inodes; that is EXT4-FEATURES-014.
- EXT4-FEATURES-011: fixed. Merged STATE-016 text said the flag shows that no cleanup is expected; ext4_load_journal (super.c v7.3) replays a dirty journal on a read-only mount (it enables write access for recovery unless the block device is read-only), and SB_RDONLY forced by the flag does not change that. Notes rewritten from the source. Citations all found; version v4.0 from 2cb5cc8b09c9 (v4.0-rc1~1^2~4).
- EXT4-FEATURES-012: agree. Citations found; states match the case wording.
- EXT4-FEATURES-013: fixed. Case text said "Lustre-era" and explained the incompat class by what the format would be; neither is in a cited source (f710b4b96ba2 says only that it reserves the codepoints). Reworded from the citations. since v2.6.34 stays (f710b4b96ba2, v2.6.34-rc1~199^2~28).
- EXT4-FEATURES-014: fixed. Commit subject in citation [2] lacked the "AOSP: " prefix; notes opened with a sentence that described this case as missing. Version v1.44.3 agrees with 611d3413.
- EXT4-MMP-001: fixed. written_by.from "e2fsprogs 1.42" had no citation naming it; added 0f5eba75 (first release v1.42) and set since to e2fsprogs v1.42 (the kernel cannot create the MMP block; c5e06d101aaf v3.0 is kernel support). Notes de-duplicated; first-free-block claim confirmed (ext2fs_mmp_init: ext2fs_alloc_block2(fs, 0, ...)).
- EXT4-MMP-002: fixed. Effect said the kernel waits twice the check interval (the doc text); code waits min(2*ci+1, ci+60). Doc/code conflict (twice vs formula; timer vs kernel thread) in notes.
- EXT4-MMP-003: fixed. Checks agree; since moved from v3.0 to e2fsprogs v1.42: only e2fsprogs writes SEQ_FSCK (ext2fs_mmp_start, 0f5eba75), the kernel only tests it. Notes name the writer and the f_mmp test.
- EXT4-MMP-004: fixed. Wait time "2*check_interval+1" is min(2*ci+1, ci+60) in mmp.c; "should treat it as in use" is advice, replaced by what the source does. Message string confirmed in mmp.c.
- EXT4-MMP-005: fixed. Case said the kernel treats any non-CLEAN non-FSCK value as an active node; mmp.c only special-cases CLEAN and FSCK and otherwise waits and compares (takes over if unchanged). ext4.h comment vs code conflict recorded in notes. Item "MMP-005 unknown seq codes" from the check review settled.
- EXT4-MMP-006: fixed. Citation [4] names v2.6.22 (field reserved) which contradicts since v3.0: the reserved field is not the form; the form (non-default interval, set by mke2fs/tune2fs) first exists in e2fsprogs v1.42 (0f5eba75). Doc names the field s_mmp_interval and says unimplemented: doc/code conflict in notes.
- EXT4-MMP-007: fixed. since moved from v3.0 (kernel reads the interval) to e2fsprogs v1.42 (the tools that write it); checks otherwise agree.
- EXT4-MMP-008: fixed. since moved from v3.0 (kernel reads the interval) to e2fsprogs v1.42 (the tools that write it); checks otherwise agree.
- EXT4-MMP-011: fixed. Citation [5] e93376c20b70 found=false (adds METADATA_CSUM to supported masks only): replaced by 5c359a47e7d9 (v3.5-rc1~16^2~30). Notes de-duplicated; doc/code conflict (doc and ext4.h comment: UUID/block number; code: first 0x3FC bytes seeded with s_csum_seed) stated once. Check item "csum covers 0x3FC bytes w/ s_csum_seed" matches the case effect.
- EXT4-SUPER-001: fixed. Notes sentence "Journal-device superblocks also carry the magic" had no supporting citation; removed. Rest agrees.
- EXT4-SUPER-002: fixed. Notes said mke2fs writes revision 1 "since e2fsprogs 1.2x"; RelNotes v1.15 (cited) names 1.15 (v1.10 had reverted to revision 0). RelNotes v1.46.4 (inode size 256) had no citation: added.
- EXT4-SUPER-003: agree + citation added. Checks agree. The merged claim "mke2fs -E resize is refused for revision 0" had no citation; added mke2fs.c parse_extended_opts. "Weak since" from the review: since <= v2.6.28 stands (1da177e4c3f4 shows EXT2_FIRST_INO(s)/EXT2_INODE_SIZE(s) selecting the rev 0 constants; RelNotes v1.10 and v1.15 name e2fsprogs releases).
- EXT4-SUPER-004: agree. Weak-since item checked: since <= v2.6.28 stands (RelNotes v1.20 names the e2fsck revision bump, 060b5fbf/E2FSPROGS-1_20; the kernel comment in ext4_check_feature_compatibility says older kernels did not bump the revision).
- EXT4-SUPER-005: fixed. Citation [8] (e2fsprogs 1.05 check-in) shows a tree with no s_first_ino field, so it did not show the claim: replaced by the kernel-history commit whose ext2_fs.h has EXT2_FIRST_INO(s) using s_first_ino. Notes claimed e2fsck complains when lost+found sits below first_ino; nothing cited shows that, replaced by the cited check_super_value range.
- EXT4-SUPER-007: fixed. Item "SUPER-007 rev > max -> -EROFS = ro mount" settled: the kernel mounts read-only (caller continues after -EROFS), e2fsprogs refuse. Effect rewritten from the code; unsourced note replaced.
- EXT4-SUPER-008: agree. All checks found; the states match the case wording.
- EXT4-SUPER-009: agree. All checks found; the states match the case wording.
- EXT4-SUPER-010: agree. All checks found; the states match the case wording.
- EXT4-SUPER-011: agree. All checks found; the states match the case wording.
- EXT4-SUPER-015: agree. All checks found; the states match the case wording.
- EXT4-SUPER-016: agree. All checks found; the states match the case wording.
- EXT4-SUPER-017: agree. All checks found; the states match the case wording.
- EXT4-SUPER-018: agree. All checks found; the states match the case wording.
- EXT4-SUPER-019: fixed. Citation [7] named ext4_load_super; the code is ext4_hash_info_init (fixed). Citation [11] found=false (RelNotes v1.40 line 143 unrelated; the entry is line 848, cited at [9]): dropped. Added f77704e4 (e2fsprogs v1.40 writes the flags) and f99b25897a86 (kernel honours them from v2.6.29). since <= v2.6.28 stands through f77704e4.
- EXT4-SUPER-020: fixed. Citation [8] found=false: dropped. Notes said `supersedes` stays null because of the single-valued superseded_by on SUPER-021; the two fields are independent (supersedes is on the newer case), so supersedes=EXT4-SUPER-021 is set. superseded_by on SUPER-021 stays single-valued: flagged for the version survey.
- EXT4-SUPER-021: fixed. Citation [5] found=false: dropped. Past form: written_by.to e2fsprogs 1.39 now has a version-naming citation (f77704e4, first release v1.40). Item "superseded_by single-valued" settled by setting SUPER-020 supersedes; superseded_by stays one ID, flagged for the version survey.
- EXT4-SUPER-022: fixed. Citation [1] (469108ff3dcb, v2.6.25) adds the flag values but not the unsigned-first test; replaced by f99b25897a86 (first contained in v2.6.29-rc1). since changed from <= v2.6.28 to v2.6.29 for that reason.
- EXT4-SUPER-023: fixed. Citation [8] found=false (436bd75e47cf defines no TEST_FILESYS): replaced by 469108ff3dcb. Effect said the kernel does not change behaviour; true at v7.3 only: kernels v2.6.25 to v2.6.27 refused to mount without the flag (removed by 03010a335030, v2.6.28-rc1~709^2). Now stated.
- EXT4-SUPER-024: agree + citation added. tune2fs -E hash_alg confirmed at tune2fs.c line 2366-2380; citation added.
- EXT4-SUPER-025: agree. All checks found; the states match the case wording.
- EXT4-SUPER-027: fixed. Item "DEFM_XATTR_USER/ACL ignored by kernel" settled: effect rewritten from ext4_set_def_opts (kernel never tests the bits) and the mke2fs.conf default.
- EXT4-SUPER-028: fixed. Note "default_mntopts added in the v1.42 cycle" had no citation; added 6a426c97 (first release v1.42) and reworded.
- EXT4-SUPER-029: agree. All checks found; the states match the case wording.
- EXT4-SUPER-030: fixed + split. Split candidate settled as a split. The case lumped seven bits under since <= v2.6.28 while its own notes say bits 0x100..0x800 are not defined at v2.6.28 (8b67f04ab9de, v2.6.36; e2fsprogs 9345f026, v1.41.13). SUPER-030 keeps debug/bsdgroups/uid16; NEW-SETTLE-SUPER-003 holds the four later bits. The DEFM_XATTR_USER/ACL bits are ignored by the kernel (see SUPER-027).
- EXT4-SUPER-031: agree. All checks found; the states match the case wording.
- EXT4-SUPER-033: agree. All checks found; the states match the case wording.
- EXT4-SUPER-034: agree. All checks found; the states match the case wording.
- EXT4-SUPER-035: fixed. Notes claim about blkid had no citation; replaced by what the cited code shows. Weak-since item checked: since <= v2.6.28 stands (1da177e4c3f4 has s_uuid[16]; RelNotes v1.05).
- EXT4-SUPER-036: fixed. Notes pointed at "EXT4-FEATURES csum_seed cases", which do not exist; the cases are EXT4-CSUM-018 and EXT4-CSUM-019. Weak-since item checked: since <= v2.6.28 stands (1da177e4c3f4 s_uuid[16]).
- EXT4-SUPER-037: fixed. Name said "never mounted read-write"; the field is written by the kernel at the first file open of a rw mount since v2.6.31 and by mke2fs/tune2fs -M, so empty does not mean never mounted. Reworded with the commit.
- EXT4-SUPER-038: fixed + version. Citation [2] (1da177e4c3f4) found=false: dropped. since <= v2.6.28 contradicted by the source: fs/ext4/file.c at v2.6.28 has no s_last_mounted code; the kernel writes it from bc0b0d6d69ee (v2.6.31-rc1~138^2~8). since set to v2.6.31, written_by.from v2.6.31.
- EXT4-SUPER-039: agree. All checks found; the states match the case wording.
- EXT4-SUPER-040: fixed + version. Item "SUPER-040 max_mnt_count 0 -> 20 kernel vs none e2fsprogs" settled in notes: -1 disables in both; 0 is "none" for e2fsprogs since 1.20 and "unset, becomes 20" for the kernel. mke2fs default of -1 dates from v1.42 (3daf5926).
- EXT4-SUPER-041: agree. All checks found; the states match the case wording.
- EXT4-SUPER-042: fixed. Added the e2fsprogs-vs-kernel difference (0 means none for e2fsprogs from 1.20, a forced check before 1.20, and 20 for the kernel) to notes.
- EXT4-SUPER-043: fixed + version. Notes said default mke2fs writes 0 while RelNotes v1.05 (cited) says the default was 180 days: both are true for different releases; 0 is the default since v1.42 (3daf5926).
- EXT4-SUPER-044: fixed. Citation [1] named mke2fs.c main but s_mkfs_time is set in lib/ext2fs/initialize.c (fixed). Citation [5] found=false (no s_mkfs_time at 2.6.12-rc2): dropped; RelNotes v1.30 names the field.
- EXT4-SUPER-045: agree. Checks agree; no lint hit remains on this case. Version-dependent: kernel writes 40-bit times from v4.19 (6a0678a79bb3); e2fsprogs v1.47.4 stores at most 34 bits (already in notes).
- EXT4-SUPER-046: fixed. Notes cited RelNotes v1.41 with no citation; reworded onto the cited commit b7c5b403. Checks agree.
- EXT4-SUPER-047: fixed. written_by.from "e2fsprogs 1.41.0" contradicted since v1.41.5 and no citation named 1.41.0; the field and the mke2fs marker come from b7c5b403 (first release v1.41.5). Set to 1.41.5.
- EXT4-SUPER-048: agree. All checks found; the states match the case wording.
- EXT4-SUPER-049: fixed. Notes said e2fsck clears these fields after a successful check; no code in e2fsck/ or lib/ext2fs/ at v1.47.4 touches them (only debugfs, lib/e2p/ls.c, swapfs.c and fuse2fs.c). Replaced by what the source shows.
- EXT4-SUPER-053: fixed. Citation [2] found=false (predates the field): dropped; since v2.6.36 had no remaining version-naming citation: added 1c13d5c08728.
- EXT4-SUPER-054: fixed + version. Added the non-bigalloc statement (stored value discarded) from __ext4_fill_super, and the kernel v5.18 write (eb7054212eac). written_by.to e2fsprogs 1.45.7 now has a citation (59037c53 first in v1.46.0; 1.45.7 does not contain it).
- EXT4-SUPER-055: fixed. Added the kernel version (v5.18, eb7054212eac) to "newer kernels also rewrite it".
- EXT4-SUPER-059: fixed. Item "SUPER-059 doc says COMPAT_64BIT" settled in notes (doc names a compat bit; the flag is INCOMPAT_64BIT, the code tests that). s_desc_size claim now cited.
- EXT4-SUPER-060: fixed + version. written_by.from 1.43.0 is only when 64bit became the default; the first writer is v1.42 (02d6f47e), as since says. Citation [3] (RelNotes v1.42 line 88, a resize2fs overflow fix) does not show the claim: dropped; v1.43.0 RelNotes cited for the default.
- EXT4-SUPER-061: fixed. Item "hi word keyed on desc size" settled in notes. Removed the uncited "Group count is capped at 2^32 minus descriptors per block" and "48-bit block numbers". Citation [9] (resize2fs overflow fix) does not show the claim: dropped.
- EXT4-SUPER-062: agree. All checks found; the states match the case wording.
- EXT4-SUPER-063: agree + citation added. The 5 percent default was uncited; added mke2fs.c PRS (profile reserved_ratio default 5.0).
- EXT4-SUPER-064: fixed. Effect used lo|(hi<<16); the hi words exist only from v6.18 (SUPER-065). Reworded.
- EXT4-SUPER-065: fixed. Citation [2] found=false: dropped. written_by.option "debugfs set_super_value" removed: s_def_resuid_hi is not defined anywhere in e2fsprogs v1.47.4 (grep over *.c and *.h). since v6.18 stands (12c84dd4d308).
- EXT4-SUPER-066: fixed. Citation [1] found=false (ext4_check_descriptors has no count comparison): replaced by ext4_percpu_param_init, which recomputes the free counts from the descriptors at mount (the claim in the notes).
- EXT4-SUPER-067: agree. All checks found; the states match the case wording.
- EXT4-SUPER-068: fixed + version. Notes claim about bigalloc stripe alignment had no version: it appears in v6.5 (c3defd99d58c); kernels before v6.5 do not disable it. Citation [2] (c9de560ded61, v2.6.25) shows the core behaviour (ext4_get_stripe_size).
- EXT4-SUPER-069: agree. All checks found; the states match the case wording.
- EXT4-SUPER-070: agree. All checks found; the states match the case wording.
- EXT4-SUPER-071: fixed. Effect said e2fsck fills the copy only for type 1; e2fsck_move_ext3_journal fills it when the type is 0 (PR_0_BACKUP_JNL) as well, and the notes already said so. Effect rewritten.
- EXT4-SUPER-072: fixed. Notes repeated the effect; replaced by the two mechanisms from the check lines.
- EXT4-SUPER-073: fixed + version. Effect described only the e2fsprogs-written backup; the kernel resize path memcpy()s the in-memory primary superblock (update_backups called with (char *)es) and only sets s_block_group_nr and the checksum, so its backups keep the primary state and features. Tool-dependent item listed under version-dependent.
- EXT4-SUPER-074: agree. All checks found; the states match the case wording.
- EXT4-SUPER-075: fixed. Notes held an uncited packing remark (same image as the 64-bit counts case); replaced by the cited mechanism.
- EXT4-SUPER-076: fixed + split. Split candidate settled as a split. Citation [6] (1da177e4c3f4) shows that the snapshot and s_lpf_ino fields did not exist at 2.6.12-rc2, contradicting since <= v2.6.28 for them: snapshot fields e2fsprogs 6d0ed678 (v1.41.13) / kernel 4a9cdec73f79 (v2.6.36); s_lpf_ino kernel f542fbe8d5e8 (v4.1) / e2fsprogs fc898cb9 (v1.43). SUPER-076 keeps the old fields; NEW-SETTLE-SUPER-004 and -005 hold the later ones. Doc/code conflict on s_reserved size (94 vs 93) written to notes.
- EXT4-SUPER-078: agree. All checks found; the states match the case wording.
- EXT4-SUPER-079: agree. All checks found; the states match the case wording.

Split records (new): NEW-SETTLE-SUPER-001 (FEATURES-007 exclude_bitmap), -002 (FEATURES-009 replica), -003 (SUPER-030 later mount-option bits), -004 (SUPER-076 snapshot fields), -005 (SUPER-076 s_lpf_ino).

Past forms added: none. The past forms in these areas already have cases (SUPER-021 neither hash bit, SUPER-079 backups without a group number, SUPER-054 zero overhead). No form without a case turned up that differs on disk; the version differences are tool behaviour and are listed below.

Already settled by the earlier SUPER patch (not repeated): SUPER-077 retired as not covered (big-endian superblock); NEW-R02-001/002; the EXT4-FEATURES-011 hedge (lint is 0 on the current catalog); the SUPER-045 lint hit (gone).

## version-dependent (kernel vs e2fsprogs, and release to release)

- MMP (EXT4-MMP-001..008, -011): only e2fsprogs creates the MMP block and writes `SEQ_FSCK`, `s_mmp_update_interval` and the MMP checksum on a filesystem (e2fsprogs 0f5eba75, v1.42; checksum a9620d8b, v1.43); the kernel (c5e06d101aaf, v3.0; checksum 5c359a47e7d9, v3.5) updates an existing block with `kmmpd`. `since` of MMP-001/003/006/007/008 is therefore e2fsprogs v1.42 and MMP-002/004/005 stay at kernel v3.0. Open wait: doc says twice the check interval; code `min(2*ci+1, ci+60)`. Unknown sequence above `SEQ_MAX`: e2fsprogs refuse (`EXT2_ET_MMP_UNKNOWN_SEQ`), kernel waits and compares and takes over if unchanged.
- Hash flags (SUPER-019..022): e2fsprogs writes `SIGNED_HASH`/`UNSIGNED_HASH` since v1.40 (f77704e4); the kernel honours them since v2.6.29 (f99b25897a86) and, with neither flag, picks by its own `char` signedness and persists the flag on a read-write mount. SUPER-022 `since` set to v2.6.29 for that reason.
- `s_last_mounted` (SUPER-037/038): the kernel writes it only from v2.6.31 (bc0b0d6d69ee); `mke2fs -M` / `tune2fs -M` write it since e2fsprogs 1.05.
- `s_kbytes_written` (SUPER-046..048): e2fsprogs 1.41.5 adds the field and the mke2fs marker 1; the kernel accumulates it from v2.6.30 (afc32f7ee9fe).
- `s_max_mnt_count` / `s_checkinterval` (SUPER-040..043): -1 and 0 differ between tools; the kernel turns 0 into 20 on a rw mount, e2fsprogs reads 0 as none since 1.20 (before 1.20 a zero count forced a check); mke2fs writes -1 and interval 0 by default since v1.42 (3daf5926), before that a count 20+jitter and 180 days.
- Superblock times (SUPER-045): the kernel writes the 40-bit form since v4.19 (6a0678a79bb3); e2fsprogs v1.47.4 stores at most 34 bits.
- `s_overhead_clusters` (SUPER-054/055): e2fsprogs writes it from v1.46.0 (59037c53); kernels from v5.18 (eb7054212eac) store the computed overhead on a rw mount.
- Backup superblocks (SUPER-073): e2fsprogs (`ext2fs_flush2`) clears `VALID_FS` and `needs_recovery` in backups; the kernel's online resize copies the in-memory primary and only sets `s_block_group_nr` and the checksum.
- `TEST_FILESYS` (SUPER-023): kernels v2.6.25 to v2.6.27 refused to mount without it; removed by 03010a335030 (v2.6.28-rc1~709^2).
- `s_default_mount_opts` (SUPER-028/030): mke2fs writes `acl,user_xattr` by default since v1.42 (6a426c97); the nobarrier/block_validity/discard/nodelalloc bits are tune2fs-written from v1.41.13 (9345f026).
- RAID stripe (SUPER-068): the bigalloc stripe-alignment disable first appears in v6.5 (c3defd99d58c).
- `s_def_resuid_hi` (SUPER-064/065): kernel v6.18 only; no e2fsprogs v1.47.4 definition.
- 64bit (SUPER-060): e2fsprogs 1.42 can create it; the ext4 profile enables it by default from 1.43.0.
- `readonly` ro_compat (FEATURES-011): a dirty journal is still replayed on the forced read-only mount.
- Unknown compat bits (FEATURES-003/007): the kernel never tests `s_feature_compat`; e2fsck stops on any bit outside `EXT2_LIB_FEATURE_COMPAT_SUPP`.

## for the user (not decided here)

- Nothing in my IDs is marked "for the user" in dispatch-queue.md or wave2-notes.md. The invariant-class items for SUPER (strict/lenient readings, SUPER-010 first_data_block, -025/-027/-028, -026, -040/-041 in the invariant numbering) belong to the invariants settle and are not touched here.
- `superseded_by` is single-valued: EXT4-SUPER-021 (neither hash bit) is replaced by SUPER-019 and SUPER-020. Settled here by setting `supersedes` on SUPER-020; the schema limit on `superseded_by` is for the version survey / schema owner.
- Splits beyond the dispatch list: FEATURES-009 (has_snapshot v1.41.13 vs replica v1.42.1). Dispatch listed FEATURES-007, SUPER-030, SUPER-076. The new IDs are `NEW-SETTLE-SUPER-001..005` (features FEATURES and SUPER); the merge allocates the real IDs. FEATURES-006 (dir_prealloc + imagic_inodes) was not split: both are older than the cut-off and behave alike.
- `since` semantics for MMP: by the rule (earliest release that writes the form) MMP-001/003/006/007/008 became e2fsprogs v1.42 while the kernel reads and updates from v3.0. If the catalog should record the kernel release for these, revert those five `since`/`written_by` ops.
- SUPER-022 (both hash bits set): nothing writes the state; `since` v2.6.29 is the first kernel that decides it.
- SUPER-065: `written_by.option` removed (no e2fsprogs v1.47.4 definition of the field, so the old `debugfs set_super_value` option cannot be named).
