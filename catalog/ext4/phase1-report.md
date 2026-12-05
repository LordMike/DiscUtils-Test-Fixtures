# ext4 Phase 1 report

## 1. Summary

Scope: Phase 1 (Discover, Invariants, Version survey) for ext4, branch `feature/corpus-skills`. Pins: Linux v7.3 (c03c1a14507d),
e2fsprogs v1.47.4 (7ee1d505ef3b), kernel documentation at v7.3. Cut-off v2.6.28 / e2fsprogs v1.41.3. Phase 1 ends with every case
in `hypothesis`; proving is Phase 2. This report was written from the files, not from the logs: every count below was computed by
script from `catalog/ext4/`. Nothing was committed. The only file written is this one.

IDs are written without the `EXT4-` prefix (`SUPER-021` is `EXT4-SUPER-021`). Invariants are written `INV AREA-NNN`
(`EXT4-INV-AREA-NNN`). Ledger records are `V-NNN` (`EXT4-V-NNN`).

### Totals

| What | Count |
|---|---|
| Cases in `cases.jsonl` | 847 |
|   live (status `hypothesis`) | 760 |
|   retired | 85 |
|   not-relevant | 2 |
| Invariants in `invariants.jsonl` | 396 (229 strict, 167 lenient) |
| Ledger records in `ledger.jsonl` | 105 (none 32, latest-with-option 22, older-driver 46, older-driver-both 5) |
| Ledger candidates (`ledger-candidates.jsonl`) | 225 (224 verified, 1 dropped, 0 unverified) |
| Anchor items (11 lists) | 1197 |
|   mapped to at least one case | 984 |
|   not-relevant (with reason) | 213 |
|   unmapped | 0 |
| Invariant list items (problem codes, kernel checks, validators, checksums, e2fsprogs tests) | 1423 (mapped 745, set aside 678, unmapped 0) |
| Checkpoint releases | 11 (6 linux, 5 e2fsprogs) for 105 change points |
| Source citations re-read by a second reader | round 1: 4084 citations, 87 found false (all settled); round 2: 610 citations, 0 found false; round 3: 64 citations on 10 cases, 1 found false (INODE-040 source, fixed in merge run 8) |
| Live cases without any second-reader check | 0 |

A case is "live" when its status is `hypothesis`. Of the 762 cases that are not retired, 2 are
`not-relevant` (Appendix B). 85 are retired (Appendix C). Every retired case that was a feature a writer produces has
either moved to an invariant or been set aside with a reason.

### Checks run (rerun for this report)

Run on a scratch copy of `tools/corpus/ext4`, `tools/corpus/common` and `catalog/ext4` (`coverage.py` writes into
`work/coverage/`, so it was not run in the repository). The copy was byte-identical to the repository files for `cases.jsonl`,
`invariants.jsonl`, `ledger.jsonl`, `anchor-map.tsv` and `checkpoints.json` when the report was written (hashes in section 9).

```
$ lint-catalog.py catalog/ext4/cases.jsonl
0 problem(s)
$ lint-catalog.py catalog/ext4/invariants.jsonl
0 problem(s)
$ anchors/check_map.py
unmapped: 0
missing case: 0
no row: 0
extra row: 0
duplicate row: 0
1197 anchor items, 213 not-relevant, 847 cases
$ check_refs.py
cases: 847
requires/excludes entries that are not IDs: 1168 uses, 217 distinct values
RESULT: OK
$ coverage.py
uncited rows: 651; set aside in sources-skipped.tsv: 651; neither cited nor set aside: 0
$ check_ledger.py
records: 105 (change points 105); cases named: 168
recorded_as: latest-with-option 22, none 32, older-driver 46, older-driver-both 5
drivers needed (union): e2fsprogs v1.41.3, e2fsprogs v1.42.4, e2fsprogs v1.43.9, e2fsprogs v1.45.0, e2fsprogs v1.47.3, v2.6.28, v3.16, v3.8, v4.19, v5.10, v6.12 and the latest driver
retired cases named: EXT4-IFLAGS-014 (EXT4-V-052)
RESULT: OK
$ invariants/check_map.py
lists: problem-codes 415, kernel-checks 568, kernel-validators 17, checksums 17, tests 406 (total 1423)
map rows: 1423; invariants: 396
unmapped: 0
not in any list: 0
mapped twice: 0
empty value: 0
dangling id: 0
RESULT: clean
$ invariants/compare_check.py
# Check compare summary
| total | 396 | 396 | 1 | 4 |
$ lint-catalog.py --proved catalog/ext4/cases.jsonl
760 problem(s)
```

Reading of the results:

- `lint-catalog.py` (cases and invariants): 0 problems. With `--proved` it reports 760 problems, each "still a hypothesis after
  proving". That is Phase 2 work, not a Phase 1 failure.
- `anchors/check_map.py`: nothing unmapped, no missing case, no duplicate row.
- `check_refs.py`: every cross-reference resolves; links are symmetric and `supersedes` / `superseded_by` are reciprocal.
- `coverage.py`: every file under the pinned paths is cited by a case or set aside in `sources-skipped.tsv`.
- `check_ledger.py`: 105 records for 105 change points; it names one retired case (IFLAGS-014, stated in the
  record). It also fails when a live past-form case has no ledger record; that check is new since the earlier version.
- Invariants: `check_map.py` is clean; `compare_check.py` finds 1 disagreement (INV INLINE-007, decided in the settle step) and
  4 invariants whose cited kernel site does not make the check (INV GROUPS-030, INLINE-002, INLINE-007, ORPHAN-006; the sites were
  corrected in the records).
- Nothing was committed. `catalog/` and `tools/corpus/ext4/` were already untracked before this work; the report is the only file this task wrote.

## 2. Cases by feature

| Feature | Live | Retired | Not-relevant | Total |
|---|---|---|---|---|
| ACL | 8 | 0 | 0 | 8 |
| BIGALLOC | 10 | 0 | 0 | 10 |
| BITMAPS | 15 | 2 | 0 | 17 |
| BLOCKMAP | 26 | 1 | 0 | 27 |
| BLOCKSIZE | 6 | 0 | 0 | 6 |
| CASEFOLD | 28 | 4 | 0 | 32 |
| CRYPT | 37 | 5 | 0 | 42 |
| CSUM | 14 | 3 | 0 | 17 |
| DIR | 20 | 5 | 0 | 25 |
| EAINODE | 20 | 1 | 0 | 21 |
| EXTENTS | 34 | 2 | 0 | 36 |
| FASTCOMMIT | 28 | 0 | 1 | 29 |
| FEATURES | 5 | 11 | 0 | 16 |
| GROUPS | 33 | 1 | 0 | 34 |
| HTREE | 25 | 3 | 0 | 28 |
| IFLAGS | 17 | 3 | 0 | 20 |
| INLINE | 34 | 1 | 0 | 35 |
| INODE | 31 | 5 | 0 | 36 |
| JOURNAL | 50 | 3 | 1 | 54 |
| LINKS | 10 | 0 | 0 | 10 |
| MMP | 8 | 4 | 0 | 12 |
| NAMES | 19 | 0 | 0 | 19 |
| ORPHAN | 20 | 2 | 0 | 22 |
| OWNER | 12 | 0 | 0 | 12 |
| PROJECT | 8 | 0 | 0 | 8 |
| QUOTA | 18 | 1 | 0 | 19 |
| RESIZE | 22 | 0 | 0 | 22 |
| SPARSE | 5 | 0 | 0 | 5 |
| SPECIAL | 11 | 0 | 0 | 11 |
| SPECIALINO | 21 | 4 | 0 | 25 |
| STATE | 22 | 2 | 0 | 24 |
| SUPER | 60 | 15 | 0 | 75 |
| SYMLINK | 9 | 1 | 0 | 10 |
| TIME | 26 | 2 | 0 | 28 |
| VERITY | 18 | 2 | 0 | 20 |
| XATTR | 30 | 2 | 0 | 32 |
| **Total (36 features)** | **760** | **85** | **2** | **847** |

## 3. Version-dependent items

You asked for every version-dependent item to be tracked, so test scenarios can be built when it matters. Three sources feed this
section, all computed from the files: `cases.jsonl` (cases whose `since` is not the earliest form, `supersedes` / `superseded_by`
pairs, `written_by` ranges), `ledger.jsonl` (one record per change point, with what is needed to build the older form) and
the notes of the cases.

Counts: 354 live cases have a `since` later than the cut-off (the feature or form first exists in that
release); 50 live cases are past forms (a `superseded_by` link or a `written_by.to`); 43 live cases supersede
a past form; the 105 ledger records name 166 distinct ids. A plain "introduced in vX" is not a change
point (no older form to read). It only says which driver versions can build the case (subsection 3.5).

How to read "what is needed to build it": **latest** = the latest driver (kernel v7.3, e2fsprogs v1.47.4) with no special option;
**latest + option** = the latest driver with the named option, environment variable, or fuse2fs as writer; **older driver X** = the
named release, because the latest cannot write the older form; **both** = the older driver writes it and an older reader or
replayer is also needed to describe it. Stable back-ports between checkpoints were not traced.

### 3.1 The items you listed, checked against the catalog

| Item | What differs | Versions | Case ids | Ledger | Needed to build |
|---|---|---|---|---|---|
| Journal checksum v2: 16-bit halves | The v2 tag checksum is a 16-bit field filled with the crc32c: the upper 16 bits before v3.11, the lower 16 bits from v3.11. The v2 journal with 10-byte tags on a 32-bit journal (JOURNAL-052) and v2 itself end when v3 (16-byte tag3) replaces them. | upper half v3.5..v3.10; lower half v3.11..v3.16; v3 from v3.17 | JOURNAL-059 (upper half), JOURNAL-033 (lower half), JOURNAL-034 (v3), JOURNAL-052, JOURNAL-035, JOURNAL-053 | V-049, V-050, V-051 | Older driver: kernel v3.8 for the upper-half form (both writes it and describes its replay: v7.3 and e2fsck v1.47.4 verify the lower half and skip those blocks); kernel v3.16 for the v2 forms that end at v3.16. A v2 journal that was recovered or closed cleanly is read by v7.3, and a read-write mount converts it to v3 (JOURNAL-034). JOURNAL-053 (v3.5..v3.16, 14-byte tags on a 64-bit journal) has no ledger record: its option is `debugfs journal_open -c -v 2` of e2fsprogs. |
| Fast-commit area wrap | Recovery wraps the log at `j_fc_last` before 2dfba3bb40ad and in e2fsck v1.47.4; kernel v7.3 and the writer wrap at `j_last`. Reader-side difference only. | kernel before v6.6-rc1; e2fsck v1.47.4 | FASTCOMMIT-003, JOURNAL-037 | none (notes only) | Latest writer; the difference shows when a dirty journal that wraps is replayed by kernel v7.3 against e2fsck v1.47.4. An older kernel for the replay side is not recorded as needed. |
| Fast-commit block filling and tags | Before v6.2 tags had to start 10 bytes and end 1 byte before the block end (past form FASTCOMMIT-027); from v6.2 the PAD tag fills the block (FASTCOMMIT-009). The TAG_INODE of an inline-data inode carries 128 bytes plus `i_extra_isize` v5.10..v5.15 (FASTCOMMIT-030) and the whole inode from v5.16 (FASTCOMMIT-026). | fast commit exists from v5.10; fill rule v6.2; inline TAG_INODE v5.16 | FASTCOMMIT-009, FASTCOMMIT-027, FASTCOMMIT-026, FASTCOMMIT-030 | V-083, V-084, V-088, V-091, V-093 | Older driver: kernel v5.10. The commit message of 48a6a66db82b says old kernels cannot replay journals created after the change. |
| `i_extra_isize` chain | Large-inode extra size: 4 (ext3-era struct, ext3 driver) then 28 (before `i_projid`) then 32 (kernel from v4.4; e2fsprogs v1.43 per V-013). A current kernel raises a smaller value on the first write, so one volume can hold 28 and 32 side by side. The 24-byte form (kernel v2.6.23..v2.6.24, e2fsprogs v1.40..v1.40.11) predates the cut-off and was dropped. | 4: to v4.2 (fs/ext3 removed in v4.3-rc1); 28: to v4.3; 32: from v4.4 | INODE-039 (4), INODE-003 (28), INODE-002 (32), INODE-040 (mixed volume), INODE-009 (larger via `s_want_extra_isize`) | V-013, V-053, V-054, V-056 | INODE-003 and the mixed volume: latest + option `mount -o debug_want_extra_isize=28` (V-054, V-056), or the e2fsprogs-written form needs e2fsprogs v1.42.4 (V-013, root and lost+found). INODE-039: latest + `-o debug_want_extra_isize=4` (the ext3-era bytes are what v7.3 writes for new inodes), or the ext3 driver of kernel v3.16 (V-053). |
| Link limit | File limit 32000 and directory 31998 subdirectories (ext3 `EXT3_LINK_MAX`) versus 65000 and 64998 without `dir_nlink` (ext4). | ext3 forms to v4.2; ext4 limit from v2.6.23 | LINKS-009, LINKS-010 (past forms), LINKS-005, LINKS-006 (current) | V-053 | Older driver: kernel v3.16 with the ext3 driver mounting an ext3-era volume. The ext3 limit also applies to indexed directories (LINKS-010 notes); whether a 31998-subdirectory indexed directory is a form of its own is open (section 8). |
| Pre-1970 times: extra word | Large inode, time before 1970: extra word all ones with no epoch mask (kernels to v2.6.31); epoch bits 3 on 64-bit kernels (v2.6.32..v4.3); epoch 0 with base bit 31 set (from v4.4-rc5). v5.4-rc1 dropped the decoder workaround. v7.3 reads epoch 3 with base MSB set as year 2378. | all-ones to v2.6.31; epoch 3 v2.6.32..v4.3; epoch 0 from v4.4 | TIME-031, TIME-015, TIME-013 | V-035, V-055, V-057, V-068 | Older driver: kernel v2.6.28 (all-ones), kernel v3.16 64-bit (epoch 3). Only a 64-bit kernel writes epoch 3. e2fsck repairs both (V-035, V-055), so keep the pre-repair image. |
| Signed or unsigned char hash (directory) | Directory hash of names with bytes >= 0x80: kernels to v2.6.28 hash through plain `char` and never read the `s_flags` hash bits; from v2.6.29 the kernel reads SIGNED_HASH / UNSIGNED_HASH (mke2fs sets the flag from the host `char`, x86 signed). Names below 0x80 hash alike. | plain char to v2.6.28; flag honoured from v2.6.29 | NAMES-018 (past), NAMES-015 (current, variants signed and unsigned), NAMES-019 (mixed volume), SUPER-019, SUPER-020 | V-031, V-033 | Older driver: kernel v2.6.28. Both signednesses need two images (variants); a signed-char writer needs an x86 host, an unsigned one a host where `char` is unsigned (SUPER-019 notes: x86 signed, ARM unsigned). |
| Signed or unsigned char hash (xattr entry) | Entry hash of non-ASCII xattr names computed through plain `char` (signed on x86) by kernels before v6.2-rc1 and e2fsprogs before v1.46.6; later releases write unsigned and accept either on read. | to kernel v6.1 (checkpoint read; the kbuild change is v6.2-rc1); e2fsprogs to v1.46.5 | XATTR-010 (past), XATTR-008 (current), XATTR-035 (mixed block) | V-026, V-087, V-090, V-092 | Older driver: kernel v5.10 **on a signed-char host (x86)**. v7.3 and e2fsprogs v1.47.4 have no option to write the signed variant (V-087). |
| Casefold ignorable code points | A name made only of Default_Ignorable_Code_Point characters folds to length 0 (current). Kernel v6.12 folded them to themselves, giving other htree hashes. v6.13-rc1 and -rc2 are not releases. | v6.12 only | CASEFOLD-031 (past), CASEFOLD-023 (current), CASEFOLD-032 (directory with names placed by both foldings) | V-097 | Older driver: kernel v6.12 (contains 5c26d2f1d3f5, not the revert). v7.3 has no option that folds ignorable code points to themselves. |
| Verity and PAGE_SIZE | Merkle block size must equal `PAGE_SIZE` and the fs block size before v6.3-rc1; a smaller Merkle block is allowed from v6.3. The mount check of block size against `PAGE_SIZE` (v5.4-rc1..v6.3-rc1) is an invariant, not a case. Related page-size dependencies: `IV_INO_LBLK_32` needs block size == page size (INV CRYPT-009); 64 KiB blocks need a large-folio kernel on a 4 KiB-page host. | v5.4..v6.2 equal; v6.3 smaller allowed | VERITY-010, DIR-015; INV VERITY-013, INV CRYPT-009 | V-094, V-100 | Latest. The bytes of a `PAGE_SIZE` Merkle tree are what v7.3 writes for block_size 4096 on a 4 KiB-page host with 4 KiB blocks (V-094). Whether the build host page size matters for CRYPT-009 and DIR-015 is a Phase 2 item. |
| `i_flags` bit 0x800 | ECOMPR (compression error, defined but never written) through v3.19; ENCRYPT from v4.0-rc1. | v4.0-rc1 | IFLAGS-008, IFLAGS-014 (retired: never written) | V-052 | None: no writer for the old meaning; the anchor is a reuse of a bit. |
| Directory entry wipe on delete | Deleted entry merged into the previous entry (header and name left behind) until v5.12; zeroed from v5.13-rc1. e2fsprogs `ext2fs_unlink` still writes the old form. | v5.12 / v5.13 | DIR-023, DIR-024 (past), DIR-007, DIR-008 (current) | V-079, V-080, V-081 | Latest + option: **fuse2fs (e2fsprogs v1.47.4)** unlink, rmdir or rename. Alternative kernel v5.10. `debugfs rm` does not count as a writer. |

Examples from your list with no ledger record that builds a case: the **fast-commit wrap** (notes only, above) and the **i_extra_isize 24**
form (out of scope, before the cut-off). The verity page-size record V-094 is closed with no case.

### 3.2 Ledger records by area

One row per ledger record (a change that is written at version X; a record may share its change with a neighbouring row that carries a
different release tag, for example V-010 and V-011). "Needed" is the record's `recorded_as` and driver or option. Full text, migration
and sources are in `ledger.jsonl`.

#### 3.2.1 Superblock, features, group layout, resize

