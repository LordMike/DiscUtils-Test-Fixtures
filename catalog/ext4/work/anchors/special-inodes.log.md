# special-inodes anchor list

Script: `tools/corpus/ext4/anchors/special-inodes.py` (run in WSL; needs `gcc`, no libclang: the list is macros only).
Method: header copied alone to a temp dir, every `#include` stubbed with an empty file (the real tree needs a kernel config),
`gcc -E -dD -nostdinc` gives object-like defines plus line markers; comment taken from the source line.

Self-check output:
    fs/ext4/ext4.h: preprocessor 9 macros, raw #define lines 9
    lib/ext2fs/ext2_fs.h: preprocessor 11 macros, raw #define lines 11
    special-inodes.tsv: 20 rows; self-check passed
Checks: (1) names and line numbers from the preprocessor equal those of raw `#define NAME` lines (function-like
`*_FIRST_INO(s)` excluded by both); (2) gcc `_Static_assert` confirms every value is an integer literal equal to its expansion.
Non-zero exit verified for a missing source root (`|| echo` test; `echo $?` through this WSL bridge always printed 0, even for a trivial sys.exit).

Diff old vs new TSV: 0 added, 0 removed, 0 renamed (files byte-identical; same 20 rows, same `item` keys).
Unresolved: none. The old list's coverage is kept (EXT4_*_INO in ext4.h, EXT[234]_*_INO in ext2_fs.h).
