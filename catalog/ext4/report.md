# ext4 conformance corpus: Phase 1 report

Counts come from the installed files in `catalog/ext4/` (script `.corpus-work/ext4/report/counts.py`, output `counts.txt`). The log,
rulings and review rounds come from `.corpus-work/ext4/STATE.md`.

## Round v2 (2026-12-08): rules.md version 2 applied

This section supersedes the counts and open entries of section 0 where they differ.

**Counts:** live cases 1010 (975 hypothesis, 35 reader-only; was 1007), retired cases 419 (was 413); live invariants 309
(was 320), retired invariants 128 (was 117). Open entries: 0 (was 11). variation.tsv 1609 rows.

**Six user answers applied:** EXT4-INV-SUPERBLOCK-010, EXT4-INV-LAYOUT-5000 (and EXT4-INV-SUPERBLOCK-801, EXT4-INV-MMP-004)
stay invariants; EXT4-INV-JOURNAL-2003 revived by transitivity, EXT4-JOURNAL-6155 retired into it; EXT4-HTREE-969,
EXT4-XATTR-3850, EXT4-HURD-006 stay cases with reader-accepts expected results.

**Re-placement under v2:** case -> invariant 4 (JOURNAL-6155, ALLOC-019, GEOM-3800, JOURNAL-2200; BG-6208 narrowed);
invariant -> case 12 (10 reserved field groups that the driver and e2fsck both ignore, now one case each: EXTENTS-6050,
HTREE-6051, INODE-034, INODE-971, BG-801, SB-805, CASEFOLD-7100, JOURNAL-7100, MMP-7100, XATTR-7100; and
INV-INODES-5001/5002 -> damage-interrupted cases INODE-7100/7101).

**Disputes:** all five settled (INODE-690 -> CRYPT-6013; INV-INODES-5001/5002 -> cases by rules section 10; QUOTA-014,
QUOTA-4262 text).

**Gaps:** 257 duplicate pairs decided (both signals, or text ratio >= 0.5) plus 13 from new records; 5 duplicates retired.
Variation holes filled (fast-commit zero block: FC-047 / INV-FASTCOMMIT-005; journal > 10,240,000 blocks: JOURNAL-7101).
Stubs DIR-2000, CRYPT-3101, XATTR-3651, XATTR-4004 are covered by live records. Fable gap list: 12 items covered, 3 not classes.
Per-object completeness review: one new class (SB-7201, inodes per group at the mke2fs cap). Seven of the 14 reviewers answered
from the variation rows without opening sources; their "none" is weaker.

**Checks (rerun by the parent session):** lint --done 0 problems on cases (1429), invariants (437), ledger (85), variation.tsv,
both maps, writers.tsv; find-dups --done per area exit 0, across areas 0 undecided on both signals; unmapped-anchors 0 on both
maps; check-citations 20332 pointers, 0 problems.

## 0. Amendment (2026-12-08): discovery refocus (SI-083/084/085)

This section supersedes the counts in the sections below, which describe attempt 2 before the amendment. Scope, cut-off,
sources and writers are unchanged. Counts are recomputed by `.corpus-work/ext4/report/amend_counts.py`.

| | Before (ff45e07) | After migration (7d543c2) | Now |
|---|---|---|---|
| Case records | 1039 | 1039 | 1420 |
| live (hypothesis + reader-only) | 1009 | 775 | 1007 (976 + 31) |
| retired | 30 | 264 | 413 |
| moved to a writer recipe | – | 187 | 185 |
| Writer recipes | – | 100 | 100 |
| Invariant records | 393 | 393 | 437 |
| live / retired | 382 / 11 | 367 / 26 | 320 / 117 |
| Variation rows | – | – | 1604 |
| Ledger rows | 78 | 78 | 85 |

- Retired cases by reason: out-of-scope 190, duplicate 163, moved-to-invariant 56, wrong 4. Retired invariants: moved-to-case 64,
  duplicate 46, out-of-scope 5, wrong 2. 84 live past-form cases, each named in a ledger row.
