# Unit: trace the `since` items the second since review left unsettled

Include `_common.md`. Read `.claude/skills/_shared/conventions.md` section 3 (`since`, citations) and `work/fix/SINCE.log.md`
(its unresolved list) and `work/since/review2.jsonl`. Rule: `since` is the earliest release, kernel or tool, that writes the form
on disk; at or before v2.6.28 it is `"<= v2.6.28"` cited by the v2.6.28 tag or a pre-cut-off commit; otherwise a version-naming
citation (`git log -S`/`-G` + `git describe --contains` in the cache, or RelNotes).

Items: EXTENTS-018 (v4.19, untraced); SUPER-054 (v3.2; field earlier as `s_overhead_blocks`?); EXTENTS-027..029 (8-block zero-out,
`EXT4_EXT_ZERO_LEN` at v2.6.28: clamp?); CASEFOLD-005/-007 (v5.2: open b886ee3e778e flag inheritance); CRYPT-020/-022 (v4.1:
open the filename / inline code); CASEFOLD-004/-006/-011 (kernel v5.2 vs e2fsprogs 1.45.1) and CASEFOLD-015..019 (kernel v5.13 vs
e2fsprogs v1.45.7; does any e2fsprogs tool write an encrypted casefolded directory?); QUOTA-001..003 (kernel hidden-quota release
vs e2fsprogs v1.42); the free-text rows SINCE only reformatted to an e2fsprogs release with no new citation (list them from
review2.jsonl, add a citation to each or correct it). SYMLINK-011 is retired: skip it.

Do not write cases.jsonl (another worker is merging now). Output `catalog/ext4/work/fix/SINCE3.patch.jsonl` (area patch format,
`set` since and `append` source, each with `why`) and `SINCE3.log.md`. Return a short summary of each item's value and citation.
