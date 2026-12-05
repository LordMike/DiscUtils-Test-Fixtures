# Unit: assign invariant list items to areas (corpus-invariants, before step 2)

Include `_common.md`. Read `.claude/skills/corpus-invariants/SKILL.md`.

Inputs (all in `catalog/ext4/invariants/`): `problem-codes.tsv` (415), `kernel-checks.tsv` (568), `kernel-validators.tsv` (17),
`checksums.tsv` (17), `tests.tsv` (406). Read TSVs with quoting off (see `_common.md`).

Invariant areas (the `<AREA>` in `EXT4-INV-<AREA>-NNN`), with the feature-case prefixes each covers for `applies_to_cases`:

| Area | Covers case prefixes |
|---|---|
| SUPER | SUPER, FEATURES, MMP, RESIZE, BLOCKSIZE |
| GROUPS | GROUPS, BITMAPS, BIGALLOC |
| INODE | INODE, IFLAGS, TIME, OWNER, SPECIALINO, SPECIAL, LINKS, PROJECT |
| EXTENTS | EXTENTS, BLOCKMAP, SPARSE |
| DIR | DIR, NAMES, SYMLINK |
| HTREE | HTREE, CASEFOLD |
| INLINE | INLINE |
| XATTR | XATTR, EAINODE, ACL |
| JOURNAL | JOURNAL |
| FASTCOMMIT | FASTCOMMIT |
| ORPHAN | ORPHAN, STATE |
| QUOTA | QUOTA |
| CRYPT | CRYPT |
| VERITY | VERITY |

Write a script `tools/corpus/ext4/invariants/assign.py` that gives every row of every input list exactly one area, by rules you
write down in the script: for problem codes, by the code's name and description (e.g. `PR_1_EXTENT_*` -> EXTENTS, `PR_2_HTREE_*` ->
HTREE, `PR_0_JOURNAL_*` -> JOURNAL, `PR_0_*SB*`/`PR_0_*SUPER*` -> SUPER, pass-5 bitmap and count codes -> GROUPS, ...); for kernel
sites, by file and function (`extents.c` -> EXTENTS, `namei.c`/`dir.c` -> DIR unless the function is a dx_/htree one -> HTREE,
`fs/jbd2/*` -> JOURNAL, `fast_commit.c` -> FASTCOMMIT, `xattr*.c`/`acl.c` -> XATTR, `inline.c` -> INLINE, `super.c` by function,
...); checksums by structure; tests by the areas of the problem codes they match, else by name. Rows the rules cannot place go to
an explicit override table in the script with a one-line reason each. A row may get a second area only for tests (`areas` column).
Output: `catalog/ext4/work/invariants/assign.tsv` with `list\titem\tarea\trule` and a per-area count table printed and written to
`catalog/ext4/work/invariants/assign.log.md`. Exit non-zero if any row has no area.

Done: every row of the five lists assigned; per-area counts in the log. Return a short summary with the per-area counts.
