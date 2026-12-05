# Unit: invariants, second leads pass (INTERACT leads and later reader-check leads)

Include `_common.md`. Read `.claude/skills/corpus-invariants/SKILL.md` (record, strict/lenient table), `briefs/inv-check.md`
(orchestrator class readings), `work/invariants/settle/apply.log.md`.

**Do NOT run `tools/corpus/ext4/invariants/merge.py --apply`** (it rebuilds from area files and drops the settle edits). Write a
patch and apply it with `tools/corpus/ext4/invariants/apply_settle.py` (extend it to read `work/invariants/settle/S5.patch.jsonl`
with `new` ops if it cannot yet; dry run first).

Inputs: `work/invariants/leads-interact.jsonl` (9 rows from the interaction units), and these reader-check leads collected in
`work/dispatch-queue.md` (search "invariant", "reader-check", "lead"): the `s_log_cluster_size` limit (20 to v7.2, 18 from v7.3; v6.12
refuses above 20), `EXT4_MAX_LOGICAL_BLOCK` change in v5.8, `EXT4_MAX_CLUSTER_LOG_SIZE` 30 -> 28, the VERITY blocksize == PAGE_SIZE
mount check (removed v6.3), the extent depth cap (v4.18), the fast-commit replay length validation (v6.2), the orphan file size cap.

For each lead: covered by an existing invariant (record which, and add the version range to its rule if the check changed across
releases) or a new invariant in its area with full fields from the source. Then rerun the invariants `check_map.py`, lint on
`catalog/ext4/invariants.jsonl`, and `compare_check.py`; fix until clean. Also confirm every `applies_to_cases` ID still exists and is
not retired in `catalog/ext4/cases.jsonl` (cases retired since: DIR-022, DIR-025, HTREE-033, SPECIALINO-020/-022/-025, SUPER-021);
redirect or drop.

Output: `work/invariants/settle/S5.patch.jsonl`, `work/invariants/settle/S5.log.md` (each lead and outcome, counts by area and class
after). No commit. Return a short summary.
