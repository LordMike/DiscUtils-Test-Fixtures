# XATTR wave-2 fix log (XATTR, EAINODE, ACL: 46 cases)

Scratch files: scratchpad `xattr-wave2/` (build.py, led.py, apply.py). Sources read from the cache checkouts at v7.3 and v1.47.4 (git history used for version citations).

## Lint
Hedges were in EAINODE-008, EAINODE-009, XATTR-009, XATTR-014 (name), XATTR-027. XATTR-011 had an "Unverified:" note. All rewritten from source; self-check lint on the patched copy is clean for these IDs (only `since` and `requires` findings remain, owned by the other worker). ACL cases had no hedges.

## Notes items
- XATTR-026 vs ext2_ext_attr.h: no change; the invariants worker settled it (seed is the block number). Item closed.
- NEW-R07-003 / XATTR-028 (v1 magic): retired as failure case; lead written (covered by EXT4-INV-XATTR-001).
- XATTR-025: citation already names fs/xattr.c xattr_permission; link to XATTR-030 kept.
- NEW-R16-002 (255-byte name with no prefix): settled. Kernel cannot write index 0 (xattr_resolve_name returns EOPNOTSUPP without a handler), so a kernel-written stored name is at most 255 minus the prefix length. ext2fs_xattr_set has no name-length check. XATTR-029 notes rewritten.
- XATTR-027 (shared value region): retired as failure case; e2fsck reports PR_1_EA_ALLOC_COLLISION, kernel has no value-vs-value check, doc says sharing is allowed. Lead written.
- XATTR-011 (index 0): kept as a case. ext2fs_xattr_set writes it; e2fsck (ea_ver 2) flags it in a block (PR_1_EA_BAD_NAME), kernel lists skip it. Lead written for the invariant.
- NEW-R10-001 (fast symlink with xattr block, e2fsprogs version): not settled here; the case content is merged into XATTR-024, whose notes now carry the kernel fact (b4cc4a407726, v6.17-rc3). The e2fsprogs version of the valid_blk.c branch is left to the SYMLINK worker.

## Ledger rows
Verified: EA inode Lustre-era form (rows 42; v4.13-rc1 dec214d00e0d, v4.14-rc1 a6d05676047e), index docs (86; v3.10-rc1, v2.6.19-rc2, v4.8-rc5), fast symlink with ea_inode (146; v6.17-rc3), signed-char hash (157; v6.2-rc1/rc5, e2fsprogs 1.46.6), v1 magic rows (193, 196; rewritten into two verified facts: e2fsprogs 1.28 introduced the v2 constant; no writer of 0xEA010000 in pinned histories). Added: kernel ea_inode v4.13-rc1, Hurd gnu. namespace v5.8-rc2 / v4.8-rc5. None dropped.
Not settled: last release that wrote the v1 magic (no source in the pinned histories; ledger row says so).

## Past forms and splits
- Past form links: EAINODE-009 (Lustre back-pointer) <-> EAINODE-003; XATTR-010 (signed hash, written_by.to v6.1) <-> XATTR-008. No new past-form cases were needed.
- Splits: EAINODE-004 -> + NEW-EAINODE-001; XATTR-007 -> + NEW-XATTR-002; XATTR-018 -> + NEW-XATTR-001.
- Variants: EAINODE-004 and NEW-EAINODE-001 and XATTR-019 (block size 1024/4096); XATTR-024 (block versus cluster charge).
- No duplicates named for this group.
- Note: EAINODE-009 `since` and XATTR-010 `since` text are in the other worker's fields; XATTR-010's current `since` text describes the accept-both change, not the signed form.
