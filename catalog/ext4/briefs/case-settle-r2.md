# Unit: round-2 settle for group `<GROUP>` (areas `<AREAS>`)

Follow `briefs/case-settle.md` with these overrides:
- Inputs: `work/check-r2/<area>.jsonl` and `work/check/packets-r2/<area>.jsonl` for your areas (round-2 checks of cases that had no
  check before or whose citations changed), plus every line of `work/dispatch-queue.md` from "round2-prep done" onward that names
  your case IDs (R2 settle items, decisions, answers).
- Orchestrator decisions to apply where they concern your IDs (each op's `why` names the decision):
  - Manual debugfs field pokes (`set_super_value`, `set_inode_field`) do not count as a writer of a form; an automatic writer,
    including a kernel behind a test mount option, does.
  - CRYPT-001: `since` v4.1 (6ddb2447846a, test_dummy_encryption rw mount set the bit, v4.1..v5.18; removed 5f41fdaea63d v5.19);
    e2fsprogs v1.43 in notes.
  - GROUPS-012: `since` e2fsprogs v1.43 (resize2fs fe12931f leaves s_desc_size 32 when clearing 64bit; no kernel or mke2fs writer).
  - JOURNAL-033: `since` v3.11 (eee06c567844); JOURNAL-059 holds v3.5..v3.10.
  - huge_file `i_blocks` high bits: e2fsprogs v1.41.0 writes them only with HUGE_FILE_FL (1ca1059f), from v1.41.10 by the feature
    alone (5d108070). Decide whether this is a past form worth a case (v1.41.0..v1.41.9 written only before the e2fsprogs cut-off
    v1.41.3? v1.41.3..v1.41.9 are in scope, so yes if the bytes differ) and write it.
  - Any older form shown by a check line (e.g. DIR-015 v2.6.28 rec_len encoding, SYMLINK-016 leftover extent-header bytes in i_data
    for targets under 12 bytes): write the past-form or new case, with cut-off rule (drop if every writer ends before v2.6.28 /
    e2fsprogs v1.41.3).
- Output: `work/settle/R2-<GROUP>.patch.jsonl` and `work/settle/R2-<GROUP>.log.md`. Read the current `catalog/ext4/cases.jsonl`
  (after merge run 4) as your base.
