# Settle log: group EXTINL (areas extents, inline)

Inputs: work/check/extents.jsonl (231 citations), work/check/inline.jsonl (127), the two packets (41 + 30 cases), inline.log.md,
dispatch-queue.md and wave2-notes.md lines naming these IDs. Source cache: linux v7.3, e2fsprogs v1.47.4 (history with tags),
read from the Windows cache; no WSL copy used. Output: work/settle/EXTINL.patch.jsonl (54 ops: 53 set, 1 new; 0 append, 0 retire).
Self-check: patch applied to a scratch copy, lint-catalog.py on the copy: 0 problems; supersedes links reciprocal.

## Fixed

found false (rule 1)
- EXTENTS-018 #1: `EXT_MAX_BLOCKS` is in ext4.h (already cited as #5); dropped #1.
- EXTENTS-030 #1: `EXT4_EXT_ZERO_LEN` is gone at v7.3; replaced by introducing commit 3977c965ec35 (v2.6.26-rc1). Past-form v2.6.28 source stays as cite 3.
- INLINE-015 #0: adjustment is in `ext4_file_getattr`; ref corrected.

states contradicts / citation does not show the claim (rules 1-2)
- EXTENTS-002 (RelNotes 1.37, 1.40 name only the experimental format and the flag), EXTENTS-020 (RelNotes 1.42.12 is a fix release), EXTENTS-035/036 (bigalloc.rst
  has no extent-level rules): citations dropped, claims stand on code citations.
- EXTENTS-008, -034: debugfs `do_split_node` states no depth bound; dropped (034 gets the e2fsck depth bound cite).
- EXTENTS-013: debugfs prints "Uninit", not "unwritten"; ref reworded.
- EXTENTS-006: wording "kernel checks first-entry equality" fixed: `ext4_valid_extent_entries` compares the first entry of a non-root node with the parent's
  `ei_block` (9c6e07191379, v5.16-rc1); also rejects overlapping extents. Cite added.
