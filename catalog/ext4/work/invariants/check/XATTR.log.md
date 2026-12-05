# inv-check XATTR log

34 packets, 34 lines (`XATTR.jsonl`). Sources: linux v7.3 fs/ext4 xattr.c, inode.c (check_igot_inode, ext4_iget_extra_inode), inline.c, acl.c, posix_acl.c; e2fsprogs v1.47.4 e2fsck pass1.c, pass2.c, pass4.c, problem.c, lib/ext2fs/ext_attr.c. Read from the Windows cache (no libclang).

Class rule: kernel -EFSCORRUPTED/-EFSBADCRC on the read path = strict; none-on-read follows e2fsck (discards = strict, no loss = lenient).

Open points:
- XATTR-031..034: kernel returns -EINVAL (ACL does not load), not -EFSCORRUPTED. Recorded `error-return`, strict (literal table); a reading, not stated.
- XATTR-010: kernel logs via `ext4_warning_inode` but still returns -EFSCORRUPTED.
- XATTR-026: kernel does not test the mode on the xattr path; lenient.
- XATTR-030: kernel path recorded `write` (refcount used only on release/modify).
- XATTR-021: e2fsck site is the generic pass 4 link-count fix (PR_4_BAD_REF_COUNT); no EA-inode-specific i_links_count code.
- No e2fsck site (`none`): 005, 017, 019, 020, 023, 031-035. Searched e2fsck pass1/2/4 for EA_INODE_FL and e_name_len, e2fsck/*.c for ACL names.
- XATTR-001: the neighbouring `ext4_iget` test of the `i_file_acl` range is a different check (bad block number).
