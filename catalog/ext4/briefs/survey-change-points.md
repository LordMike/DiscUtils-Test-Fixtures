# Unit: change points script (corpus-version-survey steps 2-3)

Include `_common.md`. Read `.claude/skills/corpus-version-survey/SKILL.md` and `.claude/skills/_shared/conventions.md` section 3.

Write `tools/corpus/common/change_points.py` (filesystem-agnostic: takes `--catalog catalog/<fs>`), which reads `cases.jsonl`,
`ledger-candidates.jsonl` and `checkpoints.json` (`cutoff`) and writes:

1. `catalog/<fs>/work/version/change-points.jsonl`: one line per change point, `{"version", "repo" (linux|e2fsprogs, from the
   citation or the version string form: `vX.Y` kernel, `vX.Y.Z`/`1.4x` e2fsprogs), "cases": [...], "what", "kind"
   (since | past-form-end | ledger)}`, from (a) every case `since` later than the cut-off, (b) every case with `supersedes` or
   `superseded_by` and its `written_by.to`, (c) every ledger-candidates row with a version. Versions are compared with a proper
   version sort for each repo (rc tags sort before the release; `"<= v2.6.28"` is not a change point). Rows whose version cannot be
   parsed go to `change-points.unparsed.jsonl`; exit non-zero if that file is non-empty unless `--allow-unparsed`.
2. The checkpoint releases (step 3): for each change point, the release just before it (for a kernel `vX.Y-rcN` or `vX.Y`, the
   previous `vX.(Y-1)` release; for e2fsprogs, the previous release tag in the e2fsprogs cache's tag list), plus the cut-off
   release. Merge checkpoints whose change points are in neighbouring releases only when the script can show no other change point
   falls between them; print the merge. Write them into `catalog/<fs>/checkpoints.json` under `checkpoints` (keep `cutoff`,
   `decided_on`, `decided_by`, `reason` as they are): `{"release", "repo", "covers": [change-point indexes or versions]}`.

Run it for ext4 now (`--allow-unparsed` is fine for this first run; list the unparsed rows in the log). The catalog is still being
edited (since values are being reviewed), so this is a first run: the orchestrator reruns it later. Do not edit cases.jsonl.

Done: `catalog/ext4/work/version/change-points.log.md` with the counts (change points by repo and kind, checkpoints, unparsed rows)
and the checkpoint list. Return a short summary.
