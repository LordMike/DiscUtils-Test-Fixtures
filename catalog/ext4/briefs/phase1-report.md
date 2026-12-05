# Unit: Phase 1 report (ext4)

Include `_common.md`. Read-only on the catalog: do not edit cases.jsonl, invariants.jsonl, ledger.jsonl, anchor-map.tsv,
checkpoints.json. No commit. Write one file: `catalog/ext4/phase1-report.md`. Compute every count with a script from the files
(put scripts in your scratch dir, not the repo); do not copy counts from logs when the file can give them.

Read first: `.claude/skills/corpus-discover/SKILL.md` (Report), `.claude/skills/corpus-invariants/SKILL.md` (report section),
`.claude/skills/corpus-version-survey/SKILL.md` (Report), `work/dispatch-queue.md` (orchestrator's record of every outcome,
decision and user item: the main source for judgement calls), then the logs it names (`work/fix/merge*.log.md`, `work/settle/*.log.md`,
`work/invariants/settle/S*.log.md`, `work/version/*.log.md`, `work/ledger/decide-*.log.md`, `work/check/*.log.md`).

Pins: Linux v7.3 (c03c1a14507d), e2fsprogs v1.47.4 (7ee1d505ef3b). Cut-off v2.6.28 / e2fsprogs v1.41.3, chosen by the user (as
far back as is practical to build). Phase 1 ends with cases in `hypothesis`; `lint-catalog.py --proved` failures are Phase 2.

Sections, in this order. Write for the user: plain English, short sentences, tables where a list has columns. Be complete but do
not pad; the long lists (not-relevant anchors, retired cases) go in appendices at the end.

1. Summary: totals (cases total/live/retired/not-relevant; invariants strict/lenient; ledger records; anchor items mapped /
   not-relevant / unmapped); checks run and their results (rerun lint-catalog.py, anchors/check_map.py, check_refs.py,
   coverage.py, check_ledger.py yourself and quote the result lines); nothing committed.
2. Cases by feature: table feature -> live / retired / not-relevant counts; total row.
3. Version-dependent items: the user asked to track every item that is version dependent so test scenarios can be made when
   it matters. Build this from cases.jsonl (cases whose `since` is not the plain earliest form, cases with `superseded_by` /
   `supersedes`, cases with version ranges in notes/written_by) and from ledger.jsonl. Group by area. For each: what differs,
   which versions, case ids, and what is needed to build it (latest with option X / older driver Y / both). Include the list in
   dispatch-queue.md and summary "Version-dependent items" (journal csum v2 16-bit halves, fast-commit wrap, i_extra_isize chain,
   link limit, pre-1970 extra word, signed/unsigned hash needing x86 build host, casefold ignorable code points, verity
   PAGE_SIZE, etc.); check each against the catalog and name the case ids.
4. Version survey: cut-off and reason; checkpoint releases from checkpoints.json and what each covers (change-point indexes
   and a one-line gist); note v4.19 is a checkpoint but no ledger record needs it as driver (check this; say what it was read for);
   past-form cases added (ids, feature, what form); ledger counts by `recorded_as`; drivers needed (union) with the records
   needing each; options of the latest tools used; build-time notes (quota needs `--enable-quota` at e2fsprogs v1.42.4; x86 host
   for signed-char hash; fuse2fs as writer). Stable back-ports not traced.
5. Invariants: by area and class (table); items set aside and why; classes not settled; the one compare_check disagreement
   (INLINE-007) and not-at-cited-site items.
6. Class readings for the user to confirm: the list from the orchestrator record (write-path-only kernel check follows e2fsck;
   refuse-rw-only = tolerated; e2fsck report-only + kernel tolerates = lenient; remount-ro strict; mount refusal strict;
   ext4_error() warn-continue; loops strict; feature-conditional strict with condition in rule; VFS checks count as kernel;
   CRYPT policy -EINVAL on open strict; losing orphan entries = no data loss; quota rewrite losing limits = discarding data;
   htree ERR_BAD_DX_DIR fallback tolerated; SUPER-050 class taken from kernel) plus any others in the logs.
7. Rules and decisions taken during Phase 1 that the user should know (writer rule: debugfs pokes are not writers; automatic
   writers incl. fuse2fs, ext3 driver after cut-off, env var of latest tool counts as option; cut-off scope rule; since rule;
   supersedes direction; merge-7 folding of the journal v2->v3 and epoch-3 migrations into JOURNAL-034 / TIME-013; etc.).
8. Questions for the user: every "for user" item in dispatch-queue.md, each one line with case ids and the choice to make.
   At least: SUPER-021, EAINODE-009 (Lustre writer retired), INODE-031 (Hurd), MMP since, ORPHAN-008/-009/-012/-013 since,
   ORPHAN-005 since, CRYPT-004/-005 link, since convention kernel vs mkfs (XATTR-026), EXTENTS-027/-030 thresholds as forms,
   EXTENTS-034 since, BLOCKMAP-017 duplicate?, TIME-026 tool bug, RESIZE-006 split, INLINE-038 feature case vs invariant,
   OWNER-005/-011 sources outside pinned paths, FASTCOMMIT-009/JOURNAL-011 since moves, FASTCOMMIT-018 -I, ORPHAN-020 class,
   HTREE-024 class, CRYPT-003 class, fs/readdir.c case, XATTR-013/SUPER-010/GROUPS-030/EXTENTS-028 splits, QUOTA-004..008/-011
   written_by, applies_to_cases choices for INODE-015/-030 and GROUPS-026/-027/-029, LINKS-010 31998 on dx dirs in fs/ext3,
   INODE-051 make_kuid unresolved. Check each id exists and give its current status.
9. Open items for Phase 2 (one line each): proving, build options, x86 host, old toolchains, fuse2fs error provoking, etc.
Appendix A: not-relevant anchor items (all rows, grouped by list, with reason) — needs human review.
Appendix B: not-relevant cases (2) with reason.
Appendix C: retired cases with reason, grouped by reason.
Appendix D: e2fsprogs tests/ set aside; other sources set aside (sources-skipped.tsv, not-covered.md).

Return: path of the report, its section sizes, and anything in the files that contradicts dispatch-queue.md.
