# Coverage apply log

Script: `tools/corpus/ext4/merge_coverage.py` (dry run by default, `--apply` writes; idempotent from `apply-baseline/`, refuses to run again if the three files changed after the last apply unless `--rebase`). Decisions: `apply-decisions.json`. Id map: `apply-idmap.tsv`.

## New cases
693 -> 757 cases: 63 new + EXT4-TIME-021 restored (from 65 NEW records, 2 folded into others). Per area: ACL +1, BITMAPS +3, CASEFOLD +10, CRYPT +8, DIR +2, EXTENTS +10, FEATURES +1, HTREE +7, JOURNAL +2, QUOTA +1, RESIZE +2, SPECIALINO +10, SUPER +2, SYMLINK +1, TIME +1 (restored), XATTR +3.
- `feature` values were already in the existing form (`EXT4-<AREA>`, equal to the id prefix); that form was kept instead of the bare `RESIZE` the brief names, because every existing record and merge_research.py use the prefixed form. The script normalises either spelling to it.
- Every record now carries `supersedes` and `superseded_by` (null by default; cases.jsonl had neither field). 16 records have a link.
- `since` older than v2.6.28 written as `"<= v2.6.28"` (22 records, incl. e2fsprogs releases up to 1.41.3, the last one dated before 2008-12-24; 1.41.4 is 2009-01-27). The original evidence string is appended to the record's notes ("Version evidence before the cut-off: ...").
- NEW-* links rewritten everywhere (fields, names, notes, ledger rows); none left. 119 reverse `interacts_with` links added on existing cases; reverse supersedes links: QUOTA-001 <- NEW-R05-003, CASEFOLD-001 <- NEW-R02-003, and the past-form pairs inside the new set.
- Dropped one non-id entry from `interacts_with` of NEW-R08-002 (now EXT4-HTREE-030): `ref:htree:dx_entry block mask` is an anchor-map reference, not a case id. The anchor item `dx_entry block mask` (anchor-map.tsv) should list EXT4-HTREE-030; I did not edit anchor-map.tsv.

## Duplicates resolved (reasons in apply-decisions.json)
- NEW-R04-010 folded into NEW-R07-003 (same xattr v1 magic form; R07-003 has trigger, proof and the kernel citation). Result: EXT4-XATTR-028.
- NEW-R04-011 folded into NEW-R05-002 (same slack-leaf htree rebuild, since 1.41.4). Result: EXT4-HTREE-028; its supersedes link to the pre-1.41.4 form NEW-R04-012 (EXT4-HTREE-026) moved with it.
- NEW-R04-012 (past form), NEW-R05-001 (EXT4-HTREE-027, compact linear directory, different form) kept.
- The script found 64 candidate pairs (same feature, shared `file: symbol` citation); the other 62 were reviewed as distinct (groups listed in the decisions file); an unreviewed pair makes the script exit 1.
- Not checked here (wave-2 notes hand them on): NEW-R08-001/002 against existing HTREE large_dir cases, NEW-R01-001/002 against JOURNAL-033.

## Citations
758 `source_add` rows added (R11's extra `at` kept; rows without `at` get `v7.3` for kernel/doc and `v1.47.4` for e2fsprogs), 4 citation-fixes applied, XATTR-025 citation corrected (fs/ext4/xattr_user.c: ext4_xattr_user_get replaced by fs/xattr.c: xattr_permission, text taken from R16.cites). EXT4-XATTR-025 `superseded_by` EXT4-XATTR-030 (NEW-R16-003, since v7.1), reverse link set. Judgement call: the brief and wave2-notes name this link; NEW-R16-003 did not carry it itself.
EXT4-TIME-021 restored with symmetric `interacts_with` EXT4-INODE-007; a sentence was appended to INODE-007's notes.

## Skips and ledger
- sources-skipped.tsv: 106 rows appended (143 -> 249 lines incl. header); 3 skip rows dropped because the file is cited by a case (debugfs/util.c, e2fsck/e2fsck.c, e2fsck/problem.h).
- ledger-candidates.jsonl: 48 rows appended (36 verified, 12 unverified), 0 duplicates; 159 -> 207 rows. merge_research.py now keeps `status` and `version_citation` when it builds ledger rows (it dropped them before).

## Coverage reconciliation
`tools/corpus/ext4/coverage.py` did not read sources-skipped.tsv, so it could not fail on an unaccounted file. I added that check (an uncited row passes when its path or a directory row above it, such as `tests/`, is in sources-skipped.tsv; exit 1 otherwise). Result: 648 uncited rows, 648 set aside, 0 neither; 0 files unaccounted; exit 0. Complete.
Three case refs name a commit and no file (EXT4-BITMAPS-013, EXT4-BITMAPS-014, EXT4-CASEFOLD-019, each with a `git describe` ref only); they are listed under "Unmatched references" in coverage.log.md.

## Counts for the next wave (not fixed here)
- check_map.py: 1197 anchor items, 152 not-relevant, 757 cases; unmapped 0, missing case 0, duplicate row 0, **no row 26**, **extra row 12** (dx_root fields, fsverity_descriptor.__reserved_0x04, tune2fs -E usr/grp/prj forms).
- lint-catalog.py: 1721 problems in total (580 no `since`, about 880 `requires`/`excludes` not machine-readable, plus hedged wording). Of these, 1 is on the 64 ids added here (EXT4-TIME-021 `requires` "inode_size>=256", a string from the restore file).
