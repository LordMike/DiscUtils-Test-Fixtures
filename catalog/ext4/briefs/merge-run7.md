# Unit: merge run 7 (change-point decisions, v1.42.4, ledger assembly)

Include `_common.md`. Read `briefs/merge-run3.md`, `briefs/merge-run6.md`, `work/fix/merge6.log.md`, `briefs/survey-decide.md`,
and the five `work/ledger/decide-*.log.md`. Same script (`tools/corpus/ext4/apply_patches.py`), rules and checks. No commit.
Do not touch `invariants.jsonl` (another worker is applying S6 through `apply_settle.py`); never run `merge.py --apply`.

Inputs: `work/ledger/decide-{0-19,20-39,40-59,60-79,80-98}.patch.jsonl`, `work/version/v1.42.4.patch.jsonl`.
Extend apply_patches.py to read `work/ledger/*.patch.jsonl` if it does not already (state keyed `ledger/<name>`).

1. Duplicates (record in merge-decisions.json; do not edit patch files):
   - NEW-DECIDE-20-002 and NEW-DECIDE-80-001 are the same form (xattr block with signed and unsigned hash entries). Keep 80-001;
     drop 20-002 (`drop_new`). Ledger records that name 20-002 name the kept case.
   - NEW-DECIDE-0-002 (mixed 28/32-byte i_extra_isize) and NEW-DECIDE-40-002 (28 or 4 raised to 32 on first write by v4.4+):
     read both. If they describe the same on-disk form, keep one and merge the other's `interacts_with`/notes into it; if they
     differ (e.g. one is the volume mix, the other the per-inode migration), keep both and say why in the log.
   - Check every other NEW-DECIDE-* against existing live cases and each other the same way.
2. Decisions on ledger records (apply when assembling; record each in the log):
   - fuse2fs counts as an automatic writer (existing rule). For indexes 67, 68 (fuse2fs error log without errcode) and 73, 74, 75
     (`ext2fs_unlink` old delete-entry form): verify against e2fsprogs v1.47.4 `fuse2fs` source that fuse2fs really writes that form
     on a normal operation. If it does: `recorded_as` latest-with-option, `option` "fuse2fs (e2fsprogs v1.47.4)", keep the older
     kernel in `notes` as an alternative; also add fuse2fs to the cases' `written_by` if missing. If not: leave as decided.
     debugfs `rm` never counts.
   - Indexes 40, 41, 43 name linux v3.6, which is not a checkpoint. Determine from source whether a checkpoint kernel (v2.6.28,
     v3.8, v3.16) writes the same form. Note: v3.8 uses `extent_max_zeroout_kb` as bytes (4f42f80a8f08, fixed v3.9-rc4); v2.6.28
     lacks the i_size condition added in v2.6.35. If one does, use it. If none does, add linux v3.6 to `checkpoints.json`
     with the indexes it covers, and do a delta read of v3.6 for those change points only (check the cases' `since`/forms hold at
     that tag; extractors with `--at-tag`); write `work/version/v3.6.log.md` (and patch if needed, applied in this run).
   - Index 4: `at` is e2fsprogs v1.42.13 (c6889a64), not v1.42. Correct the row in `ledger-candidates.jsonl` too.
   - Index 8: the claim that debugfs can set the error fields holds only for later releases (not v1.42.4); fix the wording.
   - Index 42: ORPHAN-001 ledger row: v3.6 already wrote no orphan list on a no-journal mount; v3.7 changed only the test. Correct
     the candidate row and the record.
   - `work/version/v3.8.log.md`: correct the claim that v3.8 zero-fills at the 32 KiB default (4f42f80a8f08).
   - Extra record keys (`per_case`, `note`, `notes`, `new_cases`, `parts`) are allowed; normalise `note` to `notes`.
3. Dry run, `--apply --rebase`, `normalise_catalog.py`.
4. Assemble `catalog/ext4/ledger.jsonl`: one record per change point (99, index order, ids EXT4-V-000..098), NEW-DECIDE-* ids
   replaced by the assigned case ids, dropped ids replaced by the kept id. Every case id named must exist (live or retired; say
   which retired ones are named). Write a small checker `tools/corpus/ext4/check_ledger.py` (count, unique ids, ids exist,
   `driver_needed` releases are in `checkpoints.json` or "latest") and run it.
5. Run until clean: lint-catalog.py, anchors/check_map.py, check_refs.py, coverage.py, check_ledger.py.
6. Rerun change_points.py after the ledger-candidates corrections; report checkpoint set and diff from {linux v2.6.28, v3.8, v3.16,
   v4.19, v5.10, v6.12; e2fsprogs v1.41.3, v1.42.4, v1.43.9, v1.45.0} (plus v3.6 if you added it). For any new checkpoint list its
   indexes; do not read it (report it).

Done: `work/fix/merge7.log.md`. Return a short summary: case counts (total / live / retired / not-relevant), new case ids with
features, duplicate outcomes, fuse2fs outcome, v3.6 outcome, ledger counts by `recorded_as`, drivers needed (union), checkpoint diff,
check outputs.
