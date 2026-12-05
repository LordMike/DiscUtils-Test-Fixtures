# CLAMP log: audit of `since: "<= v2.6.28"`

Scope: every non-retired case with `since` `<= v2.6.28` in `cases.jsonl` after applying `work/version/*.patch.jsonl` and `work/fix/INTERACT-*.patch.jsonl` to a scratch copy (script: scratchpad CLAMP/load.py). Trees checked: linux v2.6.28 (git archive of fs/ext4, fs/jbd2, fs/ext2, fs/ext3, quota files, headers; `git -c core.protectNTFS=false archive`) and e2fsprogs v1.41.3. Rule: the field, flag or constant is defined at the tag and something at the tag writes it; tool-written forms were checked at v1.41.3. Method: symbol grep of case text against both trees, then reading of every flagged case; `git log -S` + `git describe --contains` for first releases; the rest by family evidence listed per case below.

## Counts

- audited: 486
- changed: 35 (patch ops in CLAMP.patch.jsonl)
- kept: 450 (of which 5 are partial union cases noted below, candidates for a split)
- dropped: 1 (NEW-Vv2.6.28-003, see below)

## NEW-Vv2.6.28-003 (bit 0x800 as EXT4_ECOMPR_FL): decision DROP

Read: `git grep ECOMPR` at linux v2.6.28 and v3.19 over fs and include: v2.6.28 has only the definitions (fs/ext4/ext4.h:234, ext3_fs.h:168, ext2_fs.h:183, fs.h:264); v3.19 adds only definitions and the EXT4_INODE_ECOMPR enum/BUILD_BUG check (ext4.h:367,424,469), no function sets or tests the flag in any ext filesystem. e2fsprogs v1.41.3 and v1.42.11: only lib/ext2fs/ext2_fs.h (EXT2_ECOMPR_FL) and lib/e2p/pf.c (lsattr letter E), no code that sets it (chattr cannot set it, e2fsck pass1 handles COMPRBLK only). So nothing ever wrote 0x800 as ECOMPR before it became ENCRYPT in v4.0-rc1; the v3.16 and v1.41.3 readers are right, the written_by.to v3.19 of the new case is not supported.

Action: drop NEW-Vv2.6.28-003 (not merged); the anchor item (EXT4_ECOMPR_FL) is recorded as defined, never written. Not edited in v2.6.28.patch.jsonl. Dangling references the orchestrator must also handle: the op in v2.6.28.patch.jsonl `set EXT4-CRYPT-005 supersedes NEW-Vv2.6.28-003`, and the `interacts_with` mentions of IFLAGS-008/-014 inside the dropped record (the record goes, so only the supersedes op needs removing). IFLAGS-014 notes already state that no kernel wrote 0x800.

## Changed cases

| id | new since | reason and evidence |
|---|---|---|
| EXT4-BIGALLOC-012 | e2fsprogs v1.42 | bigalloc is not defined at v2.6.28 (ext4.h:754-760) nor writable by e2fsprogs v1.41.3; first mke2fs support c6ed60cd in v1.42 (kernel rw v3.2); siblings BIGALLOC-001..007 use e2fsprogs v1.42 |
| EXT4-CASEFOLD-008 | v5.2 | casefold absent at v2.6.28 (ext4.h:762-770 incompat list); commit c83ad55eaa91 first contained in v5.2-rc1; siblings CASEFOLD-004..007 use v5.2 |
| EXT4-CRYPT-021 | v4.1 | encryption absent at v2.6.28; b30ab0e03407 first contained in v4.1-rc1; siblings CRYPT-001/-005/-017 use v4.1 |
| EXT4-CRYPT-024 | v4.1 | encryption absent at v2.6.28; b30ab0e03407 first contained in v4.1-rc1; siblings CRYPT-001/-005/-017 use v4.1 |
| EXT4-CSUM-003 | e2fsprogs v1.42 | gdt_csum on a 64bit filesystem needs a 64bit filesystem, which no release at v2.6.28/v1.41.3 creates; first mke2fs support in v1.42 (da3fc25b); written_by.from 'e2fsprogs 1.41' moved to 1.42 (the uninit_bg part alone is CSUM-002) |
| EXT4-CSUM-010 | v3.5 | metadata_csum (inode checksum) absent at v2.6.28; 814525f4df50 first contained in v3.5-rc1; siblings CSUM-007/-008/-009 use v3.5 |
| EXT4-CSUM-020 | v3.5 | metadata_csum (inode checksum) absent at v2.6.28; 814525f4df50 first contained in v3.5-rc1; siblings CSUM-007/-008/-009 use v3.5 |
| EXT4-CSUM-024 | v3.5 | the case requires mke2fs -O metadata_csum and asks about the bitmap checksum fields, which exist from v3.5 (41a246d1ff75); the gdt_csum-only form with uninit groups is CSUM-002/BITMAPS-006..011 |
| EXT4-EAINODE-006 | v4.13 | ea_inode absent at v2.6.28; e50e5129f384 first contained in v4.13-rc1; siblings EAINODE-001..005 use v4.13 |
| EXT4-EAINODE-010 | v4.13 | ea_inode absent at v2.6.28; e50e5129f384 first contained in v4.13-rc1; siblings EAINODE-001..005 use v4.13 |
| EXT4-EAINODE-011 | v4.13 | ea_inode absent at v2.6.28; e50e5129f384 first contained in v4.13-rc1; siblings EAINODE-001..005 use v4.13 |
| EXT4-EXTENTS-015 | e2fsprogs v1.42 | the form needs a 64bit filesystem (blocks above 2^32 / 64-byte descriptors); no release at v2.6.28/v1.41.3 creates one (mke2fs has no 64bit support at v1.41.3); first in v1.42 (da3fc25b); siblings GROUPS-009, SUPER-061 use e2fsprogs v1.42 |
| EXT4-EXTENTS-017 | e2fsprogs v1.42 | the form needs a 64bit filesystem (blocks above 2^32 / 64-byte descriptors); no release at v2.6.28/v1.41.3 creates one (mke2fs has no 64bit support at v1.41.3); first in v1.42 (da3fc25b); siblings GROUPS-009, SUPER-061 use e2fsprogs v1.42 |
| EXT4-BLOCKMAP-022 | e2fsprogs v1.42 | the form needs a 64bit filesystem (blocks above 2^32 / 64-byte descriptors); no release at v2.6.28/v1.41.3 creates one (mke2fs has no 64bit support at v1.41.3); first in v1.42 (da3fc25b); siblings GROUPS-009, SUPER-061 use e2fsprogs v1.42 |
| EXT4-XATTR-023 | e2fsprogs v1.42 | the form needs a 64bit filesystem (blocks above 2^32 / 64-byte descriptors); no release at v2.6.28/v1.41.3 creates one (mke2fs has no 64bit support at v1.41.3); first in v1.42 (da3fc25b); siblings GROUPS-009, SUPER-061 use e2fsprogs v1.42 |
| EXT4-SUPER-062 | e2fsprogs v1.42 | the form needs a 64bit filesystem (blocks above 2^32 / 64-byte descriptors); no release at v2.6.28/v1.41.3 creates one (mke2fs has no 64bit support at v1.41.3); first in v1.42 (da3fc25b); siblings GROUPS-009, SUPER-061 use e2fsprogs v1.42 |
| EXT4-JOURNAL-017 | e2fsprogs v1.42 | the form needs a 64bit filesystem (blocks above 2^32 / 64-byte descriptors); no release at v2.6.28/v1.41.3 creates one (mke2fs has no 64bit support at v1.41.3); first in v1.42 (da3fc25b); siblings GROUPS-009, SUPER-061 use e2fsprogs v1.42 |
| EXT4-JOURNAL-029 | e2fsprogs v1.42 | the form needs a 64bit filesystem (blocks above 2^32 / 64-byte descriptors); no release at v2.6.28/v1.41.3 creates one (mke2fs has no 64bit support at v1.41.3); first in v1.42 (da3fc25b); siblings GROUPS-009, SUPER-061 use e2fsprogs v1.42 |
| EXT4-GROUPS-036 | e2fsprogs v1.42 | the form needs a 64bit filesystem (blocks above 2^32 / 64-byte descriptors); no release at v2.6.28/v1.41.3 creates one (mke2fs has no 64bit support at v1.41.3); first in v1.42 (da3fc25b); siblings GROUPS-009, SUPER-061 use e2fsprogs v1.42 |
| EXT4-GROUPS-010 | e2fsprogs v1.42.9 | descriptor size above 64 needs a 64bit filesystem and mke2fs -E desc_size; the option is added by 2bc30417, first contained in v1.42.9 (v1.42.8 mke2fs.c has no desc_size token) |
| EXT4-GROUPS-011 | e2fsprogs v1.42.9 | descriptor size above 64 needs a 64bit filesystem and mke2fs -E desc_size; the option is added by 2bc30417, first contained in v1.42.9 (v1.42.8 mke2fs.c has no desc_size token) |
| EXT4-FASTCOMMIT-011 | v5.10 | fast commit absent at v2.6.28; first contained in v5.10-rc1; siblings FASTCOMMIT-001..010 use v5.10 |
| EXT4-FASTCOMMIT-019 | v5.10 | fast commit absent at v2.6.28; first contained in v5.10-rc1; siblings FASTCOMMIT-001..010 use v5.10 |
| EXT4-FEATURES-009 | e2fsprogs v1.42.1 | has_snapshot (0x80) and replica (0x800) are not defined at v1.41.3 (lib/ext2fs/ext2_fs.h) nor v2.6.28; HAS_SNAPSHOT is defined from v1.41.13 without a name in lib/e2p/feature.c, replica is named from v1.42.1 (feature.c:68), the first release where a tool writes one of them by name |
| EXT4-FEATURES-010 | e2fsprogs v1.44.3 | shared_blocks (0x4000) absent at v2.6.28 and v1.41.3; named in lib/e2p/feature.c:76 at v1.44.3, absent at v1.44.2 |
| EXT4-INODE-002 | v4.4 | the default i_extra_isize 32 is written from v4.4-rc1 (kernel) and e2fsprogs v1.43; at v2.6.28 and v1.41.3 the default is 28 (see INODE-003); written_by.from 'e2fsprogs v1.40.5' described the 28 form |
| EXT4-MMP-006 | v3.0 | fields only defined at v2.6.28/v1.41.3, nothing writes them; first writer is kernel c5e06d101aaf (v3.0-rc1) and mke2fs 0f5eba75 (v1.42); siblings MMP-001..005,007,008 use v3.0 |
| EXT4-PROJECT-006 | v4.5 | project quota absent at v2.6.28; 040cb3786d9b first contained in v4.5-rc1; siblings PROJECT-001..005 use v4.5 |
| EXT4-PROJECT-009 | v4.5 | project quota absent at v2.6.28; 040cb3786d9b first contained in v4.5-rc1; siblings PROJECT-001..005 use v4.5 |
| EXT4-QUOTA-004 | v2.6.33 | the case names the version-1 container (QFMT_VFS_V1), first written by 498c60153ebb (v2.6.33-rc1); the version-0 container (v2.6.28, fs/quota_v2.c) is the past form; sibling QUOTA-014 uses v2.6.33 |
| EXT4-QUOTA-017 | e2fsprogs v1.42 | quota inodes (feature quota) absent at v2.6.28; named in lib/e2p/feature.c:62 at v1.42; kernel first-class v3.6; siblings QUOTA-001..003 use e2fsprogs v1.42 |
| EXT4-SPECIAL-006 | v3.18 | the whiteout form is written by ext4 from RENAME_WHITEOUT (cd808deced43, v3.18-rc2); at v2.6.28 only mknod c 0 0 by hand produces the bytes, with no whiteout meaning |
| EXT4-SPECIALINO-008 | v3.10 | EXT4_IOC_SWAP_BOOT absent at v2.6.28; 393d1d1d7693 first contained in v3.10-rc1 |
| EXT4-SUPER-053 | v2.6.36 | s_first_error_func/s_last_error_func absent at v2.6.28; 1c13d5c08728 first contained in v2.6.36-rc1; STATE-005 already uses v2.6.36 |
| EXT4-TIME-029 | v4.19 | the _hi timestamp bytes are absent at v2.6.28 (struct ends in s_reserved[162]); 6a0678a79bb3 first contained in v4.19-rc1 |

## Kept cases and unresolved

Partial union cases (principal form exists at the tag, a listed alternative does not; since left, split suggested): FEATURES-007, STATE-013, SUPER-030, SUPER-076. EXTENTS-027/-028/-029 carry written_by.from v3.7-rc1 although the same shape was written from v2.6.26-rc1 (threshold 7 blocks); written_by not changed. CSUM-024 and QUOTA-006..-012 requires lists a later feature while the form also exists earlier (see per-case line).

## Per case (all audited cases; changed ones repeated for completeness)


