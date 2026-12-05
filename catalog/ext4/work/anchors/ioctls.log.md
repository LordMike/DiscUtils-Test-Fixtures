# ioctls anchor list (libclang)

Script: `tools/corpus/ext4/anchors/ioctls.py` (run in WSL with `~/.venvs/corpus/bin/python`).
Method: libclang parse of fs/ext4/ioctl.c, CASE_STMT cursors walked inside `__ext4_ioctl`; function definitions
`ext4_fileattr_get/set` located in the AST; FALLOC_FL_* via libclang tokenizer over extents.c. Parse is done without a full
kernel build config (errors ignored, `-w`); case labels are read from the CASE_STMT's own tokens because unresolved
macro expressions have no usable child cursor.

Self-check output:
    self-check cases: CASE_STMT cursors=37 `case` tokens=37
    self-check falloc: tokenizer=8 byte-scan=8
    ioctls.tsv: 49 rows

Diff vs old TSV: 0 added, 0 removed, 0 renamed in item keys. The `source` line changed for 26 rows: the old regex reported the line of a preceding blank line (off by one, e.g. FITRIM 1774 vs the real `case FITRIM:` at 1775), and FALLOC_FL_KEEP_SIZE moved from a comment (3607) to its first code use (4798). The new lines are correct.
Unresolved: none. The ioctl-to-hook pairing for the fileattr rows (SETFLAGS/FSSETXATTR to set, GETFLAGS/FSGETXATTR to get)
is declared in the script, not derived from the source; only the hook functions' existence and lines are checked.
