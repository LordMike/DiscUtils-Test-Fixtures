# Invariant settle patches: apply log

Tool: `tools/corpus/ext4/invariants/apply_settle.py` (dry run by default, `--apply` writes; idempotent: a second `--apply` changes nothing, ops on a folded ID are skipped). It refuses unknown IDs, unknown fields, a bad `class` or `expected`, and lists any two `set` ops on one (id, field) with different values: there were none. Writes `catalog/ext4/invariants.jsonl`, `catalog/ext4/invariants/map.tsv`, `catalog/ext4/work/invariants/merge-decisions.json` (new key `settle_folded`). `merge.py` was not rerun (it rebuilds from the area files and would drop the settle edits).

## Ops applied
S1 51, S2 49, S3 40, S4 17 = 157 ops (150 `set`, 1 `fold`, 6 `set` ops that name HTREE-002 are skipped on a rerun because it is folded). Fields changed in the file: class 35, class_evidence 39, expected 34, checker 7, rule 11, source 4, break 6, since 1 (no-op sets, values already equal, are not counted).

S4 (written by this unit, `S4.patch.jsonl`, each op carries `why`):
- HTREE-004 `break`: needs a `metadata_csum` image; `break.how` says so, and that without it the reader tolerates. `expected` holds only error/tolerate per mode, so conditions go in `rule` and `break.how`.
- HTREE-002 folded into INODE-041 (same `__ext4_iget` refusal, same PR_1_HTREE_SET): union of applies_to_cases (now EXT4-HTREE-002, -018), class_evidence, checker, examples, source; map row `problem-codes PR_1_HTREE_SET` rewritten to INODE-041; alias recorded in `merge-decisions.json` `settle_folded`. INODE-041 now has the rule of both halves and a `break` that names the `metadata_csum` condition.
- CRYPT-003: rule and `break.how` state the split (lookup, readdir, unlink proceed; open and symlink read fail with -EINVAL); class strict, expected error/error. Sources: fs/crypto/fname.c (allow_unsupported true "so that files with an unsupported encryption policy can be deleted"), keysetup.c `fscrypt_get_encryption_info`, hooks.c.
- JOURNAL-017: rule and `break.how` say a `noload`/`norecovery` mount skips the check (`ext4_fill_super` calls `ext4_load_and_init_journal` only when `!test_opt(sb, NOLOAD)`, super.c v7.3 line 5541).
- Coordinator items (version differences, read with `git show <tag>:path` and `git describe --contains` in the linux cache):
  - SUPER-002: kernel limit on `s_log_cluster_size` is 20 (`EXT4_MAX_CLUSTER_LOG_SIZE` 30 minus 10) from commit 9e47a4c9fc58 (v4.10-rc1~130^2~41), read at v6.1; 18 since afa3caf2fbc4 (v7.3-rc1~116^2~54). Rule, break (21 or 19) and sources updated; `since` stays v4.10-rc1.
  - SUPER-035: no range test at v6.1 or v6.11; commit 985b67cd8639 (v6.12-rc1~117^2~91) refused siphash without casefold only; a2187431c395 (v6.12-rc1~117^2~8) added the `DX_HASH_LAST` test and the unconditional refusal. `since` and rule say so; a reader of older kernels' images must not assume the kernel refused it.
  - ORPHAN-009: v6.17 `orphan.c` has no size test; 8 MiB from 0a6ce20c1564 (v6.18-rc1~117^2~8); 512 blocks from 7c11c56eb32e (v6.19-rc1~161^2~25). `since` already said it; the rule and a v6.17 source now say it too.
- Compare tool: `compare_check.py` now skips check lines of settle-folded IDs (lists them) instead of reporting an unknown ID.

## Final counts (382 invariants: 229 strict, 153 lenient)
| area | strict | lenient |
|---|---|---|
| CRYPT | 19 | 1 |
| DIR | 27 | 12 |
| EXTENTS | 21 | 7 |
| FASTCOMMIT | 6 | 2 |
| GROUPS | 8 | 28 |
| HTREE | 9 | 15 |
| INLINE | 5 | 7 |
| INODE | 19 | 19 |
| JOURNAL | 30 | 13 |
| ORPHAN | 5 | 14 |
| QUOTA | 8 | 7 |
| SUPER | 26 | 22 |
| VERITY | 18 | 0 |
| XATTR | 28 | 6 |

## Tool outputs
- `check_map.py`: lists 1423 rows, map rows 1423, invariants 382, unmapped 0, not in any list 0, mapped twice 0, empty value 0, dangling id 0, RESULT: clean.
- `lint-catalog.py catalog/ext4/invariants.jsonl`: 0 problem(s).
- `compare_check.py`: exit 0; 382 invariants checked, 1 disagreement, 4 not at cited site.
  - Disagreement left: INLINE-007 (class lenient, table strict; kernel not-at-cited-site, e2fsck fix-no-data-loss): decided against the table in S2.log.md: the kernel has no size check, the stop comes from `ext4_check_dir_entry`, which logs and returns 0 (warn-continue), and PR_2_BAD_INLINE_DIR_SIZE pads or cuts with no entry removed; lenient.
  - Not at cited site: GROUPS-030, INLINE-002, INLINE-007, ORPHAN-006 (each recorded in the settle logs).
  - HTREE-002 check line is listed as folded into INODE-041, not compared.

## Open for the user (carried from the settle logs)
SUPER-010 (strict for one direction only), GROUPS-030, EXTENTS-028, XATTR-013 (strict rejects a documented exact value share), HTREE-024 (lenient vs strict), CRYPT-003 (class strict by the open path, rule states the split), errors= default reading for ext4_error() sites (warn-continue).
