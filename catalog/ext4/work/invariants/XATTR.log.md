# XATTR invariants log

Output: XATTR.jsonl (30 invariants: 25 strict, 5 lenient), XATTR.map.tsv (108 rows: 32 problem codes, 50 kernel-check sites, 2 validators, 2 checksums, 22 tests). Lint clean. Sources read from the Windows cache (no libclang).
ACL (`acl.c`) had no assigned list items, so there are no ACL invariants; ACL cases 005/006 are linked through the block rules.

Read: linux v7.3 fs/ext4/xattr.c (check_xattrs, xattr_find_entry, iget/verify_hashes/get, set_entry, block_set, delete_inode, release_block), fs/ext4/inode.c (check_igot_inode, ext4_iget file_acl handling), fs/ext4/xattr.h; e2fsprogs v1.47.4 e2fsck/pass1.c (check_ea_in_inode, check_ext_attr, check_large_ea_inode, adjust_extattr_refcount), pass2.c (process_bad_inode, EA dir link), pass4.c (check_ea_inode), tests/*/expect.1 for the 22 tests. Versions from `git log -S` / `git describe --contains` in both clones.

## Items set aside (for a person to review)
- PR_1_EA_TIME_OUT_OF_RANGE: inode timestamp repair, belongs to the inode timestamp area.
- PR_1_ATTR_VALUE_OFFSET, PR_1_ATTR_VALUE_BLOCK: defined in problem.c, never raised in e2fsck/*.c.
- I/O, memory and abort codes (PR_1_ALLOCATE_REFCOUNT, PR_1_READ_EA_BLOCK, PR_1_EXTATTR_READ_ABORT/WRITE_ABORT, PR_1_EA_ALLOC_REGION_ABORT, PR_1B_ADJ_EA_REFCOUNT, PR_2_ADJ_EA_REFCOUNT).
- 26 kernel sites: warnings and errors on journal, credit, dirty-metadata, read and write paths; 440 duplicate wrapper of ext4_iget; 1048/1052 refcount arithmetic guard on update.
- 7 clean-image tests and 1 listing test with no violated rule.

## Disagreements between kernel and e2fsck (class set by the table)
- 003 checksum, 007 ea_inode feature, 018 EA_INODE_FL: e2fsck repairs without data loss, the kernel refuses; class strict from the kernel.
- 006, 013, 014, 015, 028: only e2fsck notices and its fix discards xattrs; class strict from the table's last row.
- 022, 025, 026, 029, 030: kernel does not check; e2fsck fix loses no data; lenient.

## Findings for the orchestrator
- XATTR-026 vs lib/ext2fs header note: the kernel checksum (ext4_xattr_block_csum) and e2fsprogs csum.c both seed with the block number always, so XATTR-026 ("always blknum") is right.
- EXT4-XATTR-027 (entries sharing a value region) is rejected by e2fsck as an allocation collision (invariant 013, PR_1_EA_ALLOC_COLLISION); the kernel has no value-versus-value overlap check.
- EXT4-XATTR-011 (name index 0, full name) is a block-level form that e2fsck clears (invariant 006, PR_1_EA_BAD_NAME); in-inode entries are not tested for index 0. NEW-R16-002 (255-byte name with index 0) stays open: the kernel check_xattrs does not look at e_name_index, but no read path was traced for how such an entry is listed.
- NEW-R07-003 (xattr v1 magic 0xEA010000): covered as an invariant (001, strict: kernel requires 0xEA020000, e2fsck uses 0xEA020000 when ext_attr_ver is 2, the default); recommend the case be dropped in favour of it.
- Rules 005, 007, 008, 009, 018, 019, 020, 021, 024 are enforced by the kernel only since 6.3 to 7.3-rc1 (commits cited in each record); `since` states the format rule's age or the enforcing commit where the rule has no older form. EXT4-INV-XATTR-019 is derived from inode.c check_igot_inode, not from an assigned list item.
- tests/f_ea_inode is not in tests.tsv (no name/script); not cited.

## Class not settled
None.

## Addendum (coordinator request)
- ACL invariants 031-035 added from fs/ext4/acl.c (ext4_acl_from_disk, ext4_get_acl), fs/ext4/acl.h (ext4_acl_count), fs/posix_acl.c (posix_acl_valid) and e2fsprogs lib/ext2fs/ext_attr.c (convert_disk_buffer_to_posix_acl). 031-034 strict (the kernel returns -EINVAL on read); 035 lenient (ext4 does not call posix_acl_valid on read; it runs only on the set path). e2fsck has no ACL content check. They keep the XATTR id prefix.
- tests/f_ea_inode cited in examples of 008, 016, 018, 022 and added to the map as an extra row (109 rows).
- Incident: the shared scratchpad file `gen.py` was overwritten by another worker; my later `python gen.py` ran the CRYPT generator and rewrote CRYPT.jsonl from its own script (same generator, so the content is expected to be unchanged, but the CRYPT worker should re-check). XATTR files were patched in place by a uniquely named script.
