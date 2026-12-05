# Unit: interaction cases for shared resource `<RESOURCE>` (corpus-discover step 4)

Include `_common.md`. Read `.claude/skills/corpus-discover/SKILL.md` step 4 and `.claude/skills/_shared/conventions.md` section 3.

Create a separate interaction case only when combining two features changes the on-disk form or the logic needed to read it,
because they share a resource (a field, a fixed-size area, a pointer). Two mechanical places to look: struct fields more than one
feature reads or writes (`catalog/ext4/anchors/struct-fields.tsv`, `catalog/ext4/anchor-map.tsv`), and places where one feature's
driver code branches on file type or on another feature's flag (grep the pinned source, linux v7.3 `fs/ext4`, `fs/jbd2`,
e2fsprogs v1.47.4 `lib/ext2fs`, `misc`, `e2fsck`).

Your resource: `<RESOURCE>` — `<SCOPE>`.

1. List every pair (or set) of features that share it, with the code site that shows the sharing.
2. For each, check whether `catalog/ext4/cases.jsonl` (read only) already has a case for the combined form (look at
   `interacts_with` and names). If yes, note the ID; if the case misses its `interacts_with` link, write the fix.
3. For each combination that changes the on-disk form or the reading logic and has no case, write a new case (full record per
   section 3: status `hypothesis`, cited `source`, `since` as the earliest release writing the combined form, `<= v2.6.28` at or
   before the cut-off, `interacts_with` naming both parent cases, `requires` in `{"option": "<tool>:<option>", "value"}` form).
   Combinations no driver allows: no case; record the refusal site (it may be an invariant: write it to
   `work/fix/INTERACT-<RESOURCE>.invariant-leads.jsonl`).

Output in `catalog/ext4/work/fix/`: `INTERACT-<RESOURCE>.patch.jsonl` (area patch format; new records `NEW-INTERACT-<RESOURCE>-NNN`
with the feature of the case they belong to), `INTERACT-<RESOURCE>.log.md` (the pair table: pair, site, existing case or new ID or
"no on-disk effect" with reason). Do not write cases.jsonl. Self-check: apply to a scratch copy and lint your new IDs (no hedges,
no unknowns, no forecasts). Other workers handle the other resources; if you find a pair that belongs to another resource, list it
in your log under "for other resources". Return a short summary.
