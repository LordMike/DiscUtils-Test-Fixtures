# Unit: coverage reading group `<GROUP>` (corpus-discover step 6a, item 4)

Include `_common.md`. Read `.claude/skills/corpus-discover/SKILL.md` steps 3 and 6a, and `.claude/skills/_shared/conventions.md`
sections 3 and 5 (the case record and the rules: definite wording, every claim cited, `since` with a version-naming citation or the
claim goes to the ledger file below, no forecasts).

Input: the rows of `catalog/ext4/work/coverage/groups.tsv` with `group` = `<GROUP>`. Source cache:
`C:\Users\MichaelBisbjerg\.cache\corpus-src\<repo>\<tag>` (linux v7.3, e2fsprogs v1.47.4). These files are not cited by any case yet.

Read every file in full. For each file decide one of:

- **new cases**: the file shows an on-disk form, threshold, state or default that no existing case covers. Search
  `catalog/ext4/cases.jsonl` (by symbol, field and wording) before writing one; if a case covers it, use the next option instead.
  Write each new case as a full record to `catalog/ext4/work/coverage/<GROUP>.jsonl`, with `id` = `NEW-<GROUP>-<NNN>` (the merge
  assigns real IDs), `feature` = the existing feature area it belongs to (one of the area prefixes in cases.jsonl, e.g. `HTREE`,
  `JOURNAL`), `status` = `hypothesis`, and every field section 3 requires. Number cases, not features: each form and each side of
  each threshold is a case. Past forms the file names (an older layout, a default that changed) are separate cases linked by
  `supersedes` / `superseded_by` when the version is cited; otherwise they go to the ledger file.
- **adds a citation**: the file supports a claim of an existing case. Write `{"id": "<existing id>", "source_add": {"kind": ...,
  "ref": "<path>: <symbol or section>"}}` to `catalog/ext4/work/coverage/<GROUP>.cites.jsonl`. Do not edit cases.jsonl.
- **set aside**: nothing in it affects the on-disk format or what a reader must handle. Write
  `repo\tpath\treason` (a specific reason) to `catalog/ext4/work/coverage/<GROUP>.skips.tsv`.

A file can have new cases and citations both. Every input file ends up in at least one of the three outputs.

Version claims you cannot cite with a version-naming source (a release note, a `git describe --contains` of the introducing
commit run in the cache): `catalog/ext4/work/coverage/<GROUP>.ledger.jsonl`, same format as `catalog/ext4/ledger-candidates.jsonl`,
status `unverified`.

Run `python tools/corpus/common/lint-catalog.py catalog/ext4/work/coverage/<GROUP>.jsonl` and fix what it reports (hedges, missing
citations). Do not touch `cases.jsonl`, `anchor-map.tsv` or any other group's files.

Done: every input file accounted for (print the per-file outcome in `catalog/ext4/work/coverage/<GROUP>.log.md`), lint clean on your
output. Return a short summary: counts of new cases, citations, set-asides, ledger rows.
