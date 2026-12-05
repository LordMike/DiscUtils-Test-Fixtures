# Unit: wave 2, case fixes for area group `<AREA>` (corpus-discover steps 3-4 and conventions section 5)

Include `_common.md`. Read `.claude/skills/corpus-discover/SKILL.md` (steps 3, 4, 6, Done means) and
`.claude/skills/_shared/conventions.md` sections 3 and 5 (no hedging, every claim cited, past forms as separate cases with
`supersedes` / `superseded_by`, `variants`, no forecasts).

Your cases: those in `catalog/ext4/cases.jsonl` whose prefix is in your group's row of the table in `briefs/inv-assign.md`
(e.g. `INODE` covers INODE, IFLAGS, TIME, OWNER, SPECIALINO, SPECIAL, LINKS, PROJECT). Another worker is applying `since` and
`requires`/`excludes` to cases.jsonl right now: do not change those two fields except where an item below names a specific `since`
correction. **Do not write cases.jsonl.** Write patches; a merge script applies them.

Work through, for your cases:

1. **Lint.** `python tools/corpus/common/lint-catalog.py catalog/ext4/cases.jsonl` filtered to your IDs: fix every hedge
   ("unknown", "probably", "may", "unverified", "from memory", ...) and every `"unknown"` value (use null), by reading the source
   and writing the definite, cited statement, or by removing the claim (moving a version claim to the ledger).
2. **Items for your area** in `catalog/ext4/work/wave2-notes.md` (search for your prefixes and for "fix worker"): settle each from
   the pinned source and record what you decided.
3. **Ledger rows** in `catalog/ext4/ledger-candidates.jsonl` that concern your cases: each `unverified` row gets a version-naming
   citation (`git log -S` + `git describe --contains` in the cache, or a release note) and becomes `verified`, or its version text
   is dropped with a reason. A row with no number in its version text ("Linux 3.x", "all versions") or a forecast is fixed the
   same way. A verified row that describes an older on-disk form with no past-form case yet: write the past-form case (`since`,
   `written_by.to`, `superseded_by` the current case; the current case gets `supersedes` naming it).
4. **Variants and splits.** A case that hides several forms under one ID (different thresholds, block sizes, both sides of a
   limit) gets `variants` or is split into separate cases (new IDs). `EXT4-NAMES-015` was folded into `EXT4-SUPER-019` earlier by a
   trigger/proof append: undo that and write it back as its own case or as variants (NAMES group only).
5. **Possible duplicates** named in the notes (e.g. new cases vs existing large_dir or journal-csum cases): keep one, retire the
   other with `status: "retired"` and a `notes` reason naming the kept ID.
6. **Case vs invariant.** A case that describes a damaged volume the driver never writes (e.g. a bad-blocks inode pointing outside
   the filesystem) is not a feature case: retire it with the reason "failure case: see invariants" and write the rule to
   `catalog/ext4/work/fix/<AREA>.invariant-leads.jsonl` (`{"rule", "source"}`), for the invariants merge.

Output, all in `catalog/ext4/work/fix/`:
- `<AREA>.patch.jsonl`: one op per line: `{"op": "set", "id", "field", "value"}`, `{"op": "append", "id", "field", "value"}`
  (list fields), `{"op": "new", "record": {...}}` (id `NEW-<AREA>-NNN`; links to other new records by that id), `{"op": "retire",
  "id", "reason"}`. Each op carries `"why"`.
- `<AREA>.ledger.jsonl`: ledger rows to replace (`{"match": {...}, "row": {...}}`) or add.
- `<AREA>.invariant-leads.jsonl` if any; `<AREA>.log.md` with each item and its outcome.

Self-check: apply your patch to a scratch copy of cases.jsonl (scratchpad) with a short script and run the lint on the copy for
your IDs: no hedges, no "unknown" values, no forecasts may remain. Return a short summary: ops by kind, past forms added, ledger
rows verified / dropped, anything not settled.
