# Patch merge log

# Run 1

- cases: 757 -> 784; records changed or added: 452
- patch files pending: CRYPT.patch.jsonl, DIR.patch.jsonl, EXTENTS.patch.jsonl, FASTCOMMIT.patch.jsonl, GROUPS.patch.jsonl, HTREE.patch.jsonl, INLINE.patch.jsonl, INODE.patch.jsonl, JOURNAL.patch.jsonl, MERGE.patch.jsonl, ORPHAN.patch.jsonl, QUOTA.patch.jsonl, STATE.patch.jsonl, SUPER.patch.jsonl, VERITY.patch.jsonl, XATTR.patch.jsonl, SINCE.patch.jsonl
- new ids: 27; retired now: 36; conflicts decided: 2
- ledger rows: 207 -> 221; ledger ops applied: 115
- invariant leads: 54

## Ops applied per area

Counts are ops read; the figure in brackets is how many changed the record.

| Area | set (changed) | append (changed) | new | retire |
|---|---|---|---|---|
| CRYPT | 12 (12) | 0 (0) | 1 | 5 |
| DIR | 43 (43) | 8 (8) | 4 | 4 |
| EXTENTS | 29 (29) | 11 (11) | 4 | 0 |
| FASTCOMMIT | 27 (27) | 5 (5) | 3 | 0 |
| GROUPS | 38 (38) | 19 (19) | 2 | 1 |
| HTREE | 32 (31) | 11 (11) | 1 | 6 |
| INLINE | 10 (10) | 4 (4) | 1 | 1 |
| INODE | 48 (48) | 13 (13) | 2 | 1 |
| JOURNAL | 24 (24) | 12 (12) | 1 | 2 |
| MERGE | 7 (7) | 0 (0) | 0 | 0 |
| ORPHAN | 22 (22) | 5 (5) | 1 | 2 |
| QUOTA | 9 (9) | 6 (6) | 0 | 1 |
| SINCE | 183 (181) | 180 (179) | 0 | 0 |
| STATE | 25 (25) | 8 (8) | 1 | 1 |
| SUPER | 54 (54) | 12 (12) | 1 | 8 |
| VERITY | 23 (23) | 13 (12) | 2 | 2 |
| XATTR | 32 (31) | 17 (17) | 3 | 2 |

## New cases

