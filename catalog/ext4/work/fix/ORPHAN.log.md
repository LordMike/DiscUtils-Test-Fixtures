# ORPHAN fix worker log (written by the orchestrator from the worker's report; worker wrote no log)

See also ORPHAN.findings.md (first worker, ran out of context).
- Patch: 30 ops (26 set/append, 1 new NEW-ORPHAN-001, 2 retire: ORPHAN-007, ORPHAN-020 as failure cases, 3 invariant leads).
- Corrections: ORPHAN-004 (rmdir keeps i_disksize and block map on disk); ORPHAN-005 (symlink orphaned only on err_drop_inode path; evict clears i_data/i_size); ORPHAN-010/011 sizing from unparenthesised e2fsprogs macros (large-fs default 2 blocks, request over 8 MiB cut to 8 blocks; derived, not run); ORPHAN-012 checksum covers the physical block number.
- Versions: mke2fs no cap v1.47.0..v1.47.3, cap and new sizing v1.47.4 (6f03c698); kernel limit none before v6.18-rc1, 8 MiB (0a6ce20c1564, v6.18-rc1), 512 blocks (7c11c56eb32e, v6.19-rc1).
- Past form NEW-ORPHAN-001: v1.47.0..v1.47.3 default sizing, written_by.to 1.47.3; ORPHAN-010 supersedes it. ORPHAN-010 since set to e2fsprogs 1.47.4.
- Ledger: rows 108, 110, 111, 112, 113 verified; one row added (1.47.4 default size change); none dropped.
- Not settled: INV-ORPHAN record giving the 512-block cap as 6.18 (should be v6.19-rc1); sizing to confirm by running mke2fs in Phase 2.
