# Unit: source check, area `<AREA>` (corpus-discover step 6, second reader)

Include `_common.md`. Read `.claude/skills/corpus-discover/SKILL.md` step 6.

Input: `catalog/ext4/work/check/packets/<AREA>.jsonl`: one line per case with only `id`, `feature`, `subject` and `citations` (the
case's `source` list). You are NOT given the case's wording, and you must not open `cases.jsonl`, `work/research/`, `work/fix/` or
any other file that holds case wording. Source cache: linux v7.3, e2fsprogs v1.47.4
(`C:\Users\MichaelBisbjerg\.cache\corpus-src\...`, WSL copy `~/csrc`); citations `at` another tag: read with `git show <tag>:<path>`.

For each citation of each case, read the cited place and write one line to `catalog/ext4/work/check/<AREA>.jsonl`:
`{"id", "citation_index", "ref", "found": true|false, "states": "<what the source says at that place about the structure the
subject names, one to four sentences, definite and cited>", "version_named": "<version string the source names, or null>"}`.
`found: false` when the ref does not exist at that tag or the cited place does not concern the subject; then name the right place
in `states` if you find it. Commits cited by hash: say what the commit changes and `git describe --contains` it.

Done: one line per citation. Return counts: citations read, found false, and the IDs with found false.
