# INLINE invariants log

- 12 invariants (strict 7: 002, 003, 004, 005, 008, 010, 011; lenient 5: 001, 006, 007, 009, 012). 30 list items mapped (11 problem codes, 16 kernel sites, 3 tests); 4 set aside.
- Set aside: ext4_get_max_inline_size:120 and empty_inline_dir:1768 (I/O errors from ext4_get_inode_loc); ext4_read_inline_folio:514 (defensive, preceded by BUG_ON(!ext4_has_inline_data)); tests d_inline_dump and f_create_symlinks (valid images, no damage).
- Class not settled: EXT4-INV-INLINE-009 (zero parent number: the kernel only warns in empty_inline_dir and emits `..` in readdir; the e2fsck dot-dot check for inline directories was not read, so lenient is the best-cited class). EXT4-INV-INLINE-011 (kernel error is on the create path only; no read-path rejection found).
- INV-INLINE-005 overlaps the INODE area (iflags); the INLINE worker wrote it because INLINE-034 is its feature case.
- Break descriptions for 002/004/010 use byte edits in the in-inode xattr area (offset 128 + i_extra_isize, magic 0xEA020000 from case INLINE-033); no debugfs command was run (Phase 1).
- Version sources via git in the pinned clones (describe --contains): inline.c added v3.8-rc1 (67cf5b09a46f); 117166efb1ee v4.18-rc1; 2220eaf90992 v6.4-rc2; 099b847ccc6c v6.17-rc1; 1d3ad183943b v6.18-rc2; 356227096eb6 v7.0-rc6; e2fsck problem codes 1.43-WIP-2015-05-18 (25fed0fc, 8dae07fb, fa441f91, 52b0c6e6, 9676f3a9).
- 011 and 010 "since" is the format version (v3.8); the check-introducing release is in the source list.
- Only tests in my tests.tsv rows are cited as examples; 001, 002, 007, 012 have none from those rows.
