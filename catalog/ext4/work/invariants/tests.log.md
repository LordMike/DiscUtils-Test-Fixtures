# invariants/tests log

Script: tools/corpus/ext4/invariants/tests.py (e2fsprogs v1.47.4). Output: catalog/ext4/invariants/tests.tsv (406 rows).

Self-check (git ls-tree of the tag vs directory scan): 411 directories under tests/, 406 with a `name` or `script` file, 406 rows.
Directories with neither: defaults, f_ea_inode (holds expect.1, expect.2, image.gz but no name/script), fuzz, progs, scripts.
Wrong root (`.../v1.47.4/nonexist`): exit code 2, "missing .../tests".

Problem-code match (run after problem-codes.tsv appeared, 415 rows): templates expanded with the `abbrevs[]` table read from
e2fsck/message.c, `%` conversions become within-line wildcards. 327 rows have e2fsck output (e2fsck_output=yes); 186 of them
match at least one problem code (88 distinct codes); 267 have leftover lines in `unmatched`.
Skipped (too little literal text, would match anything): PR_1B_DUP_BLOCK, _END, _RANGE, PR_1E_OPTIMIZE_EXT(_END),
PR_3A_OPTIMIZE_DIR(_END), PR_5_BLOCK_*/INODE_* bitmap-difference lines. `*_PASS_HEADER` codes are not reported.
The expect text prints no PR_ code names or numbers, so every match is by message template.

Notes: `unmatched` for m_/d_/r_/t_ tests mostly holds mke2fs/dumpe2fs/debugfs output, which problem-codes does not describe.
Fields contain literal double quotes (names), so read the TSV without CSV quote processing.
