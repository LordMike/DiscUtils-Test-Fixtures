# invariants step 1: problem-codes

Script: `tools/corpus/ext4/invariants/problem-codes.py` (WSL, `~/.venvs/corpus/bin/python`, libclang + `gcc -dM -E`).
Output: `catalog/ext4/invariants/problem-codes.tsv`, 415 rows (e2fsprogs v1.47.4).

Files read: e2fsck/problem.h, problem.c, problemP.h (flag values, entry struct).

Self-check output:
    REPORT: code defined in problem.h but absent from problem_table: PR_1_ALLOCATE_CASEFOLDED_DIRLIST
    macros (gcc -dM -E): 415; problem_table entries (libclang): 414; plain-text `{ PR_` lines: 414; defined but not in table: 1
    self-check: every table entry has a macro (the reverse gaps are the REPORT lines); pass ids agree with high bits and headings
    wrote 415 rows

- Codes defined but absent from the table: `PR_1_ALLOCATE_CASEFOLDED_DIRLIST` (0x01008C; used at e2fsck/pass1.c:2342, no entry in
  problem_table). Kept as a row with `in_table=no` and empty description/prompt/flags.
- Table entries without a macro: none.
- Wrong root (`--e2fsprogs /nonexistent`): "missing e2fsck/problem.h", exit code 2. Self-check mismatch exits 1.
- Columns beyond the brief: `second_code` (PR_AFTER_CODE follow-up), `pass_id` (name prefix: 0, 1, 1B, ...), `table_line`, `in_table`.
  `pass` is the section heading in problem.h ("Pass 1b" also covers the 1C/1D codes). `description` keeps C escapes as written.
  `flags` excludes `PR_LATCH_*` (in `latch`). 210 rows have flags, 27 a latch. Header rows are marked by `PR_HEADER` in flags.
- Unresolved: none.
