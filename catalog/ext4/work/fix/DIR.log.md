# DIR fix worker (DIR, NAMES, SYMLINK)

Patch: 59 ops (see summary). Self-check: patch applied to a scratch copy, lint reports nothing for DIR/NAMES/SYMLINK/NEW-DIR.

- Lint: DIR-003/006/007/013/014/020, NAMES-002/011/016, SYMLINK-011 reworded or removed.
- Retired as failure cases (leads in DIR.invariant-leads.jsonl): DIR-012, DIR-013, DIR-020, SYMLINK-011. SYMLINK-011: the kernel clears EXTENTS_FL on fast symlinks since e65187e6d0d5 (v2.6.26-rc1, same commit that added extents for normal symlinks); the e2fsprogs test (205372e2, 2008-03-24) predates it; no release shown to write the form. Its `since` was also set to "<= v2.6.28" (old v2.6.35 named a flag-accessor conversion).
- Past forms: NEW-DIR-002 (DIR-007, kernels <= v5.12, 6c0912739699 in v5.13-rc1), NEW-DIR-003 (DIR-008, same), NEW-DIR-004 (DIR-005, e2fsck -D empty trailing entry, last written by e2fsprogs 1.29, fixed in E2FSPROGS-1_30 by fe5b72d1). DIR-007 and DIR-008 `since` set to v5.13-rc1 (the zeroed-gap form); conflicts with the since worker possible: keep the v5.13-rc1 values.
- NAMES-015 unfolded: NEW-DIR-001 (wants id EXT4-NAMES-015 / next NAMES id, feature EXT4-NAMES), variants signed/unsigned, since v2.6.29-rc1 (f99b25897a86). SUPER-019 notes/trigger/proof and SUPER-020/021 trigger/proof had the NAMES-015 text removed: may collide with the SUPER fix worker's sets on those fields; the removal is the intended end state.
- NAMES-006/007: trigger said "casefold directory" while the effect is byte-exact names; trigger fixed (no casefold flag). SYMLINK-005: variants block size 1024/2048/4096.
- SYMLINK-003: `since` was "e2fsprogs 1.43.0 (tools)" with no citation, set to "<= v2.6.28" (e65187e6d0d5, v2.6.26-rc1); bogus written_by.option cleared.
- SYMLINK-015 e2fsprogs version (coordinator item): valid_blk.c EA-block branch is 0684a4f3 (2002-08-17), first release E2FSPROGS-1_28; in notes, source and a new ledger row. SYMLINK-010: kernel i_size test for all ea_inode filesystems from v6.17-rc3 (b4cc4a407726).
- Ledger: 8 rows replaced to verified (DIR-007, DIR-015 text, NAMES-001, SYMLINK-010, SYMLINK-011, DIR-009, inline-symlink creation removed in v5.19-rc1 (6493792d3299), names SUPER-019/020), 1 added. Row 39 (DIR-006/DIR-014): not replaced, HTREE's verified citation (v3.5-rc1, e2fsprogs 1.43.0) stands. DIR-006 got two source citations only.
- Not touched (not mine): superblock default-revision row, SPECIAL-001/003/004 row, DIR-001..003 verified row.
- Unresolved: none for my cases. DIR-016 / SYMLINK-006..009,012,013 and NAMES-018 were already removed as duplicates.