- EXTENTS-020, -035 doc/code: bigalloc.rst (2015-05 text) says the extent-tree patchset had not landed; code does cluster-granular allocation. Written into 020 notes; code followed.
- INLINE-024: call site is `ext4_init_new_dir` in namei.c; ref reworded. INLINE-019: e2fsck `inline_data_size & 3` cite added for the multiple-of-4 statement.
- Duplicate citations dropped: EXTENTS-022 (#6), INLINE-001 (#5), -012 (#2), -030 (#4, #5), -031 (#5), -033 (#3).
- Stale ids of merged cases (no record exists) turned into "Also covers:": EXTENTS-005, -018, -020, INLINE-014, -030, -031, -033.

version claims (rule 3)
- EXTENTS-027/028/029: `since` "<= v2.6.28" and written_by.from v3.7-rc1 disagreed, and both overlapped the past form EXTENTS-030 (7 blocks, v2.6.26 to v3.6).
  67a5da564f97 (v3.7-rc1) converted the KiB tunable with the wrong shift (0 blocks at every block size); 4f42f80a8f08 (v3.9-rc4, Cc stable) fixed it. since and
  written_by.from set to v3.9. 030 stays the past form of 027 (only 027 can carry the link; 028/029 notes point to 030).
- EXTENTS-030: notes now give the end of the form (v3.6), the beyond-i_size behaviour before 21ca087a3891 (v2.6.35-rc1), and the v3.7/v3.8 gap (only the split-failure fallback, EXTENTS-032).
- INLINE-030: since "e2fsprogs v1.43" contradicted its own past form INLINE-035 (v1.43 to v1.43.9, no system.data). 198a2d0a is first contained in v1.44.0 (not in v1.43.9: checked with merge-base).
  since and written_by.from set to 1.44.0.
- INLINE-018: written only by debugfs `feature inline_data`; the name entered lib/e2p/feature.c in 660b4c3b (v1.42.3~8) and debugfs `feature` exists at the v1.42.3 tag. since "v3.8" (a kernel
  version, which never enables the bit) replaced by "e2fsprogs v1.42.3", written_by.from 1.42.3.
- EXTENTS-019: citation 2 shows the first commit used the mount option for every inode; v2.6.28 form (option plus S_ISDIR/S_ISREG/S_ISLNK) cited, so "<= v2.6.28" stands.
- EXTENTS-032: written_by.from "<= v2.6.28" agrees with since; v2.6.28 fallback form added to notes (citations 5-7 show it).
- EXTENTS-005: written_by.from e2fsprogs 1.43 gets a citation naming the release (RelNotes v1.43.0); kernel side v3.5 stays as since.

## New past form
- NEW-SETTLE-EXTINL-001 (feature EXT4-INLINE): truncate beyond the inline capacity before ed9356a30e59 left INLINE_DATA_FL set with i_size above the inline area. since v3.8 (setattr of 67cf5b09a46f has
  no inline handling), written_by to v6.19 (setattr unchanged at v6.19, fixed in v7.0-rc6). INLINE-012 `supersedes` it; it is `superseded_by` INLINE-012.

## Agree (no change)
EXTENTS-001, EXTENTS-003, EXTENTS-004, EXTENTS-007, EXTENTS-009, EXTENTS-010, EXTENTS-011, EXTENTS-012, EXTENTS-014, EXTENTS-015, EXTENTS-016, EXTENTS-017, EXTENTS-021, EXTENTS-023, EXTENTS-024, EXTENTS-025, EXTENTS-026, EXTENTS-031, EXTENTS-033, SPARSE-001, SPARSE-002, SPARSE-003, SPARSE-004, SPARSE-005, INLINE-002, INLINE-003, INLINE-004, INLINE-005, INLINE-006, INLINE-007, INLINE-008, INLINE-009, INLINE-010, INLINE-011, INLINE-013, INLINE-016, INLINE-017, INLINE-020, INLINE-021, INLINE-022, INLINE-023, INLINE-025, INLINE-026, INLINE-035

## Version-dependent (kernel vs e2fsprogs, or between releases)
- EXTENTS-005: kernel verifies/writes the tail from v3.5 (7ac5990d5a3e, e93376c20b70); e2fsprogs formats metadata_csum from 1.43.
- EXTENTS-018: `EXT4_MAX_LOGICAL_BLOCK` 0xFFFFFFFF (bcd8e91f98c1, v4.19-rc5) to 0xFFFFFFFE (175efa81feb8, v5.8-rc1); the file size limit lost block 2^32-1 in f17722f917b2 (v3.0-rc5). e2fsprogs allows end 2^32-1.
- EXTENTS-019: extents flag under mount option `extents` (v2.6.19 all inodes; v2.6.28 dir/reg/symlink) vs the feature (v7.3).
- EXTENTS-020, -035, -036: e2fsprogs 1.42 (2011-11-29) writes bigalloc first; kernel read/write mount 6f16b60690ba (v3.2-rc1).
- EXTENTS-023: mk_hugefiles is e2fsprogs only (1.42.10).
- EXTENTS-027/028/029/030/032: zero-fill thresholds: 7 blocks v2.6.26 to v3.6 (beyond-i_size zero-fill until v2.6.34), none by threshold v3.7 to v3.9-rc3, 32 KiB from v3.9, fallback v2.6.28 / v3.0 / refactor a985e07c2645 (v7.0).
- EXTENTS-031: written-to-unwritten zero-out fallback only from a985e07c2645 (v7.0-rc1).
- EXTENTS-008, -034: depth cap 5 only from bc890a602471 (v4.18-rc4); e2fsck bound is block-size dependent (`ext2fs_max_extent_depth`).
- INLINE-001, -026, -030, -031, -035: inline_data formatting and symlink/dir creation by e2fsprogs 1.43 (symlink with empty system.data from 1.44.0); the kernel never writes inline symlinks.
- INLINE-008: e2fsprogs `create_inode` sets the flag on every regular file when the feature is on (so empty files carry it); the kernel creates the on-disk form on first write or truncate (INLINE-009).
- INLINE-012 / NEW-SETTLE-EXTINL-001: v7.0 conversion on truncate; earlier kernels left the inconsistent state.
- INLINE-018: debugfs v1.42.3 writes the form; kernel v3.8 never does.

## For the user
- NEW-SETTLE-EXTINL-001 records a state the kernel wrote until v6.19 and the commit message of the fix calls inconsistent (BUG_ON path). It is kept as a past-form feature case under rule 3; a person may
  prefer to treat it as an invariant (failure case) instead.
- EXTENTS-027/028/029 `since` changed from "<= v2.6.28" to v3.9: this treats the 7-block and the 32 KiB thresholds as two forms (as the existing 027/030 supersedes link does). If a threshold is not
  a form, 030 should be folded into 027 with since "<= v2.6.28" instead. Evidence: 3977c965ec35 (v2.6.26-rc1) 7 blocks; 67a5da564f97 (v3.7-rc1) KiB tunable with 0-block shift; 4f42f80a8f08 (v3.9-rc4) fix.
- EXTENTS-034 `since` stays v4.18 (cap introduced); the shape of a depth-5 tree is writable by any kernel since v2.6.19 (no cap), so a person may want since "<= v2.6.28" with the cap in notes.
- Not changed, no decision taken: EXTENTS-028 / INLINE-008 wording in dispatch-queue.md concern invariant classes (invariants step), not these case records.
