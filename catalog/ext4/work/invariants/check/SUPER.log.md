# inv-check SUPER log

48 packets, 48 lines written (`SUPER.jsonl`). Sources read: linux v7.3 fs/ext4 super.c, mmp.c, resize.c, ioctl.c, balloc.c (one line); e2fsprogs v1.47.4 e2fsck/super.c, unix.c, problem.c, lib/ext2fs/openfs.c, mmp.c, csum.c.

Class rule applied: strict if the kernel refuses/remounts read-only/errors on the read or mount path, or e2fsck's fix discards data. `refuse-rw-only`, write/alloc-path-only and none-on-read kernel behaviour follow the e2fsck action; `report-only` (e2fsck aborts, no fix, nothing discarded) and `none` are recorded lenient there.

Open points for the orchestrator:
- Class of `report-only` e2fsck with a tolerant kernel (SUPER-013, 025, 026, 028) is a reading, not stated in the table. Recorded lenient (no fix discards data).
- SUPER-022: kernel continues the mount read-only (`remount-ro`, strict by the table), though a read-only mount behaves the same either way.
- SUPER-010: kernel refuses only first_data_block 0 with 1 KiB blocks; e2fsck aborts on both directions.
- SUPER-009: kernel refuses `first_data_block >= blocks_count`; e2fsck uses `>` and libext2fs open `>=`.
- SUPER-039: kernel accepts `mmp_block == first_data_block`; libext2fs `ext2fs_mmp_read` rejects it.
- SUPER-011: kernel check applies only when the device size is known (non-zero).
- SUPER-007/038: e2fsck sees them only after retrying open with `EXT2_FLAG_IGNORE_SB_ERRORS`.
- SUPER-032: e2fsck falls back to backup superblocks; recorded report-only (the cited problem code has no fix).
- SUPER-045, 044, 046, 027, 033, 035, 048, 049: no e2fsck site found/cited (recorded `none`); not searched exhaustively beyond greps for the field names.
- SUPER-049: -E2BIG return of `strscpy_pad` on a missing NUL is taken from the call site's `< 0` test; the lib implementation file was not in the cache tree read.
- SUPER-018: no kernel site tests inode 7 outside resize.c (grep of `EXT4_RESIZE_INO`).
