# Unit: invariants for area `<AREA>` (corpus-invariants step 2, one worker per area)

Include `_common.md`. Read `.claude/skills/corpus-invariants/SKILL.md` in full (strict/lenient table, the record, Done means) and
`.claude/skills/_shared/conventions.md` sections 0 and 5.

Inputs:
- your rows of `catalog/ext4/work/invariants/assign.tsv` (`area` = `<AREA>`), and the full rows they point to in
  `catalog/ext4/invariants/{problem-codes,kernel-checks,kernel-validators,checksums,tests}.tsv` (read TSVs with quoting off);
- the feature cases in `catalog/ext4/cases.jsonl` whose prefix is in your area's row of the table in `briefs/inv-assign.md`, for
  `applies_to_cases`;
- items the orchestrator collected for your area in `catalog/ext4/work/wave2-notes.md` (lines that mention invariants or your area);
- source cache (linux v7.3, e2fsprogs v1.47.4), WSL copy at `~/csrc`.

Write one invariant per rule, not per list item: several problem codes and kernel sites usually enforce the same rule. Each record
has the fields in the skill's example: `id` (`EXT4-INV-<AREA>-NNN`), `rule` (one definite sentence), `class` (strict / lenient,
decided by the skill's table from what the kernel does at the cited site, and what e2fsck does), `class_evidence` (kernel site and/or
e2fsck problem code with its fix), `checker`, `applies_to_cases` (existing case IDs only), `break` (one targeted edit with debugfs or
a byte offset: field, value, where), `expected` (`strict` and `lenient`: `error` or `tolerate`), `examples` (e2fsprogs tests from
your rows of tests.tsv that exercise it), `since` (same rule as cases: version-naming citation, or `"<= v2.6.28"` for rules older
than the cut-off), `source`. Every claim cited to file and function; no hedged wording.

Map every one of your list items: write `catalog/ext4/work/invariants/<AREA>.map.tsv` with `list\titem\tinvariant_ids` or
`list\titem\tset-aside: <reason>` (reasons: problem code is a prompt/summary/pass header, kernel site reports an I/O error not a
format rule, warning that is not about corruption, duplicate site of the same check, ...). Every row of yours appears.

Where the kernel and e2fsck disagree (the kernel tolerates what e2fsck repairs with data loss, or the reverse), follow the skill's
table and say which reference set the class in `class_evidence`. If the reference behaviour does not settle the class, write the
record with your best-cited class and list its id in the log under "class not settled".

Output: `catalog/ext4/work/invariants/<AREA>.jsonl`, `<AREA>.map.tsv`, `<AREA>.log.md`. Run
`python tools/corpus/common/lint-catalog.py catalog/ext4/work/invariants/<AREA>.jsonl` and fix what it reports. Do not touch
cases.jsonl or other areas' files.

Done: every assigned item mapped or set aside; every invariant has class, evidence, break and expected for both modes; lint clean.
Return a short summary: invariants by class, items set aside, classes not settled.
