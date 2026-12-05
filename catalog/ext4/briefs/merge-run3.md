# Unit: merge run 3 (settle patches, v4.19/v5.15 reads, catalog-wide normalisation)

Include `_common.md`. Read `briefs/wave2-patch-merge.md`, `briefs/merge-run.md`, `work/fix/merge2.log.md`, and every line of
`work/dispatch-queue.md` after "settle INTEGRITY done" (they name the conflicts and merge items below). You are the only writer of
`catalog/ext4/cases.jsonl` during this unit. No commit.

Inputs: `work/settle/{LAYOUT,SUPER,INODE,JOURNAL,INTEGRITY,CRYPT,DIR,XATTR,EXTINL,STSPEC,BTN}.patch.jsonl` (+ logs),
`work/version/{v4.19,v5.15}.patch.jsonl` (+ logs).

1. Extend `tools/corpus/ext4/apply_patches.py` to read `work/settle/*.patch.jsonl` (`NEW-SETTLE-*` ids). Apply settle patches
   before the version reads; several settle patches `set` the whole `source` list, so a later `append` of the same case must still land.
2. Conflicts (record each in `work/fix/merge-decisions.json`, decided by reading both logs and the cited commits with the rule "the
   earliest release, kernel or tool, that writes the form on disk"):
   - TIME-029 `since` (CLAMP v4.19 vs BTN <= v2.6.28): decide by what the case's form is; if it mixes `s_mkfs_time` and its `_hi`
     byte, keep the base case at <= v2.6.28 and state the v4.19 `_hi` byte as a variant or a split.
   - MMP-006 (CLAMP v3.0 vs SUPER e2fsprogs v1.42); FEATURES-009 (CLAMP v1.42.1 vs SUPER v1.41.13 after the replica split).
   - Any other same-field conflict the dry run lists.
3. Cut-off scope: a past-form case whose every writer ends before the cut-off (kernel before v2.6.28 and e2fsprogs before v1.41.3)
   is out of scope: skip its `new` op and the ops that reference it (`drop_new`), and log it. Known: NEW-SETTLE-INODE-001
   (i_extra_isize 24), NEW-SETTLE-DIR-001 (e2fsck -fD sorted linear dir, 1.28..1.40.4); check every new past form. A form the ext3
   driver wrote after v2.6.28 stays in scope. Clamp all older `since` values to "<= v2.6.28" as before.
4. Catalog-wide normalisation, by script, logged per case:
   - `written_by.from` / `.to`: a release string (`vX.Y`, `e2fsprogs vX.Y[.Z]`, `<= v2.6.28`) or null. Respell "e2fsprogs 1.42" etc.;
     free text ("any", config options) -> null with the text moved into `notes`. List every value you set to null.
   - Notes naming a case ID that no longer exists ("Merged EXT4-...") -> "Also covers: <old id>" wording, no dangling reference.
   - `requires`/`excludes` option key `mkfs.ext4:-O` -> `mke2fs:-O`.
   - INODE-038: `since` consistent with `written_by.from` v2.6.25 (-> "<= v2.6.28" after clamp).
   - DIR-023: drop `requires ^dir_index` if its trigger does not need it (read the trigger).
   - SUPER-021 has two successors (SUPER-019, -020): second predecessor rule (notes), `check_refs.py` passes.
   - Quota: hidden quota inode forms keep a writer of e2fsprogs v1.42 where they are written by mke2fs/tune2fs -O quota; check the
     QUOTA cases the INTEGRITY written_by pass moved to kernel releases (QUOTA-004..008, -011) and log the result.
5. Flag (do not decide): every case of FASTCOMMIT, VERITY, fscrypt v2 (CRYPT), EAINODE, CASEFOLD, ORPHAN-file features whose `since`
   is "<= v2.6.28": list them in the log for round 2.
6. Run until clean: lint-catalog.py, anchors/check_map.py (add map rows for new cases whose structure is an anchor item; list them),
   check_refs.py, coverage.py. Rerun `tools/corpus/common/change_points.py`; report checkpoint set and diff from
   {linux v2.6.28, v3.16, v4.19, v5.15; e2fsprogs v1.41.3, v1.43.9, v1.45.0}.
7. Write `work/check/round2-ids.txt`: every non-retired case ID that has no line in any `work/check/packets/*.jsonl`, plus every case
   whose `source` list was changed in this merge by a `new` op or the version reads (one ID per line). Round 2 checks these.

Done: `work/fix/merge3.log.md` (ops per input file, new IDs, dropped out-of-scope forms, decisions, normalisation counts, flagged
cases, tool outputs, checkpoint diff, round-2 count). Return a short summary.