- **Recall:** 641 pass-1 and 2116 pass-2 stubs, 134 matched; 507 only in pass 1, 1982 only in pass 2 (per area:
  `.corpus-work/ext4/enumerate/union-*/recall.txt`).
- **Variation:** 1604 rows (1166 case, 337 invariant, 57 out-of-limit, 44 n/a) over 14 objects: superblock 266, directory 158,
  file mapping 158, journal 152, inode 150, xattr set 116, allocation 107, encryption 88, file name 86, fast commit 82, orphan 73,
  quota 68, verity 55, mmp 45. Two classes have no case or invariant (`.corpus-work/ext4/var-final/variation/holes.tsv`).
- **Maps:** `anchor-map.tsv` 1510 keys (194 not relevant), `invariant-map.tsv` 1742 keys (895 invariant, 235 case-side, 612 not a
  volume form); `unmapped-anchors.py` reports 0 on both.
- **Coverage:** 2134 files: 716 pointed to, 580 read, 1572 skipped, 0 uncovered.
- **Checks:** `lint-catalog.py --done` reports only the 11 open entries below; 0 problems on `variation.tsv`, `ledger.jsonl`, both
  maps and `writers.tsv`. `check-citations.py` 20194 pointers, 0 problems. `find-dups.py --decisions --done` exits 0 per area;
  across areas (`--all-areas`) 649 case pairs (80 on both signals) and 152 invariant pairs (11 on both) are undecided.
- **Units:** 648 driver units, about 63 worker-hours over about 12 hours of wall time.

**Open entries (block Done):**
- User questions (6), in `.corpus-work/ext4/user-questions.tsv`: EXT4-INV-SUPERBLOCK-010 and EXT4-INV-LAYOUT-5000 (does an
  e2fsck abort count under placement rule 3), EXT4-JOURNAL-6155 (needs `fs/buffer.c`, `block/blk-core.c`), EXT4-HTREE-969
  (dx_root_info.unused_flags as a reserved group), EXT4-XATTR-3850 (ERANGE as a refusal), EXT4-HURD-006 (Hurd osd2 fields).
- Disputes (5): EXT4-INODE-690 retirement; EXT4-INV-INODES-5001/5002 (interrupted `e2fsck -c/-l/-L` as damage-interrupted
  case); EXT4-QUOTA-014 and EXT4-QUOTA-4262 (stale text after the ledger correction).

**Known deviations:** disputes after the single re-review were mostly settled in further fix rounds instead of going to the user;
placement-rule briefs were wrong early and corrected over rounds r2-r4 and s5/s6; stubs DIR-2000, CRYPT-3101, XATTR-3651 and
XATTR-4004 were never merged; linux v5.2, v5.4, v6.2 and v3.16 were read with `git show` because their checkouts are empty.

## 1. Scope and cut-off

**Cut-off:** linux v2.6.28 and e2fsprogs v1.41.0 (decided by the user, 2026-12-05). ext4 was declared stable in v2.6.28, which covers
the whole history of ext4 as a separate driver; e2fsprogs v1.41.0 is the first 1.41 release, so every 1.41.x form is in scope.

**Sources (pinned, `sources.json`):**

| Source | Tag | Commit | History read from |
|---|---|---|---|
| linux | v7.3 | c03c1a14507d | v2.6.12-rc2 |
| e2fsprogs | v1.47.4 | 7ee1d505ef3b | E2FSPROGS-0_5B |

- Linux paths: `fs/ext4/`, `fs/jbd2/`, the UAPI and kernel headers they use, `fs/crypto`, `fs/verity`, `fs/unicode`, `fs/quota`, the
  VFS files the driver depends on, `Documentation/filesystems/ext4/` and related docs. Added during the run as cases needed them:
  `fsmap.h`, `fs/file_attr.c`, `fs/ioctl.c`, `kdev_t.h`, `fs/libfs.c`, `highuid.h`, `kernel/sys.c`, `uidgid.h`, `fs/open.c`,
  `fs/attr.c`, `mm/filemap.c`, `super_types.h`, `dqblk_qtree.h`, `fs/dcache.c`, `block/bdev.c`, `include/linux/blkdev.h`.
