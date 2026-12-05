# Unit: invariants merge (corpus-invariants, after step 2; step 3 map check)

Include `_common.md`. Read `.claude/skills/corpus-invariants/SKILL.md` (record, Done means) and `catalog/ext4/work/wave2-notes.md`
(invariant items: overlaps, empty applies_to_cases, rules other areas were to write).

Inputs: `catalog/ext4/work/invariants/<AREA>.{jsonl,map.tsv,log.md}` for the 14 areas, `assign.tsv`,
`catalog/ext4/work/invariants/leads.jsonl` (failure cases retired from the feature catalog; may not exist yet: rerun when it does),
the final `catalog/ext4/cases.jsonl` (read only).

Write `tools/corpus/ext4/invariants/merge.py` (dry-run by default, `--apply`, idempotent) that writes `catalog/ext4/invariants.jsonl`:

1. **Duplicates across areas**: same rule written by two areas (named in the notes: INV-HTREE-022/023 vs INODE-036; INODE-037..041
   vs XATTR/INLINE/HTREE; JOURNAL-043 vs FASTCOMMIT; DIR rows that map to HTREE invariants), found by script (same cited kernel
   function or problem code, similar rule text) and decided by reading both: keep one ID, record the other as an alias in
   `catalog/ext4/work/invariants/merge-decisions.json` and rewrite every map row that pointed to it.
2. **Leads**: each retired failure case's rule is covered by an existing invariant (record which) or becomes a new invariant in its
   area (write it with full fields from the source, same rules as `briefs/inv-area.md`).
3. **Rules other areas were to write** (encrypted journal inode, `s_encryption_level` mount refusal, ...): confirm present, or write.
4. **applies_to_cases** against the final case list: drop IDs that no longer exist or are retired (redirect to the kept case),
   and fill the empty ones named in the notes (INV-DIR-034 lost+found, INV-DIR-039 inline symlink, INV-VERITY-001 + inline, ...).
   Every invariant whose structure has a feature case must name at least one.
5. **Map check** (skill step 3): every row of every list in `catalog/ext4/invariants/*.tsv` appears in exactly one area map with
   invariant IDs or a set-aside reason; write `catalog/ext4/invariants/map.tsv` (`list\titem\tinvariant_ids_or_reason`) and a
   check script `tools/corpus/ext4/invariants/check_map.py` that reports unmapped items and dangling IDs; it must report none.

Then run `python tools/corpus/common/lint-catalog.py catalog/ext4/invariants.jsonl`.

Done: `catalog/ext4/work/invariants/merge.log.md` with invariants by area and class, duplicates resolved, leads handled, map check
output, lint output, and the list of invariants whose class the area worker marked "not settled" (gathered from the area logs and
wave2-notes.md) for the check step. Return a short summary.
