# Unit: cross-area references and duplicate decisions

Include `_common.md`. Read `.claude/skills/IMPROVEMENTS.md` SI-013 and the merge step in `corpus-discover`.

1. Write `tools/corpus/ext4/check_refs.py`: every ID in `interacts_with`, `requires`, `excludes`, `supersedes`, `superseded_by` of
   every case exists in cases.jsonl (entries in `requires`/`excludes` that are format options, not IDs, are allowed: report their
   distinct values separately so they can be checked against tool-options.tsv), and interactions are symmetric. Non-zero exit on any
   failure. Run it and record the output.
2. Review the duplicate removals in `tools/corpus/ext4/merge_decisions.json` (91 entries; the removed records are still in
   `catalog/ext4/work/research/<area>.cases.jsonl`). For each, decide from the two records AND the pinned source whether the on-disk
   form is really the same. Write `catalog/ext4/work/xref/duplicates.jsonl`: `{"removed", "kept", "verdict": "same-form" |
   "distinct", "evidence": "<source ref and what it shows>"}`. Do not delete or restore anything yourself; for `distinct` verdicts,
   also write the record to restore (original ID, fixed references) to `catalog/ext4/work/xref/restore.jsonl`.

Done: check_refs.py output and the verdict counts in `catalog/ext4/work/xref/xref.log.md`.
