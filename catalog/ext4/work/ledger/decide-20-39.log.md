# Decide, change points 20-39 (EXT4-V-020 .. EXT4-V-039)

Index = zero-based line of `work/version/change-points.jsonl` (index 20 = v1.45.5 bigalloc bad blocks, index 39 = v3.5 64-bit journal).
Everything below is decided from source and history (pinned linux v7.3 / e2fsprogs v1.47.4 cache, `git show <tag>:<path>` for other tags); nothing was tried.
Scratch: `<scratchpad>/DECIDE-20/` (generator `gen.py`, `dump.txt`, `cases.copy.jsonl` for the lint run). The patch applied to the copy gives lint 0.

`driver_needed` rule used: the newest checkpoint release inside the range that wrote the past form; the end of the range is given here.

| Index | Change | recorded_as | Basis |
|---|---|---|---|
| 20 | mke2fs -l bigalloc bad block bitmap mark | older-driver, e2fsprogs v1.45.0 (range v1.42..v1.45.4) | bitmap bytes differ; v1.47.4 marks `blk`; no option restores the cluster index |
| 21 | fast commit s_num_fc_blks default, recovery tolerance | none | older releases wrote no fast commit field (padding at kernel-jbd.h:208, v1.42.11); a journal without fast_commit is the latest default; the commit-time rule is reader behaviour |
| 22 | s_overhead_clusters 0 before v1.46.0 | older-driver, e2fsprogs v1.45.0 (range ..v1.45.7) | v1.47.4 writes it unless `-S`; `-S` also sets ERROR_FS and zeroes bg_itable_unused, so not the clean form. Latest kernel rewrites it on a rw mount (v5.18+), recorded as migration on-mount |
| 23 | default inode size 256 (v1.46.4); bigalloc warning | latest-with-option `mke2fs -I 128` | warning change alters no bytes. Migration explicit `tune2fs -I 256` yields EXT4-INODE-015 (added to `cases`) |
| 24 | xattr entry hash signed char | older-driver, kernel v5.10 (range ..v6.1) | no writer in v7.3 kernel or v1.47.4 e2fsprogs uses the signed variant (only verification). Mixed volume: NEW-DECIDE-20-002 |
| 25 | metadata_csum_seed and orphan_file default on | latest-with-option `mke2fs -t ext4 -O ^metadata_csum_seed,^orphan_file` | migration explicit `tune2fs -O orphan_file` / `-O metadata_csum_seed`; resulting state equals EXT4-ORPHAN-008 / EXT4-CSUM-018 (same libext2fs creation code), so no new case |
| 26 | RAID stripe width from non-rotational device | none | field layout and meaning unchanged; only the value mke2fs picks on a block device changed (regular files never); `-E stride/stripe_width` unchanged |
| 27 | hash signedness flag (v2.6.29-rc1) | older-driver, kernel v2.6.28 | kernel option cannot make the kernel ignore the flag. Mixed volume: NEW-DECIDE-20-001 |
| 28 | no orphan list without journal | none | kernels before v2.6.29 refused to mount a no-journal volume ("No journal on filesystem", super.c:2285 at v2.6.28), so no release wrote that form. See question 1 below |
| 29 | hash signedness past form (EXT4-NAMES-018) | same as 27 | |
| 30 | inherited inode flags | older-driver, kernel v2.6.28 (range ..v2.6.29) | |
| 31 | pre-1970 time, epoch bits unmasked | older-driver, kernel v2.6.28 (range ..v2.6.31) | migration explicit e2fsck -f; the repaired inode is an ordinary current-form inode, no new case |
| 32, 33, 34 | error-recording fields, s_mount_opts, default-mount-opt bits (v2.6.36) | latest-with-option `tune2fs -E force_fsck` | sets ERROR_FS and no error field (tune2fs.c:2325-2328); the empty s_mount_opts and absent 0x100-0x800 bits are the latest defaults. 32 and 33 are the same row (v2.6.36-rc1 and v2.6.36) |
| 35 | lazy itable init default | latest-with-option `mke2fs -E lazy_itable_init=0` | migration on-mount (ext4lazyinit, default init_itable); the zeroed result equals the flag-set form of EXT4-BITMAPS-008, no new case |
| 36 | zero-out fallback moved to ext4_split_extent | none | shape for unwritten to written is identical at v2.6.28 and v7.3 (whole extent written, zeros stored outside the range); written to unwritten is new in v7.0 (plain since) |
| 37 | online resize old per-group ioctl | latest-with-option, environment variable `RESIZE2FS_KERNEL_VERSION=3.2.0 resize2fs` | not a -O/-E/-o option; flagged here. v7.3 kernel still handles EXT4_IOC_GROUP_ADD |
| 38 | metadata_csum tails (v3.5) | latest-with-option `mke2fs -O ^metadata_csum` | migration explicit `tune2fs -O metadata_csum`, covered by EXT4-DIR-014 |
| 39 | journal INCOMPAT_64BIT only above 2^32 blocks | older-driver, kernel v2.6.28 (range ..v3.4) | mke2fs never sets the journal bit and logs need a kernel to write; v3.5+ mount recovers first, then sets the bit, so no mixed log |

## New cases (patch file)

- NEW-DECIDE-20-001 (EXT4-NAMES): directory hashed with both signednesses (flag set by mke2fs from its host, old kernel ignoring it, new kernel obeying it). Covers 27 and 29.
- NEW-DECIDE-20-002 (EXT4-XATTR): block with signed-hash and unsigned-hash entries. Covers 24. Only one assignment of an entry hash exists in v7.3 (`xattr.c:1847`), so existing entries keep theirs.

Checked and not made into cases: the kernel mount-time migrations at 22 (overhead written), 35 (lazy init) and 39 (journal 64BIT) produce states equal to existing current-form cases; a partly-initialised lazy-init volume (some groups flagged) is a per-group state already within EXT4-BITMAPS-008.

## Unresolved, for the caller

1. Index 28: the change point records v2.6.29 as the change, but the history shows v2.6.29 introduced no-journal mode (0390131ba84f) with `ext4_handle_valid` early return in ext4_orphan_add; the `!s_journal` form is c9b92530a723 (v3.7). No on-disk past form exists either way, so closed as none. The ledger-candidate row behind it could be reworded; not touched.
2. Reading by the latest ("yes") is decided from source alone and was not tried. Weak spots: index 20 (latest e2fsck would report bitmap differences; kernel mount does not compare the bad block inode with the bitmap), 27/29 (a directory hashed with the signedness opposite the flag reads wrong, see NEW-DECIDE-20-001; recorded yes for the agreeing case).
3. Index 22: `mke2fs -S` writes the field as 0 but also changes other state, so not recorded as an option; confirm in Phase 2 if a recovery-form image is acceptable.
4. Index 37 option is an environment variable of resize2fs, not a mount option or `-O`/`-E`; the brief's step 2 text lists only the latter.
5. Index 24: e2fsprogs through v1.46.5 also wrote the signed hash on a signed-char host (ext_attr.c `char *name`, v1.46.5 per the case citation); no e2fsprogs checkpoint is named in driver_needed, kernel v5.10 is.
6. Ledger-candidate rows needing no change; no unverified version claims were added.
