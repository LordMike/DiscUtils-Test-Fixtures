# INODE fix worker log (INODE, IFLAGS, TIME, OWNER, SPECIALINO, SPECIAL, LINKS, PROJECT; 139 cases)

Method: lint list for my IDs, plus a second regex pass for hedges the lint misses (not verified, prove, hypothesis, whether, from-memory, likely, may); git log -S / git describe --contains in the pinned linux and e2fsprogs clones; RelNotes. Patch: INODE.patch.jsonl (64 ops: set/append/new/retire). Self-check: patch applied to a scratch copy; lint reports no hits for my IDs (the only remaining hit in the copy is EXT4-SUPER-045, not mine).

## Lint fixes
- IFLAGS-016, -019; INODE-002, -003, -011, -015, -020, -023, -024, -028, -033; LINKS-007; OWNER-008; PROJECT-003, -007, -008, -009; SPECIAL-013; SPECIALINO-002, -005, -006; TIME-003, -012, -025, -026: hedges and "unknown" values removed; version claims moved to commit citations (see below) or dropped.
- PROJECT-008: the claim that pre-1.43.6 mke2fs allowed 128-byte inodes with project is not in RelNotes v1.43.6 (it only says mke2fs now fails and tune2fs refuses); removed. Forecast "likely could-not-trigger" removed.
- PROJECT-009: statement now says what tune2fs handle_quota_options does (remove quota inode, clear feature) and that it has no i_projid rewrite.
- TIME-026: the macro really stores `sec & 0xfffffff` (lib/ext2fs/ext2fs.h v1.47.4); the "hypothesis" wording was replaced by the statement of the macro. Status stays hypothesis (proof is Phase 2).

## Wave-2 notes items
- NEW-R08-003 (bad blocks inode block outside fs) = EXT4-SPECIALINO-026: retired as failure case; rule in INODE.invariant-leads.jsonl. SPECIALINO-002 interacts_with names it: merge removes it.
- NEW-R02-001/002 (big-endian) and NEW-R08-001/002 (dx_entry mask) belong to SUPER/BITMAPS/HTREE, not touched.
- INV-HTREE-022/023 vs INODE worker overlap and INV-DIR-034/-039 links: invariants merge; I found no INODE-prefixed case on the casefold flag rules.
- 1.45.3 / other items with other owners: not touched.

## Ledger rows (16 in INODE.ledger.jsonl, matched by exact `what`)
Verified with version-naming citations: 0x800 ECOMPR->ENCRYPT (3edc18d84540 v4.0-rc1); data=journal row (forecast "scheduled for 2028" removed; row now states the v7.3 deprecation notice); EOFBLOCKS (c8d46e41bc74 v2.6.34-rc1, removed 4337ecd1fe99 v5.7-rc1); default inode size (RelNotes v1.40.5 and v1.46.4; "from-memory 1.43" removed); extra_isize 28->32 (8b4953e13f4c v4.4-rc1, e2fsprogs 080e09b4 v1.43); tune2fs -I (64d588cf v1.41); i_version (25ec56b51825 v2.6.25-rc1, 1ff20307393e v6.1-rc1); root_owner/root_perms (dc9cc7006a61 v1.42.8, 62da986682d4 v1.47.1); quota/project row (7c319d328505 v3.6-rc1, 040cb3786d9b v4.5-rc1; also replaced by the QUOTA worker: dedupe at merge); device numbers (both forms present in fs/ext3/inode.c at 1da177e4c3f4, <= v2.6.12); crtime/nsec fields (ef7f38359ea8 v2.6.23-rc1) and s_*_hi (6a0678a79bb3 v4.19-rc1); negative-epoch row (a4dad1ae24f8 v4.4-rc5, cd2d99229dc9 v5.4-rc1, RelNotes v1.43.2); ext2fs_inode_xtime_set (ca8bc9240a00 v1.47.1); fuse2fs "kernel 3.14?" row (settled from the kernel history); ext4.5.in large_file row (KERNEL SUPPORT table: kernel 2.2.0).
Dropped (new status value `dropped` with `drop_reason`; merge must accept it): debugfs list_deleted_inodes manual row (no version anywhere in the pinned sources).

## Past forms added
- NEW-INODE-001: root directory owned by the mke2fs invoker (e2fsprogs v1.07 to v1.42.7); EXT4-OWNER-008 supersedes it.
- Links added on existing cases: INODE-003 (extra_isize 28, to kernel v4.3) <- INODE-002; TIME-015 (epoch 3 pre-1970, to kernel v4.3) <- TIME-013. IFLAGS-016 carries written_by 2.6.34..5.6 (no separate current-form case: v7.3 never sets the flag).

## Variants and splits
- INODE-004: variants inode size 512/1024/2048.
- TIME-017 (i_extra_isize 8 or 12) split: TIME-017 keeps 8, NEW-INODE-002 is 12 (feature EXT4-TIME; the merge assigns the ID in the TIME numbering; the NEW id prefix is the area group, per the brief).

## Not settled
- The SPECIALINO-006 written_by.to (v1.45.4) assumes v1.45.4 is the release before v1.45.5; RelNotes text does not name earlier releases' behaviour.
- since values on TIME-001..003/019/020 (v6.6, ctime accessor commit) look like since-worker output for a different feature; left to the since worker.
- No duplicates were found between my cases and large_dir/journal-csum cases (none of my IDs overlap those notes).
