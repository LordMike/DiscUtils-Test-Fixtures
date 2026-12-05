# ledger: version-notes to ledger-candidates

- Renamed `catalog/ext4/version-notes.jsonl` to `catalog/ext4/ledger-candidates.jsonl`. Line count unchanged: 159.
- `tools/corpus/ext4/merge_research.py`: output name (docstring line 13 and the write at line 504) now `ledger-candidates.jsonl`. The research work-file inputs (`work/research/<area>.version-notes.jsonl`) were left as they are, since those are worker outputs named by the research step, not the catalog file.
- Checked every citation against the source cache (C:\Users\MichaelBisbjerg\.cache\corpus-src, linux v7.3, e2fsprogs v1.47.4). All cited files exist; all symbols found except tokens too short for the check (PRS, UI notes, first paragraph, -I), which were read by hand.
- Status: 96 verified, 63 unverified.
  - verified: the cited text names the claimed version (a RelNotes file for that version, a pinned-tag citation for a "present in v7.3 / v1.47.4" claim, or the text itself, e.g. fsverity.rst "In Linux v6.3" and ext4.5.in `orphan_file ext4 5.15`). `version_citation` points at the matching citation.
  - unverified: a version in the claim is not named by any cited text (e.g. kernel 5.10, 5.15, 5.5, 3.6/4.5 claims cited only to code), or the claim is from memory, or the claim has no version.
- `versions` set to null (10 rows): the two literal "unknown" values (the ext3 allocation row and the inode timestamps row) and other placeholders with no version (`n/a`, "release unknown", "exact version unknown", "since unknown", "version unknown", "not stated in pinned sources").
- `confidence` kept as it was. No claims added.

## Unresolved
- Rows whose claimed kernel version is not named by any of their own citations stay unverified (for example row with "Linux >= 5.10" in jbd2, "Linux 5.15" in the orphan_file row, "Linux 6.2" for signed xattr hashes, and the from-memory rows). A later pass could add a citation for them, but this unit did not add claims.
- Row with "kernel 2.6.37 and later / e2fsprogs 1.42": the 2.6.37 part is cited (mke2fs.c), the 1.42 part is not; unverified.
