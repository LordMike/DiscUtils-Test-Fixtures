# Unit: last since traces, then the rebase run of the patch merge

Include `_common.md`. Read conventions section 3, `work/fix/SINCE3.log.md`, `work/fix/merge.log.md` and
`work/fix/merge-decisions.json`.

1. **Trace** (rule: `since` = earliest release, kernel or tool, that writes the form on disk; `<= v2.6.28` at or before the
   cut-off, cited by the v2.6.28 tag or a pre-cut-off commit):
   - EXTENTS-031/-032: set to v3.0 from 47ea3bb59cf4 (the split-extent rewrite), but SINCE3 found the zero-out began in
     3977c965ec35 (v2.6.26-rc1) and EXTENTS-027..029 clamp. Check whether the 031/032 on-disk shapes were already written at
     v2.6.28 (031 was reported new in v7.0-rc1 by the EXTENTS worker: keep that if the source agrees).
   - BIGALLOC-* and other cases whose `since` is `e2fsprogs v1.42` citing only an e2fsck bugfix RelNotes line: find the commit
     that introduced the writer and cite it (or correct the value).
   Write `work/fix/SINCE4.patch.jsonl` (area patch format, each op with `why`) and `SINCE4.log.md`.
2. **Decisions.** The merge chose `e2fsprogs v1.45.7` for CASEFOLD-015/-019. SINCE3 shows v5.13 is right (v5.12 refuses the mount
   with encoding plus encryption; e2fsck 61421ee5 only rewrites existing directories and no e2fsprogs tool creates an encrypted
   casefolded directory). Update `merge-decisions.json` so the rebase run sets CASEFOLD-015..019 to v5.13 as SINCE3 does, with that
   reason, and make sure no stored decision overrides any other SINCE3/SINCE4 value.
3. **Rebase run.** Run `python tools/corpus/ext4/apply_patches.py` (dry run), check the pending files are SINCE3, SINCE4, LINKS
   and CSUM.ledger only, then `--apply --rebase`. Run the lint on cases.jsonl, `tools/corpus/ext4/anchors/check_map.py` and
   `tools/corpus/ext4/coverage.py`; all must be clean. Append the run and the outputs to `work/fix/merge.log.md`.

Another worker is reading cases.jsonl for the invariants merge (read only); you are the only writer. Return a short summary.
