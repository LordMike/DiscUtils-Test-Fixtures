# Unit: invariant source list `<LIST>` (corpus-invariants step 1, one worker per list)

Include `_common.md`. Read `.claude/skills/corpus-invariants/SKILL.md` ("Where the rules come from") and
`.claude/skills/_shared/conventions.md` sections 0 and 5. Same rules as the anchor extractors (`briefs/anchors-redo.md`): a script in
`tools/corpus/ext4/invariants/<LIST>.py` that takes the source roots as arguments (`--linux`, `--e2fsprogs`; WSL path
`/mnt/c/Users/MichaelBisbjerg/.cache/corpus-src/...`, `$CORPUS_SRC` is not set there), parses with a real tool where C structure
matters (libclang in `~/.venvs/corpus`, `gcc -dM -E` for macros), exits non-zero when an expected file or symbol is missing (show it
once against a wrong root and record the exit code), and self-checks its count by a second independent method. It writes
`catalog/ext4/invariants/<LIST>.tsv`. Do not write invariant records; that is step 2.

Lists:

- **problem-codes.** From e2fsprogs `e2fsck/problem.h` and `e2fsck/problem.c`: one row per problem code. Columns
  `item` (the `PR_*` name), `code` (hex value), `pass` (from the code's high bits / the header section), `description` (the message
  template from the `problem_table` entry), `prompt` (PROMPT_*), `flags` (PR_* flags such as PR_PREEN_OK, PR_NO_OK, PR_AFTER_CODE,
  PR_LATCH_*), `latch`. Self-check: macro count from `gcc -dM -E` vs entries in `problem_table` (report codes defined but absent
  from the table and the reverse).
- **kernel-checks.** From Linux `fs/ext4/`, `fs/jbd2/` (and the ext4-relevant callers in `fs/crypto/`, `fs/verity/`,
  `fs/unicode/` if they return corruption errors): every corruption-report site, i.e. calls of `ext4_error`, `ext4_error_inode`,
  `EXT4_ERROR_INODE`, `EXT4_ERROR_FILE`, `ext4_error_file`, `__ext4_error*`, `ext4_corrupted`/`ext4_mark_group_bitmap_corrupted`,
  `ext4_warning*` that report corruption, `jbd2_journal_abort`-on-corruption, and every `return`/assignment of `-EFSCORRUPTED`,
  `-EFSBADCRC`, `-EUCLEAN`. Use libclang over each `.c` with the kernel include paths (macros expanded) to find call sites and
  their enclosing function; `item` = `<file>:<function>:<line>`. Columns `item`, `file`, `function`, `line`, `kind`
  (error-call / efscorrupted / efsbadcrc / ...), `message` (the format string where there is one). Also a second TSV
  `catalog/ext4/invariants/kernel-validators.tsv`: every function whose name matches `check|valid|verify|csum_verify` in those
  directories and that contains a report site. Self-check: count by libclang vs a `git grep -c` of the same identifiers (explain
  any difference row by row, e.g. macro definitions, comments).
- **checksums.** Every checksummed on-disk structure: from Linux `fs/ext4/*.c`, `fs/jbd2/*.c`, `include/linux/jbd2.h` and e2fsprogs
  `lib/ext2fs/csum.c`: each `*_csum_verify` / `*_csum_set` / `ext4_chksum` / `jbd2_chksum` / `crc16` user. One row per structure:
  `item` (structure name, e.g. `superblock`, `group_desc`, `inode`, `extent_block`, `dirent_tail`, `htree_tail`, `xattr_block`,
  `block_bitmap`, `inode_bitmap`, `mmp`, `jbd2_superblock`, `jbd2_commit`, `jbd2_revoke`, `jbd2_block_tag`, `fc_tail`, ...),
  `algorithm` (crc32c / crc16 / ...), `field` (the struct field holding it), `kernel_verify`, `kernel_set`, `e2fsprogs_verify`,
  `feature_gate` (metadata_csum, gdt_csum, journal csum v2/v3, ...). Self-check: every `*_csum_verify` function found by libclang
  appears in exactly one row, and every checksum field in `catalog/ext4/anchors/struct-fields.tsv` (names ending `csum`/`checksum`)
  appears in exactly one row.
- **tests.** e2fsprogs `tests/`: one row per test directory. Columns `item` (`tests/<dir>`), `prefix` (f_, m_, j_, r_, t_, d_, u_,
  ...), `name` (contents of `name` file), `image` (image file present: image.gz / image.bz2 / none), `has_script`,
  `problem_codes` (the `PR_*` codes or problem-code numbers in `expect.1` / `expect.2` mapped back through problem-codes.tsv
  where e2fsck prints the code, otherwise the first line of each distinct message, matched against problem-codes.tsv
  `description` templates by script; leave unmatched messages in a column `unmatched`). Self-check: row count equals the number of
  directories under `tests/` that contain a `name` or `script` file; report directories with neither. This list depends on
  problem-codes.tsv: if it is not there yet, write the matcher to read it and run the match last.

Done: script runs clean, self-check passes; `catalog/ext4/work/invariants/<LIST>.log.md` records the self-check output, the
wrong-root exit code and the row count. Return a short summary.
