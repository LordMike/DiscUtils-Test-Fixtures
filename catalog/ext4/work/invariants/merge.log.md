# ext4 invariants merge log

Written by `tools/corpus/ext4/invariants/merge.py --apply`. Inputs: the 14 area files in `catalog/ext4/work/invariants/`, `leads.jsonl` (54 leads), `merge-new.jsonl`, `merge-decisions.json`, the merged `catalog/ext4/cases.jsonl` (784 records, read only).

Result: `catalog/ext4/invariants.jsonl` holds 383 invariants: 397 written by the areas, minus 19 folded into another record, plus 5 written at the merge.

## Invariants by area and class

| Area | written by area | folded away | new | final | strict | lenient |
|---|---|---|---|---|---|---|
| SUPER | 47 | 1 | 2 | 48 | 32 | 16 |
| GROUPS | 37 | 1 | 0 | 36 | 15 | 21 |
| INODE | 48 | 10 | 0 | 38 | 19 | 19 |
| EXTENTS | 30 | 2 | 0 | 28 | 21 | 7 |
| DIR | 39 | 0 | 0 | 39 | 29 | 10 |
| HTREE | 24 | 1 | 2 | 25 | 8 | 17 |
| INLINE | 12 | 1 | 1 | 12 | 6 | 6 |
| XATTR | 35 | 1 | 0 | 34 | 28 | 6 |
| JOURNAL | 43 | 0 | 0 | 43 | 30 | 13 |
| FASTCOMMIT | 8 | 0 | 0 | 8 | 6 | 2 |
| ORPHAN | 19 | 0 | 0 | 19 | 14 | 5 |
| QUOTA | 16 | 1 | 0 | 15 | 13 | 2 |
| CRYPT | 21 | 1 | 0 | 20 | 18 | 2 |
| VERITY | 18 | 0 | 0 | 18 | 18 | 0 |
| **all** | **397** | **19** | **5** | **383** | **257** | **126** |

## 1. Duplicates across areas

Found by script (pairs from different areas with similar rule text, the same problem code or the same kernel function, and the list rows two areas mapped differently), then decided by reading both records. The alias is removed; the kept record gets the union of `applies_to_cases`, `class_evidence`, `checker`, `examples` and `source`; every map row that named the alias now names the kept ID.

