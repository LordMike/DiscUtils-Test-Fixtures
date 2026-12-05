# Unit: tooling fixes found during the survey and checks

Include `_common.md`. Change only the scripts named here; do not write catalog data files (cases.jsonl, ledger, invariants).

1. **Anchor extractors at older tags** (`tools/corpus/ext4/anchors/`): `enum-values.py`, `mount-options.py`, `inode-flags.py` and
   `tool-options.py` abort on their self-check when an item is absent at an older tag (readers used scratch copies; see
   `work/version/*.log.md`, and the scratch copies in the session scratchpad folders `VREAD-*`). Add an `--at-tag` (or equivalent)
   mode that reports absent items and still writes output; default behaviour on the pinned tree stays byte-identical (prove it:
   regenerate the lists at the pin and diff against `catalog/ext4/anchors/*.tsv`). Note in the log that the extractors read the v7.3
   layout and older trees need exported copies (`git -c core.protectNTFS=false archive` on Windows).
2. **`tools/corpus/ext4/apply_patches.py` NEWREF**: currently `NEW-(?!R\d\d-)[A-Z0-9]+-\d{3}`. New IDs in pending patches look like
   `NEW-INTERACT-DIRENT-001`, `NEW-Vv2.6.28-001`, `NEW-V1450-001`, `NEW-V316-001`. Widen it to accept them (grep all pending
   `work/fix/*.patch.jsonl` and `work/version/*.patch.jsonl` for `NEW-` IDs and make a test that every one matches and nothing
   else does). Dry-run the script and confirm it lists all pending files and refuses nothing for this reason.
3. **`tools/corpus/common/change_points.py`**: the v1.43.9 reader found change points 17/18 (casefold) given an older-form range
   starting at the cut-off although casefold first appears in e2fsprogs v1.45.0. Find why (likely a past-form case whose `since`
   is missing or clamped) and fix the range derivation so the older-form range starts at the past-form case's `since` (or
   `written_by.from`). Do not rerun on the catalog: the orchestrator reruns after the next merge. Add a small self-test.
4. **Leftover worktrees**: run `git worktree list` in both caches (`C:\Users\MichaelBisbjerg\.cache\corpus-src\linux\v7.3` and
   `...\e2fsprogs\v1.47.4`) and report any extra worktrees. Do not remove anything; list them in the log for the orchestrator.

Log in `work/tooling-fixes.log.md`. Do not commit. Return a short summary.
