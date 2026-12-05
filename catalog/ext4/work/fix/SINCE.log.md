# SINCE2: review of macro/field/struct first-pass `since` rows, free-text `since` values, tool-vs-kernel cases

Files: work/since/review2.jsonl (249 rows: 183 change, 66 accept), work/fix/SINCE.patch.jsonl (363 ops: set + append source).
Scratch: scratchpad SINCE2/ (lk.py lookup helper, gen.py generator with the decision table).
Rule used: since = the first release (kernel or tool) that writes the form on disk; both sides named in the `why`; a version older than
the cut-off (kernel v2.6.28, e2fsprogs v1.41.3) is written "<= v2.6.28" with a citation at the v2.6.28 tag or a pre-cut-off commit.

Population: 169 macro/field/struct rows after the cut-off that review.jsonl did not cover; ~100 free-text sinces ("e2fsprogs 1.43.0 (tools)",
"v5.2-rc1", "Linux 5.15"); cases naming an e2fsprogs release for a kernel feature; the coordinator items.

Patterns found: reservation commits (EA_INODE v2.6.34, DIRDATA, ENCRYPT v4.0, large_dir v3.3, project v4.4, XATTR_INDEX_HURD v4.8, ext4 quota v3.0);
later refactors (ctime accessors v6.6, EXT4_INODE_HAS_XATTR_SPACE v6.0, fscrypt v2 rename v5.4, quota file move v2.6.30, unicode API v5.17);
doc-only commits (v5.19 3103084afcf2); forms that ext2/ext3 already had (clamp). Inline-data forms the kernel writes are v3.8 (the e2fsprogs 1.43 text was the tool release).
Tool-only forms stay at the e2fsprogs release (inline symlinks, mke2fs root dir, inline_data feature bit, e2fsck checks).

Moved by more than one release: see the summary returned to the coordinator (54 rows).

Coordinator items applied: EXTENTS-032 v3.0 (47ea3bb59cf4; EXTENTS-027..029 and -031 follow the same code path and also went to v3.0 - unchecked for the 3.0-specific
threshold of 027..029, flagged below); EXTENTS-005 v3.5; INLINE-012 v7.0; INLINE-014/016/017/018 v3.8; XATTR-010 "<= v2.6.28" (signed-char hash is the original
ext3 xattr hash, present at v2.6.28 xattr.c); TIME-001/002 "<= v2.6.28" (4d7bf11d649c, signed cast, v2.6.22 per the commit date; not run through krel),
TIME-003 v5.4, TIME-011/019/020/023 "<= v2.6.28"; GROUPS-023 e2fsprogs v1.42.10 (as instructed, no new citation: the ledger work holds it);
JOURNAL-013 "<= v2.6.28" (journal sb v2 present in jbd2 at v2.6.28; the e2fsprogs v1.46.0 value was a constant rename); JOURNAL-036 kept, citation 818d276ceb83 (v2.6.25) appended.
Not emitted (area patches own them): ORPHAN-010, GROUPS-005/006/007/018, FEATURES-006/007/011, SUPER-034/065, JOURNAL-033, VERITY-001.
CSUM-007/008, MMP-011, DIR-006, EXTENTS-005, HTREE-019, XATTR-026: set to v3.5 (e93376c20b70 adds metadata_csum to the supported features).

Not settled / weak (left as they were, or best reading; please recheck):
- EXTENTS-018 (EXT4_MAX_LOGICAL_BLOCK, v4.19): the form (last logical block 0xFFFFFFFE) may predate the v4.19 overflow fix; not traced.
- SYMLINK-011 (v2.6.35): origin is "older kernel"; first-pass hit was an unrelated flag commit; needs the commit that began clearing EXTENTS_FL on fast symlinks.
- SUPER-054 (v3.2, s_overhead_clusters = 0): the field existed earlier as s_overhead_blocks; not traced in ext4.h.
- EXTENTS-027..029: set to v3.0 on the shared EXT4_EXT_MAY_ZEROOUT path; the "zero-out when allocated <= 8 blocks" threshold itself was not traced (EXT4_EXT_ZERO_LEN exists at v2.6.28, so these may clamp).
- CASEFOLD-005 (CASEFOLD_FL inheritance) and CASEFOLD-007 set to v5.2 from b886ee3e778e; inheritance mask in that commit not opened.
- CASEFOLD-004/006/011: kernel v5.2 chosen over e2fsprogs 1.45.1 (chattr +F sets only the flag; names in the directory come from the kernel).
- CASEFOLD-015/016/017/019: e2fsprogs v1.45.7 (61421ee5) chosen over kernel v5.13 (471fbbea7ff7); the RelNotes v1.45.7 remark "kernel v5.5" is not what the commits show.
- QUOTA-001..003: e2fsprogs v1.42; kernel hidden-quota support (v3.6) not looked up.
- SYMLINK-003 and the remaining free-text rows normalised only (e2fsprogs 1.43.0 -> "e2fsprogs v1.43") without re-deriving.
- CRYPT-020/022: set to v4.1 on the strength of the first encryption commit 9bd8212f981e; I did not open the filename-encryption or inline-exclusion code.
- Accepted/normalised rows keep their existing citations; free-text rows converted to a release carry no new citation unless the op appends one.