| Alias (removed) | Kept | Reason |
|---|---|---|
| EXT4-INV-INODE-036 | EXT4-INV-HTREE-023 | same rule (CASEFOLD_FL needs the casefold feature), same site __ext4_iget, same PR_1_CASEFOLD_FEATURE |
| EXT4-INV-EXTENTS-029 | EXT4-INV-GROUPS-033 | same rule (block numbers in the bad blocks inode lie inside the filesystem), same PR_1_BB_ILLEGAL_BLOCK_NUM |
| EXT4-INV-INODE-037 | EXT4-INV-XATTR-018 | same rule (EA inode value holder carries EA_INODE_FL), same site check_igot_inode, same PR_1_ATTR_*_EA_INODE_FL |
| EXT4-INV-INODE-038 | EXT4-INV-XATTR-024 | same rule (an inode reached through a directory entry has no EA_INODE_FL), same site check_igot_inode |
| EXT4-INV-INODE-039 | EXT4-INV-XATTR-019 | same rule (EA inode has no xattrs of its own), same site check_igot_inode |
| EXT4-INV-INODE-040 | EXT4-INV-INLINE-005 | same rule (INLINE_DATA_FL and EXTENTS_FL not both set), same site __ext4_iget, commit 1d3ad183943b |
| EXT4-INV-INODE-001 | EXT4-INV-DIR-005 | same rule (inode number in a directory entry is valid), same PR_2_BAD_INO, same ext4_valid_inum / is_special_ino |
| EXT4-INV-INODE-007 | EXT4-INV-DIR-033 | root inode is an allocated directory with blocks and a size; DIR-033 is the superset (adds the pass 3 codes) |
| EXT4-INV-SUPER-047 | EXT4-INV-DIR-033 | same kernel check (corrupt root inode in ext4_fill_super) as DIR-033 and INODE-007 |
| EXT4-INV-INODE-021 | EXT4-INV-INLINE-006 | same rule and code (no INLINE_DATA_FL on a device, FIFO or socket inode, PR_1_SPECIAL_EXTENTS_IDATA); INLINE-006 covers both flags |
| EXT4-INV-INODE-034 | EXT4-INV-DIR-035 | same rule (fast symlink i_size and target length), same site and PR_2_INVALID_SYMLINK; DIR-035 also covers slow symlinks |
| EXT4-INV-CRYPT-018 | EXT4-INV-DIR-036 | same rule (block 0 of a slow symlink is mapped); the encrypted variant is another kernel call site of the same rule (ext4_encrypted_get_link) |
| EXT4-INV-INODE-047 | EXT4-INV-DIR-037 | same rule (a slow symlink maps only logical block 0); DIR-037 states the mapping forms |
| EXT4-INV-XATTR-027 | EXT4-INV-INODE-033 | same rule (i_file_acl lies inside the filesystem), same PR_2_FILE_ACL_BAD and __ext4_iget check |
| EXT4-INV-QUOTA-003 | EXT4-INV-INODE-006 | same site and commit (5cd740287ae5, special inode unallocated, EXT4_IGET_SPECIAL); quota inodes are one of the inodes INODE-006 lists |
| EXT4-INV-HTREE-020 | EXT4-INV-DIR-029, EXT4-INV-DIR-028 | leaf directory block checksum tail and value (PR_2_LEAF_NODE_ONLY_CSUM_INVALID, __ext4_read_dirblock) are DIR-028 and DIR-029 for every leaf, indexed or not |
| EXT4-INV-GROUPS-032 | EXT4-INV-EXTENTS-013, EXT4-INV-EXTENTS-011, EXT4-INV-EXTENTS-027 | same checks (ext4_sb_block_valid system zone, ext4_valid_extent, ext4_check_blockref) and commit 6fd058f77910 |
| EXT4-INV-EXTENTS-026 | EXT4-INV-DIR-024 | same rule (no hole between mapped blocks of a directory); DIR-024 is the general form, PR_1_COLLAPSE_DBLOCK is the extent-tree repair |
| EXT4-INV-INLINE-004 | EXT4-INV-XATTR-004 | same rule (entries of the in-inode xattr area stay inside the area) at another kernel site |

Pairs read and kept as separate records:

- HTREE-022, HTREE-023: different rules: CASEFOLD_FL only on directories (lenient) versus only with the casefold feature (strict)
- INODE-041, HTREE-002: same structure (INDEX_FL without dir_index) with a different class: the kernel refuses it only on metadata_csum filesystems (v5.6-rc2); flagged for the check step
- INODE-019, INLINE-006: both name EXTENTS_FL on a device, FIFO or socket inode: e2fsck pass 1 clears the flag (PR_1_SPECIAL_EXTENTS_IDATA, lenient, INLINE-006) while INODE-019 records the older pass 2 deallocation (strict); flagged for the check step
- DIR-038, EXTENTS-023: DIR-038 narrowed to INDEX_FL on a symlink; the fast-symlink EXTENTS_FL part is EXTENTS-023 (pass 1 clears the flag before the symlink test runs, lenient)
- GROUPS-015, DIR-020: GROUPS-015 narrowed to INODE_UNINIT groups; DIR-020 is the bg_itable_unused tail (different code PR_2_INOREF_IN_UNUSED and break)
- ORPHAN-018, EXTENTS-011, EXTENTS-027: orphan release in e2fsck (release_inode_block) abandons orphan processing: a different enforcement point and class from the general block-range rules
- ORPHAN-019, GROUPS-020: orphan release aborts (strict) where the pass 5 bitmap repair sets the bit (lenient)
- ORPHAN-003, GROUPS-022: kernel ext4_orphan_get refuses the orphan chain (strict); GROUPS-022 is the pass 5 bitmap repair (lenient)
- HTREE-003, HTREE-011, DIR-023, DIR-026: same kernel function (__ext4_read_dirblock) but different structures and checker codes (PR_1_HTREE_BADROOT, PR_2_HTREE_BADBLK versus PR_2_DIRECTORY_HOLE); each has its own break
- INODE-002, GROUPS-003: INODE-002 is the read-time bound on the inode table start (v6.2-rc1); GROUPS-003 is the whole table inside its group at mount time
- INODE-014, GROUPS-035: INODE-014 is the inode table block holding inode 1 (PR_1_BADBLOCKS_IN_BADBLOCKS); GROUPS-035 lists the other metadata blocks
- INODE-006, JOURNAL-021: JOURNAL-021 adds the regular-file test and the journal's own site ext4_get_journal_inode
- JOURNAL-043, FASTCOMMIT-001: no FASTCOMMIT invariant states the fast commit area size rule; JOURNAL-043 stays and names the FASTCOMMIT-001/-002 cases

