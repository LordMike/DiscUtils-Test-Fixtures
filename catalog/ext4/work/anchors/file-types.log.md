# file-types anchor list: log

Script: `tools/corpus/ext4/anchors/file-types.py` (run in WSL with `~/.venvs/corpus/bin/python`; uses `gcc -dM -E`, no libclang needed since the list is macros only).

Method: `#include` lines are blanked in a temp copy of each header (kernel headers are not self-contained; line numbers kept), then `gcc -dM -E` evaluates conditionals and defines. Names are filtered by prefix: `EXT4_FT_*` in `fs/ext4/ext4.h`, `S_IF*` in `include/uapi/linux/stat.h`.

Self-check output (count from preprocessor vs count of `#define <PREFIX>` lines in the file text, plus per-macro value comparison, plus set equality):

    self-check OK: fs/ext4/ext4.h EXT4_FT_\w+: preprocessor 10, text 10
    self-check OK: include/uapi/linux/stat.h S_IF\w+: preprocessor 8, text 8
    file-types.tsv: 18 rows

Exit is non-zero if a file is missing, a prefix matches nothing, or a count/value mismatches.

Diff against the old TSV (from `extract.py` `file_types`): 0 added, 0 removed, 0 renamed. The new TSV is byte-identical to the old one.

Unresolved: none. `--e2fsprogs` is accepted but unused (this list has no e2fsprogs source).
