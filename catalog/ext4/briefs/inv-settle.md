# Unit: settle invariant classes, group `<GROUP>` (corpus-invariants step 4, settle)

Include `_common.md`. Read `.claude/skills/corpus-invariants/SKILL.md` (Strict and lenient table, record, step 4) and
`briefs/inv-check.md` including the readings at its end.

Inputs: `catalog/ext4/invariants.jsonl` (read only), `catalog/ext4/work/invariants/check/compare.jsonl` and `compare.summary.md`,
the check outputs and logs `work/invariants/check/<AREA>.{jsonl,log.md}`, section 7 of `work/invariants/merge.log.md` (classes
"not settled"), and the orchestrator notes in `work/dispatch-queue.md` (lines starting "inv-check").

Your invariants: every invariant of areas `<AREAS>` that (a) disagrees in compare.jsonl, (b) is not-at-cited-site, or (c) is in the
section 7 "not settled" list.

Readings to apply uniformly (orchestrator decisions, all flagged for the user):
- `ext4_error()` / `EXT4_ERROR_INODE` with no error code returned to the caller: `warn-continue` (the mke2fs default `s_errors` is
  continue), so not strict by the kernel; the class follows e2fsck unless another row applies.
- A kernel refusal on any read, mount or replay path is strict; on write, alloc, free or lazy-init paths only, the class follows
  e2fsck. A refusal of read-write mounts only (`refuse-rw-only`) counts as tolerated for a read-only reader.
- e2fsck only reports or aborts and the kernel tolerates: lenient. A loop is strict always (table row).
- Kernel checks conditional on a feature (e.g. only with metadata_csum): strict under that feature; write the condition into the
  rule and `expected`.

For each invariant: read the cited sites and the checker's answer, decide the class from the source and the table, and fix wrong
sites (name the right one). Write `catalog/ext4/work/invariants/settle/<GROUP>.patch.jsonl`: `{"op": "set", "id", "field", "value",
"why"}` for `class`, `class_evidence`, `checker`, `expected`, `rule` (only to add a condition), `source`. Every decision also goes
to `work/invariants/settle/<GROUP>.log.md` with the reading used. Do not write invariants.jsonl. Return counts: settled strict,
settled lenient, class changed, sites fixed, anything left open.
