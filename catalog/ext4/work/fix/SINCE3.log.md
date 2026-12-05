# SINCE3: trace of the `since` items review2 left unsettled

Output: work/fix/SINCE3.patch.jsonl (64 ops: 19 `set since`, 45 `append source`). cases.jsonl not touched.
Method: `git log -S/-G`, `git describe --contains`, `git show <tag>:<path>` in the cache (linux v7.3 and e2fsprogs v1.47.4 full clones, all tags).
Scratch: scratchpad SINCE3/gen.py (generator, holds the why text). Git was run from WSL on the /mnt/c cache (no libclang use).
Rule used: since = earliest release (kernel or tool) that writes the form; <= v2.6.28 when the v2.6.28 tag or a pre-cut-off commit shows it.

## Values
| Item | Was | Now | Basis |
|---|---|---|---|
| EXTENTS-018 | v4.19 | <= v2.6.28 | v2.6.28 ext4_max_size admits block 2^32-1, so block 2^32-2 is writable; f17722f917b2 (v3.0) made 0xFFFFFFFE the largest block; bcd8e91f98c1 (v4.19) is an overflow-check fix only |
| SUPER-054 | v3.2 | <= v2.6.28 | offset 0x248 is inside s_reserved[162] at v2.6.28 (zero) and ext4_statfs computes overhead itself; kernel named the field in 281b59959707 (v3.2); e2fsprogs had it as s_overhead_blocks (4df16182, v1.42), renamed s_overhead_clusters (6022925d, v1.46.0) |
| EXTENTS-027/028/029 | v3.7-rc1 (SINCE set v3.0) | <= v2.6.28 | 3977c965ec35 (v2.6.26-rc1) zero-outs: whole extent when ee_len <= 14, tail when allocated <= 7, head when remaining orig_ex <= 7; v2.6.28 code has all three shapes. Threshold became 8 blocks (32 KiB) at v3.7 (67a5da564f97): threshold changed, form did not |
| CASEFOLD-004 | e2fsprogs 1.45.1 | v5.2 | b886ee3e778e; v5.1 ioctl refuses the flag (EXT4_FL_USER_VISIBLE 0x304BDFFF); no e2fsprogs tool sets it on a directory (chattr goes through the kernel ioctl; mke2fs -d flag propagation 06d27774 is v1.47.3) |
| CASEFOLD-005 | v2.6.29 | v5.2 | b886ee3e778e adds EXT4_CASEFOLD_FL to EXT4_FL_INHERITED and EXT4_REG_FLMASK (opened, both hunks) |
| CASEFOLD-006 | e2fsprogs 1.45.1 | v5.2 | b886ee3e778e ext4fs_dirhash hashes utf8_casefold(name) |
| CASEFOLD-007 | v5.17 | v5.2 | v5.2 utf8_casefold already uses utf8nfdicf and README.utf8data names Unicode 12.1.0; 6ca99ce756c2 (v5.17) only caches tables |
| CASEFOLD-011 | e2fsprogs 1.43.0 (tools) | v5.2 | v5.2 ext4_match compares casefolded names for inline directories; ext4_empty_dir accepts an inline dir |
| CASEFOLD-015/016/017/019 | e2fsprogs v1.45.7 (016/017 v5.13) | v5.13 | v5.12 refuses to mount encoding + encryption; 471fbbea7ff7 (v5.13-rc1~79^2~25) removes the check and writes the hash. e2fsprogs 61421ee5 (v1.45.7) only reads/rewrites existing directories; no e2fsprogs tool sets ENCRYPT_FL on a new inode. The v1.45.7 RelNotes sentence "v5.5 Linux kernel" does not match the kernel history |
| CRYPT-020 | e2fsprogs v1.43 | v4.1 | d5d0e8c7203a (v4.1-rc1) crypto_fname.c: ciphertext names, '.'/'..' passed through; v1.43 only added the debugfs ls display |
| CRYPT-022 | e2fsprogs 1.43.0 (tools) | v4.2 | f5aed2c2a825 (v4.2-rc1) permits inline_data with encryption and adds the empty-inline-dir conversion; at v4.1 inline data was switched off for every inode on a kernel with encryption |
| QUOTA-001 | e2fsprogs 1.42 | e2fsprogs v1.42 (value kept, citation replaced) | RelNotes v1.42 "Initial support for quota as an integrated feature" (build option --enable-quota, off by default); 1f5d7a89 mke2fs support (v1.42); kernel 7c319d328505 is v3.6 (2012-09-30), v1.42 is 2011-11-29 |
| QUOTA-002/003 | v3.2 | e2fsprogs v1.42 | v1.42 mke2fs `-E quotatype=usr|grp`, quota_write_inode(qctx, qtype); the old v3.2 citation 281b59959707 is the bigalloc commit |

## Free-text rows with no new citation in review2 (8 rows)
CASEFOLD-018 (value kept: v1.45.0, mke2fs e7236a94 v1.45.0~27 and fname_encoding in v1.45.0 feature.c, citation added),
CRYPT-030 (value kept: e2fsck check 2ba05753 v1.46.0~108; case is retired, the form is only reachable by corruption or inode editing; citation added),
EXTENTS-023 (kept; 23a1b987 v1.42.10~83 already cited and re-checked), FEATURES-014 (kept; 611d3413 v1.44.3-rc1~53 already cited and re-checked),
GROUPS-023 (corrected v1.42.10 -> "<= v2.6.28": layout is the same formula in v2.6.28 descriptor_loc and v1.41.3 ext2fs_super_and_bgd_loc; the 1.42.10 note and commits d36b957b/6ff02832 fix libext2fs opening 1 KiB meta_bg filesystems),
ORPHAN-011 (kept v1.47.0; 818da4a9 v1.47.0~41, v1.47.4 RelNote added),
SUPER-055 (kept v1.46.0; 59037c53 v1.46.0~72 added), SYMLINK-003 (kept "<= v2.6.28"; v2.6.28 ext4_symlink appended).
SYMLINK-011 skipped (retired).

## Not resolved / for the coordinator
- EXTENTS-018: kept as the form "extent ending at 0xFFFFFFFE", written since extents exist. If the case is meant as "the largest possible file", the release is v3.0 (f17722f917b2); decision is yours, both are cited.
- SUPER-054 alternative if the case is read as "the field named s_overhead_clusters in the kernel": v3.2 (281b59959707).
- EXTENTS-031/032 (set to v3.0 by SINCE from 47ea3bb59cf4, not in this unit) were not re-opened; 027..029 show that 47ea3bb59cf4 is the split-extent rewrite, not the zero-out start. Whether 031/032 follow the same pattern was not checked.
- Weak citations left alone (outside this unit's list): the BIGALLOC-* and several e2fsprogs v1.42 rows cite the RelNotes line "Fix various e2fsck bugs when trying to repair bigalloc file systems", which shows bigalloc support existed but not the introducing release of the writer.
- cases.jsonl was being merged while this ran; "was" values above come from review2.jsonl and the file at the time of reading.
