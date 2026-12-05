# JOURNAL fix worker log

Source read: linux v7.3 fs/jbd2/journal.c (journal_tag_bytes, jbd2_journal_set_features, journal_load_superblock, check_available_features), fs/jbd2/recovery.c (wrap), fs/jbd2/commit.c (SAME_UUID), fs/ext4/super.c (ext4_load_journal, ext4_clear_journal_err, data-mode default), ext4_extents.h, journal.rst; e2fsprogs v1.47.4 mkjournal.c, misc/util.c, misc/findsuper.c, debugfs/do_journal.c, debugfs/journal.c, e2fsck/journal.c, RelNotes v1.26/v1.40; git history in both caches.

1. Lint (7 hits): 005, 009, 012, 015, 033, 043, 049 fixed. Also removed unlisted hedges ("check at proof time", "must be checked", "whether v1.47.4 still...") in 006, 008, 024. Lint on patched copy: clean for EXT4-JOURNAL.
2. Notes items:
   - 033 since: v3.5 (8f888ef846d4 first CSUM_V2 commit); v4.4 from the since worker was the predicate-macro cleanup. 052/053 are the 32/64-bit tag-size forms of 033, kept (not duplicates). v2 is a past form: 033 superseded_by 034, 052 -> 035, 053 -> 034; written_by v3.5..v3.16 (db9ee220361d, first in v3.17-rc3, turns v2 into v3).
   - External journal length cap 2^32-1: e2fsprogs-only; kernel s_maxlen is be32 with minimum 1024 check; no case.
   - findsuper.c: its "journal copies" are journalled superblock blocks; no new case, cited from 027.
   - wrap() j_fc_last vs j_last row (ledger 195): left to FASTCOMMIT. 037 notes now state the kernel formula (j_last = s_maxlen - fc blocks).
   - Journal superblock validity rules (v1 with features, nr_users>1 internal, maxlen > file, csum v1 with v2/v3, s_first, s_checksum_type): not cases; left for the invariants merge (not written here). Two rules from retired cases are in JOURNAL.invariant-leads.jsonl.
3. Ledger: 96 (/.journal), 97 (v1 superblock), 101 (csum v2/v3), 103 (EXT4_IOC_CHECKPOINT) verified; 102 (async commit) fixed from "introduction version unknown" to v3.19 (d4f761074353). Rows 98, 181 (default size changes) describe mke2fs defaults, not on-disk forms: no past-form case. Row 175 milestones likewise.
4. Split: 018 narrowed to the minimum journal; NEW-JOURNAL-001 is the maximum size (10,240,000 blocks). 003/004 left as is (each states its block-size threshold).
5. Retired as failure cases: 048, 051 (leads written).
Not settled: 013 `since` "e2fsprogs v1.46.0" for a v2 journal superblock with no features looks late (mkjournal.c writes JBD2_SUPERBLOCK_V2 since the 1.20 era) but I did not trace it; 036 since "<= v2.6.28" holds only as a bound (journal_async_commit is v2.6.25, 818d276ceb83), 014 not linked as a past form of 013 (v1 is still written on request, no last-writer version). Right-hand ledger citations for 014/008 use e2fsprogs-history kind (git describe) as the since-worker pattern for commits.