- e2fsprogs paths: `lib/`, `misc/`, `e2fsck/`, `debugfs/`, `resize/`, `doc/`, `tests/`, `RELEASE-NOTES`, `contrib/android/`.
- `fs/ext3` is not at v7.3; it was read with `git show` at old tags. Both trees are full git clones.
- `sources-skipped.tsv`: 142 rows (132 e2fsprogs, 10 linux). Coverage on the installed catalog: 2134 files, 278 cited, 562 read, 1572
  skipped, 0 uncovered, 0 citation problems, 122 historic citations (files absent at the pinned tag).

**Writers (`sources.json`; user decisions 2026-12-06):**
- Kernel ext4 and jbd2; the ext3 driver (removed in v4.3) for volumes the ext4 driver reads.
- mke2fs, tune2fs, resize2fs, e2fsck, fuse2fs, e2label, e4defrag, e2undo, mk_hugefiles and the other `misc/` programs.
- **debugfs file, structure and journal commands** are writers, and may write forms nobody else writes.
- **debugfs raw field edits** are a writer only of a form the kernel driver reads as normal (no error, refusal or repair); a form the
  driver refuses, reports or e2fsck repairs is an invariant, with the edit as its break tool.
- **zap_block and any byte-level editing** are never a writer ("it's a binary editor"); only a build method for reader-only forms and
  invariant breaks.
- **e2fsdroid** (from v1.44.0, "Include it."): -f, -d, -T, -C, -S, -p, -a, -u, -g and -s (from v1.44.3). `-B` and `-D` write text
  files; `ext2simg` is read-only.

## 2. Counts

**Cases** (`cases.jsonl`): 1039 records.

| Status | Records |
|---|---|
| hypothesis | 1002 |
| reader-only | 7 |
| retired | 30 |
| live (hypothesis + reader-only) | 1009 |

- Reader-only: CSUM-028, FC-032, FC-033, HTREE-020, HTREE-021, INODE-971, XATTR-034.
- Past-form cases (live, `superseded_by` set): 82. Cases with a debugfs writer entry: 295; with an e2fsdroid entry: 15.
- `since` is `<= v2.6.28` on 270 live cases and `<= e2fsprogs v1.41.0` on 247. No record has an `incomplete` entry.

Live cases by feature prefix:

| Prefix | N | Prefix | N | Prefix | N |
|---|---|---|---|---|---|
| SB | 107 | CSUM | 30 | SYMLINK | 14 |
| JOURNAL | 72 | BG | 28 | CASEFOLD | 13 |
| CONVERT | 71 | SPARSE | 27 | FILESIZE | 11 |
| ALLOC | 64 | ORPHAN | 26 | GEOM | 11 |
| INODE | 61 | TIME | 26 | NAME | 11 |
| FC | 47 | HTREE | 22 | HURD | 9 |
| XATTR | 47 | MMP | 21 | LINK | 9 |
| CRYPT | 39 | VERITY | 21 | SPECIAL | 9 |
| EXTENTS | 38 | INLINE | 18 | SPECIALFILE | 8 |
| QUOTA | 36 | OWNER | 17 | BIGALLOC | 5 |
| DIR | 31 | STATE | 16 | RESIZE | 14 |
| ACL | 15 | BLOCKMAP | 15 | | |

Live cases by `version_signal`: none 378, flag:incompat 268, flag:ro_compat 151, flag:compat 147, structure-version 54,
version-number 11.

**Invariants** (`invariants.jsonl`): 393 records, 382 live, 11 retired, none with an `incomplete` entry.

| Area | N | Area | N | Area | N |
|---|---|---|---|---|---|
| JOURNAL | 38 | EXTENTS | 21 | INLINE | 12 |
| LAYOUT | 34 | STATE | 18 | VERITY | 10 |
| INODES | 32 | CSUM | 16 | BLOCKMAP | 8 |
| DIR | 27 | LINKS | 16 | FASTCOMMIT | 8 |
| XATTR | 27 | SUPERBLOCK | 15 | MMP | 7 |
| HTREE | 25 | CRYPT | 14 | OWNER | 4 |
| ALLOC | 24 | CONVERT, QUOTA | 13 each | | |

