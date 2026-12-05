# Unit: coverage triage for directory `<REPO>:<DIR>` (corpus-discover step 6a, item 3)

Include `_common.md`. Read `.claude/skills/corpus-discover/SKILL.md` step 6a.

Input: the rows of `catalog/ext4/work/coverage/presort.tsv` with `repo` = `<REPO>`, bucket `triage`, and a path directly in `<DIR>`
(not in a subdirectory that has its own row in `triage-dirs.tsv`). <EXTRA>
These files use no anchor symbol and no block I/O call. Source cache: `C:\Users\MichaelBisbjerg\.cache\corpus-src\<repo>\<tag>`.

For each file (or test directory unit), look at its name and skim it, and decide:
- `skip`: it cannot affect the on-disk format or what a reader must handle. Allowed reasons, be specific: build glue (Makefile,
  configure fragments), translations, man pages / docs with no format content, test harness scripts, test expectation output,
  in-memory-only code (caches, locking, statistics, UI), userspace tool code that only formats output. A whole directory may get one
  row with one reason if every file in it qualifies.
- `read`: anything you are not sure about, anything that describes or produces on-disk structures, release notes that name format
  changes or defaults, test images or scripts that build unusual on-disk states (an e2fsprogs test whose `name`/`script` sets up a
  specific on-disk form is `read`).

Write `catalog/ext4/work/coverage/triage-<SLUG>.tsv` with header `repo\tpath\tdecision\treason`, one row per presort row you were
given (or one row for the whole directory when all are `skip`). Do not write cases.

Done: every input row is decided; counts of skip / read in your summary.
