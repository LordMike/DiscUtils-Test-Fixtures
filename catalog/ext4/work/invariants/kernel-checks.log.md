# invariants: kernel-checks (and kernel-validators)

Script: tools/corpus/ext4/invariants/kernel-checks.py (WSL, ~/.venvs/corpus python with libclang 18.1.1, gcc 13.3, git).
Outputs: catalog/ext4/invariants/kernel-checks.tsv (568 rows), catalog/ext4/invariants/kernel-validators.tsv (17 rows).
Wrong root: `--linux ./e2fsprogs/v1.47.4` exits with status 1 (checked directly, not through a pipe) ("expected file not found under --linux ...: fs/ext4/ext4.h").
A missing target symbol also exits 1 (this happened on the first run, see below).

Method: 67 .c files of fs/ext4, fs/jbd2, fs/crypto, fs/verity, fs/unicode parsed by libclang with the detailed preprocessing
record; macro sites from MACRO_INSTANTIATION cursors (extent covers the arguments, so the format string is read from tokens),
function sites from CALL_EXPR; enclosing function from FUNCTION_DECL extents. Sites in scope headers (fs/*.h, include/linux/jbd2.h)
come through the including TUs. fs/unicode/mkutf8data.c set aside (host tool). Run time about 12 minutes.

Findings during the run
- First run failed the symbol check: EFSCORRUPTED/EFSBADCRC/EUCLEAN were not seen because `asm/errno.h` (arch tree, absent) was
  stubbed empty, so the macros were undefined. Fixed with a generic stub that includes asm-generic/errno.h.
- Kinds: abort 3, bitmap-corrupted 17, efsbadcrc 24, efscorrupted 174, error-call 61, error-file 3, error-inode 116, euclean 7,
  grp-locked-error 8, jbd2-abort 28, warning 127. Two sites have no enclosing function: fs/ext4/super.c:621-622, the
  EXT4_ERR_TRANSLATE(EFSBADCRC/EFSCORRUPTED) initialisers of the file-scope table err_translation.
- Scope decisions (the brief did not name them): ext4_abort and ext4_grp_locked_error are included as report sites;
  ext4_std_error, ext4_msg and plain printk/pr_err in jbd2 are not (they are not corruption-specific / not in the brief's list).
  `warning` sites are all listed; column msg_flag is `y` when the message matches a corruption-word regex (CORRUPT_WORDS in the
  script), a mechanical filter for step 2, not a classification. jbd2_journal_abort sites carry the errno argument in `detail`.
  Errno-macro sites carry the use (return/assign/compare/arg/other) in `detail`.
- kernel-validators.tsv uses the name filter literally (`check|valid|verify`, case-insensitive), so jbd2_log_do_checkpoint
  (contains "check") is a row; 118 functions in scope match the name, 17 contain a counted site (a warning counts only with
  msg_flag y).
- Every grep-only line is explained by rule (comment 15, declaration 19, inactive-code 2, macro-definition 42); no libclang-only line.
  Sites in files not compiled into a parse (kunit *-test.c are parsed as their own TUs) are covered.
- Not covered by design: code under CONFIG options not defined (EXT4_DEBUG, JBD2_DEBUG, LOCKDEP, KUNIT-only): see inactive-code rows.

Self-check output (script, verbatim):

set aside: fs/unicode/mkutf8data.c (host tool that generates utf8data.c_shipped; not kernel code)
translation units: 67 .c files in fs/ext4, fs/jbd2, fs/crypto, fs/verity, fs/unicode
stubbed includes: 71
kernel-checks.tsv: 568 rows (2 without an enclosing function: file-scope or macro-body sites)
by kind: abort 3, bitmap-corrupted 17, efsbadcrc 24, efscorrupted 174, error-call 61, error-file 3, error-inode 116, euclean 7, grp-locked-error 8, jbd2-abort 28, warning 127
  no function: fs/ext4/super.c:621 EFSBADCRC
  no function: fs/ext4/super.c:622 EFSCORRUPTED
kernel-validators.tsv: 17 rows (functions matching check|valid|verify that contain a report site)
  functions in scope matching the name filter: 118; of these with a site: 17

self-check: libclang sites vs `git grep -n -w` (lines)
  EFSBADCRC                          grep lines   24  libclang lines   24  grep-only   0  clang-only 0
  EFSCORRUPTED                       grep lines  177  libclang lines  174  grep-only   3  clang-only 0
  EUCLEAN                            grep lines    7  libclang lines    7  grep-only   0  clang-only 0
  EXT4_ERROR_FILE                    grep lines    3  libclang lines    2  grep-only   1  clang-only 0
  EXT4_ERROR_INODE                   grep lines   76  libclang lines   75  grep-only   1  clang-only 0
  EXT4_ERROR_INODE_ERR               grep lines    6  libclang lines    5  grep-only   1  clang-only 0
  __ext4_error                       grep lines    9  libclang lines    1  grep-only   8  clang-only 0
  __ext4_error_file                  grep lines    4  libclang lines    0  grep-only   4  clang-only 0
  __ext4_error_inode                 grep lines   10  libclang lines    2  grep-only   8  clang-only 0
  __ext4_grp_locked_error            grep lines    4  libclang lines    0  grep-only   4  clang-only 0
  __ext4_warning                     grep lines    7  libclang lines    2  grep-only   5  clang-only 0
  __ext4_warning_inode               grep lines    5  libclang lines    1  grep-only   4  clang-only 0
  ext4_abort                         grep lines    6  libclang lines    3  grep-only   3  clang-only 0
  ext4_error                         grep lines   48  libclang lines   44  grep-only   4  clang-only 0
  ext4_error_err                     grep lines   18  libclang lines   16  grep-only   2  clang-only 0
  ext4_error_file                    grep lines    4  libclang lines    1  grep-only   3  clang-only 0
  ext4_error_inode                   grep lines   24  libclang lines   21  grep-only   3  clang-only 0
  ext4_error_inode_block             grep lines    7  libclang lines    6  grep-only   1  clang-only 0
  ext4_error_inode_err               grep lines    9  libclang lines    7  grep-only   2  clang-only 0
  ext4_grp_locked_error              grep lines   12  libclang lines    8  grep-only   4  clang-only 0
  ext4_mark_group_bitmap_corrupted   grep lines   20  libclang lines   17  grep-only   3  clang-only 0
  ext4_warning                       grep lines   88  libclang lines   86  grep-only   2  clang-only 0
  ext4_warning_inode                 grep lines   40  libclang lines   38  grep-only   2  clang-only 0
  jbd2_journal_abort                 grep lines   38  libclang lines   28  grep-only  10  clang-only 0
  total: grep lines 646, libclang lines 568
  differences explained by rule: comment 15, declaration 19, inactive-code 2, macro-definition 42

difference rows (identifier, file:line, reason):
  EFSCORRUPTED	fs/ext4/mballoc.c:4225	comment
  EFSCORRUPTED	fs/ext4/namei.c:1454	comment
  EFSCORRUPTED	fs/ext4/super.c:653	comment
  EXT4_ERROR_FILE	fs/ext4/ext4.h:3361	macro-definition
  EXT4_ERROR_INODE	fs/ext4/ext4.h:3351	macro-definition
  EXT4_ERROR_INODE_ERR	fs/ext4/ext4.h:3354	macro-definition
  __ext4_error	fs/ext4/ext4.h:3325	declaration
  __ext4_error	fs/ext4/ext4.h:3365	macro-definition
  __ext4_error	fs/ext4/ext4.h:3377	macro-definition
  __ext4_error	fs/ext4/ext4.h:3380	macro-definition
  __ext4_error	fs/ext4/ext4.h:3414	macro-definition
  __ext4_error	fs/ext4/ext4.h:3419	macro-definition
  __ext4_error	fs/ext4/inode.c:5339	declaration
  __ext4_error	fs/ext4/super.c:814	declaration
  __ext4_error_file	fs/ext4/ext4.h:3331	declaration
  __ext4_error_file	fs/ext4/ext4.h:3375	macro-definition
  __ext4_error_file	fs/ext4/ext4.h:3409	macro-definition
  __ext4_error_file	fs/ext4/super.c:875	declaration
  __ext4_error_inode	fs/ext4/ext4.h:3328	declaration
  __ext4_error_inode	fs/ext4/ext4.h:3355	macro-definition
  __ext4_error_inode	fs/ext4/ext4.h:3358	macro-definition
  __ext4_error_inode	fs/ext4/ext4.h:3370	macro-definition
  __ext4_error_inode	fs/ext4/ext4.h:3372	macro-definition
  __ext4_error_inode	fs/ext4/ext4.h:3399	macro-definition
  __ext4_error_inode	fs/ext4/ext4.h:3404	macro-definition
  __ext4_error_inode	fs/ext4/super.c:840	declaration
  __ext4_grp_locked_error	fs/ext4/ext4.h:3346	declaration
  __ext4_grp_locked_error	fs/ext4/ext4.h:3391	macro-definition
  __ext4_grp_locked_error	fs/ext4/ext4.h:3441	macro-definition
  __ext4_grp_locked_error	fs/ext4/super.c:1049	declaration
  __ext4_warning	fs/ext4/ext4.h:3336	declaration
  __ext4_warning	fs/ext4/ext4.h:3383	macro-definition
  __ext4_warning	fs/ext4/ext4.h:3424	macro-definition
  __ext4_warning	fs/ext4/namei.c:146	declaration
  __ext4_warning	fs/ext4/super.c:1014	declaration
  __ext4_warning_inode	fs/ext4/ext4.h:3339	declaration
  __ext4_warning_inode	fs/ext4/ext4.h:3385	macro-definition
  __ext4_warning_inode	fs/ext4/ext4.h:3429	macro-definition
  __ext4_warning_inode	fs/ext4/super.c:1031	declaration
  ext4_abort	fs/ext4/ext4.h:3364	macro-definition
  ext4_abort	fs/ext4/super.c:6441	comment
  ext4_abort	fs/jbd2/journal.c:2563	comment
  ext4_error	fs/ext4/ext4.h:2016	comment
  ext4_error	fs/ext4/ext4.h:3376	macro-definition
  ext4_error	fs/ext4/ext4.h:3411	macro-definition
  ext4_error	fs/ext4/super.c:6441	comment
  ext4_error_err	fs/ext4/ext4.h:3379	macro-definition
  ext4_error_err	fs/ext4/ext4.h:3416	macro-definition
  ext4_error_file	fs/ext4/ext4.h:3362	macro-definition
  ext4_error_file	fs/ext4/ext4.h:3374	macro-definition
  ext4_error_file	fs/ext4/ext4.h:3406	macro-definition
  ext4_error_inode	fs/ext4/ext4.h:3352	macro-definition
  ext4_error_inode	fs/ext4/ext4.h:3369	macro-definition
  ext4_error_inode	fs/ext4/ext4.h:3396	macro-definition
  ext4_error_inode_block	fs/ext4/ext4.h:3357	macro-definition
  ext4_error_inode_err	fs/ext4/ext4.h:3371	macro-definition
  ext4_error_inode_err	fs/ext4/ext4.h:3401	macro-definition
  ext4_grp_locked_error	fs/ext4/ext4.h:3390	macro-definition
  ext4_grp_locked_error	fs/ext4/ext4.h:3438	macro-definition
  ext4_grp_locked_error	fs/ext4/mballoc.c:574	declaration
  ext4_grp_locked_error	fs/ext4/super.c:1097	comment
  ext4_mark_group_bitmap_corrupted	fs/ext4/ext4.h:3317	declaration
  ext4_mark_group_bitmap_corrupted	fs/ext4/mballoc.c:572	declaration
  ext4_mark_group_bitmap_corrupted	fs/ext4/super.c:1106	declaration
  ext4_warning	fs/ext4/ext4.h:3382	macro-definition
  ext4_warning	fs/ext4/ext4.h:3421	macro-definition
  ext4_warning_inode	fs/ext4/ext4.h:3384	macro-definition
  ext4_warning_inode	fs/ext4/ext4.h:3426	macro-definition
  jbd2_journal_abort	fs/ext4/super.c:686	comment
  jbd2_journal_abort	fs/jbd2/journal.c:78	inactive-code
  jbd2_journal_abort	fs/jbd2/journal.c:2517	comment
  jbd2_journal_abort	fs/jbd2/journal.c:2526	comment
  jbd2_journal_abort	fs/jbd2/journal.c:2548	comment
  jbd2_journal_abort	fs/jbd2/journal.c:2557	declaration
  jbd2_journal_abort	fs/jbd2/journal.c:2611	comment
  jbd2_journal_abort	fs/jbd2/transaction.c:1885	comment
  jbd2_journal_abort	include/linux/jbd2.h:240	comment
  jbd2_journal_abort	include/linux/jbd2.h:1575	inactive-code
self-check passed
