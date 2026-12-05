# FASTCOMMIT wave 2 log
Sources read: fs/jbd2/journal.c, recovery.c, include/linux/jbd2.h, fs/ext4/fast_commit.c/.h, super.c (fc option paths), journal.rst, super.rst; e2fsprogs e2fsck/recovery.c, e2fsck/journal.c, lib/ext2fs/mkjournal.c, debugfs/logdump.c, RelNotes v1.46.0, ext4.5.in. Version lookups by git log -S / describe --contains in the cache.

1. Lint: only 003 hedge ("may") plus forecast wording in 023/024/025 notes: fixed.
2. Notes item R05 (wrap): settled. Kernel wrapped at j_fc_last v5.10..v6.5, j_last since 2dfba3bb40ad (v6.6-rc1); e2fsck v1.47.4 still j_fc_last; the writer wraps at j_last. Ledger row replaced (shared with EXT4-JOURNAL-037; JOURNAL worker may replace same row).
3. Ledger: 5 rows verified (fast_commit availability, s_num_fc_blks, geometry, mark_journal_empty, wrap), 2 rows added (block filling rule, inline INODE tag). Rows left to the STATE worker: EXT4-STATE-013 (e2fsck FC_REPLAY), EXT4-STATE-014/015 (shutdown).
4. Splits: 018 -> inode-size variants + new inline-data INODE case; 019 -> min (019) + max (NEW-003); 020 -> missing TAIL only, crc/tid mismatch to invariant leads. 018 basis changed to observed (journal.rst has no INODE row).
5. Past form: NEW-002 (pre-v6.2 block filling, written v5.10..v6.1), linked to 009 via supersedes/superseded_by.
6. No duplicates; no retirements. 023 stays not-relevant.
Not covered: v5.10-rc1 fixed 256-block area (before e029c5f27987) is an rc-only form, no case. since for 001-021 left to the since worker. 005 kernel-quiet vs e2fsck -EINVAL belongs to invariants.
Scratch: scratchpad/FASTCOMMIT/.