Notes from the orchestrator that name overlaps: INV-HTREE-022/023 versus INODE-036 (INODE-036 folded into HTREE-023; HTREE-022 is another rule); INODE-037..041 versus XATTR, INLINE and HTREE (037, 038, 039 folded into XATTR-018, -024, -019; 040 into INLINE-005; 041 is a class variant of HTREE-002 and stays); JOURNAL-043 versus FASTCOMMIT (no FASTCOMMIT twin; the record stays and now names FASTCOMMIT-001 and -002); DIR rows that map to HTREE invariants (HTREE-020 folded into DIR-028 and DIR-029; HTREE-003 and -011 stay).

Edits to area records made at the merge:

- EXT4-INV-DIR-038: set. narrowed: the fast-symlink EXTENTS_FL half of the rule is EXT4-INV-EXTENTS-023 (e2fsck_pass1 clears the flag with PR_1_FAST_SYMLINK_EXTENT_FL before the symlink test runs, e2fsck/pass1.c lines 1974-1981 and 2010-2013)
- EXT4-INV-EXTENTS-023: source_add, examples_add, applies_add
- EXT4-INV-GROUPS-015: set. narrowed: the bg_itable_unused tail is EXT4-INV-DIR-020
- EXT4-INV-ORPHAN-009: set. since corrected: the 512-block cap is v6.19-rc1; v6.18-rc1 had the 8 MiB limit
- EXT4-INV-JOURNAL-022: source_add
- EXT4-INV-JOURNAL-021: source_add
- EXT4-INV-JOURNAL-026: examples_add, applies_add
- EXT4-INV-JOURNAL-027: applies_add
- EXT4-INV-JOURNAL-043: applies_add
- EXT4-INV-VERITY-002: source_add
- EXT4-INV-VERITY-001: applies_add
- EXT4-INV-XATTR-013: source_add
- EXT4-INV-DIR-034: applies_add
- EXT4-INV-DIR-039: applies_add
- EXT4-INV-GROUPS-033: applies_add
- EXT4-INV-GROUPS-034: applies_add
- EXT4-INV-GROUPS-035: applies_add

## 2. Leads (54 failure cases retired from the feature catalog)

49 leads are covered by an existing invariant; 5 became new invariants (EXT4-INV-HTREE-025, EXT4-INV-HTREE-026, EXT4-INV-INLINE-013, EXT4-INV-SUPER-048, EXT4-INV-SUPER-049).

