# inode-flags anchor list: log

Script: tools/corpus/ext4/anchors/inode-flags.py (run in WSL with ~/.venvs/corpus; gcc -dM -E for macros, libclang for lines, comments and the enum).

## Self-check output
```
macros fs/ext4/ext4.h EXT4_*_FL: gcc -dM=27 (defined in file=27), libclang=27, text #define=27 -> OK
macros lib/ext2fs/ext2_fs.h EXT2_*_FL: gcc -dM=18 (defined in file=18), libclang=18, text #define=18 -> OK
macros lib/ext2fs/ext2_fs.h EXT3_*_FL: gcc -dM=1 (defined in file=1), libclang=1, text #define=1 -> OK
macros lib/ext2fs/ext2_fs.h EXT4_*_FL: gcc -dM=12 (defined in file=12), libclang=12, text #define=12 -> OK
macros lib/ext2fs/ext2_fs.h FS_*_FL: gcc -dM=2 (defined in file=2), libclang=2, text #define=2 -> OK
macros include/uapi/linux/fs.h FS_*_FL: gcc -dM=30 (defined in file=30), libclang=30, text #define=30 -> OK
enum fs/ext4/ext4.h EXT4_INODE_*: libclang cursors=27, token walk=27 -> OK
enum bit vs EXT4_<X>_FL == 1<<bit: 27 pairs checked, 0 bad -> OK
wrote 117 rows to catalog/ext4/anchors/inode-flags.tsv
```

## Diff vs the old extract.py output (114 rows -> 117 rows)

- Items (by `item` key): 1 added (`EXT4_INODE_COMPRBLK`, bit 9, present in the enum at ext4.h but missed by the old regex), 0 removed, 0 renamed. No value changed.
- Rows: the two other new rows are e2fsprogs `FS_DAX_FL` and `FS_NOCOW_FL` (lib/ext2fs/ext2_fs.h); the same `item` keys already exist from include/uapi/linux/fs.h, so anchor-map.tsv is unaffected.
- Duplicate keys remain as before (`EXT4_ENCRYPT_FL`, `EXT4_HUGE_FILE_FL`, ... appear once from each tree; the `source` column tells them apart).
- New column `kind` (`literal`, `expr`, `bit`). All 90 macro rows are literal; the old `is_literal` filter dropped nothing.
- Comment column: 6 rows have no same-line comment (e.g. `EXT4_DIRTY_FL`); the old extractor sometimes took a following-line comment, the new one takes only a same-line one.

## Unresolved
None.
