# Settle log: LAYOUT (areas: layout)

Sources: `work/check/layout.jsonl` (558 citations, 31 found=false), `work/check/packets/layout.jsonl` (103 cases), `work/check/layout.log.md`, dispatch-queue.md and wave2-notes.md lines naming BIGALLOC, BITMAPS, BLOCKSIZE, GROUPS, RESIZE, SPECIALINO ids. Source cache read: linux (v7.3 clone, tags v2.6.28, v4.9, v6.18), e2fsprogs (v1.47.4 clone, tags v1.41.3, v1.45.4). The cases.jsonl read had 15 cases with citations appended after the check packets; the checked citations are a prefix of each list (asserted by the build script), appended ones were not checked.

Patch: `LAYOUT.patch.jsonl` = 70 `set` ops (53 `source` lists, 7 `notes`, 4 `written_by`, 3 `logical_effect`, 2 `since`, 1 `supersedes`) and 1 `new` (NEW-SETTLE-LAYOUT-001). Self-check: applied to a scratch copy (new case numbered EXT4-SPECIALINO-028), `lint-catalog.py`: 0 problems. Source edits are `set` of the whole list because the patch format has no list-item removal.

## Rules applied to the 24 initial-import (1da177e4c3f4) citations and the other found=false lines

- 1da177e4c3f4 / 3839e657 / 50e1e10f only name the tree import: dropped where the case already has a version-naming citation (BIGALLOC-012, RESIZE-006, SPECIALINO-008), else replaced by a file:line citation at the cut-off tag showing the form (kernel v2.6.28 or e2fsprogs v1.41.3). Two found=true initial-import citations that the check says name no feature (BLOCKSIZE-002, GROUPS-030) were replaced the same way; the other found=true ones were left.
- Wrong place: BLOCKSIZE-006 and RESIZE-003 (0684a4f3, an xattr commit), RESIZE-005 and RESIZE-019 (release-note lines about other things), RESIZE-007 (ext4_resize_begin has no 2^32 test) dropped, claims stand on their other citations; RESIZE-018 moved to v1.43.0.txt lines 39-40.

## Per case

53 of 103 cases changed (all `fixed` lines below); 50 agree.

agree = check lines support the record; fixed = patch ops listed; new past form = NEW-SETTLE-LAYOUT-001.

