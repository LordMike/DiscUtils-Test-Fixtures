# invariants check-prep log

1. `tools/corpus/ext4/invariants/tests.py`: expected files are read by `read_expect()`; a file with gzip magic, a NUL byte in its
   first 8 KiB or a `.gz` name is text `<binary>` (only `tests/f_expand`, `expect.1.gz`, qualified). Its `e2fsck_output` stays `yes`
   (expect.2 is text); `problem_codes` and `unmatched` of that row are now empty (were garbage). tests.tsv regenerated: 406 rows;
   no NUL, no CR in the file; `csv.reader(delimiter="\t", quoting=QUOTE_NONE)` gives 407 rows (header + 406), the same as a split on LF.
   `check_map.py` rerun: clean (unmapped 0, not in any list 0, mapped twice 0, dangling 0); row set unchanged.
2. `make_check_packets.py`: 383 packets in `work/invariants/check-packets/<AREA>.jsonl`:
   CRYPT 20, DIR 39, EXTENTS 28, FASTCOMMIT 8, GROUPS 36, HTREE 25, INLINE 12, INODE 38, JOURNAL 43, ORPHAN 19, QUOTA 15,
   SUPER 48, VERITY 18, XATTR 34 (total 383). `sites` = `class_evidence` + `checker` refs verbatim (the refs carry the parenthetical
   text of the cited site; they were not edited). `break_target` is generated mechanically from `break.how`: structure names by
   keyword plus field names (debugfs field arguments, underscore identifiers, backticked names); no sentence copied.
   Limits: the structure list is keyword-based and can name a neighbouring structure (e.g. "inline data" where `i_block` is
   mentioned); 18 packets have `unspecified: see sites` (no field or structure found); a few field lists hold feature-flag or
   command words. Workers rely on `sites` first.
3. `compare_check.py`: tested only on a synthetic SUPER check file in the scratchpad (INVCHECKPREP); no real check output exists
   yet, `catalog/ext4/work/invariants/check/` is not created. Output: `check/compare.jsonl`, `check/compare.summary.md`
   (per-area counts, disagreement IDs, not-at-cited-site IDs, section 7 "not settled" list with class vs class_by_table).
   Section 7 IDs are parsed from the part of each bullet before the first colon.
4. Unresolved: the `class_by_table` rule for `refuse-rw-only` / write-path actions lives in the check brief; compare does not
   re-derive it, it only compares the worker's value with `class`.