- NEW-CRYPT-001 -> EXT4-CRYPT-040 (CRYPT): v2 master_key_identifier of a hardware-wrapped key: HKDF-Expand with context byte 8 and empty info
- NEW-DIR-001 -> EXT4-NAMES-015 (DIR): Names with bytes >= 0x80 in an indexed directory: the htree hash depends on the signed or unsigned hash flag
- NEW-DIR-002 -> EXT4-DIR-023 (DIR): Deleted entry merged into the previous entry's rec_len, old header and name left in the gap (kernels up to v5.
- NEW-DIR-003 -> EXT4-DIR-024 (DIR): Deleted first entry of a block keeps its name_len, file_type and name (kernels up to v5.12)
- NEW-DIR-004 -> EXT4-DIR-025 (DIR): Directory block written by e2fsck -D ending in a separate empty entry (inode 0) filling the rest of the block 
- NEW-EAINODE-001 -> EXT4-EAINODE-012 (XATTR): value one 4-byte unit above EXT4_XATTR_MIN_LARGE_EA_SIZE moves to an EA inode
- NEW-EXTENTS-001 -> EXT4-EXTENTS-033 (EXTENTS): Depth 0 with the root full: 4 extents, eh_entries == eh_max
- NEW-EXTENTS-002 -> EXT4-EXTENTS-034 (EXTENTS): Depth 5: the deepest tree (EXT4_MAX_EXTENT_DEPTH)
- NEW-EXTENTS-003 -> EXT4-EXTENTS-035 (EXTENTS): Extent starting mid-cluster on bigalloc: physical offset within the cluster equals the logical offset
- NEW-EXTENTS-004 -> EXT4-EXTENTS-036 (EXTENTS): Two extents of one file inside one physical cluster on bigalloc
- NEW-FASTCOMMIT-001 -> EXT4-FASTCOMMIT-026 (FASTCOMMIT): EXT4_FC_TAG_INODE of an inline-data inode: whole s_inode_size inode including i_block and the in-inode xattr a
- NEW-FASTCOMMIT-002 -> EXT4-FASTCOMMIT-027 (FASTCOMMIT): Past form: fast commit blocks filled with the pre-v6.2 rule (tags start at least 10 bytes and end at least 1 b
- NEW-FASTCOMMIT-003 -> EXT4-FASTCOMMIT-028 (FASTCOMMIT): Dentry tag (CREAT/LINK/UNLINK) with a 255-byte name, the maximum
- NEW-GROUPS-001 -> EXT4-GROUPS-037 (GROUPS): flex_bg last flex group with metadata spaced as for a full flex group (before e2fsprogs 1.42.12)
- NEW-GROUPS-002 -> EXT4-GROUPS-038 (GROUPS): bigalloc with a cluster equal to the block size (cluster ratio 1)
- NEW-HTREE-001 -> EXT4-HTREE-033 (HTREE): One-block directory with INDEX_FL set (left by e2fsck before 1.30)
- NEW-INLINE-001 -> EXT4-INLINE-035 (INLINE): Past form: 60-byte inline symlink with INLINE_DATA_FL but no system.data xattr (e2fsprogs before v1.44.0)
- NEW-INODE-001 -> EXT4-OWNER-012 (INODE): Root directory owned by the uid and gid of the user who ran mke2fs (past default)
- NEW-INODE-002 -> EXT4-TIME-030 (INODE): Large inode: i_extra_isize=12 (ctime and mtime extended; atime and crtime seconds-only)
- NEW-JOURNAL-001 -> EXT4-JOURNAL-054 (JOURNAL): Largest journal mke2fs creates (JBD2_MAX_JOURNAL_BLOCKS, 10,240,000 blocks)
- NEW-ORPHAN-001 -> EXT4-ORPHAN-021 (ORPHAN): Orphan file default size 32 to 512 blocks, no mke2fs size cap (e2fsprogs 1.47.0 to 1.47.3)
- NEW-STATE-001 -> EXT4-STATE-025 (STATE): Error record written before the error code field existed (s_first_error_errcode and s_last_error_errcode are 0
- NEW-SUPER-001 -> EXT4-SUPER-079 (SUPER): Backup superblock written before e2fsprogs 1.12: s_block_group_nr is 0 in every copy
- NEW-VERITY-001 -> EXT4-VERITY-019 (VERITY): Merkle tree with three levels (more than 16384 data blocks for SHA-256 and 4K tree blocks)
- NEW-VERITY-002 -> EXT4-VERITY-020 (VERITY): Verity descriptor of the maximum size (256-byte descriptor plus a 16128-byte signature = 16384 bytes)
- NEW-XATTR-001 -> EXT4-XATTR-031 (XATTR): first value size that no longer fits the inode body and is stored in an xattr block
- NEW-XATTR-002 -> EXT4-XATTR-032 (XATTR): identical xattr set after the shared block reached 1024 references is stored in a fresh block with h_refcount 

## Retirements

- EXT4-CRYPT-003 (CRYPT): failure case: see invariants
- EXT4-CRYPT-028 (CRYPT): failure case: see invariants
- EXT4-CRYPT-029 (CRYPT): failure case: see invariants
- EXT4-CRYPT-030 (CRYPT): failure case: see invariants
- EXT4-CRYPT-031 (CRYPT): failure case: see invariants
- EXT4-DIR-012 (DIR): failure case: see invariants
- EXT4-DIR-013 (DIR): failure case: see invariants
- EXT4-DIR-020 (DIR): failure case: see invariants
- EXT4-SYMLINK-011 (DIR): failure case: see invariants
- EXT4-BITMAPS-012 (GROUPS): no path in Linux v7.3 ext4 or e2fsprogs v1.47.4 reads or writes native-numbered bitmaps: the kernel uses ext4_set_bit = __set_bit_le (fs/ext4/ext4.h), lib/ext2fs/bitops.c implements only bit n = (1 <<
- EXT4-CASEFOLD-009 (HTREE): failure case: see invariants
- EXT4-CASEFOLD-010 (HTREE): failure case: see invariants
- EXT4-CASEFOLD-013 (HTREE): failure case: see invariants
- EXT4-CASEFOLD-014 (HTREE): failure case: see invariants
- EXT4-HTREE-025 (HTREE): failure case: see invariants
- EXT4-HTREE-029 (HTREE): failure case: see invariants
- EXT4-INLINE-034 (INLINE): failure case: see invariants
- EXT4-SPECIALINO-026 (INODE): failure case: see invariants
- EXT4-JOURNAL-051 (JOURNAL): failure case: see invariants
- EXT4-JOURNAL-048 (JOURNAL): failure case: see invariants
- EXT4-ORPHAN-007 (ORPHAN): failure case: see invariants
- EXT4-ORPHAN-020 (ORPHAN): failure case: see invariants
- EXT4-QUOTA-018 (QUOTA): failure case: see invariants (EXT4-INV-QUOTA-016); the driver never writes quota usage that differs from inode ownership, e2fsck recomputes it
- EXT4-STATE-024 (STATE): failure case: see invariants
- EXT4-MMP-009 (SUPER): failure case: see invariants
- EXT4-MMP-010 (SUPER): failure case: see invariants
- EXT4-MMP-012 (SUPER): failure case: see invariants
- EXT4-SUPER-006 (SUPER): failure case: see invariants
- EXT4-SUPER-026 (SUPER): failure case: see invariants
- EXT4-SUPER-032 (SUPER): failure case: see invariants
- EXT4-SUPER-058 (SUPER): failure case: see invariants
- EXT4-SUPER-077 (SUPER): not covered: neither Linux v7.3 nor e2fsprogs v1.47.4 reads or writes this form (see catalog/ext4/not-covered.md); e2fsprogs v1.47.4 swaps only in memory on a big-endian host (WORDS_BIGENDIAN in openf
- EXT4-VERITY-016 (VERITY): failure case: see invariants
- EXT4-VERITY-018 (VERITY): failure case: see invariants
- EXT4-XATTR-027 (XATTR): failure case: see invariants. Documentation says attributes can share a value, but neither the kernel nor e2fsprogs writes it, the kernel check_xattrs checks only value-versus-names overlap and bounds
- EXT4-XATTR-028 (XATTR): failure case: see invariants (EXT4-INV-XATTR-001). The Linux kernel rejects an xattr block whose h_magic is not EXT4_XATTR_MAGIC; no pinned writer produces 0xEA010000

## since normalised

- EXT4-CASEFOLD-003: 'v6.15-rc1' -> 'v6.15' (respelled)
- EXT4-CRYPT-033: 'v5.0-rc1 (fscrypt_generate_iv introduced by commit 8094c3ceb21a; git describe --contains)' -> 'v5.0' (respelled)
- EXT4-CRYPT-033: free text moved into a source entry
- EXT4-CRYPT-040: "v6.16-rc1 (commit c07d3aede2b2 'fscrypt: add support for hardware-wrapped keys'; git describe --contains)" -> 'v6.16' (respelled)
- EXT4-CRYPT-040: free text moved into a source entry
- EXT4-DIR-007: 'v5.13-rc1' -> 'v5.13' (respelled)
- EXT4-DIR-008: 'v5.13-rc1' -> 'v5.13' (respelled)
- EXT4-EXTENTS-035: 'e2fsprogs 1.42' -> 'e2fsprogs v1.42' (respelled)
- EXT4-EXTENTS-036: 'e2fsprogs 1.42' -> 'e2fsprogs v1.42' (respelled)
- EXT4-GROUPS-005: 'e2fsprogs 1.42.10' -> 'e2fsprogs v1.42.10' (respelled)
- EXT4-GROUPS-006: 'e2fsprogs 1.42.10' -> 'e2fsprogs v1.42.10' (respelled)
- EXT4-GROUPS-007: 'e2fsprogs 1.42.10' -> 'e2fsprogs v1.42.10' (respelled)
- EXT4-GROUPS-018: 'e2fsprogs 1.42.12' -> 'e2fsprogs v1.42.12' (respelled)
- EXT4-GROUPS-037: 'e2fsprogs 1.41.10' -> 'e2fsprogs v1.41.10' (respelled)
- EXT4-GROUPS-038: 'e2fsprogs 1.42' -> 'e2fsprogs v1.42' (respelled)
- EXT4-HTREE-020: 'v3.5-rc1' -> 'v3.5' (respelled)
- EXT4-JOURNAL-051: 'v1.46.6' -> 'e2fsprogs v1.46.6' (respelled)
- EXT4-JOURNAL-054: 'e2fsprogs v1.40' -> '<= v2.6.28' (clamped to the cut-off)
- EXT4-NAMES-015: 'v2.6.29-rc1' -> 'v2.6.29' (respelled)
- EXT4-ORPHAN-010: "e2fsprogs 1.47.4 (default sizing and size cap: commit 6f03c698 'libext2fs: fix orphan file size > kernel limit with large blocksize', first contained in v1.47.4, git tag --contains); the orphan file itself and -E orphan_file_size date from e2fsprogs 1.47.0" -> 'e2fsprogs v1.47.4' (respelled)
- EXT4-ORPHAN-010: free text moved into a source entry
- EXT4-ORPHAN-021: "e2fsprogs 1.47.0 (commit 1d551c68 'libext2fs: Support for orphan file feature', first contained in v1.47.0, git tag --contains)" -> 'e2fsprogs v1.47.0' (respelled)
- EXT4-ORPHAN-021: free text moved into a source entry
- EXT4-STATE-025: 'v2.6.36-rc1' -> 'v2.6.36' (respelled)
- EXT4-VERITY-019: "Linux v5.4-rc1 (671e67b47e9f 'fs-verity: add Kconfig and the helper functions for hashing', first commit containing FS_VERITY_MAX_LEVELS; git describe --contains: v5.4-rc1~125^2~12)" -> 'v5.4' (respelled)
- EXT4-VERITY-019: free text moved into a source entry
- EXT4-VERITY-020: "Linux v5.4-rc1 (432434c9f8e1 'fs-verity: support builtin file signatures', first commit containing FS_VERITY_MAX_SIGNATURE_SIZE; git describe --contains: v5.4-rc1~125^2~4)" -> 'v5.4' (respelled)
- EXT4-VERITY-020: free text moved into a source entry

## since text naming several releases (first one taken; review)

- EXT4-ORPHAN-010: "e2fsprogs 1.47.4 (default sizing and size cap: commit 6f03c698 'libext2fs: fix orphan file size > kernel limit with large blocksize', first contained in v1.47.4, git tag --contains); the orphan file i"
- EXT4-ORPHAN-021: "e2fsprogs 1.47.0 (commit 1d551c68 'libext2fs: Support for orphan file feature', first contained in v1.47.0, git tag --contains)"
- EXT4-VERITY-019: "Linux v5.4-rc1 (671e67b47e9f 'fs-verity: add Kconfig and the helper functions for hashing', first commit containing FS_VERITY_MAX_LEVELS; git describe --contains: v5.4-rc1~125^2~12)"
- EXT4-VERITY-020: "Linux v5.4-rc1 (432434c9f8e1 'fs-verity: support builtin file signatures', first commit containing FS_VERITY_MAX_SIGNATURE_SIZE; git describe --contains: v5.4-rc1~125^2~4)"

## References to retired cases

- EXT4-BITMAPS-002.interacts_with: removed EXT4-BITMAPS-012
- EXT4-BITMAPS-004.interacts_with: removed EXT4-BITMAPS-012
- EXT4-BLOCKMAP-001.interacts_with: removed EXT4-VERITY-016
- EXT4-CASEFOLD-002.interacts_with: removed EXT4-CASEFOLD-009
- EXT4-CASEFOLD-016.interacts_with: removed EXT4-SUPER-026
- EXT4-CASEFOLD-026.interacts_with: removed EXT4-CASEFOLD-009
- EXT4-CASEFOLD-027.interacts_with: removed EXT4-CASEFOLD-009
- EXT4-CRYPT-004.interacts_with: removed EXT4-CRYPT-028
- EXT4-CRYPT-004.interacts_with: removed EXT4-CRYPT-030
- EXT4-CSUM-018.interacts_with: removed EXT4-MMP-012
- EXT4-DIR-001.interacts_with: removed EXT4-STATE-024
- EXT4-DIR-003.interacts_with: removed EXT4-DIR-020
- EXT4-DIR-019.interacts_with: removed EXT4-DIR-020
- EXT4-EXTENTS-001.interacts_with: removed EXT4-INLINE-034
- EXT4-EXTENTS-001.interacts_with: removed EXT4-SYMLINK-011
- EXT4-GROUPS-020.interacts_with: removed EXT4-SUPER-058
- EXT4-GROUPS-021.interacts_with: removed EXT4-SUPER-058
- EXT4-HTREE-002.interacts_with: removed EXT4-HTREE-025
- EXT4-HTREE-002.interacts_with: removed EXT4-HTREE-029
- EXT4-HTREE-003.interacts_with: removed EXT4-HTREE-029
- EXT4-HTREE-017.interacts_with: removed EXT4-HTREE-025
- EXT4-HTREE-023.interacts_with: removed EXT4-DIR-012
- EXT4-INODE-033.interacts_with: removed EXT4-STATE-024
- EXT4-JOURNAL-001.interacts_with: removed EXT4-CRYPT-031
- EXT4-NAMES-004.interacts_with: removed EXT4-CASEFOLD-009
- EXT4-NAMES-006.interacts_with: removed EXT4-CASEFOLD-010
- EXT4-ORPHAN-012.interacts_with: removed EXT4-ORPHAN-020
- EXT4-SPARSE-002.interacts_with: removed EXT4-DIR-012
- EXT4-SPARSE-003.interacts_with: removed EXT4-DIR-012
- EXT4-SPECIAL-009.interacts_with: removed EXT4-DIR-020
- EXT4-SPECIALINO-002.interacts_with: removed EXT4-SPECIALINO-026
- EXT4-STATE-003.interacts_with: removed EXT4-QUOTA-018
- EXT4-STATE-012.interacts_with: removed EXT4-ORPHAN-007
- EXT4-SYMLINK-001.interacts_with: removed EXT4-SYMLINK-011
- EXT4-VERITY-002.interacts_with: removed EXT4-VERITY-018
- EXT4-VERITY-002.excludes: removed EXT4-VERITY-016
- EXT4-XATTR-001.interacts_with: removed EXT4-XATTR-028
- EXT4-XATTR-002.interacts_with: removed EXT4-XATTR-028
- EXT4-XATTR-011.interacts_with: removed EXT4-XATTR-028

## supersedes / superseded_by direction

- ok EXT4-CASEFOLD-001 supersedes EXT4-CASEFOLD-018 (EXT4-CASEFOLD-018: written_by.to set)
- ok EXT4-CRYPT-004 supersedes EXT4-CRYPT-005 (older since and the workers agree)
- ok EXT4-DIR-021 supersedes EXT4-DIR-022 (EXT4-DIR-022: written_by.to set)
- ok EXT4-EAINODE-003 supersedes EXT4-EAINODE-009 (decision: XATTR worker log: EAINODE-009 (Lustre back-pointer form) is the past form, EAINODE-003 the current one (both workers' fields say so); the doc says 'for backward compatibility with older versions of this feature'; the since values (v4.13 / v4.14) do not order them.)
- ok EXT4-EXTENTS-027 supersedes EXT4-EXTENTS-030 (EXT4-EXTENTS-030: written_by.to set)
- ok EXT4-FASTCOMMIT-009 supersedes EXT4-FASTCOMMIT-027 (EXT4-FASTCOMMIT-027: written_by.to set)
- ok EXT4-GROUPS-018 supersedes EXT4-GROUPS-037 (EXT4-GROUPS-037: written_by.to set)
- ok EXT4-HTREE-028 supersedes EXT4-HTREE-026 (EXT4-HTREE-026: written_by.to set)
- ok EXT4-INLINE-030 supersedes EXT4-INLINE-035 (EXT4-INLINE-035: written_by.to set)
- ok EXT4-INODE-002 supersedes EXT4-INODE-003 (EXT4-INODE-003: written_by.to set)
- ok EXT4-JOURNAL-034 supersedes EXT4-JOURNAL-033 (EXT4-JOURNAL-033: written_by.to set)
- ok EXT4-JOURNAL-035 supersedes EXT4-JOURNAL-052 (EXT4-JOURNAL-052: written_by.to set)
- ok EXT4-JOURNAL-034 supersedes EXT4-JOURNAL-053 (EXT4-JOURNAL-053: written_by.to set)
- ok EXT4-ORPHAN-010 supersedes EXT4-ORPHAN-021 (EXT4-ORPHAN-021: written_by.to set)
- ok EXT4-OWNER-008 supersedes EXT4-OWNER-012 (EXT4-OWNER-012: written_by.to set)
- ok EXT4-QUOTA-001 supersedes EXT4-QUOTA-019 (EXT4-QUOTA-019: named a past form and the workers agree)
- ok EXT4-RESIZE-005 supersedes EXT4-RESIZE-006 (EXT4-RESIZE-006: written_by.to set)
- ok EXT4-RESIZE-010 supersedes EXT4-RESIZE-020 (EXT4-RESIZE-020: written_by.to set)
- ok EXT4-SPECIALINO-019 supersedes EXT4-SPECIALINO-020 (EXT4-SPECIALINO-020: written_by.to set)
- ok EXT4-SPECIALINO-021 supersedes EXT4-SPECIALINO-022 (EXT4-SPECIALINO-022: written_by.to set)
- ok EXT4-STATE-007 supersedes EXT4-STATE-025 (EXT4-STATE-025: written_by.to set)
- ok EXT4-SUPER-019 supersedes EXT4-SUPER-021 (EXT4-SUPER-021: written_by.to set)
- ok EXT4-SUPER-055 supersedes EXT4-SUPER-054 (EXT4-SUPER-054: written_by.to set)
- ok EXT4-SUPER-073 supersedes EXT4-SUPER-079 (EXT4-SUPER-079: written_by.to set)
- ok EXT4-TIME-013 supersedes EXT4-TIME-015 (EXT4-TIME-015: written_by.to set)
- ok EXT4-XATTR-008 supersedes EXT4-XATTR-010 (EXT4-XATTR-010: written_by.to set)
- ok EXT4-XATTR-030 supersedes EXT4-XATTR-025 (older since (<= v2.6.28) and the workers agree)
- EXT4-DIR-007 supersedes EXT4-DIR-023 (flipped from the worker direction; evidence: EXT4-DIR-023: written_by.to set)
- EXT4-DIR-008 supersedes EXT4-DIR-024 (flipped from the worker direction; evidence: EXT4-DIR-024: written_by.to set)
- EXT4-DIR-005 supersedes EXT4-DIR-025 (flipped from the worker direction; evidence: EXT4-DIR-025: written_by.to set)
- EXT4-HTREE-001 supersedes EXT4-HTREE-033 (flipped from the worker direction; evidence: EXT4-HTREE-033: written_by.to set)
- single-valued field: EXT4-JOURNAL-034 supersedes EXT4-JOURNAL-033 and EXT4-JOURNAL-053: only the first is recorded (EXT4-JOURNAL-053 carries superseded_by EXT4-JOURNAL-034)

## Reverse interacts_with links

- EXT4-CRYPT-039 += EXT4-CRYPT-040
- EXT4-DIR-009 += EXT4-DIR-025
- EXT4-EAINODE-001 += EXT4-EAINODE-012
- EXT4-EAINODE-004 += EXT4-EAINODE-012
- EXT4-EXTENTS-004 += EXT4-EXTENTS-033
- EXT4-BIGALLOC-001 += EXT4-EXTENTS-035
- EXT4-BIGALLOC-001 += EXT4-EXTENTS-036
- EXT4-FASTCOMMIT-018 += EXT4-FASTCOMMIT-026
- EXT4-NAMES-003 += EXT4-FASTCOMMIT-028
- EXT4-GROUPS-015 += EXT4-GROUPS-037
- EXT4-GROUPS-018 += EXT4-GROUPS-037
- EXT4-BIGALLOC-002 += EXT4-GROUPS-038
- EXT4-BIGALLOC-005 += EXT4-GROUPS-038
- EXT4-HTREE-001 += EXT4-HTREE-033
- EXT4-HTREE-016 += EXT4-HTREE-033
- EXT4-INLINE-003 += EXT4-INLINE-035
- EXT4-INLINE-030 += EXT4-INLINE-035
- EXT4-SYMLINK-003 += EXT4-INLINE-035
- EXT4-JOURNAL-018 += EXT4-JOURNAL-054
- EXT4-JOURNAL-003 += EXT4-JOURNAL-054
- EXT4-JOURNAL-004 += EXT4-JOURNAL-054
- EXT4-FASTCOMMIT-019 += EXT4-NAMES-003
- EXT4-SUPER-019 += EXT4-NAMES-015
- EXT4-SUPER-020 += EXT4-NAMES-015
- EXT4-HTREE-006 += EXT4-NAMES-015
- EXT4-HTREE-007 += EXT4-NAMES-015
- EXT4-HTREE-008 += EXT4-NAMES-015
- EXT4-ORPHAN-010 += EXT4-ORPHAN-021
- EXT4-OWNER-002 += EXT4-OWNER-012
- EXT4-STATE-015 += EXT4-STATE-008
- EXT4-STATE-005 += EXT4-STATE-025
- EXT4-STATE-006 += EXT4-STATE-025
- EXT4-SUPER-073 += EXT4-SUPER-079
- EXT4-XATTR-001 += EXT4-TIME-030
- EXT4-VERITY-012 += EXT4-VERITY-020
- EXT4-VERITY-013 += EXT4-VERITY-020
- EXT4-XATTR-002 += EXT4-XATTR-031
- EXT4-XATTR-003 += EXT4-XATTR-031
- EXT4-XATTR-018 += EXT4-XATTR-031
- EXT4-XATTR-006 += EXT4-XATTR-032
- EXT4-XATTR-007 += EXT4-XATTR-032
(added 41)

## Conflicts and decisions

- EXT4-CASEFOLD-015|since: HTREE:"v5.13"; SINCE:"e2fsprogs v1.45.7"
  decision: "e2fsprogs v1.45.7" - HTREE says kernel v5.13-rc1 (471fbbea7ff7), SINCE says e2fsprogs v1.45.7 (61421ee5, first contained in v1.45.7~10, 2020-03-13 commit). The e2fsprogs commit message says it adds reading the hash from the dirent and e2fsck/rehash.c in that commit writes extended entries with the stored hash (copy_dir_entries with ext4_hash_in_dirent, ext2fs_dir_rec_len(name_len, extended)), so e2fsck writes the form on disk from v1.45.7 (2021-01), before the first mainline kernel writer (v5.13). The kernel commit stays cited and written_by.from stays kernel v5.13-rc1 (HTREE patch).
- EXT4-SYMLINK-003|since: DIR:"<= v2.6.28"; SINCE:"e2fsprogs v1.43"
  decision: "<= v2.6.28" - DIR worker: e65187e6d0d5 (first contained in v2.6.26-rc1) enabled the extent format for symlinks, so the kernel wrote this form before the cut-off; the SINCE value e2fsprogs v1.43 only respelled the earlier free text 'e2fsprogs 1.43.0 (tools)' without re-deriving (SINCE.log.md). Rule: earliest release, kernel or tool, that writes the form.
- EXT4-CASEFOLD-019|since: decision overrides a patch value that conflicts with the decided rule: "e2fsprogs v1.45.7" - Same rule and evidence as EXT4-CASEFOLD-015 (the checksum-tail and dot-entry handling is in the same e2fsck commit 61421ee5 and the same kernel commit 471fbbea7ff7); HTREE set v5.13-rc1, SINCE left the existing e2fsprogs v1.45.7 (cited 61421ee5).
- EXT4-VERITY-001|since: decision overrides a patch value that conflicts with the decided rule: "e2fsprogs v1.44.4" - The VERITY patch wrote both releases ('Linux v5.4-rc1 (c93d8f885809); e2fsprogs 1.44.4'). Rule: earliest release, kernel or tool, that writes the form on disk. The case is the verity ro_compat feature bit set with no verity inodes: doc/RelNotes/v1.44.4.txt says mke2fs creates file systems with the verity feature (codepoint commit faae7aa0, first contained in v1.44.4~17), before the kernel support of v5.4-rc1 (c93d8f885809). Both stay cited.
(conflicts between patches: 2; decisions applied in this run: 4)

## Ledger rows changed

- row 0 (ext3 allocated indirect blocks immediately before the data they map in): unverified -> verified (EXTENTS)
- row 3 (lazy inode table initialisation (ITABLE_ZEROED not set by mkfs) depend): unverified -> verified (GROUPS)
- row 10 (Block size larger than page size: kernel v7.3 can mount it with large ): verified -> verified (SUPER)
- row 11 (A kernel built without CONFIG_UNICODE refuses to mount (even read-only): unverified -> verified (HTREE)
- row 16 (s_encoding_flags gained a second kernel-only bit (no compat fallback f): unverified -> verified (HTREE)
- row 19 (encrypt and casefold together on one filesystem (hash stored in dirent): unverified -> verified (HTREE)
- row 20 (DX_HASH_SIPHASH (6) in dx_root_info only for encrypted+casefolded dire): unverified -> verified (HTREE)
- row 22 (mke2fs and tune2fs write s_encrypt_algos = {AES_256_XTS, AES_256_CTS} ): unverified -> verified (CRYPT)
- row 25 (fscrypt_context_v2 carries log2_data_unit_size in the first of what ol): unverified -> verified (CRYPT)
- row 27 (Filename and contents mode pairs added over time: (XTS,CTS), (128-CBC,): unverified -> verified (CRYPT)
- row 28 (Direct I/O on encrypted files no longer needs the inlinecrypt mount op): unverified -> verified (CRYPT)
- row 29 (e2fsprogs 1.43.5 fixed e2fsck handling of encrypted directories with e): unverified -> verified (CRYPT)
- row 30 (e2fsck checks that the journal inode has no encrypt flag, and that fil): unverified -> verified (CRYPT)
- row 38 (dir entry checksum tail (EXT4_FT_DIR_CSUM) and dx_tail exist only with): unverified -> verified (HTREE)
- row 39 (ext4_generic_delete_entry zeroes a merged entry; older kernels left th): unverified -> verified (DIR)
- row 40 (64 KiB block directories: rec_len 65535 means 'whole block'; mounting ): verified -> verified (DIR)
- row 42 (EA inode with i_mtime/i_generation back-pointer and no hash/refcount i): unverified -> verified (XATTR)
- row 44 (Extent tree blocks carry an et_checksum tail only on metadata_csum fil): unverified -> verified (EXTENTS)
- row 46 (Old trees may have eh_max smaller than block capacity (room reserved f): unverified -> verified (EXTENTS)
- row 47 (FALLOC_FL_WRITE_ZEROES support appears in ext4_fallocate at v7.3 only ): verified -> verified (EXTENTS)
- row 48 (EXT4_IOC_MIGRATE converts block-mapped files to extents; e2fsprogs off): verified -> verified (EXTENTS)
- row 49 (fast_commit: first available in Linux 5.10, e2fsprogs support from 1.4): unverified -> verified (FASTCOMMIT)
- row 50 (s_num_fc_blks == 0 with fast commit enabled means 256 blocks (JBD2_DEF): unverified -> verified (FASTCOMMIT)
- row 51 (Fast commit usable blocks / replay read bound looks one block off in t): verified -> verified (FASTCOMMIT)
- row 52 (jbd2 FAST_COMMIT incompat bit is cleared again when the journal is mar): unverified -> verified (FASTCOMMIT)
- row 57 (dirdata (INCOMPAT 0x1000) is Lustre-only; v7.3 kernel refuses to mount): unverified -> verified (SUPER)
- row 58 (Kernel refuses online resize on sparse_super2 filesystems): replaced by 2 area rows (GROUPS,SUPER) merged into one
- row 59 (sparse_super2 introduced (zero to two backup superblocks)): unverified -> verified (GROUPS)
- row 61 (flex_bg introduced; flex size 1 allowed; last flex group metadata cont): verified -> verified (GROUPS)
- row 62 (1 KiB block meta_bg support fixed; tune2fs stops enabling sparse_super): verified -> verified (GROUPS)
- row 64 (large_dir (INCOMPAT_LARGEDIR) allows directories above 2 GiB and a 3-l): verified -> verified (HTREE)
- row 66 (Compression flags (COMPR is settable but inert; DIRTY, COMPRBLK, NOCOM): unverified -> verified (INODE)
- row 67 (data=journal is deprecated; kernel documentation announces removal in ): verified -> verified (INODE)
- row 68 (EXT4_EOFBLOCKS_FL (0x400000) was set by old kernels for fallocate with): unverified -> verified (INODE)
- row 70 (Kernel inline_data support was merged around v3.8 (Tao Ma / Taobao); i): unverified -> verified (INLINE)
- row 71 (Linux refuses to mount with -o dax=always on a filesystem that has the): verified -> verified (INLINE)
- row 77 (Doc: inline capacity in a 256-byte inode was 156 bytes before the syst): unverified -> verified (INLINE)
- row 78 (ext4_setattr converts an inline file to blocks when truncating beyond ): unverified -> verified (INLINE)
- row 80 (mke2fs refuses to create an inline_data filesystem with 128-byte inode): verified -> verified (INLINE)
- row 82 (The Linux driver no longer creates inline symlinks; it can only read e): replaced by 2 rows from DIR,INLINE; versions differ, kept apart
- row 83 (ext2fs_symlink of exactly 60 bytes with inline_data produced a symlink): verified -> verified (INLINE)
- row 86 (Docs say system. (index 7) is for inline_data only; richacl (index 8) ): unverified -> verified (XATTR)
- row 87 (Check rejecting an inode with both inline-data and extents flags (EFSC): unverified -> verified (INLINE)
- row 88 (mke2fs default inode size became 256 bytes for non-Hurd filesystems; H): replaced by 2 area rows (INODE,SUPER) merged into one
- row 89 (i_extra_isize default grew from 28 to 32 when i_projid was added to st): unverified -> verified (INODE)
- row 91 (tune2fs -I (change inode size, grow only) rewrites the inode table): verified -> verified (INODE)
- row 93 (The i_version mount option is accepted and ignored: the 64-bit change ): unverified -> verified (INODE)
- row 95 (A visible /.journal file is created when tune2fs -j runs on a mounted ): unverified -> verified (JOURNAL)
- row 96 (Journal superblock v1 (JBD2_SUPERBLOCK_V1) is the original ext3 form; ): unverified -> verified (JOURNAL)
- row 100 (Journal checksum v2 is no longer produced by the kernel: enabling v2 t): unverified -> verified (JOURNAL)
- row 101 (Kernel refuses journal_async_commit together with data=ordered (the ef): verified -> verified (JOURNAL)
- row 102 (EXT4_IOC_CHECKPOINT (journal flush with DISCARD/ZEROOUT) is a newer ke): unverified -> verified (JOURNAL)
- row 106 (Dirent name_len was 16 bit before the filetype feature; with filetype ): unverified -> verified (DIR)
- row 107 (Orphan inodes are tracked only when the fs has a journal; ext2-style n): unverified -> verified (ORPHAN)
- row 109 (mke2fs silently drops orphan_file when the user chose a fs without a j): unverified -> verified (ORPHAN)
- row 110 (orphan_file compat feature and orphan_present ro_compat flag: orphan f): unverified -> verified (ORPHAN)
- row 111 (Tool and kernel limits for orphan file size differ: mke2fs allows up t): unverified -> verified (ORPHAN)
- row 112 (orphan_file block checksums exist only with the orphan_file feature (L): unverified -> verified (ORPHAN)
- row 113 (mke2fs -E root_owner and root_perms: root directory owner defaulted to): unverified -> verified (INODE)
- row 114 (Kernel first supported the quota feature (hidden quota inodes) in Linu): replaced by 2 area rows (INODE,QUOTA) merged into one
- row 118 (Hidden quota files must be version 1 (QFMT_VFS_V1) for the kernel; ver): unverified -> verified (QUOTA)
- row 122 (Online resize of flex_bg filesystems and EXT4_IOC_RESIZE_FS replaced t): unverified -> verified (SUPER)
- row 123 (Device numbers: old 16-bit form in i_block[0] and the 32-bit form in i): unverified -> verified (INODE)
- row 126 (Error recording fields (first/last error time, func, line, ino, block,): replaced by 2 rows from STATE,SUPER; versions differ, kept apart
- row 127 (debugfs set_super_value can set the error count and first/last error f): verified -> verified (STATE)
- row 128 (s_first_error_errcode / s_last_error_errcode (EXT4_ERR_*) and the *_ti): unverified -> verified (STATE)
- row 129 (The orphan-list behaviour with ERROR_FS: kernel clears the list instea): unverified -> verified (STATE)
- row 130 (e2fsck is the only writer of s_state EXT4_FC_REPLAY|ERROR_FS during fa): unverified -> verified (STATE)
- row 131 (EXT4_IOC_SHUTDOWN semantics: DEFAULT now does bdev_freeze/thaw (leaves): unverified -> verified (STATE)
- row 132 (mke2fs -r option removed; use -E revision=0 for revision 0): verified -> verified (SUPER)
- row 135 (Directory hash signedness flag (signed/unsigned) chosen at mkfs by hos): verified -> verified (DIR)
- row 137 (s_mount_opts (stored mount options) and the s_default_mount_opts block): unverified -> verified (SUPER)
- row 138 (Introduction of i_crtime, extra epoch bits and nsec fields, and s_*_hi): replaced by 2 rows from INODE,SUPER; versions differ, kept apart
- row 139 (Superblock timestamps gained 8-bit *_hi extensions (40-bit seconds)): unverified -> verified (SUPER)
- row 142 (Kernel recomputes and rewrites s_overhead_clusters at mount and after ): verified -> verified (SUPER)
- row 145 (Superblock backups and s_jnl_blocks are maintained by e2fsprogs; the k): unverified -> verified (SUPER)
- row 146 (Fast-symlink detection changes when ea_inode is enabled: by i_size < 6): replaced by 2 area rows (DIR,XATTR) merged into one
- row 148 (Fast symlink with EXTENTS_FL set can no longer be produced by the curr): unverified -> verified (DIR)
- row 149 (Kernels before the fix wrote extra epoch bits 1,1 for dates between 19): verified -> verified (INODE)
- row 150 (ext2fs_inode_xtime_set stores (sec & 0xfffffff), a 28-bit mask, in the): verified -> verified (INODE)
- row 153 (Kernel first supported ext4 fs-verity in Linux 5.4): unverified -> verified (VERITY)
- row 156 (Merkle tree block size smaller than the filesystem block size (and blo): verified -> verified (VERITY)
- row 157 (Entry-hash computed with signed char for non-ASCII names on Linux befo): unverified -> verified (XATTR)
- row 159 (Manual page of debugfs says list_deleted_inodes was useful for recover): unverified -> dropped (INODE)
- row 160 (sparse_super is described in the 1.08 notes as an incompatible feature): unverified -> verified (GROUPS)
- row 161 (e2fsck -D before 1.30 created an empty directory entry at the end of a): unverified -> verified (DIR)
- row 162 (e2fsck before 1.30 could leave the indexed flag set on a small directo): unverified -> verified (HTREE)
- row 193 (Writers of the xattr block header magic 0xEA010000 (version 1): the la): unverified -> verified (XATTR)
- row 194 (e2fsprogs e2fsck/recovery.c wrap() takes the wrap point from j_fc_last): unverified -> verified (FASTCOMMIT)
- row 196 (The xattr block magic 0xEA010000 (EXT2_EXT_ATTR_MAGIC_v1) belongs to t): unverified -> verified (XATTR)
- row 197 (dx_entry block mask widened from 0x00ffffff (24 bits) to 0x0fffffff (2): verified -> verified (HTREE)
- row 199 (fuse2fs.c comments that before 'kernel 3.14?' the extra-time decode fu): unverified -> verified (INODE)
- row 200 (ext4.5.in says the large_file flag was used because very old kernels c): unverified -> verified (INODE)
- row 201 (findsuper.c documentation addendum says that on old systems the superb): unverified -> verified (SUPER)
- row 203 (Commit a985e07c2645 moved the zero-out fallback into ext4_split_extent): verified -> verified (EXTENTS)
- row 205 (The old quota format (QFMT_VFS_OLD, vfsold) is documented as used by k): unverified -> verified (QUOTA)
- row 206 (fs-verity and the ext4 verity feature first appeared in a Linux releas): unverified -> verified (VERITY)
- addition from CRYPT: e2fsck checks that the journal inode has no encrypt flag.
- addition from CRYPT: The kernel refuses a journal inode that has the encrypt flag.
- addition from CRYPT: The encrypt feature, FS_IOC_GET_ENCRYPTION_PWSALT and the s_encryption_level check were in
- addition from CRYPT: Hardware-wrapped keys give a master_key_identifier derived with HKDF context byte 8 instea
- addition from DIR: e2fsprogs ext2fs_inode_has_valid_blocks decides fast symlinks with an external xattr block
- addition from FASTCOMMIT: Fast commit block filling rule changed in 48a6a66db82b: before v6.2 tags had to start 10 b
- addition from FASTCOMMIT: EXT4_FC_TAG_INODE of an inline-data inode carries the whole inode (commit 6c31a689b2e9); r
- addition from GROUPS: mke2fs places the metadata of the last flex group contiguously
- addition from ORPHAN: mke2fs default orphan file size: v1.47.0 to v1.47.3 used 32 blocks below 131072 blocks, nu
- addition from XATTR: Linux introduced the ea_inode feature (large xattr values in an EA inode) in v4.13
- addition from XATTR: Linux mounts and lists the gnu. xattr namespace (index 10) from v5.8; the index was reserv
(ledger rows 207 -> 221)



## Tool outputs

### lint-catalog.py (exit 0)

```
0 problem(s)
```

### anchors/check_map.py (exit 0)

```
unmapped: 0
missing case: 0
no row: 0
extra row: 0
duplicate row: 0
1197 anchor items, 154 not-relevant, 784 cases
```

### coverage.py (exit 0)

```
# ext4 coverage log

Sources: linux v7.3, e2fsprogs v1.47.4, cache C:\Users\MichaelBisbjerg\.cache\corpus-src.

- Files in scope: 2012 (359681 lines). Test directories counted as units: 411.
- Cited (rows in cited.tsv): 361.
- Uncited (rows in uncited.tsv): 648 files or test directories, 128174 lines.
- Reading groups: 18 (lines per group: min 36, max 10000).
- Distinct cited paths matched: 373; citations counted: 4541.
- Cited paths that exist in the cache but are outside sources.json paths: 4.
- Unmatched references (not in scope, not in cache, or not a path): 779 distinct.
- Missing sources.json paths: none.

## Reconciliation

- cited files: 341 (230431 lines)
- uncited files: 257 (70702 lines)
- files inside cited test units: 75 in 20 units (1076 lines)
- files inside uncited test units: 1339 in 391 units (57472 lines)
- sum: 2012 files, 359681 lines; files in scope: 2012, 359681 lines
- rows: 361 cited + 648 uncited (unit rows stand for several files)
- files not reached by exactly one row: 0

## Pre-sort

- Anchor symbols: 537 identifiers from the item column, 49 struct names, 286 field names (16 bare field names skipped: block, count, dot, dotdot, entries, fake, flags, hash, inode, len, limit, name, nonce, salt, signature, version).
- Rows: 102 read (59725 lines), 546 triage (68449 lines), 20 directories with triage rows. Test-directory units are scanned over all their files and counted as one row.
- Block I/O names: __bread, __bread_gfp, __breadahead, __getblk, bdev_getblk, bh_submit_read, bio_add_page, blkdev_issue_discard, blkdev_issue_zeroout, ext4_bread, ext4_bread_batch, ext4_getblk, ext4_read_bh, ext4_read_bh_lock, ext4_read_bh_nowait, ext4_sb_bread, ext4_sb_bread_unmovable, io_channel_cache_readahead, io_channel_flush, io_channel_write_byte, lseek, lseek64, pread, pread64, pwrite, pwrite64, read_cache_folio, read_mapping_page, readahead, sb_bread, sb_bread_unmovable, sb_getblk, sb_getblk_gfp, sb_issue_discard, sb_issue_zeroout, submit_bh, submit_bio, submit_bio_wait; patterns ^(io_channel_(read|write)_blk\w*|ext2fs_(read|write)_\w+|\w*_?bread\w*)$

## Citation fixes

- citation-fixes.jsonl entries: 4, applied: 0.
- Case refs that name a directory: 0
- Directory names in anchor free text (not citations, ignored): 1; `fs/jbd2`

## Unmatched references: 4 lines, see work/coverage/coverage.log.md
uncited rows: 648; set aside in sources-skipped.tsv: 648; neither cited nor set aside: 0
```

## Hand notes (written after run 1; not generated)

- Run order: dry run, `--apply` (run 1). `MERGE.patch.jsonl` (7 set ops, written for this merge) removes the last six lint hits, all claim removals: CSUM-003, -020, -021, -024 (no area worker owned CSUM) and the XATTR-027 retirement note. Lint is clean after run 1: 0 problems.
- Second since pass: `python tools/corpus/ext4/apply_patches.py` (dry run), then `--apply --rebase`. Any `*.patch.jsonl` whose hash is not in merge-state.json is pending, so `SINCE3.patch.jsonl` (also `SINCE3.ledger.jsonl`) is applied on top of the merged cases.jsonl; files already applied are skipped. Tested on a scratch copy with a stand-in SINCE3 file (apply, refusal without dry run, rebase, nothing-pending rerun). `merge-decisions.json` entries only apply while a pending op sets that field, so SINCE3 is not overridden by a run 1 decision.
- since decisions (merge-decisions.json): SYMLINK-003 `<= v2.6.28` (DIR, e65187e6d0d5); CASEFOLD-015 and -019 `e2fsprogs v1.45.7` (e2fsck 61421ee5 writes the extended entries before kernel v5.13; written_by.from stays kernel v5.13-rc1); VERITY-001 `e2fsprogs v1.44.4` (mke2fs creates the flag, RelNotes v1.44.4, before kernel v5.4). The patch pairs CASEFOLD-005/-007, HTREE-005/-019/-023 differ only by `-rc1` and are equal after spelling.
- Direction of supersedes pairs: decided by `written_by.to`, then older `since` when the workers' fields agree; flipped (DIR-007/DIR-023, DIR-008/DIR-024, DIR-005/DIR-025, HTREE-001/HTREE-033: the workers had put the link on the past form). EAINODE-003/-009 decided by hand. No pair was left without a direction. A current case can name one past form only: JOURNAL-034 supersedes JOURNAL-033, and JOURNAL-053 also carries `superseded_by` JOURNAL-034; SUPER-021 carries `superseded_by` SUPER-019 only (SUPER-020 is not linked).
- Ledger rows still `unverified` (CSUM area, no fix worker): rows 31 (tune2fs uninit_bg on a mounted fs), 32 (metadata_csum Linux 3.5), 36 (metadata_csum_seed Linux 4.4). One row `dropped` (debugfs list_deleted_inodes man page, with drop_reason).
- Map rows: check_map.py reports 0 unmapped, 0 missing: no retired or new case needs a map row.
# Run 2

- cases: 784 -> 784; records changed or added: 47
- patch files pending: LINKS.patch.jsonl, SINCE3.patch.jsonl, SINCE4.patch.jsonl
- new ids: 0; retired now: 0; conflicts decided: 0
- ledger rows: 221 -> 221; ledger ops applied: 3
- invariant leads: 54

## Ops applied per area

Counts are ops read; the figure in brackets is how many changed the record.

| Area | set (changed) | append (changed) | new | retire |
|---|---|---|---|---|
| LINKS | 4 (4) | 0 (0) | 0 | 0 |
| SINCE3 | 19 (11) | 45 (45) | 0 | 0 |
| SINCE4 | 3 (3) | 44 (44) | 0 | 0 |

## since normalised

- EXT4-EXTENTS-031: 'v7.0-rc1' -> 'v7.0' (respelled)
- EXT4-XATTR-024: 'v3.9-rc1' -> 'v3.9' (respelled)

## supersedes / superseded_by direction

- ok EXT4-CASEFOLD-001 supersedes EXT4-CASEFOLD-018 (EXT4-CASEFOLD-018: written_by.to set)
- ok EXT4-CRYPT-004 supersedes EXT4-CRYPT-005 (older since and the workers agree)
- ok EXT4-DIR-021 supersedes EXT4-DIR-022 (EXT4-DIR-022: written_by.to set)
- ok EXT4-DIR-007 supersedes EXT4-DIR-023 (EXT4-DIR-023: written_by.to set)
- ok EXT4-DIR-008 supersedes EXT4-DIR-024 (EXT4-DIR-024: written_by.to set)
- ok EXT4-DIR-005 supersedes EXT4-DIR-025 (EXT4-DIR-025: written_by.to set)
- ok EXT4-EAINODE-003 supersedes EXT4-EAINODE-009 (decision: XATTR worker log: EAINODE-009 (Lustre back-pointer form) is the past form, EAINODE-003 the current one (both workers' fields say so); the doc says 'for backward compatibility with older versions of this feature'; the since values (v4.13 / v4.14) do not order them.)
- ok EXT4-EXTENTS-027 supersedes EXT4-EXTENTS-030 (EXT4-EXTENTS-030: written_by.to set)
- ok EXT4-FASTCOMMIT-009 supersedes EXT4-FASTCOMMIT-027 (EXT4-FASTCOMMIT-027: written_by.to set)
- ok EXT4-GROUPS-018 supersedes EXT4-GROUPS-037 (EXT4-GROUPS-037: written_by.to set)
- ok EXT4-HTREE-028 supersedes EXT4-HTREE-026 (EXT4-HTREE-026: written_by.to set)
- ok EXT4-HTREE-001 supersedes EXT4-HTREE-033 (EXT4-HTREE-033: written_by.to set)
- ok EXT4-INLINE-030 supersedes EXT4-INLINE-035 (EXT4-INLINE-035: written_by.to set)
- ok EXT4-INODE-002 supersedes EXT4-INODE-003 (EXT4-INODE-003: written_by.to set)
- ok EXT4-JOURNAL-034 supersedes EXT4-JOURNAL-033 (EXT4-JOURNAL-033: written_by.to set)
- ok EXT4-JOURNAL-035 supersedes EXT4-JOURNAL-052 (EXT4-JOURNAL-052: written_by.to set)
- ok EXT4-JOURNAL-034 supersedes EXT4-JOURNAL-053 (EXT4-JOURNAL-053: written_by.to set)
- ok EXT4-ORPHAN-010 supersedes EXT4-ORPHAN-021 (EXT4-ORPHAN-021: written_by.to set)
- ok EXT4-OWNER-008 supersedes EXT4-OWNER-012 (EXT4-OWNER-012: written_by.to set)
- ok EXT4-QUOTA-001 supersedes EXT4-QUOTA-019 (EXT4-QUOTA-019: named a past form and the workers agree)
- ok EXT4-RESIZE-005 supersedes EXT4-RESIZE-006 (EXT4-RESIZE-006: written_by.to set)
- ok EXT4-RESIZE-010 supersedes EXT4-RESIZE-020 (EXT4-RESIZE-020: written_by.to set)
- ok EXT4-SPECIALINO-019 supersedes EXT4-SPECIALINO-020 (EXT4-SPECIALINO-020: written_by.to set)
- ok EXT4-SPECIALINO-021 supersedes EXT4-SPECIALINO-022 (EXT4-SPECIALINO-022: written_by.to set)
- ok EXT4-STATE-007 supersedes EXT4-STATE-025 (EXT4-STATE-025: written_by.to set)
- ok EXT4-SUPER-019 supersedes EXT4-SUPER-021 (EXT4-SUPER-021: written_by.to set)
- ok EXT4-SUPER-055 supersedes EXT4-SUPER-054 (EXT4-SUPER-054: written_by.to set)
- ok EXT4-SUPER-073 supersedes EXT4-SUPER-079 (EXT4-SUPER-079: written_by.to set)
- ok EXT4-TIME-013 supersedes EXT4-TIME-015 (EXT4-TIME-015: written_by.to set)
- ok EXT4-XATTR-008 supersedes EXT4-XATTR-010 (EXT4-XATTR-010: written_by.to set)
- ok EXT4-XATTR-030 supersedes EXT4-XATTR-025 (older since (<= v2.6.28) and the workers agree)
- single-valued field: EXT4-JOURNAL-034 supersedes EXT4-JOURNAL-033 and EXT4-JOURNAL-053: only the first is recorded (EXT4-JOURNAL-053 carries superseded_by EXT4-JOURNAL-034)

## Reverse interacts_with links

(added 0)

## Conflicts and decisions

- EXT4-CASEFOLD-015|since: decision overrides a patch value that conflicts with the decided rule: "v5.13" - Kernel v5.13 is the first writer: v5.12 refuses to mount encoding plus encryption and 471fbbea7ff7 (v5.13-rc1~79^2~25) removes the check and writes the hash after each name. e2fsprogs 61421ee5 (v1.45.7) only reads and rewrites existing directories and no e2fsprogs tool sets ENCRYPT_FL on a new inode, so it cannot create an encrypted casefolded directory (SINCE3.log.md). Replaces the earlier decision e2fsprogs v1.45.7.
- EXT4-CASEFOLD-019|since: decision overrides a patch value that conflicts with the decided rule: "v5.13" - Kernel v5.13 is the first writer: v5.12 refuses to mount encoding plus encryption and 471fbbea7ff7 (v5.13-rc1~79^2~25) removes the check and writes the hash after each name. e2fsprogs 61421ee5 (v1.45.7) only reads and rewrites existing directories and no e2fsprogs tool sets ENCRYPT_FL on a new inode, so it cannot create an encrypted casefolded directory (SINCE3.log.md). Replaces the earlier decision e2fsprogs v1.45.7.
(conflicts between patches: 0; decisions applied in this run: 2)

## Ledger rows changed

- row 31 (tune2fs refuses to enable or disable uninit_bg on a mounted filesystem): unverified -> verified (CSUM)
- row 32 (Kernel metadata_csum support was merged in Linux 3.5): unverified -> verified (CSUM)
- row 36 (metadata_csum_seed first supported by Linux 4.4 and e2fsprogs 1.43; ol): unverified -> verified (CSUM)
(ledger rows 221 -> 221)


## Tool outputs

### lint-catalog.py (exit 0)

```
0 problem(s)
```

### anchors/check_map.py (exit 0)

```
unmapped: 0
missing case: 0
no row: 0
extra row: 0
duplicate row: 0
1197 anchor items, 154 not-relevant, 784 cases
```

### coverage.py (exit 0)

```
# ext4 coverage log

Sources: linux v7.3, e2fsprogs v1.47.4, cache C:\Users\MichaelBisbjerg\.cache\corpus-src.

- Files in scope: 2013 (360259 lines). Test directories counted as units: 411.
- Cited (rows in cited.tsv): 361.
- Uncited (rows in uncited.tsv): 649 files or test directories, 128752 lines.
- Reading groups: 20 (lines per group: min 36, max 10000).
- Distinct cited paths matched: 373; citations counted: 4541.
- Cited paths that exist in the cache but are outside sources.json paths: 4.
- Unmatched references (not in scope, not in cache, or not a path): 868 distinct.
- Missing sources.json paths: none.

## Reconciliation

- cited files: 341 (230431 lines)
- uncited files: 258 (71280 lines)
- files inside cited test units: 75 in 20 units (1076 lines)
- files inside uncited test units: 1339 in 391 units (57472 lines)
- sum: 2013 files, 360259 lines; files in scope: 2013, 360259 lines
- rows: 361 cited + 649 uncited (unit rows stand for several files)
- files not reached by exactly one row: 0

## Pre-sort

- Anchor symbols: 537 identifiers from the item column, 49 struct names, 286 field names (16 bare field names skipped: block, count, dot, dotdot, entries, fake, flags, hash, inode, len, limit, name, nonce, salt, signature, version).
- Rows: 102 read (59725 lines), 547 triage (69027 lines), 21 directories with triage rows. Test-directory units are scanned over all their files and counted as one row.
- Block I/O names: __bread, __bread_gfp, __breadahead, __getblk, bdev_getblk, bh_submit_read, bio_add_page, blkdev_issue_discard, blkdev_issue_zeroout, ext4_bread, ext4_bread_batch, ext4_getblk, ext4_read_bh, ext4_read_bh_lock, ext4_read_bh_nowait, ext4_sb_bread, ext4_sb_bread_unmovable, io_channel_cache_readahead, io_channel_flush, io_channel_write_byte, lseek, lseek64, pread, pread64, pwrite, pwrite64, read_cache_folio, read_mapping_page, readahead, sb_bread, sb_bread_unmovable, sb_getblk, sb_getblk_gfp, sb_issue_discard, sb_issue_zeroout, submit_bh, submit_bio, submit_bio_wait; patterns ^(io_channel_(read|write)_blk\w*|ext2fs_(read|write)_\w+|\w*_?bread\w*)$

## Citation fixes

- citation-fixes.jsonl entries: 4, applied: 0.
- Case refs that name a directory: 0
- Directory names in anchor free text (not citations, ignored): 1; `fs/jbd2`

## Unmatched references: 4 lines, see work/coverage/coverage.log.md
uncited rows: 649; set aside in sources-skipped.tsv: 649; neither cited nor set aside: 0
```

## Hand notes (run 2; not generated)

- Pending files were LINKS, SINCE3 and SINCE4 (CSUM.ledger supplied the 3 ledger ops). `merge-decisions.json`: CASEFOLD-015 and -019 now `v5.13` (was `e2fsprogs v1.45.7`) with the SINCE3 reason; so every decided value equals the SINCE3 value. The other stored decisions (SYMLINK-003 `<= v2.6.28`, VERITY-001 `e2fsprogs v1.44.4`) are not touched by any pending op or equal it, so none overrides a SINCE3/SINCE4 value.
- SINCE4 (see SINCE4.log.md): EXTENTS-031 v7.0 (was v3.0), EXTENTS-032 `<= v2.6.28` (was v3.0), XATTR-024 v3.9 (was e2fsprogs v1.42); the merge script respells `-rc1` away. 44 source appends for the bigalloc, 64bit and i_blocks rows.
- Coverage counts differ from run 1 (files in scope 2012 -> 2013, uncited rows 648 -> 649, reading groups 18 -> 20) ; the cause was not investigated (the patches add citations only, no new file paths in scope were intended).
# Run 3

- cases: 784 -> 817; records changed or added: 260
- patch files pending: INTERACT-DIRENT.patch.jsonl, INTERACT-GROUPS.patch.jsonl, INTERACT-IBLOCK.patch.jsonl, INTERACT-IEXTRA.patch.jsonl, INTERACT-SBJOURNAL.patch.jsonl, INTERACT-XBLOCK.patch.jsonl, REFS.patch.jsonl, v1.41.3.patch.jsonl, v1.42.11.patch.jsonl, v1.43.9.patch.jsonl, v1.45.0.patch.jsonl, v2.6.28.patch.jsonl, v3.16.patch.jsonl, v6.1.patch.jsonl, CLAMP.patch.jsonl
- new ids: 33; retired now: 0; conflicts decided: 6
- ledger rows: 221 -> 221; ledger ops applied: 0
- invariant leads: 63

## Ops applied per area

Counts are ops read; the figure in brackets is how many changed the record.

| Area | set (changed) | append (changed) | new | retire |
|---|---|---|---|---|
| CLAMP | 37 (37) | 76 (76) | 0 | 0 |
| INTERACT-DIRENT | 0 (0) | 1 (1) | 3 | 0 |
| INTERACT-GROUPS | 0 (0) | 2 (2) | 7 | 0 |
| INTERACT-IBLOCK | 0 (0) | 12 (12) | 4 | 0 |
| INTERACT-IEXTRA | 1 (1) | 30 (30) | 3 | 0 |
| INTERACT-SBJOURNAL | 2 (2) | 13 (13) | 4 | 0 |
| INTERACT-XBLOCK | 3 (3) | 3 (3) | 7 | 0 |
| REFS | 23 (23) | 0 (0) | 0 | 0 |
| v1.41.3 | 15 (14) | 38 (38) | 1 | 0 |
| v1.42.11 | 1 (0) | 20 (20) | 0 | 0 |
| v1.43.9 | 12 (11) | 21 (21) | 0 | 0 |
| v1.45.0 | 7 (3) | 12 (12) | 1 | 0 |
| v2.6.28 | 17 (16) | 33 (33) | 2 | 0 |
| v3.16 | 6 (3) | 33 (33) | 1 | 0 |
| v6.1 | 15 (14) | 21 (21) | 0 | 0 |

## Skipped ops (decisions.drop_new)

- v2.6.28:3: new NEW-Vv2.6.28-003  (mentions NEW-Vv2.6.28-003): CLAMP audit (CLAMP.log.md): bit 0x800 as EXT4_ECOMPR_FL is defined but nothing ever wrote it (git grep at v2.6.28, v3.19, e2fsprogs v1.41.3,
- v2.6.28:6: set EXT4-CRYPT-005 supersedes (mentions NEW-Vv2.6.28-003): CLAMP audit (CLAMP.log.md): bit 0x800 as EXT4_ECOMPR_FL is defined but nothing ever wrote it (git grep at v2.6.28, v3.19, e2fsprogs v1.41.3,

## New cases

- NEW-INTERACT-DIRENT-001 -> EXT4-CASEFOLD-028 (INTERACT-DIRENT): Interior dx_node of an encrypted + casefolded directory: limit computed with the 16-byte fake-entry size (kern
- NEW-INTERACT-DIRENT-002 -> EXT4-CASEFOLD-029 (INTERACT-DIRENT): Interior dx_node of an encrypted + casefolded directory written by e2fsprogs: limit computed with the 8-byte f
- NEW-INTERACT-DIRENT-003 -> EXT4-DIR-026 (INTERACT-DIRENT): Leaf block checksum tail on a filesystem without filetype: tail byte 7 is 0xDE while every real entry has byte
- NEW-INTERACT-GROUPS-001 -> EXT4-GROUPS-039 (INTERACT-GROUPS): meta_bg descriptor copies on a sparse_super2 filesystem: a copy follows a superblock only in the groups named 
- NEW-INTERACT-GROUPS-002 -> EXT4-RESIZE-021 (INTERACT-GROUPS): Resize inode on a sparse_super2 filesystem: reserved GDT blocks only in group 0 and the s_backup_bgs groups
- NEW-INTERACT-GROUPS-003 -> EXT4-BITMAPS-015 (INTERACT-GROUPS): BLOCK_UNINIT group under flex_bg whose own bitmaps and inode table lie in another group
- NEW-INTERACT-GROUPS-004 -> EXT4-BITMAPS-016 (INTERACT-GROUPS): flex_bg host group: BLOCK_UNINIT cleared on every group that receives bitmaps or inode tables of other groups
- NEW-INTERACT-GROUPS-005 -> EXT4-BITMAPS-017 (INTERACT-GROUPS): BLOCK_UNINIT group on a bigalloc filesystem: synthesised bitmap has one bit per cluster
- NEW-INTERACT-GROUPS-006 -> EXT4-RESIZE-022 (INTERACT-GROUPS): bigalloc with 1 KiB blocks and resize_inode: reserved GDT blocks follow the superblock in block 1, not s_first
- NEW-INTERACT-GROUPS-007 -> EXT4-BIGALLOC-013 (INTERACT-GROUPS): bigalloc with flex_bg: bitmaps and inode tables of several groups packed into the same clusters of the host gr
- NEW-INTERACT-IBLOCK-001 -> EXT4-SYMLINK-016 (INTERACT-IBLOCK): Fast symlink on an extents filesystem: a target of 1 to 3 bytes leaves the new extent header's eh_max byte aft
- NEW-INTERACT-IBLOCK-002 -> EXT4-INLINE-036 (INTERACT-IBLOCK): Regular file created under a DAX-flagged directory on an inline_data filesystem is never inline (extent header
- NEW-INTERACT-IBLOCK-003 -> EXT4-FASTCOMMIT-029 (INTERACT-IBLOCK): EXT4_FC_TAG_INODE replay takes i_block from the tag only for inline-data inodes: block map, fast symlink and d
- NEW-INTERACT-IBLOCK-004 -> EXT4-INLINE-037 (INTERACT-IBLOCK): Inline directory expanded on a filesystem without extents becomes a block-mapped directory (i_block[0] holds t
- NEW-INTERACT-IEXTRA-001 -> EXT4-INODE-037 (INTERACT-IEXTRA): Large inode with i_extra_isize = 0 and an in-inode xattr header (magic 0xEA020000) at offset 128
- NEW-INTERACT-IEXTRA-002 -> EXT4-EAINODE-013 (INTERACT-IEXTRA): EA inode on an inode without i_atime_extra (128-byte inode, or i_extra_isize below 16): hash and refcount stor
- NEW-INTERACT-IEXTRA-003 -> EXT4-EAINODE-014 (INTERACT-IEXTRA): EA inode written by libext2fs: hash and refcount stored raw in i_atime and i_ctime, i_atime_extra and i_ctime_
- NEW-INTERACT-SBJOURNAL-001 -> EXT4-JOURNAL-055 (INTERACT-SBJOURNAL): Journal checksum seed comes from the journal superblock s_uuid, which differs from the filesystem s_uuid after
- NEW-INTERACT-SBJOURNAL-002 -> EXT4-JOURNAL-056 (INTERACT-SBJOURNAL): External journal with checksums: the seed comes from the journal device UUID, not from the UUID of any filesys
- NEW-INTERACT-SBJOURNAL-003 -> EXT4-SUPER-080 (INTERACT-SBJOURNAL): s_overhead_clusters counts the internal journal (log blocks plus fast commit area, rounded up to clusters); an
- NEW-INTERACT-SBJOURNAL-004 -> EXT4-JOURNAL-057 (INTERACT-SBJOURNAL): data=journal with encrypted files: ciphertext of encrypted regular files stays out of the journal; blocks of e
- NEW-INTERACT-XBLOCK-001 -> EXT4-EAINODE-015 (INTERACT-XBLOCK): Owning inode's i_blocks includes the value space of each EA inode it references, in addition to the xattr bloc
- NEW-INTERACT-XBLOCK-002 -> EXT4-EAINODE-016 (INTERACT-XBLOCK): EA value charged to its owning inode in whole clusters on bigalloc (i_blocks grows by a cluster for a small EA
- NEW-INTERACT-XBLOCK-003 -> EXT4-EAINODE-017 (INTERACT-XBLOCK): ea_inode reserve in the xattr block: a value that fits the block by space but leaves less than the reserve bel
- NEW-INTERACT-XBLOCK-004 -> EXT4-EAINODE-018 (INTERACT-XBLOCK): EA inode shared by inodes with different owners: the EA inode keeps the first creator's uid/gid, each referenc
- NEW-INTERACT-XBLOCK-005 -> EXT4-EAINODE-019 (INTERACT-XBLOCK): Reference count of an EA inode named by a shared xattr block: set per new block, not per sharing inode, by the
- NEW-INTERACT-XBLOCK-006 -> EXT4-EAINODE-020 (INTERACT-XBLOCK): EA inode written by libext2fs: uid and gid 0, one EA inode per value (no dedup), owner's i_blocks not charged 
- NEW-INTERACT-XBLOCK-007 -> EXT4-XATTR-033 (INTERACT-XBLOCK): Shared xattr block charged to every sharing inode's owner: quota usage of each owner includes the block once p
- NEW-V1413-001 -> EXT4-GROUPS-040 (v1.41.3): flex_bg last flex group too small for its inode table fragment: inode table placed in an earlier flex group (b
- NEW-V1450-001 -> EXT4-CASEFOLD-030 (v1.45.0): Casefold feature with s_encoding = 0 (`ascii`, `EXT4_ENC_ASCII`) as written by e2fsprogs 1.45.0
- NEW-V316-001 -> EXT4-INODE-038 (v3.16): i_version counter of a non-directory inode not maintained on a volume mounted without the i_version option (pa
- NEW-Vv2.6.28-001 -> EXT4-NAMES-018 (v2.6.28): Names with bytes >= 0x80 in an indexed directory hashed with the host `char` signedness, s_flags hash bits not
- NEW-Vv2.6.28-002 -> EXT4-STATE-026 (v2.6.28): ERROR_FS set in s_state with no error information recorded (kernels before v2.6.36)

## since text naming several releases (first one taken; review)

- EXT4-CASEFOLD-030: 'e2fsprogs v1.45.0 (lib/ext2fs/ext2_fs.h at v1.44.6 has no `s_encoding`; at v1.45.0 `EXT4_ENC_ASCII` is defined)'

## since normalised

- EXT4-CASEFOLD-030: 'e2fsprogs v1.45.0 (lib/ext2fs/ext2_fs.h at v1.44.6 has no `s_encoding`; at v1.45.0 `EXT4_ENC_ASCII` is defined)' -> 'e2fsprogs v1.45.0' (respelled)
- EXT4-CASEFOLD-030: free text moved into a source entry
- EXT4-EAINODE-013: 'v4.13-rc1 (dec214d00e0d ext4: xattr inode deduplication; git describe --contains)' -> 'v4.13' (respelled)
- EXT4-EAINODE-013: free text moved into a source entry
- EXT4-EAINODE-014: 'v4.13-rc1 (the kernel writes the same fields; dec214d00e0d ext4: xattr inode deduplication; git describe --contains)' -> 'v4.13' (respelled)
- EXT4-EAINODE-014: free text moved into a source entry

## References to retired cases

- EXT4-CASEFOLD-030.interacts_with: removed EXT4-CASEFOLD-014

## supersedes / superseded_by direction

- ok EXT4-CASEFOLD-001 supersedes EXT4-CASEFOLD-018 (EXT4-CASEFOLD-018: written_by.to set)
- ok EXT4-CASEFOLD-001 supersedes EXT4-CASEFOLD-030 (EXT4-CASEFOLD-030: written_by.to set)
- ok EXT4-CRYPT-004 supersedes EXT4-CRYPT-005 (older since and the workers agree)
- ok EXT4-DIR-021 supersedes EXT4-DIR-022 (EXT4-DIR-022: written_by.to set)
- ok EXT4-DIR-007 supersedes EXT4-DIR-023 (EXT4-DIR-023: written_by.to set)
- ok EXT4-DIR-008 supersedes EXT4-DIR-024 (EXT4-DIR-024: written_by.to set)
- ok EXT4-DIR-005 supersedes EXT4-DIR-025 (EXT4-DIR-025: written_by.to set)
- ok EXT4-EAINODE-003 supersedes EXT4-EAINODE-009 (decision: XATTR worker log: EAINODE-009 (Lustre back-pointer form) is the past form, EAINODE-003 the current one (both workers' fields say so); the doc says 'for backward compatibility with older versions of this feature'; the since values (v4.13 / v4.14) do not order them.)
- ok EXT4-EXTENTS-027 supersedes EXT4-EXTENTS-030 (EXT4-EXTENTS-030: written_by.to set)
- ok EXT4-FASTCOMMIT-009 supersedes EXT4-FASTCOMMIT-027 (EXT4-FASTCOMMIT-027: written_by.to set)
- ok EXT4-GROUPS-018 supersedes EXT4-GROUPS-037 (EXT4-GROUPS-037: written_by.to set)
- ok EXT4-GROUPS-037 supersedes EXT4-GROUPS-040 (workers agree on the direction (no written_by.to or since evidence))
- ok EXT4-HTREE-028 supersedes EXT4-HTREE-026 (EXT4-HTREE-026: written_by.to set)
- ok EXT4-HTREE-001 supersedes EXT4-HTREE-033 (EXT4-HTREE-033: written_by.to set)
- ok EXT4-INLINE-030 supersedes EXT4-INLINE-035 (EXT4-INLINE-035: written_by.to set)
- ok EXT4-INODE-002 supersedes EXT4-INODE-003 (EXT4-INODE-003: written_by.to set)
- ok EXT4-INODE-028 supersedes EXT4-INODE-038 (EXT4-INODE-038: written_by.to set)
- ok EXT4-JOURNAL-034 supersedes EXT4-JOURNAL-033 (EXT4-JOURNAL-033: written_by.to set)
- ok EXT4-JOURNAL-035 supersedes EXT4-JOURNAL-052 (EXT4-JOURNAL-052: written_by.to set)
- ok EXT4-JOURNAL-034 supersedes EXT4-JOURNAL-053 (EXT4-JOURNAL-053: written_by.to set)
- ok EXT4-NAMES-015 supersedes EXT4-NAMES-018 (EXT4-NAMES-018: written_by.to set)
- ok EXT4-ORPHAN-010 supersedes EXT4-ORPHAN-021 (EXT4-ORPHAN-021: written_by.to set)
- ok EXT4-OWNER-008 supersedes EXT4-OWNER-012 (EXT4-OWNER-012: written_by.to set)
- ok EXT4-QUOTA-001 supersedes EXT4-QUOTA-019 (EXT4-QUOTA-019: named a past form and the workers agree)
- ok EXT4-RESIZE-005 supersedes EXT4-RESIZE-006 (EXT4-RESIZE-006: written_by.to set)
- ok EXT4-RESIZE-010 supersedes EXT4-RESIZE-020 (EXT4-RESIZE-020: written_by.to set)
- ok EXT4-SPECIALINO-019 supersedes EXT4-SPECIALINO-020 (EXT4-SPECIALINO-020: written_by.to set)
- ok EXT4-SPECIALINO-021 supersedes EXT4-SPECIALINO-022 (EXT4-SPECIALINO-022: written_by.to set)
- ok EXT4-STATE-007 supersedes EXT4-STATE-025 (EXT4-STATE-025: written_by.to set)
- ok EXT4-STATE-005 supersedes EXT4-STATE-026 (EXT4-STATE-026: written_by.to set)
- ok EXT4-SUPER-019 supersedes EXT4-SUPER-021 (EXT4-SUPER-021: written_by.to set)
- ok EXT4-SUPER-055 supersedes EXT4-SUPER-054 (EXT4-SUPER-054: written_by.to set)
- ok EXT4-SUPER-073 supersedes EXT4-SUPER-079 (EXT4-SUPER-079: written_by.to set)
- ok EXT4-TIME-013 supersedes EXT4-TIME-015 (EXT4-TIME-015: written_by.to set)
- ok EXT4-XATTR-008 supersedes EXT4-XATTR-010 (EXT4-XATTR-010: written_by.to set)
- single-valued field: EXT4-CASEFOLD-001 supersedes EXT4-CASEFOLD-018 and EXT4-CASEFOLD-030: only the first is recorded (EXT4-CASEFOLD-030 carries superseded_by EXT4-CASEFOLD-001)
- single-valued field: EXT4-JOURNAL-034 supersedes EXT4-JOURNAL-033 and EXT4-JOURNAL-053: only the first is recorded (EXT4-JOURNAL-053 carries superseded_by EXT4-JOURNAL-034)

## Reverse interacts_with links

- EXT4-GROUPS-015 += EXT4-BIGALLOC-013
- EXT4-BIGALLOC-006 += EXT4-BIGALLOC-013
- EXT4-BIGALLOC-001 += EXT4-BIGALLOC-013
- EXT4-BITMAPS-006 += EXT4-BITMAPS-015
- EXT4-BITMAPS-010 += EXT4-BITMAPS-015
- EXT4-GROUPS-015 += EXT4-BITMAPS-015
- EXT4-CSUM-024 += EXT4-BITMAPS-015
- EXT4-BITMAPS-006 += EXT4-BITMAPS-016
- EXT4-BITMAPS-010 += EXT4-BITMAPS-016
- EXT4-GROUPS-015 += EXT4-BITMAPS-016
- EXT4-BITMAPS-006 += EXT4-BITMAPS-017
- EXT4-BIGALLOC-006 += EXT4-BITMAPS-017
- EXT4-BIGALLOC-001 += EXT4-BITMAPS-017
- EXT4-BIGALLOC-010 += EXT4-BITMAPS-017
- EXT4-SUPER-019 += EXT4-CASEFOLD-007
- EXT4-SUPER-020 += EXT4-CASEFOLD-007
- EXT4-CRYPT-022 += EXT4-CASEFOLD-015
- EXT4-CASEFOLD-016 += EXT4-CASEFOLD-028
- EXT4-HTREE-003 += EXT4-CASEFOLD-028
- EXT4-HTREE-005 += EXT4-CASEFOLD-028
- EXT4-HTREE-020 += EXT4-CASEFOLD-028
- EXT4-HTREE-022 += EXT4-CASEFOLD-028
- EXT4-CASEFOLD-016 += EXT4-CASEFOLD-029
- EXT4-HTREE-003 += EXT4-CASEFOLD-029
- EXT4-HTREE-005 += EXT4-CASEFOLD-029
- EXT4-HTREE-020 += EXT4-CASEFOLD-029
- EXT4-CASEFOLD-018 += EXT4-CASEFOLD-030
- EXT4-SUPER-019 += EXT4-CRYPT-021
- EXT4-SUPER-020 += EXT4-CRYPT-021
- EXT4-DIR-002 += EXT4-DIR-026
- EXT4-DIR-003 += EXT4-DIR-026
- EXT4-DIR-006 += EXT4-DIR-026
- EXT4-DIR-019 += EXT4-DIR-026
- EXT4-EAINODE-001 += EXT4-EAINODE-015
- EXT4-EAINODE-002 += EXT4-EAINODE-015
- EXT4-EAINODE-010 += EXT4-EAINODE-015
- EXT4-XATTR-024 += EXT4-EAINODE-015
- EXT4-INODE-025 += EXT4-EAINODE-015
- EXT4-EAINODE-001 += EXT4-EAINODE-016
- EXT4-BIGALLOC-001 += EXT4-EAINODE-016
- EXT4-XATTR-024 += EXT4-EAINODE-016
- EXT4-EAINODE-015 += EXT4-EAINODE-016
- EXT4-EAINODE-004 += EXT4-EAINODE-017
- EXT4-EAINODE-012 += EXT4-EAINODE-017
- EXT4-XATTR-019 += EXT4-EAINODE-017
- EXT4-XATTR-002 += EXT4-EAINODE-017
- EXT4-EAINODE-003 += EXT4-EAINODE-018
- EXT4-EAINODE-005 += EXT4-EAINODE-018
- EXT4-EAINODE-010 += EXT4-EAINODE-018
- EXT4-QUOTA-001 += EXT4-EAINODE-018
- EXT4-EAINODE-005 += EXT4-EAINODE-019
- EXT4-XATTR-006 += EXT4-EAINODE-019
- EXT4-XATTR-007 += EXT4-EAINODE-019
- EXT4-EAINODE-003 += EXT4-EAINODE-020
- EXT4-EAINODE-005 += EXT4-EAINODE-020
- EXT4-EAINODE-015 += EXT4-EAINODE-020
- EXT4-EAINODE-018 += EXT4-EAINODE-020
- EXT4-FASTCOMMIT-018 += EXT4-FASTCOMMIT-029
- EXT4-FASTCOMMIT-026 += EXT4-FASTCOMMIT-029
- EXT4-FASTCOMMIT-005 += EXT4-FASTCOMMIT-029
- EXT4-SYMLINK-001 += EXT4-FASTCOMMIT-029
- EXT4-SPECIAL-001 += EXT4-FASTCOMMIT-029
- EXT4-BLOCKMAP-001 += EXT4-FASTCOMMIT-029
- EXT4-EXTENTS-002 += EXT4-FASTCOMMIT-029
- EXT4-GROUPS-005 += EXT4-GROUPS-039
- EXT4-GROUPS-020 += EXT4-GROUPS-039
- EXT4-GROUPS-025 += EXT4-GROUPS-039
- EXT4-GROUPS-018 += EXT4-GROUPS-040
- EXT4-GROUPS-037 += EXT4-GROUPS-040
- EXT4-IFLAGS-013 += EXT4-INLINE-036
- EXT4-INLINE-002 += EXT4-INLINE-036
- EXT4-INLINE-009 += EXT4-INLINE-036
- EXT4-CRYPT-022 += EXT4-INLINE-036
- EXT4-EXTENTS-002 += EXT4-INLINE-036
- EXT4-INLINE-023 += EXT4-INLINE-037
- EXT4-INLINE-007 += EXT4-INLINE-037
- EXT4-BLOCKMAP-025 += EXT4-INLINE-037
- EXT4-BLOCKMAP-001 += EXT4-INLINE-037
- EXT4-EXTENTS-019 += EXT4-INLINE-037
- EXT4-INODE-028 += EXT4-INODE-038
- EXT4-CSUM-001 += EXT4-JOURNAL-032
- EXT4-CSUM-004 += EXT4-JOURNAL-033
- EXT4-JOURNAL-035 += EXT4-JOURNAL-034
- EXT4-JOURNAL-017 += EXT4-JOURNAL-034
- EXT4-CSUM-004 += EXT4-JOURNAL-034
- EXT4-JOURNAL-016 += EXT4-JOURNAL-035
- EXT4-JOURNAL-033 += EXT4-JOURNAL-055
- EXT4-JOURNAL-034 += EXT4-JOURNAL-055
- EXT4-CSUM-019 += EXT4-JOURNAL-055
- EXT4-SUPER-036 += EXT4-JOURNAL-055
- EXT4-JOURNAL-009 += EXT4-JOURNAL-056
- EXT4-JOURNAL-010 += EXT4-JOURNAL-056
- EXT4-JOURNAL-034 += EXT4-JOURNAL-056
- EXT4-JOURNAL-011 += EXT4-JOURNAL-056
- EXT4-JOURNAL-044 += EXT4-JOURNAL-057
- EXT4-IFLAGS-012 += EXT4-JOURNAL-057
- EXT4-CRYPT-017 += EXT4-JOURNAL-057
- EXT4-CRYPT-020 += EXT4-JOURNAL-057
- EXT4-SUPER-019 += EXT4-NAMES-018
- EXT4-SUPER-020 += EXT4-NAMES-018
- EXT4-SUPER-021 += EXT4-NAMES-018
- EXT4-CSUM-018 += EXT4-ORPHAN-012
- EXT4-CSUM-019 += EXT4-ORPHAN-012
- EXT4-SPECIALINO-009 += EXT4-QUOTA-001
- EXT4-GROUPS-005 += EXT4-RESIZE-021
- EXT4-GROUPS-006 += EXT4-RESIZE-021
- EXT4-GROUPS-007 += EXT4-RESIZE-021
- EXT4-RESIZE-001 += EXT4-RESIZE-021
- EXT4-RESIZE-009 += EXT4-RESIZE-021
- EXT4-BIGALLOC-005 += EXT4-RESIZE-022
- EXT4-RESIZE-001 += EXT4-RESIZE-022
- EXT4-RESIZE-004 += EXT4-RESIZE-022
- EXT4-STATE-006 += EXT4-STATE-026
- EXT4-SUPER-049 += EXT4-STATE-026
- EXT4-SUPER-054 += EXT4-SUPER-080
- EXT4-SUPER-055 += EXT4-SUPER-080
- EXT4-JOURNAL-001 += EXT4-SUPER-080
- EXT4-JOURNAL-009 += EXT4-SUPER-080
- EXT4-FASTCOMMIT-001 += EXT4-SUPER-080
- EXT4-BIGALLOC-001 += EXT4-SUPER-080
- EXT4-SYMLINK-001 += EXT4-SYMLINK-016
- EXT4-EXTENTS-001 += EXT4-SYMLINK-016
- EXT4-XATTR-024 += EXT4-XATTR-033
- EXT4-QUOTA-001 += EXT4-XATTR-033
(added 124)

## Conflicts and decisions

- EXT4-INODE-001|notes: v1.43.9:"Reader must not touch bytes 128+ and must not read i_extra_isize (__ext4_iget sets i_extr; v1.45.0:"Reader must not touch bytes 128+ and must not read i_extra_isize (__ext4_iget sets i_extr
  decision: "Reader must not touch bytes 128+ and must not read i_extra_isize (__ext4_iget sets i_extra_isize=0 when inode size is 1 - Two version readers (v1.43.9, v1.45.0) extended the same note with compatible facts; both sentences kept, no fact dropped.
- EXT4-RESIZE-006|notes: v1.41.3:"The 1.44.3 release notes record the fix in mke2fs (the last release that wrote the combin; v1.42.11:"The 1.44.3 release notes record the fix in mke2fs (the last release that wrote the combin; v1.43.9:"The 1.44.3 release notes record the fix in mke2fs (the last release that wrote the combin
  decision: "The 1.44.3 release notes record the fix in mke2fs (the last release that wrote the combination is 1.44.2); the 1.44.4 r - Three readers (v1.41.3, v1.42.11, v1.43.9) extended the same note. v1.43.9 gives the mechanism (initialize.c, mke2fs.c lines, 42e77d5d); v1.42.11 gives the lower bound (no writer through v1.42.11). The v1.41.3 sentence is the same fact as the v1.42.11 one and is not repeated. The v1.42.11 clause 'so the releases that wrote it are the ones before 1.40.9 and v1.43 through 1.44.2' is not kept: the before-1.40.9 half is not shown by a citation naming those releases.
- EXT4-SUPER-054|notes: v1.43.9:"Doc says the field is 'always zero', which is stale for filesystems made by e2fsprogs 1.4; v1.45.0:"Doc says the field is 'always zero', which is stale for filesystems made by e2fsprogs 1.4
  decision: "Doc says the field is 'always zero', which is stale for filesystems made by e2fsprogs 1.46.0 or later. Merged EXT4-BIGA - v1.43.9 and v1.45.0 readers extended the same note; the v1.43.9 text contains the v1.45.0 fact (s_overhead_blocks before v1.46.0, s_overhead_clusters from v1.46.0), so it is taken alone.
- EXT4-SUPER-067|notes: v1.43.9:"mke2fs warns if stripe_width is not a multiple of stride. Merged EXT4-GROUPS-032: same fi; v1.45.0:"mke2fs warns if stripe_width is not a multiple of stride. Merged EXT4-GROUPS-032: same fi
  decision: "mke2fs warns if stripe_width is not a multiple of stride. Merged EXT4-GROUPS-032: same fields (s_raid_stride, s_raid_st - v1.43.9 and v1.45.0 readers extended the same note with compatible facts; both kept (the v1.45.0 'above the block size / not a regular file' detail added to the v1.43.9 text).
- EXT4-XATTR-010|notes: v1.43.9:"Differs from the current hash only for names with high-bit bytes. Linux before v6.2-rc1 c; v1.45.0:"Differs from the current hash only for names with high-bit bytes. Linux before v6.2-rc1 c
  decision: "Differs from the current hash only for names with high-bit bytes. Linux before v6.2-rc1 computed the name hash with the - v1.43.9 and v1.45.0 readers extended the same note about the e2fsprogs side; both kept.
- EXT4-XATTR-010|written_by: v1.41.3:{"from": null, "to": "kernel v6.1; e2fsprogs v1.46.5", "option": null}; v2.6.28:{"from": "<= v2.6.28", "to": "v6.1", "option": null}
  decision: {"from": null, "option": null, "to": "v6.1"} - written_by.to must be a release string or null. v2.6.28 reader: from '<= v2.6.28', to v6.1 (kernel last release writing the signed variant: 3bc753c06dd0 first in v6.2-rc1). v1.41.3 reader: free text 'kernel v6.1; e2fsprogs v1.46.5' (not a release string; rejected). e2fsprogs wrote the signed variant up to v1.46.5 (38e98864 first in v1.46.6); that side is in notes, and `to` keeps the kernel release v6.1, the later of the two. `from` stays null: the cut-off-clamped `<= v2.6.28` start is not a release; the case's `since` carries it.
(conflicts between patches: 6; decisions applied in this run: 6)


## Tool outputs

### lint-catalog.py (exit 0)

```
0 problem(s)
```

### anchors/check_map.py (exit 0)

```
unmapped: 0
missing case: 0
no row: 0
extra row: 0
duplicate row: 0
1197 anchor items, 154 not-relevant, 817 cases
```

### coverage.py (exit 0)

```
# ext4 coverage log

Sources: linux v7.3, e2fsprogs v1.47.4, cache C:\Users\MichaelBisbjerg\.cache\corpus-src.

- Files in scope: 2013 (360259 lines). Test directories counted as units: 411.
- Cited (rows in cited.tsv): 361.
- Uncited (rows in uncited.tsv): 649 files or test directories, 128752 lines.
- Reading groups: 20 (lines per group: min 36, max 10000).
- Distinct cited paths matched: 373; citations counted: 4866.
- Cited paths that exist in the cache but are outside sources.json paths: 4.
- Unmatched references (not in scope, not in cache, or not a path): 974 distinct.
- Missing sources.json paths: none.

## Reconciliation

- cited files: 341 (230431 lines)
- uncited files: 258 (71280 lines)
- files inside cited test units: 75 in 20 units (1076 lines)
- files inside uncited test units: 1339 in 391 units (57472 lines)
- sum: 2013 files, 360259 lines; files in scope: 2013, 360259 lines
- rows: 361 cited + 649 uncited (unit rows stand for several files)
- files not reached by exactly one row: 0

## Pre-sort

- Anchor symbols: 537 identifiers from the item column, 49 struct names, 286 field names (16 bare field names skipped: block, count, dot, dotdot, entries, fake, flags, hash, inode, len, limit, name, nonce, salt, signature, version).
- Rows: 102 read (59725 lines), 547 triage (69027 lines), 21 directories with triage rows. Test-directory units are scanned over all their files and counted as one row.
- Block I/O names: __bread, __bread_gfp, __breadahead, __getblk, bdev_getblk, bh_submit_read, bio_add_page, blkdev_issue_discard, blkdev_issue_zeroout, ext4_bread, ext4_bread_batch, ext4_getblk, ext4_read_bh, ext4_read_bh_lock, ext4_read_bh_nowait, ext4_sb_bread, ext4_sb_bread_unmovable, io_channel_cache_readahead, io_channel_flush, io_channel_write_byte, lseek, lseek64, pread, pread64, pwrite, pwrite64, read_cache_folio, read_mapping_page, readahead, sb_bread, sb_bread_unmovable, sb_getblk, sb_getblk_gfp, sb_issue_discard, sb_issue_zeroout, submit_bh, submit_bio, submit_bio_wait; patterns ^(io_channel_(read|write)_blk\w*|ext2fs_(read|write)_\w+|\w*_?bread\w*)$

## Citation fixes

- citation-fixes.jsonl entries: 4, applied: 0.
- Case refs that name a directory: 0
- Directory names in anchor free text (not citations, ignored): 1; `fs/jbd2`

## Unmatched references: 4 lines, see work/coverage/coverage.log.md
uncited rows: 649; set aside in sources-skipped.tsv: 649; neither cited nor set aside: 0
```
# Run 4

- cases: 817 -> 837; records changed or added: 436
- patch files pending: BTN.patch.jsonl, CRYPT.patch.jsonl, DIR.patch.jsonl, EXTINL.patch.jsonl, INODE.patch.jsonl, INTEGRITY.patch.jsonl, JOURNAL.patch.jsonl, LAYOUT.patch.jsonl, STSPEC.patch.jsonl, SUPER.patch.jsonl, XATTR.patch.jsonl, v4.19.patch.jsonl, v5.15.patch.jsonl
- new ids: 20; retired now: 0; conflicts decided: 0
- ledger rows: 221 -> 221; ledger ops applied: 0
- invariant leads: 63

## Ops applied per area

Counts are ops read; the figure in brackets is how many changed the record.

| Area | set (changed) | append (changed) | new | retire |
|---|---|---|---|---|
| BTN | 31 (31) | 10 (10) | 1 | 0 |
| CRYPT | 58 (58) | 0 (0) | 1 | 0 |
| DIR | 41 (41) | 0 (0) | 0 | 0 |
| EXTINL | 53 (53) | 0 (0) | 1 | 0 |
| INODE | 74 (74) | 0 (0) | 4 | 0 |
| INTEGRITY | 104 (104) | 24 (22) | 0 | 0 |
| JOURNAL | 46 (46) | 23 (23) | 1 | 0 |
| LAYOUT | 70 (70) | 0 (0) | 1 | 0 |
| STSPEC | 44 (44) | 26 (26) | 3 | 0 |
| SUPER | 131 (129) | 0 (0) | 5 | 0 |
| XATTR | 21 (21) | 1 (1) | 1 | 0 |
| decisions | 1 (1) | 0 (0) | 0 | 0 |
| v4.19 | 2 (1) | 39 (39) | 1 | 0 |
| v5.15 | 3 (3) | 18 (18) | 1 | 0 |

## Out-of-scope past forms dropped (decisions.drop_form)

- DIR:38: skipped set NEW-SETTLE-DIR-001 supersedes
- DIR:39: set EXT4-HTREE-027 notes: mention of a dropped form replaced by text
- DIR:43: skipped new NEW-SETTLE-DIR-001 
- INODE:12: set EXT4-INODE-003 source: mention of a dropped form replaced by text
- INODE:15: skipped set NEW-SETTLE-INODE-001 supersedes
- INODE:16: set EXT4-INODE-003 notes: mention of a dropped form replaced by text
- INODE:76: skipped new NEW-SETTLE-INODE-001 
- INODE:77: new NEW-SETTLE-INODE-002 : mention of a dropped form replaced by text
- extra op from decisions: {"field": "supersedes", "id": "EXT4-INODE-003", "op": "set", "value": "NEW-SETTLE-INODE-002", "why": "decision: INODE-001 (24-byte form) is out of scope, so the 4-byte ext3-driver form is the direct p

## New cases

- NEW-SETTLE-BTN-001 -> EXT4-TIME-031 (BTN): Large inode: legacy pre-1970 time with the extra word all ones (64-bit kernels before the epoch-mask fix)
- NEW-SETTLE-CRYPT-001 -> EXT4-CASEFOLD-031 (CRYPT): Casefold name hash and comparison with Default_Ignorable_Code_Point characters kept (kernels v6.12-rc3 to v6.1
- NEW-SETTLE-EXTINL-001 -> EXT4-INLINE-038 (EXTINL): Past form: truncate beyond the inline capacity leaves INLINE_DATA_FL set with i_size above the inline area (be
- NEW-SETTLE-INODE-002 -> EXT4-INODE-039 (INODE): i_extra_isize 4 (large inode of the ext3-era struct: only i_extra_isize and i_pad1)
- NEW-SETTLE-INODE-003 -> EXT4-IFLAGS-020 (INODE): Flags inherited by new inodes: every parent flag except INDEX and EXTENTS (past form)
- NEW-SETTLE-INODE-004 -> EXT4-LINKS-009 (INODE): File with i_links_count at 32000 (EXT3_LINK_MAX, past form)
- NEW-SETTLE-INODE-005 -> EXT4-LINKS-010 (INODE): Directory with 31998 subdirectories (i_links_count 32000, past form)
- NEW-SETTLE-JOURNAL-001 -> EXT4-JOURNAL-058 (JOURNAL): Past form: 32-bit journal on a 64bit filesystem with fewer than 2^32 blocks (kernel through v3.4)
- NEW-SETTLE-LAYOUT-001 -> EXT4-SPECIALINO-028 (LAYOUT): Bad blocks given to mke2fs on a bigalloc filesystem marked at the wrong block (before e2fsprogs v1.45.5)
- NEW-SETTLE-STSPEC-001 -> EXT4-ORPHAN-022 (STSPEC): Orphan fast symlink with i_size 0 and the old target still in i_block (kernels before v4.13)
- NEW-SETTLE-STSPEC-002 -> EXT4-STATE-027 (STSPEC): Error with errors=remount-ro or abort: journal aborted with s_errno -EIO whatever the error (kernels up to v6.
- NEW-SETTLE-STSPEC-003 -> EXT4-STATE-028 (STSPEC): s_state EXT4_FC_REPLAY (0x20) left on disk by an interrupted e2fsck fast-commit replay
- NEW-SETTLE-SUPER-001 -> EXT4-FEATURES-015 (SUPER): Legacy compat bit exclude_bitmap (0x100, named snapshot_bitmap by e2fsprogs) set
- NEW-SETTLE-SUPER-002 -> EXT4-FEATURES-016 (SUPER): ro_compat replica (0x800) set
- NEW-SETTLE-SUPER-003 -> EXT4-SUPER-081 (SUPER): s_default_mount_opts bits nobarrier (0x100), block_validity (0x200), discard (0x400) and nodelalloc (0x800)
- NEW-SETTLE-SUPER-004 -> EXT4-SUPER-082 (SUPER): Never-used superblock snapshot fields (s_snapshot_inum, s_snapshot_id, s_snapshot_r_blocks_count, s_snapshot_l
- NEW-SETTLE-SUPER-005 -> EXT4-SUPER-083 (SUPER): Never-used superblock field s_lpf_ino with non-zero content
- NEW-SETTLE-XATTR-001 -> EXT4-XATTR-034 (XATTR): xattr block charged as one block in i_blocks on a bigalloc filesystem (before the cluster charge)
- NEW-Vv4.19-001 -> EXT4-CRYPT-041 (v4.19): encrypted directory with fscrypt context v1 and Speck128/256 modes (contents mode 7 XTS, filenames mode 8 CTS;
- NEW-Vv5.15-001 -> EXT4-FASTCOMMIT-030 (v5.15): Past form: EXT4_FC_TAG_INODE of an inline-data inode carries only 128 bytes plus i_extra_isize (the in-inode x

## since normalised

- EXT4-INODE-003: 'v2.6.25' -> '<= v2.6.28' (clamped to the cut-off)
- EXT4-INODE-015: 'e2fsprogs v1.41.0' -> '<= v2.6.28' (clamped to the cut-off)
- EXT4-INODE-023: 'v2.6.25' -> '<= v2.6.28' (clamped to the cut-off)
- EXT4-INODE-024: 'v2.6.25' -> '<= v2.6.28' (clamped to the cut-off)
- EXT4-INODE-028: 'v2.6.25' -> '<= v2.6.28' (clamped to the cut-off)
- EXT4-INODE-029: 'v2.6.25' -> '<= v2.6.28' (clamped to the cut-off)
- EXT4-LINKS-005: 'v2.6.23' -> '<= v2.6.28' (clamped to the cut-off)
- EXT4-LINKS-006: 'v2.6.23' -> '<= v2.6.28' (clamped to the cut-off)
- EXT4-LINKS-007: 'v2.6.23' -> '<= v2.6.28' (clamped to the cut-off)
- EXT4-LINKS-008: 'v2.6.23' -> '<= v2.6.28' (clamped to the cut-off)
- EXT4-OWNER-012: 'e2fsprogs v1.07' -> '<= v2.6.28' (clamped to the cut-off)

## supersedes / superseded_by direction

- ok EXT4-CASEFOLD-001 supersedes EXT4-CASEFOLD-018 (EXT4-CASEFOLD-018: written_by.to set)
- ok EXT4-CASEFOLD-023 supersedes EXT4-CASEFOLD-031 (EXT4-CASEFOLD-031: written_by.to set)
- ok EXT4-CRYPT-004 supersedes EXT4-CRYPT-005 (older since and the workers agree)
- ok EXT4-DIR-021 supersedes EXT4-DIR-022 (EXT4-DIR-022: written_by.to set)
- ok EXT4-DIR-007 supersedes EXT4-DIR-023 (EXT4-DIR-023: written_by.to set)
- ok EXT4-DIR-008 supersedes EXT4-DIR-024 (EXT4-DIR-024: written_by.to set)
- ok EXT4-DIR-005 supersedes EXT4-DIR-025 (EXT4-DIR-025: written_by.to set)
- ok EXT4-EAINODE-003 supersedes EXT4-EAINODE-009 (decision: XATTR worker log: EAINODE-009 (Lustre back-pointer form) is the past form, EAINODE-003 the current one (both workers' fields say so); the doc says 'for backward compatibility with older versions of this feature'; the since values (v4.13 / v4.14) do not order them.)
- ok EXT4-EXTENTS-027 supersedes EXT4-EXTENTS-030 (EXT4-EXTENTS-030: written_by.to set)
- ok EXT4-FASTCOMMIT-009 supersedes EXT4-FASTCOMMIT-027 (EXT4-FASTCOMMIT-027: written_by.to set)
- ok EXT4-FASTCOMMIT-026 supersedes EXT4-FASTCOMMIT-030 (EXT4-FASTCOMMIT-030: written_by.to set)
- ok EXT4-GROUPS-018 supersedes EXT4-GROUPS-037 (EXT4-GROUPS-037: written_by.to set)
- ok EXT4-GROUPS-037 supersedes EXT4-GROUPS-040 (workers agree on the direction (no written_by.to or since evidence))
- ok EXT4-HTREE-028 supersedes EXT4-HTREE-026 (EXT4-HTREE-026: written_by.to set)
- ok EXT4-HTREE-001 supersedes EXT4-HTREE-033 (EXT4-HTREE-033: written_by.to set)
- ok EXT4-IFLAGS-018 supersedes EXT4-IFLAGS-020 (EXT4-IFLAGS-020: written_by.to set)
- ok EXT4-INLINE-030 supersedes EXT4-INLINE-035 (EXT4-INLINE-035: written_by.to set)
- ok EXT4-INLINE-012 supersedes EXT4-INLINE-038 (EXT4-INLINE-038: written_by.to set)
- ok EXT4-INODE-002 supersedes EXT4-INODE-003 (EXT4-INODE-003: written_by.to set)
- ok EXT4-INODE-028 supersedes EXT4-INODE-038 (EXT4-INODE-038: written_by.to set)
- ok EXT4-INODE-003 supersedes EXT4-INODE-039 (workers agree on the direction (no written_by.to or since evidence))
- ok EXT4-JOURNAL-034 supersedes EXT4-JOURNAL-033 (EXT4-JOURNAL-033: written_by.to set)
- ok EXT4-JOURNAL-035 supersedes EXT4-JOURNAL-052 (EXT4-JOURNAL-052: written_by.to set)
- ok EXT4-JOURNAL-034 supersedes EXT4-JOURNAL-053 (EXT4-JOURNAL-053: written_by.to set)
- ok EXT4-JOURNAL-017 supersedes EXT4-JOURNAL-058 (EXT4-JOURNAL-058: written_by.to set)
- ok EXT4-LINKS-005 supersedes EXT4-LINKS-009 (EXT4-LINKS-009: written_by.to set)
- ok EXT4-LINKS-006 supersedes EXT4-LINKS-010 (EXT4-LINKS-010: written_by.to set)
- ok EXT4-NAMES-015 supersedes EXT4-NAMES-018 (EXT4-NAMES-018: written_by.to set)
- ok EXT4-ORPHAN-010 supersedes EXT4-ORPHAN-021 (EXT4-ORPHAN-021: written_by.to set)
- ok EXT4-ORPHAN-005 supersedes EXT4-ORPHAN-022 (EXT4-ORPHAN-022: written_by.to set)
- ok EXT4-OWNER-008 supersedes EXT4-OWNER-012 (EXT4-OWNER-012: written_by.to set)
- ok EXT4-QUOTA-001 supersedes EXT4-QUOTA-019 (EXT4-QUOTA-019: named a past form and the workers agree)
- ok EXT4-RESIZE-005 supersedes EXT4-RESIZE-006 (EXT4-RESIZE-006: written_by.to set)
- ok EXT4-RESIZE-010 supersedes EXT4-RESIZE-020 (EXT4-RESIZE-020: written_by.to set)
- ok EXT4-SPECIALINO-019 supersedes EXT4-SPECIALINO-020 (EXT4-SPECIALINO-020: written_by.to set)
- ok EXT4-SPECIALINO-021 supersedes EXT4-SPECIALINO-022 (EXT4-SPECIALINO-022: written_by.to set)
- ok EXT4-SPECIALINO-006 supersedes EXT4-SPECIALINO-028 (EXT4-SPECIALINO-028: written_by.to set)
- ok EXT4-STATE-007 supersedes EXT4-STATE-025 (EXT4-STATE-025: written_by.to set)
- ok EXT4-STATE-005 supersedes EXT4-STATE-026 (EXT4-STATE-026: written_by.to set)
- ok EXT4-STATE-009 supersedes EXT4-STATE-027 (EXT4-STATE-027: written_by.to set)
- ok EXT4-SUPER-019 supersedes EXT4-SUPER-021 (EXT4-SUPER-021: written_by.to set)
- ok EXT4-SUPER-020 supersedes EXT4-SUPER-021 (EXT4-SUPER-021: written_by.to set)
- ok EXT4-SUPER-055 supersedes EXT4-SUPER-054 (EXT4-SUPER-054: written_by.to set)
- ok EXT4-SUPER-073 supersedes EXT4-SUPER-079 (EXT4-SUPER-079: written_by.to set)
- ok EXT4-TIME-013 supersedes EXT4-TIME-015 (EXT4-TIME-015: written_by.to set)
- ok EXT4-TIME-015 supersedes EXT4-TIME-031 (older since (<= v2.6.28) and the workers agree)
- ok EXT4-XATTR-008 supersedes EXT4-XATTR-010 (EXT4-XATTR-010: written_by.to set)
- ok EXT4-XATTR-024 supersedes EXT4-XATTR-034 (EXT4-XATTR-034: written_by.to set)
- single-valued field: EXT4-JOURNAL-034 supersedes EXT4-JOURNAL-033 and EXT4-JOURNAL-053: only the first is a field link, EXT4-JOURNAL-053 is named in the notes of EXT4-JOURNAL-034
- single-valued field: EXT4-SUPER-021 is superseded by EXT4-SUPER-019 and EXT4-SUPER-020: only the first is recorded

## Reverse interacts_with links

- EXT4-CASEFOLD-003 += EXT4-CASEFOLD-031
- EXT4-CASEFOLD-006 += EXT4-CASEFOLD-031
- EXT4-CASEFOLD-007 += EXT4-CASEFOLD-031
- EXT4-CRYPT-005 += EXT4-CRYPT-041
- EXT4-CRYPT-016 += EXT4-CRYPT-041
- EXT4-FASTCOMMIT-026 += EXT4-FASTCOMMIT-030
- EXT4-FASTCOMMIT-018 += EXT4-FASTCOMMIT-030
- EXT4-FASTCOMMIT-029 += EXT4-FASTCOMMIT-030
- EXT4-SUPER-076 += EXT4-FEATURES-016
- EXT4-IFLAGS-018 += EXT4-IFLAGS-020
- EXT4-IFLAGS-011 += EXT4-IFLAGS-020
- EXT4-INLINE-011 += EXT4-INLINE-038
- EXT4-INLINE-012 += EXT4-INLINE-038
- EXT4-INODE-001 += EXT4-INODE-039
- EXT4-INODE-003 += EXT4-INODE-039
- EXT4-INODE-007 += EXT4-INODE-039
- EXT4-LINKS-005 += EXT4-LINKS-009
- EXT4-LINKS-006 += EXT4-LINKS-010
- EXT4-LINKS-004 += EXT4-LINKS-010
- EXT4-SYMLINK-001 += EXT4-ORPHAN-022
- EXT4-BIGALLOC-006 += EXT4-SPECIALINO-028
- EXT4-SPECIALINO-002 += EXT4-SPECIALINO-028
- EXT4-SPECIALINO-006 += EXT4-SPECIALINO-028
- EXT4-STATE-005 += EXT4-STATE-027
- EXT4-FASTCOMMIT-005 += EXT4-STATE-028
- EXT4-FEATURES-009 += EXT4-SUPER-082
- EXT4-TIME-013 += EXT4-TIME-031
- EXT4-TIME-015 += EXT4-TIME-031
- EXT4-BIGALLOC-001 += EXT4-XATTR-034
- EXT4-EAINODE-015 += EXT4-XATTR-034
- EXT4-EAINODE-016 += EXT4-XATTR-034
- EXT4-INODE-025 += EXT4-XATTR-034
- EXT4-SYMLINK-001 += EXT4-XATTR-034
- EXT4-SYMLINK-010 += EXT4-XATTR-034
- EXT4-SYMLINK-015 += EXT4-XATTR-034
- EXT4-XATTR-002 += EXT4-XATTR-034
- EXT4-XATTR-006 += EXT4-XATTR-034
- EXT4-XATTR-033 += EXT4-XATTR-034
(added 38)

## Conflicts and decisions

- EXT4-FEATURES-009|since: decision overrides a patch value that conflicts with the decided rule: "e2fsprogs v1.41.13" - After the SUPER split the case is ro_compat has_snapshot (0x80) only; replica (0x800) is the new FEATURES-016. CLAMP's v1.42.1 was the replica bit (991211f6). has_snapshot is reserved by 6d0ed678, first contained in v1.41.13 (git describe --contains in SUPER.log.md), and debugfs ssv can write the bit from then. Rule: earliest release that writes the form.
- EXT4-MMP-006|since: decision overrides a patch value that conflicts with the decided rule: "e2fsprogs v1.42" - The form is s_mmp_update_interval set to a custom value. The kernel only reads the field (git grep s_mmp_update_interval at v3.0: ext4.h declares it, mmp.c reads it with le16_to_cpu; no write), so the first writer is mke2fs/tune2fs -E mmp_update_interval from 0f5eba75, first contained in v1.42 (SUPER.log.md). CLAMP's kernel v3.0 (c5e06d101aaf) added MMP but not a writer of this field.
- EXT4-SUPER-054|notes: decision overrides a patch value that conflicts with the decided rule: "Doc says the field is 'always zero', which is stale for filesystems made by e2fsprogs 1.46.0 or later. Merged EXT4-BIGA - v1.43.9 and v1.45.0 readers extended the same note; the v1.43.9 text contains the v1.45.0 fact (s_overhead_blocks before v1.46.0, s_overhead_clusters from v1.46.0), so it is taken alone.
- EXT4-TIME-029|since: decision overrides a patch value that conflicts with the decided rule: "<= v2.6.28" - The case is the 32-bit low field with a zero _hi byte of s_mtime, s_wtime, s_lastcheck, s_mkfs_time. Every kernel writes the low fields (s_mkfs_time is in the ext4 header from bd81d8eec043, v2.6.19-rc2; the rest from 1da177e4c3f4) and the _hi bytes are reserved zeros before v4.19, so the bytes of this form are the same at v2.6.28. CLAMP set v4.19 because the _hi bytes appear then; that is the non-zero _hi byte, stated as a variant of this case (and in BTN's notes), not the base form. Rule: earliest release that writes the form.
- EXT4-XATTR-010|written_by: decision overrides a patch value that conflicts with the decided rule: {"from": null, "option": null, "to": "v6.1"} - written_by.to must be a release string or null. v2.6.28 reader: from '<= v2.6.28', to v6.1 (kernel last release writing the signed variant: 3bc753c06dd0 first in v6.2-rc1). v1.41.3 reader: free text 'kernel v6.1; e2fsprogs v1.46.5' (not a release string; rejected). e2fsprogs wrote the signed variant up to v1.46.5 (38e98864 first in v1.46.6); that side is in notes, and `to` keeps the kernel release v6.1, the later of the two. `from` stays null: the cut-off-clamped `<= v2.6.28` start is not a release; the case's `since` carries it.
(conflicts between patches: 0; decisions applied in this run: 5)
- same patch sets twice (last wins): EXT4-TIME-015.notes in BTN
- same patch sets twice (last wins): EXT4-IFLAGS-019.source in INODE
- same patch sets twice (last wins): EXT4-INODE-005.source in INODE
- same patch sets twice (last wins): EXT4-INODE-023.source in INODE
- same patch sets twice (last wins): EXT4-INODE-025.source in INODE
- same patch sets twice (last wins): EXT4-INODE-026.source in INODE
- same patch sets twice (last wins): EXT4-INODE-029.source in INODE
- same patch sets twice (last wins): EXT4-INODE-033.source in INODE
- same patch sets twice (last wins): EXT4-INODE-034.source in INODE
- same patch sets twice (last wins): EXT4-INODE-035.source in INODE
- same patch sets twice (last wins): EXT4-LINKS-005.source in INODE
- same patch sets twice (last wins): EXT4-LINKS-006.source in INODE
- same patch sets twice (last wins): EXT4-LINKS-008.source in INODE
- same patch sets twice (last wins): EXT4-OWNER-004.source in INODE
- same patch sets twice (last wins): EXT4-CSUM-022.notes in INTEGRITY
- same patch sets twice (last wins): EXT4-CSUM-024.notes in INTEGRITY
- same patch sets twice (last wins): EXT4-QUOTA-009.notes in INTEGRITY
- same patch sets twice (last wins): EXT4-QUOTA-013.notes in INTEGRITY
- same patch sets twice (last wins): EXT4-QUOTA-015.notes in INTEGRITY


## Tool outputs

### lint-catalog.py (exit 0)

```
0 problem(s)
```

### anchors/check_map.py (exit 0)

```
unmapped: 0
missing case: 0
no row: 0
extra row: 0
duplicate row: 0
1197 anchor items, 154 not-relevant, 837 cases
```

### coverage.py (exit 1)

```
# ext4 coverage log

Sources: linux v7.3, e2fsprogs v1.47.4, cache C:\Users\MichaelBisbjerg\.cache\corpus-src.

- Files in scope: 2013 (360259 lines). Test directories counted as units: 411.
- Cited (rows in cited.tsv): 361.
- Uncited (rows in uncited.tsv): 649 files or test directories, 128091 lines.
- Reading groups: 18 (lines per group: min 36, max 10000).
- Distinct cited paths matched: 373; citations counted: 5012.
- Cited paths that exist in the cache but are outside sources.json paths: 5.
- Unmatched references (not in scope, not in cache, or not a path): 1067 distinct.
- Missing sources.json paths: none.

## Reconciliation

- cited files: 340 (230247 lines)
- uncited files: 259 (71464 lines)
- files inside cited test units: 77 in 21 units (1921 lines)
- files inside uncited test units: 1337 in 390 units (56627 lines)
- sum: 2013 files, 360259 lines; files in scope: 2013, 360259 lines
- rows: 361 cited + 649 uncited (unit rows stand for several files)
- files not reached by exactly one row: 0

## Pre-sort

- Anchor symbols: 537 identifiers from the item column, 49 struct names, 286 field names (16 bare field names skipped: block, count, dot, dotdot, entries, fake, flags, hash, inode, len, limit, name, nonce, salt, signature, version).
- Rows: 103 read (59919 lines), 546 triage (68172 lines), 20 directories with triage rows. Test-directory units are scanned over all their files and counted as one row.
- Block I/O names: __bread, __bread_gfp, __breadahead, __getblk, bdev_getblk, bh_submit_read, bio_add_page, blkdev_issue_discard, blkdev_issue_zeroout, ext4_bread, ext4_bread_batch, ext4_getblk, ext4_read_bh, ext4_read_bh_lock, ext4_read_bh_nowait, ext4_sb_bread, ext4_sb_bread_unmovable, io_channel_cache_readahead, io_channel_flush, io_channel_write_byte, lseek, lseek64, pread, pread64, pwrite, pwrite64, read_cache_folio, read_mapping_page, readahead, sb_bread, sb_bread_unmovable, sb_getblk, sb_getblk_gfp, sb_issue_discard, sb_issue_zeroout, submit_bh, submit_bio, submit_bio_wait; patterns ^(io_channel_(read|write)_blk\w*|ext2fs_(read|write)_\w+|\w*_?bread\w*)$

## Citation fixes

- citation-fixes.jsonl entries: 4, applied: 0.
- Case refs that name a directory: 0
- Directory names in anchor free text (not citations, ignored): 1; `fs/jbd2`

## Unmatched references: 5 lines, see work/coverage/coverage.log.md
NOT SET ASIDE: [('e2fsprogs', 'debugfs/extent_inode.c'), ('e2fsprogs', 'e2fsck/emptydir.c')]
```
# Run 5

- cases: 837 -> 838; records changed or added: 87
- patch files pending: ROUND2PREP.patch.jsonl, v3.8.patch.jsonl, v6.12.patch.jsonl
- new ids: 1; retired now: 7; conflicts decided: 0
- ledger rows: 221 -> 221; ledger ops applied: 0
- invariant leads: 63

## Ops applied per area

Counts are ops read; the figure in brackets is how many changed the record.

| Area | set (changed) | append (changed) | new | retire |
|---|---|---|---|---|
| ROUND2PREP | 28 (28) | 3 (3) | 0 | 7 |
| decisions | 2 (1) | 0 (0) | 0 | 0 |
| v3.8 | 12 (12) | 62 (62) | 1 | 0 |
| v6.12 | 1 (1) | 17 (17) | 0 | 0 |

## Out-of-scope past forms dropped (decisions.drop_form)

- extra op from decisions: {"field": "supersedes", "id": "EXT4-INODE-003", "op": "set", "value": "NEW-SETTLE-INODE-002", "why": "decision: INODE-001 (24-byte form) is out of scope, so the 4-byte ext3-driver form is the direct p
- extra op from decisions: {"field": "written_by", "id": "EXT4-SUPER-079", "op": "set", "value": {"from": null, "option": null, "to": "v6.0"}, "why": "orchestrator override (merge run 4): the kernel's online resize (`update_bac

## New cases

- NEW-Vv3.8-001 -> EXT4-JOURNAL-059 (v3.8): Journal checksum v2 as written before v3.11: the tag checksum is `cpu_to_be32(crc32c)` truncated into the 16-b

## Retirements

- EXT4-DIR-022 (ROUND2PREP): out of scope: written only before the v2.6.28 / e2fsprogs v1.41.3 cut-off
- EXT4-DIR-025 (ROUND2PREP): out of scope: written only before the v2.6.28 / e2fsprogs v1.41.3 cut-off
- EXT4-HTREE-033 (ROUND2PREP): out of scope: written only before the v2.6.28 / e2fsprogs v1.41.3 cut-off
- EXT4-SPECIALINO-020 (ROUND2PREP): out of scope: written only before the v2.6.28 / e2fsprogs v1.41.3 cut-off
- EXT4-SPECIALINO-022 (ROUND2PREP): out of scope: written only before the v2.6.28 / e2fsprogs v1.41.3 cut-off
- EXT4-SPECIALINO-025 (ROUND2PREP): out of scope: written only before the v2.6.28 / e2fsprogs v1.41.3 cut-off
- EXT4-SUPER-021 (ROUND2PREP): out of scope: written only before the v2.6.28 / e2fsprogs v1.41.3 cut-off

## supersedes / superseded_by direction

- ok EXT4-CASEFOLD-001 supersedes EXT4-CASEFOLD-018 (EXT4-CASEFOLD-018: written_by.to set)
- ok EXT4-CASEFOLD-023 supersedes EXT4-CASEFOLD-031 (EXT4-CASEFOLD-031: written_by.to set)
- ok EXT4-CRYPT-004 supersedes EXT4-CRYPT-005 (older since and the workers agree)
- ok EXT4-DIR-007 supersedes EXT4-DIR-023 (EXT4-DIR-023: written_by.to set)
- ok EXT4-DIR-008 supersedes EXT4-DIR-024 (EXT4-DIR-024: written_by.to set)
- ok EXT4-EAINODE-003 supersedes EXT4-EAINODE-009 (decision: XATTR worker log: EAINODE-009 (Lustre back-pointer form) is the past form, EAINODE-003 the current one (both workers' fields say so); the doc says 'for backward compatibility with older versions of this feature'; the since values (v4.13 / v4.14) do not order them.)
- ok EXT4-EXTENTS-027 supersedes EXT4-EXTENTS-030 (EXT4-EXTENTS-030: written_by.to set)
- ok EXT4-FASTCOMMIT-009 supersedes EXT4-FASTCOMMIT-027 (EXT4-FASTCOMMIT-027: written_by.to set)
- ok EXT4-FASTCOMMIT-026 supersedes EXT4-FASTCOMMIT-030 (EXT4-FASTCOMMIT-030: written_by.to set)
- ok EXT4-GROUPS-018 supersedes EXT4-GROUPS-037 (EXT4-GROUPS-037: written_by.to set)
- ok EXT4-GROUPS-037 supersedes EXT4-GROUPS-040 (workers agree on the direction (no written_by.to or since evidence))
- ok EXT4-HTREE-028 supersedes EXT4-HTREE-026 (EXT4-HTREE-026: written_by.to set)
- ok EXT4-IFLAGS-018 supersedes EXT4-IFLAGS-020 (EXT4-IFLAGS-020: written_by.to set)
- ok EXT4-INLINE-030 supersedes EXT4-INLINE-035 (EXT4-INLINE-035: written_by.to set)
- ok EXT4-INLINE-012 supersedes EXT4-INLINE-038 (EXT4-INLINE-038: written_by.to set)
- ok EXT4-INODE-002 supersedes EXT4-INODE-003 (EXT4-INODE-003: written_by.to set)
- ok EXT4-INODE-028 supersedes EXT4-INODE-038 (EXT4-INODE-038: written_by.to set)
- ok EXT4-INODE-003 supersedes EXT4-INODE-039 (workers agree on the direction (no written_by.to or since evidence))
- ok EXT4-JOURNAL-034 supersedes EXT4-JOURNAL-033 (EXT4-JOURNAL-033: written_by.to set)
- ok EXT4-JOURNAL-035 supersedes EXT4-JOURNAL-052 (EXT4-JOURNAL-052: written_by.to set)
- ok EXT4-JOURNAL-017 supersedes EXT4-JOURNAL-058 (EXT4-JOURNAL-058: written_by.to set)
- ok EXT4-JOURNAL-033 supersedes EXT4-JOURNAL-059 (workers agree on the direction (no written_by.to or since evidence))
- ok EXT4-LINKS-005 supersedes EXT4-LINKS-009 (EXT4-LINKS-009: written_by.to set)
- ok EXT4-LINKS-006 supersedes EXT4-LINKS-010 (EXT4-LINKS-010: written_by.to set)
- ok EXT4-NAMES-015 supersedes EXT4-NAMES-018 (EXT4-NAMES-018: written_by.to set)
- ok EXT4-ORPHAN-010 supersedes EXT4-ORPHAN-021 (EXT4-ORPHAN-021: written_by.to set)
- ok EXT4-ORPHAN-005 supersedes EXT4-ORPHAN-022 (EXT4-ORPHAN-022: written_by.to set)
- ok EXT4-OWNER-008 supersedes EXT4-OWNER-012 (EXT4-OWNER-012: written_by.to set)
- ok EXT4-QUOTA-001 supersedes EXT4-QUOTA-019 (EXT4-QUOTA-019: named a past form and the workers agree)
- ok EXT4-RESIZE-005 supersedes EXT4-RESIZE-006 (EXT4-RESIZE-006: written_by.to set)
- ok EXT4-RESIZE-010 supersedes EXT4-RESIZE-020 (EXT4-RESIZE-020: written_by.to set)
- ok EXT4-SPECIALINO-006 supersedes EXT4-SPECIALINO-028 (EXT4-SPECIALINO-028: written_by.to set)
- ok EXT4-STATE-007 supersedes EXT4-STATE-025 (EXT4-STATE-025: written_by.to set)
- ok EXT4-STATE-005 supersedes EXT4-STATE-026 (EXT4-STATE-026: written_by.to set)
- ok EXT4-STATE-009 supersedes EXT4-STATE-027 (EXT4-STATE-027: written_by.to set)
- ok EXT4-SUPER-055 supersedes EXT4-SUPER-054 (EXT4-SUPER-054: written_by.to set)
- ok EXT4-SUPER-073 supersedes EXT4-SUPER-079 (EXT4-SUPER-079: written_by.to set)
- ok EXT4-TIME-013 supersedes EXT4-TIME-015 (EXT4-TIME-015: written_by.to set)
- ok EXT4-TIME-015 supersedes EXT4-TIME-031 (older since (<= v2.6.28) and the workers agree)
- ok EXT4-XATTR-008 supersedes EXT4-XATTR-010 (EXT4-XATTR-010: written_by.to set)
- ok EXT4-XATTR-024 supersedes EXT4-XATTR-034 (EXT4-XATTR-034: written_by.to set)

## Reverse interacts_with links

- EXT4-JOURNAL-033 += EXT4-JOURNAL-059
- EXT4-JOURNAL-052 += EXT4-JOURNAL-059
- EXT4-JOURNAL-053 += EXT4-JOURNAL-059
(added 3)

## Conflicts and decisions

(conflicts between patches: 0; decisions applied in this run: 0)


## Tool outputs

### lint-catalog.py (exit 0)

```
0 problem(s)
```

### anchors/check_map.py (exit 0)

```
unmapped: 0
missing case: 0
no row: 0
extra row: 0
duplicate row: 0
1197 anchor items, 154 not-relevant, 838 cases
```

### coverage.py (exit 0)

```
# ext4 coverage log

Sources: linux v7.3, e2fsprogs v1.47.4, cache C:\Users\MichaelBisbjerg\.cache\corpus-src.

- Files in scope: 2013 (360259 lines). Test directories counted as units: 411.
- Cited (rows in cited.tsv): 361.
- Uncited (rows in uncited.tsv): 649 files or test directories, 128091 lines.
- Reading groups: 18 (lines per group: min 36, max 10000).
- Distinct cited paths matched: 373; citations counted: 5083.
- Cited paths that exist in the cache but are outside sources.json paths: 5.
- Unmatched references (not in scope, not in cache, or not a path): 1084 distinct.
- Missing sources.json paths: none.

## Reconciliation

- cited files: 340 (230247 lines)
- uncited files: 259 (71464 lines)
- files inside cited test units: 77 in 21 units (1921 lines)
- files inside uncited test units: 1337 in 390 units (56627 lines)
- sum: 2013 files, 360259 lines; files in scope: 2013, 360259 lines
- rows: 361 cited + 649 uncited (unit rows stand for several files)
- files not reached by exactly one row: 0

## Pre-sort

- Anchor symbols: 537 identifiers from the item column, 49 struct names, 286 field names (16 bare field names skipped: block, count, dot, dotdot, entries, fake, flags, hash, inode, len, limit, name, nonce, salt, signature, version).
- Rows: 103 read (59919 lines), 546 triage (68172 lines), 20 directories with triage rows. Test-directory units are scanned over all their files and counted as one row.
- Block I/O names: __bread, __bread_gfp, __breadahead, __getblk, bdev_getblk, bh_submit_read, bio_add_page, blkdev_issue_discard, blkdev_issue_zeroout, ext4_bread, ext4_bread_batch, ext4_getblk, ext4_read_bh, ext4_read_bh_lock, ext4_read_bh_nowait, ext4_sb_bread, ext4_sb_bread_unmovable, io_channel_cache_readahead, io_channel_flush, io_channel_write_byte, lseek, lseek64, pread, pread64, pwrite, pwrite64, read_cache_folio, read_mapping_page, readahead, sb_bread, sb_bread_unmovable, sb_getblk, sb_getblk_gfp, sb_issue_discard, sb_issue_zeroout, submit_bh, submit_bio, submit_bio_wait; patterns ^(io_channel_(read|write)_blk\w*|ext2fs_(read|write)_\w+|\w*_?bread\w*)$

## Citation fixes

- citation-fixes.jsonl entries: 4, applied: 0.
- Case refs that name a directory: 0
- Directory names in anchor free text (not citations, ignored): 1; `fs/jbd2`

## Unmatched references: 4 lines, see work/coverage/coverage.log.md
uncited rows: 649; set aside in sources-skipped.tsv: 649; neither cited nor set aside: 0
```
# Run 6

- cases: 838 -> 841; records changed or added: 77
- patch files pending: R2-CILS.patch.jsonl, R2-ITEI.patch.jsonl, R2-JSD.patch.jsonl, R2-XNS.patch.jsonl, v3.16-delta.patch.jsonl
- new ids: 3; retired now: 4; conflicts decided: 0
- ledger rows: 221 -> 221; ledger ops applied: 0
- invariant leads: 63

## Ops applied per area

Counts are ops read; the figure in brackets is how many changed the record.

| Area | set (changed) | append (changed) | new | retire |
|---|---|---|---|---|
| R2-CILS | 31 (31) | 9 (9) | 1 | 4 |
| R2-ITEI | 20 (20) | 0 (0) | 1 | 0 |
| R2-JSD | 26 (26) | 0 (0) | 0 | 0 |
| R2-XNS | 20 (19) | 0 (0) | 1 | 0 |
| decisions | 2 (0) | 0 (0) | 0 | 0 |
| v3.16-delta | 0 (0) | 12 (12) | 0 | 0 |

## Out-of-scope past forms dropped (decisions.drop_form)

- extra op from decisions: {"field": "supersedes", "id": "EXT4-INODE-003", "op": "set", "value": "NEW-SETTLE-INODE-002", "why": "decision: INODE-001 (24-byte form) is out of scope, so the 4-byte ext3-driver form is the direct p
- extra op from decisions: {"field": "written_by", "id": "EXT4-SUPER-079", "op": "set", "value": {"from": null, "option": null, "to": "v6.0"}, "why": "orchestrator override (merge run 4): the kernel's online resize (`update_bac

## New cases

- NEW-SETTLE-CILS-001 -> EXT4-CRYPT-042 (R2-CILS): encrypt feature bit set with s_encrypt_algos all zero, set by the kernel on a read-write test_dummy_encryption
- NEW-SETTLE-ITEI-001 -> EXT4-INLINE-039 (R2-ITEI): Past form: regular file created under a DAX-flagged directory on an inline_data filesystem is inline and carri
- NEW-SETTLE-XNS-001 -> EXT4-EAINODE-021 (R2-XNS): EA inode on an inode without i_atime_extra, hash with bit 31 set: kernels before v5.4 store the whole 32-bit h

## Retirements

- EXT4-FEATURES-015 (R2-CILS): defined, never written by kernel or e2fsprogs (manual debugfs pokes do not count)
- EXT4-FEATURES-016 (R2-CILS): defined, never written by kernel or e2fsprogs (manual debugfs pokes do not count)
- EXT4-SUPER-082 (R2-CILS): defined, never written by kernel or e2fsprogs (manual debugfs pokes do not count)
- EXT4-SUPER-083 (R2-CILS): defined, never written by kernel or e2fsprogs (manual debugfs pokes do not count)

## supersedes / superseded_by direction

- ok EXT4-CASEFOLD-001 supersedes EXT4-CASEFOLD-018 (EXT4-CASEFOLD-018: written_by.to set)
- ok EXT4-CASEFOLD-023 supersedes EXT4-CASEFOLD-031 (EXT4-CASEFOLD-031: written_by.to set)
- ok EXT4-CRYPT-004 supersedes EXT4-CRYPT-005 (older since and the workers agree)
- ok EXT4-CRYPT-001 supersedes EXT4-CRYPT-042 (EXT4-CRYPT-042: written_by.to set)
- ok EXT4-DIR-007 supersedes EXT4-DIR-023 (EXT4-DIR-023: written_by.to set)
- ok EXT4-DIR-008 supersedes EXT4-DIR-024 (EXT4-DIR-024: written_by.to set)
- ok EXT4-EAINODE-003 supersedes EXT4-EAINODE-009 (decision: XATTR worker log: EAINODE-009 (Lustre back-pointer form) is the past form, EAINODE-003 the current one (both workers' fields say so); the doc says 'for backward compatibility with older versions of this feature'; the since values (v4.13 / v4.14) do not order them.)
- ok EXT4-EAINODE-013 supersedes EXT4-EAINODE-021 (EXT4-EAINODE-021: written_by.to set)
- ok EXT4-EXTENTS-027 supersedes EXT4-EXTENTS-030 (EXT4-EXTENTS-030: written_by.to set)
- ok EXT4-FASTCOMMIT-009 supersedes EXT4-FASTCOMMIT-027 (EXT4-FASTCOMMIT-027: written_by.to set)
- ok EXT4-FASTCOMMIT-026 supersedes EXT4-FASTCOMMIT-030 (EXT4-FASTCOMMIT-030: written_by.to set)
- ok EXT4-GROUPS-018 supersedes EXT4-GROUPS-037 (EXT4-GROUPS-037: written_by.to set)
- ok EXT4-GROUPS-037 supersedes EXT4-GROUPS-040 (workers agree on the direction (no written_by.to or since evidence))
- ok EXT4-HTREE-028 supersedes EXT4-HTREE-026 (EXT4-HTREE-026: written_by.to set)
- ok EXT4-IFLAGS-018 supersedes EXT4-IFLAGS-020 (EXT4-IFLAGS-020: written_by.to set)
- ok EXT4-INLINE-030 supersedes EXT4-INLINE-035 (EXT4-INLINE-035: written_by.to set)
- ok EXT4-INLINE-012 supersedes EXT4-INLINE-038 (EXT4-INLINE-038: written_by.to set)
- ok EXT4-INLINE-036 supersedes EXT4-INLINE-039 (EXT4-INLINE-039: written_by.to set)
- ok EXT4-INODE-002 supersedes EXT4-INODE-003 (EXT4-INODE-003: written_by.to set)
- ok EXT4-INODE-028 supersedes EXT4-INODE-038 (EXT4-INODE-038: written_by.to set)
- ok EXT4-INODE-003 supersedes EXT4-INODE-039 (workers agree on the direction (no written_by.to or since evidence))
- ok EXT4-JOURNAL-034 supersedes EXT4-JOURNAL-033 (EXT4-JOURNAL-033: written_by.to set)
- ok EXT4-JOURNAL-035 supersedes EXT4-JOURNAL-052 (EXT4-JOURNAL-052: written_by.to set)
- ok EXT4-JOURNAL-017 supersedes EXT4-JOURNAL-058 (EXT4-JOURNAL-058: written_by.to set)
- ok EXT4-JOURNAL-033 supersedes EXT4-JOURNAL-059 (older since and the workers agree)
- ok EXT4-LINKS-005 supersedes EXT4-LINKS-009 (EXT4-LINKS-009: written_by.to set)
- ok EXT4-LINKS-006 supersedes EXT4-LINKS-010 (EXT4-LINKS-010: written_by.to set)
- ok EXT4-NAMES-015 supersedes EXT4-NAMES-018 (EXT4-NAMES-018: written_by.to set)
- ok EXT4-ORPHAN-010 supersedes EXT4-ORPHAN-021 (EXT4-ORPHAN-021: written_by.to set)
- ok EXT4-ORPHAN-005 supersedes EXT4-ORPHAN-022 (EXT4-ORPHAN-022: written_by.to set)
- ok EXT4-OWNER-008 supersedes EXT4-OWNER-012 (EXT4-OWNER-012: written_by.to set)
- ok EXT4-QUOTA-001 supersedes EXT4-QUOTA-019 (EXT4-QUOTA-019: named a past form and the workers agree)
- ok EXT4-RESIZE-005 supersedes EXT4-RESIZE-006 (EXT4-RESIZE-006: written_by.to set)
- ok EXT4-RESIZE-010 supersedes EXT4-RESIZE-020 (EXT4-RESIZE-020: written_by.to set)
- ok EXT4-SPECIALINO-006 supersedes EXT4-SPECIALINO-028 (EXT4-SPECIALINO-028: written_by.to set)
- ok EXT4-STATE-007 supersedes EXT4-STATE-025 (EXT4-STATE-025: written_by.to set)
- ok EXT4-STATE-005 supersedes EXT4-STATE-026 (EXT4-STATE-026: written_by.to set)
- ok EXT4-STATE-009 supersedes EXT4-STATE-027 (EXT4-STATE-027: written_by.to set)
- ok EXT4-SUPER-055 supersedes EXT4-SUPER-054 (EXT4-SUPER-054: written_by.to set)
- ok EXT4-SUPER-073 supersedes EXT4-SUPER-079 (EXT4-SUPER-079: written_by.to set)
- ok EXT4-TIME-013 supersedes EXT4-TIME-015 (EXT4-TIME-015: written_by.to set)
- ok EXT4-TIME-015 supersedes EXT4-TIME-031 (older since (<= v2.6.28) and the workers agree)
- ok EXT4-XATTR-008 supersedes EXT4-XATTR-010 (EXT4-XATTR-010: written_by.to set)
- ok EXT4-XATTR-024 supersedes EXT4-XATTR-034 (EXT4-XATTR-034: written_by.to set)

## Reverse interacts_with links

- EXT4-EAINODE-003 += EXT4-EAINODE-021
- EXT4-EAINODE-013 += EXT4-EAINODE-021
- EXT4-EAINODE-014 += EXT4-EAINODE-021
- EXT4-TIME-001 += EXT4-EAINODE-021
- EXT4-TIME-017 += EXT4-EAINODE-021
- EXT4-INLINE-036 += EXT4-INLINE-039
- EXT4-IFLAGS-013 += EXT4-INLINE-039
(added 7)

## Conflicts and decisions

- EXT4-XATTR-010|notes: decision overrides a patch value that conflicts with the decided rule: "Differs from the current hash only for names with high-bit bytes. Linux before v6.2-rc1 computed the name hash with the - v1.43.9 and v1.45.0 readers extended the same note about the e2fsprogs side; both kept.
(conflicts between patches: 0; decisions applied in this run: 1)


## Tool outputs

### lint-catalog.py (exit 0)

```
0 problem(s)
```

### anchors/check_map.py (exit 0)

```
unmapped: 0
missing case: 0
no row: 0
extra row: 0
duplicate row: 0
1197 anchor items, 154 not-relevant, 841 cases
```

### coverage.py (exit 1)

```
# ext4 coverage log

Sources: linux v7.3, e2fsprogs v1.47.4, cache C:\Users\MichaelBisbjerg\.cache\corpus-src.

- Files in scope: 2013 (360259 lines). Test directories counted as units: 411.
- Cited (rows in cited.tsv): 359.
- Uncited (rows in uncited.tsv): 651 files or test directories, 128405 lines.
- Reading groups: 18 (lines per group: min 36, max 10000).
- Distinct cited paths matched: 372; citations counted: 5104.
- Cited paths that exist in the cache but are outside sources.json paths: 5.
- Unmatched references (not in scope, not in cache, or not a path): 1105 distinct.
- Missing sources.json paths: none.

## Reconciliation

- cited files: 339 (229945 lines)
- uncited files: 260 (71766 lines)
- files inside cited test units: 74 in 20 units (1909 lines)
- files inside uncited test units: 1340 in 391 units (56639 lines)
- sum: 2013 files, 360259 lines; files in scope: 2013, 360259 lines
- rows: 359 cited + 651 uncited (unit rows stand for several files)
- files not reached by exactly one row: 0

## Pre-sort

- Anchor symbols: 537 identifiers from the item column, 49 struct names, 286 field names (16 bare field names skipped: block, count, dot, dotdot, entries, fake, flags, hash, inode, len, limit, name, nonce, salt, signature, version).
- Rows: 104 read (60221 lines), 547 triage (68184 lines), 20 directories with triage rows. Test-directory units are scanned over all their files and counted as one row.
- Block I/O names: __bread, __bread_gfp, __breadahead, __getblk, bdev_getblk, bh_submit_read, bio_add_page, blkdev_issue_discard, blkdev_issue_zeroout, ext4_bread, ext4_bread_batch, ext4_getblk, ext4_read_bh, ext4_read_bh_lock, ext4_read_bh_nowait, ext4_sb_bread, ext4_sb_bread_unmovable, io_channel_cache_readahead, io_channel_flush, io_channel_write_byte, lseek, lseek64, pread, pread64, pwrite, pwrite64, read_cache_folio, read_mapping_page, readahead, sb_bread, sb_bread_unmovable, sb_getblk, sb_getblk_gfp, sb_issue_discard, sb_issue_zeroout, submit_bh, submit_bio, submit_bio_wait; patterns ^(io_channel_(read|write)_blk\w*|ext2fs_(read|write)_\w+|\w*_?bread\w*)$

## Citation fixes

- citation-fixes.jsonl entries: 4, applied: 0.
- Case refs that name a directory: 1; `EXT4-CRYPT-006: fs/ext4: no fscrypt (no `fscrypt`, `ENCRYPT` or crypto context code in fs/ext4 or include/linux/jbd2.h; no fs/crypto directory); bit 0x800 is EXT4_ECOMPR_FL (ext4.h:393)`
- Directory names in anchor free text (not citations, ignored): 1; `fs/jbd2`

## Unmatched references: 5 lines, see work/coverage/coverage.log.md
NOT SET ASIDE: [('e2fsprogs', 'doc/RelNotes/v1.36.txt')]
```
# Run 7

- cases: 841 -> 841; records changed or added: 131
- patch files pending: WRITER.patch.jsonl, WRITER-verify.patch.jsonl, v5.10.patch.jsonl
- new ids: 0; retired now: 37; conflicts decided: 0
- ledger rows: 221 -> 221; ledger ops applied: 0
- invariant leads: 73

## Ops applied per area

Counts are ops read; the figure in brackets is how many changed the record.

| Area | set (changed) | append (changed) | new | retire |
|---|---|---|---|---|
| WRITER | 72 (72) | 59 (59) | 0 | 37 |
| WRITER-verify | 23 (17) | 21 (21) | 0 | 0 |
| decisions | 2 (0) | 0 (0) | 0 | 0 |
| v5.10 | 4 (4) | 27 (27) | 0 | 0 |

## Out-of-scope past forms dropped (decisions.drop_form)

- extra op from decisions: {"field": "supersedes", "id": "EXT4-INODE-003", "op": "set", "value": "NEW-SETTLE-INODE-002", "why": "decision: INODE-001 (24-byte form) is out of scope, so the 4-byte ext3-driver form is the direct p
- extra op from decisions: {"field": "written_by", "id": "EXT4-SUPER-079", "op": "set", "value": {"from": null, "option": null, "to": "v6.0"}, "why": "orchestrator override (merge run 4): the kernel's online resize (`update_bac

## Skipped ops (decisions.skip_ops)

- WRITER:104: retire EXT4-BLOCKMAP-022 : WRITER-verify: chattr -e (ext4_ind_migrate, v3.10) converts an extent file to a block map, then resize2fs grows the filesystem past 2^32 blo
- WRITER:116: retire EXT4-INODE-011 : WRITER-verify: mount option debug_want_extra_isize=N (v4.11) accepts any even N >= 4, so i_extra_isize 6 is written; writer found for the no
- WRITER:120: retire EXT4-JOURNAL-040 : WRITER-verify: -o data=writeback,journal_async_commit submits the commit record before the logged blocks are on disk (jbd2_journal_commit_tr
- WRITER:121: retire EXT4-SUPER-004 : WRITER-verify: kernel ioctl EXT4_IOC_SET_TUNE_SB_PARAM (v6.18) ORs feature bits into s_feature_* without ext4_update_dynamic_rev; writer fou
- WRITER:127: retire EXT4-OWNER-005 : WRITER-verify: mke2fs -E root_owner=4294967295:4294967295 (e2fsprogs v1.42.8) stores 0xFFFFFFFF in inode 2 with no range check; writer found
- WRITER:165: set EXT4-SUPER-004 interacts_with: WRITER-verify restores interacts_with [EXT4-FEATURES-001]; the case stays live (WRITER-verify.patch sets it again; only the WRITER op is ski

## Retirements

- EXT4-BITMAPS-011 (WRITER): no automatic writer: see invariants (EXT4-INV-GROUPS-011)
- EXT4-CSUM-006 (WRITER): no automatic writer: see invariants (EXT4-INV-SUPER-029)
- EXT4-CSUM-021 (WRITER): no automatic writer: see invariants (EXT4-INV-SUPER-031)
- EXT4-CSUM-022 (WRITER): no automatic writer: see invariants (EXT4-INV-SUPER-032, EXT4-INV-GROUPS-006, EXT4-INV-INODE-005, EXT4-INV-DIR-029)
- EXT4-EAINODE-009 (WRITER): no automatic writer: see invariants (EXT4-INV-XATTR-036, EXT4-INV-XATTR-016)
- EXT4-EXTENTS-009 (WRITER): no automatic writer: see invariants (EXT4-INV-EXTENTS-005, EXT4-INV-EXTENTS-006)
- EXT4-EXTENTS-010 (WRITER): no automatic writer: see invariants (EXT4-INV-EXTENTS-005, EXT4-INV-EXTENTS-006)
- EXT4-FEATURES-003 (WRITER): no automatic writer: see invariants (EXT4-INV-SUPER-026)
- EXT4-FEATURES-004 (WRITER): no automatic writer: see invariants (EXT4-INV-SUPER-025)
- EXT4-FEATURES-005 (WRITER): no automatic writer: see invariants (EXT4-INV-SUPER-024)
- EXT4-FEATURES-007 (WRITER): no automatic writer: see invariants (EXT4-INV-SUPER-026)
- EXT4-GROUPS-036 (WRITER): no automatic writer: see invariants (EXT4-INV-SUPER-005)
- EXT4-INODE-014 (WRITER): no automatic writer: see invariants (EXT4-INV-SUPER-036)
- EXT4-INODE-020 (WRITER): no automatic writer: see invariants (EXT4-INV-INODE-029)
- EXT4-JOURNAL-022 (WRITER): no automatic writer: see invariants (EXT4-INV-JOURNAL-028)
- EXT4-SUPER-005 (WRITER): no automatic writer: see invariants (EXT4-INV-SUPER-021)
- EXT4-SUPER-007 (WRITER): no automatic writer: see invariants (EXT4-INV-SUPER-022)
- EXT4-BLOCKMAP-016 (WRITER): no automatic writer: see invariants
- EXT4-INODE-037 (WRITER): no automatic writer: see invariants
- EXT4-MMP-005 (WRITER): no automatic writer: see invariants
- EXT4-STATE-013 (WRITER): no automatic writer: see invariants
- EXT4-SUPER-022 (WRITER): no automatic writer: see invariants
- EXT4-SUPER-025 (WRITER): no automatic writer: see invariants
- EXT4-SUPER-059 (WRITER): no automatic writer: see invariants
- EXT4-TIME-007 (WRITER): no automatic writer: see invariants
- EXT4-FEATURES-006 (WRITER): defined, never written by kernel or e2fsprogs (manual debugfs pokes do not count)
- EXT4-FEATURES-008 (WRITER): defined, never written by kernel or e2fsprogs (manual debugfs pokes do not count)
- EXT4-FEATURES-009 (WRITER): defined, never written by kernel or e2fsprogs (manual debugfs pokes do not count)
- EXT4-FEATURES-012 (WRITER): defined, never written by kernel or e2fsprogs (manual debugfs pokes do not count)
- EXT4-FEATURES-013 (WRITER): defined, never written by kernel or e2fsprogs (manual debugfs pokes do not count)
- EXT4-IFLAGS-014 (WRITER): defined, never written by kernel or e2fsprogs (manual debugfs pokes do not count)
- EXT4-IFLAGS-015 (WRITER): defined, never written by kernel or e2fsprogs (manual debugfs pokes do not count)
- EXT4-IFLAGS-019 (WRITER): defined, never written by kernel or e2fsprogs (manual debugfs pokes do not count)
- EXT4-INODE-031 (WRITER): defined, never written by kernel or e2fsprogs (manual debugfs pokes do not count)
- EXT4-INODE-032 (WRITER): defined, never written by kernel or e2fsprogs (manual debugfs pokes do not count)
- EXT4-SUPER-008 (WRITER): defined, never written by kernel or e2fsprogs (manual debugfs pokes do not count)
- EXT4-SUPER-076 (WRITER): defined, never written by kernel or e2fsprogs (manual debugfs pokes do not count)

## References to retired cases

- EXT4-BITMAPS-003.interacts_with: removed EXT4-BITMAPS-011
- EXT4-BITMAPS-006.interacts_with: removed EXT4-BITMAPS-011
- EXT4-CSUM-002.interacts_with: removed EXT4-CSUM-006
- EXT4-CSUM-004.interacts_with: removed EXT4-CSUM-006
- EXT4-CSUM-004.interacts_with: removed EXT4-CSUM-021
- EXT4-CSUM-005.interacts_with: removed EXT4-GROUPS-036
- EXT4-CSUM-009.interacts_with: removed EXT4-CSUM-022
- EXT4-CSUM-010.interacts_with: removed EXT4-INODE-037
- EXT4-EXTENTS-005.interacts_with: removed EXT4-EXTENTS-010
- EXT4-FASTCOMMIT-005.interacts_with: removed EXT4-STATE-013
- EXT4-GROUPS-008.interacts_with: removed EXT4-SUPER-059
- EXT4-GROUPS-009.interacts_with: removed EXT4-GROUPS-036
- EXT4-GROUPS-009.interacts_with: removed EXT4-SUPER-059
- EXT4-GROUPS-012.interacts_with: removed EXT4-SUPER-059
- EXT4-HTREE-006.interacts_with: removed EXT4-SUPER-022
- EXT4-HTREE-006.interacts_with: removed EXT4-SUPER-025
- EXT4-HTREE-007.interacts_with: removed EXT4-SUPER-022
- EXT4-HTREE-007.interacts_with: removed EXT4-SUPER-025
- EXT4-HTREE-008.interacts_with: removed EXT4-SUPER-022
- EXT4-HTREE-008.interacts_with: removed EXT4-SUPER-025
- EXT4-HTREE-023.interacts_with: removed EXT4-INODE-020
- EXT4-INLINE-018.interacts_with: removed EXT4-INODE-037
- EXT4-INODE-007.interacts_with: removed EXT4-INODE-037
- EXT4-MMP-001.excludes: removed EXT4-MMP-005
- EXT4-MMP-002.excludes: removed EXT4-MMP-005
- EXT4-MMP-003.excludes: removed EXT4-MMP-005
- EXT4-MMP-004.excludes: removed EXT4-MMP-005
- EXT4-OWNER-002.interacts_with: removed EXT4-INODE-031
- EXT4-SPECIALINO-011.interacts_with: removed EXT4-SUPER-005
- EXT4-SPECIALINO-011.interacts_with: removed EXT4-SUPER-076
- EXT4-STATE-003.interacts_with: removed EXT4-JOURNAL-022
- EXT4-STATE-005.interacts_with: removed EXT4-CSUM-022
- EXT4-STATE-028.interacts_with: removed EXT4-STATE-013
- EXT4-SUPER-010.interacts_with: removed EXT4-INODE-031
- EXT4-SUPER-060.interacts_with: removed EXT4-GROUPS-036
- EXT4-SUPER-060.excludes: removed EXT4-SUPER-059
- EXT4-SUPER-061.interacts_with: removed EXT4-GROUPS-036
- EXT4-SUPER-061.excludes: removed EXT4-SUPER-059
- EXT4-SUPER-063.interacts_with: removed EXT4-SUPER-059
- EXT4-SUPER-066.interacts_with: removed EXT4-GROUPS-036
- EXT4-TIME-021.interacts_with: removed EXT4-INODE-037
- EXT4-XATTR-001.interacts_with: removed EXT4-INODE-037

## supersedes / superseded_by direction

- ok EXT4-CASEFOLD-001 supersedes EXT4-CASEFOLD-018 (EXT4-CASEFOLD-018: written_by.to set)
- ok EXT4-CASEFOLD-023 supersedes EXT4-CASEFOLD-031 (EXT4-CASEFOLD-031: written_by.to set)
- ok EXT4-CRYPT-004 supersedes EXT4-CRYPT-005 (older since and the workers agree)
- ok EXT4-CRYPT-001 supersedes EXT4-CRYPT-042 (EXT4-CRYPT-042: written_by.to set)
- ok EXT4-DIR-007 supersedes EXT4-DIR-023 (EXT4-DIR-023: written_by.to set)
- ok EXT4-DIR-008 supersedes EXT4-DIR-024 (EXT4-DIR-024: written_by.to set)
- ok EXT4-EAINODE-013 supersedes EXT4-EAINODE-021 (EXT4-EAINODE-021: written_by.to set)
- ok EXT4-EXTENTS-027 supersedes EXT4-EXTENTS-030 (EXT4-EXTENTS-030: written_by.to set)
- ok EXT4-FASTCOMMIT-009 supersedes EXT4-FASTCOMMIT-027 (EXT4-FASTCOMMIT-027: written_by.to set)
- ok EXT4-FASTCOMMIT-026 supersedes EXT4-FASTCOMMIT-030 (EXT4-FASTCOMMIT-030: written_by.to set)
- ok EXT4-GROUPS-018 supersedes EXT4-GROUPS-037 (EXT4-GROUPS-037: written_by.to set)
- ok EXT4-GROUPS-037 supersedes EXT4-GROUPS-040 (workers agree on the direction (no written_by.to or since evidence))
- ok EXT4-HTREE-028 supersedes EXT4-HTREE-026 (EXT4-HTREE-026: written_by.to set)
- ok EXT4-IFLAGS-018 supersedes EXT4-IFLAGS-020 (EXT4-IFLAGS-020: written_by.to set)
- ok EXT4-INLINE-030 supersedes EXT4-INLINE-035 (EXT4-INLINE-035: written_by.to set)
- ok EXT4-INLINE-012 supersedes EXT4-INLINE-038 (EXT4-INLINE-038: written_by.to set)
- ok EXT4-INLINE-036 supersedes EXT4-INLINE-039 (EXT4-INLINE-039: written_by.to set)
- ok EXT4-INODE-002 supersedes EXT4-INODE-003 (EXT4-INODE-003: written_by.to set)
- ok EXT4-INODE-028 supersedes EXT4-INODE-038 (EXT4-INODE-038: written_by.to set)
- ok EXT4-INODE-003 supersedes EXT4-INODE-039 (workers agree on the direction (no written_by.to or since evidence))
- ok EXT4-JOURNAL-034 supersedes EXT4-JOURNAL-033 (EXT4-JOURNAL-033: written_by.to set)
- ok EXT4-JOURNAL-035 supersedes EXT4-JOURNAL-052 (EXT4-JOURNAL-052: written_by.to set)
- ok EXT4-JOURNAL-017 supersedes EXT4-JOURNAL-058 (EXT4-JOURNAL-058: written_by.to set)
- ok EXT4-JOURNAL-033 supersedes EXT4-JOURNAL-059 (older since and the workers agree)
- ok EXT4-LINKS-005 supersedes EXT4-LINKS-009 (EXT4-LINKS-009: written_by.to set)
- ok EXT4-LINKS-006 supersedes EXT4-LINKS-010 (EXT4-LINKS-010: written_by.to set)
- ok EXT4-NAMES-015 supersedes EXT4-NAMES-018 (EXT4-NAMES-018: written_by.to set)
- ok EXT4-ORPHAN-010 supersedes EXT4-ORPHAN-021 (EXT4-ORPHAN-021: written_by.to set)
- ok EXT4-ORPHAN-005 supersedes EXT4-ORPHAN-022 (EXT4-ORPHAN-022: written_by.to set)
- ok EXT4-OWNER-008 supersedes EXT4-OWNER-012 (EXT4-OWNER-012: written_by.to set)
- ok EXT4-QUOTA-001 supersedes EXT4-QUOTA-019 (EXT4-QUOTA-019: written_by.to set)
- ok EXT4-RESIZE-005 supersedes EXT4-RESIZE-006 (EXT4-RESIZE-006: written_by.to set)
- ok EXT4-RESIZE-010 supersedes EXT4-RESIZE-020 (EXT4-RESIZE-020: written_by.to set)
- ok EXT4-SPECIALINO-006 supersedes EXT4-SPECIALINO-028 (EXT4-SPECIALINO-028: written_by.to set)
- ok EXT4-STATE-007 supersedes EXT4-STATE-025 (EXT4-STATE-025: written_by.to set)
- ok EXT4-STATE-005 supersedes EXT4-STATE-026 (EXT4-STATE-026: written_by.to set)
- ok EXT4-STATE-009 supersedes EXT4-STATE-027 (EXT4-STATE-027: written_by.to set)
- ok EXT4-SUPER-055 supersedes EXT4-SUPER-054 (EXT4-SUPER-054: written_by.to set)
- ok EXT4-SUPER-073 supersedes EXT4-SUPER-079 (EXT4-SUPER-079: written_by.to set)
- ok EXT4-TIME-013 supersedes EXT4-TIME-015 (EXT4-TIME-015: written_by.to set)
- ok EXT4-TIME-015 supersedes EXT4-TIME-031 (older since (<= v2.6.28) and the workers agree)
- ok EXT4-XATTR-008 supersedes EXT4-XATTR-010 (EXT4-XATTR-010: written_by.to set)
- ok EXT4-XATTR-024 supersedes EXT4-XATTR-034 (EXT4-XATTR-034: written_by.to set)

## Reverse interacts_with links

(added 0)

## Conflicts and decisions

(conflicts between patches: 0; decisions applied in this run: 0)


## Tool outputs

### lint-catalog.py (exit 0)

```
0 problem(s)
```

### anchors/check_map.py (exit 0)

```
unmapped: 0
missing case: 0
no row: 0
extra row: 0
duplicate row: 0
1197 anchor items, 161 not-relevant, 841 cases
```

### coverage.py (exit 0)

```
# ext4 coverage log

Sources: linux v7.3, e2fsprogs v1.47.4, cache C:\Users\MichaelBisbjerg\.cache\corpus-src.

- Files in scope: 2013 (360259 lines). Test directories counted as units: 411.
- Cited (rows in cited.tsv): 359.
- Uncited (rows in uncited.tsv): 651 files or test directories, 128405 lines.
- Reading groups: 18 (lines per group: min 36, max 10000).
- Distinct cited paths matched: 372; citations counted: 5185.
- Cited paths that exist in the cache but are outside sources.json paths: 6.
- Unmatched references (not in scope, not in cache, or not a path): 1129 distinct.
- Missing sources.json paths: none.

## Reconciliation

- cited files: 339 (229945 lines)
- uncited files: 260 (71766 lines)
- files inside cited test units: 74 in 20 units (1909 lines)
- files inside uncited test units: 1340 in 391 units (56639 lines)
- sum: 2013 files, 360259 lines; files in scope: 2013, 360259 lines
- rows: 359 cited + 651 uncited (unit rows stand for several files)
- files not reached by exactly one row: 0

## Pre-sort

- Anchor symbols: 537 identifiers from the item column, 49 struct names, 286 field names (16 bare field names skipped: block, count, dot, dotdot, entries, fake, flags, hash, inode, len, limit, name, nonce, salt, signature, version).
- Rows: 104 read (60221 lines), 547 triage (68184 lines), 20 directories with triage rows. Test-directory units are scanned over all their files and counted as one row.
- Block I/O names: __bread, __bread_gfp, __breadahead, __getblk, bdev_getblk, bh_submit_read, bio_add_page, blkdev_issue_discard, blkdev_issue_zeroout, ext4_bread, ext4_bread_batch, ext4_getblk, ext4_read_bh, ext4_read_bh_lock, ext4_read_bh_nowait, ext4_sb_bread, ext4_sb_bread_unmovable, io_channel_cache_readahead, io_channel_flush, io_channel_write_byte, lseek, lseek64, pread, pread64, pwrite, pwrite64, read_cache_folio, read_mapping_page, readahead, sb_bread, sb_bread_unmovable, sb_getblk, sb_getblk_gfp, sb_issue_discard, sb_issue_zeroout, submit_bh, submit_bio, submit_bio_wait; patterns ^(io_channel_(read|write)_blk\w*|ext2fs_(read|write)_\w+|\w*_?bread\w*)$

## Citation fixes

- citation-fixes.jsonl entries: 4, applied: 0.
- Case refs that name a directory: 1; `EXT4-CRYPT-006: fs/ext4: no fscrypt (no `fscrypt`, `ENCRYPT` or crypto context code in fs/ext4 or include/linux/jbd2.h; no fs/crypto directory); bit 0x800 is EXT4_ECOMPR_FL (ext4.h:393)`
- Directory names in anchor free text (not citations, ignored): 1; `fs/jbd2`

## Unmatched references: 4 lines, see work/coverage/coverage.log.md
uncited rows: 651; set aside in sources-skipped.tsv: 651; neither cited nor set aside: 0
```
# Run 8

- cases: 841 -> 847; records changed or added: 55
- patch files pending: decide-0-19.patch.jsonl, decide-20-39.patch.jsonl, decide-40-59.patch.jsonl, decide-60-79.patch.jsonl, decide-80-98.patch.jsonl, v1.42.4.patch.jsonl
- new ids: 6; retired now: 0; conflicts decided: 0
- ledger rows: 221 -> 221; ledger ops applied: 0
- invariant leads: 73

## Ops applied per area

Counts are ops read; the figure in brackets is how many changed the record.

| Area | set (changed) | append (changed) | new | retire |
|---|---|---|---|---|
| decide-0-19 | 0 (0) | 0 (0) | 1 | 0 |
| decide-20-39 | 0 (0) | 0 (0) | 1 | 0 |
| decide-40-59 | 0 (0) | 0 (0) | 1 | 0 |
| decide-60-79 | 0 (0) | 0 (0) | 1 | 0 |
| decide-80-98 | 0 (0) | 0 (0) | 2 | 0 |
| decisions | 6 (4) | 26 (26) | 0 | 0 |
| v1.42.4 | 1 (1) | 33 (33) | 0 | 0 |

## Out-of-scope past forms dropped (decisions.drop_form)

- extra op from decisions: {"field": "supersedes", "id": "EXT4-INODE-003", "op": "set", "value": "NEW-SETTLE-INODE-002", "why": "decision: INODE-001 (24-byte form) is out of scope, so the 4-byte ext3-driver form is the direct p
- extra op from decisions: {"field": "written_by", "id": "EXT4-SUPER-079", "op": "set", "value": {"from": null, "option": null, "to": "v6.0"}, "why": "orchestrator override (merge run 4): the kernel's online resize (`update_bac
- extra op from decisions: {"field": "name", "id": "NEW-DECIDE-40-002", "op": "set", "value": "Mixed i_extra_isize on one volume: inodes still at the earlier size (28 from e2fsprogs before v1.43 and kernels before v4.4, or 4 fr
- extra op from decisions: {"field": "interacts_with", "id": "NEW-DECIDE-40-002", "op": "append", "value": "EXT4-INODE-009", "why": "merge run 7: interacts_with of the merged volume-mix record"}
- extra op from decisions: {"field": "interacts_with", "id": "NEW-DECIDE-40-002", "op": "append", "value": "EXT4-INODE-012", "why": "merge run 7: interacts_with of the merged volume-mix record"}
- extra op from decisions: {"field": "notes", "id": "NEW-DECIDE-40-002", "op": "append", "value": "Also the volume mix: a volume made by e2fsprogs v1.42.4 with -I 256 (s_min_extra_isize and s_want_extra_isize 28; root and lost+
- extra op from decisions: {"field": "source", "id": "NEW-DECIDE-40-002", "op": "append", "value": {"at": "v7.3", "kind": "kernel", "ref": "fs/ext4/inode.c: __ext4_mark_inode_dirty (calls ext4_try_to_expand_extra_isize when i_e
- extra op from decisions: {"field": "source", "id": "NEW-DECIDE-40-002", "op": "append", "value": {"at": "v7.3", "kind": "kernel", "ref": "fs/ext4/ialloc.c: __ext4_new_inode (ei->i_extra_isize = sbi->s_want_extra_isize)"}, "wh
- extra op from decisions: {"field": "source", "id": "NEW-DECIDE-40-002", "op": "append", "value": {"at": "v7.3", "kind": "kernel", "ref": "fs/ext4/super.c: ext4_inode_info_init (s_want_extra_isize starts at sizeof(struct ext4_
- extra op from decisions: {"field": "source", "id": "NEW-DECIDE-40-002", "op": "append", "value": {"at": "v7.3", "kind": "kernel", "ref": "fs/ext4/ext4.h: struct ext4_inode (ends with i_version_hi and i_projid: 32 bytes after 
- extra op from decisions: {"field": "source", "id": "NEW-DECIDE-40-002", "op": "append", "value": {"at": "v4.4-rc1", "kind": "kernel-history", "ref": "040cb3786d9b ext4: adds project ID support (adds i_projid to struct ext4_in
- extra op from decisions: {"field": "source", "id": "NEW-DECIDE-40-002", "op": "append", "value": {"at": "v1.42.4", "kind": "e2fsprogs", "ref": "lib/ext2fs/ext2_fs.h: struct ext2_inode_large (ends with i_version_hi, no i_proji
- extra op from decisions: {"field": "source", "id": "NEW-DECIDE-40-002", "op": "append", "value": {"at": "v1.43-WIP-2016-03-15", "kind": "e2fsprogs", "ref": "git: commit 080e09b4 Add project quota support (git describe --conta
- extra op from decisions: {"field": "source", "id": "NEW-DECIDE-40-002", "op": "append", "value": {"at": "v1.47.4", "kind": "e2fsprogs", "ref": "debugfs/debugfs.c: internal_dump_inode_extra ('Size of extra inode fields')"}, "w
- extra op from decisions: {"field": "notes", "id": "EXT4-TIME-013", "op": "append", "value": "Also the result of e2fsck: pass 1 (`check_inode_extra_negative_epoch`, e2fsprogs v1.43 onwards, 082ed5dc) clears the epoch bits of a
- extra op from decisions: {"field": "source", "id": "EXT4-TIME-013", "op": "append", "value": {"at": "v1.47.4", "kind": "e2fsprogs", "ref": "e2fsck/pass1.c: check_inode_extra_negative_epoch (605-608: base time has bit 31 set a
- extra op from decisions: {"field": "source", "id": "EXT4-TIME-013", "op": "append", "value": {"at": "v1.47.4", "kind": "e2fsprogs", "ref": "e2fsck/problem.c: PR_1_EA_TIME_OUT_OF_RANGE (lines 1245-1248, PROMPT_FIX, PR_PREEN_OK
- extra op from decisions: {"field": "source", "id": "EXT4-TIME-013", "op": "append", "value": {"at": "v1.43", "kind": "e2fsprogs", "ref": "git history: 082ed5dc e2fsck: correct ext4 dates generated by old kernels (git describe
- extra op from decisions: {"field": "notes", "id": "EXT4-JOURNAL-034", "op": "append", "value": "Also the result of a read-write mount by a kernel from v3.18 of a journal with CSUM_V2: `set_journal_csum_feature_set` (after rec
- extra op from decisions: {"field": "source", "id": "EXT4-JOURNAL-034", "op": "append", "value": {"at": "v7.3", "kind": "kernel", "ref": "fs/ext4/super.c: set_journal_csum_feature_set (lines 4140-4175: jbd2_journal_clear_featu
- extra op from decisions: {"field": "source", "id": "EXT4-JOURNAL-034", "op": "append", "value": {"at": "v3.18-rc2", "kind": "kernel-history", "ref": "feb8c6d3dd0f jbd2: fix journal checksum feature flag handling (clears all t
- extra op from decisions: {"field": "source", "id": "EXT4-JOURNAL-034", "op": "append", "value": {"at": "v7.3", "kind": "kernel", "ref": "fs/jbd2/journal.c: jbd2_journal_set_features (lines 2295-2350: sets s_checksum_type to c
- extra op from decisions: {"field": "source", "id": "EXT4-JOURNAL-034", "op": "append", "value": {"at": "v3.17", "kind": "kernel", "ref": "fs/ext4/super.c: set_journal_csum_feature_set (lines 3176-3210: CSUM_V3 set, CSUM_V2 no
- extra op from decisions: {"field": "written_by", "id": "EXT4-DIR-023", "op": "set", "value": {"from": "<= v2.6.28", "option": "fuse2fs (e2fsprogs v1.47.4): unlink, rmdir or rename that removes an entry that has a predecessor 
- extra op from decisions: {"field": "written_by", "id": "EXT4-DIR-024", "op": "set", "value": {"from": "<= v2.6.28", "option": "fuse2fs (e2fsprogs v1.47.4): unlink, rmdir or rename that removes the first entry of a block (`ext
- extra op from decisions: {"field": "written_by", "id": "EXT4-STATE-025", "op": "set", "value": {"from": "v2.6.36", "option": "fuse2fs (e2fsprogs v1.47.4): an operation that fails with an I/O error, a corruption error or a ful
- extra op from decisions: {"field": "notes", "id": "EXT4-DIR-023", "op": "append", "value": "Also written by fuse2fs of e2fsprogs v1.47.4 on a normal unlink of a file that has a predecessor entry: `unlink_file_by_name` calls `
- extra op from decisions: {"field": "source", "id": "EXT4-DIR-023", "op": "append", "value": {"at": "v1.47.4", "kind": "e2fsprogs", "ref": "lib/ext2fs/unlink.c: unlink_proc, ext2fs_unlink; misc/fuse2fs.c: unlink_file_by_name, 
- extra op from decisions: {"field": "notes", "id": "EXT4-DIR-024", "op": "append", "value": "Also written by fuse2fs of e2fsprogs v1.47.4 when the first entry of a block is unlinked: `ext2fs_unlink` (`unlink_proc`, offset 0) s
- extra op from decisions: {"field": "source", "id": "EXT4-DIR-024", "op": "append", "value": {"at": "v1.47.4", "kind": "e2fsprogs", "ref": "lib/ext2fs/unlink.c: unlink_proc, ext2fs_unlink; misc/fuse2fs.c: unlink_file_by_name, 
- extra op from decisions: {"field": "notes", "id": "EXT4-STATE-025", "op": "append", "value": "Also written by fuse2fs of e2fsprogs v1.47.4: `__translate_error` (misc/fuse2fs.c) records an I/O error (EIO, EILSEQ, EUCLEAN), a l
- extra op from decisions: {"field": "source", "id": "EXT4-STATE-025", "op": "append", "value": {"at": "v1.47.4", "kind": "e2fsprogs", "ref": "misc/fuse2fs.c: __translate_error (error log without errcode)"}, "why": "merge run 7

## Skipped ops (decisions.drop_new)

- decide-0-19:2: new NEW-DECIDE-0-002  (mentions NEW-DECIDE-0-002): Merge run 7: same on-disk form as NEW-DECIDE-40-002 (inodes of different i_extra_isize on one volume after a kernel from v4.4 wrote a volume
- decide-20-39:2: new NEW-DECIDE-20-002  (mentions NEW-DECIDE-20-002): Merge run 7: same form as NEW-DECIDE-80-001 (an xattr block with signed-char and unsigned-char entry hashes side by side, written by a kerne
- decide-40-59:1: new NEW-DECIDE-40-001  (mentions NEW-DECIDE-40-001): Merge run 7: not a separate form. A read-write mount of a CSUM_V2 journal by a kernel from v3.18 ends in a journal with CSUM_V3 set and V2 c
- decide-40-59:3: new NEW-DECIDE-40-003  (mentions NEW-DECIDE-40-003): Merge run 7: not a separate form. After e2fsck pass 1 the inode holds the base time with bit 31 set and epoch bits 0, which is the existing 

## New cases

- NEW-DECIDE-0-001 -> EXT4-STATE-029 (decide-0-19): Error-recording fields left set after a check by an e2fsck older than v1.41.13 (s_state VALID_FS with s_error_
- NEW-DECIDE-20-001 -> EXT4-NAMES-019 (decide-20-39): Indexed directory holding names with bytes >= 0x80 hashed with both signednesses: early names by a kernel up t
- NEW-DECIDE-40-002 -> EXT4-INODE-040 (decide-40-59): Inode with i_extra_isize below the driver default (28, or 4 from the ext3 era) after its first write by a driv
- NEW-DECIDE-60-001 -> EXT4-STATE-030 (decide-60-79): Mixed error record: first error written before the error code field existed (s_first_error_errcode 0), a later
- NEW-DECIDE-80-001 -> EXT4-XATTR-035 (decide-80-98): Mixed xattr block: entry hashes of non-ASCII names in the signed-char variant beside entries in the unsigned v
- NEW-DECIDE-80-002 -> EXT4-CASEFOLD-032 (decide-80-98): Casefolded htree directory holding names with ignorable code points placed by two foldings: v6.12 entries besi

## since text naming several releases (first one taken; review)

- EXT4-CASEFOLD-032: 'v6.13 (231825b2e1ff restores dropping ignorable code points and is first contained in v6.13-rc3~37, git describe --contains; from then on a kernel hashes new names differently from the v6.12 entries o'
- EXT4-XATTR-035: "v6.2 (3bc753c06dd0 makes the writer's name hash unsigned and is first contained in v6.2-rc1~218^2~1, git describe --contains; from then on a kernel writes unsigned entries into a block that holds sign"

## since normalised

- EXT4-CASEFOLD-032: 'v6.13 (231825b2e1ff restores dropping ignorable code points and is first contained in v6.13-rc3~37, git describe --contains; from then on a kernel hashes new names differently from the v6.12 entries of the same directory)' -> 'v6.13' (respelled)
- EXT4-CASEFOLD-032: free text moved into a source entry
- EXT4-XATTR-035: "v6.2 (3bc753c06dd0 makes the writer's name hash unsigned and is first contained in v6.2-rc1~218^2~1, git describe --contains; from then on a kernel writes unsigned entries into a block that holds signed ones)" -> 'v6.2' (respelled)
- EXT4-XATTR-035: free text moved into a source entry

## supersedes / superseded_by direction

- ok EXT4-CASEFOLD-001 supersedes EXT4-CASEFOLD-018 (EXT4-CASEFOLD-018: written_by.to set)
- ok EXT4-CASEFOLD-023 supersedes EXT4-CASEFOLD-031 (EXT4-CASEFOLD-031: written_by.to set)
- ok EXT4-CRYPT-004 supersedes EXT4-CRYPT-005 (older since and the workers agree)
- ok EXT4-CRYPT-001 supersedes EXT4-CRYPT-042 (EXT4-CRYPT-042: written_by.to set)
- ok EXT4-DIR-007 supersedes EXT4-DIR-023 (EXT4-DIR-023: written_by.to set)
- ok EXT4-DIR-008 supersedes EXT4-DIR-024 (EXT4-DIR-024: written_by.to set)
- ok EXT4-EAINODE-013 supersedes EXT4-EAINODE-021 (EXT4-EAINODE-021: written_by.to set)
- ok EXT4-EXTENTS-027 supersedes EXT4-EXTENTS-030 (EXT4-EXTENTS-030: written_by.to set)
- ok EXT4-FASTCOMMIT-009 supersedes EXT4-FASTCOMMIT-027 (EXT4-FASTCOMMIT-027: written_by.to set)
- ok EXT4-FASTCOMMIT-026 supersedes EXT4-FASTCOMMIT-030 (EXT4-FASTCOMMIT-030: written_by.to set)
- ok EXT4-GROUPS-018 supersedes EXT4-GROUPS-037 (EXT4-GROUPS-037: written_by.to set)
- ok EXT4-GROUPS-037 supersedes EXT4-GROUPS-040 (workers agree on the direction (no written_by.to or since evidence))
- ok EXT4-HTREE-028 supersedes EXT4-HTREE-026 (EXT4-HTREE-026: written_by.to set)
- ok EXT4-IFLAGS-018 supersedes EXT4-IFLAGS-020 (EXT4-IFLAGS-020: written_by.to set)
- ok EXT4-INLINE-030 supersedes EXT4-INLINE-035 (EXT4-INLINE-035: written_by.to set)
- ok EXT4-INLINE-012 supersedes EXT4-INLINE-038 (EXT4-INLINE-038: written_by.to set)
- ok EXT4-INLINE-036 supersedes EXT4-INLINE-039 (EXT4-INLINE-039: written_by.to set)
- ok EXT4-INODE-002 supersedes EXT4-INODE-003 (EXT4-INODE-003: written_by.to set)
- ok EXT4-INODE-028 supersedes EXT4-INODE-038 (EXT4-INODE-038: written_by.to set)
- ok EXT4-INODE-003 supersedes EXT4-INODE-039 (workers agree on the direction (no written_by.to or since evidence))
- ok EXT4-JOURNAL-034 supersedes EXT4-JOURNAL-033 (EXT4-JOURNAL-033: written_by.to set)
- ok EXT4-JOURNAL-035 supersedes EXT4-JOURNAL-052 (EXT4-JOURNAL-052: written_by.to set)
- ok EXT4-JOURNAL-017 supersedes EXT4-JOURNAL-058 (EXT4-JOURNAL-058: written_by.to set)
- ok EXT4-JOURNAL-033 supersedes EXT4-JOURNAL-059 (older since and the workers agree)
- ok EXT4-LINKS-005 supersedes EXT4-LINKS-009 (EXT4-LINKS-009: written_by.to set)
- ok EXT4-LINKS-006 supersedes EXT4-LINKS-010 (EXT4-LINKS-010: written_by.to set)
- ok EXT4-NAMES-015 supersedes EXT4-NAMES-018 (EXT4-NAMES-018: written_by.to set)
- ok EXT4-ORPHAN-010 supersedes EXT4-ORPHAN-021 (EXT4-ORPHAN-021: written_by.to set)
- ok EXT4-ORPHAN-005 supersedes EXT4-ORPHAN-022 (EXT4-ORPHAN-022: written_by.to set)
- ok EXT4-OWNER-008 supersedes EXT4-OWNER-012 (EXT4-OWNER-012: written_by.to set)
- ok EXT4-QUOTA-001 supersedes EXT4-QUOTA-019 (EXT4-QUOTA-019: written_by.to set)
- ok EXT4-RESIZE-005 supersedes EXT4-RESIZE-006 (EXT4-RESIZE-006: written_by.to set)
- ok EXT4-RESIZE-010 supersedes EXT4-RESIZE-020 (EXT4-RESIZE-020: written_by.to set)
- ok EXT4-SPECIALINO-006 supersedes EXT4-SPECIALINO-028 (EXT4-SPECIALINO-028: written_by.to set)
- ok EXT4-STATE-007 supersedes EXT4-STATE-025 (EXT4-STATE-025: written_by.to set)
- ok EXT4-STATE-005 supersedes EXT4-STATE-026 (EXT4-STATE-026: written_by.to set)
- ok EXT4-STATE-009 supersedes EXT4-STATE-027 (EXT4-STATE-027: written_by.to set)
- ok EXT4-SUPER-055 supersedes EXT4-SUPER-054 (EXT4-SUPER-054: written_by.to set)
- ok EXT4-SUPER-073 supersedes EXT4-SUPER-079 (EXT4-SUPER-079: written_by.to set)
- ok EXT4-TIME-013 supersedes EXT4-TIME-015 (EXT4-TIME-015: written_by.to set)
- ok EXT4-TIME-015 supersedes EXT4-TIME-031 (older since (<= v2.6.28) and the workers agree)
- ok EXT4-XATTR-008 supersedes EXT4-XATTR-010 (EXT4-XATTR-010: written_by.to set)
- ok EXT4-XATTR-024 supersedes EXT4-XATTR-034 (EXT4-XATTR-034: written_by.to set)

## Reverse interacts_with links

- EXT4-CASEFOLD-023 += EXT4-CASEFOLD-032
- EXT4-CASEFOLD-031 += EXT4-CASEFOLD-032
- EXT4-INODE-002 += EXT4-INODE-040
- EXT4-INODE-003 += EXT4-INODE-040
- EXT4-INODE-039 += EXT4-INODE-040
- EXT4-INODE-009 += EXT4-INODE-040
- EXT4-INODE-012 += EXT4-INODE-040
- EXT4-NAMES-015 += EXT4-NAMES-019
- EXT4-NAMES-018 += EXT4-NAMES-019
- EXT4-SUPER-019 += EXT4-NAMES-019
- EXT4-SUPER-020 += EXT4-NAMES-019
- EXT4-STATE-005 += EXT4-STATE-029
- EXT4-STATE-006 += EXT4-STATE-029
- EXT4-SUPER-049 += EXT4-STATE-029
- EXT4-STATE-007 += EXT4-STATE-030
- EXT4-STATE-025 += EXT4-STATE-030
- EXT4-XATTR-008 += EXT4-XATTR-035
- EXT4-XATTR-010 += EXT4-XATTR-035
(added 18)

## Conflicts and decisions

(conflicts between patches: 0; decisions applied in this run: 0)


## Tool outputs

### lint-catalog.py (exit 0)

```
0 problem(s)
```

### anchors/check_map.py (exit 0)

```
unmapped: 0
missing case: 0
no row: 0
extra row: 0
duplicate row: 0
1197 anchor items, 213 not-relevant, 847 cases
```

### coverage.py (exit 0)

```
# ext4 coverage log

Sources: linux v7.3, e2fsprogs v1.47.4, cache C:\Users\MichaelBisbjerg\.cache\corpus-src.

- Files in scope: 2013 (360259 lines). Test directories counted as units: 411.
- Cited (rows in cited.tsv): 359.
- Uncited (rows in uncited.tsv): 651 files or test directories, 128405 lines.
- Reading groups: 18 (lines per group: min 36, max 10000).
- Distinct cited paths matched: 372; citations counted: 5250.
- Cited paths that exist in the cache but are outside sources.json paths: 6.
- Unmatched references (not in scope, not in cache, or not a path): 1144 distinct.
- Missing sources.json paths: none.

## Reconciliation

- cited files: 339 (229945 lines)
- uncited files: 260 (71766 lines)
- files inside cited test units: 74 in 20 units (1909 lines)
- files inside uncited test units: 1340 in 391 units (56639 lines)
- sum: 2013 files, 360259 lines; files in scope: 2013, 360259 lines
- rows: 359 cited + 651 uncited (unit rows stand for several files)
- files not reached by exactly one row: 0

## Pre-sort

- Anchor symbols: 537 identifiers from the item column, 49 struct names, 286 field names (16 bare field names skipped: block, count, dot, dotdot, entries, fake, flags, hash, inode, len, limit, name, nonce, salt, signature, version).
- Rows: 104 read (60221 lines), 547 triage (68184 lines), 20 directories with triage rows. Test-directory units are scanned over all their files and counted as one row.
- Block I/O names: __bread, __bread_gfp, __breadahead, __getblk, bdev_getblk, bh_submit_read, bio_add_page, blkdev_issue_discard, blkdev_issue_zeroout, ext4_bread, ext4_bread_batch, ext4_getblk, ext4_read_bh, ext4_read_bh_lock, ext4_read_bh_nowait, ext4_sb_bread, ext4_sb_bread_unmovable, io_channel_cache_readahead, io_channel_flush, io_channel_write_byte, lseek, lseek64, pread, pread64, pwrite, pwrite64, read_cache_folio, read_mapping_page, readahead, sb_bread, sb_bread_unmovable, sb_getblk, sb_getblk_gfp, sb_issue_discard, sb_issue_zeroout, submit_bh, submit_bio, submit_bio_wait; patterns ^(io_channel_(read|write)_blk\w*|ext2fs_(read|write)_\w+|\w*_?bread\w*)$

## Citation fixes

- citation-fixes.jsonl entries: 4, applied: 0.
- Case refs that name a directory: 1; `EXT4-CRYPT-006: fs/ext4: no fscrypt (no `fscrypt`, `ENCRYPT` or crypto context code in fs/ext4 or include/linux/jbd2.h; no fs/crypto directory); bit 0x800 is EXT4_ECOMPR_FL (ext4.h:393)`
- Directory names in anchor free text (not citations, ignored): 1; `fs/jbd2`

## Unmatched references: 4 lines, see work/coverage/coverage.log.md
uncited rows: 651; set aside in sources-skipped.tsv: 651; neither cited nor set aside: 0
```
# Run 9

- cases: 847 -> 847; records changed or added: 27
- patch files pending: GAP.patch.jsonl, MERGE8.patch.jsonl, R3CHECK.patch.jsonl
- new ids: 0; retired now: 1; conflicts decided: 0
- ledger rows: 221 -> 221; ledger ops applied: 0
- invariant leads: 73

## Ops applied per area

Counts are ops read; the figure in brackets is how many changed the record.

| Area | set (changed) | append (changed) | new | retire |
|---|---|---|---|---|
| GAP | 13 (13) | 0 (0) | 0 | 0 |
| MERGE8 | 10 (10) | 11 (11) | 0 | 1 |
| R3CHECK | 2 (2) | 2 (2) | 0 | 0 |
| decisions | 6 (0) | 26 (1) | 0 | 0 |

## Out-of-scope past forms dropped (decisions.drop_form)

- extra op from decisions: {"field": "supersedes", "id": "EXT4-INODE-003", "op": "set", "value": "NEW-SETTLE-INODE-002", "why": "decision: INODE-001 (24-byte form) is out of scope, so the 4-byte ext3-driver form is the direct p
- extra op from decisions: {"field": "written_by", "id": "EXT4-SUPER-079", "op": "set", "value": {"from": null, "option": null, "to": "v6.0"}, "why": "orchestrator override (merge run 4): the kernel's online resize (`update_bac
- extra op from decisions: {"field": "name", "id": "NEW-DECIDE-40-002", "op": "set", "value": "Mixed i_extra_isize on one volume: inodes still at the earlier size (28 from e2fsprogs before v1.43 and kernels before v4.4, or 4 fr
- extra op from decisions: {"field": "interacts_with", "id": "NEW-DECIDE-40-002", "op": "append", "value": "EXT4-INODE-009", "why": "merge run 7: interacts_with of the merged volume-mix record"}
- extra op from decisions: {"field": "interacts_with", "id": "NEW-DECIDE-40-002", "op": "append", "value": "EXT4-INODE-012", "why": "merge run 7: interacts_with of the merged volume-mix record"}
- extra op from decisions: {"field": "notes", "id": "NEW-DECIDE-40-002", "op": "append", "value": "Also the volume mix: a volume made by e2fsprogs v1.42.4 with -I 256 (s_min_extra_isize and s_want_extra_isize 28; root and lost+
- extra op from decisions: {"field": "source", "id": "NEW-DECIDE-40-002", "op": "append", "value": {"at": "v7.3", "kind": "kernel", "ref": "fs/ext4/inode.c: __ext4_mark_inode_dirty (calls ext4_try_to_expand_extra_isize when i_e
- extra op from decisions: {"field": "source", "id": "NEW-DECIDE-40-002", "op": "append", "value": {"at": "v7.3", "kind": "kernel", "ref": "fs/ext4/ialloc.c: __ext4_new_inode (ei->i_extra_isize = sbi->s_want_extra_isize)"}, "wh
- extra op from decisions: {"field": "source", "id": "NEW-DECIDE-40-002", "op": "append", "value": {"at": "v7.3", "kind": "kernel", "ref": "fs/ext4/super.c: ext4_inode_info_init (s_want_extra_isize starts at sizeof(struct ext4_
- extra op from decisions: {"field": "source", "id": "NEW-DECIDE-40-002", "op": "append", "value": {"at": "v7.3", "kind": "kernel", "ref": "fs/ext4/ext4.h: struct ext4_inode (ends with i_version_hi and i_projid: 32 bytes after 
- extra op from decisions: {"field": "source", "id": "NEW-DECIDE-40-002", "op": "append", "value": {"at": "v4.4-rc1", "kind": "kernel-history", "ref": "040cb3786d9b ext4: adds project ID support (adds i_projid to struct ext4_in
- extra op from decisions: {"field": "source", "id": "NEW-DECIDE-40-002", "op": "append", "value": {"at": "v1.42.4", "kind": "e2fsprogs", "ref": "lib/ext2fs/ext2_fs.h: struct ext2_inode_large (ends with i_version_hi, no i_proji
- extra op from decisions: {"field": "source", "id": "NEW-DECIDE-40-002", "op": "append", "value": {"at": "v1.43-WIP-2016-03-15", "kind": "e2fsprogs", "ref": "git: commit 080e09b4 Add project quota support (git describe --conta
- extra op from decisions: {"field": "source", "id": "NEW-DECIDE-40-002", "op": "append", "value": {"at": "v1.47.4", "kind": "e2fsprogs", "ref": "debugfs/debugfs.c: internal_dump_inode_extra ('Size of extra inode fields')"}, "w
- extra op from decisions: {"field": "notes", "id": "EXT4-TIME-013", "op": "append", "value": "Also the result of e2fsck: pass 1 (`check_inode_extra_negative_epoch`, e2fsprogs v1.43 onwards, 082ed5dc) clears the epoch bits of a
- extra op from decisions: {"field": "source", "id": "EXT4-TIME-013", "op": "append", "value": {"at": "v1.47.4", "kind": "e2fsprogs", "ref": "e2fsck/pass1.c: check_inode_extra_negative_epoch (605-608: base time has bit 31 set a
- extra op from decisions: {"field": "source", "id": "EXT4-TIME-013", "op": "append", "value": {"at": "v1.47.4", "kind": "e2fsprogs", "ref": "e2fsck/problem.c: PR_1_EA_TIME_OUT_OF_RANGE (lines 1245-1248, PROMPT_FIX, PR_PREEN_OK
- extra op from decisions: {"field": "source", "id": "EXT4-TIME-013", "op": "append", "value": {"at": "v1.43", "kind": "e2fsprogs", "ref": "git history: 082ed5dc e2fsck: correct ext4 dates generated by old kernels (git describe
- extra op from decisions: {"field": "notes", "id": "EXT4-JOURNAL-034", "op": "append", "value": "Also the result of a read-write mount by a kernel from v3.18 of a journal with CSUM_V2: `set_journal_csum_feature_set` (after rec
- extra op from decisions: {"field": "source", "id": "EXT4-JOURNAL-034", "op": "append", "value": {"at": "v7.3", "kind": "kernel", "ref": "fs/ext4/super.c: set_journal_csum_feature_set (lines 4140-4175: jbd2_journal_clear_featu
- extra op from decisions: {"field": "source", "id": "EXT4-JOURNAL-034", "op": "append", "value": {"at": "v3.18-rc2", "kind": "kernel-history", "ref": "feb8c6d3dd0f jbd2: fix journal checksum feature flag handling (clears all t
- extra op from decisions: {"field": "source", "id": "EXT4-JOURNAL-034", "op": "append", "value": {"at": "v7.3", "kind": "kernel", "ref": "fs/jbd2/journal.c: jbd2_journal_set_features (lines 2295-2350: sets s_checksum_type to c
- extra op from decisions: {"field": "source", "id": "EXT4-JOURNAL-034", "op": "append", "value": {"at": "v3.17", "kind": "kernel", "ref": "fs/ext4/super.c: set_journal_csum_feature_set (lines 3176-3210: CSUM_V3 set, CSUM_V2 no
- extra op from decisions: {"field": "written_by", "id": "EXT4-DIR-023", "op": "set", "value": {"from": "<= v2.6.28", "option": "fuse2fs (e2fsprogs v1.47.4): unlink, rmdir or rename that removes an entry that has a predecessor 
- extra op from decisions: {"field": "written_by", "id": "EXT4-DIR-024", "op": "set", "value": {"from": "<= v2.6.28", "option": "fuse2fs (e2fsprogs v1.47.4): unlink, rmdir or rename that removes the first entry of a block (`ext
- extra op from decisions: {"field": "written_by", "id": "EXT4-STATE-025", "op": "set", "value": {"from": "v2.6.36", "option": "fuse2fs (e2fsprogs v1.47.4): an operation that fails with an I/O error, a corruption error or a ful
- extra op from decisions: {"field": "notes", "id": "EXT4-DIR-023", "op": "append", "value": "Also written by fuse2fs of e2fsprogs v1.47.4 on a normal unlink of a file that has a predecessor entry: `unlink_file_by_name` calls `
- extra op from decisions: {"field": "source", "id": "EXT4-DIR-023", "op": "append", "value": {"at": "v1.47.4", "kind": "e2fsprogs", "ref": "lib/ext2fs/unlink.c: unlink_proc, ext2fs_unlink; misc/fuse2fs.c: unlink_file_by_name, 
- extra op from decisions: {"field": "notes", "id": "EXT4-DIR-024", "op": "append", "value": "Also written by fuse2fs of e2fsprogs v1.47.4 when the first entry of a block is unlinked: `ext2fs_unlink` (`unlink_proc`, offset 0) s
- extra op from decisions: {"field": "source", "id": "EXT4-DIR-024", "op": "append", "value": {"at": "v1.47.4", "kind": "e2fsprogs", "ref": "lib/ext2fs/unlink.c: unlink_proc, ext2fs_unlink; misc/fuse2fs.c: unlink_file_by_name, 
- extra op from decisions: {"field": "notes", "id": "EXT4-STATE-025", "op": "append", "value": "Also written by fuse2fs of e2fsprogs v1.47.4: `__translate_error` (misc/fuse2fs.c) records an I/O error (EIO, EILSEQ, EUCLEAN), a l
- extra op from decisions: {"field": "source", "id": "EXT4-STATE-025", "op": "append", "value": {"at": "v1.47.4", "kind": "e2fsprogs", "ref": "misc/fuse2fs.c: __translate_error (error log without errcode)"}, "why": "merge run 7

## Skipped ops (decisions.skip_ops)

- R3CHECK:2: append EXT4-INODE-040 source: merge run 8 (brief 1a): MERGE8.patch.jsonl replaces the wrong citation (source[8]) with the 8b4953e13f4c entry; this append said 'cited abov

## Retirements

- EXT4-TIME-021 (MERGE8): no automatic writer: see invariants (EXT4-INV-INODE-053). Neither the kernel nor e2fsprogs writes non-zero bytes at offsets 0x84.. under a stored i_extra_isize of 0: ext3_new_inode stores 4 for inodes

## References to retired cases

- EXT4-INODE-007.interacts_with: removed EXT4-TIME-021

## supersedes / superseded_by direction

- ok EXT4-CASEFOLD-001 supersedes EXT4-CASEFOLD-018 (EXT4-CASEFOLD-018: written_by.to set)
- ok EXT4-CASEFOLD-023 supersedes EXT4-CASEFOLD-031 (EXT4-CASEFOLD-031: written_by.to set)
- ok EXT4-CRYPT-004 supersedes EXT4-CRYPT-005 (older since and the workers agree)
- ok EXT4-CRYPT-001 supersedes EXT4-CRYPT-042 (EXT4-CRYPT-042: written_by.to set)
- ok EXT4-DIR-007 supersedes EXT4-DIR-023 (EXT4-DIR-023: written_by.to set)
- ok EXT4-DIR-008 supersedes EXT4-DIR-024 (EXT4-DIR-024: written_by.to set)
- ok EXT4-EAINODE-013 supersedes EXT4-EAINODE-021 (EXT4-EAINODE-021: written_by.to set)
- ok EXT4-EXTENTS-027 supersedes EXT4-EXTENTS-030 (EXT4-EXTENTS-030: written_by.to set)
- ok EXT4-FASTCOMMIT-009 supersedes EXT4-FASTCOMMIT-027 (EXT4-FASTCOMMIT-027: written_by.to set)
- ok EXT4-FASTCOMMIT-026 supersedes EXT4-FASTCOMMIT-030 (EXT4-FASTCOMMIT-030: written_by.to set)
- ok EXT4-GROUPS-018 supersedes EXT4-GROUPS-037 (EXT4-GROUPS-037: written_by.to set)
- ok EXT4-GROUPS-037 supersedes EXT4-GROUPS-040 (workers agree on the direction (no written_by.to or since evidence))
- ok EXT4-HTREE-028 supersedes EXT4-HTREE-026 (EXT4-HTREE-026: written_by.to set)
- ok EXT4-IFLAGS-018 supersedes EXT4-IFLAGS-020 (EXT4-IFLAGS-020: written_by.to set)
- ok EXT4-INLINE-030 supersedes EXT4-INLINE-035 (EXT4-INLINE-035: written_by.to set)
- ok EXT4-INLINE-012 supersedes EXT4-INLINE-038 (EXT4-INLINE-038: written_by.to set)
- ok EXT4-INLINE-036 supersedes EXT4-INLINE-039 (EXT4-INLINE-039: written_by.to set)
- ok EXT4-INODE-002 supersedes EXT4-INODE-003 (EXT4-INODE-003: written_by.to set)
- ok EXT4-INODE-028 supersedes EXT4-INODE-038 (EXT4-INODE-038: written_by.to set)
- ok EXT4-INODE-003 supersedes EXT4-INODE-039 (workers agree on the direction (no written_by.to or since evidence))
- ok EXT4-JOURNAL-034 supersedes EXT4-JOURNAL-033 (EXT4-JOURNAL-033: written_by.to set)
- ok EXT4-JOURNAL-035 supersedes EXT4-JOURNAL-052 (EXT4-JOURNAL-052: written_by.to set)
- ok EXT4-JOURNAL-017 supersedes EXT4-JOURNAL-058 (EXT4-JOURNAL-058: written_by.to set)
- ok EXT4-JOURNAL-033 supersedes EXT4-JOURNAL-059 (older since and the workers agree)
- ok EXT4-LINKS-005 supersedes EXT4-LINKS-009 (EXT4-LINKS-009: written_by.to set)
- ok EXT4-LINKS-006 supersedes EXT4-LINKS-010 (EXT4-LINKS-010: written_by.to set)
- ok EXT4-NAMES-015 supersedes EXT4-NAMES-018 (EXT4-NAMES-018: written_by.to set)
- ok EXT4-ORPHAN-010 supersedes EXT4-ORPHAN-021 (EXT4-ORPHAN-021: written_by.to set)
- ok EXT4-ORPHAN-005 supersedes EXT4-ORPHAN-022 (EXT4-ORPHAN-022: written_by.to set)
- ok EXT4-OWNER-008 supersedes EXT4-OWNER-012 (EXT4-OWNER-012: written_by.to set)
- ok EXT4-QUOTA-001 supersedes EXT4-QUOTA-019 (EXT4-QUOTA-019: written_by.to set)
- ok EXT4-RESIZE-005 supersedes EXT4-RESIZE-006 (EXT4-RESIZE-006: written_by.to set)
- ok EXT4-RESIZE-010 supersedes EXT4-RESIZE-020 (EXT4-RESIZE-020: written_by.to set)
- ok EXT4-SPECIALINO-006 supersedes EXT4-SPECIALINO-028 (EXT4-SPECIALINO-028: written_by.to set)
- ok EXT4-STATE-007 supersedes EXT4-STATE-025 (EXT4-STATE-025: written_by.to set)
- ok EXT4-STATE-005 supersedes EXT4-STATE-026 (EXT4-STATE-026: written_by.to set)
- ok EXT4-STATE-009 supersedes EXT4-STATE-027 (EXT4-STATE-027: written_by.to set)
- ok EXT4-SUPER-055 supersedes EXT4-SUPER-054 (EXT4-SUPER-054: written_by.to set)
- ok EXT4-SUPER-073 supersedes EXT4-SUPER-079 (EXT4-SUPER-079: written_by.to set)
- ok EXT4-TIME-013 supersedes EXT4-TIME-015 (EXT4-TIME-015: written_by.to set)
- ok EXT4-TIME-015 supersedes EXT4-TIME-031 (older since (<= v2.6.28) and the workers agree)
- ok EXT4-XATTR-008 supersedes EXT4-XATTR-010 (EXT4-XATTR-010: written_by.to set)
- ok EXT4-XATTR-024 supersedes EXT4-XATTR-034 (EXT4-XATTR-034: written_by.to set)

## Reverse interacts_with links

(added 0)

## Conflicts and decisions

(conflicts between patches: 0; decisions applied in this run: 0)


## Tool outputs

### lint-catalog.py (exit 0)

```
0 problem(s)
```

### anchors/check_map.py (exit 0)

```
unmapped: 0
missing case: 0
no row: 0
extra row: 0
duplicate row: 0
1197 anchor items, 213 not-relevant, 847 cases
```

### coverage.py (exit 0)

```
# ext4 coverage log

Sources: linux v7.3, e2fsprogs v1.47.4, cache C:\Users\MichaelBisbjerg\.cache\corpus-src.

- Files in scope: 2013 (360259 lines). Test directories counted as units: 411.
- Cited (rows in cited.tsv): 359.
- Uncited (rows in uncited.tsv): 651 files or test directories, 128405 lines.
- Reading groups: 18 (lines per group: min 36, max 10000).
- Distinct cited paths matched: 372; citations counted: 5258.
- Cited paths that exist in the cache but are outside sources.json paths: 6.
- Unmatched references (not in scope, not in cache, or not a path): 1148 distinct.
- Missing sources.json paths: none.

## Reconciliation

- cited files: 339 (229945 lines)
- uncited files: 260 (71766 lines)
- files inside cited test units: 74 in 20 units (1909 lines)
- files inside uncited test units: 1340 in 391 units (56639 lines)
- sum: 2013 files, 360259 lines; files in scope: 2013, 360259 lines
- rows: 359 cited + 651 uncited (unit rows stand for several files)
- files not reached by exactly one row: 0

## Pre-sort

- Anchor symbols: 537 identifiers from the item column, 49 struct names, 286 field names (16 bare field names skipped: block, count, dot, dotdot, entries, fake, flags, hash, inode, len, limit, name, nonce, salt, signature, version).
- Rows: 104 read (60221 lines), 547 triage (68184 lines), 20 directories with triage rows. Test-directory units are scanned over all their files and counted as one row.
- Block I/O names: __bread, __bread_gfp, __breadahead, __getblk, bdev_getblk, bh_submit_read, bio_add_page, blkdev_issue_discard, blkdev_issue_zeroout, ext4_bread, ext4_bread_batch, ext4_getblk, ext4_read_bh, ext4_read_bh_lock, ext4_read_bh_nowait, ext4_sb_bread, ext4_sb_bread_unmovable, io_channel_cache_readahead, io_channel_flush, io_channel_write_byte, lseek, lseek64, pread, pread64, pwrite, pwrite64, read_cache_folio, read_mapping_page, readahead, sb_bread, sb_bread_unmovable, sb_getblk, sb_getblk_gfp, sb_issue_discard, sb_issue_zeroout, submit_bh, submit_bio, submit_bio_wait; patterns ^(io_channel_(read|write)_blk\w*|ext2fs_(read|write)_\w+|\w*_?bread\w*)$

## Citation fixes

- citation-fixes.jsonl entries: 4, applied: 0.
- Case refs that name a directory: 1; `EXT4-CRYPT-006: fs/ext4: no fscrypt (no `fscrypt`, `ENCRYPT` or crypto context code in fs/ext4 or include/linux/jbd2.h; no fs/crypto directory); bit 0x800 is EXT4_ECOMPR_FL (ext4.h:393)`
- Directory names in anchor free text (not citations, ignored): 1; `fs/jbd2`

## Unmatched references: 4 lines, see work/coverage/coverage.log.md
uncited rows: 651; set aside in sources-skipped.tsv: 651; neither cited nor set aside: 0
```
# Run 10

- cases: 847 -> 847; records changed or added: 2
- patch files pending: MERGE8.patch.jsonl
- new ids: 0; retired now: 0; conflicts decided: 0
- ledger rows: 221 -> 221; ledger ops applied: 0
- invariant leads: 73

## Ops applied per area

Counts are ops read; the figure in brackets is how many changed the record.

| Area | set (changed) | append (changed) | new | retire |
|---|---|---|---|---|
| MERGE8 | 10 (2) | 11 (0) | 0 | 1 |
| decisions | 6 (0) | 25 (0) | 0 | 0 |

## Out-of-scope past forms dropped (decisions.drop_form)

- extra op from decisions: {"field": "supersedes", "id": "EXT4-INODE-003", "op": "set", "value": "NEW-SETTLE-INODE-002", "why": "decision: INODE-001 (24-byte form) is out of scope, so the 4-byte ext3-driver form is the direct p
- extra op from decisions: {"field": "written_by", "id": "EXT4-SUPER-079", "op": "set", "value": {"from": null, "option": null, "to": "v6.0"}, "why": "orchestrator override (merge run 4): the kernel's online resize (`update_bac
- extra op from decisions: {"field": "name", "id": "NEW-DECIDE-40-002", "op": "set", "value": "Mixed i_extra_isize on one volume: inodes still at the earlier size (28 from e2fsprogs before v1.43 and kernels before v4.4, or 4 fr
- extra op from decisions: {"field": "interacts_with", "id": "NEW-DECIDE-40-002", "op": "append", "value": "EXT4-INODE-009", "why": "merge run 7: interacts_with of the merged volume-mix record"}
- extra op from decisions: {"field": "interacts_with", "id": "NEW-DECIDE-40-002", "op": "append", "value": "EXT4-INODE-012", "why": "merge run 7: interacts_with of the merged volume-mix record"}
- extra op from decisions: {"field": "notes", "id": "NEW-DECIDE-40-002", "op": "append", "value": "Also the volume mix: a volume made by e2fsprogs v1.42.4 with -I 256 (s_min_extra_isize and s_want_extra_isize 28; root and lost+
- extra op from decisions: {"field": "source", "id": "NEW-DECIDE-40-002", "op": "append", "value": {"at": "v7.3", "kind": "kernel", "ref": "fs/ext4/inode.c: __ext4_mark_inode_dirty (calls ext4_try_to_expand_extra_isize when i_e
- extra op from decisions: {"field": "source", "id": "NEW-DECIDE-40-002", "op": "append", "value": {"at": "v7.3", "kind": "kernel", "ref": "fs/ext4/ialloc.c: __ext4_new_inode (ei->i_extra_isize = sbi->s_want_extra_isize)"}, "wh
- extra op from decisions: {"field": "source", "id": "NEW-DECIDE-40-002", "op": "append", "value": {"at": "v7.3", "kind": "kernel", "ref": "fs/ext4/super.c: ext4_inode_info_init (s_want_extra_isize starts at sizeof(struct ext4_
- extra op from decisions: {"field": "source", "id": "NEW-DECIDE-40-002", "op": "append", "value": {"at": "v7.3", "kind": "kernel", "ref": "fs/ext4/ext4.h: struct ext4_inode (ends with i_version_hi and i_projid: 32 bytes after 
- extra op from decisions: {"field": "source", "id": "NEW-DECIDE-40-002", "op": "append", "value": {"at": "v1.42.4", "kind": "e2fsprogs", "ref": "lib/ext2fs/ext2_fs.h: struct ext2_inode_large (ends with i_version_hi, no i_proji
- extra op from decisions: {"field": "source", "id": "NEW-DECIDE-40-002", "op": "append", "value": {"at": "v1.43-WIP-2016-03-15", "kind": "e2fsprogs", "ref": "git: commit 080e09b4 Add project quota support (git describe --conta
- extra op from decisions: {"field": "source", "id": "NEW-DECIDE-40-002", "op": "append", "value": {"at": "v1.47.4", "kind": "e2fsprogs", "ref": "debugfs/debugfs.c: internal_dump_inode_extra ('Size of extra inode fields')"}, "w
- extra op from decisions: {"field": "notes", "id": "EXT4-TIME-013", "op": "append", "value": "Also the result of e2fsck: pass 1 (`check_inode_extra_negative_epoch`, e2fsprogs v1.43 onwards, 082ed5dc) clears the epoch bits of a
- extra op from decisions: {"field": "source", "id": "EXT4-TIME-013", "op": "append", "value": {"at": "v1.47.4", "kind": "e2fsprogs", "ref": "e2fsck/pass1.c: check_inode_extra_negative_epoch (605-608: base time has bit 31 set a
- extra op from decisions: {"field": "source", "id": "EXT4-TIME-013", "op": "append", "value": {"at": "v1.47.4", "kind": "e2fsprogs", "ref": "e2fsck/problem.c: PR_1_EA_TIME_OUT_OF_RANGE (lines 1245-1248, PROMPT_FIX, PR_PREEN_OK
- extra op from decisions: {"field": "source", "id": "EXT4-TIME-013", "op": "append", "value": {"at": "v1.43", "kind": "e2fsprogs", "ref": "git history: 082ed5dc e2fsck: correct ext4 dates generated by old kernels (git describe
- extra op from decisions: {"field": "notes", "id": "EXT4-JOURNAL-034", "op": "append", "value": "Also the result of a read-write mount by a kernel from v3.18 of a journal with CSUM_V2: `set_journal_csum_feature_set` (after rec
- extra op from decisions: {"field": "source", "id": "EXT4-JOURNAL-034", "op": "append", "value": {"at": "v7.3", "kind": "kernel", "ref": "fs/ext4/super.c: set_journal_csum_feature_set (lines 4140-4175: jbd2_journal_clear_featu
- extra op from decisions: {"field": "source", "id": "EXT4-JOURNAL-034", "op": "append", "value": {"at": "v3.18-rc2", "kind": "kernel-history", "ref": "feb8c6d3dd0f jbd2: fix journal checksum feature flag handling (clears all t
- extra op from decisions: {"field": "source", "id": "EXT4-JOURNAL-034", "op": "append", "value": {"at": "v7.3", "kind": "kernel", "ref": "fs/jbd2/journal.c: jbd2_journal_set_features (lines 2295-2350: sets s_checksum_type to c
- extra op from decisions: {"field": "source", "id": "EXT4-JOURNAL-034", "op": "append", "value": {"at": "v3.17", "kind": "kernel", "ref": "fs/ext4/super.c: set_journal_csum_feature_set (lines 3176-3210: CSUM_V3 set, CSUM_V2 no
- extra op from decisions: {"field": "written_by", "id": "EXT4-DIR-023", "op": "set", "value": {"from": "<= v2.6.28", "option": "fuse2fs (e2fsprogs v1.47.4): unlink, rmdir or rename that removes an entry that has a predecessor 
- extra op from decisions: {"field": "written_by", "id": "EXT4-DIR-024", "op": "set", "value": {"from": "<= v2.6.28", "option": "fuse2fs (e2fsprogs v1.47.4): unlink, rmdir or rename that removes the first entry of a block (`ext
- extra op from decisions: {"field": "written_by", "id": "EXT4-STATE-025", "op": "set", "value": {"from": "v2.6.36", "option": "fuse2fs (e2fsprogs v1.47.4): an operation that fails with an I/O error, a corruption error or a ful
- extra op from decisions: {"field": "notes", "id": "EXT4-DIR-023", "op": "append", "value": "Also written by fuse2fs of e2fsprogs v1.47.4 on a normal unlink of a file that has a predecessor entry: `unlink_file_by_name` calls `
- extra op from decisions: {"field": "source", "id": "EXT4-DIR-023", "op": "append", "value": {"at": "v1.47.4", "kind": "e2fsprogs", "ref": "lib/ext2fs/unlink.c: unlink_proc, ext2fs_unlink; misc/fuse2fs.c: unlink_file_by_name, 
- extra op from decisions: {"field": "notes", "id": "EXT4-DIR-024", "op": "append", "value": "Also written by fuse2fs of e2fsprogs v1.47.4 when the first entry of a block is unlinked: `ext2fs_unlink` (`unlink_proc`, offset 0) s
- extra op from decisions: {"field": "source", "id": "EXT4-DIR-024", "op": "append", "value": {"at": "v1.47.4", "kind": "e2fsprogs", "ref": "lib/ext2fs/unlink.c: unlink_proc, ext2fs_unlink; misc/fuse2fs.c: unlink_file_by_name, 
- extra op from decisions: {"field": "notes", "id": "EXT4-STATE-025", "op": "append", "value": "Also written by fuse2fs of e2fsprogs v1.47.4: `__translate_error` (misc/fuse2fs.c) records an I/O error (EIO, EILSEQ, EUCLEAN), a l
- extra op from decisions: {"field": "source", "id": "EXT4-STATE-025", "op": "append", "value": {"at": "v1.47.4", "kind": "e2fsprogs", "ref": "misc/fuse2fs.c: __translate_error (error log without errcode)"}, "why": "merge run 7

## supersedes / superseded_by direction

- ok EXT4-CASEFOLD-001 supersedes EXT4-CASEFOLD-018 (EXT4-CASEFOLD-018: written_by.to set)
- ok EXT4-CASEFOLD-023 supersedes EXT4-CASEFOLD-031 (EXT4-CASEFOLD-031: written_by.to set)
- ok EXT4-CRYPT-004 supersedes EXT4-CRYPT-005 (older since and the workers agree)
- ok EXT4-CRYPT-001 supersedes EXT4-CRYPT-042 (EXT4-CRYPT-042: written_by.to set)
- ok EXT4-DIR-007 supersedes EXT4-DIR-023 (EXT4-DIR-023: written_by.to set)
- ok EXT4-DIR-008 supersedes EXT4-DIR-024 (EXT4-DIR-024: written_by.to set)
- ok EXT4-EAINODE-013 supersedes EXT4-EAINODE-021 (EXT4-EAINODE-021: written_by.to set)
- ok EXT4-EXTENTS-027 supersedes EXT4-EXTENTS-030 (EXT4-EXTENTS-030: written_by.to set)
- ok EXT4-FASTCOMMIT-009 supersedes EXT4-FASTCOMMIT-027 (EXT4-FASTCOMMIT-027: written_by.to set)
- ok EXT4-FASTCOMMIT-026 supersedes EXT4-FASTCOMMIT-030 (EXT4-FASTCOMMIT-030: written_by.to set)
- ok EXT4-GROUPS-018 supersedes EXT4-GROUPS-037 (EXT4-GROUPS-037: written_by.to set)
- ok EXT4-GROUPS-037 supersedes EXT4-GROUPS-040 (workers agree on the direction (no written_by.to or since evidence))
- ok EXT4-HTREE-028 supersedes EXT4-HTREE-026 (EXT4-HTREE-026: written_by.to set)
- ok EXT4-IFLAGS-018 supersedes EXT4-IFLAGS-020 (EXT4-IFLAGS-020: written_by.to set)
- ok EXT4-INLINE-030 supersedes EXT4-INLINE-035 (EXT4-INLINE-035: written_by.to set)
- ok EXT4-INLINE-012 supersedes EXT4-INLINE-038 (EXT4-INLINE-038: written_by.to set)
- ok EXT4-INLINE-036 supersedes EXT4-INLINE-039 (EXT4-INLINE-039: written_by.to set)
- ok EXT4-INODE-002 supersedes EXT4-INODE-003 (EXT4-INODE-003: written_by.to set)
- ok EXT4-INODE-028 supersedes EXT4-INODE-038 (EXT4-INODE-038: written_by.to set)
- ok EXT4-INODE-003 supersedes EXT4-INODE-039 (workers agree on the direction (no written_by.to or since evidence))
- ok EXT4-JOURNAL-034 supersedes EXT4-JOURNAL-033 (EXT4-JOURNAL-033: written_by.to set)
- ok EXT4-JOURNAL-035 supersedes EXT4-JOURNAL-052 (EXT4-JOURNAL-052: written_by.to set)
- ok EXT4-JOURNAL-017 supersedes EXT4-JOURNAL-058 (EXT4-JOURNAL-058: written_by.to set)
- ok EXT4-JOURNAL-033 supersedes EXT4-JOURNAL-059 (older since and the workers agree)
- ok EXT4-LINKS-005 supersedes EXT4-LINKS-009 (EXT4-LINKS-009: written_by.to set)
- ok EXT4-LINKS-006 supersedes EXT4-LINKS-010 (EXT4-LINKS-010: written_by.to set)
- ok EXT4-NAMES-015 supersedes EXT4-NAMES-018 (EXT4-NAMES-018: written_by.to set)
- ok EXT4-ORPHAN-010 supersedes EXT4-ORPHAN-021 (EXT4-ORPHAN-021: written_by.to set)
- ok EXT4-ORPHAN-005 supersedes EXT4-ORPHAN-022 (EXT4-ORPHAN-022: written_by.to set)
- ok EXT4-OWNER-008 supersedes EXT4-OWNER-012 (EXT4-OWNER-012: written_by.to set)
- ok EXT4-QUOTA-001 supersedes EXT4-QUOTA-019 (EXT4-QUOTA-019: written_by.to set)
- ok EXT4-RESIZE-005 supersedes EXT4-RESIZE-006 (EXT4-RESIZE-006: written_by.to set)
- ok EXT4-RESIZE-010 supersedes EXT4-RESIZE-020 (EXT4-RESIZE-020: written_by.to set)
- ok EXT4-SPECIALINO-006 supersedes EXT4-SPECIALINO-028 (EXT4-SPECIALINO-028: written_by.to set)
- ok EXT4-STATE-007 supersedes EXT4-STATE-025 (EXT4-STATE-025: written_by.to set)
- ok EXT4-STATE-005 supersedes EXT4-STATE-026 (EXT4-STATE-026: written_by.to set)
- ok EXT4-STATE-009 supersedes EXT4-STATE-027 (EXT4-STATE-027: written_by.to set)
- ok EXT4-SUPER-055 supersedes EXT4-SUPER-054 (EXT4-SUPER-054: written_by.to set)
- ok EXT4-SUPER-073 supersedes EXT4-SUPER-079 (EXT4-SUPER-079: written_by.to set)
- ok EXT4-TIME-013 supersedes EXT4-TIME-015 (EXT4-TIME-015: written_by.to set)
- ok EXT4-TIME-015 supersedes EXT4-TIME-031 (older since (<= v2.6.28) and the workers agree)
- ok EXT4-XATTR-008 supersedes EXT4-XATTR-010 (EXT4-XATTR-010: written_by.to set)
- ok EXT4-XATTR-024 supersedes EXT4-XATTR-034 (EXT4-XATTR-034: written_by.to set)

## Reverse interacts_with links

(added 0)

## Conflicts and decisions

(conflicts between patches: 0; decisions applied in this run: 0)


## Tool outputs

### lint-catalog.py (exit 0)

```
0 problem(s)
```

### anchors/check_map.py (exit 0)

```
unmapped: 0
missing case: 0
no row: 0
extra row: 0
duplicate row: 0
1197 anchor items, 213 not-relevant, 847 cases
```

### coverage.py (exit 0)

```
# ext4 coverage log

Sources: linux v7.3, e2fsprogs v1.47.4, cache C:\Users\MichaelBisbjerg\.cache\corpus-src.

- Files in scope: 2013 (360259 lines). Test directories counted as units: 411.
- Cited (rows in cited.tsv): 359.
- Uncited (rows in uncited.tsv): 651 files or test directories, 128405 lines.
- Reading groups: 18 (lines per group: min 36, max 10000).
- Distinct cited paths matched: 372; citations counted: 5258.
- Cited paths that exist in the cache but are outside sources.json paths: 6.
- Unmatched references (not in scope, not in cache, or not a path): 1147 distinct.
- Missing sources.json paths: none.

## Reconciliation

- cited files: 339 (229945 lines)
- uncited files: 260 (71766 lines)
- files inside cited test units: 74 in 20 units (1909 lines)
- files inside uncited test units: 1340 in 391 units (56639 lines)
- sum: 2013 files, 360259 lines; files in scope: 2013, 360259 lines
- rows: 359 cited + 651 uncited (unit rows stand for several files)
- files not reached by exactly one row: 0

## Pre-sort

- Anchor symbols: 537 identifiers from the item column, 49 struct names, 286 field names (16 bare field names skipped: block, count, dot, dotdot, entries, fake, flags, hash, inode, len, limit, name, nonce, salt, signature, version).
- Rows: 104 read (60221 lines), 547 triage (68184 lines), 20 directories with triage rows. Test-directory units are scanned over all their files and counted as one row.
- Block I/O names: __bread, __bread_gfp, __breadahead, __getblk, bdev_getblk, bh_submit_read, bio_add_page, blkdev_issue_discard, blkdev_issue_zeroout, ext4_bread, ext4_bread_batch, ext4_getblk, ext4_read_bh, ext4_read_bh_lock, ext4_read_bh_nowait, ext4_sb_bread, ext4_sb_bread_unmovable, io_channel_cache_readahead, io_channel_flush, io_channel_write_byte, lseek, lseek64, pread, pread64, pwrite, pwrite64, read_cache_folio, read_mapping_page, readahead, sb_bread, sb_bread_unmovable, sb_getblk, sb_getblk_gfp, sb_issue_discard, sb_issue_zeroout, submit_bh, submit_bio, submit_bio_wait; patterns ^(io_channel_(read|write)_blk\w*|ext2fs_(read|write)_\w+|\w*_?bread\w*)$

## Citation fixes

- citation-fixes.jsonl entries: 4, applied: 0.
- Case refs that name a directory: 1; `EXT4-CRYPT-006: fs/ext4: no fscrypt (no `fscrypt`, `ENCRYPT` or crypto context code in fs/ext4 or include/linux/jbd2.h; no fs/crypto directory); bit 0x800 is EXT4_ECOMPR_FL (ext4.h:393)`
- Directory names in anchor free text (not citations, ignored): 1; `fs/jbd2`

## Unmatched references: 4 lines, see work/coverage/coverage.log.md
uncited rows: 651; set aside in sources-skipped.tsv: 651; neither cited nor set aside: 0
```
# Run 11

- cases: 847 -> 847; records changed or added: 2
- patch files pending: v1.47.3.patch.jsonl
- new ids: 0; retired now: 0; conflicts decided: 0
- ledger rows: 225 -> 225; ledger ops applied: 0
- invariant leads: 73

## Ops applied per area

Counts are ops read; the figure in brackets is how many changed the record.

| Area | set (changed) | append (changed) | new | retire |
|---|---|---|---|---|
| decisions | 6 (0) | 25 (0) | 0 | 0 |
| v1.47.3 | 0 (0) | 2 (2) | 0 | 0 |

## Out-of-scope past forms dropped (decisions.drop_form)

- extra op from decisions: {"field": "supersedes", "id": "EXT4-INODE-003", "op": "set", "value": "NEW-SETTLE-INODE-002", "why": "decision: INODE-001 (24-byte form) is out of scope, so the 4-byte ext3-driver form is the direct p
- extra op from decisions: {"field": "written_by", "id": "EXT4-SUPER-079", "op": "set", "value": {"from": null, "option": null, "to": "v6.0"}, "why": "orchestrator override (merge run 4): the kernel's online resize (`update_bac
- extra op from decisions: {"field": "name", "id": "NEW-DECIDE-40-002", "op": "set", "value": "Mixed i_extra_isize on one volume: inodes still at the earlier size (28 from e2fsprogs before v1.43 and kernels before v4.4, or 4 fr
- extra op from decisions: {"field": "interacts_with", "id": "NEW-DECIDE-40-002", "op": "append", "value": "EXT4-INODE-009", "why": "merge run 7: interacts_with of the merged volume-mix record"}
- extra op from decisions: {"field": "interacts_with", "id": "NEW-DECIDE-40-002", "op": "append", "value": "EXT4-INODE-012", "why": "merge run 7: interacts_with of the merged volume-mix record"}
- extra op from decisions: {"field": "notes", "id": "NEW-DECIDE-40-002", "op": "append", "value": "Also the volume mix: a volume made by e2fsprogs v1.42.4 with -I 256 (s_min_extra_isize and s_want_extra_isize 28; root and lost+
- extra op from decisions: {"field": "source", "id": "NEW-DECIDE-40-002", "op": "append", "value": {"at": "v7.3", "kind": "kernel", "ref": "fs/ext4/inode.c: __ext4_mark_inode_dirty (calls ext4_try_to_expand_extra_isize when i_e
- extra op from decisions: {"field": "source", "id": "NEW-DECIDE-40-002", "op": "append", "value": {"at": "v7.3", "kind": "kernel", "ref": "fs/ext4/ialloc.c: __ext4_new_inode (ei->i_extra_isize = sbi->s_want_extra_isize)"}, "wh
- extra op from decisions: {"field": "source", "id": "NEW-DECIDE-40-002", "op": "append", "value": {"at": "v7.3", "kind": "kernel", "ref": "fs/ext4/super.c: ext4_inode_info_init (s_want_extra_isize starts at sizeof(struct ext4_
- extra op from decisions: {"field": "source", "id": "NEW-DECIDE-40-002", "op": "append", "value": {"at": "v7.3", "kind": "kernel", "ref": "fs/ext4/ext4.h: struct ext4_inode (ends with i_version_hi and i_projid: 32 bytes after 
- extra op from decisions: {"field": "source", "id": "NEW-DECIDE-40-002", "op": "append", "value": {"at": "v1.42.4", "kind": "e2fsprogs", "ref": "lib/ext2fs/ext2_fs.h: struct ext2_inode_large (ends with i_version_hi, no i_proji
- extra op from decisions: {"field": "source", "id": "NEW-DECIDE-40-002", "op": "append", "value": {"at": "v1.43-WIP-2016-03-15", "kind": "e2fsprogs", "ref": "git: commit 080e09b4 Add project quota support (git describe --conta
- extra op from decisions: {"field": "source", "id": "NEW-DECIDE-40-002", "op": "append", "value": {"at": "v1.47.4", "kind": "e2fsprogs", "ref": "debugfs/debugfs.c: internal_dump_inode_extra ('Size of extra inode fields')"}, "w
- extra op from decisions: {"field": "notes", "id": "EXT4-TIME-013", "op": "append", "value": "Also the result of e2fsck: pass 1 (`check_inode_extra_negative_epoch`, e2fsprogs v1.43 onwards, 082ed5dc) clears the epoch bits of a
- extra op from decisions: {"field": "source", "id": "EXT4-TIME-013", "op": "append", "value": {"at": "v1.47.4", "kind": "e2fsprogs", "ref": "e2fsck/pass1.c: check_inode_extra_negative_epoch (605-608: base time has bit 31 set a
- extra op from decisions: {"field": "source", "id": "EXT4-TIME-013", "op": "append", "value": {"at": "v1.47.4", "kind": "e2fsprogs", "ref": "e2fsck/problem.c: PR_1_EA_TIME_OUT_OF_RANGE (lines 1245-1248, PROMPT_FIX, PR_PREEN_OK
- extra op from decisions: {"field": "source", "id": "EXT4-TIME-013", "op": "append", "value": {"at": "v1.43", "kind": "e2fsprogs", "ref": "git history: 082ed5dc e2fsck: correct ext4 dates generated by old kernels (git describe
- extra op from decisions: {"field": "notes", "id": "EXT4-JOURNAL-034", "op": "append", "value": "Also the result of a read-write mount by a kernel from v3.18 of a journal with CSUM_V2: `set_journal_csum_feature_set` (after rec
- extra op from decisions: {"field": "source", "id": "EXT4-JOURNAL-034", "op": "append", "value": {"at": "v7.3", "kind": "kernel", "ref": "fs/ext4/super.c: set_journal_csum_feature_set (lines 4140-4175: jbd2_journal_clear_featu
- extra op from decisions: {"field": "source", "id": "EXT4-JOURNAL-034", "op": "append", "value": {"at": "v3.18-rc2", "kind": "kernel-history", "ref": "feb8c6d3dd0f jbd2: fix journal checksum feature flag handling (clears all t
- extra op from decisions: {"field": "source", "id": "EXT4-JOURNAL-034", "op": "append", "value": {"at": "v7.3", "kind": "kernel", "ref": "fs/jbd2/journal.c: jbd2_journal_set_features (lines 2295-2350: sets s_checksum_type to c
- extra op from decisions: {"field": "source", "id": "EXT4-JOURNAL-034", "op": "append", "value": {"at": "v3.17", "kind": "kernel", "ref": "fs/ext4/super.c: set_journal_csum_feature_set (lines 3176-3210: CSUM_V3 set, CSUM_V2 no
- extra op from decisions: {"field": "written_by", "id": "EXT4-DIR-023", "op": "set", "value": {"from": "<= v2.6.28", "option": "fuse2fs (e2fsprogs v1.47.4): unlink, rmdir or rename that removes an entry that has a predecessor 
- extra op from decisions: {"field": "written_by", "id": "EXT4-DIR-024", "op": "set", "value": {"from": "<= v2.6.28", "option": "fuse2fs (e2fsprogs v1.47.4): unlink, rmdir or rename that removes the first entry of a block (`ext
- extra op from decisions: {"field": "written_by", "id": "EXT4-STATE-025", "op": "set", "value": {"from": "v2.6.36", "option": "fuse2fs (e2fsprogs v1.47.4): an operation that fails with an I/O error, a corruption error or a ful
- extra op from decisions: {"field": "notes", "id": "EXT4-DIR-023", "op": "append", "value": "Also written by fuse2fs of e2fsprogs v1.47.4 on a normal unlink of a file that has a predecessor entry: `unlink_file_by_name` calls `
- extra op from decisions: {"field": "source", "id": "EXT4-DIR-023", "op": "append", "value": {"at": "v1.47.4", "kind": "e2fsprogs", "ref": "lib/ext2fs/unlink.c: unlink_proc, ext2fs_unlink; misc/fuse2fs.c: unlink_file_by_name, 
- extra op from decisions: {"field": "notes", "id": "EXT4-DIR-024", "op": "append", "value": "Also written by fuse2fs of e2fsprogs v1.47.4 when the first entry of a block is unlinked: `ext2fs_unlink` (`unlink_proc`, offset 0) s
- extra op from decisions: {"field": "source", "id": "EXT4-DIR-024", "op": "append", "value": {"at": "v1.47.4", "kind": "e2fsprogs", "ref": "lib/ext2fs/unlink.c: unlink_proc, ext2fs_unlink; misc/fuse2fs.c: unlink_file_by_name, 
- extra op from decisions: {"field": "notes", "id": "EXT4-STATE-025", "op": "append", "value": "Also written by fuse2fs of e2fsprogs v1.47.4: `__translate_error` (misc/fuse2fs.c) records an I/O error (EIO, EILSEQ, EUCLEAN), a l
- extra op from decisions: {"field": "source", "id": "EXT4-STATE-025", "op": "append", "value": {"at": "v1.47.4", "kind": "e2fsprogs", "ref": "misc/fuse2fs.c: __translate_error (error log without errcode)"}, "why": "merge run 7

## supersedes / superseded_by direction

- ok EXT4-CASEFOLD-001 supersedes EXT4-CASEFOLD-018 (EXT4-CASEFOLD-018: written_by.to set)
- ok EXT4-CASEFOLD-023 supersedes EXT4-CASEFOLD-031 (EXT4-CASEFOLD-031: written_by.to set)
- ok EXT4-CRYPT-004 supersedes EXT4-CRYPT-005 (older since and the workers agree)
- ok EXT4-CRYPT-001 supersedes EXT4-CRYPT-042 (EXT4-CRYPT-042: written_by.to set)
- ok EXT4-DIR-007 supersedes EXT4-DIR-023 (EXT4-DIR-023: written_by.to set)
- ok EXT4-DIR-008 supersedes EXT4-DIR-024 (EXT4-DIR-024: written_by.to set)
- ok EXT4-EAINODE-013 supersedes EXT4-EAINODE-021 (EXT4-EAINODE-021: written_by.to set)
- ok EXT4-EXTENTS-027 supersedes EXT4-EXTENTS-030 (EXT4-EXTENTS-030: written_by.to set)
- ok EXT4-FASTCOMMIT-009 supersedes EXT4-FASTCOMMIT-027 (EXT4-FASTCOMMIT-027: written_by.to set)
- ok EXT4-FASTCOMMIT-026 supersedes EXT4-FASTCOMMIT-030 (EXT4-FASTCOMMIT-030: written_by.to set)
- ok EXT4-GROUPS-018 supersedes EXT4-GROUPS-037 (EXT4-GROUPS-037: written_by.to set)
- ok EXT4-GROUPS-037 supersedes EXT4-GROUPS-040 (workers agree on the direction (no written_by.to or since evidence))
- ok EXT4-HTREE-028 supersedes EXT4-HTREE-026 (EXT4-HTREE-026: written_by.to set)
- ok EXT4-IFLAGS-018 supersedes EXT4-IFLAGS-020 (EXT4-IFLAGS-020: written_by.to set)
- ok EXT4-INLINE-030 supersedes EXT4-INLINE-035 (EXT4-INLINE-035: written_by.to set)
- ok EXT4-INLINE-012 supersedes EXT4-INLINE-038 (EXT4-INLINE-038: written_by.to set)
- ok EXT4-INLINE-036 supersedes EXT4-INLINE-039 (EXT4-INLINE-039: written_by.to set)
- ok EXT4-INODE-002 supersedes EXT4-INODE-003 (EXT4-INODE-003: written_by.to set)
- ok EXT4-INODE-028 supersedes EXT4-INODE-038 (EXT4-INODE-038: written_by.to set)
- ok EXT4-INODE-003 supersedes EXT4-INODE-039 (workers agree on the direction (no written_by.to or since evidence))
- ok EXT4-JOURNAL-034 supersedes EXT4-JOURNAL-033 (EXT4-JOURNAL-033: written_by.to set)
- ok EXT4-JOURNAL-035 supersedes EXT4-JOURNAL-052 (EXT4-JOURNAL-052: written_by.to set)
- ok EXT4-JOURNAL-017 supersedes EXT4-JOURNAL-058 (EXT4-JOURNAL-058: written_by.to set)
- ok EXT4-JOURNAL-033 supersedes EXT4-JOURNAL-059 (older since and the workers agree)
- ok EXT4-LINKS-005 supersedes EXT4-LINKS-009 (EXT4-LINKS-009: written_by.to set)
- ok EXT4-LINKS-006 supersedes EXT4-LINKS-010 (EXT4-LINKS-010: written_by.to set)
- ok EXT4-NAMES-015 supersedes EXT4-NAMES-018 (EXT4-NAMES-018: written_by.to set)
- ok EXT4-ORPHAN-010 supersedes EXT4-ORPHAN-021 (EXT4-ORPHAN-021: written_by.to set)
- ok EXT4-ORPHAN-005 supersedes EXT4-ORPHAN-022 (EXT4-ORPHAN-022: written_by.to set)
- ok EXT4-OWNER-008 supersedes EXT4-OWNER-012 (EXT4-OWNER-012: written_by.to set)
- ok EXT4-QUOTA-001 supersedes EXT4-QUOTA-019 (EXT4-QUOTA-019: written_by.to set)
- ok EXT4-RESIZE-005 supersedes EXT4-RESIZE-006 (EXT4-RESIZE-006: written_by.to set)
- ok EXT4-RESIZE-010 supersedes EXT4-RESIZE-020 (EXT4-RESIZE-020: written_by.to set)
- ok EXT4-SPECIALINO-006 supersedes EXT4-SPECIALINO-028 (EXT4-SPECIALINO-028: written_by.to set)
- ok EXT4-STATE-007 supersedes EXT4-STATE-025 (EXT4-STATE-025: written_by.to set)
- ok EXT4-STATE-005 supersedes EXT4-STATE-026 (EXT4-STATE-026: written_by.to set)
- ok EXT4-STATE-009 supersedes EXT4-STATE-027 (EXT4-STATE-027: written_by.to set)
- ok EXT4-SUPER-055 supersedes EXT4-SUPER-054 (EXT4-SUPER-054: written_by.to set)
- ok EXT4-SUPER-073 supersedes EXT4-SUPER-079 (EXT4-SUPER-079: written_by.to set)
- ok EXT4-TIME-013 supersedes EXT4-TIME-015 (EXT4-TIME-015: written_by.to set)
- ok EXT4-TIME-015 supersedes EXT4-TIME-031 (older since (<= v2.6.28) and the workers agree)
- ok EXT4-XATTR-008 supersedes EXT4-XATTR-010 (EXT4-XATTR-010: written_by.to set)
- ok EXT4-XATTR-024 supersedes EXT4-XATTR-034 (EXT4-XATTR-034: written_by.to set)

## Reverse interacts_with links

(added 0)

## Conflicts and decisions

(conflicts between patches: 0; decisions applied in this run: 0)


## Tool outputs

### lint-catalog.py (exit 0)

```
0 problem(s)
```

### anchors/check_map.py (exit 0)

```
unmapped: 0
missing case: 0
no row: 0
extra row: 0
duplicate row: 0
1197 anchor items, 213 not-relevant, 847 cases
```

### coverage.py (exit 0)

```
# ext4 coverage log

Sources: linux v7.3, e2fsprogs v1.47.4, cache C:\Users\MichaelBisbjerg\.cache\corpus-src.

- Files in scope: 2013 (360259 lines). Test directories counted as units: 411.
- Cited (rows in cited.tsv): 359.
- Uncited (rows in uncited.tsv): 651 files or test directories, 128405 lines.
- Reading groups: 18 (lines per group: min 36, max 10000).
- Distinct cited paths matched: 372; citations counted: 5260.
- Cited paths that exist in the cache but are outside sources.json paths: 6.
- Unmatched references (not in scope, not in cache, or not a path): 1147 distinct.
- Missing sources.json paths: none.

## Reconciliation

- cited files: 339 (229945 lines)
- uncited files: 260 (71766 lines)
- files inside cited test units: 74 in 20 units (1909 lines)
- files inside uncited test units: 1340 in 391 units (56639 lines)
- sum: 2013 files, 360259 lines; files in scope: 2013, 360259 lines
- rows: 359 cited + 651 uncited (unit rows stand for several files)
- files not reached by exactly one row: 0

## Pre-sort

- Anchor symbols: 537 identifiers from the item column, 49 struct names, 286 field names (16 bare field names skipped: block, count, dot, dotdot, entries, fake, flags, hash, inode, len, limit, name, nonce, salt, signature, version).
- Rows: 104 read (60221 lines), 547 triage (68184 lines), 20 directories with triage rows. Test-directory units are scanned over all their files and counted as one row.
- Block I/O names: __bread, __bread_gfp, __breadahead, __getblk, bdev_getblk, bh_submit_read, bio_add_page, blkdev_issue_discard, blkdev_issue_zeroout, ext4_bread, ext4_bread_batch, ext4_getblk, ext4_read_bh, ext4_read_bh_lock, ext4_read_bh_nowait, ext4_sb_bread, ext4_sb_bread_unmovable, io_channel_cache_readahead, io_channel_flush, io_channel_write_byte, lseek, lseek64, pread, pread64, pwrite, pwrite64, read_cache_folio, read_mapping_page, readahead, sb_bread, sb_bread_unmovable, sb_getblk, sb_getblk_gfp, sb_issue_discard, sb_issue_zeroout, submit_bh, submit_bio, submit_bio_wait; patterns ^(io_channel_(read|write)_blk\w*|ext2fs_(read|write)_\w+|\w*_?bread\w*)$

## Citation fixes

- citation-fixes.jsonl entries: 4, applied: 0.
- Case refs that name a directory: 1; `EXT4-CRYPT-006: fs/ext4: no fscrypt (no `fscrypt`, `ENCRYPT` or crypto context code in fs/ext4 or include/linux/jbd2.h; no fs/crypto directory); bit 0x800 is EXT4_ECOMPR_FL (ext4.h:393)`
- Directory names in anchor free text (not citations, ignored): 1; `fs/jbd2`

## Unmatched references: 4 lines, see work/coverage/coverage.log.md
uncited rows: 651; set aside in sources-skipped.tsv: 651; neither cited nor set aside: 0
```
# Run 12

- cases: 847 -> 847; records changed or added: 1
- patch files pending: MERGE8.patch.jsonl
- new ids: 0; retired now: 0; conflicts decided: 0
- ledger rows: 225 -> 225; ledger ops applied: 0
- invariant leads: 73

## Ops applied per area

Counts are ops read; the figure in brackets is how many changed the record.

| Area | set (changed) | append (changed) | new | retire |
|---|---|---|---|---|
| MERGE8 | 11 (1) | 11 (0) | 0 | 1 |
| decisions | 6 (0) | 25 (0) | 0 | 0 |

## Out-of-scope past forms dropped (decisions.drop_form)

- extra op from decisions: {"field": "supersedes", "id": "EXT4-INODE-003", "op": "set", "value": "NEW-SETTLE-INODE-002", "why": "decision: INODE-001 (24-byte form) is out of scope, so the 4-byte ext3-driver form is the direct p
- extra op from decisions: {"field": "written_by", "id": "EXT4-SUPER-079", "op": "set", "value": {"from": null, "option": null, "to": "v6.0"}, "why": "orchestrator override (merge run 4): the kernel's online resize (`update_bac
- extra op from decisions: {"field": "name", "id": "NEW-DECIDE-40-002", "op": "set", "value": "Mixed i_extra_isize on one volume: inodes still at the earlier size (28 from e2fsprogs before v1.43 and kernels before v4.4, or 4 fr
- extra op from decisions: {"field": "interacts_with", "id": "NEW-DECIDE-40-002", "op": "append", "value": "EXT4-INODE-009", "why": "merge run 7: interacts_with of the merged volume-mix record"}
- extra op from decisions: {"field": "interacts_with", "id": "NEW-DECIDE-40-002", "op": "append", "value": "EXT4-INODE-012", "why": "merge run 7: interacts_with of the merged volume-mix record"}
- extra op from decisions: {"field": "notes", "id": "NEW-DECIDE-40-002", "op": "append", "value": "Also the volume mix: a volume made by e2fsprogs v1.42.4 with -I 256 (s_min_extra_isize and s_want_extra_isize 28; root and lost+
- extra op from decisions: {"field": "source", "id": "NEW-DECIDE-40-002", "op": "append", "value": {"at": "v7.3", "kind": "kernel", "ref": "fs/ext4/inode.c: __ext4_mark_inode_dirty (calls ext4_try_to_expand_extra_isize when i_e
- extra op from decisions: {"field": "source", "id": "NEW-DECIDE-40-002", "op": "append", "value": {"at": "v7.3", "kind": "kernel", "ref": "fs/ext4/ialloc.c: __ext4_new_inode (ei->i_extra_isize = sbi->s_want_extra_isize)"}, "wh
- extra op from decisions: {"field": "source", "id": "NEW-DECIDE-40-002", "op": "append", "value": {"at": "v7.3", "kind": "kernel", "ref": "fs/ext4/super.c: ext4_inode_info_init (s_want_extra_isize starts at sizeof(struct ext4_
- extra op from decisions: {"field": "source", "id": "NEW-DECIDE-40-002", "op": "append", "value": {"at": "v7.3", "kind": "kernel", "ref": "fs/ext4/ext4.h: struct ext4_inode (ends with i_version_hi and i_projid: 32 bytes after 
- extra op from decisions: {"field": "source", "id": "NEW-DECIDE-40-002", "op": "append", "value": {"at": "v1.42.4", "kind": "e2fsprogs", "ref": "lib/ext2fs/ext2_fs.h: struct ext2_inode_large (ends with i_version_hi, no i_proji
- extra op from decisions: {"field": "source", "id": "NEW-DECIDE-40-002", "op": "append", "value": {"at": "v1.43-WIP-2016-03-15", "kind": "e2fsprogs", "ref": "git: commit 080e09b4 Add project quota support (git describe --conta
- extra op from decisions: {"field": "source", "id": "NEW-DECIDE-40-002", "op": "append", "value": {"at": "v1.47.4", "kind": "e2fsprogs", "ref": "debugfs/debugfs.c: internal_dump_inode_extra ('Size of extra inode fields')"}, "w
- extra op from decisions: {"field": "notes", "id": "EXT4-TIME-013", "op": "append", "value": "Also the result of e2fsck: pass 1 (`check_inode_extra_negative_epoch`, e2fsprogs v1.43 onwards, 082ed5dc) clears the epoch bits of a
- extra op from decisions: {"field": "source", "id": "EXT4-TIME-013", "op": "append", "value": {"at": "v1.47.4", "kind": "e2fsprogs", "ref": "e2fsck/pass1.c: check_inode_extra_negative_epoch (605-608: base time has bit 31 set a
- extra op from decisions: {"field": "source", "id": "EXT4-TIME-013", "op": "append", "value": {"at": "v1.47.4", "kind": "e2fsprogs", "ref": "e2fsck/problem.c: PR_1_EA_TIME_OUT_OF_RANGE (lines 1245-1248, PROMPT_FIX, PR_PREEN_OK
- extra op from decisions: {"field": "source", "id": "EXT4-TIME-013", "op": "append", "value": {"at": "v1.43", "kind": "e2fsprogs", "ref": "git history: 082ed5dc e2fsck: correct ext4 dates generated by old kernels (git describe
- extra op from decisions: {"field": "notes", "id": "EXT4-JOURNAL-034", "op": "append", "value": "Also the result of a read-write mount by a kernel from v3.18 of a journal with CSUM_V2: `set_journal_csum_feature_set` (after rec
- extra op from decisions: {"field": "source", "id": "EXT4-JOURNAL-034", "op": "append", "value": {"at": "v7.3", "kind": "kernel", "ref": "fs/ext4/super.c: set_journal_csum_feature_set (lines 4140-4175: jbd2_journal_clear_featu
- extra op from decisions: {"field": "source", "id": "EXT4-JOURNAL-034", "op": "append", "value": {"at": "v3.18-rc2", "kind": "kernel-history", "ref": "feb8c6d3dd0f jbd2: fix journal checksum feature flag handling (clears all t
- extra op from decisions: {"field": "source", "id": "EXT4-JOURNAL-034", "op": "append", "value": {"at": "v7.3", "kind": "kernel", "ref": "fs/jbd2/journal.c: jbd2_journal_set_features (lines 2295-2350: sets s_checksum_type to c
- extra op from decisions: {"field": "source", "id": "EXT4-JOURNAL-034", "op": "append", "value": {"at": "v3.17", "kind": "kernel", "ref": "fs/ext4/super.c: set_journal_csum_feature_set (lines 3176-3210: CSUM_V3 set, CSUM_V2 no
- extra op from decisions: {"field": "written_by", "id": "EXT4-DIR-023", "op": "set", "value": {"from": "<= v2.6.28", "option": "fuse2fs (e2fsprogs v1.47.4): unlink, rmdir or rename that removes an entry that has a predecessor 
- extra op from decisions: {"field": "written_by", "id": "EXT4-DIR-024", "op": "set", "value": {"from": "<= v2.6.28", "option": "fuse2fs (e2fsprogs v1.47.4): unlink, rmdir or rename that removes the first entry of a block (`ext
- extra op from decisions: {"field": "written_by", "id": "EXT4-STATE-025", "op": "set", "value": {"from": "v2.6.36", "option": "fuse2fs (e2fsprogs v1.47.4): an operation that fails with an I/O error, a corruption error or a ful
- extra op from decisions: {"field": "notes", "id": "EXT4-DIR-023", "op": "append", "value": "Also written by fuse2fs of e2fsprogs v1.47.4 on a normal unlink of a file that has a predecessor entry: `unlink_file_by_name` calls `
- extra op from decisions: {"field": "source", "id": "EXT4-DIR-023", "op": "append", "value": {"at": "v1.47.4", "kind": "e2fsprogs", "ref": "lib/ext2fs/unlink.c: unlink_proc, ext2fs_unlink; misc/fuse2fs.c: unlink_file_by_name, 
- extra op from decisions: {"field": "notes", "id": "EXT4-DIR-024", "op": "append", "value": "Also written by fuse2fs of e2fsprogs v1.47.4 when the first entry of a block is unlinked: `ext2fs_unlink` (`unlink_proc`, offset 0) s
- extra op from decisions: {"field": "source", "id": "EXT4-DIR-024", "op": "append", "value": {"at": "v1.47.4", "kind": "e2fsprogs", "ref": "lib/ext2fs/unlink.c: unlink_proc, ext2fs_unlink; misc/fuse2fs.c: unlink_file_by_name, 
- extra op from decisions: {"field": "notes", "id": "EXT4-STATE-025", "op": "append", "value": "Also written by fuse2fs of e2fsprogs v1.47.4: `__translate_error` (misc/fuse2fs.c) records an I/O error (EIO, EILSEQ, EUCLEAN), a l
- extra op from decisions: {"field": "source", "id": "EXT4-STATE-025", "op": "append", "value": {"at": "v1.47.4", "kind": "e2fsprogs", "ref": "misc/fuse2fs.c: __translate_error (error log without errcode)"}, "why": "merge run 7

## supersedes / superseded_by direction

- ok EXT4-CASEFOLD-001 supersedes EXT4-CASEFOLD-018 (EXT4-CASEFOLD-018: written_by.to set)
- ok EXT4-CASEFOLD-023 supersedes EXT4-CASEFOLD-031 (EXT4-CASEFOLD-031: written_by.to set)
- ok EXT4-CRYPT-004 supersedes EXT4-CRYPT-005 (older since and the workers agree)
- ok EXT4-CRYPT-001 supersedes EXT4-CRYPT-042 (EXT4-CRYPT-042: written_by.to set)
- ok EXT4-DIR-007 supersedes EXT4-DIR-023 (EXT4-DIR-023: written_by.to set)
- ok EXT4-DIR-008 supersedes EXT4-DIR-024 (EXT4-DIR-024: written_by.to set)
- ok EXT4-EAINODE-013 supersedes EXT4-EAINODE-021 (EXT4-EAINODE-021: written_by.to set)
- ok EXT4-EXTENTS-027 supersedes EXT4-EXTENTS-030 (EXT4-EXTENTS-030: written_by.to set)
- ok EXT4-FASTCOMMIT-009 supersedes EXT4-FASTCOMMIT-027 (EXT4-FASTCOMMIT-027: written_by.to set)
- ok EXT4-FASTCOMMIT-026 supersedes EXT4-FASTCOMMIT-030 (EXT4-FASTCOMMIT-030: written_by.to set)
- ok EXT4-GROUPS-018 supersedes EXT4-GROUPS-037 (EXT4-GROUPS-037: written_by.to set)
- ok EXT4-GROUPS-037 supersedes EXT4-GROUPS-040 (workers agree on the direction (no written_by.to or since evidence))
- ok EXT4-HTREE-028 supersedes EXT4-HTREE-026 (EXT4-HTREE-026: written_by.to set)
- ok EXT4-IFLAGS-018 supersedes EXT4-IFLAGS-020 (EXT4-IFLAGS-020: written_by.to set)
- ok EXT4-INLINE-030 supersedes EXT4-INLINE-035 (EXT4-INLINE-035: written_by.to set)
- ok EXT4-INLINE-012 supersedes EXT4-INLINE-038 (EXT4-INLINE-038: written_by.to set)
- ok EXT4-INLINE-036 supersedes EXT4-INLINE-039 (EXT4-INLINE-039: written_by.to set)
- ok EXT4-INODE-002 supersedes EXT4-INODE-003 (EXT4-INODE-003: written_by.to set)
- ok EXT4-INODE-028 supersedes EXT4-INODE-038 (EXT4-INODE-038: written_by.to set)
- ok EXT4-INODE-003 supersedes EXT4-INODE-039 (workers agree on the direction (no written_by.to or since evidence))
- ok EXT4-JOURNAL-034 supersedes EXT4-JOURNAL-033 (EXT4-JOURNAL-033: written_by.to set)
- ok EXT4-JOURNAL-035 supersedes EXT4-JOURNAL-052 (EXT4-JOURNAL-052: written_by.to set)
- ok EXT4-JOURNAL-017 supersedes EXT4-JOURNAL-058 (EXT4-JOURNAL-058: written_by.to set)
- ok EXT4-JOURNAL-033 supersedes EXT4-JOURNAL-059 (older since and the workers agree)
- ok EXT4-LINKS-005 supersedes EXT4-LINKS-009 (EXT4-LINKS-009: written_by.to set)
- ok EXT4-LINKS-006 supersedes EXT4-LINKS-010 (EXT4-LINKS-010: written_by.to set)
- ok EXT4-NAMES-015 supersedes EXT4-NAMES-018 (EXT4-NAMES-018: written_by.to set)
- ok EXT4-ORPHAN-010 supersedes EXT4-ORPHAN-021 (EXT4-ORPHAN-021: written_by.to set)
- ok EXT4-ORPHAN-005 supersedes EXT4-ORPHAN-022 (EXT4-ORPHAN-022: written_by.to set)
- ok EXT4-OWNER-008 supersedes EXT4-OWNER-012 (EXT4-OWNER-012: written_by.to set)
- ok EXT4-QUOTA-001 supersedes EXT4-QUOTA-019 (EXT4-QUOTA-019: written_by.to set)
- ok EXT4-RESIZE-005 supersedes EXT4-RESIZE-006 (EXT4-RESIZE-006: written_by.to set)
- ok EXT4-RESIZE-010 supersedes EXT4-RESIZE-020 (EXT4-RESIZE-020: written_by.to set)
- ok EXT4-SPECIALINO-006 supersedes EXT4-SPECIALINO-028 (EXT4-SPECIALINO-028: written_by.to set)
- ok EXT4-STATE-007 supersedes EXT4-STATE-025 (EXT4-STATE-025: written_by.to set)
- ok EXT4-STATE-005 supersedes EXT4-STATE-026 (EXT4-STATE-026: written_by.to set)
- ok EXT4-STATE-009 supersedes EXT4-STATE-027 (EXT4-STATE-027: written_by.to set)
- ok EXT4-SUPER-055 supersedes EXT4-SUPER-054 (EXT4-SUPER-054: written_by.to set)
- ok EXT4-SUPER-073 supersedes EXT4-SUPER-079 (EXT4-SUPER-079: written_by.to set)
- ok EXT4-TIME-013 supersedes EXT4-TIME-015 (EXT4-TIME-015: written_by.to set)
- ok EXT4-TIME-015 supersedes EXT4-TIME-031 (older since (<= v2.6.28) and the workers agree)
- ok EXT4-XATTR-008 supersedes EXT4-XATTR-010 (EXT4-XATTR-010: written_by.to set)
- ok EXT4-XATTR-024 supersedes EXT4-XATTR-034 (EXT4-XATTR-034: written_by.to set)

## Reverse interacts_with links

(added 0)

## Conflicts and decisions

(conflicts between patches: 0; decisions applied in this run: 0)


## Tool outputs

### lint-catalog.py (exit 0)

```
0 problem(s)
```

### anchors/check_map.py (exit 0)

```
unmapped: 0
missing case: 0
no row: 0
extra row: 0
duplicate row: 0
1197 anchor items, 213 not-relevant, 847 cases
```

### coverage.py (exit 0)

```
# ext4 coverage log

Sources: linux v7.3, e2fsprogs v1.47.4, cache C:\Users\MichaelBisbjerg\.cache\corpus-src.

- Files in scope: 2013 (360259 lines). Test directories counted as units: 411.
- Cited (rows in cited.tsv): 359.
- Uncited (rows in uncited.tsv): 651 files or test directories, 128405 lines.
- Reading groups: 18 (lines per group: min 36, max 10000).
- Distinct cited paths matched: 372; citations counted: 5260.
- Cited paths that exist in the cache but are outside sources.json paths: 6.
- Unmatched references (not in scope, not in cache, or not a path): 1147 distinct.
- Missing sources.json paths: none.

## Reconciliation

- cited files: 339 (229945 lines)
- uncited files: 260 (71766 lines)
- files inside cited test units: 74 in 20 units (1909 lines)
- files inside uncited test units: 1340 in 391 units (56639 lines)
- sum: 2013 files, 360259 lines; files in scope: 2013, 360259 lines
- rows: 359 cited + 651 uncited (unit rows stand for several files)
- files not reached by exactly one row: 0

## Pre-sort

- Anchor symbols: 537 identifiers from the item column, 49 struct names, 286 field names (16 bare field names skipped: block, count, dot, dotdot, entries, fake, flags, hash, inode, len, limit, name, nonce, salt, signature, version).
- Rows: 104 read (60221 lines), 547 triage (68184 lines), 20 directories with triage rows. Test-directory units are scanned over all their files and counted as one row.
- Block I/O names: __bread, __bread_gfp, __breadahead, __getblk, bdev_getblk, bh_submit_read, bio_add_page, blkdev_issue_discard, blkdev_issue_zeroout, ext4_bread, ext4_bread_batch, ext4_getblk, ext4_read_bh, ext4_read_bh_lock, ext4_read_bh_nowait, ext4_sb_bread, ext4_sb_bread_unmovable, io_channel_cache_readahead, io_channel_flush, io_channel_write_byte, lseek, lseek64, pread, pread64, pwrite, pwrite64, read_cache_folio, read_mapping_page, readahead, sb_bread, sb_bread_unmovable, sb_getblk, sb_getblk_gfp, sb_issue_discard, sb_issue_zeroout, submit_bh, submit_bio, submit_bio_wait; patterns ^(io_channel_(read|write)_blk\w*|ext2fs_(read|write)_\w+|\w*_?bread\w*)$

## Citation fixes

- citation-fixes.jsonl entries: 4, applied: 0.
- Case refs that name a directory: 1; `EXT4-CRYPT-006: fs/ext4: no fscrypt (no `fscrypt`, `ENCRYPT` or crypto context code in fs/ext4 or include/linux/jbd2.h; no fs/crypto directory); bit 0x800 is EXT4_ECOMPR_FL (ext4.h:393)`
- Directory names in anchor free text (not citations, ignored): 1; `fs/jbd2`

## Unmatched references: 4 lines, see work/coverage/coverage.log.md
uncited rows: 651; set aside in sources-skipped.tsv: 651; neither cited nor set aside: 0
```