- EXT4-BIGALLOC-001: fixed (source). ext4.5.in table line (kernel 3.2) relabelled; kernel commit date 2011-09-09; RELEASE-NOTES quote turned into a description.
- EXT4-BIGALLOC-002: fixed (notes, source). notes: mke2fs -C refuses 1024 itself at v1.47.4, only below 1024 at v1.42.
- EXT4-BIGALLOC-003: fixed (source). check: kernel commit 281b59959707 is dated 2011-09-09 (v3.2-rc1~85^2~81), not 2012-01-04
- EXT4-BIGALLOC-004: fixed (logical_effect, source, written_by). logical_effect states the kernel limit per range (v4.10: 20, afa3caf2fbc4: 18); written_by.from 1.42 (v1.42 accepts up to 2^29).
- EXT4-BIGALLOC-005: fixed (source). check: kernel commit 281b59959707 is dated 2011-09-09 (v3.2-rc1~85^2~81), not 2012-01-04
- EXT4-BIGALLOC-006: fixed (source). check: kernel commit 281b59959707 is dated 2011-09-09 (v3.2-rc1~85^2~81), not 2012-01-04
- EXT4-BIGALLOC-007: fixed (source). check: kernel commit 281b59959707 is dated 2011-09-09 (v3.2-rc1~85^2~81), not 2012-01-04
- EXT4-BIGALLOC-010: fixed (source). check: kernel commit 281b59959707 is dated 2011-09-09 (v3.2-rc1~85^2~81), not 2012-01-04
- EXT4-BIGALLOC-012: fixed (source). dropped found=false initial-import citation; since v1.42 stands on c6ed60cd/25567a7b.
- EXT4-BITMAPS-001: agree.
- EXT4-BITMAPS-002: agree.
- EXT4-BITMAPS-003: fixed (source). initial-import citation replaced by kernel v2.6.28 balloc.c:177 and e2fsprogs v1.41.3 rw_bitmaps.c:58.
- EXT4-BITMAPS-004: agree.
- EXT4-BITMAPS-005: agree.
- EXT4-BITMAPS-006: fixed (source). 49a7360b citation: first release v1.41.0 (WIP tag v1.41-WIP-0427~54) stated.
- EXT4-BITMAPS-007: fixed (source). check: 49a7360b describes to v1.41-WIP-0427~54
- EXT4-BITMAPS-008: agree.
- EXT4-BITMAPS-009: agree.
- EXT4-BITMAPS-010: fixed (logical_effect, notes, source). settled dispute: LE and notes no longer claim a BLOCK_UNINIT bitmap marks other groups' hosted tables (e2fsprogs and kernel resize clear BLOCK_UNINIT on hosts; ext4_init_block_bitmap marks only own tables). Kernel uninit_mask citation added.
- EXT4-BITMAPS-011: fixed (source). check: 49a7360b describes to v1.41-WIP-0427~54
- EXT4-BITMAPS-013: agree.
- EXT4-BITMAPS-014: agree.
- EXT4-BLOCKSIZE-001: fixed (source). check found=false: initial-import commit names nothing about block size
- EXT4-BLOCKSIZE-002: fixed (source). initial-import commit names no feature (check states so)
- EXT4-BLOCKSIZE-003: fixed (source). check found=false: initial-import commit names nothing about the default block size
- EXT4-BLOCKSIZE-004: fixed (notes, source). notes: ext4_check_large_folio refuses bs > ps only with encrypt; support commit is cab8cbcb923a (v6.19-rc1), not 709f0f1f1bf5.
- EXT4-BLOCKSIZE-005: agree.
- EXT4-BLOCKSIZE-006: fixed (since, source, written_by). since "<= v2.6.28" wrong: mke2fs -E offset= is 88ee023b, v1.42.10; since and written_by.from set; wrong-place citation dropped.
- EXT4-GROUPS-001: fixed (source). check found=false: initial-import commit names nothing about group count
- EXT4-GROUPS-002: fixed (source). check found=false: initial-import commit only
- EXT4-GROUPS-003: fixed (source). check found=false: initial-import commit only
- EXT4-GROUPS-004: fixed (source). check found=false: initial-import commit only
- EXT4-GROUPS-005: fixed (source). ext4.5.in citation relabelled (kernel 3.16 is in the table at line 756).
- EXT4-GROUPS-006: agree.
- EXT4-GROUPS-007: agree.
- EXT4-GROUPS-008: agree.
- EXT4-GROUPS-009: agree.
- EXT4-GROUPS-010: agree.
- EXT4-GROUPS-011: agree.
- EXT4-GROUPS-012: fixed (notes, since, source). since "<= v2.6.28": the kernel ignores s_desc_size without 64bit at v2.6.28 (super.c:2092-2103); e2fsprogs from v1.44.3 (notes).
- EXT4-GROUPS-015: agree.
- EXT4-GROUPS-016: fixed (source). v1.41.txt:237 heading resolved to the 1.41.12 section; agrees with notes.
- EXT4-GROUPS-017: agree.
- EXT4-GROUPS-018: agree.
- EXT4-GROUPS-019: agree.
- EXT4-GROUPS-020: fixed (source). check found=false: initial-import commit names nothing about meta_bg
- EXT4-GROUPS-021: agree.
- EXT4-GROUPS-022: agree.
- EXT4-GROUPS-023: fixed (notes, source, written_by). since stays "<= v2.6.28" (e2fsprogs v1.41.3 tests/m_meta_bg/expect.1 shows descriptor at block 2; kernel v2.6.28 descriptor_loc); written_by.from 1.42 cleared: the 1.42.10 note is a reader fix (notes).
- EXT4-GROUPS-024: agree.
- EXT4-GROUPS-025: fixed (source). check found=false: initial-import commit only
- EXT4-GROUPS-026: fixed (source). check found=false: initial-import commit only
- EXT4-GROUPS-027: fixed (source). check found=false: initial-import commit only
- EXT4-GROUPS-028: fixed (source). check found=false: initial-import commit only
- EXT4-GROUPS-029: fixed (source). check found=false: initial-import commit only
- EXT4-GROUPS-030: fixed (source). initial-import citation replaced by v1.41.3 initialize.c:267-295.
- EXT4-GROUPS-031: agree.
- EXT4-GROUPS-036: agree.
- EXT4-GROUPS-037: agree.
- EXT4-GROUPS-038: fixed (source). kernel commit date and RELEASE-NOTES quote fixed (shared with BIGALLOC).
- EXT4-RESIZE-001: fixed (source). check found=false: initial-import commit only
- EXT4-RESIZE-002: fixed (source). check found=false: initial-import commit only
- EXT4-RESIZE-003: fixed (source). check found=false: 0684a4f3 is an e2fsck/xattr commit, not mke2fs resize=
- EXT4-RESIZE-004: fixed (source). check found=false: initial-import commit only
- EXT4-RESIZE-005: fixed (source). dropped found=false citation (v1.44.3.txt lines 33-36 are about s_desc_size).
- EXT4-RESIZE-006: fixed (source). dropped initial-import citation; write-range gap documented in notes already (see version-dependent).
- EXT4-RESIZE-007: fixed (notes, source). dropped ext4_resize_begin citation (no 2^32 test there); notes name 9aef4b69 (automatic resize_inode clearing, v1.42.10).
- EXT4-RESIZE-008: fixed (source). check found=false: initial-import commit names no resize inode feature
- EXT4-RESIZE-009: agree.
- EXT4-RESIZE-010: agree.
- EXT4-RESIZE-011: agree.
- EXT4-RESIZE-012: fixed (source). check found=false: initial-import commit only
- EXT4-RESIZE-013: fixed (source). check found=false: initial-import commit only
- EXT4-RESIZE-014: agree.
- EXT4-RESIZE-015: fixed (source). check found=false: initial-import commit only
- EXT4-RESIZE-016: agree.
- EXT4-RESIZE-017: agree.
- EXT4-RESIZE-018: fixed (source). citation moved to v1.43.0.txt lines 39-40.
- EXT4-RESIZE-019: fixed (source). dropped v1.39.txt citation; claim stands on v1.24.txt.
- EXT4-RESIZE-020: agree.
- EXT4-SPECIALINO-001: agree.
- EXT4-SPECIALINO-002: agree.
- EXT4-SPECIALINO-003: agree.
- EXT4-SPECIALINO-004: agree.
- EXT4-SPECIALINO-005: agree.
- EXT4-SPECIALINO-006: fixed (logical_effect, notes, source, supersedes, written_by). since v1.45.5 kept; written_by.from v1.45.5 (was to v1.45.4); past form written as new case; wording follows d23f88eb.
- EXT4-SPECIALINO-007: fixed (source). check found=false: initial-import commit only
- EXT4-SPECIALINO-008: fixed (source). check found=false: initial-import commit only
- EXT4-SPECIALINO-009: fixed (source). 6d0ed678: first upstream release v1.41.13 (describe named a Debian tag).
- EXT4-SPECIALINO-010: agree.
- EXT4-SPECIALINO-011: fixed (source). check found=false: initial-import commit only
- EXT4-SPECIALINO-015: agree.
- EXT4-SPECIALINO-016: agree.
- EXT4-SPECIALINO-017: agree.
- EXT4-SPECIALINO-018: agree.
- EXT4-SPECIALINO-019: agree.
- EXT4-SPECIALINO-020: agree.
- EXT4-SPECIALINO-021: agree.
- EXT4-SPECIALINO-022: agree.
- EXT4-SPECIALINO-023: agree.
- EXT4-SPECIALINO-024: agree.
- EXT4-SPECIALINO-025: agree.
- EXT4-SPECIALINO-027: agree.
- EXT4-SPECIALINO-028 (NEW-SETTLE-LAYOUT-001): new past form of SPECIALINO-006: mke2fs v1.42 to v1.45.4 marked `EXT2FS_B2C(fs, blk)` in the block-granular map (c6ed60cd to d23f88eb); `superseded_by` SPECIALINO-006, which `supersedes` it.

