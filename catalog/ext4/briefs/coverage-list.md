# Unit: list source files nobody has read yet

Include `_common.md`. Rule: every file under the `paths` in `catalog/ext4/sources.json` must be read by some worker, or be listed in
`catalog/ext4/sources-skipped.tsv` with a reason.

Write `tools/corpus/ext4/coverage.py` and run it:

1. Enumerate every file under each `paths` entry of sources.json in the cache (linux v7.3, e2fsprogs v1.47.4; e2fsprogs `tests/` has
   hundreds of tiny dirs: list them as one entry per test directory, not per file).
2. Collect the files cited anywhere in `catalog/ext4/cases.jsonl` (`source[].ref`, the path before `:`), `anchor-map.tsv` and the
   anchor TSVs' source column. Normalise paths.
3. Write `catalog/ext4/work/coverage/uncited.tsv`: `repo\tpath\tlines\tgroup`, where `group` batches uncited files into reading units
   of about 6,000-10,000 lines each, keeping a directory together where possible (e.g. `fs/ext4/mballoc.c` alone, `fs/crypto/*`,
   `e2fsprogs/debugfs/*`, `e2fsprogs/tests (names+expect files)`). Also `catalog/ext4/work/coverage/cited.tsv`.

Do not read the source files' contents beyond counting lines. Done: counts of cited, uncited and groups in
`catalog/ext4/work/coverage/coverage.log.md`.
