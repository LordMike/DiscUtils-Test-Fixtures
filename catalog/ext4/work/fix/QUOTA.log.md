# QUOTA wave-2 fix log
Scratch files in the scratchpad subfolder `QUOTA`; no cases.jsonl write.
- Lint: QUOTA-001/002/003 "unknown" wording removed (notes rewritten). Remaining lint lines for QUOTA are `requires`/`excludes` free text and missing `since`, owned by the other worker.
- QUOTA-001: kernel first-support version found: commit 7c319d328505, first in v3.6-rc1 (git describe --contains); added as source.
- QUOTA-004: variants for the three per-type header magics.
- QUOTA-005: kernel depth confirmed from include/linux/dqblk_qtree.h (in the cache): 256 refs per 1 KiB block, depth 4.
- QUOTA-008: forecast removed; source shows qtree_release_dquot deletes entries with DQ_FAKE_B and zero usage, freed blocks go to dqi_free_blk.
- QUOTA-016: forecast removed; tune2fs reads limits and writes inode 3/4, no ext2fs_unlink in tune2fs.c or mkquota.c.
- QUOTA-018: retired as failure case (INV-QUOTA-016 covers it); lead written.
- NEW-R05-003: QUOTA-001 already `supersedes` QUOTA-019 and 019 has `superseded_by` QUOTA-001; nothing to add.
- Ledger: 3 rows verified (3.6/4.5 row with commits 7c319d328505 v3.6-rc1 and 040cb3786d9b v4.5-rc1; vfsv1-only hidden file row, citing the first kernel's QFMT_VFS_V1 call; vfsold row, Kconfig names 2.4.22). The 3.6/4.5 row also covers PROJECT-001: the PROJECT worker may emit the same row.
- No new past-form cases needed (vfsold = 015, vfsv0 = 013, past visible-inode form = 019 already exist).
- Not settled: nothing in the QUOTA cases. Invariant-side items (INV-004 directory-typed inode, INV-005) belong to the invariants unit.
