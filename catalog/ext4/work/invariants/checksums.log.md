# invariants list: checksums

Script: tools/corpus/ext4/invariants/checksums.py -> catalog/ext4/invariants/checksums.tsv (17 rows, 12 columns).
Sources: Linux v7.3 and e2fsprogs v1.47.4 from the pinned cache. For speed (the Windows mount made libclang I/O bound) the run used a
WSL-native copy of the pinned checkouts: linux include/ fs/ext4 fs/jbd2; e2fsprogs lib e2fsck misc debugfs resize (`tar` copy, unmodified).
Files parsed: only .c files that mention csum|chksum|crc16|crc32c|crc32_be (24 kernel, 48 e2fsprogs); `*-test.c` not parsed.
struct-fields.tsv checked against: md5 26de87b6bb66bb1d1e4c6647ac3d71dd (381 lines, the final regenerated version; an earlier run
saw md5 b0c038bd9fc27e795702d7b18d725651, 374 lines). Rerun the script if the file changes.

Wrong-root runs: `--linux /nonexistent` exit code 1 ("not a directory"); `--linux` root without include/linux/jbd2.h exit code 1
("FAIL: missing file include/linux/jbd2.h").
Row count: 17 (superblock, group_desc, inode, extent_block, dirent_tail, htree_tail, xattr_block, ea_inode_hash, block_bitmap,
inode_bitmap, mmp, orphan_file_block, jbd2_superblock, jbd2_commit, jbd2_block_tail, jbd2_block_tag, fc_tail).

## Self-check output (final run, exit code 0)
    parsed 24 kernel files, 48 e2fsprogs files; 1513 kernel and 1286 e2fsprogs function definitions in scope
    struct-fields.tsv: md5 26de87b6bb66bb1d1e4c6647ac3d71dd, mtime 2026-12-05 00:32:58
    check 1: 64 csum_verify/csum_set definitions, each in exactly one row
    check 2: 76 functions call a checksum primitive (20 set aside with a reason), each in exactly one row or set aside
    check 3: 58 callers of compute functions, each in its compute function's row
    check 4: 20 checksum fields in struct-fields.tsv, each in exactly one row
    check 5a: text vs libclang definitions of csum_verify/csum_set: kernel 28 vs 28, e2fsprogs 36 vs 36
    check 5b: calls of checksum primitives, text vs libclang: kernel 63 vs 63, e2fsprogs 70 vs 70
    wrote 17 rows to catalog/ext4/invariants/checksums.tsv

## Decisions and unresolved
- jbd2 descriptor blocks and revoke blocks share one row (`jbd2_block_tail`): same field (`jbd2_journal_block_tail.t_checksum`) and the
  same functions. Both tag variants share `jbd2_block_tag`. The two directory block forms (leaf, index) are two rows; e2fsprogs'
  `ext2fs_dir_block_csum_*` dispatchers are listed in `dirent_tail`.
- `ea_inode_hash` has no checksum-named field: the kernel stores the hash in the atime of the EA inode (`ext4_xattr_inode_get_hash`).
  Its `feature_gate` is empty because neither side tests a checksum feature in those functions (the ea_inode feature is not a checksum feature).
  e2fsprogs has no verify function for it in the scanned scope.
- `feature_gate`, `algorithm` are read from the calls in the functions; only predicates containing csum/checksum are kept.
  `fc_tail` and `orphan_file_block`: no gate predicate beyond metadata_csum is called in the named functions; fc_tail shows none.
- Set aside (20 functions, reasons in ASIDE): checksum-primitive wrappers (`ext4_chksum`, `jbd2_chksum`), seed derivation
  (`__ext4_new_inode`, `__ext4_iget`, `ext4_reset_inode_seed`, `ext4_init_metadata_csum`, `journal_load_superblock`, e2fsck/debugfs journal load,
  `ext2fs_init_csum_seed`, mke2fs main, tune2fs `update_feature_set`, debugfs `update_journal_csum`), e2undo undo-file crc (`lib/ext2fs/undo_io.c`, `misc/e2undo.c`).
- Text-method exclusions in the independent check: the `#ifdef DEBUG` harness at the end of lib/ext2fs/csum.c, `#ifdef WORDS_BIGENDIAN`
  bodies, and the self-tests in lib/ext2fs/crc16.c and crc32c.c (not compiled in a normal build).
- jbd2 `h_chksum_type` and `h_chksum_size` (commit_header) and `s_checksum_type` are selectors, not checksum fields; named in notes.
- Not scanned: e2fsprogs resize/ and tests/, kernel fs/crypto, fs/verity, fs/unicode (no ext4 checksum structure there; fs/verity uses a hash tree, not these checksums).
