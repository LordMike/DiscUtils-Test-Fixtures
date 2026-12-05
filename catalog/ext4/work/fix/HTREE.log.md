# HTREE fix worker log (HTREE + CASEFOLD)

Scratch files: scratchpad/wave2-HTREE (gen.py builds the outputs from cases.jsonl as read at the time; copy.jsonl is the patched scratch copy that the lint ran on: no hedges, no "unknown" values left for these IDs; requires/excludes/since lint lines belong to the other worker).

## Lint (item 1)
Fixed: CASEFOLD-003 (notes), 009, 010, 011 (notes), 013 (logical_effect), 014 (name), 016 (notes), HTREE-017 (notes).

## Notes items (item 2)
- NEW-R18-006 / CASEFOLD-025: ext4 loads UNICODE_AGE(12,1,0) (super.c ext4_sb_encoding_map); utf8_load rejects a version missing from utf8agetab; last entry 0xc0100. Notes rewritten.
- NEW-R02-003 / CASEFOLD-018: feature bit stayed 0x20000 across the rename (e2fsprogs 28887533 v1.45.1-rc1~8; reserved by 44a1d8b9 v1.45.0~32). Notes rewritten.
- NEW-R08-001/002 (HTREE-029/030): no overlap with HTREE-005/023/024 (those are depth and size; 030 is the 28-bit block number). 029 retired as a failure case (bits 28-31 reserved, never written); 030 kept; ledger row 198 now cites 030 only.
- 1.45.3 large_dir + inline note: no new case; HTREE-023 and INLINE-021/023 already carry it.
- HTREE-004/-018/-024 invariant classes: not touched here (invariants worker).
- Duplicates NEW-R04-011/012 vs NEW-R05-002 and NEW-R05-001: already present as HTREE-026/027/028 (distinct forms: no-slack past form, compact linear, slack htree); none retired. No overlap found with DIR/INLINE/CRYPT cases.
- CASEFOLD-003: bit is 1<<1 (include/linux/fs/super_types.h), introduced by 9e28059d5664 (v6.15-rc1). The old since v5.10 / c843843e714c was wrong and is replaced. Effect text corrected (the bit disables the linear fallback in ext4_find_entry and enables hash-only rejection in ext4_match; the old text said "trust the dirent hash" only).

## since corrections made (all with a version-naming commit)
CASEFOLD-003 v6.15-rc1; CASEFOLD-005 v5.2-rc1 (was v2.6.29, an ext2 commit); CASEFOLD-007 v5.2-rc1 (was v5.17); CASEFOLD-015/019 v5.13-rc1 (+ written_by.from for 015/016/017/019, replacing "kernel 5.5 per e2fsprogs notes"); HTREE-005 and -023 v4.13-rc1 (was e2fsprogs 1.44.0 / v3.3 codepoint reservation); HTREE-019/-020 v3.5-rc1 (-020 was "<= v2.6.28"); HTREE-024 "<= v2.6.28" (was v4.13: the 2-level limit is in ext3 at 1da177e4c3f4).
Unresolved difference: e2fsprogs v1.45.7 note says the kernel supports casefold+encrypt from v5.5; kernel history shows v5.13-rc1 for hash-in-dirent (471fbbea7ff7). Both recorded in ledger row 20.

## Ledger (item 3)
Verified: rows 12, 17, 20, 21, 39 (shared with DIR-006/014; DIR worker may replace the same row), 65, 163; row 198 re-pointed. Dropped: none. Past form added: NEW-HTREE-001 (INDEX_FL on a one-block directory, e2fsck <= 1.29; supersedes HTREE-001). Not turned into a past-form case: row 198 (24-bit mask was a reader mask, no writer produced bits 24-27).
Seen, not recorded: v1.30 note "e2fsck no longer creates an empty directory entry at the end of a block when optimizing" (another past form candidate, not in the ledger).

## Variants/splits (item 4)
variants (hash signedness signed/unsigned): HTREE-006/007/008, CASEFOLD-006. HTREE-022: block size 1024/4096. HTREE-031/032 stay single cases (three names in one directory, one image).

## Case vs invariant (item 6)
Retired "failure case: see invariants": CASEFOLD-009, 010, 013, 014, HTREE-025, HTREE-029. Leads in HTREE.invariant-leads.jsonl (7 rules incl. s_def_hash_version == 6 refused). Overlap: INV-HTREE-007 (025), INV-022/023 (013), INV-024 (009).
Retired cases remain in other cases' interacts_with lists; merge should prune.
