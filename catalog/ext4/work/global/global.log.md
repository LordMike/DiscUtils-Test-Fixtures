# wave 2, global fields: `since` and `requires`/`excludes`

Scripts (tools/corpus/ext4, dry-run by default, `--apply` writes, idempotent): release_util.py, since_lookup.py, make_review.py,
apply_since.py, build_requires_map.py, normalise_requires.py. Decisions: work/since/review.jsonl, work/global/requires-map.json.
Scratch inputs of the review: work/since/_cand*.json and _cand*-rows.jsonl (symbol lookups; symbol-cache.json extended).
cases.jsonl was changed only by apply_since.py and normalise_requires.py.

## A. since
- cases without `since` before: 580 (the two retired/not-relevant ones stay empty, as the lint allows); 175 already had one.
- Cut-off: kernel v2.6.28, e2fsprogs v1.41.3 (checkpoints.json, orchestrator decision); older releases are written "<= v2.6.28",
  the found release stays in the citation's `at`. Kept later releases: kernel "vX.Y", e2fsprogs "e2fsprogs vX.Y.Z".
- Applied: 581 (clamped to "<= v2.6.28": 408; kept after the cut-off: 173).
- Reviewed: function-symbol rows after the cut-off (117 rows) plus the 14 unresolved and SYMLINK-010 = 132 decisions:
  accepted 32 (commit introduces the form: fast commit, verity, EA inode, MMP, orphan file, online resize, mke2fs options), changed 86,
  unresolved settled 14 (of which SYMLINK-010 was the "since unknown" one).
- Typical wrong first hits: a later refactoring or move of a function (ext4_init_dirblock v6.17, __ext4_find_entry v5.2,
  ext4_check_geometry v6.4, __ext4_new_inode v3.9, fs/quota file move v2.6.30), or a codepoint reservation commit
  (EXT4_ENCRYPT_FL v4.0, project quota v4.4) before the implementing commit. Forms that ext2/ext3 already had were re-searched on the
  structure or flag they are made of and clamp. Checked at tags: EXTENTS-019 (v2.6.28 __ext4_new_inode sets EXTENTS_FL for
  directories), JOURNAL-005/006 (v2.6.28 jbd2_journal_bmap uses bmap()), QUOTA-006 (do_insert_tree in fs/quota_v2.c at v2.6.28),
  FASTCOMMIT-014 (v5.10 ext4_rename tracks link and unlink), OWNER-008/009 (RelNotes v1.42.8 / v1.47.1), RESIZE-014 (comment
  "trim the requested size to the nearest cluster" first appears in 69cb8e9d8cd9, v6.0).
- Unresolved to ledger: 0 (all 16 settled from history; BLOCKMAP-032 uses the inode checksum commit v3.5; CASEFOLD-013
  "e2fsprogs 1.45.4 (e2fsck check)" and SPECIALINO-006 "e2fsprogs 1.45.5" already carry a version-naming `since` and were kept).
- Not reviewed (outside the brief): macro/field/struct first-pass rows (about 120 after the cut-off). Some may name a
  reservation commit rather than the implementing one (e.g. EXT4_FEATURE_INCOMPAT_EA_INODE reserved v2.6.34); a later pass can
  recheck the post-cut-off ones. The existing free-text sinces (e.g. "e2fsprogs 1.43.0 (tools)") were left as they were.
- Open question for the ledger worker: EXT4-JOURNAL-005/006 use "<= v2.6.28" because the kernel journal path reads extents there;
  which tool first wrote such a journal was not searched.

## B. requires / excludes
- 997 free-text entries, 377 distinct strings; all mapped in requires-map.json: 284 to option/mount/case entries, 72 are
  condition-only (no option) and went to `trigger`. Option keys all checked against anchors/tool-options.tsv and mount-options.tsv.
- Existing dict entries kept; `mkfs.ext4:` keys renamed to `mke2fs:`. 575 cases changed; 161 conditions appended to `trigger`
  as "Setup condition: ...". Inequalities are written as values (">=256" for `mke2fs:-I`, ">=1024" for `-b`). A flag with no fixed
  value (`-E offset`, `-l <file>`) has value null with the text in the trigger. Mount option values (jqfmt=vfsv0, data=journal) are in
  the trigger, since the entry form has no value.
- Alternatives ("A or B", "uninit_bg or metadata_csum", case "X or Y") cannot be expressed as requires entries; they are in the trigger.
- Remarks dropped without a trigger note: "the mke2fs default", "second variant", "optional".

## Lint
before: 1720 problems; after: 142 (no "no 'since'", no "not machine-readable"; the rest are hedge words and `unknown` values for the area workers).
