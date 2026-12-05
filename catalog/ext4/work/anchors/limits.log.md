# anchors: limits

Script: tools/corpus/ext4/anchors/limits.py (run in WSL with python3 + gcc; no libclang needed, this list is macros only).
Method: `gcc -E -dD` on each of the five files the old extractor read (ext4.h, ext4_extents.h, xattr.h, namei.c, inline.c), `#include`
lines blanked (line count kept), two passes (IS_ENABLED=0 and =1 with a few CONFIG_* defined, `__KERNEL__` defined) so every
conditional branch is seen; line numbers from the preprocessor's line markers. Selection by the same name filter as the old
extractor (MAX|MIN|LEN|SIZE|LIMIT|LEVEL|BITS|N_BLOCKS|LINK_MAX; excluding EXT4_IOC, EXT4_MB_, EXT4_FC_), so the list covers the old one.

Self-check (independent text scan of `#define NAME` lines vs preprocessor result, per file), printed output:
    fs/ext4/ext4.h: preprocessor 42 limit macros, text scan 42
    fs/ext4/ext4_extents.h: preprocessor 3, text scan 3
    fs/ext4/xattr.h: preprocessor 3, text scan 3
    fs/ext4/namei.c: preprocessor 1, text scan 1
    fs/ext4/inline.c: preprocessor 2, text scan 2
    limits.tsv: 51 rows; self-check passed
(First run failed the check: without `__KERNEL__` nine macros in ext4.h were skipped; fixed by defining it.)

Diff old vs new: added 0, removed 0, renamed 0. One value whitespace-normalised by the preprocessor (EXT4_EXTRA_TIMESTAMP_MAX).
Unresolved: none. Note the filter is name-based, so it includes non-limit names (EXT4_RESIZE_INO, EXT4_MOUNT_MINIX_DF), as before.
