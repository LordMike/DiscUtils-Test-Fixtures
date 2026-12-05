# Unit: presort rerun, skip merge and reading groups (corpus-discover step 6a, end of item 3 and set-up of item 4)

Include `_common.md`. Read `.claude/skills/corpus-discover/SKILL.md` step 6a first (it now sets the e2fsprogs test suite aside).
Inputs: `tools/corpus/ext4/coverage.py`, `catalog/ext4/anchors/*.tsv` (struct-fields.tsv is new), `catalog/ext4/work/coverage/
{presort.tsv, triage-dirs.tsv, triage-*.tsv, citation-fixes.jsonl}`.

1. **Rerun the presort** with the current anchor lists (struct-fields.tsv now comes from the libclang extractor). Record in
   `presort.log.md` how many files moved bucket and which ones. Every file must still be accounted for (the script exits non-zero
   otherwise).
2. **Test suite.** The whole e2fsprogs `tests/` directory is set aside with the reason `read by corpus-invariants`, whatever its
   presort bucket or triage decision. One row for the directory. It does not go to reading.
3. **Merge triage skips by script** (extend `coverage.py` or add `tools/corpus/ext4/merge_triage.py`): append every `skip` row from
   `triage-*.tsv` outside `tests/` to `catalog/ext4/sources-skipped.tsv` (create it with header `repo\tpath\treason` if missing;
   no duplicate paths). A file that moved to bucket `read` in step 1 is not skipped. A file newly in bucket `triage` after step 1
   with no triage decision: list it in the log and put it in a reading group (unsure goes to reading).
4. **Form reading groups** from everything left to read (bucket `read` plus triage `read`, excluding `tests/` and excluding files
   already cited): groups of about 10,000 lines, files of one directory together, a file over 10,000 lines alone. Write
   `catalog/ext4/work/coverage/groups.tsv` (`group\trepo\tpath\tlines`) and print one line per group (name, files, lines).
5. Reconcile: cited + skipped + in a group = all files under `paths`. Print it; exit non-zero on a mismatch.

Done: `presort.log.md` updated with the bucket moves, skip count appended, group list and the reconciliation. Return a short summary.