| # | from | lead (shortened) | covered by | new |
|---|---|---|---|---|
| 0 | CRYPT | s_encryption_level is 0 when the encrypt feature is set; a non-zero value makes the kernel refuse the mount | SUPER-048 | yes |
| 1 | CRYPT | An inode with the encrypt flag carries an index-9 'c' xattr whose size and version byte describe a valid fs... | CRYPT-002, CRYPT-003 |  |
| 2 | CRYPT | An inode with the encrypt flag has an encryption context xattr | CRYPT-001 |  |
| 3 | CRYPT | Every child of an encrypted directory is encrypted with the same policy as the directory (regular files, di... | CRYPT-015, CRYPT-016 |  |
| 4 | CRYPT | The journal inode does not have the encrypt flag; the kernel refuses to use a journal inode that does | JOURNAL-022 |  |
| 5 | DIR | A directory block inside i_size that is unmapped (a hole) is tolerated by ext4_readdir and lookup, but bloc... | DIR-024 |  |
| 6 | DIR | A directory whose block 0, or an htree index or leaf block, is unmapped is refused with EFSCORRUPTED ('Dire... | DIR-023, HTREE-003, HTREE-011 |  |
| 7 | DIR | A dirent file_type from EXT4_FT_MAX up to 0xDD on a filetype filesystem is not a valid type: get_dtype repo... | DIR-021 |  |
| 8 | DIR | A fast symlink inode with EXT4_EXTENTS_FL set is invalid: e2fsck_pass1_check_symlink reports it and clears ... | EXTENTS-023, DIR-038 |  |
| 9 | FASTCOMMIT | A fast commit TAIL's fc_tid equals the expected tid and its fc_crc equals the crc32c of the tags since the ... | FASTCOMMIT-003 |  |
| 10 | FASTCOMMIT | Each fast commit tag length passes ext4_fc_value_len_isvalid for its tag (dentry names 1..255 bytes, INODE ... | FASTCOMMIT-001 |  |
| 11 | FASTCOMMIT | A fast commit HEAD has fc_features 0 (EXT4_FC_SUPPORTED_FEATURES); a nonzero value makes replay fail with -... | FASTCOMMIT-006 |  |
| 12 | GROUPS | With group descriptor checksums enabled, group 0 must not carry BLOCK_UNINIT: the kernel returns an error w... | GROUPS-009 |  |
| 13 | GROUPS | A bigalloc filesystem must have s_first_data_block 0, and 0 with a 1 KiB block and cluster ratio 1 is refused | SUPER-028, SUPER-010 |  |
| 14 | GROUPS | s_log_cluster_size above 18 is refused by the kernel (e2fsprogs accepts up to 19) | SUPER-002 |  |
| 15 | HTREE | Every name in a casefolded directory of a strict-mode filesystem is valid in the filesystem encoding (the k... | HTREE-024 |  |
| 16 | HTREE | No two names in a casefolded directory fold to the same key (kernel creation fails with EEXIST; e2fsck comp... | DIR-030 |  |
| 17 | HTREE | EXT4_CASEFOLD_FL is set only when the casefold feature is on (__ext4_iget returns EFSCORRUPTED otherwise; e... | HTREE-023 |  |
| 18 | HTREE | With the casefold feature on, s_encoding names an encoding the reader has tables for (ext4_sb_read_encoding... | HTREE-026 | yes |
| 19 | HTREE | unused_flags bit 0 of the dx_root_info is clear (dx_probe rejects the index; ext4_find_entry then scans lin... | HTREE-007 |  |
| 20 | HTREE | Bits 28-31 of a dx_entry block field are zero (reserved; dx_get_block masks them with 0x0fffffff) | HTREE-025 | yes |
| 21 | HTREE | s_def_hash_version is not DX_HASH_SIPHASH (6): the mount is refused with 'SIPHASH is not a valid default ha... | SUPER-035 |  |
| 22 | INLINE | An inode must not have both INLINE_DATA_FL and EXTENTS_FL set; the Linux driver rejects it with EFSCORRUPTE... | INLINE-005 |  |
| 23 | INLINE | e2fsck treats an inode with both INLINE_DATA_FL and EXTENTS_FL as damaged: an extent header in i_block clea... | INLINE-005 |  |
| 24 | INLINE | The system.data entry of an inode must not refer to an external xattr inode (e_value_inum != 0); the driver... | INLINE-003 |  |
| 25 | INLINE | In-inode xattr entries of an inline inode must end inside the inode; the driver reports 'corrupt xattr in i... | XATTR-004 |  |
| 26 | INLINE | An inline inode whose i_size exceeds the inline capacity (60 + system.data value size) is damaged: ext4_wri... | INLINE-013 | yes |
| 27 | INODE | The bad blocks inode (inode 1) may list only block numbers inside the filesystem (at or above s_first_data_... | GROUPS-033 |  |
| 28 | JOURNAL | The journal inode (s_journal_inum, normally inode 8) must be a regular file with i_links_count != 0 and wit... | JOURNAL-021, JOURNAL-022 |  |
| 29 | JOURNAL | A filesystem without has_journal must not own a populated journal inode: e2fsck reports PR_0_JOURNAL_HAS_JO... | JOURNAL-026 |  |
| 30 | ORPHAN | s_last_orphan, and every i_dtime link of a chain member, is 0 or names an inode number between s_first_ino ... | ORPHAN-001, ORPHAN-002, ORPHAN-003, ORPHAN-005 |  |
| 31 | ORPHAN | Every block of the orphan file ends in an ob_magic equal to 0x0b10ca04, and with metadata_csum its ob_check... | ORPHAN-011, ORPHAN-012 |  |
| 32 | ORPHAN | The orphan file has no holes and its size is a multiple of the block size. | ORPHAN-008, ORPHAN-010 |  |
| 33 | QUOTA | The usage recorded in a quota file for each id equals the usage computed from inode ownership; a quota file... | QUOTA-016 |  |
| 34 | STATE | A directory entry must reference an allocated inode (i_links_count > 0, no dtime): ext4_lookup turns -ESTAL... | DIR-018 |  |
| 35 | SUPER | s_mmp_block must lie inside the filesystem when the mmp feature is set; a read-write mount fails with 'Inva... | SUPER-039 |  |
| 36 | SUPER | The MMP block magic must equal EXT4_MMP_MAGIC (0x004D4D50); read_mmp_block returns EFSCORRUPTED otherwise | SUPER-040 |  |
| 37 | SUPER | With metadata_csum the MMP block checksum must match ext4_mmp_csum; read_mmp_block returns EFSBADCRC otherwise | SUPER-041 |  |
| 38 | SUPER | On a dynamic-revision filesystem s_first_ino must be at least EXT4_GOOD_OLD_FIRST_INO (11); the kernel refu... | SUPER-021 |  |
| 39 | SUPER | s_def_hash_version must not exceed DX_HASH_LAST and must not be DX_HASH_SIPHASH; the kernel refuses the mou... | SUPER-035 |  |
| 40 | SUPER | s_mount_opts must be NUL-terminated inside its 64 bytes; parse_apply_sb_mount_options fails the mount with ... | SUPER-049 | yes |
| 41 | SUPER | s_first_meta_bg must not exceed the number of descriptor blocks; ext4_group_desc_init refuses the mount and... | SUPER-038 |  |
| 42 | VERITY | A verity inode (EXT4_VERITY_FL) must be extent-mapped; ext4_get_verity_descriptor_location returns EFSCORRU... | VERITY-001 |  |
| 43 | VERITY | A verity inode must have at least one extent; with none, ext4_get_verity_descriptor_location returns EFSCOR... | VERITY-002 |  |
| 44 | VERITY | The 4-byte trailer in the last 4 bytes of the last allocated block gives the descriptor size; it must not e... | VERITY-003, VERITY-004 |  |
| 45 | VERITY | The descriptor must not exceed FS_VERITY_MAX_DESCRIPTOR_SIZE (16384 bytes); fsverity_get_descriptor returns... | VERITY-006 |  |
| 46 | VERITY | The descriptor must be at least 256 bytes, version 1, with zero reserved bytes, salt_size <= 32, data_size ... | VERITY-005, VERITY-007, VERITY-008, VERITY-009, VERITY-010, VERITY-011 |  |
| 47 | VERITY | The descriptor's log_blocksize must be between 10 and min(PAGE_SHIFT, i_blkbits) and its hash_algorithm a k... | VERITY-012, VERITY-013 |  |
| 48 | VERITY | A Merkle tree needing more than FS_VERITY_MAX_LEVELS (8) levels is rejected with EFBIG. | VERITY-014 |  |
| 49 | VERITY | Verity files cannot have blocks allocated past the end of the verity metadata, because the last allocated b... | VERITY-002 |  |
| 50 | VERITY | A verity inode must not have EXT4_INLINE_DATA_FL set. | VERITY-001 |  |
| 51 | XATTR | An xattr block header carries h_magic 0xEA020000 and h_blocks 1; a block with the version 1 magic 0xEA01000... | XATTR-001 |  |
| 52 | XATTR | Value regions of two block entries with non-zero e_value_size must not overlap: e2fsck pass1 check_ext_attr... | XATTR-013 |  |
| 53 | XATTR | An xattr block entry with e_name_index 0 is reported by e2fsck (ext_attr_ver 2) as PR_1_EA_BAD_NAME; the ke... | XATTR-006 |  |

## 3. Rules other areas were to write

- journal inode with the encrypt flag (CRYPT-031, tests/f_badjour_encrypted): present (JOURNAL-022)
- s_encryption_level mount refusal (CRYPT-003): written (SUPER-048)
- journal superblock: v1 journal with feature fields: present (JOURNAL-013)
- journal superblock: s_nr_users above 1 on an internal journal: present (JOURNAL-014)
- journal superblock: s_maxlen larger than the journal file: present (JOURNAL-004)
- journal superblock: checksum v1 together with v2 or v3: present (JOURNAL-010)
- journal superblock: s_first: present (JOURNAL-005)
- journal superblock: s_checksum_type: present (JOURNAL-011)
- external journal length cap of 2^32-1 blocks (e2fsprogs only): not written: no invariant states it and no case was written for it; the JOURNAL fix worker owns the kernel-side check
- dx_lookup sanity checks (hash version, indirect_levels, count and limit) in lib/ext2fs/link.c: present (HTREE-005, HTREE-008, HTREE-010)
- dirent_swab rec_len sanity checks: present (DIR-001, DIR-002, DIR-003)
- dx_entry block mask (NEW-R08-001/002): written (HTREE-025)
- bad blocks inode listing a block outside the filesystem (NEW-R08-003): present (GROUPS-033)
- e2fsck duplicate-name rename logic: present (DIR-030)
- e2fsck_validate_quota_inodes: present (QUOTA-001, QUOTA-002, INODE-006, QUOTA-004, QUOTA-005)
- e2fsck pass 3 loop detection: present (DIR-031, DIR-032)
- e2fsck pass 5 count mismatches: present (GROUPS-025, GROUPS-026, GROUPS-027, GROUPS-028, GROUPS-029)
- e2fsck duplicate block resolution: present (EXTENTS-030)
- verity Merkle tree hash integrity: present (VERITY-015, VERITY-016)
- INV-ORPHAN 512-block cap cited as Linux 6.18: corrected to v6.19-rc1 (v6.18-rc1 had 8 MiB) (ORPHAN-009)
- PR_1_TREAT_AS_DIRECTORY (assigned to SUPER by name): set aside in map.tsv: heuristic repair of a damaged i_mode (check_is_really_dir); the rule is INV-INODE-022 (INODE-022)

## 4. applies_to_cases against the final case list

Every `applies_to_cases` entry exists in `cases.jsonl`. Retired cases that invariants named were replaced by the kept cases in `merge-decisions.json` `retired_redirect` (42 references to 23 retired cases). Cases added to the empty lists named in the notes: DIR-034 (lost+found), DIR-039 (inline symlink), GROUPS-033..035 (bad blocks inode), VERITY-001 (inline conversion, VERITY-015), plus EXTENTS-023, JOURNAL-026, -027 and -043.

- EXT4-INV-ORPHAN-014 still names no case: the structure is the absence of the orphan_file feature: the inode named by s_orphan_file_inum is a reserved inode with no feature case.
- The case EXT4-INLINE-029 named in the notes does not exist; VERITY-015 (small inline file converted when verity is enabled) is used.

## 5. Map check

`catalog/ext4/invariants/map.tsv` has one row per list item (1423 rows). Items that two areas mapped (11 tests) take the union of the invariant IDs, else the primary area's set-aside reason. 678 rows are set aside, 745 map to invariants. `check_map.py` output:

```
lists: problem-codes 415, kernel-checks 568, kernel-validators 17, checksums 17, tests 406 (total 1423)
map rows: 1423; invariants: 383
unmapped: 0
not in any list: 0
mapped twice: 0
empty value: 0
dangling id: 0
RESULT: clean
```

## 6. Lint

`python tools/corpus/common/lint-catalog.py catalog/ext4/invariants.jsonl`:

```
0 problem(s)
exit code 0
```

## 7. Class not settled (for the check step)

Gathered from the area logs, `wave2-notes.md` and the merge. The check step reads the other reference for each. Notes by the orchestrator: a kernel check that fires only on allocate, free or lazy-init paths does not make a rule strict; a kernel refusal that applies only to read-write mounts counts as tolerated for the class (flag for user review).

- CRYPT-001, CRYPT-003, CRYPT-004, CRYPT-005, CRYPT-006, CRYPT-007, CRYPT-008, CRYPT-009, CRYPT-010, CRYPT-011, CRYPT-012, CRYPT-013: CRYPT-003: kernel refuses key setup but allows lookup and unlink, e2fsck accepts; CRYPT-004..013: kernel refuses key setup, allows lookup, e2fsck does not check; CRYPT-001: kernel refuses, e2fsck clears the flag without data loss
- EXTENTS-022, EXTENTS-025, EXTENTS-028: 022: kernel reads i_block as a block map when EXTENTS_FL is missing; 025: kernel side for unwritten extents in a directory not read; 028: only the kernel truncate path checks a self-referencing indirect block
- FASTCOMMIT-005: kernel stops quietly on a HEAD tid mismatch, e2fsck returns -EINVAL; a stale area is a legal state (EXT4-FASTCOMMIT-021)
- GROUPS-013, GROUPS-014, GROUPS-020, GROUPS-022, GROUPS-024, GROUPS-025, GROUPS-033, GROUPS-034, GROUPS-035, GROUPS-036, GROUPS-037: the kernel reports only on allocate, free or lazy-init paths (013, 014, 020, 022, 024, 025); 033..037 have no kernel check, e2fsck only
- HTREE-004, HTREE-018, HTREE-024: 004 and 018 depend on metadata_csum; 024: kernel tolerates an invalid name in a strict casefold directory, e2fsck rewrites the name bytes
- INLINE-009, INLINE-011: 009: e2fsck check for the inline '..' number not read; 011: the kernel error is on the create path only
- JOURNAL-017, JOURNAL-024, JOURNAL-030: 017: kernel refuses an external journal superblock checksum failure, e2fsck repairs; 024: kernel evidence from source only; 030: kernel never reads inode 8, e2fsck zeroes it
- ORPHAN-008, ORPHAN-013, ORPHAN-015, ORPHAN-018, ORPHAN-019: 008: kernel tolerates, e2fsck discards entries; 013 and 015: kernel side not read; 018 and 019: only e2fsck read
- QUOTA-004, QUOTA-005: 004: directory-typed quota inode not traced through the kernel; 005: kernel never reads an unnamed reserved inode, e2fsck zeroes it
- SUPER-010, SUPER-013, SUPER-025, SUPER-026, SUPER-027, SUPER-028, SUPER-040, SUPER-041: 010: kernel refuses one direction, e2fsck aborts; 013: only e2fsck checks; 025, 027, 028: kernel refuses read-write mounts only; 026: kernel tolerates unsupported compat bits, e2fsck refuses; 040, 041: kernel refuses read-write mounts, e2fsck repairs
- VERITY-018: built-in signature check depends on CONFIG_FS_VERITY_BUILTIN_SIGNATURES and the keyring
- XATTR-006, XATTR-013: from the XATTR conflict notes: the kernel has no test (e_name_index 0; value regions that share bytes), e2fsck rejects them with a fix that clears the xattrs; documentation allows shared values
- INODE-019, INLINE-006, INODE-041, HTREE-002: raised at the merge: EXTENTS_FL on a special inode is cleared by pass 1 (lenient) but INODE-019 records the pass 2 deallocation (strict); INDEX_FL without dir_index is refused by the kernel only on metadata_csum filesystems
- INLINE-013: new at the merge: kernel read clamps, only the write path asserts; classed lenient on the read path

Tests whose expected exit status the JOURNAL worker could not match to a rule: `j_corrupt_revoke_csum`, `j_corrupt_descr_tid` (both expect exit 0); check them at the check step.

