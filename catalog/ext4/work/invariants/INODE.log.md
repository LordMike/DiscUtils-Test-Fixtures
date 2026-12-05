# invariants step 2: area INODE

Output: `INODE.jsonl` (48 invariants, 28 strict, 20 lenient), `INODE.map.tsv` (130 rows, 41 set aside). Lint clean.
Scratch scripts: scratchpad subfolder `inv-INODE` (gen.py, map.py). Read cases.jsonl only; IDs as present when read (no applies_to ID was missing).

Sources read: linux v7.3 fs/ext4/inode.c (__ext4_iget, check_igot_inode, __ext4_get_inode_loc*, ext4_inode_csum*, ext4_inode_blocks*),
fs/ext4/ext4.h (is_special_ino, ext4_isize, ext4_get_maxbytes), fs/ext4/block_validity.c, fs/ext4/super.c (root check);
e2fsprogs v1.47.4 e2fsck/problem.c, pass1.c, pass2.c (e2fsck_process_bad_inode), pass4.c, lib/ext2fs/inode.c, csum.c; tests f_* expect files of my rows.
Versions: `since` from git log -S plus git describe --contains (kernel), tag v2.6.28 file contents, and e2fsprogs tag v1.41.3 (2008-10-11, before 2.6.28).

Notes
- Class by kernel when it refuses (001-007, 017, 022-024, 033-041); by e2fsck fix when only the checker notices (008, 013, 014, 019, 020, 045-047 strict because the fix clears
  or deallocates; the rest lenient because the fix rewrites a field or flag).
- 005: kernel verify applies only with metadata_csum and creator OS Linux; e2fsprogs additionally accepts an all-zero base inode.
- 041 is strict as stated: the kernel refuses only when metadata_csum is on; without it the flag is tolerated.
- 022, 024, 033 carry `since` "<= v2.6.28" from the e2fsck problem code at v1.41.3; the kernel check arrived later (cited in source).
- Applies_to_cases includes SYMLINK, CASEFOLD, EAINODE, INLINE, XATTR, HTREE, DIR, BLOCKMAP, JOURNAL cases where the kernel site assigned to INODE enforces a rule on those structures.
- Rules whose reference code sits in other areas but whose list items were assigned to INODE: 036 (CASEFOLD), 037-039 (EAINODE), 040 (INLINE), 041 (HTREE), 033 (XATTR). Other workers may write overlapping records; merge should dedupe.

Class not settled: none. Every class follows a cited kernel refusal or checker fix.

Unresolved / not covered
- Kernel `unexpected bad inode w/o EXT4_IGET_BAD` (check_igot_inode) has no record: make_bad_inode is reached only for inode 5 with a non-file mode, which the lookup path in 001 already refuses.
- 035: no e2fsck counterpart found (checker list empty).
- 023, 039, 040: no e2fsck counterpart found (checker list empty); 023 has no e2fsprogs test in my rows.
- PR_1_INODE_TOOBIG is defined in problem.c only as the PR_LATCH_TOOBIG question; no pass1 call site uses it.
- Break recipes for 045 and 046 need byte edits of extent or block maps; not tried.
