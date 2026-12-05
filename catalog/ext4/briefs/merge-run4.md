# Unit: merge run 4 (round-2 prep, v3.8 and v6.12 reads)

Include `_common.md`. Read `briefs/merge-run3.md` and `work/fix/merge3.log.md` (same rules and script). You are the only writer of
`catalog/ext4/cases.jsonl` during this unit. No commit.

Inputs: `work/fix/ROUND2PREP.patch.jsonl` (+ log), `work/version/v3.8.patch.jsonl`, `work/version/v6.12.patch.jsonl` (+ logs).

1. Dry run, then `--apply --rebase` with `tools/corpus/ext4/apply_patches.py` (sets before appends; record any conflict in
   `work/fix/merge-decisions.json`).
2. Orchestrator override (decision entry): EXT4-SUPER-079 `written_by.to` = "v6.0" (kernel online resize copies the primary over
   the backups, `s_block_group_nr` 0, until 9a8c5b0d0615 first in v6.1; cite it). e2fsprogs side stays in notes.
3. Rerun `tools/corpus/ext4/normalise_catalog.py` (idempotent) and the cut-off rule on the new past form NEW-Vv3.8-001.
4. Run until clean: lint-catalog.py, anchors/check_map.py, check_refs.py, coverage.py. Rerun change_points.py; report the
   checkpoint set and the diff from {linux v2.6.28, v3.8, v4.19, v5.15, v6.12; e2fsprogs v1.41.3, v1.43.9, v1.45.0}, and for any new
   checkpoint release list its change-point indexes.

Done: `work/fix/merge4.log.md`. Return a short summary.
