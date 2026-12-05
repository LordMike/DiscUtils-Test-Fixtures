# Unit: merge run 2 (interaction, checkpoint, clamp, refs patches)

Include `_common.md`. Read `briefs/wave2-patch-merge.md` (rules still apply) and `work/tooling-fixes.log.md`.
You are the only writer of `catalog/ext4/cases.jsonl` and `ledger-candidates.jsonl` during this unit.

Inputs:
- `work/fix/REFS.patch.jsonl`, `work/fix/INTERACT-{IBLOCK,IEXTRA,DIRENT,XBLOCK,GROUPS,SBJOURNAL}.patch.jsonl` (+ logs, `*.invariant-leads.jsonl`)
- `work/version/{v2.6.28,v3.16,v6.1,v1.41.3,v1.42.11,v1.43.9,v1.45.0}.patch.jsonl` (+ `*.log.md`)
- `work/fix/CLAMP.patch.jsonl` + `CLAMP.log.md` (apply last: its `since` values win over checkpoint patches for the same case
  unless a checkpoint log cites a version-naming commit that contradicts it; record each such conflict in merge-decisions.json)

Steps:
1. Extend `tools/corpus/ext4/apply_patches.py` to read `work/version/*.patch.jsonl` in addition to `work/fix/*.patch.jsonl`
   (input glob, not copying files). Keep already-applied patches idempotent (hashes in merge-state.json).
2. Dry run; resolve every refusal/conflict by reading the logs and source, recording decisions in `work/fix/merge-decisions.json`.
   Known: `NEW-Vv2.6.28-003` is dropped by the clamp audit, so skip its `new` op and the `EXT4-CRYPT-005 supersedes NEW-Vv2.6.28-003`
   op (decision entry, do not edit the patch file). Several readers used `NEW-V1450-*`, `NEW-V316-*`, `NEW-V1413-*` ids: fine.
3. `--apply --rebase`. Then:
   - symmetrise every `supersedes`/`superseded_by` pair involving new IDs (English direction: current carries `supersedes`);
   - a second predecessor of one current case goes in the current case's `notes` naming it (CASEFOLD-001 and the ascii
     `s_encoding` form from v1.45.0 are known); `tools/corpus/ext4/check_refs.py` must pass;
   - XATTR-010 `written_by.to` must be a release string or null (read its source; no free text);
   - collect all INTERACT `*.invariant-leads.jsonl` into `work/invariants/leads-interact.jsonl` (do not touch invariants.jsonl).
4. Run and fix until clean: `python tools/corpus/common/lint-catalog.py catalog/ext4/cases.jsonl`,
   `tools/corpus/ext4/anchors/check_map.py` (new or dropped cases may need map rows: list them in the log, and add rows for new
   cases whose structure is an anchor item; the ECOMPR anchor item becomes `not-relevant: defined, never written by kernel or
   e2fsprogs (git grep at v2.6.28, v3.19, e2fsprogs v1.41.3, v1.42.11)`), `tools/corpus/ext4/coverage.py`, `check_refs.py`.
5. Rerun `python tools/corpus/common/change_points.py` for ext4 to regenerate `catalog/ext4/checkpoints.json`; report the count
   and any change from the 7 checkpoints.

Done: `work/fix/merge2.log.md` (ops per input file, new IDs assigned, decisions, tool outputs, checkpoint diff). No commit.
Return a short summary.