| Driver action (live entries) | N | Checker action (live entries) | N |
|---|---|---|---|
| error-on-access | 242 | fix-no-loss | 226 |
| not-detected | 210 | fix-discards-data | 148 |
| refuse-mount | 107 | not-detected | 60 |
| warn-continue | 49 | abort | 48 |
| remount-ro | 32 | report-only | 15 |
| mount-ro-only | 12 | | |

Entries whose behaviour depends on a mount option carry it in `depends_on` (for example `errors=`).

**Version ledger** (`ledger.jsonl`): 78 rows, no `incomplete` entries. By `recorded_as`: latest-tools-option 41, older-driver 24,
none 7, latest-driver 6. `ledger-candidates.jsonl`: 392 rows. `checkpoints.json`: cut-off plus 9 releases.

**Anchor map** (`anchor-map.tsv`): 2479 items in 10 lists; 1891 map to cases, 588 not-relevant (each with a reason), 0 unmapped.

| List | Items |
|---|---|
| struct-fields-ext4 | 551 |
| tool-options-other | 433 |
| struct-fields-shared | 316 |
| mount-options | 233 |
| enums | 197 |
| tool-options-mke2fs | 179 |
| ioctls | 157 |
| inode-flags | 148 |
| struct-fields-jbd2 | 139 |
| feature-flags | 126 |

## 3. Drivers and builds needed for Phase 2

Most past forms (47 rows latest, 7 none) need only the latest driver and tools (v7.3, v1.47.4) with the option or setting the case
names. The 24 rows below need an older release. Build flags are not in the ledger; Phase 2 finds them per release.

