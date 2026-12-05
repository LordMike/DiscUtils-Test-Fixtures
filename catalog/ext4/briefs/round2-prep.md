# Unit: round 2 preparation (lost citations, scope, packets)

Include `_common.md`. Read `work/fix/merge3.log.md`, `briefs/check-packets2.md`, `briefs/check-read.md`, conventions section 3.
Do not write cases.jsonl; write a patch. No commit.

1. **Lost citations.** Merge 3 found that settle `set source` ops removed 227 citations from 191 cases, 49 of them added by earlier
   SINCE / CLAMP / HTREE / EXTENTS / version patches. For each removed citation (diff the `source` lists before and after merge 3:
   use `merge-state.json` / the pre-merge-3 copy the merge kept, or rebuild by replaying), decide by reading the settle log's reason:
   (a) dropped on purpose (the log or the check line says it does not show its claim, or it duplicates another) -> keep dropped;
   (b) dropped by accident (whole-list set built from an older list, no reason given) -> restore it with an `append` op.
   A citation that is the only version-naming one for the case's `since` or `written_by` must be restored unless the log shows it is
   false. Cover the multi-set cases INODE-025, -026, -033 and OWNER-004 explicitly.
2. **Scope.** For DIR-022, DIR-025, HTREE-033, SPECIALINO-020, -022, -025, SUPER-079, SUPER-021: if every writer of the form ends
   before the cut-off (kernel before v2.6.28 and e2fsprogs before v1.41.3; the ext3 driver after v2.6.28 counts as a writer), retire
   with reason "out of scope: written only before the v2.6.28 / e2fsprogs v1.41.3 cut-off" and fix the links of its neighbours
   (`supersedes` of the current case moves to the next in-scope past form or is cleared). Otherwise keep, and log the in-scope writer.
3. **Packets.** Generate round-2 check packets for the IDs in `work/check/round2-ids.txt` (plus any case whose citations you restore)
   with the existing packet script, into `work/check/packets-r2/<area>.jsonl` using the 15 research areas, citation lists only
   (no case wording). Report counts per area.

Output: `work/fix/ROUND2PREP.patch.jsonl` (each op with `why`), `work/fix/ROUND2PREP.log.md`, the packets. Self-check: apply the
patch to a scratch copy, lint 0 problems, `check_refs.py` OK on the copy. Return a short summary with packet counts per area.
