# Unit: turn version-notes into ledger-candidates

Include `_common.md`.

1. Rename `catalog/ext4/version-notes.jsonl` to `catalog/ext4/ledger-candidates.jsonl` and update any script that writes it
   (`tools/corpus/ext4/merge_research.py`) to the new name.
2. For each line, open every citation it gives in the source cache and check whether the cited text names the version the line
   claims (e.g. a RelNotes heading "E2fsprogs 1.43", a code comment "since 4.x"). Set `"status": "verified"` only if it does, with
   `"version_citation": {kind, ref, at}` pointing at the exact place; otherwise `"status": "unverified"`.
3. Replace every `"versions": "unknown"` (or similar) with `null`.
4. Keep all other fields. Do not add claims of your own.

Done: line count unchanged, counts of verified / unverified in `catalog/ext4/work/ledger/ledger.log.md`.
