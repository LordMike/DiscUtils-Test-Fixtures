# DIR invariants log

Output: DIR.jsonl (39 invariants: 29 strict, 10 lenient), DIR.map.tsv (164 rows, 39 set aside). Lint clean.
Scratch scripts: scratchpad/DIR/gen_a.py, gen_map.py.

## Files read
Linux v7.3: fs/ext4/dir.c, namei.c (dirblock, lookup, rename, rmdir, empty_dir, append), symlink.c, inode.c (ext4_iget parts), super.c (root inode), ext4.h (ext4_dir_rec_len, rec_len helpers, ext4_valid_inum, is_special_ino, htree level), fs/readdir.c (verify_dirent_name), Documentation/filesystems/ext4/directory.rst.
e2fsprogs v1.47.4: e2fsck/pass2.c (check_dot, check_dotdot, check_name, check_filetype, check_dir_block, salvage_directory, allocate_dir_block, process_bad_inode), pass3.c (check_root, check_directory, get_lost_and_found), pass1.c (e2fsck_pass1_check_symlink), rehash.c (duplicate_search_and_fix), problem.h/problem.c; ~35 tests expect.1 files.
Used the Windows cache, not ~/csrc (no libclang scan needed).

## Decisions
- Items 013 and 014 cite fs/readdir.c, which is not under `paths` in sources.json: the paths need fs/readdir.c added (orchestrator).
- `since` for kernel-enforced rules is the release of the first commit with the check message (git log -S, git describe --contains); for checker-only rules the e2fsprogs first commit is dated before v2.6.28 (Dec 2008), so `<= v2.6.28`.
- Rules shared with the HTREE worker are mapped to its ids (HTREE-003, -008, -015, -019) instead of duplicated: PR_2_FEATURE_LARGE_DIRS, dx index checksum and index-vs-leaf sites.
- 034 (lost+found) and 039 (inline symlink) have empty applies_to_cases: no case with a prefix of this area covers them (SPECIALINO and INLINE cases do).
- PR_2_FILENAME_LONG is set aside: no fix_problem call raises it.
- Examples: a test is cited only where its expect output shows the problem message; PR_2_DIR_CORRUPTED tests are listed for each of 001-004 (the message does not say which sub-check fired). Rows 019, 020, 022, 023, 024-027, 032, 036, 038 have no example in this area's tests.
- Map rows for f_bigalloc_badinode and f_quota_deallocate_inode name 035, 036 by the "Symlink is invalid" message only; the image was not opened.

## Class not settled
None. Classes where kernel and e2fsck disagree follow the kernel (028, 029, 023) per the skill table; 011, 016, 017, 019, 037-039 are checker-only rules classed strict because the fix discards data.
