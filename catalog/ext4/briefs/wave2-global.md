# Unit: wave 2, global fields: `since` and `requires`/`excludes` (corpus-discover; conventions section 3)

Include `_common.md`. Read `.claude/skills/_shared/conventions.md` section 3 (the `since`, `requires`/`excludes` rows) and 5.
You are the only writer of `catalog/ext4/cases.jsonl` during this unit, and you change it only through scripts that read a
decisions file (no hand edits). Keep every script idempotent and dry-run by default (`--apply` writes).

## A. `since`

Inputs: `catalog/ext4/work/since/{since.jsonl (677), unresolved.jsonl (16), since.log.md}`, `checkpoints.json` (cut-off v2.6.28).

1. Script `tools/corpus/ext4/apply_since.py`: for every case with no `since`, take the row from since.jsonl. A release older than
   v2.6.28 (including `<= v2.6.12`) is written as `"<= v2.6.28"`, with the found commit kept in the citation. The citation goes
   into `source` as `{"kind": "kernel-history"|"e2fsprogs-history", "ref": "<commit12> <subject>", "at": "<release>"}`.
2. **Review the weak ones before applying**: rows with `symbol_kind` = `function` (about 257) found the first commit of a
   *function* name, which can be older or newer than the form itself. For each such row after the cut-off, open the case and the
   commit (`git show` in the cache) and confirm the commit introduces the form the case describes; if not, find the right symbol
   (a flag, field or constant the form depends on) and rerun `tools/corpus/ext4/find_since.py` for it. Rows at or before the
   cut-off need no review (they clamp to `"<= v2.6.28"`). Record each decision in `catalog/ext4/work/since/review.jsonl`.
3. **Unresolved (16)**: settle each from the source history, or, if no version-naming citation can be found, write the case's
   `since` as `"<= v2.6.28"` only when the form is shown to exist at the v2.6.28 tag (check the tag in the cache); otherwise move
   the claim to `ledger-candidates.jsonl` as `unverified` and record why in the log. EXT4-SYMLINK-010's "(since unknown)" is one
   of these.
4. Cases whose existing `since` holds wording like "since unknown": same treatment.

## B. `requires` / `excludes`

About 1,000 entries are free text (`"mount -o acl"`, `"mkfs -O ext_attr"`). Normalise each to one of the three forms in section 3:
`{"option": "<tool>:<option>", "value": "<value>"}` with the option key exactly as an `item` of
`catalog/ext4/anchors/tool-options.tsv` (e.g. `mke2fs:-O`; note the anchor list names the tool `mke2fs`, so use that, and use
`^feature` for off), `{"mount": "<option>"}` with the option as in `catalog/ext4/anchors/mount-options.tsv` (without the `mount:`
prefix), or `{"case": "<CASE-ID>"}`. Write the mapping from each distinct free-text string to its normalised entries as
`catalog/ext4/work/global/requires-map.json` (one string can become several entries, e.g. `"mkfs -O extent,huge_file"`), by script
where the pattern is clear and by reading the case where it is not. A condition that is not an option moves to the case's `trigger`
text (append, do not replace) and is listed in the log. Apply with `tools/corpus/ext4/normalise_requires.py`.

## Check

Run `python tools/corpus/common/lint-catalog.py catalog/ext4/cases.jsonl`. After this unit there must be no `no 'since'` and no
`not machine-readable` problems left (the remaining hedges and `unknown` values are for the area workers). Write
`catalog/ext4/work/global/global.log.md`: since applied / reviewed / changed / clamped / unresolved-to-ledger counts, requires
strings mapped, conditions moved to trigger, and the lint count before and after. Return a short summary.
