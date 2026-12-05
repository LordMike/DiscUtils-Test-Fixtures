# ext4 check-prep log

Unit: prepare the source-check packets and the compare script (briefs/check-prep.md).

## Step 1: research outputs moved, merge script renamed

- Moved `catalog/ext4/staging/<area>.*` to `catalog/ext4/work/research/<area>.*` (15 areas, 45 files). `staging/` removed.
- `tools/corpus/ext4/merge_staging.py` renamed to `merge_research.py`; it reads and writes the new path. Comments in
  `merge_decisions.json` and `merge_additions.json` now name `merge_research.py`.
- Rerun: `cases.jsonl` (693 cases) and `anchor-map.tsv` are byte-identical to the previous output (sha256 checked).
  `version-notes.jsonl` is also byte-identical.
- `not-covered.md` differs only in its generated header line, which now names `merge_research.py`.
- `python tools/corpus/ext4/anchors/check_map.py`: clean (1183 anchor items, 152 not-relevant, 693 cases, 0 unmapped, 0 missing,
  0 extra, 0 duplicate).
- Merge report, for the record: 782 staged, 91 duplicates removed, 2 added from `merge_additions.json`; 16 cases recorded as
  `basis: specified` without a doc citation were set to `observed` by the merge (existing normalisation, unchanged).

## Step 2: packets

- `tools/corpus/ext4/make_check_packets.py` written. Run result: 693 lines across 15 area files in
  `catalog/ext4/work/check/packets/<area>.jsonl`, equal to the case count of `cases.jsonl`.
- Each line: `{"id", "feature", "subject", "citations"}`. `citations` is the case's `source` list unchanged. `subject` is the
  feature name (for example `EXT4-HTREE`). No name, notes, logical_effect, trigger, proof or other wording is written.
- Area assignment: each case takes the area of the research file it appears in. Two cases are not in any research file because
  they came from `merge_additions.json`: `EXT4-DIR-020` and `EXT4-HTREE-025`. Both were placed in `dir` by feature majority
  (the `dir` research file holds the most cases of `EXT4-DIR` and `EXT4-HTREE`). The script prints each such placement.
- Packet counts per area: blockmap 27, crypt 48, dir 39, extents 27, inline 30, inode 70, integrity 61, journal 70, layout 88,
  names 16, special 19, state 38, super 93, time 25, xattr 42. Total 693.

## Step 3: compare script

- `tools/corpus/ext4/compare_check.py` written. Reads `cases.jsonl`, `work/check/packets/<area>.jsonl` and the check answers
  `work/check/<area>.jsonl`. Writes `work/check/compare/<area>.jsonl` (one line per packet case, with `case` fields name,
  logical_effect, notes, since, written_by, basis, and `answers` sorted by `citation_index`), and `work/check/compare/summary.json`
  (per area: cases, cases with answers, cases with any `found: false`).
- Checks: each answer has all required keys, `found` is boolean, and the answer's id is in its area's packet. Problems are printed
  and make the exit code 1. It does not judge agreement.
- Tested on a scratch copy with two synthetic answers (one `found: true`, one `found: false`): the join and the summary were
  correct. The scratch copy was removed. With no answers present the script runs and writes empty `answers` for all 693 cases.
- The real `work/check/compare/` directory was not left behind; it is produced when check answers exist.

## Unresolved

- None in the unit's scope. The check workers have not run; there are no answers yet, so compare output is empty.

## Regeneration after the wave-2 merge (check-packets2)

- `make_check_packets.py` now skips retired cases (36) and puts a case missing from the research files into the area named
  by its prefix row in `briefs/inv-assign.md` (area name lower-cased, 14 invariant areas). Old packet files were deleted first.
- The prefix table names invariant areas; `make_check_packets.py` maps the six that are not research areas (fastcommit -> journal,
  groups -> layout, htree -> dir, orphan -> state, quota -> integrity, verity -> integrity), and a prefix whose research cases
  sit in one research area follows them (CASEFOLD -> crypt, SPECIALINO -> layout). One packet file per research area, 15 files.
- Counts (total 748 = 784 records - 36 retired; the 2 `not-relevant` cases get packets): blockmap 27, crypt 58, dir 47,
  extents 41, inline 30, inode 71, integrity 61, journal 74, layout 103, names 17, special 19, state 37, super 89, time 27, xattr 47.
- check_refs.py: see `refs.log.md` (FAIL: 38 asymmetric links involving retired cases; the JOURNAL-053 link is accepted by a
  new rule; REFS.patch.jsonl has 23 ops and passes on a scratch copy).