## Notes on agree-with-remarks

- Check lines with `found=true` but states saying the body was not read (BIGALLOC-007 ext4_resize_fs rounding, BITMAPS-005 mke2fs PRS, BITMAPS-008 ext4_run_li_request, GROUPS-001/-026/-030 initialize.c arithmetic, SPECIALINO-004 read_bad_blocks_file) were not re-read; none contradicts its case. GROUPS-026 and -030 gained v1.41.3 initialize.c citations that show the arithmetic.
- SPECIALINO-015/-016 `mklost+found.8.in` sentence on pre-allocation: read, present ("pre-allocates disk blocks to the lost+found directory"). The mke2fs loop at v1.41.3 (mke2fs.c:456-466) reproduces the notes: 12 blocks at 1 KiB, 8 at 2 KiB, 4 at 4 KiB, 2 at 64 KiB.
- GROUPS-037 / -040 / -018 chain: 018 supersedes 037 supersedes 040; kept (037 since v1.41.3 form, 040 past form of its corner case).

## Version-dependent (kernel vs e2fsprogs, or release vs release)

- BIGALLOC-004: maximum `s_log_cluster_size`: e2fsprogs 19 (EXT2_MAX_CLUSTER_LOG_SIZE 29); kernel 20 from v4.10 (9e47a4c9fc58) up to before afa3caf2fbc4, 18 since (v7.3-rc1). v3.2 has no limit check. Recorded in logical_effect.
- BIGALLOC-002: `mke2fs -C` refuses cluster_size equal to 1024 at v1.47.4, refuses only below 1024 at v1.42 (notes). Bigalloc warning for every cluster size until v1.46.4 is in BIGALLOC-001 notes already.
- BLOCKSIZE-004: block size above PAGE_SIZE: mounts from kernel v6.19-rc1 (cab8cbcb923a, needs CONFIG_TRANSPARENT_HUGEPAGE per its message); ext4_check_large_folio refuses it only with encrypt (709f0f1f1bf5). Notes rewritten.
- BLOCKSIZE-006: mke2fs -E offset= exists from e2fsprogs v1.42.10 (88ee023b); since corrected.
- GROUPS-012: kernel ignores s_desc_size without 64bit at v2.6.28 (code from v2.6.19-rc2); e2fsprogs from v1.44.3. Since moved to the kernel cut-off; notes carry the e2fsprogs version.
- GROUPS-023: e2fsprogs v1.42.10 release note "Fixed support for 1k block file systems with the meta_bg feature" is a reader-side fix (d36b957b, 6ff02832); the layout is written at v1.41.3 (tests/m_meta_bg/expect.1). Settles the wave2-notes request that the since be 1.42.10: it stays "<= v2.6.28".
- GROUPS-008: ext4 profile in mke2fs.conf includes 64bit from cd27af3e (v1.43), not at v1.42.11 (matches the case notes).
- GROUPS-005: kernel places backups by s_backup_bgs since v3.16 (1beeef1b5643), e2fsprogs v1.42.10; kernel refuses online resize on sparse_super2 since v5.14 (notes already).
- GROUPS-018 / -037 / -040: last flex group metadata: v1.41.9 and earlier (040), spaced as a full flex group until v1.42.11 (037), contiguous from v1.42.12 (018). Unchanged. The wave2-notes item "kernel uninit_mask for flex hosts in ext4_alloc_group_tables" is settled: the kernel masks BLOCK_UNINIT out of bg_flags of groups that receive tables when flexbg_size > 1 (resize.c:317, 356-390), cited on BITMAPS-010.
- RESIZE-006: the combination resize_inode + meta_bg was written by mke2fs in two ranges: releases before 1.40.9 (explicit `-O resize_inode,meta_bg`, refused from 1.40.9: v1.40.txt) and v1.43 to v1.44.2 (automatic meta_bg, commit 03940aac, fixed by 42e77d5d in v1.44.3); v1.40.9 to v1.42.11 does not write it. `written_by` holds one range, so the range is in notes (unchanged); since "<= v2.6.28" is the first range.
- RESIZE-007: mke2fs clears resize_inode for `-O 64bit` with a block count above 2^32-1 since 9aef4b69 (v1.42.10); before it a resize inode was kept unless `^resize_inode`. Only the commit message was read; the on-disk result of the earlier releases was not examined, so no past-form case was written.
- RESIZE-013 / -020: resize2fs uses the group-add ioctls only below kernel 3.3 (online.c:69-76) or when RESIZE_FS fails; unchanged.
- SPECIALINO-006: bigalloc bad blocks: wrong marks from v1.42 (c6ed60cd) to v1.45.4, fixed by d23f88eb in v1.45.5; past form is the new case.
- Open Phase 2 items from INTERACT-GROUPS (not case-settle items, repeated here): bigalloc with 1 KiB blocks: reserved GDT position in backup groups differs between res_gdt.c and ext2fs_super_and_bgd_loc2; `s_first_meta_bg` above 0 with reserved GDT blocks: kernel and e2fsprogs layouts differ.

## For the user

No item in this group was marked for the user. Two judgement calls worth a look:
- RESIZE-006 holds two separate write ranges (see above) in one case with the gap in notes; splitting it into two cases (explicit pre-1.40.9 request, automatic meta_bg 1.43 to 1.44.2) would let `written_by` hold each range. Not done: the on-disk form is the same.
- GROUPS-012: since moved from e2fsprogs v1.44.3 to "<= v2.6.28" because the kernel reader rule is older; if the corpus means "since" for the tool that writes the form, the e2fsprogs v1.44.3 reading applies instead (no tool is known to write a non-zero s_desc_size without 64bit by default).

