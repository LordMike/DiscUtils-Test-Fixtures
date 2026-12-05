# Unit: regenerate source-check packets and rerun the reference check (after the wave-2 merge)

Include `_common.md`. Read `briefs/check-prep.md` (what the packets are) and `briefs/xref.md` item 1 (`check_refs.py`).

1. `catalog/ext4/cases.jsonl` now has 784 records; many are new since the packets were made (coverage merge, wave 2). Update
   `tools/corpus/ext4/make_check_packets.py` so every non-retired case lands in exactly one area: cases from the research files keep
   their area; any other case goes to the area whose prefix table row in `briefs/inv-assign.md` names its prefix. Retired cases get
   no packet. Regenerate `catalog/ext4/work/check/packets/<area>.jsonl` (delete the old files first), and report the count per area
   (must total the non-retired count). Packets carry only id, feature, subject, citations (the case's `source` list) as before.
2. Run `python tools/corpus/ext4/check_refs.py` on the merged catalog. Fix nothing in cases.jsonl yourself: list each failure
   (dangling ID, asymmetric interaction, retired case still referenced) in `work/check/refs.log.md` and also write the fixes as a
   patch `work/fix/REFS.patch.jsonl` (area patch format, each op with `why`) for the merge script.

Append to `work/check/prep.log.md`. Return the per-area counts and the check_refs result.