| Record | At | What differs | Needed | Cases |
|---|---|---|---|---|
| V-001 | v1.41.7 | resize2fs of e2fsprogs up to v1.41.6 left the s_jnl_blocks backup of the journal inode stale when it relocated the journal blocks; from v1.41.7 (8a6ede8b) resize2fs refreshes the backup ... | older-driver: e2fsprogs v1.41.3 | SUPER-072 |
| V-002 | v1.41.10 | flex_bg: the last flex group, when it is a single group too small for its share of the inode tables, got its inode table in an earlier group; fixed in v1.41.10 (bbb60e4f) | older-driver: e2fsprogs v1.41.3 | GROUPS-037, GROUPS-040 |
| V-003 | v1.41.12 | mke2fs -G accepts a flex_bg size of 1 from v1.41.12 | none: latest | GROUPS-015, GROUPS-016 |
| V-005 | v1.42.0 | Introductions in e2fsprogs 1.42 that the ledger rows list as format changes: the bigalloc feature (and its cluster size rules) and hidden quota inodes (quota feature, `--enable-quota` ... | none | BIGALLOC-001, BIGALLOC-003, QUOTA-001 |
| V-009 | v1.42.11 | mke2fs uses lazy inode table initialisation (ITABLE_ZEROED left clear) depending on kernel support; v1.42.11 decides it from the kernel version when the module is not loaded | latest-with-option: latest + mke2fs -E lazy_itable_init=0 (ITABLE_ZEROED set) or =1 (clear) | BITMAPS-008, STATE-005, STATE-006, SUPER-049 |
| V-010 | v1.42.12 | mke2fs places the metadata of the last, incomplete flex group contiguously from v1.42.12 (b1988056); before, bitmaps and inode tables were spaced as for a full flex group | older-driver: e2fsprogs v1.42.4 | GROUPS-018, GROUPS-037 |
| V-011 | v1.42.12 | Same change as EXT4-V-010 (past-form row): flex_bg last flex group incomplete, metadata spaced as for a full flex group up to v1.42.11 | older-driver: e2fsprogs v1.42.4 | GROUPS-018, GROUPS-037 |
| V-019 | v1.44.3 | mke2fs chooses meta_bg automatically with resize_inode left on until v1.44.3 (42e77d5d clears resize_inode) | older-driver: e2fsprogs v1.43.9 | RESIZE-005, RESIZE-006 |
| V-022 | v1.45.5 | mke2fs -l on a bigalloc filesystem marked each bad block in the block bitmap at the cluster index (EXT2FS_B2C(fs, blk)) instead of the block number; changed in e2fsprogs v1.45.5 (d23f88eb); ... | older-driver: e2fsprogs v1.45.0 | SPECIALINO-006, SPECIALINO-028 |
| V-024 | v1.46.0 | s_overhead_clusters: mke2fs before v1.46.0 left it 0; from v1.46.0 mke2fs writes the overhead. The latest mke2fs leaves the field 0 only with -S, which also sets ERROR_FS and zeroes ... | older-driver: e2fsprogs v1.45.0 | SUPER-055, SUPER-054 |
| V-025 | v1.46.4 | mke2fs default inode size 256 for every non-Hurd filesystem type from v1.46.4 (small and floppy gave 128 before); the bigalloc cluster-size warning change alters no bytes | latest-with-option: latest + mke2fs -I 128 | BIGALLOC-001, BIGALLOC-003, INODE-001, INODE-002, SUPER-002, SUPER-010, INODE-015 |
| V-028 | v1.47.3 | mke2fs v1.47.3 stopped deriving the RAID stripe width from non-rotational block devices; the fields keep their layout and meaning, only the value mke2fs chooses on a block device changed ... | older-driver: e2fsprogs v1.45.0 | SUPER-067, XATTR-011 |
| V-031 | v2.6.29-rc1 | directory hash signedness: kernels up to v2.6.28 hash names through plain char and never read the s_flags hash bits; from v2.6.29 the kernel reads the flag set by mke2fs from its host char ... | older-driver: v2.6.28 | SUPER-019, SUPER-020, NAMES-015 (new: NAMES-019) |
| V-039 | v2.6.37 | mke2fs sets lazy_itable_init by default when the kernel supports it (2.6.37 and later); before, tables were zeroed and EXT4_BG_INODE_ZEROED set on every group | latest-with-option: latest + mke2fs -E lazy_itable_init=0 | BITMAPS-008 |
| V-041 | v3.3 | resize2fs on a mounted flex_bg filesystem: kernels before v3.3 only had the per-group ioctl, so resize2fs added groups one at a time with self-contained metadata; v3.3 added the flex-group ... | latest-with-option: latest + RESIZE2FS_KERNEL_VERSION=3.2.0 resize2fs <mounted device> (environment variable read by ... | RESIZE-010, RESIZE-020 |
| V-063 | v4.19-rc1 | Superblock s_*_hi timestamp bytes (40-bit seconds) added in v4.19; i_crtime and the extra epoch bits (v2.6.23-rc1) predate the cut-off | none: latest | SUPER-045, TIME-020 |
| V-065 | v4.19 | Superblock s_*_hi timestamp bytes (40-bit seconds) added in v4.19 (same change as index 60, release row) | none: latest | SUPER-045 |

#### 3.2.2 Inodes, owners, times, links

| Record | At | What differs | Needed | Cases |
|---|---|---|---|---|
| V-007 | v1.42.8 | mke2fs -E root_owner sets the root directory owner (v1.42.8); before, the root inode was owned by the uid and gid of the user running mke2fs | latest-with-option: latest + mke2fs -E root_owner (no value: the uid and gid of the invoking user), or -E ... | OWNER-008, OWNER-012 |
| V-016 | v1.43.9 | The huge_file letter was removed from the libe2p attribute table in v1.43.9 | none: latest | INODE-024 |
| V-034 | v2.6.30 | inode flags inherited from the parent directory: kernels up to v2.6.29 copy every parent flag except INDEX and EXTENTS; v2.6.30 masks per object kind (8fa43a81b978, 2dc6b0d48ca0) | older-driver: v2.6.28 | IFLAGS-018, IFLAGS-020 |
| V-035 | v2.6.32 | pre-1970 timestamps in large inodes: kernels up to v2.6.31 OR (tv_sec >> 32) into the extra word without the epoch mask, giving epoch 3 and all nsec bits set; c1fccc0696bc added the mask in ... | older-driver: v2.6.28 | TIME-015, TIME-031 |
| V-052 | v4.0-rc1 | Bit 0x800 of i_flags was EXT4_ECOMPR_FL (compression error) through v3.19 and is EXT4_ENCRYPT_FL from v4.0-rc1 (3edc18d84540); COMPR, DIRTY, COMPRBLK, NOCOMPR are defined only. | none | IFLAGS-008, IFLAGS-014 |
| V-053 | v4.3 | Ext3-driver forms removed with fs/ext3 in v4.3-rc1: i_extra_isize 4 on large inodes (EXT4-INODE-039) and the 32000 link limit (EXT4-LINKS-009, EXT4-LINKS-010); the ext4 driver writes 65000 ... | older-driver: v3.16 + EXT4-INODE-039 only: mount option `-o debug_want_extra_isize=4` of v7.3 gives new inodes ... | INODE-003, INODE-039, LINKS-005, LINKS-009, LINKS-006, LINKS-010 (new: INODE-040) |
| V-054 | v4.4-rc1 | Default i_extra_isize grew from 28 to 32 when i_projid was added to struct ext4_inode (v4.4); inodes written earlier keep 28 until a current kernel dirties them. | latest-with-option: latest + mount -o debug_want_extra_isize=28 (new inodes get i_extra_isize 28) | INODE-002, INODE-003 (new: INODE-040) |
| V-055 | v4.4-rc5 | Pre-1970 times were encoded with epoch bits 3 on 64-bit kernels until a4dad1ae24f8 (v4.4-rc5); the v4.4 decoder maps epoch bits 3 with the base time's bit 31 set back to epoch 0 (pre-1970), ... | older-driver: v3.16 | TIME-015 (new: TIME-013) |
| V-056 | v4.4 | 256-byte inodes written with default i_extra_isize 28 until v4.3; 32 from v4.4 (EXT4-INODE-003 against EXT4-INODE-002). | latest-with-option: latest + mount -o debug_want_extra_isize=28 (new inodes get i_extra_isize 28) | INODE-002, INODE-003 (new: INODE-040) |
| V-057 | v4.4 | Large inode: pre-1970 time with epoch=0 and base MSB=1 (EXT4-TIME-013) replaces the epoch-3 encoding of kernels before v4.4-rc5 (EXT4-TIME-015). | older-driver: v3.16 | TIME-013, TIME-015 (new: TIME-013) |
| V-068 | v5.4-rc1 | Kernel decode of epoch bits 3 on pre-1970 times: the legacy workaround was dropped in v5.4-rc1 (the encoder was fixed in v4.4-rc5) | none: latest | TIME-015 |
| V-073 | v5.7-rc1 | EXT4_EOFBLOCKS_FL (0x400000, blocks allocated past EOF) is set by kernels from v2.6.34 through v5.6 and by no kernel from v5.7-rc1 (4337ecd1fe99); EXT4-IFLAGS-016 is the past form with no ... | older-driver: v4.19 | IFLAGS-016 |
| V-074 | v5.7 | EXT4_EOFBLOCKS_FL (0x400000): the same change as the change point at v5.7-rc1 (4337ecd1fe99 removed the flag with all its code in v5.7-rc1); this change point is the candidate row that ... | older-driver: v4.19 | IFLAGS-016 |
| V-086 | v6.1-rc1 | The i_version mount option is accepted and ignored: the change counter is always maintained; before v6.1 it was maintained only with -o i_version | older-driver: v5.10 | INODE-028, INODE-029 |
| V-089 | v6.1 | i_version low 32 bits only (osd1 l_i_version) (past form EXT4-INODE-038); Backup superblock content differs from the primary (s_block_group_nr, no VALID_FS, no needs_recovery) (past form ... | older-driver: v5.10 | INODE-028, INODE-038, SUPER-073, SUPER-079 |

#### 3.2.3 Extents, block maps, inline data

| Record | At | What differs | Needed | Cases |
|---|---|---|---|---|
| V-012 | v1.42.13 | mke2fs enables large_file by default from e2fsprogs v1.42.13 (commit c6889a64, first contained in v1.42.13); earlier releases set it only when the first file over 2 GiB was created. The ... | latest-with-option: latest + mke2fs -O ^large_file | BLOCKMAP-019, INODE-021 |
| V-015 | v1.43.4 | e2fsck requires the system.data xattr on every inline data inode, also files under 60 bytes (v1.43.4) | none: latest | INLINE-002, INLINE-008, XATTR-001, XATTR-002, XATTR-005, CSUM-002 |
| V-018 | v1.44.0 | ext2fs_symlink of exactly 60 bytes on an inline_data filesystem left no system.data xattr until v1.44.0 (198a2d0a) | older-driver-both: e2fsprogs v1.43.9 | INLINE-030, INLINE-035 |
| V-040 | v3.0-rc1 | zero-out fallback moved into ext4_split_extent (a985e07c2645, v7.0-rc1 per its recorded describe) and defined per conversion; the fallback for unwritten to written existed from v2.6.28 and ... | none | EXTENTS-031, EXTENTS-032 |
| V-044 | v3.6 | The zero-fill threshold of unwritten extents was a fixed 7 blocks (EXT4_EXT_ZERO_LEN) up to v3.6 and became extent_max_zeroout_kb (default 32 KiB) in v3.7-rc1. | older-driver: v2.6.28 | EXTENTS-027, EXTENTS-030 |
| V-045 | v3.7-rc1 | Same change as index 41 (ledger row at v3.7-rc1): fixed 7 blocks replaced by extent_max_zeroout_kb. | older-driver: v2.6.28 | EXTENTS-027, EXTENTS-030 |
| V-046 | v3.7 | Past form of EXT4-EXTENTS-027: a small unwritten extent fully converted by zero-filling under the fixed 7-block rule (EXT4-EXTENTS-030). | older-driver: v2.6.28 | EXTENTS-027, EXTENTS-030 |
| V-047 | v3.8 | Documentation says 160 bytes (156 before compacting the key) of inline data for a 256-byte inode; the code computes a different capacity. | none | INLINE-005 |
| V-082 | v5.13 | Regular file created under a DAX-flagged directory on an inline_data filesystem stays non-inline from v5.13; v5.8 to v5.12 made it inline with EXT4_DAX_FL | older-driver: v5.10 | INLINE-036, INLINE-039 |
| V-102 | v7.0-rc1 | Commit a985e07c2645 moved the zero-out fallback into ext4_split_extent and defined it per conversion: unwritten to written zero-fills everything outside the mapped range, written to ... | none: latest | EXTENTS-031, EXTENTS-032 |
| V-103 | v7.0 | Truncate beyond the current inline size converts to blocks even if it would fit (past form EXT4-INLINE-038) | older-driver: v6.12 | INLINE-012, INLINE-038 |

#### 3.2.4 Directories, htree, names, casefold

| Record | At | What differs | Needed | Cases |
|---|---|---|---|---|
| V-000 | v1.41.4 | Directory rebuilt by e2fsck as an htree: leaf blocks left with slack (default 20 percent of the block) from v1.41.4; before, leaves were packed until fewer than 12 bytes were left | latest-with-option: latest + e2fsck.conf (E2FSCK_CONFIG) [options] indexed_dir_slack_percentage = 0, then e2fsck -fD: ... | HTREE-028, HTREE-026 |
| V-020 | v1.45.1 | casefold as written by mke2fs v1.45.0 (feature named fname_encoding, utf8 with NFKD flags 0x12, and an ascii encoding) differs from the final form of v1.45.1 | older-driver-both: e2fsprogs v1.45.0 | CASEFOLD-001, CASEFOLD-018, CASEFOLD-030 |
| V-021 | v1.45.1 | Same change as EXT4-V-020 (past-form row): casefold superblock of v1.45.0 versus utf8-12.1 flags 0 of v1.45.1 | older-driver-both: e2fsprogs v1.45.0 | CASEFOLD-001, CASEFOLD-018, CASEFOLD-030 |
| V-033 | v2.6.29 | directory hash signedness: kernels up to v2.6.28 hash names through plain char and never read the s_flags hash bits; from v2.6.29 the kernel reads the flag set by mke2fs from its host char ... | older-driver: v2.6.28 | NAMES-015, NAMES-018 (new: NAMES-019) |
| V-042 | v3.5-rc1 | metadata_csum (v3.5): directory leaf tail, dx_tail and extent block tail exist only with the feature; kernels before v3.5 wrote none of them | latest-with-option: latest + mke2fs -t ext4 -O ^metadata_csum | DIR-006, DIR-014, HTREE-019, HTREE-020, EXTENTS-004, EXTENTS-005 |
| V-059 | v4.13-rc1 | large_dir (INCOMPAT_LARGEDIR, e08ac99fa2a2, v4.13-rc1) allows a third htree level and directories above 2 GiB, and widens the dx_entry block mask from 24 to 28 bits. | none | HTREE-005, HTREE-023, HTREE-024, HTREE-030 |
| V-079 | v5.12 | ext4_generic_delete_entry zeroes a deleted entry (merged into the previous rec_len, or the first entry of a block) from v5.13-rc1; older kernels left its header and name | latest-with-option: latest + fuse2fs (e2fsprogs v1.47.4): unlink, rmdir or rename that removes a directory entry ... | DIR-007, DIR-008, DIR-023, DIR-024 |
| V-080 | v5.13-rc1 | ext4_generic_delete_entry zeroes a deleted entry (merged into the previous rec_len, or the first entry of a block) from v5.13-rc1; older kernels left its header and name | latest-with-option: latest + fuse2fs (e2fsprogs v1.47.4): unlink, rmdir or rename that removes a directory entry ... | DIR-007, DIR-008, DIR-023, DIR-024 |
| V-081 | v5.13 | ext4_generic_delete_entry zeroes a deleted entry (merged into the previous rec_len, or the first entry of a block) from v5.13-rc1; older kernels left its header and name | latest-with-option: latest + fuse2fs (e2fsprogs v1.47.4): unlink, rmdir or rename that removes a directory entry ... | DIR-007, DIR-008, DIR-023, DIR-024 |
| V-097 | v6.13 | Name made only of Default_Ignorable_Code_Point characters: folded form has length 0 (past form EXT4-CASEFOLD-031) | older-driver: v6.12 | CASEFOLD-023, CASEFOLD-031 |
| V-100 | v6.19-rc1 | 64 KiB block directories: rec_len 65535 means 'whole block'; mounting 64 KiB blocks on a 4 KiB page host needs a large-folio kernel | none: latest + mke2fs -b 65536 | DIR-015 |

#### 3.2.5 Xattrs, EA inodes, symlinks, special files

| Record | At | What differs | Needed | Cases |
|---|---|---|---|---|
| V-026 | v1.46.6 | xattr entry name hash computed through plain char (signed on x86) by kernels up to v6.1 and e2fsprogs up to v1.46.5; kernel from v6.2 and e2fsprogs from v1.46.6 write the unsigned-char hash ... | older-driver: v5.10 | XATTR-010 (new: XATTR-035) |
| V-048 | v3.9 | Charge of a shared xattr block to a sharing inode's i_blocks: one block (before 1231b3a1eb57, v3.9-rc1) against one cluster after, on bigalloc filesystems. | older-driver: v3.8 | XATTR-024, XATTR-034 |
| V-060 | v4.13 | Fast-symlink test changed from i_blocks minus the xattr block to i_size < 60 (407cd7fb83c0, v4.13-rc1) because ea_inode adds EA-inode blocks to i_blocks. | none | SYMLINK-010, XATTR-024 |
| V-070 | v5.4 | EA inode on an inode without i_atime_extra: kernels before v5.4 store a hash with bit 31 set unclamped in i_atime; from v5.4-rc1 the kernel clamps it to 0x7FFFFFFF | latest-with-option: latest + mke2fs -O ea_inode -I 128 -d <dir> (e2fsprogs v1.47.4), the source file carrying a large ... | EAINODE-013, EAINODE-021 |
| V-087 | v6.1 | Entry-hash computed with signed char for non-ASCII names on Linux before 6.2; since then readers accept either variant and writers emit unsigned | older-driver: v5.10 | XATTR-010 |
| V-090 | v6.2-rc5 | Entry-hash computed with signed char for non-ASCII names on Linux before 6.2; since then readers accept either variant and writers emit unsigned | older-driver: v5.10 | XATTR-010 (new: XATTR-035) |
| V-092 | v6.2 | entry hash (e_hash) and block hash (h_hash) of a normal block (past form EXT4-XATTR-010) | older-driver: v5.10 | XATTR-008, XATTR-010 |
| V-099 | v6.17-rc3 | Fast-symlink detection changes when ea_inode is enabled: by i_size < 60 instead of i_blocks minus xattr block; e2fsck 1.47.4 fixed false positives for fast symlinks with EA-inode xattrs | none: latest + mke2fs -O ea_inode with a fast symlink that owns an xattr stored in an EA inode | SYMLINK-010, XATTR-024 |
| V-104 | v7.1 | user.* xattrs on socket inodes were refused by the VFS before commit dc0876b9846d; EXT4-XATTR-025 cites ext4_xattr_user_get for a regular-file/directory restriction, but the file-type check ... | none: latest | XATTR-025, XATTR-030 |

#### 3.2.6 Encryption and verity

| Record | At | What differs | Needed | Cases |
|---|---|---|---|---|
| V-066 | v4.20-rc1 | fscrypt Speck128/256 modes in a v1 policy (contents mode 7, filenames mode 8): written by kernels v4.18 and v4.19, support removed in v4.20-rc1 (578bdaabd015); v7.3 accepts modes 7 and 8 ... | older-driver-both: v4.19 | CRYPT-041, CRYPT-016 |
| V-067 | v5.4-rc1 | fs-verity and the ext4 verity feature first appear in v5.4 | none: latest | VERITY-001, VERITY-002 |
| V-069 | v5.4 | fscrypt context version 2 (40 bytes) added in v5.4; before it only context version 1 (28 bytes, master_key_descriptor) | latest-with-option: latest + ioctl FS_IOC_SET_ENCRYPTION_POLICY with struct fscrypt_policy_v1 (version ... | CRYPT-004, CRYPT-005 |
| V-085 | v5.19 | encrypt feature bit with s_encrypt_algos all zero, set by the kernel on a read-write test_dummy_encryption mount, until v5.18; from v5.19 the mount is refused without the feature and ... | older-driver: v5.10 | CRYPT-001, CRYPT-042 |
| V-094 | v6.3-rc1 | Merkle tree block size smaller than the filesystem block size (and block size not tied to PAGE_SIZE) allowed since Linux v6.3-rc1; before, only block size == PAGE_SIZE | none: latest + FS_IOC_ENABLE_VERITY with block_size equal to the page size and the filesystem block size ... | VERITY-010 |
| V-095 | v6.7-rc1 | fscrypt_context_v2 carries log2_data_unit_size in the first byte of what e2fsprogs v1.47.4 e2fsck still models as __reserved[4]. | none: latest + v2 policy with log2_data_unit_size 0 (the default) | CRYPT-006, CRYPT-036 |

#### 3.2.7 Journal and fast commit

| Record | At | What differs | Needed | Cases |
|---|---|---|---|---|
| V-014 | v1.43.2 | mke2fs default journal size grew for filesystems above 128 GB (v1.43.2) | none: latest | JOURNAL-018 |
| V-023 | v1.46.0 | Fast commit: s_num_fc_blks == 0 means 256 blocks, mke2fs writes journal_blocks/64 explicitly, recovery tolerates a bad block checksum when a later commit has an older commit time. Releases ... | none | FASTCOMMIT-001, FASTCOMMIT-002, JOURNAL-041, JOURNAL-050 |
| V-043 | v3.5 | journal INCOMPAT_64BIT: kernels through v3.4 set it only when the block count exceeds 2^32-1; from v3.5 whenever the filesystem has 64bit. Older form is 8-byte tags and 4-byte revoke ... | older-driver: v2.6.28 | JOURNAL-017, JOURNAL-058 |
| V-049 | v3.11 | Journal checksum v2: before eee06c567844 (v3.11-rc1) the tag checksum was stored as the upper 16 bits of the crc32c (`cpu_to_be32` into a 16-bit field), from v3.11 as the lower 16 bits ... | older-driver-both: v3.8 | JOURNAL-033, JOURNAL-059 (new: JOURNAL-034) |
| V-050 | v3.17 | Journal checksum v3 on a non-64bit filesystem: 16-byte tag3 with a 32-bit checksum; before v3.17 a journal with CSUM_V2 and no 64BIT used 10-byte tags (EXT4-JOURNAL-052 against ... | older-driver: v3.16 | JOURNAL-035, JOURNAL-052 (new: JOURNAL-034) |
| V-051 | v3.17 | Journal checksum v3 (INCOMPAT_CSUM_V3) replaces v2 as the journal checksum kernels write (db9ee220361d, v3.17-rc3): EXT4-JOURNAL-033 against EXT4-JOURNAL-034; on a 64-bit journal the v2 tag ... | older-driver: v3.16 | JOURNAL-034, JOURNAL-033, JOURNAL-053 (new: JOURNAL-034) |
| V-075 | v5.10-rc1 | jbd2 clears the FAST_COMMIT incompat bit when the journal is marked empty; recovery tolerates a bad descriptor or revoke checksum when a later commit block has an older commit time ... | none: latest | FASTCOMMIT-004, JOURNAL-041, JOURNAL-050 |
| V-076 | v5.10-rc2 | s_num_fc_blks == 0 with fast commit enabled means 256 blocks; the field was added in v5.10-rc2 | none: latest | FASTCOMMIT-001, FASTCOMMIT-002 |
| V-077 | v5.10 | Fast commit area geometry (j_last, j_fc_first, j_fc_last) and the FAST_COMMIT bit cleared on a clean journal, as first released in v5.10 | none: latest | FASTCOMMIT-003, FASTCOMMIT-004 |
| V-078 | v5.11-rc1 | s_num_fc_blks == 0 means 256 blocks, now through jbd2_journal_get_num_fc_blks (v5.11-rc1) | none: latest | FASTCOMMIT-001, FASTCOMMIT-002 |
| V-083 | v5.16 | EXT4_FC_TAG_INODE of an inline-data inode carries the whole inode from v5.16 (6c31a689b2e9); before, 128 bytes plus i_extra_isize | older-driver: v5.10 | FASTCOMMIT-026 |
| V-084 | v5.16 | EXT4_FC_TAG_INODE of an inline-data inode: whole s_inode_size inode including i_block and the in-inode xattr area from v5.16; past form is 128 bytes plus i_extra_isize | older-driver: v5.10 | FASTCOMMIT-026, FASTCOMMIT-030 |
| V-088 | v6.1 | Fast commit block filling rule changed in 48a6a66db82b: before v6.2 tags had to start 10 bytes and end 1 byte before the block end; the commit message says old kernels cannot replay ... | older-driver: v5.10 | FASTCOMMIT-009, FASTCOMMIT-027 |
| V-091 | v6.2 | Fast commit block filling rule changed in 48a6a66db82b: before v6.2 tags had to start 10 bytes and end 1 byte before the block end; the commit message says old kernels cannot replay ... | older-driver: v5.10 | FASTCOMMIT-009, FASTCOMMIT-027 |
| V-093 | v6.2 | EXT4_FC_TAG_PAD: padding at the end of a block (past form EXT4-FASTCOMMIT-027) | older-driver: v5.10 | FASTCOMMIT-009, FASTCOMMIT-027 |

#### 3.2.8 State, orphans, quota, checksums

| Record | At | What differs | Needed | Cases |
|---|---|---|---|---|
| V-004 | v1.41.13 | e2fsck from v1.41.13 clears the error-recording superblock fields (s_error_count, s_first_error_*, s_last_error_*); earlier e2fsck has no code for them and leaves what the kernel recorded | older-driver: e2fsprogs v1.41.3 | STATE-005, STATE-006, SUPER-049 (new: STATE-029) |
| V-006 | v1.42.5 | Hidden quota inodes (inodes 3 and 4) are always created by tune2fs -O quota from v1.42.5; v1.42 to v1.42.4 adopted an existing regular file aquota.user / aquota.group as the quota inode | older-driver: e2fsprogs v1.42.4 | QUOTA-001, QUOTA-019 |
| V-008 | v1.42.10 | e2fsck quota handling fixed in v1.42.10 for a quota inode inconsistent with actual usage; mke2fs and tune2fs quota warnings removed | none: latest | QUOTA-001 |
| V-013 | v1.43.0 | v1.43.0 ext4 profile defaults and the inode extra size: 64bit default in mke2fs.conf (metadata_csum follows in v1.44.0), and i_extra_isize 28 became 32 when i_projid was added to struct ... | older-driver: e2fsprogs v1.42.4 | CSUM-004, CSUM-005, CSUM-018, GROUPS-008, GROUPS-009, SUPER-060, DIR-006, DIR-014, HTREE-019, HTREE-020, EXTENTS-004, EXTENTS-005, INODE-002, INODE-003 (new: INODE-040) |
| V-017 | v1.44.0 | metadata_csum enabled by default in the ext4 profile of mke2fs.conf from v1.44.0; large_dir (3-level htree, directories above 2 GiB) introduced | latest-with-option: latest + mke2fs -O ^metadata_csum (adds uninit_bg for the crc16 form: -O ... | CSUM-004, CSUM-005, HTREE-005, HTREE-023, HTREE-024 |
| V-027 | v1.47.0 | mke2fs.conf ext4 profile gained metadata_csum_seed and orphan_file in v1.47.0 (the v1.46.3 profile lists neither); the feature flags, the seed field and the orphan file inode differ on disk | latest-with-option: latest + mke2fs -t ext4 -O ^metadata_csum_seed,^orphan_file | CSUM-018, CSUM-019, ORPHAN-001, ORPHAN-008 |
| V-029 | v1.47.4 | mke2fs default orphan file size: v1.47.0 to v1.47.3 wrote 32 blocks below 131072 blocks, num_blocks / 4096 blocks below 2097152 blocks and 512 blocks above, with no cap; v1.47.4 (6f03c698) ... | older-driver: e2fsprogs v1.47.3 + mke2fs -O orphan_file -E orphan_file_size=<blocks of the old default, in the units ... | ORPHAN-010, ORPHAN-021, ORPHAN-011 |
| V-030 | v1.47.4 | Orphan file size, past form EXT4-ORPHAN-021 against EXT4-ORPHAN-010: the same change as the ledger change point of the same release (the default sizing and the 8 MiB cap of 6f03c698, ... | older-driver: e2fsprogs v1.47.3 + mke2fs -O orphan_file -E orphan_file_size=<blocks of the old default, in the units ... | ORPHAN-010, ORPHAN-021 |
| V-032 | v2.6.29 | ext4_orphan_add records nothing without a journal; kernels before v2.6.29 refused to mount a filesystem without a journal ('No journal on filesystem'), so no release wrote an orphan list on ... | none | ORPHAN-001 |
| V-036 | v2.6.36-rc1 | superblock error recording (s_error_count, s_first_error_*, s_last_error_*), s_mount_opts and the s_default_mount_opts bits 0x100-0x800 exist from v2.6.36; before, ERROR_FS was the only ... | latest-with-option: latest + tune2fs -E force_fsck | STATE-005, STATE-006, SUPER-049, SUPER-030, SUPER-031 |
| V-037 | v2.6.36 | superblock error recording (s_error_count, s_first_error_*, s_last_error_*), s_mount_opts and the s_default_mount_opts bits 0x100-0x800 exist from v2.6.36; before, ERROR_FS was the only ... | latest-with-option: latest + tune2fs -E force_fsck | STATE-005, STATE-006, SUPER-049, SUPER-030, SUPER-031 |
| V-038 | v2.6.36 | superblock error recording (s_error_count, s_first_error_*, s_last_error_*), s_mount_opts and the s_default_mount_opts bits 0x100-0x800 exist from v2.6.36; before, ERROR_FS was the only ... | latest-with-option: latest + tune2fs -E force_fsck | STATE-005, STATE-026 |
| V-058 | v4.11-rc1 | EXT4_IOC_SHUTDOWN is added in v4.11-rc1 (783d94854499); DEFAULT leaves a clean filesystem, LOGFLUSH and NOLOGFLUSH abort the journal. | none | STATE-014, STATE-015 |
| V-061 | v4.13 | Orphan fast symlink: before 407cd7fb83c0 (v4.13-rc1) eviction set i_size 0 and left the target text in i_block; since then it also zeroes i_data (EXT4-ORPHAN-022 against EXT4-ORPHAN-005). | older-driver: v3.16 | ORPHAN-005, ORPHAN-022 |
| V-062 | v4.17-rc1 | -ESHUTDOWN is passed to jbd2 on EXT4_IOC_SHUTDOWN with LOGFLUSH or NOLOGFLUSH (fb7c02445c49, v4.17-rc1); before it the errno was 0. | none | STATE-014, STATE-015 |
| V-064 | v4.19-rc1 | s_*_error_time_hi bytes added after the error records in v4.19 (the errcode byte is index 67/68) | none: latest | STATE-007, STATE-025 |
| V-071 | v5.6-rc1 | s_first_error_errcode / s_last_error_errcode (EXT4_ERR_*) added in v5.6; before, both bytes were reserved and written as 0 | latest-with-option: latest + fuse2fs (e2fsprogs v1.47.4): an operation that fails with an I/O error, a corruption ... | STATE-007, STATE-025 (new: STATE-030) |
| V-072 | v5.6 | Error code field values (EXT4_ERR_*): from v5.6 every record carries a code (mapped or EXT4_ERR_UNKNOWN); past form is errcode 0 | latest-with-option: latest + fuse2fs (e2fsprogs v1.47.4): an operation that fails with an I/O error, a corruption ... | STATE-007, STATE-025 (new: STATE-030) |
| V-096 | v6.8-rc1 | EXT4_IOC_SHUTDOWN: DEFAULT freezes, sets the shutdown flag and thaws (leaves a clean fs); LOGFLUSH and NOLOGFLUSH abort the journal with -ESHUTDOWN, which jbd2 stores in the journal ... | none: latest + EXT4_IOC_SHUTDOWN with flags 0, 1 or 2 | STATE-014, STATE-015 |
| V-098 | v6.15-rc1 | EXT4_IOC_SHUTDOWN: DEFAULT freezes, sets the shutdown flag and thaws (leaves a clean fs); LOGFLUSH and NOLOGFLUSH abort the journal with -ESHUTDOWN, which jbd2 stores in the journal ... | none: latest + EXT4_IOC_SHUTDOWN with flags 0, 1 or 2 | STATE-014, STATE-015 |
| V-101 | v6.19 | Error with errors=remount-ro or abort: journal aborted, needs_recovery stays, ERROR_FS set (past form EXT4-STATE-027) | older-driver: v6.12 | STATE-009, STATE-027 |

### 3.3 Past-form cases (a form that the latest driver may not write)

50 live cases have a `superseded_by` link or a `written_by.to`. "In ledger" lists the records that name the case (first three). Every one of them is named by at least one ledger record (the eight that were missing in the earlier version of this report were added in merge run 8). The ledger is built from change points; a past form with a `written_by.to` but no successor case is still one.


### 3.4 Kernel versus e2fsprogs differences and other version-dependent facts kept in notes only

Each is stated in the notes of the named cases (settle and checkpoint logs list them as "version-dependent").
Phase 2 uses them to decide which tool writes the image.

| Difference | Cases |
|---|---|
| Interior dx_node limit of an encrypted + casefolded directory: kernel uses the 8-byte (16 with hash in the dirent) entry size, e2fsck computes (blocksize - 8 - tail) / 8 and reports a limit mismatch on the kernel value | CASEFOLD-029, INV HTREE-009 |
| EA inode on an inode without `i_atime_extra`: the hash with bit 31 set is stored raw by kernels v4.13..v5.3 and clamped to 0x7FFFFFFF from v5.4; libext2fs stores it raw and leaves the epoch bits 0, the kernel sets epoch bits on 64-bit kernels v4.13..v4.18 and always from v4.19 | EAINODE-013, EAINODE-021, EAINODE-014 |
| Fast symlink with a 1 to 3 byte target on an extents filesystem: the kernel leaves the extent header byte 0x04 at `i_block[4]`, e2fsprogs writes zeros after the NUL. The kernel writes it on every extents filesystem (before v2.6.29 only with the `extents` mount option), identical at v2.6.28 to v7.3, so there is no past-form case | SYMLINK-016 |
| Fast-symlink test: `i_blocks` minus the xattr block (to v4.12), `i_size < 60` (v4.13), changed again in v6.17-rc3 (b4cc4a407726, with ea_inode) | SYMLINK-010, XATTR-024 |
| EA inode placement threshold, `i_blocks` charge and the owner of EA inodes differ between kernel and libext2fs | EAINODE-004, EAINODE-010, XATTR-024 |
| Inode checksum for non-Linux creator OS: the kernel skips it, libext2fs does not | CSUM-009, CSUM-020 |
| Directory leaf, dx and extent-block checksum tails: kernel from v3.5, libext2fs from v1.43 | DIR-006, DIR-014, EXTENTS-004, EXTENTS-005 |
| `s_max_mnt_count` 0: the kernel treats it as 20, e2fsprogs has no such rule | SUPER-040 |
| `EXT4_FC_REPLAY` in `s_state`: e2fsck writes it (v1.46.0) and persists it across an interrupted replay, the kernel never does | STATE-028 |
| Journal superblock UUID: the kernel writes 16 zero UUID bytes after the first descriptor tag, debugfs writes the journal superblock UUID; `tune2fs -U` with an internal journal keeps the jsb UUID | JOURNAL-024, JOURNAL-055 |
| `fscrypt_context_v2`: e2fsprogs models bytes 1..4 as `__reserved[4]`; the kernel stores `log2_data_unit_size` there from v6.7 | CRYPT-006, CRYPT-036 |
| Fast-commit area recovery wrap point and the fast-commit block fill rule (see 3.1) | FASTCOMMIT-003, FASTCOMMIT-009 |
| Shutdown `LOGFLUSH` ordering: kernel v4.11..v7.1 versus the v7.2 commit-first order, so the last transaction may differ; -ESHUTDOWN stored as 0 by jbd2 | STATE-014, STATE-015 |
| Directory entry wipe on delete: kernel v5.13, e2fsprogs `ext2fs_unlink` never wipes | DIR-023, DIR-024 |
| Orphan file default size: e2fsprogs v1.47.0 to v1.47.3 size 32 to 512 blocks with no cap; v1.47.4 sizing and cap; kernel limit none to v6.17, 8 MiB from v6.18-rc1, 512 blocks from v6.19-rc1 (the e2fsprogs part is ledger V-029 and V-030) | ORPHAN-010, ORPHAN-021, INV ORPHAN-009 |
| `s_log_cluster_size` limit 20 to v7.2, 18 from v7.3; `EXT4_MAX_LOGICAL_BLOCK` 0xFFFFFFFF to 0xFFFFFFFE (v5.7-rc7, bound only for iomap); extent depth cap 5 from v4.18 | INV SUPER-002, INV EXTENTS-010, INV EXTENTS-003, EXTENTS-034 |
| `SUPER-081` default mount option bit `block_validity`: read v2.6.36..v3.17, ignored from v3.18 (the v7.3 kernel sets it unconditionally) | SUPER-081 |
| Superblock `*_hi` halves without 64bit: the kernel read them until v5.10-rc1, libext2fs ignores them since v1.42 | INV SUPER-054 |
| Backup superblock `s_block_group_nr` 0 in backups: kernel online resize until v6.0, set from v6.1; e2fsprogs writer ended at v1.11 | SUPER-079 |
| mke2fs: `i_extra_isize` and `-I 128` defaults, 64bit default (v1.43), metadata_csum default (v1.44.0, not v1.43.0), large_file default (v1.42.13), orphan_file and metadata_csum_seed in the ext4 profile (v1.47.0) | INODE-002, CSUM-004, BLOCKMAP-019, ORPHAN-001 |

### 3.5 Introductions: which release first has the form (plain `since`)

354 live cases have a `since` later than the cut-off. Their older form does not exist, so they are not change points. They need a driver at
or after the release shown; the latest driver builds them unless a row in 3.2 or 3.3 says otherwise. Cases with `since` earlier than the cut-off are
written `<= v2.6.28` (406 live cases) and need no particular release. A `since` that names an e2fsprogs release is
the release of the tool that first writes the form.

| Since | Cases | Ids |
|---|---|---|
| v2.6.29 | 2 | NAMES-015, NAMES-019 |
| v2.6.30 | 2 | IFLAGS-018, SUPER-048 |
| v2.6.31 | 1 | SUPER-038 |
| v2.6.32 | 1 | TIME-015 |
| v2.6.33 | 4 | QUOTA-004, QUOTA-005, QUOTA-010, QUOTA-014 |
| v2.6.34 | 1 | IFLAGS-016 |
| v2.6.36 | 7 | STATE-005, STATE-006, STATE-025, STATE-029, SUPER-031, SUPER-049, SUPER-053 |
| v3.0 | 2 | MMP-002, MMP-004 |
| v3.2 | 1 | XATTR-034 |
| v3.3 | 1 | RESIZE-010 |
| v3.5 | 23 | BLOCKMAP-032, CSUM-004, CSUM-005, CSUM-007, CSUM-008, CSUM-009, CSUM-010, CSUM-020, CSUM-023, CSUM-024, DIR-006, DIR-019, DIR-026, EXTENTS-005, HTREE-019, HTREE-020, JOURNAL-052, JOURNAL-053, JOURNAL-055, JOURNAL-056, JOURNAL-059, MMP-011, XATTR-026 |
| v3.7 | 1 | RESIZE-011 |
| v3.8 | 25 | INLINE-002, INLINE-003, INLINE-004, INLINE-005, INLINE-006, INLINE-007, INLINE-008, INLINE-009, INLINE-010, INLINE-011, INLINE-013, INLINE-014, INLINE-015, INLINE-016, INLINE-017, INLINE-019, INLINE-020, INLINE-021, INLINE-022, INLINE-023, INLINE-024, INLINE-025, INLINE-033, INLINE-037, INLINE-038 |
| v3.9 | 5 | BLOCKMAP-017, EXTENTS-027, EXTENTS-028, EXTENTS-029, XATTR-024 |
| v3.10 | 2 | BLOCKMAP-023, SPECIALINO-008 |
| v3.11 | 1 | JOURNAL-033 |
| v3.17 | 2 | JOURNAL-034, JOURNAL-035 |
| v3.18 | 1 | SPECIAL-006 |
| v4.0 | 1 | FEATURES-011 |
| v4.1 | 17 | CRYPT-002, CRYPT-005, CRYPT-007, CRYPT-008, CRYPT-017, CRYPT-018, CRYPT-019, CRYPT-020, CRYPT-021, CRYPT-023, CRYPT-024, CRYPT-025, CRYPT-026, CRYPT-027, CRYPT-032, CRYPT-037, CRYPT-042 |
| v4.2 | 1 | CRYPT-022 |
| v4.4 | 2 | INODE-002, INODE-040 |
| v4.5 | 4 | IFLAGS-017, PROJECT-001, PROJECT-005, PROJECT-006 |
| v4.10 | 1 | JOURNAL-057 |
| v4.11 | 7 | INODE-011, STATE-014, STATE-015, TIME-017, TIME-018, TIME-019, TIME-030 |
| v4.13 | 25 | CRYPT-013, EAINODE-001, EAINODE-002, EAINODE-003, EAINODE-004, EAINODE-005, EAINODE-006, EAINODE-007, EAINODE-010, EAINODE-011, EAINODE-012, EAINODE-013, EAINODE-014, EAINODE-015, EAINODE-016, EAINODE-017, EAINODE-018, EAINODE-019, EAINODE-021, HTREE-005, HTREE-023, HTREE-030, ORPHAN-005, ORPHAN-006, SYMLINK-010 |
| v4.18 | 1 | CRYPT-041 |
| v4.19 | 1 | SUPER-045 |
| v5.0 | 3 | CRYPT-009, CRYPT-014, CRYPT-033 |
| v5.2 | 15 | CASEFOLD-004, CASEFOLD-005, CASEFOLD-006, CASEFOLD-007, CASEFOLD-008, CASEFOLD-011, CASEFOLD-012, CASEFOLD-020, CASEFOLD-021, CASEFOLD-022, CASEFOLD-023, CASEFOLD-024, CASEFOLD-025, CASEFOLD-026, CASEFOLD-027 |
| v5.4 | 21 | CRYPT-004, CRYPT-038, CRYPT-039, TIME-003, TIME-012, VERITY-002, VERITY-003, VERITY-004, VERITY-005, VERITY-006, VERITY-007, VERITY-008, VERITY-009, VERITY-011, VERITY-012, VERITY-013, VERITY-014, VERITY-015, VERITY-017, VERITY-019, VERITY-020 |
| v5.5 | 2 | CRYPT-010, CRYPT-034 |
| v5.6 | 2 | STATE-007, STATE-030 |
| v5.8 | 5 | CRYPT-011, CRYPT-035, IFLAGS-013, INLINE-039, XATTR-015 |
| v5.10 | 25 | FASTCOMMIT-002, FASTCOMMIT-003, FASTCOMMIT-004, FASTCOMMIT-005, FASTCOMMIT-006, FASTCOMMIT-007, FASTCOMMIT-008, FASTCOMMIT-010, FASTCOMMIT-011, FASTCOMMIT-012, FASTCOMMIT-013, FASTCOMMIT-014, FASTCOMMIT-015, FASTCOMMIT-016, FASTCOMMIT-017, FASTCOMMIT-018, FASTCOMMIT-019, FASTCOMMIT-020, FASTCOMMIT-021, FASTCOMMIT-024, FASTCOMMIT-025, FASTCOMMIT-027, FASTCOMMIT-028, FASTCOMMIT-029, FASTCOMMIT-030 |
| v5.13 | 8 | CASEFOLD-015, CASEFOLD-016, CASEFOLD-017, CASEFOLD-019, CASEFOLD-028, DIR-007, DIR-008, INLINE-036 |
| v5.14 | 1 | JOURNAL-049 |
| v5.15 | 5 | ORPHAN-014, ORPHAN-015, ORPHAN-016, ORPHAN-017, ORPHAN-018 |
| v5.16 | 1 | FASTCOMMIT-026 |
| v6.0 | 2 | CRYPT-015, RESIZE-014 |
| v6.2 | 3 | CRYPT-016, FASTCOMMIT-009, XATTR-035 |
| v6.3 | 1 | VERITY-010 |
| v6.7 | 2 | CRYPT-006, CRYPT-036 |
| v6.12 | 1 | CASEFOLD-031 |
| v6.13 | 1 | CASEFOLD-032 |
| v6.15 | 1 | CASEFOLD-003 |
| v6.16 | 1 | CRYPT-040 |
| v6.18 | 3 | SUPER-018, SUPER-042, SUPER-065 |
| v7.0 | 2 | EXTENTS-031, INLINE-012 |
| v7.1 | 1 | XATTR-030 |
| e2fsprogs v1.41.4 | 1 | HTREE-028 |
| e2fsprogs v1.41.5 | 2 | SUPER-046, SUPER-047 |
| e2fsprogs v1.41.13 | 1 | SUPER-081 |
| e2fsprogs v1.42 | 43 | BIGALLOC-001, BIGALLOC-002, BIGALLOC-003, BIGALLOC-004, BIGALLOC-005, BIGALLOC-006, BIGALLOC-007, BIGALLOC-010, BIGALLOC-012, BIGALLOC-013, BITMAPS-017, BLOCKMAP-022, CSUM-003, EXTENTS-015, EXTENTS-017, EXTENTS-020, EXTENTS-035, EXTENTS-036, GROUPS-009, GROUPS-038, INODE-026, JOURNAL-017, JOURNAL-029, JOURNAL-050, JOURNAL-058, MMP-001, MMP-003, MMP-006, MMP-007, MMP-008, QUOTA-001, QUOTA-002, QUOTA-003, QUOTA-016, QUOTA-017, QUOTA-019, RESIZE-007, RESIZE-022, SPECIALINO-028, SUPER-060, SUPER-061, SUPER-062, XATTR-023 |
| e2fsprogs v1.42.8 | 2 | OWNER-005, OWNER-008 |
| e2fsprogs v1.42.9 | 2 | GROUPS-010, GROUPS-011 |
| e2fsprogs v1.42.10 | 8 | BLOCKSIZE-006, EXTENTS-023, GROUPS-005, GROUPS-006, GROUPS-007, GROUPS-019, GROUPS-039, RESIZE-021 |
| e2fsprogs v1.42.12 | 1 | GROUPS-018 |
| e2fsprogs v1.43 | 17 | CRYPT-001, CSUM-018, CSUM-019, DIR-014, GROUPS-012, INLINE-001, INLINE-018, INLINE-026, INLINE-031, INLINE-035, JOURNAL-011, PROJECT-002, PROJECT-003, PROJECT-007, PROJECT-008, RESIZE-018, XATTR-011 |
| e2fsprogs v1.43.5 | 1 | PROJECT-009 |
| e2fsprogs v1.44.0 | 3 | EAINODE-008, EAINODE-020, INLINE-030 |
| e2fsprogs v1.44.3 | 3 | FEATURES-010, FEATURES-014, RESIZE-005 |
| e2fsprogs v1.44.4 | 1 | VERITY-001 |
| e2fsprogs v1.45.0 | 3 | CASEFOLD-002, CASEFOLD-018, CASEFOLD-030 |
| e2fsprogs v1.45.1 | 1 | CASEFOLD-001 |
| e2fsprogs v1.45.5 | 1 | SPECIALINO-006 |
| e2fsprogs v1.45.7 | 1 | CASEFOLD-029 |
| e2fsprogs v1.46.0 | 5 | CRYPT-012, FASTCOMMIT-001, STATE-028, SUPER-055, SUPER-080 |
| e2fsprogs v1.47.0 | 7 | ORPHAN-008, ORPHAN-009, ORPHAN-011, ORPHAN-012, ORPHAN-013, ORPHAN-019, ORPHAN-021 |
| e2fsprogs v1.47.1 | 2 | OWNER-009, TIME-026 |
| e2fsprogs v1.47.4 | 1 | ORPHAN-010 |

## 4. Version survey

### 4.1 Cut-off

Kernel v2.6.28 and e2fsprogs v1.41.3 (the newest e2fsprogs release dated at or before v2.6.28). Chosen by the user on
2026-12-04. Reason recorded in `checkpoints.json`: "ext4 declared stable in Linux 2.6.28; the survey goes no further back. Forms older than this get since "<= v2.6.28"." The brief states the same choice as "as far back as is
practical to build". A form whose every writer ended before the cut-off is out of scope (rule in section 7).

### 4.2 Checkpoint releases

`change_points.py` found 105 change points (e2fsprogs: 31, linux: 74) and chose the smallest set of releases
with one release inside every older-form range. Indexes are 0-based positions in `work/version/change-points.jsonl`; `V-NNN` ledger ids
use the same number.

| Release | Repo | Covers | Change-point indexes | What it was read for |
|---|---|---|---|---|
| v2.6.28 (cut-off) | linux | 53 | 31-47, 52-54, 56, 58-63, 65-67, 73, 75-81, 83, 86-87, 89-90, 92, 94-96, 98-102, 104 | Cut-off. Forms at the cut-off: plain-char directory hash and no `s_flags` hash bits (NAMES-018), ERROR_FS with no error information (STATE-026), all-ones pre-1970 extra word, 7-block zero-fill, flag inheritance minus INDEX and EXTENTS. Bit 0x800 as ECOMPR was found to be never written (case dropped). |
| v3.8 | linux | 47 | 48-50, 52-68, 71-81, 83, 86-87, 89-90, 92, 94-96, 98-104 | Journal checksum v2 stores the upper 16 bits of the crc32c (JOURNAL-059); xattr block charged as one block on bigalloc (XATTR-034); zero-fill threshold is 0 blocks at v3.8. |
| v3.16 | linux | 46 | 50-68, 71-81, 83, 86-87, 89-90, 92, 94-96, 98-104 | i_version not maintained without `-o i_version` (INODE-038); journal v2 tag sizes; ext3-era forms still in the tree; pre-1970 epoch 3. Read twice (a second delta read covered indexes the first did not). |
| v4.19 | linux | 33 | 66-81, 83, 85-87, 89-90, 92, 94-96, 98-104 | fscrypt v1 context with Speck128/256 modes 7 and 8 (CRYPT-041); reader-only bound changes (`EXT4_MAX_CLUSTER_LOG_SIZE`, `EXT4_MAX_LOGICAL_BLOCK`). Superblock `_hi` time bytes and error `_hi` bytes first appear here. |
| v5.10 | linux | 26 | 78-96, 98-104 | First fast commit release (FASTCOMMIT-003, TAG_INODE of inline-data inodes FASTCOMMIT-030); inline regular file under a DAX directory (INLINE-039); signed-char xattr hash; i_version flag; short journal with fast commit fails the mount. |
| v6.12 | linux | 8 | 97-104 | Casefold ignorable code points folded to themselves (CASEFOLD-031); abort with `errors=remount-ro` (STATE-009); no new past form. |
| v1.41.3 (cut-off) | e2fsprogs | 24 | 0-5, 7-17, 19, 23-28 | Cut-off. Last flex group inode-table search (GROUPS-040), e2fsck error-field clearing (STATE-029), root owner, last-group metadata spacing. |
| v1.42.4 | e2fsprogs | 20 | 6-17, 19, 22-28 | Hidden quota inodes versus an adopted `aquota.user` (QUOTA-019); added late because QUOTA-019 `written_by.to` is v1.42.4. Quota needs a build with `--enable-quota`. No past form added. |
| v1.43.9 | e2fsprogs | 10 | 17-19, 22-28 | Profile defaults before metadata_csum (v1.44.0), 60-byte inline symlink without `system.data`, meta_bg chosen with resize_inode left on. 33 operations, no new case. |
| v1.45.0 | e2fsprogs | 9 | 20-28 | Casefold as v1.45.0 wrote it: feature name `fname_encoding`, utf8 flags 0x12, an `ascii` encoding (CASEFOLD-030); bigalloc bad-block marking; `s_overhead_clusters` left 0. |
| v1.47.3 | e2fsprogs | 2 | 29-30 | Orphan file size: the last release without the 8 MiB cap, so the only driver for an orphan file above 8 MiB (ORPHAN-021, ORPHAN-011; change points 29 and 30). A delta read of this tag only; no new case. |

Also read, and later dropped from the checkpoint set (their patches stay applied): linux v6.1, v5.15 and e2fsprogs v1.42.11. Linux v3.6 was
judged not needed (v2.6.28 writes the same 7-block form; no checkpoint added). The v1.36 release notes were set aside as before the cut-off.

### 4.3 Linux v4.19: a checkpoint, and now a driver

The earlier version of this report said no ledger record needed v4.19. That is no longer true. `check_ledger.py` now lists v4.19 among the
drivers needed. Three records name it: V-066, V-073, V-074.

| Record | Case | What it is | Needed |
|---|---|---|---|
| V-066 | CRYPT-041, CRYPT-016 | fscrypt v1 policy with Speck128/256 (contents mode 7, filenames mode 8). Written by kernels v4.18 and v4.19, removed in v4.20-rc1. | older-driver-both, v4.19 (v7.3 refuses the policy, so it cannot write or use the directory) |
| V-073, V-074 | IFLAGS-016 | `EXT4_EOFBLOCKS_FL` (0x400000). Set by kernels v2.6.34 to v5.6, by none from v5.7-rc1. | older-driver, v4.19 (the newest checkpoint inside the writer range) |

`change_points.py` kept v4.19 because it lies inside the older-form range of 33 change points (indexes 66-81, 83, 85-87, 89-90, 92, 94-96, 98-104).
Of those, 3 need v4.19, 9 need another checkpoint
(v5.10 or v6.12), and 21 need the latest driver or none. fuse2fs is the writer for V-071 and V-072 (the error record without an error code): `recorded_as`
`latest-with-option`, option fuse2fs (e2fsprogs v1.47.4), `driver_needed` `latest`. This was rechecked against `ledger.jsonl`; the earlier version's "fuse2fs for 67 and 68, first
recorded as linux v4.19" described an earlier state of the same two records (the index numbers moved by 4 when six records were added).
The read of v4.19 produced citations at v4.19 for existing cases, one past form (CRYPT-041) and the reader-only bound changes
(`EXT4_MAX_CLUSTER_LOG_SIZE`, `EXT4_MAX_LOGICAL_BLOCK`).

**What the tools do with CRYPT-041.** e2fsck v1.47.4 (`fscrypt_context_to_policy`) accepts any modes in a 28-byte v1 context and compares policies
byte by byte. `e2p_encmode2string` names modes 0 to 3 only and no tool calls it. `debugfs ls` prints `<encrypted (len)>`. So neither tool
refuses or prints modes 7 and 8 (source in the notes of CRYPT-041; merge 8).

### 4.4 Past-form cases added by the survey and settle steps

Cases created by version-survey readers (`NEW-V*`), by the settle workers that read the logs of one area (`NEW-SETTLE-*`) and by the
decide step (`NEW-DECIDE-*`, mixed volumes) as `merge-state.json` records them. A mixed-volume case is one where the old and the new form
coexist in one structure.

| Found by | Case | Status | Form | Since | Written (from .. to) |
|---|---|---|---|---|---|
| mixed volume (decide) | STATE-029 | hypothesis | Error-recording fields left set after a check by an e2fsck older than v1.41.13 (s_state ... | v2.6.36 | v2.6.36 .. e2fsprogs v1.41.12 |
| mixed volume (decide) | NAMES-019 | hypothesis | Indexed directory holding names with bytes >= 0x80 hashed with both signednesses: early ... | v2.6.29 | v2.6.29 .. now |
| mixed volume (decide) | INODE-040 | hypothesis | Mixed i_extra_isize on one volume: inodes still at the earlier size (28 from e2fsprogs ... | v4.4 | v4.4 .. now |
| mixed volume (decide) | STATE-030 | hypothesis | Mixed error record: first error written before the error code field existed ... | v5.6 | v5.6 .. now |
| mixed volume (decide) | XATTR-035 | hypothesis | Mixed xattr block: entry hashes of non-ASCII names in the signed-char variant beside ... | v6.2 | v6.2 .. now |
| mixed volume (decide) | CASEFOLD-032 | hypothesis | Casefolded htree directory holding names with ignorable code points placed by two ... | v6.13 | v6.13 .. now |
| settle | TIME-031 | hypothesis | Large inode: legacy pre-1970 time with the extra word all ones (64-bit kernels before the ... | <= v2.6.28 | <= v2.6.28 .. v2.6.31 |
| settle | CRYPT-042 | hypothesis | encrypt feature bit set with s_encrypt_algos all zero, set by the kernel on a read-write ... | v4.1 | v4.1 .. v5.18 |
| settle | CASEFOLD-031 | hypothesis | Casefold name hash and comparison with Default_Ignorable_Code_Point characters kept ... | v6.12 | v6.12 .. v6.12 |
| settle | INLINE-038 | hypothesis | Past form: truncate beyond the inline capacity leaves INLINE_DATA_FL set with i_size ... | v3.8 | v3.8 .. v6.19 |
| settle | INODE-039 | hypothesis | i_extra_isize 4 (large inode of the ext3-era struct: only i_extra_isize and i_pad1) | <= v2.6.28 | <= v2.6.28 .. v4.2 |
| settle | IFLAGS-020 | hypothesis | Flags inherited by new inodes: every parent flag except INDEX and EXTENTS (past form) | <= v2.6.28 | <= v2.6.28 .. v2.6.29 |
| settle | LINKS-009 | hypothesis | File with i_links_count at 32000 (EXT3_LINK_MAX, past form) | <= v2.6.28 | <= v2.6.28 .. v4.2 |
| settle | LINKS-010 | hypothesis | Directory with 31998 subdirectories (i_links_count 32000, past form) | <= v2.6.28 | <= v2.6.28 .. v4.2 |
| settle | INLINE-039 | hypothesis | Past form: regular file created under a DAX-flagged directory on an inline_data ... | v5.8 | v5.8 .. v5.12 |
| settle | JOURNAL-058 | hypothesis | Past form: 32-bit journal on a 64bit filesystem with fewer than 2^32 blocks (kernel ... | e2fsprogs v1.42 | e2fsprogs v1.42 .. v3.4 |
| settle | SPECIALINO-028 | hypothesis | Bad blocks given to mke2fs on a bigalloc filesystem marked at the wrong block (before ... | e2fsprogs v1.42 | e2fsprogs v1.42 .. e2fsprogs v1.45.4 |
| settle | ORPHAN-022 | hypothesis | Orphan fast symlink with i_size 0 and the old target still in i_block (kernels before ... | <= v2.6.28 | <= v2.6.28 .. v4.12 |
| settle | STATE-027 | hypothesis | Error with errors=remount-ro or abort: journal aborted with s_errno -EIO whatever the ... | <= v2.6.28 | <= v2.6.28 .. v6.18 |
| settle | STATE-028 | hypothesis | s_state EXT4_FC_REPLAY (0x20) left on disk by an interrupted e2fsck fast-commit replay | e2fsprogs v1.46.0 | e2fsprogs v1.46.0 .. now |
| settle | FEATURES-015 | retired | Legacy compat bit exclude_bitmap (0x100, named snapshot_bitmap by e2fsprogs) set | e2fsprogs v1.42 | - .. now |
| settle | FEATURES-016 | retired | ro_compat replica (0x800) set | e2fsprogs v1.42.1 | - .. now |
| settle | SUPER-081 | hypothesis | s_default_mount_opts bits nobarrier (0x100), block_validity (0x200), discard (0x400) and ... | e2fsprogs v1.41.13 | e2fsprogs v1.41.13 .. now |
| settle | SUPER-082 | retired | Never-used superblock snapshot fields (s_snapshot_inum, s_snapshot_id, ... | e2fsprogs v1.41.13 | - .. now |
| settle | SUPER-083 | retired | Never-used superblock field s_lpf_ino with non-zero content | v4.1 | - .. now |
| settle | XATTR-034 | hypothesis | Second and later sharer of an xattr block on a bigalloc filesystem charged one block in ... | v3.2 | v3.2 .. v3.8 |
| settle | EAINODE-021 | hypothesis | EA inode on an inode without i_atime_extra, hash with bit 31 set: kernels before v5.4 ... | v4.13 | v4.13 .. v5.3 |
| survey read | GROUPS-040 | hypothesis | flex_bg last flex group too small for its inode table fragment: inode table placed in an ... | <= v2.6.28 | <= v2.6.28 .. e2fsprogs v1.41.9 |
| survey read | CASEFOLD-030 | hypothesis | Casefold feature with s_encoding = 0 (`ascii`, `EXT4_ENC_ASCII`) as written by e2fsprogs ... | e2fsprogs v1.45.0 | e2fsprogs v1.45.0 .. e2fsprogs v1.45.0 |
| survey read | INODE-038 | hypothesis | i_version counter of a non-directory inode not maintained on a volume mounted without the ... | <= v2.6.28 | <= v2.6.28 .. v6.0 |
| survey read | VERITY-019 | hypothesis | Merkle tree with three levels (more than 16384 data blocks for SHA-256 and 4K tree blocks) | v5.4 | v5.4 .. now |
| survey read | VERITY-020 | hypothesis | Verity descriptor of the maximum size (256-byte descriptor plus a 16128-byte signature = ... | v5.4 | v5.4 .. now |
| survey read | NAMES-018 | hypothesis | Names with bytes >= 0x80 in an indexed directory hashed with the host `char` signedness, ... | <= v2.6.28 | <= v2.6.28 .. v2.6.28 |
| survey read | STATE-026 | hypothesis | ERROR_FS set in s_state with no error information recorded (kernels before v2.6.36) | <= v2.6.28 | <= v2.6.28 .. v2.6.35 |
| survey read | JOURNAL-059 | hypothesis | Journal checksum v2 as written before v3.11: the tag checksum is `cpu_to_be32(crc32c)` ... | v3.5 | v3.5 .. v3.10 |
| survey read | CRYPT-041 | hypothesis | encrypted directory with fscrypt context v1 and Speck128/256 modes (contents mode 7 XTS, ... | v4.18 | v4.18 .. v4.19 |
| survey read | FASTCOMMIT-030 | hypothesis | Past form: EXT4_FC_TAG_INODE of an inline-data inode carries only 128 bytes plus ... | v5.10 | v5.10 .. v5.15 |

Merge run 8 added no case. It added ledger records for the past forms the earlier version found without one: SUPER-072 (V-001), ORPHAN-021 and ORPHAN-010 (V-029, V-030), CRYPT-041 (V-066), IFLAGS-016 (V-073, V-074). JOURNAL-053 (the 64-bit twin of JOURNAL-052) was added to the existing record V-051, and XATTR-011 (the fuse2fs name filter) is named by V-028 (older-driver, e2fsprogs v1.45.0). TIME-021 was retired (INV INODE-053) and TIME-025 is not a past form (3.3 and section 7).

Two forms were dropped as out of scope by the cut-off rule: `i_extra_isize` 24 (kernel v2.6.23..v2.6.24, e2fsprogs v1.40..v1.40.11) and the
e2fsck `-fD` compact linear directory sorted by name (e2fsprogs 1.28..1.40.4). `0x800` as ECOMPR was dropped because it is never written.

### 4.5 Ledger by `recorded_as`

| recorded_as | Records | Meaning |
|---|---|---|
| none | 32 | No older form to rebuild: an introduction, a default that moved without changing bytes, or a doc/code difference |
| latest-with-option | 22 | The latest driver writes the older form when given an option, environment variable, mount option or fuse2fs |
| older-driver | 46 | An older release is needed to write the form |
| older-driver-both | 5 | An older release is also needed to read or replay it |
| **Total** | 105 |  |

Past form writable by the latest driver: yes 35, no 51, not applicable 19. Past form readable by the latest driver: yes 89, no 5 (V-018, V-020, V-021, V-049, V-066), not applicable 11.

### 4.6 Drivers needed (union) and the records that need each

| Driver | Records | Ledger records |
|---|---|---|
| v2.6.28 | 8 | V-031, V-033, V-034, V-035, V-043, V-044, V-045, V-046 |
| v3.8 | 2 | V-048, V-049 |
| v3.16 | 6 | V-050, V-051, V-053, V-055, V-057, V-061 |
| v5.10 | 13 | V-026, V-082, V-083, V-084, V-085, V-086, V-087, V-088, V-089, V-090, V-091, V-092, V-093 |
| v6.12 | 3 | V-097, V-101, V-103 |
| e2fsprogs v1.41.3 | 3 | V-001, V-002, V-004 |
| e2fsprogs v1.42.4 | 4 | V-006, V-010, V-011, V-013 |
| e2fsprogs v1.43.9 | 2 | V-018, V-019 |
| e2fsprogs v1.45.0 | 5 | V-020, V-021, V-022, V-024, V-028 |
| latest driver (kernel v7.3, e2fsprogs v1.47.4, fuse2fs v1.47.4) | 44 | V-000, V-003, V-007, V-008, V-009, V-012, V-014, V-015, V-016, V-017, V-025, V-027, V-036, V-037, V-038, V-039, V-041, V-042, V-054, V-056, V-063, V-064, V-065, V-067, V-068, V-069, V-070, V-071, V-072, V-075, V-076, V-077, V-078, V-079, V-080, V-081, V-094, V-095, V-096, V-098, V-099, V-100, V-102, V-104 |
| no driver (record `none`, driver null) | 10 | V-005, V-023, V-032, V-040, V-047, V-052, V-058, V-059, V-060, V-062 |

Linux v3.6 is not a checkpoint (decided: v2.6.28 writes the same form). E2fsprogs v1.47.3 is a checkpoint added in merge run 8 (4.2). Record V-004 (index 4) needs an old e2fsprogs plus kernel v7.3. The e2fsck of v1.41.3 reading a volume with v7.3 features needs an old-compatible feature set (Phase 2).

### 4.7 Options of the latest tools used (records `latest-with-option`)

| Record | At | Change | Option |
|---|---|---|---|
| V-000 | v1.41.4 | Directory rebuilt by e2fsck as an htree: leaf blocks left with slack (default 20 percent of the ... | e2fsck.conf (E2FSCK_CONFIG) [options] indexed_dir_slack_percentage = 0, then e2fsck -fD: slack is raised to min_rec_len (12 bytes for a 1-character name without hash_in_dirent), the same threshold as the `left < 12` ... |
| V-007 | v1.42.8 | mke2fs -E root_owner sets the root directory owner (v1.42.8); before, the root inode was owned by ... | mke2fs -E root_owner (no value: the uid and gid of the invoking user), or -E root_owner=<uid>:<gid> |
| V-009 | v1.42.11 | mke2fs uses lazy inode table initialisation (ITABLE_ZEROED left clear) depending on kernel support; ... | mke2fs -E lazy_itable_init=0 (ITABLE_ZEROED set) or =1 (clear) |
| V-012 | v1.42.13 | mke2fs enables large_file by default from e2fsprogs v1.42.13 (commit c6889a64, first contained in ... | mke2fs -O ^large_file |
| V-017 | v1.44.0 | metadata_csum enabled by default in the ext4 profile of mke2fs.conf from v1.44.0; large_dir ... | mke2fs -O ^metadata_csum (adds uninit_bg for the crc16 form: -O ^metadata_csum,uninit_bg); mke2fs -O ^large_dir for HTREE-024 |
| V-025 | v1.46.4 | mke2fs default inode size 256 for every non-Hurd filesystem type from v1.46.4 (small and floppy ... | mke2fs -I 128 |
| V-027 | v1.47.0 | mke2fs.conf ext4 profile gained metadata_csum_seed and orphan_file in v1.47.0 (the v1.46.3 profile ... | mke2fs -t ext4 -O ^metadata_csum_seed,^orphan_file |
| V-036 | v2.6.36-rc1 | superblock error recording (s_error_count, s_first_error_*, s_last_error_*), s_mount_opts and the ... | tune2fs -E force_fsck |
| V-037 | v2.6.36 | superblock error recording (s_error_count, s_first_error_*, s_last_error_*), s_mount_opts and the ... | tune2fs -E force_fsck |
| V-038 | v2.6.36 | superblock error recording (s_error_count, s_first_error_*, s_last_error_*), s_mount_opts and the ... | tune2fs -E force_fsck |
| V-039 | v2.6.37 | mke2fs sets lazy_itable_init by default when the kernel supports it (2.6.37 and later); before, ... | mke2fs -E lazy_itable_init=0 |
| V-041 | v3.3 | resize2fs on a mounted flex_bg filesystem: kernels before v3.3 only had the per-group ioctl, so ... | RESIZE2FS_KERNEL_VERSION=3.2.0 resize2fs <mounted device> (environment variable read by online_resize_fs) |
| V-042 | v3.5-rc1 | metadata_csum (v3.5): directory leaf tail, dx_tail and extent block tail exist only with the ... | mke2fs -t ext4 -O ^metadata_csum |
| V-054 | v4.4-rc1 | Default i_extra_isize grew from 28 to 32 when i_projid was added to struct ext4_inode (v4.4); ... | mount -o debug_want_extra_isize=28 (new inodes get i_extra_isize 28) |
| V-056 | v4.4 | 256-byte inodes written with default i_extra_isize 28 until v4.3; 32 from v4.4 (EXT4-INODE-003 ... | mount -o debug_want_extra_isize=28 (new inodes get i_extra_isize 28) |
| V-069 | v5.4 | fscrypt context version 2 (40 bytes) added in v5.4; before it only context version 1 (28 bytes, ... | ioctl FS_IOC_SET_ENCRYPTION_POLICY with struct fscrypt_policy_v1 (version FSCRYPT_POLICY_V1) on an empty directory of a filesystem made with mke2fs -O encrypt (a driver ioctl, not a format option) |
| V-070 | v5.4 | EA inode on an inode without i_atime_extra: kernels before v5.4 store a hash with bit 31 set ... | mke2fs -O ea_inode -I 128 -d <dir> (e2fsprogs v1.47.4), the source file carrying a large xattr |
| V-071 | v5.6-rc1 | s_first_error_errcode / s_last_error_errcode (EXT4_ERR_*) added in v5.6; before, both bytes were ... | fuse2fs (e2fsprogs v1.47.4): an operation that fails with an I/O error, a corruption error or a full directory records the error in the superblock without the error code bytes (`__translate_error`, misc/fuse2fs.c) |
| V-072 | v5.6 | Error code field values (EXT4_ERR_*): from v5.6 every record carries a code (mapped or ... | fuse2fs (e2fsprogs v1.47.4): an operation that fails with an I/O error, a corruption error or a full directory records the error in the superblock without the error code bytes (`__translate_error`, misc/fuse2fs.c) |
| V-079 | v5.12 | ext4_generic_delete_entry zeroes a deleted entry (merged into the previous rec_len, or the first ... | fuse2fs (e2fsprogs v1.47.4): unlink, rmdir or rename that removes a directory entry (`unlink_file_by_name` calls `ext2fs_unlink`, which adds the entry's rec_len to the previous entry, or sets only the inode field to 0 ... |
| V-080 | v5.13-rc1 | ext4_generic_delete_entry zeroes a deleted entry (merged into the previous rec_len, or the first ... | fuse2fs (e2fsprogs v1.47.4): unlink, rmdir or rename that removes a directory entry (`unlink_file_by_name` calls `ext2fs_unlink`, which adds the entry's rec_len to the previous entry, or sets only the inode field to 0 ... |
| V-081 | v5.13 | ext4_generic_delete_entry zeroes a deleted entry (merged into the previous rec_len, or the first ... | fuse2fs (e2fsprogs v1.47.4): unlink, rmdir or rename that removes a directory entry (`unlink_file_by_name` calls `ext2fs_unlink`, which adds the entry's rec_len to the previous entry, or sets only the inode field to 0 ... |

An environment variable of the latest tool counts as an option (rule, section 7): `RESIZE2FS_KERNEL_VERSION=3.2.0` (V-041) and `E2FSCK_CONFIG` with
`indexed_dir_slack_percentage = 0` (V-000).

### 4.8 Build-time notes for Phase 2

- **Quota:** e2fsprogs v1.42.4 must be built with `--enable-quota` (V-006, QUOTA-001 and QUOTA-019); hidden quota inodes 3 and 4 from tune2fs v1.42.5.
- **Signed-char hash:** the signed variant of the xattr entry hash (V-087, XATTR-010, XATTR-035) needs a signed-char host (x86); the kernel is v5.10. The directory hash form of kernel v2.6.28 follows the host `char` the same way.
- **fuse2fs as a writer:** fuse2fs (v1.47.4) writes the old delete-entry form (DIR-023, DIR-024; V-079..V-081) and the error record without an error code (STATE-025, STATE-030; V-071, V-072). It writes the error record only when an I/O error, a libext2fs corruption code or `EXT2_ET_DIR_NO_SPACE` occurs. `debugfs rm` is not a writer.
- **Migrations on first mount or first write** (`migration` field): none 64, explicit 12, on-mount 14, on-first-write 15. On-mount: V-009, V-024, V-039, V-043, V-049, V-050, V-051, V-061, V-083, V-084, V-088, V-091, V-093, V-101. The pre-mount image must be kept for these, and for the on-first-write records the image before the first write. Explicit migrations (e2fsck, tune2fs, resize2fs) need the pre-repair image kept.
- **Orphan file above 8 MiB** (ORPHAN-021, ORPHAN-011; V-029, V-030) needs e2fsprogs v1.47.3, which has no size cap. Up to 8 MiB the latest driver reproduces the old sizes with `mke2fs -O orphan_file -E orphan_file_size=<blocks>`. v1.47.3 is a build item for Phase 2.
- **V-070** (EA inode hash with bit 31 set, EAINODE-013/-021) needs a seeded crc32c with bit 31 set and a host that keeps the xattr.
- **Not traced:** stable back-ports and e2fsprogs point releases between checkpoints.

## 5. Invariants

### 5.1 By area and class

| Area | Strict | Lenient | Total |
|---|---|---|---|
| CRYPT | 19 | 1 | 20 |
| DIR | 27 | 12 | 39 |
| EXTENTS | 21 | 8 | 29 |
| FASTCOMMIT | 6 | 2 | 8 |
| GROUPS | 8 | 28 | 36 |
| HTREE | 9 | 15 | 24 |
| INLINE | 5 | 7 | 12 |
| INODE | 19 | 24 | 43 |
| JOURNAL | 30 | 13 | 43 |
| ORPHAN | 5 | 15 | 20 |
| QUOTA | 8 | 7 | 15 |
| SUPER | 25 | 29 | 54 |
| VERITY | 18 | 0 | 18 |
| XATTR | 29 | 6 | 35 |
| **Total** | **229** | **167** | **396** |

Strict means a reader must reject the volume or the object; lenient means a reader may tolerate it and report it. The class comes from what
the reference does (table in `corpus-invariants`), not from opinion. All 396 records have a class with evidence, a `break` and `expected`
for both modes, and none names a retired case in `applies_to_cases`.

### 5.2 How the lists map

| List | Items | Mapped to invariants | Set aside with reason |
|---|---|---|---|
| problem-codes | 415 | 277 | 138 |
| kernel-checks | 568 | 271 | 297 |
| kernel-validators | 17 | 13 | 4 |
| checksums | 17 | 17 | 0 |
| tests | 406 | 167 | 239 |
| **Total** | 1423 | 745 | 678 |

### 5.3 Items set aside and why (a person reviews these)

The reason for every item is in `catalog/ext4/invariants/map.tsv` (`set-aside:` rows). Grouped by list and reason (largest first, reasons shortened):

| List | Items | Reason | Examples |
|---|---|---|---|
| kernel-checks | 65 | write-path assertion on the in-memory path while the tree is modified (insert, split, merge, remove, shift, convert); the on-disk conditions behind ... | fs/ext4/extents.c:ext4_ext_insert_index:987, fs/ext4/extents.c:ext4_ext_insert_index:990 |
| tests | 30 | e2undo undo-file format and tool behaviour (undo header and block checksums are not filesystem structures) | tests/u_bounce_io, tests/u_compound_bad_rollback |
| tests | 23 | mke2fs output of a valid filesystem; no violated rule | tests/m_64bit_flexbg, tests/m_assume_storage_prezeroed |
| kernel-checks | 21 | I/O, journal or resource failure on a write or update path, not a format rule | fs/ext4/xattr.c:ext4_xattr_inode_update_ref:1079, fs/ext4/xattr.c:ext4_xattr_inode_inc_ref_all:1117 |
| tests | 20 | tune2fs behaviour (feature toggling or UUID change) with a valid result; no violated rule | tests/t_change_uuid, tests/t_change_uuid_mcsum |
| kernel-checks | 14 | validates the caller-supplied new group of an online resize request, not stored structures | fs/ext4/resize.c:verify_group_input:136, fs/ext4/resize.c:verify_group_input:156 |
| kernel-checks | 13 | error-reporting plumbing (translates or propagates an error code or aborts the journal); no format rule | fs/ext4/super.c:-:621, fs/ext4/super.c:-:622 |
| tests | 13 | resize2fs behaviour on a valid (or group-level damaged) filesystem; no single superblock rule | tests/r_1024_small_bg, tests/r_32to64bit_expand_full |
| kernel-checks | 10 | in-memory transaction handling bug guard, not an on-disk format rule | fs/jbd2/transaction.c:do_get_write_access:1044, fs/jbd2/transaction.c:do_get_write_access:1082 |
| kernel-checks | 8 | validation of the resize request | fs/ext4/resize.c:ext4_group_extend:1861, fs/ext4/resize.c:ext4_group_extend:1869 |
| tests | 8 | resize2fs test: the result is checked with e2fsck on a valid image; no rule is broken on input | tests/r_32to64bit, tests/r_32to64bit_move_itable |
| kernel-checks | 7 | runtime state of the running journal, not an on-disk format rule (checkpoint state in memory) | fs/jbd2/checkpoint.c:__jbd2_log_wait_for_space:116, fs/jbd2/checkpoint.c:jbd2_log_do_checkpoint:276 |
| kernel-checks | 7 | kernel site reports an I/O or write error, not a format rule (abort while committing) | fs/jbd2/commit.c:jbd2_journal_commit_transaction:574, fs/jbd2/commit.c:jbd2_journal_commit_transaction:640 |
| tests | 7 | test exercises processing of a valid orphan list or orphan file (or a resize); it breaks none of the rules | tests/f_bigalloc_orphan_list, tests/f_clear_orphan_file |
| problem-codes | 6 | repair failure | PR_3_CANT_RECONNECT, PR_3_ERR_LPF_NEW_DIR_BLOCK |
| kernel-checks | 6 | kernel site reports an I/O or write error, not a format rule | fs/ext4/ext4_jbd2.c:ext4_check_bdev_write_error:234, fs/ext4/ext4_jbd2.c:__ext4_forget:329 |
| kernel-checks | 6 | consequence: the group info of the group is missing in memory | fs/ext4/ialloc.c:__ext4_new_inode:1198, fs/ext4/mballoc.c:ext4_mb_init_cache:1480 |
| problem-codes | 5 | pass header | PR_1B_PASS_HEADER, PR_1C_PASS_HEADER |
| kernel-checks | 5 | write-path allocation check for atomic writes | fs/ext4/inode.c:ext4_map_blocks_atomic_write_slow:3554, fs/ext4/inode.c:ext4_map_blocks_atomic_write_slow:3555 |
| problem-codes | 4 | checker action error (allocation, read or write failure while relocating a table); not a rule about the on-disk format | PR_1_RELOC_BLOCK_ALLOCATE, PR_1_RELOC_MEMORY_ALLOCATE |
| problem-codes | 4 | checker memory allocation failure (PR_FATAL); not a rule about the on-disk format | PR_1_ALLOCATE_IBITMAP_ERROR, PR_1_ALLOCATE_BBITMAP_ERROR |
| kernel-checks | 4 | consequence: ext4_get_group_desc returned NULL for a group number past the group count | fs/ext4/balloc.c:ext4_read_block_bitmap_nowait:482, fs/ext4/balloc.c:ext4_wait_block_bitmap:583 |

343 distinct reasons in all; the table shows the 22 largest. The `tests` list is the e2fsprogs `tests/` directory (406 tests): 167 are examples of an invariant (`examples`), 239 set aside because they test a valid image, tool behaviour (resize2fs, tune2fs, e2undo, mke2fs output) or journal replay.

### 5.4 Classes not settled

Settled by the orchestrator's readings (section 6) but flagged for a person, from `merge.log.md` section 7 and the settle logs S2, S3, S5, S6, S7 and S8:

- **INV CRYPT-003 .. -013:** the kernel refuses key setup and file open with -EINVAL for an unsupported policy but tolerates lookup, readdir and unlink. Recorded strict by the open path. INV CRYPT-003 reads "can list and delete" next to class strict.
- **INV SUPER-010:** strict for first_data_block 0 at 1 KiB blocks (kernel refuses); the other direction (first_data_block 1 on larger blocks) is lenient (only e2fsck aborts). One record, not split.
- **INV GROUPS-030:** strict for the field bound (`s_reserved_gdt_blocks` above blocksize / 4); the sum-over-group form is lenient. Not split.
- **INV EXTENTS-028 and INV INLINE-008:** the kernel action is `warn-continue`, not `remount-ro` (merge run 8 corrected the check lines). Both stay strict, on different grounds: EXTENTS-028 through the "structure that contains itself" row (the kernel sees it on truncate only); INLINE-008 through "only the checker notices and its fix discards data" (e2fsck salvage makes the previous entry absorb the damaged one).
- **INV SUPER-022:** changed from strict to lenient in merge run 8. The kernel forces a read-only mount (`ext4_setup_super` returns -EROFS); under the reading "refuse-rw-only is tolerated" the rule is lenient. A judgement call (section 6).
- **INV INODE-053 (new in merge run 8):** lenient. A stored `i_extra_isize` 0 with non-zero bytes at offset 0x84 and above: the kernel substitutes 32 and decodes them, libext2fs ignores them, e2fsck allows 0. It carries the retired case TIME-021.
- **INV XATTR-013:** strict, but `attributes.rst` allows entries to share a value; narrow to partial overlap?
- **INV HTREE-024:** lenient (kernel tolerates an invalid name in a strict casefold directory, e2fsck rewrites the bytes and that discards data).
- **INV ORPHAN-020:** lenient (kernel processes the entries; the e2fsck fix discards them).
- **INV SUPER-050:** the kernel waits and carries on, libext2fs and e2fsck refuse; class taken from the kernel (lenient).
- **INV INODE-050 .. -052, SUPER-050 .. -055, EXTENTS-031:** ten rules added from the writer step, all lenient by the table or the report-only reading.
- **INV HTREE-004, INV INODE-041 (with the folded HTREE-002):** strict only under `metadata_csum`; the `break` for HTREE-002 and HTREE-004 needs a `metadata_csum` image.
- **INV VERITY-018:** depends on `CONFIG_FS_VERITY_BUILTIN_SIGNATURES` and the keyring. **INV CRYPT-009, -013** depend on the page size and on the casefold flag. **VERITY-014** applies only when the tree block size differs from `PAGE_SIZE`.
- **INV QUOTA-005, INV JOURNAL-030:** strict through the "only the checker notices and the fix discards data" row, for an inode the kernel never reads.

### 5.5 `compare_check.py` and the cited sites

- One disagreement: **INV INLINE-007**, class lenient, table says strict. The kernel has no size check; the stop comes from `__ext4_check_dir_entry`, which logs and returns 0; e2fsck pads or cuts and removes no entry. Decided lenient in settle S2.
- Four invariants whose cited kernel site does not make the check, all with the site corrected in the record: INV GROUPS-030 (real site `ext4_check_geometry`), INV INLINE-002 (read path is `__ext4_iget`, the cited sites are write-only), INV INLINE-007 (above), INV ORPHAN-006 (a loop; neither kernel nor e2fsck detects it, the walk ends by side effects).
- `kernel_action` wording: no check line says `remount-ro` where the code does not remount (INLINE-008, EXTENTS-028 and DIR-025 now say `warn-continue`; SUPER-022 `refuse-rw-only`).
- The two e2fsprogs tests whose expected exit status the JOURNAL worker could not match to a rule are `j_corrupt_revoke_csum` and `j_corrupt_descr_tid` (both expect exit 0); they are in the set-aside list.

## 6. Class readings for you to confirm

These are the readings the orchestrator applied across all areas. They are conventions, not facts in the source; each changes classes if you read it the other way.

| Reading | Rule applied | Records affected |
|---|---|---|
| Write-path-only kernel check | A kernel check that fires only on a write, allocate, free or lazy-init path does not make a rule strict; the class follows what e2fsck does. | INV GROUPS-006, -007 .. -010, -017, -019, -013, -014, -020, -022, -024, -025, INV INLINE-011, INV DIR-027, INV HTREE-018 (write path only: strict only through the dx checksum) |
| Refuse-rw-only is tolerated | A kernel refusal that applies only to read-write mounts (a read-only mount goes on) counts as tolerated, because a corpus reader is read-only; the class follows e2fsck. | INV SUPER-025, -027, -028, -039, -040, -041, INV GROUPS-006, INV QUOTA-001, -002, -004, -006, -007; NEW in merge run 8: INV SUPER-022 (strict to lenient: `ext4_setup_super` returns -EROFS and `__ext4_fill_super` goes on read-only; expected strict error, lenient tolerate) |
| E2fsck report-only plus a tolerant kernel is lenient | When e2fsck only reports or aborts with no fix and the kernel does not refuse, the rule is lenient. | INV SUPER-013, -026, INV ORPHAN-001, -002, -007, -018, -019, INV FASTCOMMIT-005 |
| Remount-ro is strict | A kernel error that remounts read-only (or refuses the mount) on read is strict. Mount refusal is strict. | most INV SUPER, INV JOURNAL-017, INV INODE-041 |
| `ext4_error()` without an error return is warn-continue | With the mke2fs default `errors=continue` the kernel logs and carries on, so the class follows e2fsck. The EXTENTS and INLINE readers had first recorded `remount-ro`; the settle step made it uniform and merge run 8 corrected the last two check lines. The class would flip to strict under `errors=remount-ro` or `panic`. | INV ORPHAN-001 .. -005, -007; INV INLINE-007, -009; INV DIR-025 (lenient); NEW in merge run 8: INV INLINE-008 and INV EXTENTS-028 (check lines corrected from `remount-ro` to `warn-continue`: `ext4_error_inode` calls `ext4_handle_error` with force_ro false, and the default `s_errors` is continue; both stay strict by other rows, see below) |
| Loops are strict, always | A loop, a structure that contains itself or an unbounded size is strict. This is why INV EXTENTS-028 stays strict although its kernel action is warn-continue. | INV DIR-032, INV ORPHAN-006, INV EXTENTS-028 |
| Feature-conditional check is strict, with the condition in the rule | A kernel refusal that applies only under a feature is strict; the feature is written into the rule and the `break`. | INV HTREE-004, INV INODE-041, INV VERITY-018, INV CRYPT-009, INV JOURNAL-017 |
| VFS checks count as the kernel | A rejection in the VFS (`fs/readdir.c` `verify_dirent_name` -> -EIO, `d_splice_alias` -> -ELOOP) counts as a kernel error return. | INV DIR-013, -014, -032 |
| CRYPT policy -EINVAL on open is strict | The kernel returns -EINVAL for an unsupported policy on open and symlink read, and tolerates lookup, readdir and unlink as "no key". Recorded strict by the open path. | INV CRYPT-003 .. -013 |
| Losing orphan entries is not data loss | An e2fsck fix that drops orphan-list or orphan-file entries or recreates the orphan file counts as "no data loss", so the rule is lenient. | INV ORPHAN-008, -013, -014, -015, -020 |
| Quota rewrite that loses limits discards data | An e2fsck rewrite of the quota file that drops limits or grace times discards data, so the rule is strict. | INV QUOTA-008 .. -012, -015 |
| htree `ERR_BAD_DX_DIR` fallback is tolerated | On a filesystem without `metadata_csum` an invalid dx structure makes the kernel fall back to a linear read; that is tolerated. | INV HTREE-004, INV HTREE-018 |
| SUPER-050 class taken from the kernel | The kernel waits and compares on a read-write mount; libext2fs and e2fsck refuse. Lenient, from the kernel. | INV SUPER-050 |
| Only the checker notices and the fix discards data is strict | The skill table row 4. Applied to inodes the kernel never reads (reserved quota inode, inode 8 with an external journal) and to xattr entries with name index 0. | INV QUOTA-005, INV JOURNAL-030, INV XATTR-006, INV INLINE-002, INV GROUPS-034; INV INLINE-008 (warn-continue in the kernel, but e2fsck `salvage_directory` has the previous entry absorb the damaged one, so the fix discards data: strict) |
| ACL -EINVAL counts as an error return | The ACL checks return -EINVAL on read; counted as an error return, strict. | INV XATTR-031 .. -034 |
| e2fsck test images are examples | Each e2fsprogs `tests/` image is cited as an example of the invariant it breaks; a test of a valid image is set aside. | 167 mapped tests (section 5.2) |

Flips if you decide otherwise: the `errors=remount-ro` reading would turn the ORPHAN `warn-continue` rules and INV INLINE-009 and DIR-025 to strict (INV INLINE-008 and EXTENTS-028 are strict already); reading refuse-rw-only as an error would put INV SUPER-022 back to strict and also change the other records of that row; a
"stale unreferenced inode is no data" reading would make INV QUOTA-005 and INV JOURNAL-030 lenient; counting the checker's discarding
of orphan entries as data loss would make INV ORPHAN-008, -013 .. -015 and -020 strict.

## 7. Rules and decisions taken during Phase 1

**Writer and `since` rules**

- **Writer rule.** A case records forms that a pinned writer produces automatically. Manual `debugfs` field pokes (`set_super_value`, `feature`, `set_inode_field`) are not writers. Defined-but-never-written bits and fields were retired (16 cases: see Appendix C).
- **Automatic writers include fuse2fs.** `fuse2fs` (e2fsprogs v1.47.4) counts as a writer (old delete-entry form, error record without error code). The ext3 driver counts as a writer for volumes the ext4 driver reads, up to its removal in v4.3-rc1 (INODE-039, LINKS-009, LINKS-010). The earlier version also named TIME-021 and TIME-025 here; the source shows that ext3 never writes the non-zero bytes at 0x84 (it stores `i_extra_isize` 4, or 0 only for the first non-reserved inode, and zero-fills new inodes), so neither is a form the ext3 driver wrote (see below). A copying tool (`mke2fs -d`) is not a writer of a form whose input cannot exist on the source system (XATTR-030 stays v7.1).
- **An environment variable of the latest tool counts as an option** (`RESIZE2FS_KERNEL_VERSION`, `E2FSCK_CONFIG`).
- **Since rule.** `since` is the earliest release, kernel or tool, that writes the form, found from the first commit and `git describe --contains`; a form older than the cut-off is `<= v2.6.28`. A reader behaviour alone is not a `since` (GROUPS-012 moved to e2fsprogs v1.43, the first automatic writer after resize2fs). In merge run 8 the rule was applied strictly to the eight cases where `since` named the kernel feature release but only a later tool release writes the form. Result (current `since`, `written_by.from`):

| Case | since (now) | written_by.from | written_by.to |
|---|---|---|---|
| CSUM-018 | e2fsprogs v1.43 | e2fsprogs v1.43 | now |
| CSUM-019 | e2fsprogs v1.43 | e2fsprogs v1.43 | now |
| PROJECT-002 | e2fsprogs v1.43 | e2fsprogs v1.43 | now |
| PROJECT-003 | e2fsprogs v1.43 | e2fsprogs v1.43 | now |
| PROJECT-009 | e2fsprogs v1.43.5 | e2fsprogs v1.43.5 | now |
| FASTCOMMIT-001 | e2fsprogs v1.46.0 | e2fsprogs v1.46.0 | now |
| INLINE-018 | e2fsprogs v1.43 | e2fsprogs v1.43 | now |
| BLOCKMAP-022 | e2fsprogs v1.42 | e2fsprogs v1.42 | now |

The remaining 19 live cases with a `since` that differs from `written_by.from` were read one by one and left (section 9, item 14).

- **Eleven `since` / `written_by` fixes from the audit (merge run 8).** The audit found these where `since` was earlier than every writer the source shows, or `from` named an impossible writer. Current values:

| Case | since (now) | written_by.from | written_by.to |
|---|---|---|---|
| EXTENTS-034 | <= v2.6.28 | <= v2.6.28 | now |
| JOURNAL-058 | e2fsprogs v1.42 | e2fsprogs v1.42 | v3.4 |
| OWNER-005 | e2fsprogs v1.42.8 | e2fsprogs v1.42.8 | now |
| INODE-011 | v4.11 | v4.11 | now |
| TIME-017 | v4.11 | v4.11 | now |
| TIME-018 | v4.11 | v4.11 | now |
| TIME-019 | v4.11 | v4.11 | now |
| TIME-030 | v4.11 | v4.11 | now |
| SUPER-018 | v6.18 | v6.18 | now |
| SUPER-042 | v6.18 | v6.18 | now |
| XATTR-011 | e2fsprogs v1.43 | e2fsprogs v1.43 | e2fsprogs v1.47.2 |

- **Supersedes direction.** The newer form `supersedes` the older; the older form carries `superseded_by` and `written_by.to`. This was reversed in a late commit ("supersedes points from newer to older form"); all 43 current links were checked reciprocal by `check_refs.py`.
- **Cut-off scope rule.** A past form whose every writer ended before the cut-off (kernel < v2.6.28 and e2fsprogs < v1.41.3) is out of scope and dropped or retired: SUPER-021, DIR-022, DIR-025, HTREE-033, SPECIALINO-020, -022, -025 (retired) and two never-merged forms (`i_extra_isize` 24, e2fsck `-fD` sorted linear directory). Forms the ext3 driver wrote after v2.6.28 stay.
- **A clamp.** A `since` below the cut-off becomes `<= v2.6.28` (113 clamp operations, 35 `since` changed).
- **Never-written retirement.** A case for a bit or field that no tool writes is retired as "defined, never written" and its anchor item set to not-relevant (ECOMPR 0x800, `lazy_bg`, `snapshot_bitmap`, `replica`, s_snapshot_* fields, `s_lpf_ino`).
- **Merge-7 folding.** The journal checksum v2 to v3 migration on a read-write mount (decide 40-001) was folded into JOURNAL-034, and the epoch-3 clearing by e2fsck (decide 40-003) into TIME-013; the ledger keeps the migration in `migration`. Accepted by the orchestrator; to restore them remove their `drop_new` entries and `extra_ops` in `merge-decisions.json`. A migrated-volume case is kept only where old and new form coexist in one structure (NAMES-019, XATTR-035, CASEFOLD-032, STATE-030, INODE-040) or has no existing case (STATE-029).
- **Writer retirements.** 42 retirements by the writer step; an independent verify agreed on 37 and un-retired BLOCKMAP-022, JOURNAL-040, OWNER-005, SUPER-004 (feature-flag half) and INODE-011 (non-multiple-of-4 half). 30 of the 42 moved to invariants (21 already covered, 9 new leads), 12 were never-written.
- **Past form with no successor.** CRYPT-041 (Speck) is kept unlinked (removed form). Merge run 8 gave it a ledger record, V-066 (older-driver-both, kernel v4.19). e2fsck and debugfs of v1.47.4 neither refuse nor print modes 7 and 8: e2fsck accepts any modes in a 28-byte v1 context and compares policies byte by byte, `e2p_encmode2string` names modes 0 to 3 only, and `debugfs ls` prints `<encrypted (len)>`. CRYPT-004 `applies_to_cases` now includes CRYPT-041.
- **TIME-021 retired, TIME-025 not a past form (merge run 8).** TIME-021 (non-zero bytes at 0x84 with `i_extra_isize` 0) has no automatic writer after the source reading above, so it was retired as "no automatic writer" and the form moved to the new lenient invariant INV INODE-053. TIME-025 (crtime 0 after the kernel expands a small `i_extra_isize`) is still written by the v7.3 kernel, so its `written_by` is open-ended and it is no past form.
- **Orphan symlink, zero-fill, extents:** EXTENTS-027..029 `since` v3.9 (the v3.7 tunable bug gave 0 blocks, fixed 4f42f80a8f08), 030 is the 7-block form to v3.6 (a v3.6 checkpoint was not needed).
- **Doc and code conflicts** are recorded in notes, and the code is followed. Listed: `directory.rst` indirect_levels versus `dx_probe` (HTREE); unsigned hash versions 3..5 not valid in a root; `inodes.rst` EA-inode refcount in `i_ctime` versus `i_version` in code (EAINODE-003); `super.rst` lacks COMPAT 0x800 and encrypt mode 4 (CRYPT-001); `journal.rst` versus jbd2 on `s_start == 0` (STATE-001); `TIME-015` docs say e2fsck fixes the 1,1 epoch until 2310, the code cut-off is 2242; FEATURES-015/-016 doc says "not in e2fsprogs" but e2fsprogs defines them; `SUPER-059` doc says COMPAT_64BIT; `attributes.rst` allows shared values (INV XATTR-013); `INLINE-005` doc capacity versus code; `CSUM-004` man page "3.18" versus code v3.5; RelNote v1.45.7 "v5.5" versus kernel v5.13 for casefold plus encrypt (v5.13 kept).
- **Tool-specific forms** kept as cases or notes: TIME-026 (e2fsprogs 28-bit seconds mask), debugfs `mknod` applies the device encoding to FIFOs, fuse2fs `op_mknod` stores a raw `dev_t` in `i_block[1]` for large devices, e2fsck writes `EXT4_FC_REPLAY` (STATE-028).
- **Tooling fixes.** Extractors gained `--at-tag`; `apply_patches.py` reads the version and ledger patches; the new-ID regular expression was widened; `change_points.py` range derivation was fixed for e2fsprogs past forms whose `since` is later than the cut-off, and in merge run 8 it learned to count `old-only` rows, rows at a pinned release and past forms with `written_by.to`, which took the change points from 99 to 105 and added the e2fsprogs v1.47.3 checkpoint. `check_ledger.py` now fails when a live past-form case has no ledger record. `assemble_ledger.py` carries the old record text over to the new indexes by key (repo, version, kind, older form), so the `V-NNN` numbers of the earlier version of this report moved. `invariants/merge.py --apply` must not be rerun (it drops settle edits); changes go through `apply_settle.py`.
- **Sources.** `fs/readdir.c` was added to the kernel `paths`; `fs/inode.c` and `kernel/user.c` were not (OWNER-005, OWNER-011 rest on them).

## 8. Questions for you

Every item below is a choice for you. The third column is the current status of each id named, checked against the files (`cases` status or invariant class; an id that exists as both a case and an invariant shows both).

| # | Question | Ids and their current status |
|---|---|---|
| 1 | Retired as out of scope (the "neither hash bit set" state was written only by e2fsprogs before 1.40), but kernel v7.3 `ext4_hash_info_init` still reads it and NAMES-018/-019 refer to it. Keep retired, or restore a read-side case? | SUPER-021: retired / INV strict; NAMES-018: hypothesis |
| 2 | Lustre-style EA inode (parent back-pointer in `i_mtime`/`i_generation`): retired "no automatic writer" (invariants INV XATTR-036 strict, INV XATTR-016 carry it). An earlier round kept it with `since` v4.14 (v4.13 if `since` is the first release that reads it). Keep retired, or treat an out-of-tree writer as a writer? | EAINODE-009: retired; INV XATTR-036: invariant, strict; INV XATTR-016: invariant, strict |
| 3 | Hurd osd2 layout retired: no pinned tool writes it (`mke2fs -o hurd` writes zero), only the Hurd ext2fs server does. Should an OS driver outside the pinned trees count as a writer (restore)? INV INODE-031 and SUPER-010 remain. | INODE-031: retired / INV lenient; INV INODE-031: invariant, lenient; SUPER-010: hypothesis / INV strict |
| 4 | MMP `since`: kernel v3.0 (MMP-002, MMP-004) against e2fsprogs v1.42 (MMP-001, -003, -006, -007, -008). One convention? | MMP-001: hypothesis; MMP-002: hypothesis; MMP-004: hypothesis |
| 5 | ORPHAN-008, -009, -012, -013 `since` moved to e2fsprogs v1.47.0 (first writer under the literal rule) while ORPHAN-014 .. -018 stay v5.15. Use v5.15 (first release that defines the format) for all? | ORPHAN-008: hypothesis / INV lenient; ORPHAN-014: hypothesis / INV lenient |
| 6 | `since` v4.13 (the zeroed `i_block` form starts there) against `<= v2.6.28` (any orphan symlink). The past form is ORPHAN-022. | ORPHAN-005: hypothesis / INV lenient; ORPHAN-022: hypothesis |
| 7 | CRYPT-004 (v2 context) supersedes CRYPT-005 (v1 context) although v7.3 still writes v1 contexts (005 has `written_by.to` null). Keep the link or make it `interacts_with`? | CRYPT-004: hypothesis / INV strict; CRYPT-005: hypothesis / INV strict |
| 8 | You settled the `since` rule as "earliest release that writes the form" and merge run 8 applied it to eight cases (section 7). 19 live cases still have a `since` that differs from `written_by.from` and were left as convention-only (kernel feature release as `since`, first tool that creates the volume as `from`): CSUM-004, -005, -007 .. -010, -020, -023, CASEFOLD-004, -006, EAINODE-014, EXTENTS-005, PROJECT-001, XATTR-014, TIME-016, SPECIALINO-018, SUPER-004, INLINE-031, -035 (section 9, item 14). Apply the rule to these too? | CSUM-004: hypothesis; CASEFOLD-004: hypothesis; EAINODE-014: hypothesis; EXTENTS-005: hypothesis / INV strict; PROJECT-001: hypothesis; XATTR-014: hypothesis / INV strict |
| 9 | Zero-fill thresholds as two forms: EXTENTS-027/-028/-029 `since` v3.9 (32 KiB tunable), EXTENTS-030 the 7-block past form (`<= v2.6.28` to v3.6). If a threshold is not a form, fold 030 into 027 with `<= v2.6.28`. | EXTENTS-027: hypothesis / INV strict; EXTENTS-030: hypothesis / INV lenient |
| 10 | Hole punch on a block-mapped file, `since` v3.9: the on-disk forms are the same as BLOCKMAP-009/-012/-013 (`<= v2.6.28`). Retire as a duplicate? | BLOCKMAP-017: hypothesis; BLOCKMAP-009: hypothesis |
| 11 | e2fsprogs stores seconds truncated to 28 bits (v1.47.1, Coverity cleanup ec1c87f8): a tool bug. Keep as a case; report upstream is outside the corpus. | TIME-026: hypothesis |
| 12 | Two write ranges in one case (explicit request before 1.40.9; automatic meta_bg with resize_inode from 1.43 to 1.44.2); `written_by` holds one range. Split into two cases? | RESIZE-006: hypothesis |
| 13 | Past form "truncate beyond the inline capacity leaves INLINE_DATA_FL set" (kernel v3.8..v6.19; the fix commit calls it inconsistent): feature case or invariant? | INLINE-038: hypothesis |
| 14 | OWNER-005 and OWNER-011 rest on `kernel/user.c` and `fs/inode.c`, outside the pinned `paths`. Add them to `sources.json` and cite, or leave as notes? | OWNER-005: hypothesis; OWNER-011: hypothesis |
| 15 | FASTCOMMIT-009 `since` moved v5.10 to v6.2 (the PAD form; v5.10 stays in FASTCOMMIT-027), and JOURNAL-011 `since` moved v3.5 to e2fsprogs v1.43 (the kernel only verifies it, since v3.18). Keep? | FASTCOMMIT-009: hypothesis; FASTCOMMIT-027: hypothesis; JOURNAL-011: hypothesis / INV strict |
| 16 | FASTCOMMIT-018 lost its `requires` entry `-I >= 256`; variants now list 128 and 256. Keep? | FASTCOMMIT-018: hypothesis |
| 17 | Class lenient: the kernel processes orphan entries when `orphan_present` is clear, but the e2fsck fix discards them. (Case ORPHAN-020 is retired as a failure case.) | INV ORPHAN-020: invariant, lenient; ORPHAN-020: retired / INV lenient |
| 18 | Lenient (kernel tolerates an invalid name in a strict casefold directory) or strict (e2fsck rewrites the bytes, discarding data)? | INV HTREE-024: invariant, lenient |
| 19 | Class strict by the open path, but the rule text says "can list and delete". Lenient for 003 only, and then for -004 .. -013? | INV CRYPT-003: invariant, strict |
| 20 | Is there a feature case for the `fs/readdir.c` name check (`verify_dirent_name`, -EIO for `/` or length 0)? Today only INV DIR-013 and INV DIR-014 carry it; the DIR-013 case is retired as a failure case and `fs/readdir.c` is in the pinned paths but set aside in `sources-skipped.tsv`. | DIR-013: retired / INV strict; INV DIR-013: invariant, strict; INV DIR-014: invariant, strict |
| 21 | Split or narrow? Strict rejects a form the documentation allows (exact value share). Same question for INV SUPER-010 (direction), INV GROUPS-030 (field bound against sum) and INV EXTENTS-028 (loop row). | INV XATTR-013: invariant, strict; INV SUPER-010: invariant, strict; INV GROUPS-030: invariant, strict; INV EXTENTS-028: invariant, strict |
| 22 | QUOTA-004, -005 `written_by.from` moved from e2fsprogs v1.42 to kernel v2.6.33, QUOTA-006 .. -008 and -011 to `<= v2.6.28`; the e2fsprogs v1.42 hidden-inode writer is no longer recorded. QUOTA-004 has no version-0 container past form (accepted from e2fsprogs v1.46.5). Check against the hidden-inode forms. | QUOTA-004: hypothesis / INV lenient; QUOTA-006: hypothesis / INV lenient |
| 23 | INV INODE-015, INV INODE-030 now name INODE-001 and INV GROUPS-026, -027, -029 name GROUPS-008/-009 as the live case, after the named cases were retired. The choice is a judgement (the plain layout case). | INV INODE-015: invariant, lenient; INV INODE-030: invariant, lenient; INODE-001: hypothesis; INV GROUPS-026: invariant, lenient; GROUPS-008: hypothesis / INV lenient |
| 24 | LINKS-010 (31998 subdirectories, ext3 `EXT3_LINK_MAX`): fs/ext3 `ext3_mkdir` applies the limit to indexed directories too; the case does not say whether the dx form is separate. | LINKS-010: hypothesis |
| 25 | `make_kuid(0xFFFFFFFF)` is unresolved: `kernel/user_namespace.c` is not in the cache, so the rule states only the `uid_valid` fact. | INV INODE-051: invariant, lenient |
| 26 | GROUPS-012 `since` moved to e2fsprogs v1.43 (resize2fs `-s` leaves `s_desc_size` 32 after clearing 64bit) under the rule that debugfs pokes are not writers; the reader rule is older (`<= v2.6.28`). | GROUPS-012: hypothesis / INV lenient |
| 27 | CRYPT-001 is the mke2fs/tune2fs form (e2fsprogs v1.43); the kernel test-mount form (bit set, `s_encrypt_algos` 0, v4.1..v5.18) is CRYPT-042. Confirm the split. | CRYPT-001: hypothesis / INV strict; CRYPT-042: hypothesis |
| 28 | `since` v7.1: `mke2fs -d` copies xattrs of a socket without a type test, so a tool could write `user.*` on a socket earlier if its source had one. Keep v7.1? | XATTR-030: hypothesis / INV lenient |
| 29 | The 16 "defined, never written" retirements (FEATURES-006, -008, -009, -012, -013, -015, -016, IFLAGS-014, -015, -019, INODE-031, -032, SUPER-008, -076, -082, -083) and the 30 "no automatic writer / failure case" moves to invariants (TIME-021 joined them in merge run 8, with INV INODE-053): review the list; each can be restored by clearing the retire. | FEATURES-006: retired; IFLAGS-014: retired; INODE-031: retired / INV lenient; SUPER-008: retired / INV strict; TIME-021: retired; INV INODE-053: invariant, lenient |
| 30 | STATE-013 and INV SUPER-051: `EXT4_FC_REPLAY` (0x20) in `s_state` is written by e2fsck only; STATE-028 is the case, STATE-013 is retired. Also split candidates from the clamp audit still open: FEATURES-007, SUPER-030, SUPER-076. | STATE-013: retired; INV SUPER-051: invariant, lenient; STATE-028: hypothesis; FEATURES-007: retired; SUPER-030: hypothesis / INV lenient; SUPER-076: retired |
| 31 | Class changed from strict to lenient in merge run 8 (`ext4_setup_super` returns -EROFS, the mount goes on read-only; "refuse-rw-only is tolerated", section 6). Confirm, or keep strict? | INV SUPER-022: invariant, lenient |
| 32 | Kernel action corrected to warn-continue for INV INLINE-008 and INV EXTENTS-028; both stay strict, on the "checker fix discards data" row and the "loops are strict" row. Confirm? | INV INLINE-008: invariant, strict; INV EXTENTS-028: invariant, strict |

## 9. Open items for Phase 2

**Phase 2: proving and building**

1. Prove 760 cases (`lint-catalog.py --proved` reports 760). Every case still needs `trigger`, `proof` and `producible_by`.
2. Build with the options of 4.7 (22 records) and the older drivers of 4.6 (kernels v2.6.28, v3.8, v3.16, v4.19, v5.10, v6.12; e2fsprogs v1.41.3, v1.42.4, v1.43.9, v1.45.0, v1.47.3). The old toolchains must build on this host; none was built in Phase 1.
3. A host with signed `char` (x86) for the signed xattr hash (V-087) and for kernel v2.6.28 signed directory hashes; unsigned for the other value of NAMES-015.
4. e2fsprogs v1.42.4 with `--enable-quota` (V-006).
5. fuse2fs error provoking: a corrupted directory block or a full directory to make it write the error record (V-071, V-072); and unlink, rmdir, rename for DIR-023/-024.
6. Migrations (4.8): keep the pre-mount image for the 14 on-mount records and the pre-repair image for the e2fsck-migrated forms (V-035, V-055, V-057).
7. V-070 needs a seeded crc32c with bit 31 set and a host that keeps the xattr. BITMAPS-010: no driver marks other groups' hosted tables in a BLOCK_UNINIT bitmap, resize2fs clears BLOCK_UNINIT on superblock groups.
8. Layout items where kernel and e2fsprogs differ: bigalloc with 1 KiB blocks and reserved GDT in backup groups (`res_gdt.c` against `ext2fs_super_and_bgd_loc2`), `s_first_meta_bg` above 0 with reserved GDT, mbcache refcount on reuse (XATTR), `s_overhead_clusters` sharing.
9. `break` edits that need a `metadata_csum` image (INV HTREE-004, INV INODE-041); an image with `s_flags` neither hash bit for NAMES-019.
10. Page size: DIR-015 (64 KiB blocks, large-folio kernel), CRYPT-009, VERITY-010 depend on the build host or kernel config.
11. SM4 kernel support (CRYPT-016); Speck128 in the crypto API of kernel v4.18 or v4.19 for CRYPT-041 (V-066); the kernel v4.19 build for IFLAGS-016 (V-073, V-074).
12. e2fsck v1.41.3 reading a volume with v7.3 features needs an old-compatible feature set; e2fsprogs v1.47.3 is needed for an orphan file above 8 MiB (ORPHAN-021, ORPHAN-011; V-029, V-030).
13. A pre-4.19 kernel on superblock times beyond 2106 is not a case (no source).

**Gaps and housekeeping (rechecked by script for this refresh)**

14. **Gaps closed since the earlier version.** The earlier version listed eight past forms without a ledger record (CRYPT-041, IFLAGS-016, JOURNAL-053, ORPHAN-021, SUPER-072, TIME-021, TIME-025, XATTR-011), ten live cases without a second-reader check, and stale `not-covered.md` and `_common.md`, and `remount-ro` wording on INV INLINE-008 and INV EXTENTS-028. All were closed by the gap runs and merge run 8. Rerun for this refresh: live past-form cases not named by any ledger record: 0; live cases with no second-reader check: 0; `not-covered.md` lists 213 not-relevant anchor items; no `kernel_action` of `remount-ro` is left on an invariant that does not remount.
15. **No gap is open at the level of a missing record or a missing check.** The items below are judgement or housekeeping items.
16. **19 live cases have a `written_by.from` that differs from `since`.** All were read in the gap run and judged convention-only: CASEFOLD-004, CASEFOLD-006, CSUM-004, CSUM-005, CSUM-007, CSUM-008, CSUM-009, CSUM-010, CSUM-020, CSUM-023, EAINODE-014, EXTENTS-005, INLINE-031, INLINE-035, PROJECT-001, SPECIALINO-018, SUPER-004, TIME-016, XATTR-014. The question is in section 8. Spelling: INLINE-031 uses `e2fsprogs v1.43.0` (tag names have no `.0`) and INLINE-035 `v1.43` without `e2fsprogs`.
17. **493 of 760 live cases have `written_by.from` null** (no recorded writer release). The writer audit classified 495 yes, 53 no, 16 unclear at that time.
18. **Duplicate-looking ledger rows.** Several change points are separate records for the same change at different release tags: V-010/V-011, V-020/V-021, V-026/V-087/V-090, V-036/V-037, V-044/V-045/V-046, V-054/V-056, V-058/V-062, V-071/V-072, V-073/V-074, V-076/V-078, V-079/V-080/V-081, V-088/V-091/V-093, V-096/V-098. They are consistent, but the count 105 is of change-point rows, not of distinct changes.
19. **Retired case named by a ledger record.** `check_ledger.py` names IFLAGS-014 (V-052, "never written"); the record states it.
20. **Anchor free-text:** extractors need `--at-tag` fixes for `struct-fields` and `xattr-namespaces`; `tokens[]` mount tables before `fs_parser` are not extracted (they show ABSENT).
21. **Stable back-ports** and e2fsprogs point releases between checkpoints were not traced.
22. **Unverified claims.** None in `ledger-candidates.jsonl` (all 224 verified; 1 dropped). Phase 2 may find that a case a driver cannot produce is `could-not-trigger`; Phase 1 makes no forecast.

Input hashes (first 12 hex of sha256) at the time of writing: cases.jsonl 05143a472949, invariants.jsonl bad2aafd8b59, ledger.jsonl 4af63f641447, anchor-map.tsv 5b80c393e058, checkpoints.json f1ef123adbde.

## Appendix A. Not-relevant anchor items (needs human review)

213 of 1197 anchor items are `not-relevant`: no case covers them and the reason is in `anchor-map.tsv`. A person reviews this list. Counts by list:
enum-values 37, feature-flags 20, file-types 5, inode-flags 24, ioctls 17, limits 10, mount-options 51, struct-fields 29, tool-options 20.


#### enum-values

- KDF context used only when the key added is hardware-wrapped (fs/crypto/keyring.c); the identifier it yields lands in the same fscrypt_context_v2.master_key_identifier field (EXT4-CRYPT-004) and needs the hardware to recompute; no separate on-disk form: `HKDF_CONTEXT_KEY_IDENTIFIER_FOR_HW_WRAPPED_KEY`
- bit 0 of dx_root_info.unused_flags (0x1, ext2_fs.h) is written by no kernel or e2fsprogs code (rehash.c and the kernel store unused_flags 0); only the refusal exists (namei.c dx_probe, e2fsck pass1.c), recorded as invariant EXT4-INV-HTREE-007 and retired case EXT4-HTREE-025: `EXT2_HASH_FLAG_INCOMPAT`
- defined in e2fsprogs ext2_fs.h for the out-of-tree ext4 snapshot patch; neither Linux v7.3 nor e2fsprogs v1.47.4 uses it: `EXT2_FLAGS_FIX_EXCLUDE`, `EXT2_FLAGS_FIX_SNAPSHOT`, `EXT2_FLAGS_IS_SNAPSHOT`
- defined in e2fsprogs kernel-jbd.h with no user; the kernel has no journal block type 6 (the fast-commit area has no jbd2 block header): `JBD2_FC_BLOCK`
- defined in the format but never written or verified by jbd2 (v1 commit checksum is CRC32 only, v2/v3 CRC32C only): `JBD2_MD5_CHKSUM`, `JBD2_SHA1_CHKSUM`
- fs/ext4/ioctl.c returns 0 for this flag before any journal flush, so nothing is written: `EXT4_IOC_CHECKPOINT_FLAG_DRY_RUN`
- in-memory fast-commit ineligibility reason (counted in fc_ineligible_reason_count, shown by tracepoints); never written to disk, see EXT4-FASTCOMMIT-023: `EXT4_FC_REASON_CROSS_RENAME`, `EXT4_FC_REASON_ENCRYPTED_FILENAME`, `EXT4_FC_REASON_FALLOC_RANGE`, `EXT4_FC_REASON_INODE_JOURNAL_DATA`, `EXT4_FC_REASON_JOURNAL_FLAG_CHANGE`, `EXT4_FC_REASON_MAX`, `EXT4_FC_REASON_MIGRATE`, `EXT4_FC_REASON_MOVE_EXT`, `EXT4_FC_REASON_NOMEM`, `EXT4_FC_REASON_RENAME_DIR`, `EXT4_FC_REASON_RESIZE`, `EXT4_FC_REASON_SWAP_BOOT`, `EXT4_FC_REASON_VERITY`, `EXT4_FC_REASON_XATTR`
- in-memory mask: set in s_mount_state only while ext4_orphan_cleanup runs and cleared before s_state is written from s_mount_state (super.c 5734-5736, 1340); never on disk: `EXT4_ORPHAN_FS`
- marked '(Not used?)' in journal.rst; no writer in fs/jbd2, e2fsprogs or debugfs, recovery ignores it: `JBD2_FLAG_DELETED`
- mask of the three checkpoint flags, used by ioctl.c to reject unknown bits; no on-disk form: `EXT4_IOC_CHECKPOINT_FLAG_VALID`
- pre-fscrypt ext4 mode id used only by e2fsprogs crypto_mode.c names; fscrypt rejects it, so no valid inode carries it: `EXT4_ENCRYPTION_MODE_INVALID`
- pre-fscrypt mode id 2, never implemented; fscrypt_valid_enc_modes_v1 rejects it: `EXT4_ENCRYPTION_MODE_AES_256_GCM`
- pre-fscrypt mode id 3; fscrypt_valid_enc_modes_v1 rejects it: `EXT4_ENCRYPTION_MODE_AES_256_CBC`
- raw key and passphrase sizes used by e4crypt in e2fsprogs; keys and passphrases are never stored in the filesystem: `EXT4_AES_256_CBC_KEY_SIZE`, `EXT4_AES_256_CTS_KEY_SIZE`, `EXT4_AES_256_GCM_KEY_SIZE`, `EXT4_AES_256_XTS_KEY_SIZE`, `EXT4_MAX_KEY_SIZE`, `EXT4_MAX_PASSPHRASE_SIZE`, `EXT4_MAX_SALT_SIZE`, `EXT4_PBKDF2_ITERATIONS`

#### feature-flags

- compat bit dir_prealloc (0x1): not in mke2fs ok_features or tune2fs ok_features at v1.41.3 and v1.47.4; no kernel code sets it; no on-disk structure is defined for it; only e2fsck reads s_prealloc_dir_blocks: `EXT2_FEATURE_COMPAT_DIR_PREALLOC`, `EXT4_FEATURE_COMPAT_DIR_PREALLOC`, `e2p:dir_prealloc`
- compat bit imagic_inodes (0x2): not in mke2fs ok_features or tune2fs ok_features at v1.41.3 and v1.47.4; no kernel code sets it; no on-disk structure is defined for it; the per-inode IMAGIC flag is a separate item: `EXT2_FEATURE_COMPAT_IMAGIC_INODES`, `EXT4_FEATURE_COMPAT_IMAGIC_INODES`, `e2p:imagic_inodes`
- compat bits lazy_bg (0x40) / exclude_bitmap (0x100): no structure defined in Linux or e2fsprogs; not in mke2fs or tune2fs ok_features at v1.41.3 or v1.47.4; only debugfs sets them: `EXT2_FEATURE_COMPAT_EXCLUDE_BITMAP`, `EXT2_FEATURE_COMPAT_LAZY_BG`, `e2p:lazy_bg`, `e2p:snapshot_bitmap`
- compile-time mask of the ext2-era supported compat features (value 0); no on-disk content of its own: `EXT2_FEATURE_COMPAT_SUPP`
- defined, never written by kernel or e2fsprogs: `EXT4_FEATURE_RO_COMPAT_REPLICA`, `e2p:replica`
- incompat bit compression (0x1): never implemented in mainline; not in either ok_features list; no writer: `EXT2_FEATURE_INCOMPAT_COMPRESSION`, `EXT4_FEATURE_INCOMPAT_COMPRESSION`, `e2p:compression`
- incompat bit dirdata (0x1000): codepoint reserved only (f710b4b96ba2); no implementation; not in either ok_features list; no writer: `EXT4_FEATURE_INCOMPAT_DIRDATA`, `e2p:dirdata`
- ro_compat bit btree_dir (0x4): never implemented ("not used in kernel or e2fsprogs", super.rst); not in either ok_features list; no writer: `EXT4_FEATURE_RO_COMPAT_BTREE_DIR`
- ro_compat bit has_snapshot (0x80): reserved for the out-of-tree Next3 snapshot patch; not in either ok_features list; the kernel does not list it in EXT4_FEATURE_RO_COMPAT_SUPP: `EXT4_FEATURE_RO_COMPAT_HAS_SNAPSHOT`

#### file-types

- compile-time bound 8 (ext4.h), not a stored value; the valid codes 0..7 map through the EXT4_FT_* rows; a code at or above it is the failure case (retired EXT4-DIR-020, kernel get_dtype maps it to DT_UNKNOWN): `EXT4_FT_MAX`
- directories belong to the dir area: `EXT4_FT_DIR`
- directories, other areas: `S_IFDIR`
- regular files belong to the dir/extents areas; covered there: `EXT4_FT_REG_FILE`
- regular files, other areas: `S_IFREG`

#### inode-flags

- compression-era i_flags bit (0x100): outside EXT2_FL_USER_MODIFIABLE (0x604B80FF) so FS_IOC_SETFLAGS cannot set it; set by no kernel code and by no e2fsprogs tool (create_inode COPY_FLAGS_MASK omits it): `EXT2_DIRTY_FL`, `EXT4_DIRTY_FL`, `FS_DIRTY_FL`
- compression-era i_flags bit (0x200): outside EXT2_FL_USER_MODIFIABLE (0x604B80FF) so FS_IOC_SETFLAGS cannot set it; set by no kernel code and by no e2fsprogs tool (create_inode COPY_FLAGS_MASK omits it): `EXT2_COMPRBLK_FL`, `EXT4_COMPRBLK_FL`, `FS_COMPRBLK_FL`
- compression-era i_flags bit (0x400): outside EXT2_FL_USER_MODIFIABLE (0x604B80FF) so FS_IOC_SETFLAGS cannot set it; set by no kernel code and by no e2fsprogs tool (create_inode COPY_FLAGS_MASK omits it): `EXT2_NOCOMPR_FL`, `EXT4_NOCOMPR_FL`, `FS_NOCOMP_FL`
- compression-era i_flags bit (bit 10): outside EXT2_FL_USER_MODIFIABLE (0x604B80FF) so FS_IOC_SETFLAGS cannot set it; set by no kernel code and by no e2fsprogs tool (create_inode COPY_FLAGS_MASK omits it): `EXT4_INODE_NOCOMPR`
- compression-era i_flags bit (bit 8): outside EXT2_FL_USER_MODIFIABLE (0x604B80FF) so FS_IOC_SETFLAGS cannot set it; set by no kernel code and by no e2fsprogs tool (create_inode COPY_FLAGS_MASK omits it): `EXT4_INODE_DIRTY`
- compression-era i_flags bit (bit 9): outside EXT2_FL_USER_MODIFIABLE (0x604B80FF) so FS_IOC_SETFLAGS cannot set it; set by no kernel code and by no e2fsprogs tool (create_inode COPY_FLAGS_MASK omits it): `EXT4_INODE_COMPRBLK`
- i_flags bit 0x800000 (btrfs NOCOW): ext4 does not define it (not in EXT4_FL_USER_VISIBLE, so FS_IOC_SETFLAGS answers EOPNOTSUPP); not in create_inode COPY_FLAGS_MASK; no writer: `FS_NOCOW_FL`
- i_flags bit 0x80000000 reserved for the ext2 library: outside the user-visible and user-modifiable masks; set by no kernel code and by no e2fsprogs tool: `EXT2_RESERVED_FL`, `EXT4_INODE_RESERVED`, `EXT4_RESERVED_FL`, `FS_RESERVED_FL`
- i_flags bit IMAGIC (0x2000, AFS magic): not in EXT2_FL_USER_MODIFIABLE or EXT2_FL_USER_VISIBLE; set by no kernel code and by no e2fsprogs tool; ignored by ext4: `EXT2_IMAGIC_FL`, `EXT4_IMAGIC_FL`, `EXT4_INODE_IMAGIC`, `FS_IMAGIC_FL`
- i_flags snapshot bit from an out-of-tree snapshot patch set ("not in mainline", inodes.rst); outside the user-visible and user-modifiable masks; set by no kernel code and by no e2fsprogs tool: `EXT4_SNAPFILE_DELETED_FL`, `EXT4_SNAPFILE_FL`, `EXT4_SNAPFILE_SHRUNK_FL`

#### ioctls

- discards free blocks on the device; changes no metadata: `FITRIM`
- drops the in-memory extent status cache; no on-disk effect: `EXT4_IOC_CLEAR_ES_CACHE`
- forces delayed-allocation writeback; only affects timing of when extents are written: `EXT4_IOC_ALLOC_DA_BLKS`
- in-memory keyring only: `FS_IOC_REMOVE_ENCRYPTION_KEY`, `FS_IOC_REMOVE_ENCRYPTION_KEY_ALL_USERS`
- in-memory keyring query: `FS_IOC_GET_ENCRYPTION_KEY_STATUS`
- loads a key into the in-memory keyring; no on-disk change: `FS_IOC_ADD_ENCRYPTION_KEY`
- loads the extent status cache in memory; no on-disk effect: `EXT4_IOC_PRECACHE_EXTENTS`
- mask used by the code, not a mode with its own on-disk effect: `FALLOC_FL_MODE_MASK`
- read-only ioctl that returns superblock fields already covered by the EXT4-SUPER cases: `EXT4_IOC_GET_TUNE_SB_PARAM`
- read-only query of the context: `FS_IOC_GET_ENCRYPTION_POLICY`, `FS_IOC_GET_ENCRYPTION_POLICY_EX`
- read-only query of the nonce stored in the context (see EXT4-CRYPT-004): `FS_IOC_GET_ENCRYPTION_NONCE`
- read-only report of physical block ownership; no on-disk effect: `FS_IOC_GETFSMAP`
- reports in-memory per-inode state flags (precached, new, newentry, da_alloc_close); nothing is stored on disk: `EXT4_IOC_GETSTATE`
- reports the in-memory extent status tree (fiemap-like); no on-disk effect: `EXT4_IOC_GET_ES_CACHE`
- returns the file digest computed from the descriptor; no on-disk effect: `FS_IOC_MEASURE_VERITY`

#### limits

- allocator policy threshold (flex size >= 4 reserves the first group for directories); no on-disk form: `EXT4_FLEX_SIZE_DIR_ALLOC_SCHEME`
- compile-time bound 8 (ext4.h), not a stored value; the valid codes 0..7 map through the EXT4_FT_* rows; a code at or above it is the failure case (retired EXT4-DIR-020, kernel get_dtype maps it to DT_UNKNOWN): `EXT4_FT_MAX`
- compile-time limit (value 1, the dynamic revision): mke2fs refuses -E revision above 1; no writer stores a larger s_rev_level: `EXT4_MAX_SUPP_REV`
- directory read-ahead window in blocks; run-time only: `NAMEI_RA_SIZE`
- in-memory mount flag derived from s_blocks_per_group == clustersize*8; nothing on disk: `EXT4_MOUNT2_STD_GROUP_SIZE`
- journal commit batching tunable, runtime only: `EXT4_DEF_MAX_BATCH_TIME`, `EXT4_DEF_MIN_BATCH_TIME`
- lazy-init thread delay in seconds; run-time only: `EXT4_DEF_LI_MAX_START_DELAY`
- mballoc lock-contention threshold; run-time only: `EXT4_MAX_CONTENTION`
- mount flag (minixdf/bsddf) only; s_default_mount_opts has no such bit: `EXT4_MOUNT_MINIX_DF`

#### mount-options

- debug limit on replayed fast commit tags, no on-disk effect: `mount:fc_debug_max_replay`
- debug logging, runtime: `mount:debug`
- journal timing/IO priority tuning, no on-disk effect: `mount:commit`, `mount:journal_ioprio`
- journal timing/IO priority tuning, no on-disk effect; journal commit batching, mount behaviour with no on-disk effect: `mount:max_batch_time`, `mount:min_batch_time`
- mount behaviour (enable quota tracking), no on-disk effect: `mount:quota`
- mount behaviour (use inline crypto hardware), no on-disk effect: `mount:inlinecrypt`
- mount behaviour, no on-disk effect: `mount:acl`, `mount:noquota`
- mount behaviour, no on-disk effect (gates user./gnu. access only): `mount:user_xattr`
- removed option, accepted and ignored (Opt_removed): `mount:check`, `mount:mblk_io_submit`, `mount:nocheck`, `mount:nomblk_io_submit`, `mount:noreservation`, `mount:oldalloc`, `mount:orlov`, `mount:prefetch_block_bitmaps`, `mount:reservation`
- removed option, accepted and ignored (Opt_removed); removed option (Opt_removed), ignored by the kernel: `mount:journal`
- removed option, no on-disk effect; removed option, accepted and ignored (Opt_removed): `mount:bh`, `mount:nobh`
- reserved-block ownership, runtime; superblock s_def_resuid/gid belong to the super area: `mount:resgid`, `mount:resuid`
- runtime behaviour, no on-disk inode effect: `mount:auto_da_alloc`, `mount:block_validity`, `mount:delalloc`, `mount:dioread_lock`, `mount:dioread_nolock`, `mount:discard`, `mount:inode_readahead_blks`, `mount:max_dir_size_kb`, `mount:mb_optimize_scan`, `mount:no_mbcache`, `mount:no_prefetch_block_bitmaps`, `mount:noauto_da_alloc`, `mount:noblock_validity`, `mount:nodelalloc`, `mount:nodioread_nolock`, `mount:nodiscard`, `mount:nombcache`, `mount:nowarn_on_error`, `mount:stripe`, `mount:warn_on_error`
- runtime behaviour, no on-disk inode effect; I/O error / write-cache flush behaviour, no on-disk effect: `mount:barrier`, `mount:nobarrier`
- runtime error handling; I/O error / write-cache flush behaviour, no on-disk effect: `mount:data_err`
- selects backup superblock at mount, runtime: `mount:sb`
- statfs reporting only, no on-disk effect: `mount:bsddf`, `mount:minixdf`

#### struct-fields

- Masix OS layout, never produced or read by Linux ext4: `ext4_inode.osd1.masix1.m_i_reserved1`, `ext4_inode.osd2.masix2.h_i_reserved1`, `ext4_inode.osd2.masix2.m_i_reserved2`
- Masix OS layout, never produced or read by Linux ext4; Masix-OS osd2 layout variant; Linux never writes it, osd2 layout owned by the inode area: `ext4_inode.osd2.masix2.m_i_file_acl_high`
- defined, never written by kernel or e2fsprogs: `ext4_super_block.s_lpf_ino`, `ext4_super_block.s_snapshot_id`, `ext4_super_block.s_snapshot_inum`, `ext4_super_block.s_snapshot_list`, `ext4_super_block.s_snapshot_r_blocks_count`
- marked '(Not used?)' in journal.rst; no reader or writer in jbd2: `journal_superblock_s.s_dynsuper`, `journal_superblock_s.s_max_trans_data`, `journal_superblock_s.s_max_transaction`
- no read-only-compatible journal features are defined (JBD2_KNOWN_ROCOMPAT_FEATURES is 0): `journal_superblock_s.s_feature_ro_compat`
- only used by Lustre; ext4_ext_tree_init and splits write 0 and the kernel never reads it. A crafted non-zero value is tolerated but no writer produces it: `ext4_extent_header.eh_generation`
- padding bytes, always zero: `commit_header.h_padding`
- padding up to 64 bytes; always zero: `ext4_group_desc.bg_reserved`
- padding, always zero: `mmp_struct.mmp_pad1`, `mmp_struct.mmp_pad2`
- padding, zero: `journal_superblock_s.s_padding`, `journal_superblock_s.s_padding2`
- reserved, written as zero, no defined meaning: `ext4_inode.osd2.linux2.l_i_reserved`
- s_algorithm_usage_bitmap: unused field (compression-era or padding) that no kernel or e2fsprogs code writes, so every volume carries zeros there; nothing reads it: `ext4_super_block.s_algorithm_usage_bitmap`
- s_prealloc_blocks: unused field (compression-era or padding) that no kernel or e2fsprogs code writes, so every volume carries zeros there; nothing reads it: `ext4_super_block.s_prealloc_blocks`
- s_reserved: unused field (compression-era or padding) that no kernel or e2fsprogs code writes, so every volume carries zeros there; nothing reads it: `ext4_super_block.s_reserved`
- s_reserved_pad: unused field (compression-era or padding) that no kernel or e2fsprogs code writes, so every volume carries zeros there; nothing reads it: `ext4_super_block.s_reserved_pad`
- snapshot exclusion bitmap location; never written by Linux or e2fsprogs (field stays zero): `ext4_group_desc.bg_exclude_bitmap_hi`, `ext4_group_desc.bg_exclude_bitmap_lo`
- unused field that no kernel or e2fsprogs code writes (zero on every volume); only e2fsck pass1 check_blocks reads it for its directory size test: `ext4_super_block.s_prealloc_dir_blocks`
- unused padding; always written as zero, never read: `ext4_extent_idx.ei_unused`

#### tool-options

- TRIM at mkfs time, affects the device content only: `mke2fs:-E discard`
- deprecated spelling of -E nodiscard; no on-disk form of its own: `mke2fs:-K`
- deprecated spelling of -E; no on-disk form of its own: `mke2fs:-R`
- direct I/O to the device; no on-disk form of its own: `mke2fs:-D`
- dry run, writes nothing; no on-disk form of its own: `mke2fs:-n`
- force flag; no on-disk form of its own: `tune2fs:-f`
- list only; no change to the image: `tune2fs:-l`
- output container (Android sparse image), not a filesystem structure: `mke2fs:-E android_sparse`
- output verbosity; no on-disk form of its own: `mke2fs:-q`, `mke2fs:-v`
- overrides safety checks; no on-disk form of its own: `mke2fs:-F`
- populates the new filesystem from a directory tree through ordinary create paths; adds no on-disk form: `mke2fs:-d`
- prints the version; no on-disk form of its own: `mke2fs:-V`
- recovery mode that rewrites only the superblock and group descriptors over existing structures; no on-disk form of its own: `mke2fs:-S`
- skips TRIM at mkfs time, affects the device content only: `mke2fs:-E nodiscard`
- switch that introduces the extended options, each of which has its own row; no on-disk form of its own: `mke2fs:-E`, `tune2fs:-E`
- the option has been removed: mke2fs exits with an error and asks for -O sparse_super: `mke2fs:-s`
- undo file for the tool run; no on-disk form of its own: `mke2fs:-z`, `tune2fs:-z`

## Appendix B. Not-relevant cases

Two cases have status `not-relevant`: no image is needed and the reason is in `notes`.

| Case | Name | Reason |
|---|---|---|
| FASTCOMMIT-023 | Fast-commit-ineligible operation: fsync falls back to a full commit (no FC tags) | Reasons: XATTR, CROSS_RENAME, JOURNAL_FLAG_CHANGE, NOMEM, SWAP_BOOT, RESIZE, RENAME_DIR, FALLOC_RANGE, INODE_JOURNAL_DATA, ENCRYPTED_FILENAME, MIGRATE, VERITY, MOVE_EXT (EXT4_FC_REASON_*). An ineligible operation produces a full commit and no fast-commit tag, so no on-disk form exists beyond the journal cases; status not-relevant for that reason. |
| JOURNAL-046 | data=ordered vs data=writeback leave no on-disk difference in the journal | Listed so that mount data= options map to a case. No image needed. data=ordered and data=writeback leave no on-disk difference in the journal, so there is no form to build or prove. |

## Appendix C. Retired cases

85 retired cases, grouped by the reason in their notes. Each reason is the start of the `notes` text. The last column lists the invariants that carry the rule now: those named in the notes, plus those that name the case in `applies_to_cases`.

#### out of scope (cut-off) (7)

| Case | Was | Reason (shortened) | Invariants |
|---|---|---|---|
| DIR-022 | Directory reparented by e2fsck before 1.40: '..' entry file type left unchanged | 6.28 / e2fsprogs v1.41.3 cut-off. The commit message gives the case: a '..' entry that pointed at a special file kept that file's type after reconnection, and a second e2fsck run was ... | - |
| DIR-025 | Directory block written by e2fsck -D ending in a separate empty entry (inode 0) filling ... | 6.28 / e2fsprogs v1.41.3 cut-off. Before fe5b72d1 copy_dir_entries wrote a separate empty entry (inode 0, rec_len = remaining bytes) when the next entry did not fit; from E2FSPROGS-1_30 it ... | - |
| HTREE-033 | One-block directory with INDEX_FL set (left by e2fsck before 1.30) | 6.28 / e2fsprogs v1.41.3 cut-off. The v1.30 release note names the fixing release only; the last writing release is the one before it (tags E2FSPROGS-1_29, E2FSPROGS-1_30). The note says ... | - |
| SPECIALINO-020 | lost+found directory recreated by e2fsck before 1.30: mode 040755 | 6.28 / e2fsprogs v1.41.3 cut-off. Same layout as EXT4-SPECIALINO-019 except for the permission bits. A reader that expects 0700 for the directory named lost+found misreads old images. ... | - |
| SPECIALINO-022 | Inode reconnected by e2fsck before 1.19: lost+found entry carries no file type | 6.28 / e2fsprogs v1.41.3 cut-off. The call passes 0 as the file-type information, and the same call creates the `lost+found` entry in the root. The release list of the repository has tags ... | - |
| SPECIALINO-025 | Root and lost+found inodes with a non-zero i_dtime and a non-zero link count (written by ... | 6.28 / e2fsprogs v1.41.3 cut-off. The 0.5b e2fsck clears i_dtime on the root only; lost+found is left for regeneration. Version evidence before the cut-off: mke2fs 0.2b. written_by.to was ... | - |
| SUPER-021 | s_flags with neither hash bit on a dir_index filesystem | 6.28 / e2fsprogs v1.41.3 cut-off. Read-only mounts do not persist the guess. Also covers: filesystems from before e2fsprogs 1.40 look like this; a rw mount writes the guess into s_flags, so ... | - |

#### defined, never written (16)

| Case | Was | Reason (shortened) | Invariants |
|---|---|---|---|
| FEATURES-006 | Legacy compat bits dir_prealloc (0x1) and imagic_inodes (0x2) set | Needed to decide that a reader should not fail on these bits. Doc/code difference: super.rst says directory preallocation should only happen if `DIR_PREALLOC` is on, while the e2fsck test ... | - |
| FEATURES-008 | ro_compat btree_dir (0x4) set | Kernel accepts it in EXT4_FEATURE_RO_COMPAT_SUPP while e2fsck's library list lacks it. | - |
| FEATURES-009 | ro_compat has_snapshot (0x80) set | Doc/code note: super.rst gives the 0x80 row as 'This filesystem has a snapshot' without saying it is unused, while the s_snapshot_* rows say 'Not used in e2fsprogs/Linux'. The replica bit ... | - |
| FEATURES-012 | incompat compression (0x1) set | The bit is not in EXT4_FEATURE_INCOMPAT_SUPP, so the kernel refuses the mount as it does for any incompat bit it does not support. | - |
| FEATURES-013 | incompat dirdata (0x1000) set | The codepoint was reserved by kernel commit f710b4b96ba2 (v2.6.34-rc1~199^2~28) together with `INCOMPAT_EA_INODE`. super.rst marks the row '(Not implemented?)'. | - |
| FEATURES-015 | Legacy compat bit exclude_bitmap (0x100, named snapshot_bitmap by e2fsprogs) set | Doc/code conflict: super.rst says the bit is 'Not defined in kernel or used in e2fsprogs', while e2fsprogs v1.47.4 defines `EXT2_FEATURE_COMPAT_EXCLUDE_BITMAP` in ext2_fs.h and names it ... | - |
| FEATURES-016 | ro_compat replica (0x800) set | super.rst: 'This feature is neither in the kernel nor e2fsprogs', while e2fsprogs v1.47.4 defines the bit and the soft-support mask; the case follows the code. 991211f6 reserved the bit for ... | - |
| IFLAGS-014 | Compression-era flags DIRTY, COMPRBLK, NOCOMPR set (never written by Linux) | Visible through FS_IOC_GETFLAGS (EXT4_FL_USER_VISIBLE) but not settable. 0x800 was EXT4_ECOMPR_FL ('Compression error') in the headers of v2.6.28 and v3.16 and is EXT4_ENCRYPT_FL since the ... | - |
| IFLAGS-015 | IMAGIC_FL (0x2000, AFS magic directory) set | Not exposed by FS_IOC_GETFLAGS. | - |
| IFLAGS-019 | Undefined or foreign bits in i_flags (NOCOW 0x800000, snapshot ... | Snapshot flags come from an out-of-tree snapshot patch set (no mainline version carries them); the doc marks them 'not in mainline'. HUGE_FILE_FL interplay: EXT4-INODE-024. | - |
| INODE-031 | Hurd osd2 layout: h_i_mode_high, h_i_uid_high, h_i_gid_high, h_i_author, frag/fsize | uid_high and gid_high sit at the same offsets as the Linux fields; mode_high and author do not match. Linux ext4 ignores mode_high and author. A reader serving Hurd images must switch on ... | - |
| INODE-032 | i_obso_faddr (obsolete fragment address) non-zero | Never produced by current tools. On Hurd the frag/fsize bytes overlay h_i_reserved1 (EXT4-INODE-031). | - |
| SUPER-008 | Non-zero s_minor_rev_level | Defined as 'minor revision level'; no behavior depends on it. | - |
| SUPER-076 | Never-used superblock fields with non-zero content (compression bitmap, preallocation ... | Linux and e2fsprogs never write them. Doc/code conflict: super.rst says `s_reserved[94]`, ext4.h has `s_reserved[93]` (`s_def_resuid_hi` and `s_def_resgid_hi` took one word); the case ... | - |
| SUPER-082 | Never-used superblock snapshot fields (s_snapshot_inum, s_snapshot_id, ... | Linux and e2fsprogs never write them; the fields were reserved for the out-of-tree Next3 snapshot patch. Split out of EXT4-SUPER-076 (different introducing release). | - |
| SUPER-083 | Never-used superblock field s_lpf_ino with non-zero content | s_lpf_ino is only editable through debugfs ('ssv lpf_ino 11'); neither mke2fs nor the kernel writes it. Split out of EXT4-SUPER-076 (different introducing release); Also covers stated the ... | - |

#### no automatic writer (moved to invariants) (26)

| Case | Was | Reason (shortened) | Invariants |
|---|---|---|---|
| BITMAPS-011 | BLOCK_UNINIT flag set on the last (partial) group | e2fsck test f_uninit_last_uninit ('last group has BLOCK_UNINIT set') is an image with this flag combination. | INV GROUPS-011 |
| BLOCKMAP-016 | Allocated indirect block whose entries are all zero | Neither removal path leaves an emptied indirect block behind: `ext4_ind_remove_space` frees an indirect block whose entries are all zero (`all_zeroes`, indirect.c) and e2fsprogs `ind_punch` ... | - |
| CSUM-006 | Both gdt_csum and metadata_csum flags set together (redundant, metadata_csum wins) | The kernel only warns ('redundant flags; please run fsck'). debugfs `feature` (debugfs.c do_features) sets or clears the bit named on its command line with e2p_edit_feature and no ... | INV SUPER-029 |
| CSUM-021 | Zero or unassigned s_checksum_type on a metadata_csum filesystem | Fuzz seed only; status stays hypothesis. Produced by editing the superblock (debugfs); no release writes it. | INV SUPER-031 |
| CSUM-022 | Wrong checksums on disk: superblock, group descriptor, inode, directory block (reader ... | Split into separate images if needed. Error counters in the superblock (s_error_count, s_last_error_errcode) belong to EXT4-STATE. Version-dependent: the superblock error fields ... | INV DIR-029, INV GROUPS-006, INV INODE-005, INV SUPER-032 |
| EAINODE-009 | legacy Lustre-style EA inode (parent back-pointer in i_mtime/i_generation, no matching ... | The back-pointer names a single owner. The documentation says it exists 'for backward compatibility with older versions of this feature'. The kernel recognises this form in ... | INV XATTR-016, INV XATTR-036 |
| EXTENTS-009 | In-inode extent root with eh_max smaller than the default (< 4) | Kernel `ext4_ext_check` only rejects eh_max greater than the computed capacity (ext4_ext_max_entries); smaller is accepted. e2fsprogs `ext2fs_extent_header_verify` accepts eh_max from ... | INV EXTENTS-005, INV EXTENTS-006 |
| EXTENTS-010 | External extent block with eh_max smaller than the block capacity (checksum tail position ... | e2fsprogs `ext2fs_extent_header_verify` accepts eh_max down to capacity-2, with the comment 'Allow two extent-sized items at the end of the block, for ext4_extent_tail with checksum in the ... | INV EXTENTS-005, INV EXTENTS-006 |
| FEATURES-003 | Feature bit outside the defined set in s_feature_compat (driver mounts read-write, e2fsck ... | The kernel has no mount-time test of `s_feature_compat` bits: `ext4_feature_set_ok` does not test them, and `ext2_feature_set_ok` and `ext3_feature_set_ok` test only incompat (and, for ... | INV SUPER-026 |
| FEATURES-004 | Feature bit outside the defined set in s_feature_ro_compat (read-only mount only) | Reader should expose the data but mark the volume read-only. | INV SUPER-025 |
| FEATURES-005 | Feature bit outside the defined set in s_feature_incompat (mount refused entirely) | Negative-case image; no mounted walker manifest. | INV SUPER-024 |
| FEATURES-007 | Legacy compat bit lazy_bg (0x40) set | `EXT2_FEATURE_COMPAT_LAZY_BG` was added in e2fsprogs 1.39 (RelNotes v1.39: 'initially intended for testing purposes'; commit f5fa2007, 2006-05-08). super.rst says it is not in the Linux ... | INV SUPER-026 |
| GROUPS-036 | Group descriptor counters: 16-bit lo halves plus hi halves for 64-byte descriptors | The kernel accepts `s_clusters_per_group` up to 8 * blocksize (`ext4_handle_clustersize`), above the 65528 that mke2fs writes, and reads the hi half of the counters when `s_desc_size` is at ... | INV SUPER-005 |
| INODE-014 | s_want_extra_isize or s_min_extra_isize greater than inode_size-128 (mount refused) | Refused-by-driver form: negative test, not shared image content. Version-dependent: kernels before v5.5 mount the volume and reset s_want_extra_isize to the default with the message ... | INV SUPER-036 |
| INODE-020 | Non-regular inode with non-zero i_size_high (legacy i_dir_acl), ignored without largedir | ext2/3 stored the ACL block here (i_dir_acl), so old images carry i_dir_acl values in non-regular inodes. | INV INODE-029 |
| INODE-037 | Large inode with i_extra_isize = 0 and an in-inode xattr header (magic 0xEA020000) at ... | The header magic is stored little-endian as 00 00 02 EA, so offsets 128..129 read as i_extra_isize 0 and offsets 130..131 read as 0xEA02 where i_checksum_hi sits; with i_extra_isize 0 the ... | - |
| JOURNAL-022 | Journal has pending transactions (s_start != 0) but fs lacks needs_recovery | Manual only. Contrasts with case EXT4-STATE-003: the fs-level flag, not s_start, decides at mount. | INV JOURNAL-028 |
| MMP-005 | MMP sequence above SEQ_MAX that is neither CLEAN nor FSCK (undefined code) | Kernel and e2fsprogs differ (kernel: wait and compare; e2fsprogs: refuse). The ext4.h comment above `EXT4_MMP_MAGIC` ('NOT safe to use ... regardless of how old the timestamp is') describes ... | - |
| STATE-013 | s_state with bits other than VALID/ERROR (ORPHAN_FS 0x4, bits no driver defines) | Caveat: the kernel writes s_mount_state back to s_state at umount, so a crafted ORPHAN_FS bit would persist. ORPHAN_FS is set in the kernel's s_mount_state only while ext4_orphan_cleanup ... | - |
| SUPER-005 | s_first_ino larger than 11 on a revision 1 filesystem | mke2fs creates lost+found as inode 11 and sets first_ino to 11, so a larger value can only be injected. e2fsck accepts `s_first_ino` only in the range 11 to `s_inodes_count` for revision 1 ... | INV SUPER-021 |
| SUPER-007 | s_rev_level higher than 1 (unsupported revision) | The limit is the revision 1 constant: `EXT4_MAX_SUPP_REV` in the kernel, `EXT2_LIB_CURRENT_REV` in libext2fs and `E2FSCK_CURRENT_REV` in e2fsck are all 1. | INV SUPER-022 |
| SUPER-022 | s_flags with both SIGNED_HASH and UNSIGNED_HASH set | Crafted state; tools never produce it. | - |
| SUPER-025 | s_hash_seed all zero (built-in default seed) | Matters only when directories are indexed after the seed is zeroed. Also covers: mke2fs does not accept an all-zero hash_seed option (treated as not given), so a zero seed is reachable only ... | - |
| SUPER-059 | 64bit feature off: s_*_hi halves ignored even when non-zero | Doc/code conflict: super.rst says 'valid only if EXT4_FEATURE_COMPAT_64BIT is set'; the flag is `INCOMPAT_64BIT` (0x80) and the kernel tests that; the case follows the code. s_desc_size is ... | - |
| TIME-007 | Large inode: raw nsec field >= 1e9 (non-normalised, up to 2^30-1) | 30 bits hold up to 1073741823, 7.4% beyond a valid nanosecond. Test for reader robustness (no exception, or documented normalisation). | - |
| TIME-021 | Large inode: i_extra_isize=0 (kernel nevertheless reads the extra time fields) | Neither the kernel nor e2fsprogs writes non-zero bytes at offsets 0x84.. under a stored i_extra_isize of 0: ext3_new_inode stores 4 for inodes above s_first_ino and ext3_do_update_inode ... | INV INODE-053 |

#### failure case (moved to invariants) (34)

| Case | Was | Reason (shortened) | Invariants |
|---|---|---|---|
| CASEFOLD-009 | invalid UTF-8 name in a +F directory of a strict-mode filesystem (non-kernel writer only) | The kernel refuses to create such a name on a strict filesystem (__ext4_add_entry); e2fsck checks names against the encoding from e2fsprogs 1.46.0 (encoded_check_name in pass2.c). A reader ... | - |
| CASEFOLD-010 | two names that fold to the same key in one casefold directory (non-kernel writer only) | The kernel refuses to create the second name (EEXIST); e2fsck compares dirents under casefolding with dict_de_cf_cmp in pass 2. A reader cannot assume names are unique under folding. | - |
| CASEFOLD-013 | CASEFOLD_FL set on a directory while the casefold feature is absent (corrupt) | A stray flag on a non-directory is the same class: the ioctl refuses it (ENOTDIR) and e2fsck clears it. | - |
| CASEFOLD-014 | casefold feature with an s_encoding value that has no table (mount refused) | A future encoding (another Unicode version or charset) would be selected by a new s_encoding magic; none exists as of v7.3 / v1.47.4. | - |
| CRYPT-003 | s_encryption_level non-zero (mount refused) | No tool writes the field non-zero; included because the kernel gives it meaning. | - |
| CRYPT-028 | corrupt encryption context xattr (unsupported version, wrong size) | tests/f_bad_encryption in e2fsprogs is a ready-made crafted image. | - |
| CRYPT-029 | ENCRYPT_FL set on an inode with no encryption context xattr | The opposite (context without the flag) is not mapped here. | - |
| CRYPT-030 | child of an encrypted directory with a different policy or none (inconsistent) | Not written by the kernel; made by editing inodes with debugfs. | - |
| CRYPT-031 | journal inode with ENCRYPT_FL (refused) | Corrupt state, included so a journal reader refuses it too. | - |
| DIR-012 | Hole in the middle or at the end of a linear directory (unmapped directory block) | Not producible with normal syscalls; needs debugfs. Linear-directory holes are tolerated for readdir and lookup but the first block (block 0) must exist and htree blocks must exist ... | - |
| DIR-013 | Directory whose block 0 (or an index/leaf block of an htree directory) is a hole | Included so a reader's error handling can be tested against a refused case. dx_probe maps ERR_BAD_DX_DIR to a linear fallback only for format errors, not for holes. | - |
| DIR-020 | Dirent file_type from EXT4_FT_MAX up to 0xDD on a filetype filesystem | EXT4_FT_MAX is 8: valid codes are 0..7 (EXT4_FT_UNKNOWN, regular, directory, char, block, fifo, socket, symlink). | - |
| HTREE-025 | dx_root unused_flags with bit 0 set (unimplemented hash flags, index refused) | dx_root_info starts at byte 0x18 of block 0: reserved_zero(4), hash_version at 0x1C, info_length at 0x1D, indirect_levels at 0x1E, unused_flags at 0x1F. | - |
| HTREE-029 | dx_entry block field: bits 28-31 are reserved and masked off by the reader | Both the kernel (dx_get_block) and libext2fs (dx_lookup, dx_link) mask the field with 0x0fffffff. The 28-bit mask dates from the large_dir change (commit e08ac99fa2a2, v4.13-rc1), which ... | - |
| INLINE-034 | Inode with both INLINE_DATA_FL and EXTENTS_FL set (invalid; i_block ambiguity) | Both flags set is a damaged inode: __ext4_iget returns EFSCORRUPTED (check added by 1d3ad183943b, v6.18-rc2). e2fsck clears one flag by heuristic (extent header in i_block clears the inline ... | - |
| JOURNAL-048 | Journal inode still populated while has_journal is off | Manual only. Reader must decide on the feature, not on inode 8's contents. tune2fs -O ^has_journal normally frees them. No case covers the reserved-inode form of inode 8 outside the journal ... | - |
| JOURNAL-051 | has_journal with journal inode 8 mode/flags checks (journal inode must be a regular, ... | Used only to document validity expectations; no image needed (marks the normal form). Candidate for not-covered.md. documents the validity expectations for journal inode 8 (regular, ... | - |
| MMP-009 | s_mmp_block outside the filesystem (driver refuses to mount) | The kernel only runs MMP for read-write mounts (and on remount to rw). | - |
| MMP-010 | MMP block with a wrong magic number | failure case: see invariants. | - |
| MMP-012 | MMP block with a bad checksum (metadata_csum enabled) | failure case: see invariants. | - |
| ORPHAN-007 | Orphan list head or link pointing at an invalid inode (bad orphan) | Kernel and e2fsck (e2fsck/super.c: release_orphan_inodes, PR_0_ORPHAN_ILLEGAL_HEAD_INODE) both validate head >= first_ino and <= s_inodes_count. | - |
| ORPHAN-020 | Orphan block with invalid tail (bad magic or bad checksum) | Included because the driver explicitly validates both fields; one case for both. | - |
| QUOTA-018 | Quota usage out of sync with inode ownership (stale after an unclean state) | written_by.from was `any`: not a release; any release can produce this state (debugfs -w sif changes an inode owner without a quota update). | INV QUOTA-016 |
| SPECIALINO-026 | Bad blocks inode listing a block number outside the filesystem | libext2fs also skips the inode's own indirect map blocks (blockcnt < 0) when it collects the list. Version evidence before the cut-off: e2fsprogs 1.12 (tools). | - |
| STATE-024 | Directory entry that points at a deleted or unallocated inode (dangling dirent) | The kernel returns -EFSCORRUPTED and records error info. | - |
| SUPER-006 | s_first_ino below 11 on a revision 1 filesystem (driver refuses) | Negative-case image; not mountable, so the logical manifest cannot be produced by the mounted walker. | - |
| SUPER-026 | s_def_hash_version invalid as a default (siphash 6 or above) | Values 0..5 (legacy, half_md4, tea and the three unsigned variants) are valid defaults. | - |
| SUPER-032 | s_mount_opts filling all 64 bytes without a NUL | Edge-of-field case; the checksum has to be recomputed when metadata_csum is on. | - |
| SUPER-058 | s_first_meta_bg larger than the number of descriptor blocks (driver refuses) | failure case: see invariants. | - |
| SYMLINK-011 | Fast symlink with EXTENTS_FL set (flag present, i_block is text) | The current driver clears EXTENTS_FL on fast symlinks (ext4_symlink, since e65187e6d0d5 in v2.6.26-rc1). A reader that tests EXTENTS_FL first would parse text as an extent header; e2fsck ... | - |
| VERITY-016 | Verity inode without extents (block-mapped) | ext4_begin_enable_verity returns EOPNOTSUPP for a block-mapped file and mke2fs refuses `-O verity` without extents, so the driver writes no such inode; ext4_get_verity_descriptor_location ... | - |
| VERITY-018 | Corrupt verity metadata: trailer or descriptor inconsistent with the extent tree or i_size | failure case: see invariants. | - |
| XATTR-027 | several entries sharing one value region (equal e_value_offs) | Documentation says attributes can share a value, but neither the kernel nor e2fsprogs writes it, the kernel check_xattrs checks only value-versus-names overlap and bounds, and e2fsck pass1 ... | - |
| XATTR-028 | Xattr block carrying the version 1 magic 0xEA010000 (EXT2_EXT_ATTR_MAGIC_v1) instead of ... | The Linux kernel rejects an xattr block whose h_magic is not EXT4_XATTR_MAGIC; no pinned writer produces 0xEA010000. The in-inode xattr area uses its own magic 0xEA020000 (EXT4-XATTR-001) ... | INV XATTR-001 |

#### no path in the pinned drivers (2)

| Case | Was | Reason (shortened) | Invariants |
|---|---|---|---|
| BITMAPS-012 | Allocation bitmaps with the native bit numbering of the creating architecture (m68k ... | no path in Linux v7.3 ext4 or e2fsprogs v1.47.4 reads or writes native-numbered bitmaps: the kernel uses ext4_set_bit = __set_bit_le (fs/ext4/ext4.h), lib/ext2fs/bitops.c implements only ... | - |
| SUPER-077 | Historical big-endian ext2 variant (m68k, PowerPC): superblock, inodes and directory ... | not covered: neither Linux v7.3 nor e2fsprogs v1.47.4 reads or writes this form (see catalog/ext4/not-covered.md); e2fsprogs v1.47.4 swaps only in memory on a big-endian host ... | - |

## Appendix D. Sources set aside

**e2fsprogs `tests/`.** Set aside as a whole in `sources-skipped.tsv` with the reason "read by corpus-invariants" (one row). The 406 test directories are the `tests` list of the invariants: 167 are examples of an invariant, 239 are set aside with a reason (section 5.3). A test that describes a form the driver writes is passed back as a feature-case lead.

**Other sources set aside.** `sources-skipped.tsv` has 252 rows (e2fsprogs 215, linux 37); `coverage.py` counts 651 uncited rows (directories and test units stand for several files), all set aside. By kind:

| Kind | Rows |
|---|---|
| man pages and manual text | 20 |
| build glue (Makefile, Android.bp, Kconfig, kbuild, toctree, pkg-config) | 35 |
| in-memory only code (bitmaps, lists, trees, tables, caches, mballoc, extent status) | 56 |
| platform, I/O manager and device helpers | 20 |
| test programs, test harness and expected output | 16 |
| release notes read as not relevant (v1.02 .. v1.44.2) and before cut-off (v1.36) | 11 |
| UUID, tdb, hashing, SHA, userspace tools (badblocks, fsck, e2freefrag, lsattr, e4defrag) | 36 |
| other (individual reasons) | 58 |

Rows with their own reasons that a person may want to look at:

| Repo | Path | Reason |
|---|---|---|
| e2fsprogs | `tests/` | read by corpus-invariants |
| linux | `fs/ext4/mballoc.h` | in-memory-only: multiblock allocator tunables and in-memory state structs (ext4_free_data, ext4_prealloc_space, ext4_locality_group, ext4_allocation_context, ext4_buddy); on-disk effects are in mballoc.c, which is read |
| e2fsprogs | `debugfs/debugfs.8.in` | manual page for debugfs commands; its statements about logdump, orphan_inodes and journal_open describe command options, covered by the code in logdump.c and journal.c; the lsdel remark is recorded in the ledger file |
| e2fsprogs | `doc/RelNotes/v1.43.7.txt` | error handling, fuzz-hardening and spelling fixes; no on-disk form or default |
| e2fsprogs | `doc/RelNotes/v1.43.8.txt` | byte swapping of newly added superblock fields on big-endian systems, tool fixes and compiler warnings; no on-disk form or default |
| e2fsprogs | `doc/RelNotes/v1.44.2.txt` | e2fsck, e2image and filefrag fixes, xattr sanity checks against crafted images; no on-disk form or default |
| e2fsprogs | `lib/ext2fs/bmove.c` | library routine that relocates blocks to make room for metadata (resize and mke2fs helper); reads and rewrites block pointers through the generic iterator and defines no on-disk form |
| e2fsprogs | `lib/ext2fs/imager.c` | e2image normal-image container (superblock, descriptors, inode tables, bitmaps written as a stream); a tool file format, not an ext4 volume |
| linux | `fs/ext4/extents_status.c` | In-memory per-inode extent status tree, pending-reservation tree and shrinker (the file's own comment: no corresponding on-disk data); the only format-adjacent constant, EXT_MAX_BLOCKS, is covered by EXT4-EXTENTS-018 |
| linux | `fs/ext4/fsync.c` | fsync/fdatasync paths and barrier decisions; runtime behaviour with no new on-disk form |
| linux | `fs/ext4/move_extent.c` | EXT4_IOC_MOVE_EXT online defragmentation: swaps extents between two inodes using ordinary extent forms; its refusal conditions (bigalloc, DAX, data journaling, encrypted, non-extent, quota, swap, suid donor) are ioctl preconditions |
| linux | `fs/readdir.c` | VFS getdents/readdir syscall layer (old_readdir, getdents, getdents64 and their compat twins, iterate_dir, wrap_directory_iterator); read in full. The only on-disk-format-relevant content is verify_dirent_name (EIO for a name of length <= 0 or >= PATH_MAX or containing a slash; a NUL byte in a name ... |
| e2fsprogs | `e2fsck/emptydir.c` | dead code at v1.47.4: add_empty_dirblock and process_empty_dirblock are called nowhere and the file is not in e2fsck/Makefile.in (DIR.log.md, settle) |
| e2fsprogs | `debugfs/extent_inode.c` | debugfs extent-tree editing commands (do_split_node and others): no depth bound or on-disk form of their own beyond the extent cases (EXTENTS.log.md, settle drop of the do_split_node citation) |
| e2fsprogs | `doc/RelNotes/v1.36.txt` | released 2005-02, before the cut-off (e2fsprogs v1.41.3); resize_inode support, e2fsck accounting check, tool options and blkid changes; no case cites it after XATTR-024 dropped its citation (R2-XNS) |

**Features whose on-disk form is not covered** (`not-covered.md`, still true; its anchor and not-relevant counts are out of date, see section 9):

- `dirdata` (incompat 0x1000): Lustre ldiskfs only; mainline refuses to mount it and e2fsprogs cannot set it. FEATURES-013 covers only the flag bit and is retired.
- Compression (incompat 0x1): never supported; flag bit only.
- Snapshot patch (has_snapshot, exclude_bitmap, s_flags 0x10/0x20/0x40, inode flags 0x01000000/0x04000000/0x08000000, `bg_exclude_bitmap`): out-of-tree.
- `btree_dir`, `replica`, `imagic_inodes`, `dir_prealloc`, `lazy_bg`: legacy bits with no implementation.
- Masix, FreeBSD and Lites creator OS inode layouts: Linux never produces or reads them (SUPER-011 covers the value only). Hurd is covered by SUPER-010.
- Pre-fscrypt ext4 encryption modes 2 (AES-256-GCM) and 3 (AES-256-CBC): `fscrypt_valid_enc_modes_v1` rejects them.
- fallocate has no cases of its own: its on-disk results are the extent and hole forms (EXTENTS-013 to -016, BLOCKMAP-017).
- Run-time-only mount options, in-memory enums, output-only tool options and read-only ioctls: no on-disk form.

