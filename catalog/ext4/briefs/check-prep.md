# Unit: prepare the source-check packets and the compare script

Include `_common.md`.

Step 6 of corpus-discover: for each case, a second worker reads the citation in the pinned source and says what the source states,
WITHOUT seeing the case's wording. This unit prepares the inputs and the comparison tooling. Do not read the case wording beyond what
the script needs.

1. Move the research outputs into the work layout: `catalog/ext4/staging/<area>.*` -> `catalog/ext4/work/research/<area>.*` (git mv
   is not needed; nothing is committed). Update `tools/corpus/ext4/merge_staging.py` (and its decision files) to read the new path,
   rename it `merge_research.py`, and rerun it: `cases.jsonl` and `anchor-map.tsv` must come out byte-identical. Run
   `python tools/corpus/ext4/anchors/check_map.py` and confirm it is still clean.
2. Write `tools/corpus/ext4/make_check_packets.py`: reads `catalog/ext4/cases.jsonl` and writes
   `catalog/ext4/work/check/packets/<area>.jsonl`, one line per case: `{"id", "feature", "subject", "citations": [...]}` where
   `citations` is the case's `source` list unchanged and `subject` is a neutral topic label taken from the feature name only (e.g.
   "EXT4-HTREE"). No name, notes, logical_effect, trigger, proof or other wording. Group features into the 15 areas exactly as in
   `catalog/ext4/work/research/` (the file each case came from decides its area; the merge decision file maps removed duplicates).
3. Write `tools/corpus/ext4/compare_check.py`: input `catalog/ext4/work/check/<area>.jsonl` written by check workers, one line per
   citation: `{"id", "citation_index", "ref", "found": true|false, "states": "<what the source says, one to four sentences>",
   "version_named": "<version string the source names, or null>"}`. It joins each answer with its case and writes
   `catalog/ext4/work/check/compare/<area>.jsonl` with `{"id", "case": {name, logical_effect, notes, since, written_by, basis},
   "answers": [...]}` for every case, plus a summary count per area of cases with any `found: false`. It does not judge agreement
   (a settling worker does that).
4. Run make_check_packets.py and report the case count per area (must total the case count of cases.jsonl).

Output: the scripts, the packets, `catalog/ext4/work/check/prep.log.md`.
