# Wave 2 anchor map log

Decisions: `map-decisions.tsv` (item column is `list::item`). Applied by `tools/corpus/ext4/apply_map.py --apply` (idempotent).

## Counts per action (109 decision rows)
- rename 11 (6 `tune2fs:-E` -> `-Q`, 5 `dx_root.<f>` -> `dx_root.info.<f>`)
- drop 1 (`fsverity_descriptor.__reserved_0x04`; EXT4-VERITY-002 added to `fsverity_descriptor.sig_size`)
- set 13 (EXT4_INODE_COMPRBLK, V2_INITQMAGICS, V2_INITQVERSIONS, 2 EXT4_BG_*_CSUM_HI_END, 8 `v1_disk_dqblk.*`)
- not-relevant 2 (see below)
- add-cases 81 (HTREE-030 and -029 on `dx_entry.block`, plus the coverage-merge cases)
- pattern 1 (`EXT4_DIRENT_HASHES`, note only)

## Decisions worth knowing
- `v1_disk_dqblk.*` -> EXT4-QUOTA-015 (jqfmt=vfsold visible file). Hidden quota inodes are always enabled with `QFMT_VFS_V1`
  (`ext4_enable_quotas`, fs/ext4/super.c), so the v1 record never appears in them.
- `V2_INITQMAGICS` / `V2_INITQVERSIONS` -> QUOTA-004, 013, 014 (per-type magic and version of the v2 header; vfsv0 and vfsv1 share them).
- `EXT4_DIRENT_HASHES(entry)` is function-like; the extractor has no object-like item for it, so no map row can exist without
  creating an "extra row". Recorded in map-decisions.tsv as `pattern` (cases CASEFOLD-015, -016, -017). To map it for real, the
  extractor would have to emit function-like macros. Unresolved.
- Coverage-merge cases were matched to anchor items by hand after a script listed candidate items by name; cases with no
  structure in any list got no row addition (CASEFOLD-020..025, 027; EXTENTS-030; HTREE-026, -028; SPECIALINO-024, -027; SUPER-077).
  EXTENTS-030 (`EXT4_EXT_ZERO_LEN` threshold) has no anchor item.

## check_map.py
unmapped: 0, missing case: 0, no row: 0, extra row: 0, duplicate row: 0 (1197 anchor items, 154 not-relevant, 757 cases).
cases.jsonl was re-read by the check at the end (757 cases; another worker's edits included).