**Checkpoint releases** (`checkpoints.json`; the cut-off plus the last release of each change point's range):

| Release | Cut-off | Change points covered |
|---|---|---|
| linux v2.6.28 | yes | 24 |
| linux v3.1 | | 19 |
| linux v3.16 | | 13 |
| linux v5.2 | | 10 |
| linux v5.15 | | 7 |
| e2fsprogs v1.41.0 | yes | 21 |
| e2fsprogs v1.42.4 | | 17 |
| e2fsprogs v1.43.3 | | 12 |
| e2fsprogs v1.47.3 | | 1 |

**Older kernels** (`driver_needed`):

| Release | Rows (cases) |
|---|---|
| v2.6.28 | V-006 (bitmap bits above blocks per group: ALLOC-051/052/003/012) |
| v2.6.39 | V-018 (extent ending at 0xFFFFFFFF: EXTENTS-029/030) |
| v3.1 | V-004 (oldalloc: ALLOC-053), V-005 (find_group_flex: ALLOC-054/033/600/035/028/029), V-050 (convert_to_initialized: EXTENTS-611/024) |
| v3.6 | V-048 (zeroout limit: EXTENTS-600/023/024) |
| v4.0 | V-075 (flag 0x800 as compression error: INODE-690) |
| v4.2 | V-003 (Orlov random start group: ALLOC-025/026) |
| v4.3 | V-043 (pre-1970 extra timestamp bits: TIME-600/020/002) |
| v5.15 | V-020 (fast-commit INODE tag, inline-data inode: FC-027/028) |
| v6.1 | V-019 (fast-commit TAIL/PAD tags: FC-014/015/017/019), V-045 (xattr hash, signed name bytes: XATTR-016/017/990) |

**Older e2fsprogs:**

| Release | Rows (cases) |
|---|---|
| v1.41.6 | V-016 (rec_len 0 at 64 KiB block: DIR-019/020/940/941) |
| v1.42.4 | V-037 (visible quota file in the superblock: QUOTA-001/010/011, CONVERT-903), V-039 (quota usage scan: QUOTA-016/660) |
| v1.42.11 | V-008 (last short flex group tables contiguous: BG-010/011) |
| v1.42.13 | V-010 (undo file as tdb: CONVERT-059/060), V-060 (file type byte for names of 256 to 511 bytes: DIR-650/701) |
| v1.43.9 | V-071 (slow symlink filling the block: SYMLINK-006/317), V-072 (60-byte inline symlink without system.data: SYMLINK-010/318) |
| v1.44.2 | V-070 (meta_bg and resize_inode together: BG-013/315) |
| v1.45.4 | V-073 (e2fsdroid base-fs map, block listed for two files: ALLOC-301/995) |
| v1.45.5 | V-074 (e2fsdroid base-fs map, shift after a hole: ALLOC-302/996) |
| v1.46.3 | V-038 (project quota inode in usage records: QUOTA-015/017) |

The ext3 driver (removed in v4.3) is needed for ext3-written forms.

Notes for Phase 2:
- e2fsprogs `debugfs/do_journal.c:355-357` copies the journal UUID with the wrong stride (from v1.43, commit 463eb92131d9, still in
  v1.47.4), so debugfs cannot write the journal-v3 UUID form (JOURNAL-027). The orphan-file size clamp macros are unparenthesised in
  v1.47.4 (the clamp is 8 blocks, not 8 MiB).
- The CRYPT-002 break needs the patched debugfs of `tests/f_bad_encryption/mkimage.sh`, which is not stock.
- Migrated volumes: keep an image of every before-case whose after-case is reached by mounting or checking it (section 4, 2026-12-07);
  the after-cases' notes name them.
- EXTENTS-030: the latest debugfs writes its bytes, but v7.3 refuses them (from v4.8); build with debugfs, read only with a kernel
  before v4.8.

## 4. Rules and decisions applied

All dates 2026.

**User rulings**

| Date | Ruling |
|---|---|
| 12-05 | Cut-off: linux v2.6.28, e2fsprogs v1.41.0. |
| 12-06 | debugfs is an official writer; file, structure and journal commands are writers. |
| 12-06 | Raw field edits are a writer only where the kernel reads the form as normal; otherwise they are the invariant's break tool. |
| 12-06 | Q1: check a redo further ("ideally the error rate drops heavily"); led to the redo analysis and the ALLOC pilot. |
| 12-06 | Q2: an invariant's `since` is the first release with any partial check of the rule. |
| 12-06 | Q3: an edit of a field the driver ignores gives a normal form; it stays a case. |
| 12-06 | Q4: zap_block is a binary editor, never a writer. |
| 12-06 | Q5: a reader-only case's `since` is the first release whose driver reads the form as valid. |
| 12-06 | e2fsdroid is an official writer ("Include it."). |
| 12-06 | "No more redos. Record the conundrum." (section 5; `.corpus-work/ext4/conundrum-review-rate.md`). |
| 12-06 | Run rules: Phase 1 only, usage cap, merge of `feature/corpus-skills` approved (7473260), "Take charge of the scripts you own". |
| 12-07 | Pause ("This has dragged on very long now"), then resume ("Yes. Resume.", "Ensure it completes"). |

**Orchestrator rulings** (ambiguities in the rules)

| Date | Ruling |
|---|---|
| 12-06 | A form an official writer produces stays a case even when the driver refuses it or e2fsck repairs it; the refusal also becomes an invariant lead. |
| 12-06 | `requires` lists the options Phase 2 passes; an option a default sets is still correct. |
| 12-06 | `structure-version` is an allowed `version_signal`. |
| 12-06 | Rules file: a commit citation's quote is its subject line; merge-base, not `describe`, dates releases; spelling `<= e2fsprogs v1.41.0`. |
| 12-06 | `since` is the first release at which the whole toolchain (requires plus writer) makes the form. |
| 12-06 | debugfs extent edit commands and set_mmp_value are writers of forms the kernel reads as normal. |
| 12-06 | Writers-table dating details (`mount_opts` spelling; `from-too-late` check off by default). |
| 12-07 | A size field selecting which fields are present (`i_extra_isize`) is `structure-version`. |
| 12-07 | A past form is its stored bytes; a latest writer producing the same bytes settles the ledger's Q2 when the driver reads them as normal, and the case records how each driver reads them. |
| 12-07 | Migrated volumes are covered by the before-case and after-case; no new case repeats the after-state. Mixed volumes get their own case. Six migrated 990 drafts were dropped before install. |
| 12-07 | `version_signal`: the form's own flag wins; the `-O` class in `requires` applies when the form has no flag; several flags take the most restrictive class (BG-315 flag:incompat). |
| 12-07 | A document line with no heading above it is labelled with the file name. |
| 12-07 | INODE-690 keeps `to v4.0`, consistent with V-075 (from v4.1 the driver reads 0x800 as the encrypt flag). |
| 12-07 | The driver-reads-as-normal line applies to debugfs structure commands too: the EXTENTS-030 debugfs `fallocate` writer was removed (v7.3 refuses the extent). |
| 12-07 | Kept by judgement: zeroing unused fields is `fix-no-loss`; LAYOUT-030 and SUPERBLOCK-013 `since` kept. |
| 12-07 | A case's `since` is compared with the effective `from` (the `requires` floor), as `check_dates.py` does; the 82 since-vs-from lines `since_recheck` raised were record-right, and the script was fixed. |
| 12-07 | Snapshot, WIP, -rc and Debian tags are not releases; a commit's `at` is the first release tag holding it (merge-base). |
| 12-07 | FC-033 stays reader-only: the rename whiteout is a non-regular inode, which marks the fast commit ineligible, so the kernel never writes the CREAT tag for it (settler, `fast_commit.c:374`, `namei.c:4012`). |
| 12-07 | User: one final round, no redos; what the last recheck still reports is recorded as open, not fixed. |

## 5. Review rounds

Haiku reviewers checked claims against the source; Sonnet settlers ruled each disagreement reviewer-right or record-right. Opus ran 0
worker units (orchestrator only); every unit ran on Sonnet or Haiku. Per-model unit totals were logged only to an early snapshot
(Sonnet 39, Haiku 11); later totals were not recorded.

**The 1% rule.** Conventions section 0 says a unit above 1% confirmed errors is redone. Nearly every area was above 1% after settle,
and four redos did not get below it (state 1.70%, blockmap 1.13%, convert 1.49%, alloc 7.90%). The redo analysis found redos re-roll
the process rather than converge, and 31% of confirmed errors came from rules the worker never had. A pilot with one shared rules
file and four gates cut ALLOC from 9.98% to 5.16%. **The user decided on 2026-12-06: "No more redos. Record the conundrum."** Every
area instead got the gates, fixes of what they flag, and a re-review of changed claims. **The catalog's error rate is not claimed to
be below 1%.**

| Round | Claims | Agree | Disagree | Cannot tell | Settle outcome |
|---|---|---|---|---|---|
| Invariants round 1, 17 areas | per area | | | | confirmed rate 1.67% to 5.86% per area |
| Invariant redos | 648 / 265 / 336 / 975 | | | | 1.70, 1.13, 1.49, 7.90%; redo output replaced first round |
| Cases round 1, 188 batches | 13250 | 12619 | 436 confirmed, 54 overruled | 141 | 3.29% confirmed |
| ALLOC pilot | 426 | 401 | 22 | 3 | 24 reviewer-right, 1 record-right |
| Cases re-review of changed claims | 2491 | 2328 | 146 | 17 | 8 settle units |
| Gaps and gaps2 | 167 / 210 | 159 / 203 | 8 / 6 | 0 / 1 | 6+5 reviewer-right, 2+2 record-right |
| Post-merge sweep | ~356 | 344 | 14 | 0 | 8 reviewer-right, 6 record-right |
| Change points and past-form cases | 638 | 623 | 12 | 3 | 10 reviewer-right, 5 record-right |
| Interactions | 533 | 513 | 8 | 12 | 4/4 on case claims; 2 links dropped |
| Invariants re-review | 2803 | 2586 | 145 | 72 | five area settles, 490 claims settled |
| Invariant late leads | 40 | 36 | 4 | 0 | 4 reviewer-right |
| Ledger parts 1-7 | 1104 | 1025 | 34 | 45 | settle 1: 49/5; settle 2: 42/1 |
| Ledger-derived cases | 101 | 83 | 18 | 0 | six migrated drafts dropped |
| Coverage | 403 | 392 | 11 | 0 | 11 reviewer-right |
| Final cases before install | 77 | 66 | 9 | 2 | 3 reviewer-right, 8 record-right |
| e2fsdroid gaps | 37 | 37 | 0 | 0 | |
| Since-dating fixes, cases (105 records) | 110 | 103 | 5 | 2 | 6 reviewer-right, 2 record-right (XATTR-702) |
| Since-dating fixes, invariants (115 records) | 177 | 175 | 2 | 0 | 2 reviewer-right |

The since-dating round: `since_recheck.py` first reported 1207 mismatches. A script fix (cross-tree tags, alias tags) left 410
record-error lines in 301 records; eight Sonnet units fixed about 315 and rejected 82 (the script ignored the `requires` floor, fixed
in a second script change). The 220 changed records were reviewed as above, settled in one pass, gated (0 problems) and installed.

## 6. Known limits and open items

- **No case is proven.** Phase 1 reads and cites only; triggers and proofs are written, no image was built or mounted. Everything
  about older kernels and tools rests on source reading. One settler ran mke2fs, debugfs and e2fsck under WSL on scratch images
  against the "no runs" rule; its results rest on the source, and the runs are corroboration only.
- **Error rate:** measured first-pass rates in section 5, not below 1%. The rate after settle was not sampled with a second review.
- **Invariants re-review:** 72 cannot-tell verdicts; many are `not-detected` entries whose `searched` list sits at record level.
- **Invariant `since` (Q2)** sweep was not exhaustive (QUOTA-002/003/007/008 left as recorded); CRYPT-010's since v4.1 rests on a weak
  partial check.
- **Ledger:** rows V-067..V-075 carry prose line numbers that were not re-checked by hand (quotes and searches pass the gates). The new
  rows V-067..V-078 have no change-point entries. Rows changed by the second settle were not reviewed again.
- **Not established:** the VFS meaning of a `security.capability` value (`security/commoncap.c` is outside the source paths).
- **Not read in full:** `e2fsck/Makefile.in`, `doc/texinfo.tex`, 17 blkid test images (build glue and data; in `sources-skipped.tsv`).
- **Upstream bugs found** (not fixed): the debugfs journal UUID stride and the orphan-file clamp macros (section 3).
- **Single-record points:** CRYPT-002 needs a patched debugfs; the EXTENTS-030 refusal has no invariant lead yet; JOURNAL-024/026 may
  need `open -w -f` for journal_dev images; XATTR-670's trigger was reordered for v1.47.4 behaviour.

- **Release dating (`since_recheck.py`, final run on the installed catalog, 2026-12-07):** 176 lines on cases, 26 on invariants.
  Recorded as open; no further round (user, 2026-12-07). Output: `.corpus-work/ext4/final-check/recheck-{cases,invariants}.txt`.
  - 181 lines read "`since <= X` but a cited commit is after X". The first triage classed this kind as expected (a later fix or
    rewrite cited beside the earlier evidence that dates `since`). These final lines were not checked one by one.
  - 21 lines are real citation errors: SB-001, -007, -013, -015, -018, -019, -020, -033, -034, -035, -038, -039, -043, -061, -065,
    -066, -067, -069, -070, -081, -089 cite commits 3839e6572377, 50e1e10fa0ac or f3db3566b5e1 `at v1.40`; they are first in
    `E2FSPROGS-0_5B`. Their `since` was not re-judged.
  - The script does not flag snapshot tags: 19 cases still cite commit 30fab293065b `at PQ_SNAPSHOT_971103`; it is first released
    in `E2FSPROGS-1_12` (settler, merge-base). Ids: BLOCKMAP-001..007, FILESIZE-008/009, SPARSE-001..007/012. No other installed
    record has a snapshot, WIP or Debian tag as `at`.
  - Smaller notes from the reviewers: several new commit refs use 8-character shas; some ChangeLog-style e2fsprogs subjects are
    quoted by their first words.

## 7. Questions for the user (still open)

1. **Reserved fields no writer can set.** `s_reserved` tail (EXT4-SB-360) and `s_reserved_pad` (EXT4-SB-361) can be set only by a byte
   edit, which is never a writer. They are held out of the catalog. Should they stay not-relevant anchor rows, or become reader-only
   cases? The same answer would apply to `bg_reserved` and the jbd2 reserved fields now marked not-relevant.
2. **Container formats.** e2image, qcow2 and Android sparse files were set aside as not an ext4 volume (e2image `-r` raw output is
   covered by CONVERT-371/372). Is any container format in scope?
3. **Error-rate target.** Is the measured first-pass rate with settle and gates acceptable in place of the 1% rule?

## 8. Skill and script issues

**Skill text**
1. The 1% redo rule is unreachable for these units (section 5). Suggested: gates, defect-class sweep and re-review of changed claims
   once a redo has not converged; one shared rules file for worker, reviewer and settler.
2. Conventions say a commit citation is `{ref, at}`, but `lint-catalog.py` requires a quote.
3. An invariant has one `since` while driver and checker differ (settled by Q2).
4. `since` for reader-only forms was undefined (settled by Q5). Conventions section 3 (lines 309-318) and `_common.md` were out of date
   on debugfs field edits (SI-038).
5. `requires` has no form for an ioctl precondition, a dependence on another case, or a practical size option.
6. `searched` is for absence only; early workers listed matches in it.
7. `lint-catalog.py` has no ledger schema (reports `status`, `since`, `written_by` as missing on every row).
8. The version survey does not enforce Q5 mixed/migrated cases, and does not say whether a migrated volume needs a case of its own
   (ruled in section 4); "past form" as bytes or meaning is undefined (ruled in section 4); Q2 via debugfs raw edits is ambiguous.
9. No label rule for a document line with no heading; `check_labels.py` does not enforce document headings.
10. The skill says "every citation names a file inside paths", which conflicts with past-form citations of files removed since.
11. The `<symbol>` label is undefined; templates used `describe --contains`.
12. The version_signal ruling for forms with several flags, and the `i_extra_isize` ruling, belong in the rules.
13. Source paths are found one missing header at a time (SI-041). Extractors at old tags had no "did not exist then" (SI-042).
14. Anchor lists built before a writer is added (e2fsdroid) are not regenerated: its options had no anchors until the end.

**Scripts**
15. `fetch-sources.sh` fails at old tags when listed paths are absent.
16. `tools_merge_unit.sh` exits 0 after a failed merge.
17. `check-citations.py` probed every tree and every checkout per citation (six git starts on a machine where each took 2-5 s); fixed
    by a peer session with `git cat-file --batch`.
18. `review_changed.py` is slow and does not review `interacts_with` links.
19. `coverage.py` flagged historic citations (fixed).
20. `since_recheck.py` (orchestrator-owned) had five false-positive sources, fixed in two rounds: cross-tree tags, alias tags, the
    ignored `requires` floor (it now imports `check_dates.py`, copied with `gitrel.py` and `writers-first-release.tsv` beside it in
    `tools/corpus/ext4/checks/`), WIP/Debian tags taken as releases, and `name-rev` answering "undefined" (falls back to
    `tag --contains`). Its remaining output is in section 6.
21. The settle briefs lacked `lint-catalog --done` at first; the tally script failed on malformed verdict lines.

**Process**
22. A shared `tmp/` led to clobbering between workers; per-unit `tmp/` is now in the briefs.
23. A Haiku reviewer started sub-agents; reviewer prompts now forbid it.
24. On the 2026-12-07 resume, a denied Agent call was misread, so two ledger settlers wrote the same folder; the final files were
    re-gated.
25. The orchestrator marked an ID range used before testing it free (collisions checked at merge).
26. The Bash tool refused every command; PowerShell was used. Subagents may not write report files (this report was saved by the
    orchestrator).