- EXT4-ACL-001: kept: v2.6.28 fs/ext4/acl.c (ext4_acl_to_disk, ext4_set_acl) and xattr.h EXT4_XATTR_INDEX_POSIX_ACL_ACCESS/DEFAULT; v1.41.3 lib/e2p/feature.c ext_attr
- EXT4-ACL-002: kept: v2.6.28 fs/ext4/acl.c (ext4_acl_to_disk, ext4_set_acl) and xattr.h EXT4_XATTR_INDEX_POSIX_ACL_ACCESS/DEFAULT; v1.41.3 lib/e2p/feature.c ext_attr
- EXT4-ACL-003: kept: v2.6.28 fs/ext4/acl.c (ext4_acl_to_disk, ext4_set_acl) and xattr.h EXT4_XATTR_INDEX_POSIX_ACL_ACCESS/DEFAULT; v1.41.3 lib/e2p/feature.c ext_attr
- EXT4-ACL-004: kept: v2.6.28 fs/ext4/acl.c (ext4_acl_to_disk, ext4_set_acl) and xattr.h EXT4_XATTR_INDEX_POSIX_ACL_ACCESS/DEFAULT; v1.41.3 lib/e2p/feature.c ext_attr
- EXT4-ACL-005: kept: v2.6.28 fs/ext4/acl.c (ext4_acl_to_disk, ext4_set_acl) and xattr.h EXT4_XATTR_INDEX_POSIX_ACL_ACCESS/DEFAULT; v1.41.3 lib/e2p/feature.c ext_attr
- EXT4-ACL-006: kept: v2.6.28 fs/ext4/acl.c (ext4_acl_to_disk, ext4_set_acl) and xattr.h EXT4_XATTR_INDEX_POSIX_ACL_ACCESS/DEFAULT; v1.41.3 lib/e2p/feature.c ext_attr
- EXT4-ACL-007: kept: v2.6.28 fs/ext4/acl.c (ext4_acl_to_disk, ext4_set_acl) and xattr.h EXT4_XATTR_INDEX_POSIX_ACL_ACCESS/DEFAULT; v1.41.3 lib/e2p/feature.c ext_attr
- EXT4-ACL-008: kept: v2.6.28 fs/ext4/acl.c (ext4_acl_to_disk, ext4_set_acl) and xattr.h EXT4_XATTR_INDEX_POSIX_ACL_ACCESS/DEFAULT; v1.41.3 lib/e2p/feature.c ext_attr
- EXT4-BIGALLOC-012: CHANGED to e2fsprogs v1.42
- EXT4-BITMAPS-001: kept: v2.6.28 balloc.c ext4_init_block_bitmap, ialloc.c ext4_init_inode_bitmap, ext4.h:187 EXT4_BG_INODE_ZEROED, ialloc.c:764 bg_itable_unused update; v1.41.3 lib/ext2fs/rw_bitmaps.c, initialize.c, csum.c (uninit flags), mke2fs.c write_inode_tables (sets INODE_ZEROED)
- EXT4-BITMAPS-002: kept: v2.6.28 balloc.c ext4_init_block_bitmap, ialloc.c ext4_init_inode_bitmap, ext4.h:187 EXT4_BG_INODE_ZEROED, ialloc.c:764 bg_itable_unused update; v1.41.3 lib/ext2fs/rw_bitmaps.c, initialize.c, csum.c (uninit flags), mke2fs.c write_inode_tables (sets INODE_ZEROED)
- EXT4-BITMAPS-003: kept: v2.6.28 balloc.c ext4_init_block_bitmap, ialloc.c ext4_init_inode_bitmap, ext4.h:187 EXT4_BG_INODE_ZEROED, ialloc.c:764 bg_itable_unused update; v1.41.3 lib/ext2fs/rw_bitmaps.c, initialize.c, csum.c (uninit flags), mke2fs.c write_inode_tables (sets INODE_ZEROED)
- EXT4-BITMAPS-004: kept: v2.6.28 balloc.c ext4_init_block_bitmap, ialloc.c ext4_init_inode_bitmap, ext4.h:187 EXT4_BG_INODE_ZEROED, ialloc.c:764 bg_itable_unused update; v1.41.3 lib/ext2fs/rw_bitmaps.c, initialize.c, csum.c (uninit flags), mke2fs.c write_inode_tables (sets INODE_ZEROED)
- EXT4-BITMAPS-005: kept: v2.6.28 balloc.c ext4_init_block_bitmap, ialloc.c ext4_init_inode_bitmap, ext4.h:187 EXT4_BG_INODE_ZEROED, ialloc.c:764 bg_itable_unused update; v1.41.3 lib/ext2fs/rw_bitmaps.c, initialize.c, csum.c (uninit flags), mke2fs.c write_inode_tables (sets INODE_ZEROED)
- EXT4-BITMAPS-006: kept: v2.6.28 balloc.c ext4_init_block_bitmap, ialloc.c ext4_init_inode_bitmap, ext4.h:187 EXT4_BG_INODE_ZEROED, ialloc.c:764 bg_itable_unused update; v1.41.3 lib/ext2fs/rw_bitmaps.c, initialize.c, csum.c (uninit flags), mke2fs.c write_inode_tables (sets INODE_ZEROED)
- EXT4-BITMAPS-007: kept: v2.6.28 balloc.c ext4_init_block_bitmap, ialloc.c ext4_init_inode_bitmap, ext4.h:187 EXT4_BG_INODE_ZEROED, ialloc.c:764 bg_itable_unused update; v1.41.3 lib/ext2fs/rw_bitmaps.c, initialize.c, csum.c (uninit flags), mke2fs.c write_inode_tables (sets INODE_ZEROED)
- EXT4-BITMAPS-008: kept on the tool write: v1.41.3 misc/mke2fs.c:361-380 write_inode_tables sets EXT2_BG_INODE_ZEROED and honours lazy_itable_init (line 796); the kernel at v2.6.28 only defines the bit (ext4.h:187)
- EXT4-BITMAPS-009: v2.6.28 ialloc.c:746-764 updates bg_itable_unused; v1.41.3 lib/ext2fs/csum.c:118-134
- EXT4-BITMAPS-010: kept: v2.6.28 balloc.c ext4_init_block_bitmap, ialloc.c ext4_init_inode_bitmap, ext4.h:187 EXT4_BG_INODE_ZEROED, ialloc.c:764 bg_itable_unused update; v1.41.3 lib/ext2fs/rw_bitmaps.c, initialize.c, csum.c (uninit flags), mke2fs.c write_inode_tables (sets INODE_ZEROED)
- EXT4-BITMAPS-011: kept: v2.6.28 balloc.c ext4_init_block_bitmap, ialloc.c ext4_init_inode_bitmap, ext4.h:187 EXT4_BG_INODE_ZEROED, ialloc.c:764 bg_itable_unused update; v1.41.3 lib/ext2fs/rw_bitmaps.c, initialize.c, csum.c (uninit flags), mke2fs.c write_inode_tables (sets INODE_ZEROED)
- EXT4-BITMAPS-013: kept: v2.6.28 balloc.c ext4_init_block_bitmap, ialloc.c ext4_init_inode_bitmap, ext4.h:187 EXT4_BG_INODE_ZEROED, ialloc.c:764 bg_itable_unused update; v1.41.3 lib/ext2fs/rw_bitmaps.c, initialize.c, csum.c (uninit flags), mke2fs.c write_inode_tables (sets INODE_ZEROED)
- EXT4-BITMAPS-014: kept: v2.6.28 balloc.c ext4_init_block_bitmap, ialloc.c ext4_init_inode_bitmap, ext4.h:187 EXT4_BG_INODE_ZEROED, ialloc.c:764 bg_itable_unused update; v1.41.3 lib/ext2fs/rw_bitmaps.c, initialize.c, csum.c (uninit flags), mke2fs.c write_inode_tables (sets INODE_ZEROED)
- EXT4-BLOCKMAP-001: kept: v2.6.28 inode.c ext4_get_branch/ext4_alloc_branch, ext4.h EXT4_N_BLOCKS; v1.41.3 mke2fs -t ext2|ext3, lib/ext2fs/bmap.c
- EXT4-BLOCKMAP-002: kept: v2.6.28 inode.c ext4_get_branch/ext4_alloc_branch, ext4.h EXT4_N_BLOCKS; v1.41.3 mke2fs -t ext2|ext3, lib/ext2fs/bmap.c
- EXT4-BLOCKMAP-003: kept: v2.6.28 inode.c ext4_get_branch/ext4_alloc_branch, ext4.h EXT4_N_BLOCKS; v1.41.3 mke2fs -t ext2|ext3, lib/ext2fs/bmap.c
- EXT4-BLOCKMAP-004: kept: v2.6.28 inode.c ext4_get_branch/ext4_alloc_branch, ext4.h EXT4_N_BLOCKS; v1.41.3 mke2fs -t ext2|ext3, lib/ext2fs/bmap.c
- EXT4-BLOCKMAP-005: kept: v2.6.28 inode.c ext4_get_branch/ext4_alloc_branch, ext4.h EXT4_N_BLOCKS; v1.41.3 mke2fs -t ext2|ext3, lib/ext2fs/bmap.c
- EXT4-BLOCKMAP-006: kept: v2.6.28 inode.c ext4_get_branch/ext4_alloc_branch, ext4.h EXT4_N_BLOCKS; v1.41.3 mke2fs -t ext2|ext3, lib/ext2fs/bmap.c
- EXT4-BLOCKMAP-007: kept: v2.6.28 inode.c ext4_get_branch/ext4_alloc_branch, ext4.h EXT4_N_BLOCKS; v1.41.3 mke2fs -t ext2|ext3, lib/ext2fs/bmap.c
- EXT4-BLOCKMAP-008: kept: v2.6.28 inode.c ext4_get_branch/ext4_alloc_branch, ext4.h EXT4_N_BLOCKS; v1.41.3 mke2fs -t ext2|ext3, lib/ext2fs/bmap.c
- EXT4-BLOCKMAP-009: kept: v2.6.28 inode.c ext4_get_branch/ext4_alloc_branch, ext4.h EXT4_N_BLOCKS; v1.41.3 mke2fs -t ext2|ext3, lib/ext2fs/bmap.c
- EXT4-BLOCKMAP-010: kept: v2.6.28 inode.c ext4_get_branch/ext4_alloc_branch, ext4.h EXT4_N_BLOCKS; v1.41.3 mke2fs -t ext2|ext3, lib/ext2fs/bmap.c
- EXT4-BLOCKMAP-011: kept: v2.6.28 inode.c ext4_get_branch/ext4_alloc_branch, ext4.h EXT4_N_BLOCKS; v1.41.3 mke2fs -t ext2|ext3, lib/ext2fs/bmap.c
- EXT4-BLOCKMAP-012: kept: v2.6.28 inode.c ext4_get_branch/ext4_alloc_branch, ext4.h EXT4_N_BLOCKS; v1.41.3 mke2fs -t ext2|ext3, lib/ext2fs/bmap.c
- EXT4-BLOCKMAP-013: kept: v2.6.28 inode.c ext4_get_branch/ext4_alloc_branch, ext4.h EXT4_N_BLOCKS; v1.41.3 mke2fs -t ext2|ext3, lib/ext2fs/bmap.c
- EXT4-BLOCKMAP-014: kept: v2.6.28 inode.c ext4_get_branch/ext4_alloc_branch, ext4.h EXT4_N_BLOCKS; v1.41.3 mke2fs -t ext2|ext3, lib/ext2fs/bmap.c
- EXT4-BLOCKMAP-015: kept: v2.6.28 inode.c ext4_get_branch/ext4_alloc_branch, ext4.h EXT4_N_BLOCKS; v1.41.3 mke2fs -t ext2|ext3, lib/ext2fs/bmap.c
- EXT4-BLOCKMAP-016: kept: v2.6.28 inode.c ext4_get_branch/ext4_alloc_branch, ext4.h EXT4_N_BLOCKS; v1.41.3 mke2fs -t ext2|ext3, lib/ext2fs/bmap.c
- EXT4-BLOCKMAP-017: kept: same on-disk forms as BLOCKMAP-009/012/013 (holes in the block map) producible at v2.6.28 by sparse writes; the punch-hole API is later but the form is not
- EXT4-BLOCKMAP-018: kept: v2.6.28 inode.c ext4_get_branch/ext4_alloc_branch, ext4.h EXT4_N_BLOCKS; v1.41.3 mke2fs -t ext2|ext3, lib/ext2fs/bmap.c
- EXT4-BLOCKMAP-019: kept: v2.6.28 inode.c:4299 sets LARGE_FILE; block-mapped files above 2 GiB
- EXT4-BLOCKMAP-020: kept: v2.6.28 inode.c ext4_get_branch/ext4_alloc_branch, ext4.h EXT4_N_BLOCKS; v1.41.3 mke2fs -t ext2|ext3, lib/ext2fs/bmap.c
- EXT4-BLOCKMAP-021: kept: v2.6.28 inode.c:4033-4037 huge_file i_blocks handling
- EXT4-BLOCKMAP-022: CHANGED to e2fsprogs v1.42
- EXT4-BLOCKMAP-024: kept: v2.6.28 inode.c ext4_get_branch/ext4_alloc_branch, ext4.h EXT4_N_BLOCKS; v1.41.3 mke2fs -t ext2|ext3, lib/ext2fs/bmap.c
- EXT4-BLOCKMAP-025: kept: v2.6.28 inode.c ext4_get_branch/ext4_alloc_branch, ext4.h EXT4_N_BLOCKS; v1.41.3 mke2fs -t ext2|ext3, lib/ext2fs/bmap.c
- EXT4-BLOCKMAP-026: kept: v2.6.28 inode.c ext4_get_branch/ext4_alloc_branch, ext4.h EXT4_N_BLOCKS; v1.41.3 mke2fs -t ext2|ext3, lib/ext2fs/bmap.c
- EXT4-BLOCKSIZE-001: kept: v2.6.28 ext4.h:124 EXT4_MAX_BLOCK_SIZE 65536, ext4_fill_super; v1.41.3 mke2fs -b
- EXT4-BLOCKSIZE-002: kept: v2.6.28 ext4.h:124 EXT4_MAX_BLOCK_SIZE 65536, ext4_fill_super; v1.41.3 mke2fs -b
- EXT4-BLOCKSIZE-003: kept: v2.6.28 ext4.h:124 EXT4_MAX_BLOCK_SIZE 65536, ext4_fill_super; v1.41.3 mke2fs -b
- EXT4-BLOCKSIZE-004: kept: v2.6.28 ext4.h:124 EXT4_MAX_BLOCK_SIZE 65536, ext4_fill_super; v1.41.3 mke2fs -b
- EXT4-BLOCKSIZE-005: kept: v2.6.28 ext4.h:124 EXT4_MAX_BLOCK_SIZE 65536, ext4_fill_super; v1.41.3 mke2fs -b
- EXT4-BLOCKSIZE-006: kept: v2.6.28 ext4.h:124 EXT4_MAX_BLOCK_SIZE 65536, ext4_fill_super; v1.41.3 mke2fs -b
- EXT4-CASEFOLD-008: CHANGED to v5.2
- EXT4-CRYPT-021: CHANGED to v4.1
- EXT4-CRYPT-024: CHANGED to v4.1
- EXT4-CSUM-001: v2.6.28 and v1.41.3: absence of GDT_CSUM; mke2fs -O ^uninit_bg
- EXT4-CSUM-002: v1.41.3 misc/mke2fs.conf:11-12 lists uninit_bg; lib/ext2fs/csum.c; kernel ext4_group_desc_csum v2.6.28
- EXT4-CSUM-003: CHANGED to e2fsprogs v1.42
- EXT4-CSUM-010: CHANGED to v3.5
- EXT4-CSUM-020: CHANGED to v3.5
- EXT4-CSUM-024: CHANGED to v3.5
- EXT4-DIR-001: kept: v2.6.28 namei.c ext4_add_entry/ext4_delete_entry, dir.c, ext4.h:858 EXT4_MAX_REC_LEN and ext4_rec_len_to_disk; v1.41.3 lib/ext2fs/newdir.c, e2fsck/rehash.c, pass3.c
- EXT4-DIR-002: kept: v2.6.28 namei.c ext4_add_entry/ext4_delete_entry, dir.c, ext4.h:858 EXT4_MAX_REC_LEN and ext4_rec_len_to_disk; v1.41.3 lib/ext2fs/newdir.c, e2fsck/rehash.c, pass3.c
- EXT4-DIR-003: kept: v2.6.28 namei.c ext4_add_entry/ext4_delete_entry, dir.c, ext4.h:858 EXT4_MAX_REC_LEN and ext4_rec_len_to_disk; v1.41.3 lib/ext2fs/newdir.c, e2fsck/rehash.c, pass3.c
- EXT4-DIR-004: kept: v2.6.28 namei.c ext4_add_entry/ext4_delete_entry, dir.c, ext4.h:858 EXT4_MAX_REC_LEN and ext4_rec_len_to_disk; v1.41.3 lib/ext2fs/newdir.c, e2fsck/rehash.c, pass3.c
- EXT4-DIR-005: kept: v2.6.28 namei.c ext4_add_entry/ext4_delete_entry, dir.c, ext4.h:858 EXT4_MAX_REC_LEN and ext4_rec_len_to_disk; v1.41.3 lib/ext2fs/newdir.c, e2fsck/rehash.c, pass3.c
- EXT4-DIR-009: kept: v2.6.28 namei.c ext4_add_entry/ext4_delete_entry, dir.c, ext4.h:858 EXT4_MAX_REC_LEN and ext4_rec_len_to_disk; v1.41.3 lib/ext2fs/newdir.c, e2fsck/rehash.c, pass3.c
- EXT4-DIR-010: kept: v2.6.28 namei.c ext4_add_entry/ext4_delete_entry, dir.c, ext4.h:858 EXT4_MAX_REC_LEN and ext4_rec_len_to_disk; v1.41.3 lib/ext2fs/newdir.c, e2fsck/rehash.c, pass3.c
- EXT4-DIR-011: kept: v2.6.28 namei.c ext4_add_entry/ext4_delete_entry, dir.c, ext4.h:858 EXT4_MAX_REC_LEN and ext4_rec_len_to_disk; v1.41.3 lib/ext2fs/newdir.c, e2fsck/rehash.c, pass3.c
- EXT4-DIR-015: v2.6.28 ext4.h:858-875 EXT4_MAX_REC_LEN, ext4_rec_len_from_disk; EXT4_MAX_BLOCK_SIZE 65536 at ext4.h:124
- EXT4-DIR-017: kept: v2.6.28 namei.c ext4_add_entry/ext4_delete_entry, dir.c, ext4.h:858 EXT4_MAX_REC_LEN and ext4_rec_len_to_disk; v1.41.3 lib/ext2fs/newdir.c, e2fsck/rehash.c, pass3.c
- EXT4-DIR-018: kept: v2.6.28 namei.c ext4_add_entry/ext4_delete_entry, dir.c, ext4.h:858 EXT4_MAX_REC_LEN and ext4_rec_len_to_disk; v1.41.3 lib/ext2fs/newdir.c, e2fsck/rehash.c, pass3.c
- EXT4-DIR-021: kept: v2.6.28 namei.c ext4_add_entry/ext4_delete_entry, dir.c, ext4.h:858 EXT4_MAX_REC_LEN and ext4_rec_len_to_disk; v1.41.3 lib/ext2fs/newdir.c, e2fsck/rehash.c, pass3.c
- EXT4-DIR-022: kept: v2.6.28 namei.c ext4_add_entry/ext4_delete_entry, dir.c, ext4.h:858 EXT4_MAX_REC_LEN and ext4_rec_len_to_disk; v1.41.3 lib/ext2fs/newdir.c, e2fsck/rehash.c, pass3.c
- EXT4-DIR-023: kept: v2.6.28 namei.c ext4_add_entry/ext4_delete_entry, dir.c, ext4.h:858 EXT4_MAX_REC_LEN and ext4_rec_len_to_disk; v1.41.3 lib/ext2fs/newdir.c, e2fsck/rehash.c, pass3.c
- EXT4-DIR-024: kept: v2.6.28 namei.c ext4_add_entry/ext4_delete_entry, dir.c, ext4.h:858 EXT4_MAX_REC_LEN and ext4_rec_len_to_disk; v1.41.3 lib/ext2fs/newdir.c, e2fsck/rehash.c, pass3.c
- EXT4-DIR-025: kept: v2.6.28 namei.c ext4_add_entry/ext4_delete_entry, dir.c, ext4.h:858 EXT4_MAX_REC_LEN and ext4_rec_len_to_disk; v1.41.3 lib/ext2fs/newdir.c, e2fsck/rehash.c, pass3.c
- EXT4-EAINODE-006: CHANGED to v4.13
- EXT4-EAINODE-010: CHANGED to v4.13
- EXT4-EAINODE-011: CHANGED to v4.13
- EXT4-EXTENTS-001: kept: v2.6.28 extents.c ext4_ext_insert_extent/ext4_ext_split/ext4_ext_grow_indepth, ext4_extents.h (ee_start_hi, ei_leaf_hi, EXT_INIT_MAX_LEN), ext4_fallocate; v1.41.3 lib/ext2fs/extent.c
- EXT4-EXTENTS-002: kept: v2.6.28 extents.c ext4_ext_insert_extent/ext4_ext_split/ext4_ext_grow_indepth, ext4_extents.h (ee_start_hi, ei_leaf_hi, EXT_INIT_MAX_LEN), ext4_fallocate; v1.41.3 lib/ext2fs/extent.c
- EXT4-EXTENTS-003: kept: v2.6.28 extents.c ext4_ext_insert_extent/ext4_ext_split/ext4_ext_grow_indepth, ext4_extents.h (ee_start_hi, ei_leaf_hi, EXT_INIT_MAX_LEN), ext4_fallocate; v1.41.3 lib/ext2fs/extent.c
- EXT4-EXTENTS-004: kept: v2.6.28 extents.c ext4_ext_insert_extent/ext4_ext_split/ext4_ext_grow_indepth, ext4_extents.h (ee_start_hi, ei_leaf_hi, EXT_INIT_MAX_LEN), ext4_fallocate; v1.41.3 lib/ext2fs/extent.c
- EXT4-EXTENTS-006: kept: v2.6.28 extents.c ext4_ext_insert_extent/ext4_ext_split/ext4_ext_grow_indepth, ext4_extents.h (ee_start_hi, ei_leaf_hi, EXT_INIT_MAX_LEN), ext4_fallocate; v1.41.3 lib/ext2fs/extent.c
- EXT4-EXTENTS-007: kept: v2.6.28 extents.c ext4_ext_insert_extent/ext4_ext_split/ext4_ext_grow_indepth, ext4_extents.h (ee_start_hi, ei_leaf_hi, EXT_INIT_MAX_LEN), ext4_fallocate; v1.41.3 lib/ext2fs/extent.c
- EXT4-EXTENTS-008: kept: v2.6.28 extents.c ext4_ext_insert_extent/ext4_ext_split/ext4_ext_grow_indepth, ext4_extents.h (ee_start_hi, ei_leaf_hi, EXT_INIT_MAX_LEN), ext4_fallocate; v1.41.3 lib/ext2fs/extent.c
- EXT4-EXTENTS-009: kept; the eh_max field and ext2fs_extent_header_verify (lib/ext2fs/extent.c, v1.41.3) exist; no release writes a smaller eh_max in normal use (AGGRESSIVE_TEST only), the form is an accepted-by-reader case
- EXT4-EXTENTS-010: kept as above; the checksum-tail wording needs metadata_csum (v3.5) but the eh_max-smaller block form is accepted at v1.41.3 (extent.c)
- EXT4-EXTENTS-011: kept: v2.6.28 extents.c ext4_ext_insert_extent/ext4_ext_split/ext4_ext_grow_indepth, ext4_extents.h (ee_start_hi, ei_leaf_hi, EXT_INIT_MAX_LEN), ext4_fallocate; v1.41.3 lib/ext2fs/extent.c
- EXT4-EXTENTS-012: kept: v2.6.28 extents.c ext4_ext_insert_extent/ext4_ext_split/ext4_ext_grow_indepth, ext4_extents.h (ee_start_hi, ei_leaf_hi, EXT_INIT_MAX_LEN), ext4_fallocate; v1.41.3 lib/ext2fs/extent.c
- EXT4-EXTENTS-013: kept: v2.6.28 extents.c ext4_ext_insert_extent/ext4_ext_split/ext4_ext_grow_indepth, ext4_extents.h (ee_start_hi, ei_leaf_hi, EXT_INIT_MAX_LEN), ext4_fallocate; v1.41.3 lib/ext2fs/extent.c
- EXT4-EXTENTS-014: kept: v2.6.28 extents.c ext4_ext_insert_extent/ext4_ext_split/ext4_ext_grow_indepth, ext4_extents.h (ee_start_hi, ei_leaf_hi, EXT_INIT_MAX_LEN), ext4_fallocate; v1.41.3 lib/ext2fs/extent.c
- EXT4-EXTENTS-015: CHANGED to e2fsprogs v1.42
- EXT4-EXTENTS-016: kept: v2.6.28 extents.c ext4_ext_insert_extent/ext4_ext_split/ext4_ext_grow_indepth, ext4_extents.h (ee_start_hi, ei_leaf_hi, EXT_INIT_MAX_LEN), ext4_fallocate; v1.41.3 lib/ext2fs/extent.c
- EXT4-EXTENTS-017: CHANGED to e2fsprogs v1.42
- EXT4-EXTENTS-018: kept: v2.6.28 super.c ext4_max_size lets block 2^32-2 be written (existing citation); f17722f917b2 (v3.0) only fixes writing block 2^32-1
- EXT4-EXTENTS-019: kept: v2.6.28 extents.c ext4_ext_insert_extent/ext4_ext_split/ext4_ext_grow_indepth, ext4_extents.h (ee_start_hi, ei_leaf_hi, EXT_INIT_MAX_LEN), ext4_fallocate; v1.41.3 lib/ext2fs/extent.c
- EXT4-EXTENTS-021: kept: v2.6.28 extents.c ext4_ext_insert_extent/ext4_ext_split/ext4_ext_grow_indepth, ext4_extents.h (ee_start_hi, ei_leaf_hi, EXT_INIT_MAX_LEN), ext4_fallocate; v1.41.3 lib/ext2fs/extent.c
- EXT4-EXTENTS-022: kept: v2.6.28 extents.c ext4_ext_insert_extent/ext4_ext_split/ext4_ext_grow_indepth, ext4_extents.h (ee_start_hi, ei_leaf_hi, EXT_INIT_MAX_LEN), ext4_fallocate; v1.41.3 lib/ext2fs/extent.c
- EXT4-EXTENTS-024: kept: v2.6.28 extents.c ext4_ext_insert_extent/ext4_ext_split/ext4_ext_grow_indepth, ext4_extents.h (ee_start_hi, ei_leaf_hi, EXT_INIT_MAX_LEN), ext4_fallocate; v1.41.3 lib/ext2fs/extent.c
- EXT4-EXTENTS-025: kept: v2.6.28 extents.c ext4_ext_insert_extent/ext4_ext_split/ext4_ext_grow_indepth, ext4_extents.h (ee_start_hi, ei_leaf_hi, EXT_INIT_MAX_LEN), ext4_fallocate; v1.41.3 lib/ext2fs/extent.c
- EXT4-EXTENTS-026: kept: v2.6.28 extents.c ext4_ext_insert_extent/ext4_ext_split/ext4_ext_grow_indepth, ext4_extents.h (ee_start_hi, ei_leaf_hi, EXT_INIT_MAX_LEN), ext4_fallocate; v1.41.3 lib/ext2fs/extent.c
- EXT4-EXTENTS-027: kept: v2.6.28 extents.c:2367-2412 zero-fills extents of at most 2*EXT4_EXT_ZERO_LEN (14) blocks, same shape. Note: written_by.from v3.7-rc1 is later than the first writer (EXT4_EXT_ZERO_LEN, 3977c965ec35, v2.6.26-rc1); not changed here
- EXT4-EXTENTS-028: kept: v2.6.28 extents.c:2443 tail zero-fill branch (allocated <= EXT4_EXT_ZERO_LEN). written_by.from v3.7-rc1 note as EXTENTS-027
- EXT4-EXTENTS-029: kept: v2.6.28 extents.c:2566 head zero-fill branch. written_by.from v3.7-rc1 note as EXTENTS-027
- EXT4-EXTENTS-030: kept: past form, v2.6.28 extents.c:2367 #define EXT4_EXT_ZERO_LEN 7
- EXT4-EXTENTS-032: kept: v2.6.28 extents.c:2462-2470 and 2636-2646 zero-out fallback on -ENOSPC
- EXT4-EXTENTS-033: kept: v2.6.28 extents.c ext4_ext_insert_extent/ext4_ext_split/ext4_ext_grow_indepth, ext4_extents.h (ee_start_hi, ei_leaf_hi, EXT_INIT_MAX_LEN), ext4_fallocate; v1.41.3 lib/ext2fs/extent.c
- EXT4-FASTCOMMIT-011: CHANGED to v5.10
- EXT4-FASTCOMMIT-019: CHANGED to v5.10
- EXT4-FEATURES-001: kept: v2.6.28 ext4.h:747-785 bit definitions and *_SUPP masks; v1.41.3 lib/e2p/feature.c names, debugfs set_super_value
- EXT4-FEATURES-002: kept: v2.6.28 ext4.h:747-785 bit definitions and *_SUPP masks; v1.41.3 lib/e2p/feature.c names, debugfs set_super_value
- EXT4-FEATURES-003: kept: v2.6.28 ext4.h:747-785 bit definitions and *_SUPP masks; v1.41.3 lib/e2p/feature.c names, debugfs set_super_value
- EXT4-FEATURES-004: kept: v2.6.28 ext4.h:747-785 bit definitions and *_SUPP masks; v1.41.3 lib/e2p/feature.c names, debugfs set_super_value
- EXT4-FEATURES-005: kept: v2.6.28 ext4.h:747-785 bit definitions and *_SUPP masks; v1.41.3 lib/e2p/feature.c names, debugfs set_super_value
- EXT4-FEATURES-006: kept: v2.6.28 ext4.h:747-748 DIR_PREALLOC/IMAGIC_INODES; v1.41.3 feature.c names both
- EXT4-FEATURES-007: kept as partial: lazy_bg (0x40) is named at v1.41.3 (EXT2_FEATURE_COMPAT_LAZY_BG, since E2FSPROGS-1_39); the 0x100 exclude_bitmap/snapshot_bitmap name is v1.42 (6d0ed678 defines it in v1.41.13, feature.c:45 at v1.42). Bit 0x100 on its own is the unknown-bit form of FEATURES-003. Candidate for a split
- EXT4-FEATURES-008: kept: v2.6.28 ext4.h:756 BTREE_DIR in RO_COMPAT_SUPP (line 779-785)
- EXT4-FEATURES-009: CHANGED to e2fsprogs v1.42.1
- EXT4-FEATURES-010: CHANGED to e2fsprogs v1.44.3
- EXT4-FEATURES-012: kept: v2.6.28 ext4.h:762 INCOMPAT_COMPRESSION; v1.41.3 feature.c:59 compression
- EXT4-GROUPS-001: kept: v2.6.28 balloc.c ext4_bg_has_super, super.c ext4_fill_super/ext4_fill_flex_info, resize.c; v1.41.3 lib/ext2fs/initialize.c, alloc_tables.c, closefs.c, mke2fs -G/-g/-N/-O meta_bg
- EXT4-GROUPS-002: kept: v2.6.28 balloc.c ext4_bg_has_super, super.c ext4_fill_super/ext4_fill_flex_info, resize.c; v1.41.3 lib/ext2fs/initialize.c, alloc_tables.c, closefs.c, mke2fs -G/-g/-N/-O meta_bg
- EXT4-GROUPS-003: kept: v2.6.28 balloc.c ext4_bg_has_super, super.c ext4_fill_super/ext4_fill_flex_info, resize.c; v1.41.3 lib/ext2fs/initialize.c, alloc_tables.c, closefs.c, mke2fs -G/-g/-N/-O meta_bg
- EXT4-GROUPS-004: kept: v2.6.28 balloc.c ext4_bg_has_super, super.c ext4_fill_super/ext4_fill_flex_info, resize.c; v1.41.3 lib/ext2fs/initialize.c, alloc_tables.c, closefs.c, mke2fs -G/-g/-N/-O meta_bg
- EXT4-GROUPS-008: kept: 32-byte descriptors are the only form at v2.6.28/v1.41.3
- EXT4-GROUPS-010: CHANGED to e2fsprogs v1.42.9
- EXT4-GROUPS-011: CHANGED to e2fsprogs v1.42.9
- EXT4-GROUPS-015: kept: v1.41.3 mke2fs -G (line 1216), initialize.c flex handling; kernel ext4_fill_flex_info v2.6.28
- EXT4-GROUPS-016: kept: v2.6.28 balloc.c ext4_bg_has_super, super.c ext4_fill_super/ext4_fill_flex_info, resize.c; v1.41.3 lib/ext2fs/initialize.c, alloc_tables.c, closefs.c, mke2fs -G/-g/-N/-O meta_bg
- EXT4-GROUPS-017: kept: v2.6.28 balloc.c ext4_bg_has_super, super.c ext4_fill_super/ext4_fill_flex_info, resize.c; v1.41.3 lib/ext2fs/initialize.c, alloc_tables.c, closefs.c, mke2fs -G/-g/-N/-O meta_bg
- EXT4-GROUPS-020: kept: v2.6.28 balloc.c ext4_bg_has_super, super.c ext4_fill_super/ext4_fill_flex_info, resize.c; v1.41.3 lib/ext2fs/initialize.c, alloc_tables.c, closefs.c, mke2fs -G/-g/-N/-O meta_bg
- EXT4-GROUPS-021: kept: v2.6.28 balloc.c ext4_bg_has_super, super.c ext4_fill_super/ext4_fill_flex_info, resize.c; v1.41.3 lib/ext2fs/initialize.c, alloc_tables.c, closefs.c, mke2fs -G/-g/-N/-O meta_bg
- EXT4-GROUPS-022: kept: v2.6.28 balloc.c ext4_bg_has_super, super.c ext4_fill_super/ext4_fill_flex_info, resize.c; v1.41.3 lib/ext2fs/initialize.c, alloc_tables.c, closefs.c, mke2fs -G/-g/-N/-O meta_bg
- EXT4-GROUPS-023: kept: v2.6.28 balloc.c ext4_bg_has_super, super.c ext4_fill_super/ext4_fill_flex_info, resize.c; v1.41.3 lib/ext2fs/initialize.c, alloc_tables.c, closefs.c, mke2fs -G/-g/-N/-O meta_bg
- EXT4-GROUPS-024: kept: v2.6.28 balloc.c ext4_bg_has_super, super.c ext4_fill_super/ext4_fill_flex_info, resize.c; v1.41.3 lib/ext2fs/initialize.c, alloc_tables.c, closefs.c, mke2fs -G/-g/-N/-O meta_bg
- EXT4-GROUPS-025: kept: v2.6.28 balloc.c ext4_bg_has_super, super.c ext4_fill_super/ext4_fill_flex_info, resize.c; v1.41.3 lib/ext2fs/initialize.c, alloc_tables.c, closefs.c, mke2fs -G/-g/-N/-O meta_bg
- EXT4-GROUPS-026: kept: v2.6.28 balloc.c ext4_bg_has_super, super.c ext4_fill_super/ext4_fill_flex_info, resize.c; v1.41.3 lib/ext2fs/initialize.c, alloc_tables.c, closefs.c, mke2fs -G/-g/-N/-O meta_bg
- EXT4-GROUPS-027: kept: v2.6.28 balloc.c ext4_bg_has_super, super.c ext4_fill_super/ext4_fill_flex_info, resize.c; v1.41.3 lib/ext2fs/initialize.c, alloc_tables.c, closefs.c, mke2fs -G/-g/-N/-O meta_bg
- EXT4-GROUPS-028: kept: v2.6.28 balloc.c ext4_bg_has_super, super.c ext4_fill_super/ext4_fill_flex_info, resize.c; v1.41.3 lib/ext2fs/initialize.c, alloc_tables.c, closefs.c, mke2fs -G/-g/-N/-O meta_bg
- EXT4-GROUPS-029: kept: v2.6.28 balloc.c ext4_bg_has_super, super.c ext4_fill_super/ext4_fill_flex_info, resize.c; v1.41.3 lib/ext2fs/initialize.c, alloc_tables.c, closefs.c, mke2fs -G/-g/-N/-O meta_bg
- EXT4-GROUPS-030: kept: v2.6.28 balloc.c ext4_bg_has_super, super.c ext4_fill_super/ext4_fill_flex_info, resize.c; v1.41.3 lib/ext2fs/initialize.c, alloc_tables.c, closefs.c, mke2fs -G/-g/-N/-O meta_bg
- EXT4-GROUPS-031: kept: v2.6.28 balloc.c ext4_bg_has_super, super.c ext4_fill_super/ext4_fill_flex_info, resize.c; v1.41.3 lib/ext2fs/initialize.c, alloc_tables.c, closefs.c, mke2fs -G/-g/-N/-O meta_bg
- EXT4-GROUPS-036: CHANGED to e2fsprogs v1.42
- EXT4-GROUPS-037: kept: v2.6.28 balloc.c ext4_bg_has_super, super.c ext4_fill_super/ext4_fill_flex_info, resize.c; v1.41.3 lib/ext2fs/initialize.c, alloc_tables.c, closefs.c, mke2fs -G/-g/-N/-O meta_bg
- EXT4-HTREE-001: kept: v2.6.28 namei.c ext4_dx_add_entry, dx_probe (indirect_levels), hash.c; v1.41.3 e2fsck/rehash.c, lib/ext2fs/dirhash.c, tune2fs.c -E hash_alg (line 922)
- EXT4-HTREE-002: kept: v2.6.28 namei.c ext4_dx_add_entry, dx_probe (indirect_levels), hash.c; v1.41.3 e2fsck/rehash.c, lib/ext2fs/dirhash.c, tune2fs.c -E hash_alg (line 922)
- EXT4-HTREE-003: kept: v2.6.28 namei.c ext4_dx_add_entry, dx_probe (indirect_levels), hash.c; v1.41.3 e2fsck/rehash.c, lib/ext2fs/dirhash.c, tune2fs.c -E hash_alg (line 922)
- EXT4-HTREE-004: kept: v2.6.28 namei.c ext4_dx_add_entry, dx_probe (indirect_levels), hash.c; v1.41.3 e2fsck/rehash.c, lib/ext2fs/dirhash.c, tune2fs.c -E hash_alg (line 922)
- EXT4-HTREE-006: kept: v2.6.28 namei.c ext4_dx_add_entry, dx_probe (indirect_levels), hash.c; v1.41.3 e2fsck/rehash.c, lib/ext2fs/dirhash.c, tune2fs.c -E hash_alg (line 922)
- EXT4-HTREE-007: kept: v2.6.28 namei.c ext4_dx_add_entry, dx_probe (indirect_levels), hash.c; v1.41.3 e2fsck/rehash.c, lib/ext2fs/dirhash.c, tune2fs.c -E hash_alg (line 922)
- EXT4-HTREE-008: kept: v2.6.28 namei.c ext4_dx_add_entry, dx_probe (indirect_levels), hash.c; v1.41.3 e2fsck/rehash.c, lib/ext2fs/dirhash.c, tune2fs.c -E hash_alg (line 922)
- EXT4-HTREE-009: kept: v2.6.28 namei.c ext4_dx_add_entry, dx_probe (indirect_levels), hash.c; v1.41.3 e2fsck/rehash.c, lib/ext2fs/dirhash.c, tune2fs.c -E hash_alg (line 922)
- EXT4-HTREE-014: kept: v2.6.28 namei.c ext4_dx_add_entry, dx_probe (indirect_levels), hash.c; v1.41.3 e2fsck/rehash.c, lib/ext2fs/dirhash.c, tune2fs.c -E hash_alg (line 922)
- EXT4-HTREE-016: kept: v2.6.28 namei.c ext4_dx_add_entry, dx_probe (indirect_levels), hash.c; v1.41.3 e2fsck/rehash.c, lib/ext2fs/dirhash.c, tune2fs.c -E hash_alg (line 922)
- EXT4-HTREE-017: kept: v2.6.28 namei.c ext4_dx_add_entry, dx_probe (indirect_levels), hash.c; v1.41.3 e2fsck/rehash.c, lib/ext2fs/dirhash.c, tune2fs.c -E hash_alg (line 922)
- EXT4-HTREE-018: kept: v2.6.28 namei.c ext4_dx_add_entry, dx_probe (indirect_levels), hash.c; v1.41.3 e2fsck/rehash.c, lib/ext2fs/dirhash.c, tune2fs.c -E hash_alg (line 922)
- EXT4-HTREE-021: kept: v2.6.28 namei.c ext4_dx_add_entry, dx_probe (indirect_levels), hash.c; v1.41.3 e2fsck/rehash.c, lib/ext2fs/dirhash.c, tune2fs.c -E hash_alg (line 922)
- EXT4-HTREE-022: kept: v2.6.28 namei.c ext4_dx_add_entry, dx_probe (indirect_levels), hash.c; v1.41.3 e2fsck/rehash.c, lib/ext2fs/dirhash.c, tune2fs.c -E hash_alg (line 922)
- EXT4-HTREE-024: kept: v2.6.28 namei.c:389-395 dx_probe rejects indirect_levels > 1, 1531-1536 'Directory index full!'; v1.41.3 e2fsck pass1.c:1590
- EXT4-HTREE-026: kept: v2.6.28 namei.c ext4_dx_add_entry, dx_probe (indirect_levels), hash.c; v1.41.3 e2fsck/rehash.c, lib/ext2fs/dirhash.c, tune2fs.c -E hash_alg (line 922)
- EXT4-HTREE-031: kept: v2.6.28 namei.c ext4_dx_add_entry, dx_probe (indirect_levels), hash.c; v1.41.3 e2fsck/rehash.c, lib/ext2fs/dirhash.c, tune2fs.c -E hash_alg (line 922)
- EXT4-HTREE-032: kept: v2.6.28 namei.c ext4_dx_add_entry, dx_probe (indirect_levels), hash.c; v1.41.3 e2fsck/rehash.c, lib/ext2fs/dirhash.c, tune2fs.c -E hash_alg (line 922)
- EXT4-HTREE-033: kept: v2.6.28 namei.c ext4_dx_add_entry, dx_probe (indirect_levels), hash.c; v1.41.3 e2fsck/rehash.c, lib/ext2fs/dirhash.c, tune2fs.c -E hash_alg (line 922)
- EXT4-IFLAGS-001: kept: v2.6.28 ext4.h:225-243 flag definitions, ext4_set_inode_flags/ext4_get_inode_flags, ioctl.c; v1.41.3 lib/e2p/pf.c, misc/chattr.c
- EXT4-IFLAGS-002: kept: v2.6.28 ext4.h:225-243 flag definitions, ext4_set_inode_flags/ext4_get_inode_flags, ioctl.c; v1.41.3 lib/e2p/pf.c, misc/chattr.c
- EXT4-IFLAGS-003: kept: v2.6.28 ext4.h:225-243 flag definitions, ext4_set_inode_flags/ext4_get_inode_flags, ioctl.c; v1.41.3 lib/e2p/pf.c, misc/chattr.c
- EXT4-IFLAGS-004: kept: v2.6.28 ext4.h:225-243 flag definitions, ext4_set_inode_flags/ext4_get_inode_flags, ioctl.c; v1.41.3 lib/e2p/pf.c, misc/chattr.c
- EXT4-IFLAGS-005: kept: v2.6.28 ext4.h:225-243 flag definitions, ext4_set_inode_flags/ext4_get_inode_flags, ioctl.c; v1.41.3 lib/e2p/pf.c, misc/chattr.c
- EXT4-IFLAGS-006: kept: v2.6.28 ext4.h:225-243 flag definitions, ext4_set_inode_flags/ext4_get_inode_flags, ioctl.c; v1.41.3 lib/e2p/pf.c, misc/chattr.c
- EXT4-IFLAGS-007: kept: v2.6.28 ext4.h:225-243 flag definitions, ext4_set_inode_flags/ext4_get_inode_flags, ioctl.c; v1.41.3 lib/e2p/pf.c, misc/chattr.c
- EXT4-IFLAGS-008: kept: v2.6.28 ext4.h:225-243 flag definitions, ext4_set_inode_flags/ext4_get_inode_flags, ioctl.c; v1.41.3 lib/e2p/pf.c, misc/chattr.c
- EXT4-IFLAGS-009: kept: v2.6.28 ext4.h:225-243 flag definitions, ext4_set_inode_flags/ext4_get_inode_flags, ioctl.c; v1.41.3 lib/e2p/pf.c, misc/chattr.c
- EXT4-IFLAGS-010: kept: v2.6.28 ext4.h:225-243 flag definitions, ext4_set_inode_flags/ext4_get_inode_flags, ioctl.c; v1.41.3 lib/e2p/pf.c, misc/chattr.c
- EXT4-IFLAGS-011: kept: v2.6.28 ext4.h:225-243 flag definitions, ext4_set_inode_flags/ext4_get_inode_flags, ioctl.c; v1.41.3 lib/e2p/pf.c, misc/chattr.c
- EXT4-IFLAGS-012: kept: v2.6.28 ext4.h:225-243 flag definitions, ext4_set_inode_flags/ext4_get_inode_flags, ioctl.c; v1.41.3 lib/e2p/pf.c, misc/chattr.c
- EXT4-IFLAGS-014: kept: v2.6.28 ext4.h:225-243 flag definitions, ext4_set_inode_flags/ext4_get_inode_flags, ioctl.c; v1.41.3 lib/e2p/pf.c, misc/chattr.c
- EXT4-IFLAGS-015: kept: v2.6.28 ext4.h:225-243 flag definitions, ext4_set_inode_flags/ext4_get_inode_flags, ioctl.c; v1.41.3 lib/e2p/pf.c, misc/chattr.c
- EXT4-IFLAGS-018: kept: v2.6.28 ext4.h:225-243 flag definitions, ext4_set_inode_flags/ext4_get_inode_flags, ioctl.c; v1.41.3 lib/e2p/pf.c, misc/chattr.c
- EXT4-IFLAGS-019: kept: v2.6.28 ext4.h:225-243 flag definitions, ext4_set_inode_flags/ext4_get_inode_flags, ioctl.c; v1.41.3 lib/e2p/pf.c, misc/chattr.c
- EXT4-INODE-001: kept: v2.6.28 inode.c (ext4_do_update_inode, i_blocks_high, i_version_hi at 4154/4335), ext4.h:340-397 struct ext4_inode; v1.41.3 lib/ext2fs/ext2_fs.h struct ext2_inode_large, inode.c ext2fs_write_new_inode
- EXT4-INODE-002: CHANGED to v4.4
- EXT4-INODE-003: kept: v2.6.28 ext4.h:340-397 struct ends at i_version_hi (28 bytes after 128), super.c:2373-2375; v1.41.3 initialize.c:177-182
- EXT4-INODE-004: kept: v2.6.28 inode.c (ext4_do_update_inode, i_blocks_high, i_version_hi at 4154/4335), ext4.h:340-397 struct ext4_inode; v1.41.3 lib/ext2fs/ext2_fs.h struct ext2_inode_large, inode.c ext2fs_write_new_inode
- EXT4-INODE-005: kept: v2.6.28 inode.c (ext4_do_update_inode, i_blocks_high, i_version_hi at 4154/4335), ext4.h:340-397 struct ext4_inode; v1.41.3 lib/ext2fs/ext2_fs.h struct ext2_inode_large, inode.c ext2fs_write_new_inode
- EXT4-INODE-007: kept: v2.6.28 inode.c (ext4_do_update_inode, i_blocks_high, i_version_hi at 4154/4335), ext4.h:340-397 struct ext4_inode; v1.41.3 lib/ext2fs/ext2_fs.h struct ext2_inode_large, inode.c ext2fs_write_new_inode
- EXT4-INODE-009: kept: s_want_extra_isize from the superblock is honoured at v2.6.28 super.c:2373-2375; the mount option debug_want_extra_isize named in written_by.option is not in v2.6.28 fs/ext4 (debugfs ssv remains the writer)
- EXT4-INODE-010: kept: v2.6.28 inode.c (ext4_do_update_inode, i_blocks_high, i_version_hi at 4154/4335), ext4.h:340-397 struct ext4_inode; v1.41.3 lib/ext2fs/ext2_fs.h struct ext2_inode_large, inode.c ext2fs_write_new_inode
- EXT4-INODE-011: kept: v2.6.28 inode.c (ext4_do_update_inode, i_blocks_high, i_version_hi at 4154/4335), ext4.h:340-397 struct ext4_inode; v1.41.3 lib/ext2fs/ext2_fs.h struct ext2_inode_large, inode.c ext2fs_write_new_inode
- EXT4-INODE-012: kept: v2.6.28 inode.c (ext4_do_update_inode, i_blocks_high, i_version_hi at 4154/4335), ext4.h:340-397 struct ext4_inode; v1.41.3 lib/ext2fs/ext2_fs.h struct ext2_inode_large, inode.c ext2fs_write_new_inode
- EXT4-INODE-013: kept: v2.6.28 inode.c (ext4_do_update_inode, i_blocks_high, i_version_hi at 4154/4335), ext4.h:340-397 struct ext4_inode; v1.41.3 lib/ext2fs/ext2_fs.h struct ext2_inode_large, inode.c ext2fs_write_new_inode
- EXT4-INODE-014: kept: v2.6.28 inode.c (ext4_do_update_inode, i_blocks_high, i_version_hi at 4154/4335), ext4.h:340-397 struct ext4_inode; v1.41.3 lib/ext2fs/ext2_fs.h struct ext2_inode_large, inode.c ext2fs_write_new_inode
- EXT4-INODE-015: kept: v1.41.3 misc/tune2fs.c:803 -I
- EXT4-INODE-016: kept: v2.6.28 inode.c (ext4_do_update_inode, i_blocks_high, i_version_hi at 4154/4335), ext4.h:340-397 struct ext4_inode; v1.41.3 lib/ext2fs/ext2_fs.h struct ext2_inode_large, inode.c ext2fs_write_new_inode
- EXT4-INODE-017: kept: v2.6.28 inode.c (ext4_do_update_inode, i_blocks_high, i_version_hi at 4154/4335), ext4.h:340-397 struct ext4_inode; v1.41.3 lib/ext2fs/ext2_fs.h struct ext2_inode_large, inode.c ext2fs_write_new_inode
- EXT4-INODE-018: kept: v2.6.28 inode.c (ext4_do_update_inode, i_blocks_high, i_version_hi at 4154/4335), ext4.h:340-397 struct ext4_inode; v1.41.3 lib/ext2fs/ext2_fs.h struct ext2_inode_large, inode.c ext2fs_write_new_inode
- EXT4-INODE-020: kept: v2.6.28 inode.c (ext4_do_update_inode, i_blocks_high, i_version_hi at 4154/4335), ext4.h:340-397 struct ext4_inode; v1.41.3 lib/ext2fs/ext2_fs.h struct ext2_inode_large, inode.c ext2fs_write_new_inode
- EXT4-INODE-021: kept: v2.6.28 inode.c (ext4_do_update_inode, i_blocks_high, i_version_hi at 4154/4335), ext4.h:340-397 struct ext4_inode; v1.41.3 lib/ext2fs/ext2_fs.h struct ext2_inode_large, inode.c ext2fs_write_new_inode
- EXT4-INODE-022: kept: v2.6.28 inode.c (ext4_do_update_inode, i_blocks_high, i_version_hi at 4154/4335), ext4.h:340-397 struct ext4_inode; v1.41.3 lib/ext2fs/ext2_fs.h struct ext2_inode_large, inode.c ext2fs_write_new_inode
- EXT4-INODE-023: kept: v2.6.28 inode.c:4033 HUGE_FILE i_blocks_high
- EXT4-INODE-024: kept: v2.6.28 ext4.h:242 EXT4_HUGE_FILE_FL, inode.c:4037
- EXT4-INODE-025: kept: v2.6.28 inode.c (ext4_do_update_inode, i_blocks_high, i_version_hi at 4154/4335), ext4.h:340-397 struct ext4_inode; v1.41.3 lib/ext2fs/ext2_fs.h struct ext2_inode_large, inode.c ext2fs_write_new_inode
- EXT4-INODE-027: kept: v2.6.28 inode.c (ext4_do_update_inode, i_blocks_high, i_version_hi at 4154/4335), ext4.h:340-397 struct ext4_inode; v1.41.3 lib/ext2fs/ext2_fs.h struct ext2_inode_large, inode.c ext2fs_write_new_inode
- EXT4-INODE-028: kept: v2.6.28 inode.c (ext4_do_update_inode, i_blocks_high, i_version_hi at 4154/4335), ext4.h:340-397 struct ext4_inode; v1.41.3 lib/ext2fs/ext2_fs.h struct ext2_inode_large, inode.c ext2fs_write_new_inode
- EXT4-INODE-029: kept: v2.6.28 ext4.h:396, inode.c:4154/4335 i_version_hi
- EXT4-INODE-031: kept: v2.6.28 inode.c (ext4_do_update_inode, i_blocks_high, i_version_hi at 4154/4335), ext4.h:340-397 struct ext4_inode; v1.41.3 lib/ext2fs/ext2_fs.h struct ext2_inode_large, inode.c ext2fs_write_new_inode
- EXT4-INODE-032: kept: v2.6.28 inode.c (ext4_do_update_inode, i_blocks_high, i_version_hi at 4154/4335), ext4.h:340-397 struct ext4_inode; v1.41.3 lib/ext2fs/ext2_fs.h struct ext2_inode_large, inode.c ext2fs_write_new_inode
- EXT4-INODE-033: kept: v2.6.28 inode.c (ext4_do_update_inode, i_blocks_high, i_version_hi at 4154/4335), ext4.h:340-397 struct ext4_inode; v1.41.3 lib/ext2fs/ext2_fs.h struct ext2_inode_large, inode.c ext2fs_write_new_inode
- EXT4-INODE-034: kept: v2.6.28 inode.c (ext4_do_update_inode, i_blocks_high, i_version_hi at 4154/4335), ext4.h:340-397 struct ext4_inode; v1.41.3 lib/ext2fs/ext2_fs.h struct ext2_inode_large, inode.c ext2fs_write_new_inode
- EXT4-INODE-035: kept: v2.6.28 inode.c (ext4_do_update_inode, i_blocks_high, i_version_hi at 4154/4335), ext4.h:340-397 struct ext4_inode; v1.41.3 lib/ext2fs/ext2_fs.h struct ext2_inode_large, inode.c ext2fs_write_new_inode
- EXT4-INODE-036: kept: v2.6.28 inode.c (ext4_do_update_inode, i_blocks_high, i_version_hi at 4154/4335), ext4.h:340-397 struct ext4_inode; v1.41.3 lib/ext2fs/ext2_fs.h struct ext2_inode_large, inode.c ext2fs_write_new_inode
- EXT4-JOURNAL-001: kept: v2.6.28 fs/jbd2 recovery.c do_one_pass, revoke.c, commit.c, journal.c, include/linux/jbd2.h; v1.41.3 lib/ext2fs/mkjournal.c (EXTENTS_FL at 301-302), misc/util.c:264, debugfs/logdump.c
- EXT4-JOURNAL-002: kept: v2.6.28 fs/jbd2 recovery.c do_one_pass, revoke.c, commit.c, journal.c, include/linux/jbd2.h; v1.41.3 lib/ext2fs/mkjournal.c (EXTENTS_FL at 301-302), misc/util.c:264, debugfs/logdump.c
- EXT4-JOURNAL-003: kept: v2.6.28 fs/jbd2 recovery.c do_one_pass, revoke.c, commit.c, journal.c, include/linux/jbd2.h; v1.41.3 lib/ext2fs/mkjournal.c (EXTENTS_FL at 301-302), misc/util.c:264, debugfs/logdump.c
- EXT4-JOURNAL-004: kept: v2.6.28 fs/jbd2 recovery.c do_one_pass, revoke.c, commit.c, journal.c, include/linux/jbd2.h; v1.41.3 lib/ext2fs/mkjournal.c (EXTENTS_FL at 301-302), misc/util.c:264, debugfs/logdump.c
- EXT4-JOURNAL-005: kept: v2.6.28 fs/jbd2 recovery.c do_one_pass, revoke.c, commit.c, journal.c, include/linux/jbd2.h; v1.41.3 lib/ext2fs/mkjournal.c (EXTENTS_FL at 301-302), misc/util.c:264, debugfs/logdump.c
- EXT4-JOURNAL-006: kept: v2.6.28 fs/jbd2 recovery.c do_one_pass, revoke.c, commit.c, journal.c, include/linux/jbd2.h; v1.41.3 lib/ext2fs/mkjournal.c (EXTENTS_FL at 301-302), misc/util.c:264, debugfs/logdump.c
- EXT4-JOURNAL-008: kept: v2.6.28 fs/jbd2 recovery.c do_one_pass, revoke.c, commit.c, journal.c, include/linux/jbd2.h; v1.41.3 lib/ext2fs/mkjournal.c (EXTENTS_FL at 301-302), misc/util.c:264, debugfs/logdump.c
- EXT4-JOURNAL-009: kept: v2.6.28 fs/jbd2 recovery.c do_one_pass, revoke.c, commit.c, journal.c, include/linux/jbd2.h; v1.41.3 lib/ext2fs/mkjournal.c (EXTENTS_FL at 301-302), misc/util.c:264, debugfs/logdump.c
- EXT4-JOURNAL-010: kept: v2.6.28 fs/jbd2 recovery.c do_one_pass, revoke.c, commit.c, journal.c, include/linux/jbd2.h; v1.41.3 lib/ext2fs/mkjournal.c (EXTENTS_FL at 301-302), misc/util.c:264, debugfs/logdump.c
- EXT4-JOURNAL-012: kept: v2.6.28 fs/jbd2 recovery.c do_one_pass, revoke.c, commit.c, journal.c, include/linux/jbd2.h; v1.41.3 lib/ext2fs/mkjournal.c (EXTENTS_FL at 301-302), misc/util.c:264, debugfs/logdump.c
- EXT4-JOURNAL-013: kept: v2.6.28 fs/jbd2 recovery.c do_one_pass, revoke.c, commit.c, journal.c, include/linux/jbd2.h; v1.41.3 lib/ext2fs/mkjournal.c (EXTENTS_FL at 301-302), misc/util.c:264, debugfs/logdump.c
- EXT4-JOURNAL-014: kept: v2.6.28 fs/jbd2 recovery.c do_one_pass, revoke.c, commit.c, journal.c, include/linux/jbd2.h; v1.41.3 lib/ext2fs/mkjournal.c (EXTENTS_FL at 301-302), misc/util.c:264, debugfs/logdump.c
- EXT4-JOURNAL-015: kept: v2.6.28 fs/jbd2 recovery.c do_one_pass, revoke.c, commit.c, journal.c, include/linux/jbd2.h; v1.41.3 lib/ext2fs/mkjournal.c (EXTENTS_FL at 301-302), misc/util.c:264, debugfs/logdump.c
- EXT4-JOURNAL-016: kept: 32-bit journal is the default; v2.6.28 super.c:2289 sets 64BIT only above 2^32 blocks
- EXT4-JOURNAL-017: CHANGED to e2fsprogs v1.42
- EXT4-JOURNAL-018: kept: v1.41.3 lib/ext2fs/mkjournal.c:51 rejects sizes below 1024
- EXT4-JOURNAL-021: kept: v2.6.28 fs/jbd2 recovery.c do_one_pass, revoke.c, commit.c, journal.c, include/linux/jbd2.h; v1.41.3 lib/ext2fs/mkjournal.c (EXTENTS_FL at 301-302), misc/util.c:264, debugfs/logdump.c
- EXT4-JOURNAL-022: kept: v2.6.28 fs/jbd2 recovery.c do_one_pass, revoke.c, commit.c, journal.c, include/linux/jbd2.h; v1.41.3 lib/ext2fs/mkjournal.c (EXTENTS_FL at 301-302), misc/util.c:264, debugfs/logdump.c
- EXT4-JOURNAL-023: kept: v2.6.28 fs/jbd2 recovery.c do_one_pass, revoke.c, commit.c, journal.c, include/linux/jbd2.h; v1.41.3 lib/ext2fs/mkjournal.c (EXTENTS_FL at 301-302), misc/util.c:264, debugfs/logdump.c
- EXT4-JOURNAL-024: kept: v2.6.28 fs/jbd2 recovery.c do_one_pass, revoke.c, commit.c, journal.c, include/linux/jbd2.h; v1.41.3 lib/ext2fs/mkjournal.c (EXTENTS_FL at 301-302), misc/util.c:264, debugfs/logdump.c
- EXT4-JOURNAL-025: kept: v2.6.28 fs/jbd2 recovery.c do_one_pass, revoke.c, commit.c, journal.c, include/linux/jbd2.h; v1.41.3 lib/ext2fs/mkjournal.c (EXTENTS_FL at 301-302), misc/util.c:264, debugfs/logdump.c
- EXT4-JOURNAL-026: kept: v2.6.28 fs/jbd2 recovery.c do_one_pass, revoke.c, commit.c, journal.c, include/linux/jbd2.h; v1.41.3 lib/ext2fs/mkjournal.c (EXTENTS_FL at 301-302), misc/util.c:264, debugfs/logdump.c
- EXT4-JOURNAL-027: kept: v2.6.28 fs/jbd2 recovery.c do_one_pass, revoke.c, commit.c, journal.c, include/linux/jbd2.h; v1.41.3 lib/ext2fs/mkjournal.c (EXTENTS_FL at 301-302), misc/util.c:264, debugfs/logdump.c
- EXT4-JOURNAL-028: kept: v2.6.28 fs/jbd2 recovery.c do_one_pass, revoke.c, commit.c, journal.c, include/linux/jbd2.h; v1.41.3 lib/ext2fs/mkjournal.c (EXTENTS_FL at 301-302), misc/util.c:264, debugfs/logdump.c
- EXT4-JOURNAL-029: CHANGED to e2fsprogs v1.42
- EXT4-JOURNAL-030: kept: v2.6.28 fs/jbd2 recovery.c do_one_pass, revoke.c, commit.c, journal.c, include/linux/jbd2.h; v1.41.3 lib/ext2fs/mkjournal.c (EXTENTS_FL at 301-302), misc/util.c:264, debugfs/logdump.c
- EXT4-JOURNAL-031: kept: v2.6.28 fs/jbd2 recovery.c do_one_pass, revoke.c, commit.c, journal.c, include/linux/jbd2.h; v1.41.3 lib/ext2fs/mkjournal.c (EXTENTS_FL at 301-302), misc/util.c:264, debugfs/logdump.c
- EXT4-JOURNAL-032: kept: v2.6.28 jbd2.h COMPAT_CHECKSUM and ext4 super.c:2283 (commit 818d276ceb83, v2.6.25)
- EXT4-JOURNAL-036: kept: v2.6.28 jbd2.h/ super.c:2300 ASYNC_COMMIT (818d276ceb83, v2.6.25)
- EXT4-JOURNAL-037: kept: v2.6.28 fs/jbd2 recovery.c do_one_pass, revoke.c, commit.c, journal.c, include/linux/jbd2.h; v1.41.3 lib/ext2fs/mkjournal.c (EXTENTS_FL at 301-302), misc/util.c:264, debugfs/logdump.c
- EXT4-JOURNAL-038: kept: v2.6.28 fs/jbd2 recovery.c do_one_pass, revoke.c, commit.c, journal.c, include/linux/jbd2.h; v1.41.3 lib/ext2fs/mkjournal.c (EXTENTS_FL at 301-302), misc/util.c:264, debugfs/logdump.c
- EXT4-JOURNAL-039: kept: v2.6.28 fs/jbd2 recovery.c do_one_pass, revoke.c, commit.c, journal.c, include/linux/jbd2.h; v1.41.3 lib/ext2fs/mkjournal.c (EXTENTS_FL at 301-302), misc/util.c:264, debugfs/logdump.c
- EXT4-JOURNAL-040: kept: v2.6.28 fs/jbd2 recovery.c do_one_pass, revoke.c, commit.c, journal.c, include/linux/jbd2.h; v1.41.3 lib/ext2fs/mkjournal.c (EXTENTS_FL at 301-302), misc/util.c:264, debugfs/logdump.c
- EXT4-JOURNAL-041: kept: v2.6.28 fs/jbd2 recovery.c do_one_pass, revoke.c, commit.c, journal.c, include/linux/jbd2.h; v1.41.3 lib/ext2fs/mkjournal.c (EXTENTS_FL at 301-302), misc/util.c:264, debugfs/logdump.c
- EXT4-JOURNAL-042: kept: v2.6.28 fs/jbd2 recovery.c do_one_pass, revoke.c, commit.c, journal.c, include/linux/jbd2.h; v1.41.3 lib/ext2fs/mkjournal.c (EXTENTS_FL at 301-302), misc/util.c:264, debugfs/logdump.c
- EXT4-JOURNAL-043: kept: v2.6.28 fs/jbd2 recovery.c do_one_pass, revoke.c, commit.c, journal.c, include/linux/jbd2.h; v1.41.3 lib/ext2fs/mkjournal.c (EXTENTS_FL at 301-302), misc/util.c:264, debugfs/logdump.c
- EXT4-JOURNAL-044: kept: v2.6.28 fs/jbd2 recovery.c do_one_pass, revoke.c, commit.c, journal.c, include/linux/jbd2.h; v1.41.3 lib/ext2fs/mkjournal.c (EXTENTS_FL at 301-302), misc/util.c:264, debugfs/logdump.c
- EXT4-JOURNAL-054: kept: v1.41.3 misc/util.c:264 accepts up to 10240000 blocks; the JBD2_MAX_JOURNAL_BLOCKS name is later but the limit and form exist
- EXT4-LINKS-001: kept: v2.6.28 ext4.h:118 EXT4_LINK_MAX 65000, namei.c:1661 DIR_NLINK handling; v1.41.3 lib/e2p/feature.c dir_nlink
- EXT4-LINKS-002: kept: v2.6.28 ext4.h:118 EXT4_LINK_MAX 65000, namei.c:1661 DIR_NLINK handling; v1.41.3 lib/e2p/feature.c dir_nlink
- EXT4-LINKS-003: kept: v2.6.28 ext4.h:118 EXT4_LINK_MAX 65000, namei.c:1661 DIR_NLINK handling; v1.41.3 lib/e2p/feature.c dir_nlink
- EXT4-LINKS-004: kept: v2.6.28 ext4.h:118 EXT4_LINK_MAX 65000, namei.c:1661 DIR_NLINK handling; v1.41.3 lib/e2p/feature.c dir_nlink
- EXT4-LINKS-005: kept: v2.6.28 ext4.h:118 EXT4_LINK_MAX 65000, namei.c:1661 DIR_NLINK handling; v1.41.3 lib/e2p/feature.c dir_nlink
- EXT4-LINKS-006: kept: v2.6.28 ext4.h:118 EXT4_LINK_MAX 65000, namei.c:1661 DIR_NLINK handling; v1.41.3 lib/e2p/feature.c dir_nlink
- EXT4-LINKS-007: kept: v2.6.28 ext4.h:118 EXT4_LINK_MAX 65000, namei.c:1661 DIR_NLINK handling; v1.41.3 lib/e2p/feature.c dir_nlink
- EXT4-LINKS-008: kept: v2.6.28 ext4.h:118 EXT4_LINK_MAX 65000, namei.c:1661 DIR_NLINK handling; v1.41.3 lib/e2p/feature.c dir_nlink
- EXT4-MMP-006: CHANGED to v3.0
- EXT4-NAMES-001: kept: name bytes are opaque in v2.6.28 namei.c/dir.c (EXT4_NAME_LEN 255); no format dependence
- EXT4-NAMES-002: kept: name bytes are opaque in v2.6.28 namei.c/dir.c (EXT4_NAME_LEN 255); no format dependence
- EXT4-NAMES-003: kept: name bytes are opaque in v2.6.28 namei.c/dir.c (EXT4_NAME_LEN 255); no format dependence
- EXT4-NAMES-004: kept: name bytes are opaque in v2.6.28 namei.c/dir.c (EXT4_NAME_LEN 255); no format dependence
- EXT4-NAMES-005: kept: name bytes are opaque in v2.6.28 namei.c/dir.c (EXT4_NAME_LEN 255); no format dependence
- EXT4-NAMES-006: kept: name bytes are opaque in v2.6.28 namei.c/dir.c (EXT4_NAME_LEN 255); no format dependence
- EXT4-NAMES-007: kept: name bytes are opaque in v2.6.28 namei.c/dir.c (EXT4_NAME_LEN 255); no format dependence
- EXT4-NAMES-008: kept: name bytes are opaque in v2.6.28 namei.c/dir.c (EXT4_NAME_LEN 255); no format dependence
- EXT4-NAMES-009: kept: name bytes are opaque in v2.6.28 namei.c/dir.c (EXT4_NAME_LEN 255); no format dependence
- EXT4-NAMES-010: kept: name bytes are opaque in v2.6.28 namei.c/dir.c (EXT4_NAME_LEN 255); no format dependence
- EXT4-NAMES-011: kept: name bytes are opaque in v2.6.28 namei.c/dir.c (EXT4_NAME_LEN 255); no format dependence
- EXT4-NAMES-012: kept: name bytes are opaque in v2.6.28 namei.c/dir.c (EXT4_NAME_LEN 255); no format dependence
- EXT4-NAMES-013: kept: name bytes are opaque in v2.6.28 namei.c/dir.c (EXT4_NAME_LEN 255); no format dependence
- EXT4-NAMES-014: kept: name bytes are opaque in v2.6.28 namei.c/dir.c (EXT4_NAME_LEN 255); no format dependence
- EXT4-NAMES-016: kept: name bytes are opaque in v2.6.28 namei.c/dir.c (EXT4_NAME_LEN 255); no format dependence
- EXT4-NAMES-017: kept: name bytes are opaque in v2.6.28 namei.c/dir.c (EXT4_NAME_LEN 255); no format dependence
- EXT4-ORPHAN-001: kept: v2.6.28 namei.c ext4_orphan_add, super.c ext4_orphan_cleanup, s_last_orphan (ext4.h:644)
- EXT4-ORPHAN-002: kept: v2.6.28 namei.c ext4_orphan_add, super.c ext4_orphan_cleanup, s_last_orphan (ext4.h:644)
- EXT4-ORPHAN-003: kept: v2.6.28 namei.c ext4_orphan_add, super.c ext4_orphan_cleanup, s_last_orphan (ext4.h:644)
- EXT4-ORPHAN-004: kept: v2.6.28 namei.c ext4_orphan_add, super.c ext4_orphan_cleanup, s_last_orphan (ext4.h:644)
- EXT4-ORPHAN-005: kept: v2.6.28 namei.c ext4_orphan_add, super.c ext4_orphan_cleanup, s_last_orphan (ext4.h:644)
- EXT4-OWNER-001: kept: v2.6.28 inode.c:4254-4276 (uid/gid high halves, nouid32 option NO_UID32, deleted-inode fix-up), ext4.h:528
- EXT4-OWNER-002: kept: v2.6.28 inode.c:4254-4276 (uid/gid high halves, nouid32 option NO_UID32, deleted-inode fix-up), ext4.h:528
- EXT4-OWNER-003: kept: v2.6.28 inode.c:4254-4276 (uid/gid high halves, nouid32 option NO_UID32, deleted-inode fix-up), ext4.h:528
- EXT4-OWNER-004: kept: v2.6.28 inode.c:4254-4276 (uid/gid high halves, nouid32 option NO_UID32, deleted-inode fix-up), ext4.h:528
- EXT4-OWNER-005: kept: v2.6.28 inode.c:4254-4276 (uid/gid high halves, nouid32 option NO_UID32, deleted-inode fix-up), ext4.h:528
- EXT4-OWNER-006: kept: v2.6.28 inode.c:4254-4276 (uid/gid high halves, nouid32 option NO_UID32, deleted-inode fix-up), ext4.h:528
- EXT4-OWNER-007: kept: v2.6.28 inode.c:4259-4269 zeroes uid/gid high halves when i_dtime is set
- EXT4-OWNER-010: kept: v2.6.28 inode.c:4254-4276 (uid/gid high halves, nouid32 option NO_UID32, deleted-inode fix-up), ext4.h:528
- EXT4-OWNER-011: kept: v2.6.28 inode.c:4254-4276 (uid/gid high halves, nouid32 option NO_UID32, deleted-inode fix-up), ext4.h:528
- EXT4-OWNER-012: kept: v2.6.28 inode.c:4254-4276 (uid/gid high halves, nouid32 option NO_UID32, deleted-inode fix-up), ext4.h:528
- EXT4-PROJECT-006: CHANGED to v4.5
- EXT4-PROJECT-009: CHANGED to v4.5
- EXT4-QUOTA-004: CHANGED to v2.6.33
- EXT4-QUOTA-006: kept: v2.6.28 fs/quota_v2.c do_insert_tree. requires names -O quota, but the tree form is also written by the kernel into visible aquota files
- EXT4-QUOTA-007: kept: v2.6.28 fs/quota_v2.c find_free_dqentry/insert_free_dqentry. requires as QUOTA-006
- EXT4-QUOTA-008: kept: v2.6.28 fs/quota_v2.c put_free_dqblk/get_free_dqblk (dqi_free_blk). requires as QUOTA-006
- EXT4-QUOTA-009: kept: v2.6.28 quota_v2.c, super.c usrquota; requires -O quota as QUOTA-006
- EXT4-QUOTA-012: kept: as QUOTA-009
- EXT4-QUOTA-013: kept: v2.6.28 fs/quota_v2.c (do_insert_tree, find_free_dqentry, put_free_dqblk, free_dqentry), quota_v1.c, super.c:857-858 usrjquota/jqfmt options
- EXT4-QUOTA-015: kept: v2.6.28 fs/quota_v2.c (do_insert_tree, find_free_dqentry, put_free_dqblk, free_dqentry), quota_v1.c, super.c:857-858 usrjquota/jqfmt options
- EXT4-QUOTA-017: CHANGED to e2fsprogs v1.42
- EXT4-RESIZE-001: kept: v2.6.28 resize.c, ioctl.c EXT4_IOC_GROUP_EXTEND/GROUP_ADD, ext4.h:751 RESIZE_INODE; v1.41.3 resize/resize2fs.c, resize/online.c, mke2fs -E resize
- EXT4-RESIZE-002: kept: v2.6.28 resize.c, ioctl.c EXT4_IOC_GROUP_EXTEND/GROUP_ADD, ext4.h:751 RESIZE_INODE; v1.41.3 resize/resize2fs.c, resize/online.c, mke2fs -E resize
- EXT4-RESIZE-003: kept: v2.6.28 resize.c, ioctl.c EXT4_IOC_GROUP_EXTEND/GROUP_ADD, ext4.h:751 RESIZE_INODE; v1.41.3 resize/resize2fs.c, resize/online.c, mke2fs -E resize
- EXT4-RESIZE-004: kept: v2.6.28 resize.c, ioctl.c EXT4_IOC_GROUP_EXTEND/GROUP_ADD, ext4.h:751 RESIZE_INODE; v1.41.3 resize/resize2fs.c, resize/online.c, mke2fs -E resize
- EXT4-RESIZE-006: kept: v2.6.28 resize.c, ioctl.c EXT4_IOC_GROUP_EXTEND/GROUP_ADD, ext4.h:751 RESIZE_INODE; v1.41.3 resize/resize2fs.c, resize/online.c, mke2fs -E resize
- EXT4-RESIZE-008: kept: v2.6.28 resize.c, ioctl.c EXT4_IOC_GROUP_EXTEND/GROUP_ADD, ext4.h:751 RESIZE_INODE; v1.41.3 resize/resize2fs.c, resize/online.c, mke2fs -E resize
- EXT4-RESIZE-009: kept: v2.6.28 resize.c, ioctl.c EXT4_IOC_GROUP_EXTEND/GROUP_ADD, ext4.h:751 RESIZE_INODE; v1.41.3 resize/resize2fs.c, resize/online.c, mke2fs -E resize
- EXT4-RESIZE-012: kept: v2.6.28 ioctl.c EXT4_IOC_GROUP_EXTEND writes the same result as the later RESIZE_FS
- EXT4-RESIZE-013: kept: v2.6.28 ioctl.c:217 EXT4_IOC_GROUP_ADD
- EXT4-RESIZE-015: kept: v2.6.28 resize.c, ioctl.c EXT4_IOC_GROUP_EXTEND/GROUP_ADD, ext4.h:751 RESIZE_INODE; v1.41.3 resize/resize2fs.c, resize/online.c, mke2fs -E resize
- EXT4-RESIZE-016: kept: v2.6.28 resize.c, ioctl.c EXT4_IOC_GROUP_EXTEND/GROUP_ADD, ext4.h:751 RESIZE_INODE; v1.41.3 resize/resize2fs.c, resize/online.c, mke2fs -E resize
- EXT4-RESIZE-017: kept: v2.6.28 resize.c, ioctl.c EXT4_IOC_GROUP_EXTEND/GROUP_ADD, ext4.h:751 RESIZE_INODE; v1.41.3 resize/resize2fs.c, resize/online.c, mke2fs -E resize
- EXT4-RESIZE-019: kept: v2.6.28 resize.c, ioctl.c EXT4_IOC_GROUP_EXTEND/GROUP_ADD, ext4.h:751 RESIZE_INODE; v1.41.3 resize/resize2fs.c, resize/online.c, mke2fs -E resize
- EXT4-RESIZE-020: kept: existing range <= v2.6.28..v3.2 (resize.c at v2.6.28)
- EXT4-SPARSE-001: kept: v2.6.28 extents.c (holes are absent extents), ext4_get_branch for block map
- EXT4-SPARSE-002: kept: v2.6.28 extents.c (holes are absent extents), ext4_get_branch for block map
- EXT4-SPARSE-003: kept: v2.6.28 extents.c (holes are absent extents), ext4_get_branch for block map
- EXT4-SPARSE-004: kept: v2.6.28 extents.c (holes are absent extents), ext4_get_branch for block map
- EXT4-SPARSE-005: kept: v2.6.28 extents.c (holes are absent extents), ext4_get_branch for block map
- EXT4-SPECIAL-001: kept: v2.6.28 inode.c device encodings (old/new_encode_dev), special inode init, ext4_mknod in namei.c
- EXT4-SPECIAL-002: kept: v2.6.28 inode.c device encodings (old/new_encode_dev), special inode init, ext4_mknod in namei.c
- EXT4-SPECIAL-003: kept: v2.6.28 inode.c device encodings (old/new_encode_dev), special inode init, ext4_mknod in namei.c
- EXT4-SPECIAL-004: kept: v2.6.28 inode.c device encodings (old/new_encode_dev), special inode init, ext4_mknod in namei.c
- EXT4-SPECIAL-005: kept: v2.6.28 inode.c device encodings (old/new_encode_dev), special inode init, ext4_mknod in namei.c
- EXT4-SPECIAL-006: CHANGED to v3.18
- EXT4-SPECIAL-007: kept: v2.6.28 inode.c device encodings (old/new_encode_dev), special inode init, ext4_mknod in namei.c
- EXT4-SPECIAL-008: kept: v2.6.28 inode.c device encodings (old/new_encode_dev), special inode init, ext4_mknod in namei.c
- EXT4-SPECIAL-009: kept: v2.6.28 inode.c device encodings (old/new_encode_dev), special inode init, ext4_mknod in namei.c
- EXT4-SPECIAL-011: kept: v2.6.28 inode.c device encodings (old/new_encode_dev), special inode init, ext4_mknod in namei.c
- EXT4-SPECIAL-013: kept: v2.6.28 inode.c device encodings (old/new_encode_dev), special inode init, ext4_mknod in namei.c
- EXT4-SPECIALINO-001: kept: v2.6.28 ext4.h EXT4_BOOT_LOADER_INO/EXT4_RESIZE_INO/EXT4_JOURNAL_INO; v1.41.3 misc/mke2fs.c create_lost_and_found/mklost+found, lib/ext2fs/newdir.c, e2fsck/pass3.c e2fsck_get_lost_and_found, badblocks list -l
- EXT4-SPECIALINO-002: kept: v2.6.28 ext4.h EXT4_BOOT_LOADER_INO/EXT4_RESIZE_INO/EXT4_JOURNAL_INO; v1.41.3 misc/mke2fs.c create_lost_and_found/mklost+found, lib/ext2fs/newdir.c, e2fsck/pass3.c e2fsck_get_lost_and_found, badblocks list -l
- EXT4-SPECIALINO-003: kept: v2.6.28 ext4.h EXT4_BOOT_LOADER_INO/EXT4_RESIZE_INO/EXT4_JOURNAL_INO; v1.41.3 misc/mke2fs.c create_lost_and_found/mklost+found, lib/ext2fs/newdir.c, e2fsck/pass3.c e2fsck_get_lost_and_found, badblocks list -l
- EXT4-SPECIALINO-004: kept: v2.6.28 ext4.h EXT4_BOOT_LOADER_INO/EXT4_RESIZE_INO/EXT4_JOURNAL_INO; v1.41.3 misc/mke2fs.c create_lost_and_found/mklost+found, lib/ext2fs/newdir.c, e2fsck/pass3.c e2fsck_get_lost_and_found, badblocks list -l
- EXT4-SPECIALINO-005: kept: v2.6.28 ext4.h EXT4_BOOT_LOADER_INO/EXT4_RESIZE_INO/EXT4_JOURNAL_INO; v1.41.3 misc/mke2fs.c create_lost_and_found/mklost+found, lib/ext2fs/newdir.c, e2fsck/pass3.c e2fsck_get_lost_and_found, badblocks list -l
- EXT4-SPECIALINO-007: kept: v2.6.28 ext4.h EXT4_BOOT_LOADER_INO/EXT4_RESIZE_INO/EXT4_JOURNAL_INO; v1.41.3 misc/mke2fs.c create_lost_and_found/mklost+found, lib/ext2fs/newdir.c, e2fsck/pass3.c e2fsck_get_lost_and_found, badblocks list -l
- EXT4-SPECIALINO-008: CHANGED to v3.10
- EXT4-SPECIALINO-009: kept: reserved inodes 3,4,6,9,10 are the generic form; replica/exclude names are only in the notes
- EXT4-SPECIALINO-010: kept: v2.6.28 ext4.h EXT4_BOOT_LOADER_INO/EXT4_RESIZE_INO/EXT4_JOURNAL_INO; v1.41.3 misc/mke2fs.c create_lost_and_found/mklost+found, lib/ext2fs/newdir.c, e2fsck/pass3.c e2fsck_get_lost_and_found, badblocks list -l
- EXT4-SPECIALINO-011: kept: v2.6.28 ext4.h EXT4_BOOT_LOADER_INO/EXT4_RESIZE_INO/EXT4_JOURNAL_INO; v1.41.3 misc/mke2fs.c create_lost_and_found/mklost+found, lib/ext2fs/newdir.c, e2fsck/pass3.c e2fsck_get_lost_and_found, badblocks list -l
- EXT4-SPECIALINO-015: kept: v2.6.28 ext4.h EXT4_BOOT_LOADER_INO/EXT4_RESIZE_INO/EXT4_JOURNAL_INO; v1.41.3 misc/mke2fs.c create_lost_and_found/mklost+found, lib/ext2fs/newdir.c, e2fsck/pass3.c e2fsck_get_lost_and_found, badblocks list -l
- EXT4-SPECIALINO-016: kept: v2.6.28 ext4.h EXT4_BOOT_LOADER_INO/EXT4_RESIZE_INO/EXT4_JOURNAL_INO; v1.41.3 misc/mke2fs.c create_lost_and_found/mklost+found, lib/ext2fs/newdir.c, e2fsck/pass3.c e2fsck_get_lost_and_found, badblocks list -l
- EXT4-SPECIALINO-017: kept: v2.6.28 ext4.h EXT4_BOOT_LOADER_INO/EXT4_RESIZE_INO/EXT4_JOURNAL_INO; v1.41.3 misc/mke2fs.c create_lost_and_found/mklost+found, lib/ext2fs/newdir.c, e2fsck/pass3.c e2fsck_get_lost_and_found, badblocks list -l
- EXT4-SPECIALINO-018: kept: inode 5 reserved at v2.6.28 (EXT4_BOOT_LOADER_INO); mode bits are written by the boot loader, not by ext4
- EXT4-SPECIALINO-019: kept: v2.6.28 ext4.h EXT4_BOOT_LOADER_INO/EXT4_RESIZE_INO/EXT4_JOURNAL_INO; v1.41.3 misc/mke2fs.c create_lost_and_found/mklost+found, lib/ext2fs/newdir.c, e2fsck/pass3.c e2fsck_get_lost_and_found, badblocks list -l
- EXT4-SPECIALINO-020: kept: v2.6.28 ext4.h EXT4_BOOT_LOADER_INO/EXT4_RESIZE_INO/EXT4_JOURNAL_INO; v1.41.3 misc/mke2fs.c create_lost_and_found/mklost+found, lib/ext2fs/newdir.c, e2fsck/pass3.c e2fsck_get_lost_and_found, badblocks list -l
- EXT4-SPECIALINO-021: kept: v2.6.28 ext4.h EXT4_BOOT_LOADER_INO/EXT4_RESIZE_INO/EXT4_JOURNAL_INO; v1.41.3 misc/mke2fs.c create_lost_and_found/mklost+found, lib/ext2fs/newdir.c, e2fsck/pass3.c e2fsck_get_lost_and_found, badblocks list -l
- EXT4-SPECIALINO-022: kept: v2.6.28 ext4.h EXT4_BOOT_LOADER_INO/EXT4_RESIZE_INO/EXT4_JOURNAL_INO; v1.41.3 misc/mke2fs.c create_lost_and_found/mklost+found, lib/ext2fs/newdir.c, e2fsck/pass3.c e2fsck_get_lost_and_found, badblocks list -l
- EXT4-SPECIALINO-023: kept: v2.6.28 ext4.h EXT4_BOOT_LOADER_INO/EXT4_RESIZE_INO/EXT4_JOURNAL_INO; v1.41.3 misc/mke2fs.c create_lost_and_found/mklost+found, lib/ext2fs/newdir.c, e2fsck/pass3.c e2fsck_get_lost_and_found, badblocks list -l
- EXT4-SPECIALINO-024: kept: v2.6.28 ext4.h EXT4_BOOT_LOADER_INO/EXT4_RESIZE_INO/EXT4_JOURNAL_INO; v1.41.3 misc/mke2fs.c create_lost_and_found/mklost+found, lib/ext2fs/newdir.c, e2fsck/pass3.c e2fsck_get_lost_and_found, badblocks list -l
- EXT4-SPECIALINO-025: kept: v2.6.28 ext4.h EXT4_BOOT_LOADER_INO/EXT4_RESIZE_INO/EXT4_JOURNAL_INO; v1.41.3 misc/mke2fs.c create_lost_and_found/mklost+found, lib/ext2fs/newdir.c, e2fsck/pass3.c e2fsck_get_lost_and_found, badblocks list -l
- EXT4-SPECIALINO-027: kept: v2.6.28 ext4.h EXT4_BOOT_LOADER_INO/EXT4_RESIZE_INO/EXT4_JOURNAL_INO; v1.41.3 misc/mke2fs.c create_lost_and_found/mklost+found, lib/ext2fs/newdir.c, e2fsck/pass3.c e2fsck_get_lost_and_found, badblocks list -l
- EXT4-STATE-001: kept: v2.6.28 ext4.h:501-502 VALID/ERROR/ORPHAN_FS, super.c ext4_commit_super/ext4_clear_journal_err/ext4_mark_recovery_complete, jbd2 needs_recovery handling
- EXT4-STATE-002: kept: v2.6.28 ext4.h:501-502 VALID/ERROR/ORPHAN_FS, super.c ext4_commit_super/ext4_clear_journal_err/ext4_mark_recovery_complete, jbd2 needs_recovery handling
- EXT4-STATE-003: kept: v2.6.28 ext4.h:501-502 VALID/ERROR/ORPHAN_FS, super.c ext4_commit_super/ext4_clear_journal_err/ext4_mark_recovery_complete, jbd2 needs_recovery handling
- EXT4-STATE-004: kept: v2.6.28 ext4.h:501-502 VALID/ERROR/ORPHAN_FS, super.c ext4_commit_super/ext4_clear_journal_err/ext4_mark_recovery_complete, jbd2 needs_recovery handling
- EXT4-STATE-008: kept: v2.6.28 ext4.h:501-502 VALID/ERROR/ORPHAN_FS, super.c ext4_commit_super/ext4_clear_journal_err/ext4_mark_recovery_complete, jbd2 needs_recovery handling
- EXT4-STATE-009: kept: v2.6.28 ext4.h:501-502 VALID/ERROR/ORPHAN_FS, super.c ext4_commit_super/ext4_clear_journal_err/ext4_mark_recovery_complete, jbd2 needs_recovery handling
- EXT4-STATE-010: kept: v2.6.28 ext4.h:501-502 VALID/ERROR/ORPHAN_FS, super.c ext4_commit_super/ext4_clear_journal_err/ext4_mark_recovery_complete, jbd2 needs_recovery handling
- EXT4-STATE-011: kept: v2.6.28 ext4.h:501-502 VALID/ERROR/ORPHAN_FS, super.c ext4_commit_super/ext4_clear_journal_err/ext4_mark_recovery_complete, jbd2 needs_recovery handling
- EXT4-STATE-012: kept: v2.6.28 ext4.h:501-502 VALID/ERROR/ORPHAN_FS, super.c ext4_commit_super/ext4_clear_journal_err/ext4_mark_recovery_complete, jbd2 needs_recovery handling
- EXT4-STATE-013: kept as partial: ORPHAN_FS 0x4 defined at v2.6.28 (ext4.h:502) and set at super.c:2420; FC_REPLAY 0x20 is v5.10 and unknown bits are the generic form. Candidate for a split
- EXT4-STATE-017: kept: v2.6.28 ext4.h:501-502 VALID/ERROR/ORPHAN_FS, super.c ext4_commit_super/ext4_clear_journal_err/ext4_mark_recovery_complete, jbd2 needs_recovery handling
- EXT4-STATE-023: kept: v2.6.28 ext4.h:501-502 VALID/ERROR/ORPHAN_FS, super.c ext4_commit_super/ext4_clear_journal_err/ext4_mark_recovery_complete, jbd2 needs_recovery handling
- EXT4-SUPER-001: kept: v2.6.28 ext4.h struct ext4_super_block (s_flags, s_default_mount_opts, s_raid_stride, s_jnl_blocks, s_mkfs_time, s_hash_seed), ext4.h:798-806 EXT4_DEFM_*; v1.41.3 lib/ext2fs/initialize.c (s_mkfs_time:189, s_flags:426-428), misc/mke2fs.c, tune2fs.c
- EXT4-SUPER-002: kept: v2.6.28 ext4.h struct ext4_super_block (s_flags, s_default_mount_opts, s_raid_stride, s_jnl_blocks, s_mkfs_time, s_hash_seed), ext4.h:798-806 EXT4_DEFM_*; v1.41.3 lib/ext2fs/initialize.c (s_mkfs_time:189, s_flags:426-428), misc/mke2fs.c, tune2fs.c
- EXT4-SUPER-003: kept: v2.6.28 ext4.h struct ext4_super_block (s_flags, s_default_mount_opts, s_raid_stride, s_jnl_blocks, s_mkfs_time, s_hash_seed), ext4.h:798-806 EXT4_DEFM_*; v1.41.3 lib/ext2fs/initialize.c (s_mkfs_time:189, s_flags:426-428), misc/mke2fs.c, tune2fs.c
- EXT4-SUPER-004: kept: v2.6.28 ext4.h struct ext4_super_block (s_flags, s_default_mount_opts, s_raid_stride, s_jnl_blocks, s_mkfs_time, s_hash_seed), ext4.h:798-806 EXT4_DEFM_*; v1.41.3 lib/ext2fs/initialize.c (s_mkfs_time:189, s_flags:426-428), misc/mke2fs.c, tune2fs.c
- EXT4-SUPER-005: kept: v2.6.28 ext4.h struct ext4_super_block (s_flags, s_default_mount_opts, s_raid_stride, s_jnl_blocks, s_mkfs_time, s_hash_seed), ext4.h:798-806 EXT4_DEFM_*; v1.41.3 lib/ext2fs/initialize.c (s_mkfs_time:189, s_flags:426-428), misc/mke2fs.c, tune2fs.c
- EXT4-SUPER-007: kept: v2.6.28 ext4.h struct ext4_super_block (s_flags, s_default_mount_opts, s_raid_stride, s_jnl_blocks, s_mkfs_time, s_hash_seed), ext4.h:798-806 EXT4_DEFM_*; v1.41.3 lib/ext2fs/initialize.c (s_mkfs_time:189, s_flags:426-428), misc/mke2fs.c, tune2fs.c
- EXT4-SUPER-008: kept: v2.6.28 ext4.h struct ext4_super_block (s_flags, s_default_mount_opts, s_raid_stride, s_jnl_blocks, s_mkfs_time, s_hash_seed), ext4.h:798-806 EXT4_DEFM_*; v1.41.3 lib/ext2fs/initialize.c (s_mkfs_time:189, s_flags:426-428), misc/mke2fs.c, tune2fs.c
- EXT4-SUPER-009: kept: v2.6.28 ext4.h struct ext4_super_block (s_flags, s_default_mount_opts, s_raid_stride, s_jnl_blocks, s_mkfs_time, s_hash_seed), ext4.h:798-806 EXT4_DEFM_*; v1.41.3 lib/ext2fs/initialize.c (s_mkfs_time:189, s_flags:426-428), misc/mke2fs.c, tune2fs.c
- EXT4-SUPER-010: kept: v2.6.28 ext4.h struct ext4_super_block (s_flags, s_default_mount_opts, s_raid_stride, s_jnl_blocks, s_mkfs_time, s_hash_seed), ext4.h:798-806 EXT4_DEFM_*; v1.41.3 lib/ext2fs/initialize.c (s_mkfs_time:189, s_flags:426-428), misc/mke2fs.c, tune2fs.c
- EXT4-SUPER-011: kept: v2.6.28 ext4.h struct ext4_super_block (s_flags, s_default_mount_opts, s_raid_stride, s_jnl_blocks, s_mkfs_time, s_hash_seed), ext4.h:798-806 EXT4_DEFM_*; v1.41.3 lib/ext2fs/initialize.c (s_mkfs_time:189, s_flags:426-428), misc/mke2fs.c, tune2fs.c
- EXT4-SUPER-015: kept: v2.6.28 ext4.h struct ext4_super_block (s_flags, s_default_mount_opts, s_raid_stride, s_jnl_blocks, s_mkfs_time, s_hash_seed), ext4.h:798-806 EXT4_DEFM_*; v1.41.3 lib/ext2fs/initialize.c (s_mkfs_time:189, s_flags:426-428), misc/mke2fs.c, tune2fs.c
- EXT4-SUPER-016: kept: v2.6.28 ext4.h struct ext4_super_block (s_flags, s_default_mount_opts, s_raid_stride, s_jnl_blocks, s_mkfs_time, s_hash_seed), ext4.h:798-806 EXT4_DEFM_*; v1.41.3 lib/ext2fs/initialize.c (s_mkfs_time:189, s_flags:426-428), misc/mke2fs.c, tune2fs.c
- EXT4-SUPER-017: kept: v2.6.28 ext4.h struct ext4_super_block (s_flags, s_default_mount_opts, s_raid_stride, s_jnl_blocks, s_mkfs_time, s_hash_seed), ext4.h:798-806 EXT4_DEFM_*; v1.41.3 lib/ext2fs/initialize.c (s_mkfs_time:189, s_flags:426-428), misc/mke2fs.c, tune2fs.c
- EXT4-SUPER-018: kept: v2.6.28 ext4.h struct ext4_super_block (s_flags, s_default_mount_opts, s_raid_stride, s_jnl_blocks, s_mkfs_time, s_hash_seed), ext4.h:798-806 EXT4_DEFM_*; v1.41.3 lib/ext2fs/initialize.c (s_mkfs_time:189, s_flags:426-428), misc/mke2fs.c, tune2fs.c
- EXT4-SUPER-019: kept: v1.41.3 initialize.c:426-428 writes SIGNED/UNSIGNED_HASH; kernel v2.6.28 ext4.h:507-508 defines them (the kernel does not read them at the tag)
- EXT4-SUPER-020: kept: as SUPER-019
- EXT4-SUPER-021: kept: v2.6.28 ext4.h struct ext4_super_block (s_flags, s_default_mount_opts, s_raid_stride, s_jnl_blocks, s_mkfs_time, s_hash_seed), ext4.h:798-806 EXT4_DEFM_*; v1.41.3 lib/ext2fs/initialize.c (s_mkfs_time:189, s_flags:426-428), misc/mke2fs.c, tune2fs.c
- EXT4-SUPER-022: kept: v2.6.28 ext4.h struct ext4_super_block (s_flags, s_default_mount_opts, s_raid_stride, s_jnl_blocks, s_mkfs_time, s_hash_seed), ext4.h:798-806 EXT4_DEFM_*; v1.41.3 lib/ext2fs/initialize.c (s_mkfs_time:189, s_flags:426-428), misc/mke2fs.c, tune2fs.c
- EXT4-SUPER-023: kept: v2.6.28 ext4.h struct ext4_super_block (s_flags, s_default_mount_opts, s_raid_stride, s_jnl_blocks, s_mkfs_time, s_hash_seed), ext4.h:798-806 EXT4_DEFM_*; v1.41.3 lib/ext2fs/initialize.c (s_mkfs_time:189, s_flags:426-428), misc/mke2fs.c, tune2fs.c
- EXT4-SUPER-024: kept: v2.6.28 ext4.h struct ext4_super_block (s_flags, s_default_mount_opts, s_raid_stride, s_jnl_blocks, s_mkfs_time, s_hash_seed), ext4.h:798-806 EXT4_DEFM_*; v1.41.3 lib/ext2fs/initialize.c (s_mkfs_time:189, s_flags:426-428), misc/mke2fs.c, tune2fs.c
- EXT4-SUPER-025: kept: v2.6.28 ext4.h struct ext4_super_block (s_flags, s_default_mount_opts, s_raid_stride, s_jnl_blocks, s_mkfs_time, s_hash_seed), ext4.h:798-806 EXT4_DEFM_*; v1.41.3 lib/ext2fs/initialize.c (s_mkfs_time:189, s_flags:426-428), misc/mke2fs.c, tune2fs.c
- EXT4-SUPER-027: kept: v2.6.28 ext4.h struct ext4_super_block (s_flags, s_default_mount_opts, s_raid_stride, s_jnl_blocks, s_mkfs_time, s_hash_seed), ext4.h:798-806 EXT4_DEFM_*; v1.41.3 lib/ext2fs/initialize.c (s_mkfs_time:189, s_flags:426-428), misc/mke2fs.c, tune2fs.c
- EXT4-SUPER-028: kept: v2.6.28 ext4.h struct ext4_super_block (s_flags, s_default_mount_opts, s_raid_stride, s_jnl_blocks, s_mkfs_time, s_hash_seed), ext4.h:798-806 EXT4_DEFM_*; v1.41.3 lib/ext2fs/initialize.c (s_mkfs_time:189, s_flags:426-428), misc/mke2fs.c, tune2fs.c
- EXT4-SUPER-029: kept: v2.6.28 ext4.h struct ext4_super_block (s_flags, s_default_mount_opts, s_raid_stride, s_jnl_blocks, s_mkfs_time, s_hash_seed), ext4.h:798-806 EXT4_DEFM_*; v1.41.3 lib/ext2fs/initialize.c (s_mkfs_time:189, s_flags:426-428), misc/mke2fs.c, tune2fs.c
- EXT4-SUPER-030: kept as partial: v2.6.28 ext4.h:798-806 defines DEBUG, BSDGROUPS, UID16 only; nobarrier, block_validity, discard, nodelalloc (0x100-0x800) are later. Candidate for a split
- EXT4-SUPER-033: kept: v2.6.28 ext4.h struct ext4_super_block (s_flags, s_default_mount_opts, s_raid_stride, s_jnl_blocks, s_mkfs_time, s_hash_seed), ext4.h:798-806 EXT4_DEFM_*; v1.41.3 lib/ext2fs/initialize.c (s_mkfs_time:189, s_flags:426-428), misc/mke2fs.c, tune2fs.c
- EXT4-SUPER-034: kept: v2.6.28 ext4.h struct ext4_super_block (s_flags, s_default_mount_opts, s_raid_stride, s_jnl_blocks, s_mkfs_time, s_hash_seed), ext4.h:798-806 EXT4_DEFM_*; v1.41.3 lib/ext2fs/initialize.c (s_mkfs_time:189, s_flags:426-428), misc/mke2fs.c, tune2fs.c
- EXT4-SUPER-035: kept: v2.6.28 ext4.h struct ext4_super_block (s_flags, s_default_mount_opts, s_raid_stride, s_jnl_blocks, s_mkfs_time, s_hash_seed), ext4.h:798-806 EXT4_DEFM_*; v1.41.3 lib/ext2fs/initialize.c (s_mkfs_time:189, s_flags:426-428), misc/mke2fs.c, tune2fs.c
- EXT4-SUPER-036: kept: v2.6.28 ext4.h struct ext4_super_block (s_flags, s_default_mount_opts, s_raid_stride, s_jnl_blocks, s_mkfs_time, s_hash_seed), ext4.h:798-806 EXT4_DEFM_*; v1.41.3 lib/ext2fs/initialize.c (s_mkfs_time:189, s_flags:426-428), misc/mke2fs.c, tune2fs.c
- EXT4-SUPER-037: kept: v2.6.28 ext4.h struct ext4_super_block (s_flags, s_default_mount_opts, s_raid_stride, s_jnl_blocks, s_mkfs_time, s_hash_seed), ext4.h:798-806 EXT4_DEFM_*; v1.41.3 lib/ext2fs/initialize.c (s_mkfs_time:189, s_flags:426-428), misc/mke2fs.c, tune2fs.c
- EXT4-SUPER-038: kept: v2.6.28 ext4.h struct ext4_super_block (s_flags, s_default_mount_opts, s_raid_stride, s_jnl_blocks, s_mkfs_time, s_hash_seed), ext4.h:798-806 EXT4_DEFM_*; v1.41.3 lib/ext2fs/initialize.c (s_mkfs_time:189, s_flags:426-428), misc/mke2fs.c, tune2fs.c
- EXT4-SUPER-039: kept: v2.6.28 ext4.h struct ext4_super_block (s_flags, s_default_mount_opts, s_raid_stride, s_jnl_blocks, s_mkfs_time, s_hash_seed), ext4.h:798-806 EXT4_DEFM_*; v1.41.3 lib/ext2fs/initialize.c (s_mkfs_time:189, s_flags:426-428), misc/mke2fs.c, tune2fs.c
- EXT4-SUPER-040: kept: v2.6.28 ext4.h struct ext4_super_block (s_flags, s_default_mount_opts, s_raid_stride, s_jnl_blocks, s_mkfs_time, s_hash_seed), ext4.h:798-806 EXT4_DEFM_*; v1.41.3 lib/ext2fs/initialize.c (s_mkfs_time:189, s_flags:426-428), misc/mke2fs.c, tune2fs.c
- EXT4-SUPER-041: kept: v2.6.28 ext4.h struct ext4_super_block (s_flags, s_default_mount_opts, s_raid_stride, s_jnl_blocks, s_mkfs_time, s_hash_seed), ext4.h:798-806 EXT4_DEFM_*; v1.41.3 lib/ext2fs/initialize.c (s_mkfs_time:189, s_flags:426-428), misc/mke2fs.c, tune2fs.c
- EXT4-SUPER-042: kept: v2.6.28 ext4.h struct ext4_super_block (s_flags, s_default_mount_opts, s_raid_stride, s_jnl_blocks, s_mkfs_time, s_hash_seed), ext4.h:798-806 EXT4_DEFM_*; v1.41.3 lib/ext2fs/initialize.c (s_mkfs_time:189, s_flags:426-428), misc/mke2fs.c, tune2fs.c
- EXT4-SUPER-043: kept: v2.6.28 ext4.h struct ext4_super_block (s_flags, s_default_mount_opts, s_raid_stride, s_jnl_blocks, s_mkfs_time, s_hash_seed), ext4.h:798-806 EXT4_DEFM_*; v1.41.3 lib/ext2fs/initialize.c (s_mkfs_time:189, s_flags:426-428), misc/mke2fs.c, tune2fs.c
- EXT4-SUPER-044: kept: v1.41.3 initialize.c:189 sets s_mkfs_time; the error-time mention is incidental (those fields read 0)
- EXT4-SUPER-053: CHANGED to v2.6.36
- EXT4-SUPER-054: kept: existing v2.6.28 citation (ext4_statfs computes the overhead; the field bytes are padding)
- EXT4-SUPER-059: kept: v2.6.28 ext4.h:650-653 s_*_hi fields; the 64bit-off form is the only one creatable at the tag
- EXT4-SUPER-062: CHANGED to e2fsprogs v1.42
- EXT4-SUPER-063: kept: v2.6.28 ext4.h struct ext4_super_block (s_flags, s_default_mount_opts, s_raid_stride, s_jnl_blocks, s_mkfs_time, s_hash_seed), ext4.h:798-806 EXT4_DEFM_*; v1.41.3 lib/ext2fs/initialize.c (s_mkfs_time:189, s_flags:426-428), misc/mke2fs.c, tune2fs.c
- EXT4-SUPER-064: kept: v2.6.28 ext4.h struct ext4_super_block (s_flags, s_default_mount_opts, s_raid_stride, s_jnl_blocks, s_mkfs_time, s_hash_seed), ext4.h:798-806 EXT4_DEFM_*; v1.41.3 lib/ext2fs/initialize.c (s_mkfs_time:189, s_flags:426-428), misc/mke2fs.c, tune2fs.c
- EXT4-SUPER-066: kept: v2.6.28 ext4.h struct ext4_super_block (s_flags, s_default_mount_opts, s_raid_stride, s_jnl_blocks, s_mkfs_time, s_hash_seed), ext4.h:798-806 EXT4_DEFM_*; v1.41.3 lib/ext2fs/initialize.c (s_mkfs_time:189, s_flags:426-428), misc/mke2fs.c, tune2fs.c
- EXT4-SUPER-067: kept: v2.6.28 ext4.h struct ext4_super_block (s_flags, s_default_mount_opts, s_raid_stride, s_jnl_blocks, s_mkfs_time, s_hash_seed), ext4.h:798-806 EXT4_DEFM_*; v1.41.3 lib/ext2fs/initialize.c (s_mkfs_time:189, s_flags:426-428), misc/mke2fs.c, tune2fs.c
- EXT4-SUPER-068: kept: v2.6.28 ext4.h struct ext4_super_block (s_flags, s_default_mount_opts, s_raid_stride, s_jnl_blocks, s_mkfs_time, s_hash_seed), ext4.h:798-806 EXT4_DEFM_*; v1.41.3 lib/ext2fs/initialize.c (s_mkfs_time:189, s_flags:426-428), misc/mke2fs.c, tune2fs.c
- EXT4-SUPER-069: kept: v2.6.28 ext4.h struct ext4_super_block (s_flags, s_default_mount_opts, s_raid_stride, s_jnl_blocks, s_mkfs_time, s_hash_seed), ext4.h:798-806 EXT4_DEFM_*; v1.41.3 lib/ext2fs/initialize.c (s_mkfs_time:189, s_flags:426-428), misc/mke2fs.c, tune2fs.c
- EXT4-SUPER-070: kept: v2.6.28 ext4.h struct ext4_super_block (s_flags, s_default_mount_opts, s_raid_stride, s_jnl_blocks, s_mkfs_time, s_hash_seed), ext4.h:798-806 EXT4_DEFM_*; v1.41.3 lib/ext2fs/initialize.c (s_mkfs_time:189, s_flags:426-428), misc/mke2fs.c, tune2fs.c
- EXT4-SUPER-071: kept: v2.6.28 ext4.h struct ext4_super_block (s_flags, s_default_mount_opts, s_raid_stride, s_jnl_blocks, s_mkfs_time, s_hash_seed), ext4.h:798-806 EXT4_DEFM_*; v1.41.3 lib/ext2fs/initialize.c (s_mkfs_time:189, s_flags:426-428), misc/mke2fs.c, tune2fs.c
- EXT4-SUPER-072: kept: v2.6.28 ext4.h struct ext4_super_block (s_flags, s_default_mount_opts, s_raid_stride, s_jnl_blocks, s_mkfs_time, s_hash_seed), ext4.h:798-806 EXT4_DEFM_*; v1.41.3 lib/ext2fs/initialize.c (s_mkfs_time:189, s_flags:426-428), misc/mke2fs.c, tune2fs.c
- EXT4-SUPER-073: kept: v2.6.28 ext4.h struct ext4_super_block (s_flags, s_default_mount_opts, s_raid_stride, s_jnl_blocks, s_mkfs_time, s_hash_seed), ext4.h:798-806 EXT4_DEFM_*; v1.41.3 lib/ext2fs/initialize.c (s_mkfs_time:189, s_flags:426-428), misc/mke2fs.c, tune2fs.c
- EXT4-SUPER-074: kept: v2.6.28 ext4.h struct ext4_super_block (s_flags, s_default_mount_opts, s_raid_stride, s_jnl_blocks, s_mkfs_time, s_hash_seed), ext4.h:798-806 EXT4_DEFM_*; v1.41.3 lib/ext2fs/initialize.c (s_mkfs_time:189, s_flags:426-428), misc/mke2fs.c, tune2fs.c
- EXT4-SUPER-075: kept: v2.6.28 ext4.h struct ext4_super_block (s_flags, s_default_mount_opts, s_raid_stride, s_jnl_blocks, s_mkfs_time, s_hash_seed), ext4.h:798-806 EXT4_DEFM_*; v1.41.3 lib/ext2fs/initialize.c (s_mkfs_time:189, s_flags:426-428), misc/mke2fs.c, tune2fs.c
- EXT4-SUPER-076: kept as partial: compression bitmap and prealloc fields exist at v2.6.28/v1.41.3; s_snapshot_* and s_lpf_ino are later. Candidate for a split
- EXT4-SUPER-078: kept: e2fsprogs 1.39 per written_by; sb count field is 32-bit at v2.6.28
- EXT4-SUPER-079: kept: v2.6.28 ext4.h struct ext4_super_block (s_flags, s_default_mount_opts, s_raid_stride, s_jnl_blocks, s_mkfs_time, s_hash_seed), ext4.h:798-806 EXT4_DEFM_*; v1.41.3 lib/ext2fs/initialize.c (s_mkfs_time:189, s_flags:426-428), misc/mke2fs.c, tune2fs.c
- EXT4-SYMLINK-001: kept: v2.6.28 fs/ext4/symlink.c, namei.c ext4_symlink, inode.c ext4_fast_symlink handling
- EXT4-SYMLINK-002: kept: v2.6.28 fs/ext4/symlink.c, namei.c ext4_symlink, inode.c ext4_fast_symlink handling
- EXT4-SYMLINK-003: kept: v2.6.28 fs/ext4/symlink.c, namei.c ext4_symlink, inode.c ext4_fast_symlink handling
- EXT4-SYMLINK-004: kept: v2.6.28 fs/ext4/symlink.c, namei.c ext4_symlink, inode.c ext4_fast_symlink handling
- EXT4-SYMLINK-005: kept: v2.6.28 fs/ext4/symlink.c, namei.c ext4_symlink, inode.c ext4_fast_symlink handling
- EXT4-SYMLINK-014: kept: v2.6.28 fs/ext4/symlink.c, namei.c ext4_symlink, inode.c ext4_fast_symlink handling
- EXT4-SYMLINK-015: kept: v2.6.28 fs/ext4/symlink.c, namei.c ext4_symlink, inode.c ext4_fast_symlink handling
- EXT4-TIME-001: kept: v2.6.28 ext4.h:340-397,420-470 extra time fields and EXT4_EPOCH_BITS 2, ext4_encode_extra_time, ialloc.c:804 i_crtime set at creation
- EXT4-TIME-002: kept: v2.6.28 ext4.h:340-397,420-470 extra time fields and EXT4_EPOCH_BITS 2, ext4_encode_extra_time, ialloc.c:804 i_crtime set at creation
- EXT4-TIME-004: kept: v2.6.28 ext4.h:340-397,420-470 extra time fields and EXT4_EPOCH_BITS 2, ext4_encode_extra_time, ialloc.c:804 i_crtime set at creation
- EXT4-TIME-005: kept: v2.6.28 ext4.h:340-397,420-470 extra time fields and EXT4_EPOCH_BITS 2, ext4_encode_extra_time, ialloc.c:804 i_crtime set at creation
- EXT4-TIME-006: kept: v2.6.28 ext4.h:340-397,420-470 extra time fields and EXT4_EPOCH_BITS 2, ext4_encode_extra_time, ialloc.c:804 i_crtime set at creation
- EXT4-TIME-007: kept: v2.6.28 ext4.h:340-397,420-470 extra time fields and EXT4_EPOCH_BITS 2, ext4_encode_extra_time, ialloc.c:804 i_crtime set at creation
- EXT4-TIME-008: kept: v2.6.28 ext4.h:340-397,420-470 extra time fields and EXT4_EPOCH_BITS 2, ext4_encode_extra_time, ialloc.c:804 i_crtime set at creation
- EXT4-TIME-009: kept: v2.6.28 ext4.h:340-397,420-470 extra time fields and EXT4_EPOCH_BITS 2, ext4_encode_extra_time, ialloc.c:804 i_crtime set at creation
- EXT4-TIME-010: kept: v2.6.28 ext4.h:340-397,420-470 extra time fields and EXT4_EPOCH_BITS 2, ext4_encode_extra_time, ialloc.c:804 i_crtime set at creation
- EXT4-TIME-011: kept: v2.6.28 ext4.h:340-397,420-470 extra time fields and EXT4_EPOCH_BITS 2, ext4_encode_extra_time, ialloc.c:804 i_crtime set at creation
- EXT4-TIME-013: kept: v2.6.28 ext4.h:340-397,420-470 extra time fields and EXT4_EPOCH_BITS 2, ext4_encode_extra_time, ialloc.c:804 i_crtime set at creation
- EXT4-TIME-014: kept: v2.6.28 ext4.h:340-397,420-470 extra time fields and EXT4_EPOCH_BITS 2, ext4_encode_extra_time, ialloc.c:804 i_crtime set at creation
- EXT4-TIME-015: kept: v2.6.28 ext4.h:340-397,420-470 extra time fields and EXT4_EPOCH_BITS 2, ext4_encode_extra_time, ialloc.c:804 i_crtime set at creation
- EXT4-TIME-016: kept: the 4-byte extra area is i_extra_isize + i_pad1 at v2.6.28 (ext4.h:389); the i_checksum_hi name is later, the bytes and rule are the same
- EXT4-TIME-017: kept: v2.6.28 ext4.h:340-397,420-470 extra time fields and EXT4_EPOCH_BITS 2, ext4_encode_extra_time, ialloc.c:804 i_crtime set at creation
- EXT4-TIME-018: kept: v2.6.28 ext4.h:340-397,420-470 extra time fields and EXT4_EPOCH_BITS 2, ext4_encode_extra_time, ialloc.c:804 i_crtime set at creation
- EXT4-TIME-019: kept: v2.6.28 ext4.h:340-397,420-470 extra time fields and EXT4_EPOCH_BITS 2, ext4_encode_extra_time, ialloc.c:804 i_crtime set at creation
- EXT4-TIME-020: kept: v2.6.28 ext4.h:389-396 up to i_version_hi
- EXT4-TIME-021: kept: v2.6.28 ext4.h:340-397,420-470 extra time fields and EXT4_EPOCH_BITS 2, ext4_encode_extra_time, ialloc.c:804 i_crtime set at creation
- EXT4-TIME-023: kept: v2.6.28 ext4.h:340-397,420-470 extra time fields and EXT4_EPOCH_BITS 2, ext4_encode_extra_time, ialloc.c:804 i_crtime set at creation
- EXT4-TIME-024: kept: v2.6.28 ext4.h:340-397,420-470 extra time fields and EXT4_EPOCH_BITS 2, ext4_encode_extra_time, ialloc.c:804 i_crtime set at creation
- EXT4-TIME-025: kept: v2.6.28 ext4.h:340-397,420-470 extra time fields and EXT4_EPOCH_BITS 2, ext4_encode_extra_time, ialloc.c:804 i_crtime set at creation
- EXT4-TIME-029: CHANGED to v4.19
- EXT4-TIME-030: kept: v2.6.28 ext4.h:340-397,420-470 extra time fields and EXT4_EPOCH_BITS 2, ext4_encode_extra_time, ialloc.c:804 i_crtime set at creation
- EXT4-XATTR-001: kept: v2.6.28 xattr.c ext4_xattr_block_set/ext4_xattr_ibody_set/ext4_xattr_rehash/ext4_xattr_hash_entry, xattr.h EXT4_XATTR_REFCOUNT_MAX (used xattr.c:1490), mb_cache; v1.41.3 lib/ext2fs/ext_attr.c
- EXT4-XATTR-002: kept: v2.6.28 xattr.c ext4_xattr_block_set/ext4_xattr_ibody_set/ext4_xattr_rehash/ext4_xattr_hash_entry, xattr.h EXT4_XATTR_REFCOUNT_MAX (used xattr.c:1490), mb_cache; v1.41.3 lib/ext2fs/ext_attr.c
- EXT4-XATTR-003: kept: v2.6.28 xattr.c ext4_xattr_block_set/ext4_xattr_ibody_set/ext4_xattr_rehash/ext4_xattr_hash_entry, xattr.h EXT4_XATTR_REFCOUNT_MAX (used xattr.c:1490), mb_cache; v1.41.3 lib/ext2fs/ext_attr.c
- EXT4-XATTR-004: kept: v2.6.28 xattr.c ext4_xattr_block_set/ext4_xattr_ibody_set/ext4_xattr_rehash/ext4_xattr_hash_entry, xattr.h EXT4_XATTR_REFCOUNT_MAX (used xattr.c:1490), mb_cache; v1.41.3 lib/ext2fs/ext_attr.c
- EXT4-XATTR-005: kept: v2.6.28 xattr.c ext4_xattr_block_set/ext4_xattr_ibody_set/ext4_xattr_rehash/ext4_xattr_hash_entry, xattr.h EXT4_XATTR_REFCOUNT_MAX (used xattr.c:1490), mb_cache; v1.41.3 lib/ext2fs/ext_attr.c
- EXT4-XATTR-006: kept: v2.6.28 xattr.c ext4_xattr_block_set/ext4_xattr_ibody_set/ext4_xattr_rehash/ext4_xattr_hash_entry, xattr.h EXT4_XATTR_REFCOUNT_MAX (used xattr.c:1490), mb_cache; v1.41.3 lib/ext2fs/ext_attr.c
- EXT4-XATTR-007: kept: v2.6.28 xattr.c ext4_xattr_block_set/ext4_xattr_ibody_set/ext4_xattr_rehash/ext4_xattr_hash_entry, xattr.h EXT4_XATTR_REFCOUNT_MAX (used xattr.c:1490), mb_cache; v1.41.3 lib/ext2fs/ext_attr.c
- EXT4-XATTR-008: kept: v2.6.28 xattr.c ext4_xattr_block_set/ext4_xattr_ibody_set/ext4_xattr_rehash/ext4_xattr_hash_entry, xattr.h EXT4_XATTR_REFCOUNT_MAX (used xattr.c:1490), mb_cache; v1.41.3 lib/ext2fs/ext_attr.c
- EXT4-XATTR-009: kept: v2.6.28 xattr.c ext4_xattr_block_set/ext4_xattr_ibody_set/ext4_xattr_rehash/ext4_xattr_hash_entry, xattr.h EXT4_XATTR_REFCOUNT_MAX (used xattr.c:1490), mb_cache; v1.41.3 lib/ext2fs/ext_attr.c
- EXT4-XATTR-010: kept: v2.6.28 xattr.c ext4_xattr_block_set/ext4_xattr_ibody_set/ext4_xattr_rehash/ext4_xattr_hash_entry, xattr.h EXT4_XATTR_REFCOUNT_MAX (used xattr.c:1490), mb_cache; v1.41.3 lib/ext2fs/ext_attr.c
- EXT4-XATTR-011: kept: v2.6.28 xattr.c ext4_xattr_block_set/ext4_xattr_ibody_set/ext4_xattr_rehash/ext4_xattr_hash_entry, xattr.h EXT4_XATTR_REFCOUNT_MAX (used xattr.c:1490), mb_cache; v1.41.3 lib/ext2fs/ext_attr.c
- EXT4-XATTR-012: kept: v2.6.28 xattr.c ext4_xattr_block_set/ext4_xattr_ibody_set/ext4_xattr_rehash/ext4_xattr_hash_entry, xattr.h EXT4_XATTR_REFCOUNT_MAX (used xattr.c:1490), mb_cache; v1.41.3 lib/ext2fs/ext_attr.c
- EXT4-XATTR-014: kept: v2.6.28 xattr.h indexes (EXT4_XATTR_INDEX_LUSTRE 5 since v2.6.19-rc2, 617ba13b31fb); index 8 richacl is v3.10, indexes 11-255 have no handler at any tag
- EXT4-XATTR-017: kept: v2.6.28 xattr.c ext4_xattr_block_set/ext4_xattr_ibody_set/ext4_xattr_rehash/ext4_xattr_hash_entry, xattr.h EXT4_XATTR_REFCOUNT_MAX (used xattr.c:1490), mb_cache; v1.41.3 lib/ext2fs/ext_attr.c
- EXT4-XATTR-018: kept: v2.6.28 xattr.c ext4_xattr_block_set/ext4_xattr_ibody_set/ext4_xattr_rehash/ext4_xattr_hash_entry, xattr.h EXT4_XATTR_REFCOUNT_MAX (used xattr.c:1490), mb_cache; v1.41.3 lib/ext2fs/ext_attr.c
- EXT4-XATTR-019: kept: v2.6.28 xattr.c ext4_xattr_ibody_set; ea_inode only named as the excluded option
- EXT4-XATTR-020: kept: v2.6.28 xattr.c ext4_xattr_block_set/ext4_xattr_ibody_set/ext4_xattr_rehash/ext4_xattr_hash_entry, xattr.h EXT4_XATTR_REFCOUNT_MAX (used xattr.c:1490), mb_cache; v1.41.3 lib/ext2fs/ext_attr.c
- EXT4-XATTR-022: kept: v2.6.28 xattr.c ext4_xattr_block_set/ext4_xattr_ibody_set/ext4_xattr_rehash/ext4_xattr_hash_entry, xattr.h EXT4_XATTR_REFCOUNT_MAX (used xattr.c:1490), mb_cache; v1.41.3 lib/ext2fs/ext_attr.c
- EXT4-XATTR-023: CHANGED to e2fsprogs v1.42
- EXT4-XATTR-025: kept: v2.6.28 fs/xattr.c:54-64 xattr_permission; root_selinux option is trigger-only
- EXT4-XATTR-029: kept: v2.6.28 xattr.c ext4_xattr_block_set/ext4_xattr_ibody_set/ext4_xattr_rehash/ext4_xattr_hash_entry, xattr.h EXT4_XATTR_REFCOUNT_MAX (used xattr.c:1490), mb_cache; v1.41.3 lib/ext2fs/ext_attr.c
- EXT4-XATTR-031: kept: v2.6.28 xattr.c ext4_xattr_block_set/ext4_xattr_ibody_set/ext4_xattr_rehash/ext4_xattr_hash_entry, xattr.h EXT4_XATTR_REFCOUNT_MAX (used xattr.c:1490), mb_cache; v1.41.3 lib/ext2fs/ext_attr.c
- EXT4-XATTR-032: kept: v2.6.28 xattr.c ext4_xattr_block_set/ext4_xattr_ibody_set/ext4_xattr_rehash/ext4_xattr_hash_entry, xattr.h EXT4_XATTR_REFCOUNT_MAX (used xattr.c:1490), mb_cache; v1.41.3 lib/ext2fs/ext_attr.c
- NEW-INTERACT-GROUPS-003: kept: existing evidence 0bf7e8379ce7 first contained in v2.6.26-rc6; e2fsprogs 9ba40002 in v1.41-WIP-0427
- NEW-INTERACT-GROUPS-004: kept: e2fsprogs 9ba40002 first contained in v1.41-WIP-0427
- NEW-INTERACT-IBLOCK-001: kept: existing source citations at v2.6.28/v1.41.3 on the record
- NEW-INTERACT-IEXTRA-001: kept: existing source citations at v2.6.28/v1.41.3 on the record
- NEW-INTERACT-XBLOCK-007: kept: existing source citations at v2.6.28/v1.41.3 on the record
- NEW-V1413-001: kept: existing source citations at v2.6.28/v1.41.3 on the record
- NEW-Vv2.6.28-001: kept: existing v2.6.28 evidence (hash.c, ext4.h:507-508)
- NEW-Vv2.6.28-002: kept: past form before v2.6.36 (STATE-005 uses v2.6.36 for the new form)
- NEW-Vv2.6.28-003: DROPPED (see above)
- NEW-V316-001: kept: existing source citations at v2.6.28/v1.41.3 on the record
