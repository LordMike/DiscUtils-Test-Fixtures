# CRYPT wave-2 fix log

Sources: pinned linux v7.3 and e2fsprogs v1.47.4 in the cache; git history via `git log -S` / `git describe --contains` in the cache (Windows mount, slow). Scratch in the scratchpad subfolder `crypt`.

1. Lint: hedges fixed on 006, 016, 019, 020, 028, 030 (see patch). `requires` and `since` lint findings left to the other worker.
2. Notes item NEW-R14-008 (hw-wrapped key identifier, context byte 8): new case NEW-CRYPT-001, since v6.16-rc1 (c07d3aede2b2).
3. Ledger: 23, 26, 28, 29, 30 verified with citations; row 31 split in two (1.46.0 policy check -> 030, 1.46.6 journal check -> 031); added kernel journal-inode refusal (v6.2-rc1), ext4 encryption introduction (v4.1-rc1), hw-wrapped identifier (v6.16-rc1). Row 23: s_encrypt_algos first written by e2fsprogs commits first contained in v1.43-WIP-2015-05-18 (release 1.43.0 per its notes). CRYPT-030 source corrected: the policy-mismatch fix is in the 1.46.0 notes, not 1.46.6.
   Past form: v1 context (005) / v2 context (004) linked by supersedes/superseded_by; v7.3 still writes v1, so written_by.to stays null.
4. Variants/splits: none needed. 007 (pad flags) and 008 (name length ranges) are per-directory, not volume-wide, and their triggers already exercise each value.
5. Duplicates: none named for CRYPT; merged FEATURES-014, INLINE-028, SYMLINK-012/013, XATTR-016 stay as written.
6. Failure cases retired ("failure case: see invariants"): 003, 028, 029, 030, 031; five leads in CRYPT.invariant-leads.jsonl.

Since evidence found (for the since worker, not applied): 002/003 v4.1-rc1 (9bd8212f981e, 6ddb2447846a); 009 DIRECT_KEY and 014 Adiantum v5.0-rc1 (8094c3ceb21a); 013 AES-128-CBC v4.13-rc1 (b7e7cf7a66a2); 015 v6.0-rc1 (6b2a51ff03bf); 016 v6.2-rc1 (e0cefada1383); 004 v2 policy v5.4-rc1 (5dae460c2292); 010 v5.5-rc1 (b103fb7653ff); 011 v5.8-rc1 (e3b1078bedd3); 006 v6.7-rc1 (5b1188847180).
Unresolved: kernel-side introduction of stable_inodes feature bit is v5.5-rc1 (b925acb8f83d) but 012 `since` is e2fsprogs-based; left to the since worker.
