# anchors: feature-flags

Script: `tools/corpus/ext4/anchors/feature-flags.py` (run in WSL with `~/.venvs/corpus/bin/python`; `--linux`, `--e2fsprogs`, `--out`).
Method: `gcc -dM -E` (includes blanked, `-D__KERNEL__`, `IS_ENABLED(x)=0`) for the three headers, prefix filter, literal values only
(as in the old extractor); libclang walk of `feature_list` and `jrnl_feature_list` in `lib/e2p/feature.c`.
The script exits 1 on a missing file, table or empty prefix match, or a failed self-check (verified: wrong roots give FAIL and exit 1).

## Self-check output
- fs/ext4/ext4.h: gcc -dM 46 names, line scan 46 names
- lib/ext2fs/ext2_fs.h: gcc -dM 50 names, line scan 50 names
- include/linux/jbd2.h: gcc -dM 10 names, line scan 10 names (without `-D__KERNEL__` gcc saw only 7: the `*_FEATURE_*_FUNCS` macros are under `#ifdef __KERNEL__`)
- feature_list: libclang 47 elements, 46 named (one terminator); text scan 46 named
- jrnl_feature_list: libclang 7 elements, 6 named; text scan 6 named
- Output 144 rows.

## Diff old vs new
added 0, removed 0, renamed 0. The new TSV is byte-identical to the old one. Function-like (`*_FUNCS`) and non-literal macros
(`*_SUPP` other than `EXT2_FEATURE_COMPAT_SUPP`, which is literal 0) stay excluded, as before.
Unresolved: none.
