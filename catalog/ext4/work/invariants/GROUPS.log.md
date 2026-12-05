# GROUPS invariants log

- 37 invariants (EXT4-INV-GROUPS-001..037): strict 16, lenient 21. 263 rows of assign.tsv mapped: 137 to invariants, 126 set aside (reasons in GROUPS.map.tsv). Lint clean.
- Generator: scratchpad `GROUPS/gen_groups.py` (this unit's own script). Sources read from the Windows cache; `since` found with `git log -S` and `git describe --contains` in the pinned clones (hashes in each record's `source`).
- Files read: kernel balloc.c, ialloc.c, super.c (ext4_check_descriptors, count_overhead, ext4_percpu_param_init, group csum), bitmap.c, block_validity.c, mballoc.c (sites), extents.c (ext4_valid_extent), ext4.h flags; e2fsprogs e2fsck/super.c, unix.c, pass1.c, pass2.c, pass5.c, lib/ext2fs/check_desc.c, csum.c, debugfs/set_fields.c, 20 test expect files.
- Rule for class: a kernel check on the read or mount path decides (strict). Kernel checks that run only on allocation, free or lazy inode table init do not make a rule strict; the e2fsck fix decides (lenient if no data is lost).
- Class not settled (best-cited class written): 025 GFREEB (kernel reports the disagreement only when mballoc loads the group; e2fsck fix is a count rewrite), 013 ITUNUSED and 014 ITRESERVED (kernel ext4_error only in the lazy init thread), 020 BBUSED and 022 IBUSED (kernel errors only on free/allocate), 024 IBRESERVED (allocation path only), 033-037 bad-blocks-inode and bigalloc rules (no kernel check read; e2fsck-only).
- Kernel strict where e2fsck fixes without data loss: 006 GDCSUM, 007, 008 (bitmap checksums), 017 BBPAD, 019 BBMETA; the kernel set the class.
- 004 OVERSB: check_descriptors tolerates the overlap on a read-only mount, but the system zone (block_validity, default on) fails the mount; class strict.
- 033-035 (bad blocks inode) have empty applies_to_cases: no GROUPS, BITMAPS or BIGALLOC case covers inode 1. Related to wave2-notes NEW-R08-003.
- 001 and 002 since: the group-bounds rule is old (<= v2.6.28); the kernel read-time bitmap block check is v4.17-rc1 (in `source`).
- 017 BBPAD: since is the e2fsck check (1997); the kernel padding error is v6.4-rc2.
- Tests: only tests from my tests.tsv rows are cited. f_desc_size_bad is set aside (descriptor size rule belongs to SUPER). Many PR_5-count tests set aside as incidental.
- No debugfs command was run (Phase 1); break specs use set_bg/set_inode_field fields verified in debugfs/set_fields.c. BG flag values: INODE_UNINIT 0x1, BLOCK_UNINIT 0x2.
