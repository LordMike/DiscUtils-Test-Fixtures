# GROUPS fix log
- Lint: hedges fixed in BIGALLOC-004, BITMAPS-006/009/010/011, GROUPS-011/012/017/036 (and a wrong claim in BIGALLOC-002 and GROUPS-016 proof). Remaining lint lines are since/requires (other worker).
- BITMAPS-012 (native bit numbering, NEW-R02-002): retired; no current path (bitops.c, rw_bitmaps.c, kernel ext4_set_bit). Suggested not-covered.md line is in the retire reason.
- Ledger: rows 4, 60, 59, 161 verified; 62 split (new row for last flex group); 63 corrected to 1.42.10. since corrections: GROUPS-005/006/007 -> 1.42.10, GROUPS-018 -> 1.42.12 (patch carries them; the since worker may overwrite). GROUPS-023 since (1.42 in case) should be 1.42.10 per the row; not patched.
- Past form: NEW-GROUPS-001 (last flex group spacing before 1.42.12). New: NEW-GROUPS-002 (bigalloc ratio 1).
- BITMAPS-010 rewritten: mke2fs does not flag backup/meta_bg groups; resize2fs and kernel resize do. Flex_bg hosts dropped from the title.
- Variants: BITMAPS-001, -002, -008, -010, GROUPS-017, -022. No duplicates found. No case retired as invariant (leads file written for three rules).
- Unsettled: the pre-1.41.10 flex layout; how the kernel resize clears BLOCK_UNINIT on flex hosts (uninit_mask) not read.
