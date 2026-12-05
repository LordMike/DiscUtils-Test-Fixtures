# Unit: merge run 5 (round-2 settle, v3.16 delta)

Include `_common.md`. Read `briefs/merge-run3.md`, `work/fix/merge4.log.md`. Same script, rules and checks. No commit.

Inputs: `work/settle/R2-{JSD,XNS,CILS,ITEI}.patch.jsonl` (+ logs), `work/version/v3.16-delta.patch.jsonl`.

1. Dry run, `--apply --rebase` (sets before appends; decisions in `work/fix/merge-decisions.json`). Cut-off rule on the new past forms.
2. Anchor map (`catalog/ext4/anchor-map.tsv` via the existing map tooling): the items below lose their retired cases; where no case
   remains set `not-relevant` with reason "defined, never written by kernel or e2fsprogs": `EXT4_FEATURE_RO_COMPAT_REPLICA`,
   `e2p:replica`, `ext4_super_block.s_snapshot_inum`, `.s_snapshot_id`, `.s_snapshot_r_blocks_count`, `.s_snapshot_list`,
   `.s_lpf_ino`; `EXT2_FEATURE_COMPAT_EXCLUDE_BITMAP` and `e2p:snapshot_bitmap` drop FEATURES-015 and keep FEATURES-007. Check that
   FEATURES-007 itself has an automatic writer; if not, report it.
3. `normalise_catalog.py`, then run until clean: lint-catalog.py, anchors/check_map.py, check_refs.py, coverage.py.
4. **Writer audit (report only, decide nothing):** list every non-retired case whose `written_by.from` is null, with its `since`,
   `written_by.option` / notes text on who writes it, and one line on whether any automatic writer (kernel code path, mke2fs, tune2fs,
   e2fsck, resize2fs, e2fsck/fuse2fs; NOT manual debugfs field pokes or `debugfs feature`) exists per the case's citations. Output
   `work/fix/writer-audit.tsv` (`id\tsince\tautomatic_writer_found\tevidence`).
5. Rerun change_points.py; report checkpoint set and diff from {linux v2.6.28, v3.8, v3.16, v4.19, v5.15, v6.12; e2fsprogs v1.41.3,
   v1.43.9, v1.45.0}; for any new checkpoint release list its change-point indexes.

Done: `work/fix/merge5.log.md`. Return a short summary with case count, retirements, checkpoint diff and writer-audit counts.
