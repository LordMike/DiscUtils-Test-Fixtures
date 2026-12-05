# xref unit log

## 1. check_refs.py

`tools/corpus/ext4/check_refs.py` (options: `--catalog`, `--options-report FILE`). Checks IDs in interacts_with, supersedes,
superseded_by, ID-shaped and embedded IDs in requires/excludes, symmetry of interacts_with, reciprocity of supersedes/superseded_by,
self references. Exit 1 on failure. Output on the 693-case catalog:

```
cases: 693
requires/excludes entries that are not IDs: 840 uses, 325 distinct values
RESULT: OK
```

Distinct non-ID requires/excludes values (840 uses, 325 values) are in `catalog/ext4/work/xref/options.tsv` (field, uses, value).
They are free text ("mkfs -O bigalloc,extents -b 4096", "blocksize=1024", "partial last group"), not tool-options.tsv keys
(`mke2fs:-b` form), so a mechanical match against `catalog/ext4/anchors/tool-options.tsv` is not possible; that needs a normalisation
step (or the Phase 2 plan reading them). Not done here.

## 2. Duplicate review (91 removals in merge_decisions.json)

Verdicts: 90 same-form, 1 distinct. Method: both records read for each pair (removed from work/research, kept from cases.jsonl);
the claim compared field by field (which on-disk bytes, which feature state); source checked in the v7.3 tree for the contested ones
(inode.c ext4_inode_is_fast_symlink and __ext4_iget, super.c ext4_max_size / descriptor size / hash flags, namei.c ext4_symlink,
ext4.h ext4_set_de_type). The rest rely on the kept record already citing the same symbols.

Distinct (restore): EXT4-TIME-021. With i_extra_isize 0 the v7.3 kernel sets it to 32 and decodes the extra time fields
(inode.c:5546-5562), while EXT4-INODE-007 says there are no nanosecond bits. The disagreement exists only when the bytes at 0x84..
are non-zero, which is a different image state. Restore record written with the placeholder `EXT4-INODE` replaced by `EXT4-INODE-007`;
INODE-007 needs the reverse link in its interacts_with for check_refs symmetry.

Judgement calls kept as same-form, worth a second look by a person:
- EXT4-NAMES-015 into SUPER-019/020: same flag; the htree directory with high-bit names is carried only by trigger_add/proof_add on
  SUPER-019. If Phase 2 drops that addition, the directory-content case is lost.
- EXT4-INODE-019 into EXTENTS-018: huge_file changes the allowed maximum (ext4_max_size) but not the stored form.
- EXT4-GROUPS-013 into SUPER-059: kernel forces s_desc_size = 32 without 64bit (super.c:5314-5326), so descriptors have no hi fields either.
- EXT4-GROUPS-014 into SUPER-061: descriptor hi counters stay covered by GROUPS-036 (still in the catalog).

## Not resolved / observed

- `since` is null on at least EXT4-INODE-007 (kept) and on the removed TIME-021; the common brief requires it on every case. Not
  checked across the catalog here. The restore record has `since` filled from git (commit ac27a0ec112a, first release v2.6.19-rc2).
- Evidence for the same-form verdicts that say "X states the same form" rests on the two records' citations plus the checks above, not
  on a fresh read of every cited symbol.
