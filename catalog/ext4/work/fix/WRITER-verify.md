# WRITER-verify: independent check of the 42 writer retirements

Method: each case record was read from `cases.jsonl`, then the pinned sources (linux v7.3, e2fsprogs v1.47.4, git history for v2.6.28 / v1.41.3)
were searched for an automatic writer of exactly that form (kernel path incl. mount option or ioctl, mke2fs, tune2fs, e2fsck, resize2fs,
fuse2fs, `mke2fs -d`; debugfs pokes excluded). `WRITER.log.md` was read afterwards. Version facts checked with `git describe --contains`.

Result: 37 agree (no writer), 5 disagree (writer found). Plus one of the undecided audit rows had a writer.

## Disagreements (un-retire)

| ID | Writer found | Final |
|---|---|---|
| EXT4-BLOCKMAP-022 | `chattr -e` (kernel `ext4_ind_migrate`, v3.10; e2fsprogs v1.42.8) turns an extent file into a block map while the block count is <= 0xFFFFFFFF (migrate.c checks `ext4_blocks_count(es) > EXT4_MAX_BLOCK_FILE_PHYS` at migrate time only). `mke2fs` requires the extents *feature* for 64bit (mke2fs.c "Extents MUST be enabled for a 64-bit filesystem"), not extent-mapped files; `resize2fs -b` likewise (main.c). Then resize2fs grows the fs past 2^32 blocks: a block-mapped file on a larger filesystem. WRITER read "mke2fs refuses 64bit without extents; ind_migrate refuses" as "impossible"; both refusals are about the order of steps, not the end state. | keep (hypothesis) |
| EXT4-JOURNAL-040 | `-o data=writeback,journal_async_commit` (v1 journal checksum, no metadata_csum): `jbd2_journal_commit_transaction` submits the commit record before waiting for the log buffers and `journal_submit_commit_record` drops PREFLUSH/FUA for async commit; `h_chksum[0]` is the crc32 of the logged blocks. A power loss in that window leaves a commit block whose checksum fails; `do_one_pass` (recovery.c, `chksum_error`, "interrupted commit" comment) is written for exactly this. `journal_async_commit` with `data=ordered` is refused (`ext4_load_and_init_journal`). Introduced with 818d276ceb83 (v2.6.25-rc1). WRITER's "jbd2 writes a correct checksum; a wrong one is damage" misses the async window. | keep (hypothesis) |
| EXT4-OWNER-005 | `mke2fs -E root_owner=4294967295:4294967295` (e2fsprogs v1.42.8, dc9cc700): `parse_extended_opts` uses `strtoul` with no range check, `create_root_dir` writes `i_uid`/`i_gid` and both high halves into inode 2. The live case EXT4-OWNER-008 already records the option ("any id"). WRITER only looked at `mke2fs -d` and chown. | keep (hypothesis) |
| EXT4-SUPER-004 | Feature-flags half: kernel ioctl `EXT4_IOC_SET_TUNE_SB_PARAM` (04a91570ac67, v6.18): `ext4_sb_setparams` does `es->s_feature_* \|= set mask` directly, so it does not go through the `ext4_set_feature_*` helpers (which call `ext4_update_dynamic_rev` since v5.1, c9e716eb9b34). `ext4_ioctl_set_tune_sb` has no `s_rev_level` test. On a mounted rev 0 fs it stores feature bits and leaves rev 0. WRITER used the same ioctl for SUPER-018/042/065 but did not apply it here. The "non-default s_inode_size / s_first_ino" half has no writer. | keep (hypothesis); note in the patch |
| EXT4-INODE-011 | Not-a-multiple-of-4 half: mount option `debug_want_extra_isize=N` (v4.11, 670e9875eb14) accepts any even N >= 4 (`ext4_parse_param`), checked only against inode size minus 128; `__ext4_new_inode` stores it as `i_extra_isize`; `__ext4_iget` then refuses it (`i_extra_isize & 3`). So N=6 writes the form. WRITER used the same option for TIME-016..030 with multiples of 4 only. The "extends past the inode" half has no writer. | keep (hypothesis); note in the patch |

## Agreements (37): no automatic writer found

| ID | Evidence (source searched) |
|---|---|
| EXT4-BITMAPS-011 | Every BLOCK_UNINIT writer skips or clears the last group: kernel `ext4_flex_group_add` clears it for the last group (resize.c, `bg_flags[i - 1] &= ~EXT4_BG_BLOCK_UNINIT`); kernel v2.6.28 resize.c sets no group flags; `ext2fs_initialize` (v1.41.3 and v1.47.4), `ext2fs_set_gdt_csum` (`i != group_desc_count - 1`), resize2fs (`i < group_desc_count - 1`, final clear at v1.41.3 and v1.47.4), `alloc_tables.c` (only clears). |
| EXT4-BLOCKMAP-016 | Kernel `ext4_ind_remove_space` and e2fsprogs `ind_punch` free an emptied indirect block. Caveat: e2fsck pass1 clears illegal entries in an indirect block (`*block_nr = 0`) and keeps the block, so a repair run on a pre-damaged image can leave one; that needs a damaged input first, so not counted. |
| EXT4-CSUM-006 | `mke2fs.c` clears gdt_csum when metadata_csum is set (2741-2744); `tune2fs.c update_feature_set` clears gdt_csum when metadata_csum is turned on (1431) and when uninit_bg is turned on over metadata_csum (1501-1503); the tune ioctl SET masks contain neither. |
| EXT4-CSUM-021 | Only `EXT4_CRC32C_CHKSUM` is written (mke2fs, kernel); no tool option sets another value. |
| EXT4-CSUM-022 | A wrong checksum is damage; no tool option or ioctl stores one (searched mke2fs, tune2fs, resize2fs, e2fsck, kernel tune ioctl). |
| EXT4-EAINODE-009 | Kernel only reads the Lustre-style form (`EXT4_STATE_LUSTRE_EA_INODE` in `ext4_xattr_inode_iget`) and e2fsck only checks it (`check_ea_inode`); no writer in the pinned trees, the writer is out-of-tree Lustre. |
| EXT4-EXTENTS-009 | All writers store full capacity as `eh_max`: kernel `ext4_ext_space_root` (4), e2fsprogs `ext2fs_extent_open2` (extent.c 261), fast-commit replay in both. The only smaller value is the kernel `AGGRESSIVE_TEST` compile-time cap (extents.c 303-327); not a mount option or ioctl, so not counted. |
| EXT4-EXTENTS-010 | Same: `ext4_ext_space_block` / `ext2fs_extent_node_split` (extent.c 1062) store the full block capacity; the checksum tail does not shrink `eh_max`. |
| EXT4-FEATURES-003/-004/-005 | mke2fs and tune2fs `ok_features` (v1.41.3, v1.47.4) allow only defined bits; kernel tune ioctl SET masks are listed bits only; no code ORs an undefined bit. |
| EXT4-FEATURES-006/-007/-008/-009/-012/-013 | None of dir_prealloc, imagic_inodes, lazy_bg, btree_dir, has_snapshot, compression, dirdata is in mke2fs or tune2fs `ok_features` at v1.41.3 or v1.47.4, in the kernel tune ioctl masks, or set by any kernel path. (Note: FEATURES-006 trigger text says `tune2fs -O`; tune2fs rejects them.) |
| EXT4-GROUPS-036 | A counter above 65535 needs more than 65535 clusters or inodes per group; mke2fs caps both (`EXT2_MAX_BLOCKS_PER_GROUP` since b21bf267, 2002), the kernel resize keeps `s_blocks_per_group`. |
| EXT4-IFLAGS-014/-015/-019 | `EXT2_FL_USER_MODIFIABLE` = 0x604B80FF has none of 0x100-0x800, 0x2000, NOCOW, snapshot or reserved bits; `fuse2fs` masks with it; `create_inode.c COPY_FLAGS_MASK` omits them; ext4 has no code that sets them. |
| EXT4-INODE-014 | Kernel validates `s_want_extra_isize`/`s_min_extra_isize` at mount (`v > max` -> -EINVAL); the debug mount option checks the same bound (`ext4_check_opt_consistency`) and changes only in-memory state; mke2fs stores 32 (initialize.c 218). |
| EXT4-INODE-020 | `ext2fs_inode_size_set` writes `i_size_high` for directories only with largedir and returns `EXT2_ET_FILE_TOO_BIG` for other non-regular types; kernel sizes of dirs and symlinks stay below 4 GiB without largedir. |
| EXT4-INODE-031 | Hurd osd2 fields `h_i_mode_high`, `h_i_author`, `h_i_reserved1`: written by no code in the pinned trees (`mke2fs -o hurd` writes zero osd2; grep of lib/ext2fs, misc, resize finds only reads in block.c). The only writer is the Hurd ext2fs server, outside the writers listed in the rule. `h_i_uid_high`/`h_i_gid_high` sit at the Linux offsets. |
| EXT4-INODE-032 | No writer of `i_faddr` in kernel or e2fsprogs outside debugfs. |
| EXT4-INODE-037 | Kernel: `EXT4_INODE_HAS_XATTR_SPACE` requires non-zero `i_extra_isize`. e2fsprogs `ext2fs_xattrs_write` sets `i_extra_isize` from `s_want_extra_isize` (or 4) when it is 0 (ext_attr.c 770-777). |
| EXT4-JOURNAL-022 | needs_recovery is cleared only after the journal is flushed (kernel `ext4_mark_recovery_complete`, `ext4_freeze`, unmount; e2fsck `e2fsck_clear_recover` after the journal superblock reset; debugfs `journal_run`). Backup superblocks written by `ext2fs_flush` have the flag cleared (closefs.c 328), which is a different object from the primary superblock. |
| EXT4-MMP-005 | `mmp_new_seq` (kernel, `get_random_u32_below(SEQ_MAX + 1)`) and `ext2fs_mmp_new_seq` loop until `<= EXT4_MMP_SEQ_MAX`; other writes are CLEAN or FSCK. |
| EXT4-STATE-013 | `EXT4_ORPHAN_FS` is set in `s_mount_state` only around `ext4_orphan_cleanup` (super.c 5734-5736) and `EXT4_FC_REPLAY` only during replay (fast_commit.c 2588, cleared in `ext4_fc_replay_cleanup`); `s_state` is written from `s_mount_state` only at unmount/remount (super.c 1340, 6748), after both are cleared. |
| EXT4-SUPER-005 | `ext2fs_initialize` and closefs write 11; mke2fs has no first_ino option. |
| EXT4-SUPER-007 | `parse_extended_opts` refuses `revision` above `EXT2_MAX_SUPP_REV` (1). |
| EXT4-SUPER-008 | No code writes `s_minor_rev_level` (only `tst_super_size.c` reads its size). |
| EXT4-SUPER-022 | `ext2fs_initialize` sets one hash flag (579-581); e2fsck sets one when neither is set (super.c 858-868); kernel (super.c 5285-5296) and the tune ioctl set one only when neither is set. |
| EXT4-SUPER-025 | mke2fs generates the seed when `-E hash_seed` is absent or all zero (3409-3414); tune2fs generates it when null (1364); ioctl does the same. No writer stores zero. |
| EXT4-SUPER-059 | Kernel `ext4_blocks_count_set` and friends write the hi halves from a value below 2^32 on a non-64bit fs (zero); e2fsprogs writes hi only with 64bit. |
| EXT4-SUPER-076 | No code writes `s_algorithm_usage_bitmap`, `s_prealloc_blocks`, `s_snapshot_*`, `s_lpf_ino`, `s_reserved` (grep); `s_prealloc_dir_blocks` is only read (e2fsck pass1.c 3647). |
| EXT4-TIME-007 | Kernel `ext4_encode_extra_time` and `ext2fs_inode_xtime_set` store normalised nanoseconds. |

## WRITER.log.md compared

WRITER.log agrees with all 37 agreements. For the five disagreements its reasoning, and what the source supports:

- BLOCKMAP-022: log says "no code stores a pointer above 2^32; ind_migrate and mke2fs refuse". The case is a block-mapped file on a filesystem of more than 2^32 blocks (pointers stay below 2^32); the migrate refusal is checked when the file is converted, and growth comes later. Source supports a writer.
- JOURNAL-040: log says "jbd2 writes a correct checksum". `journal_submit_commit_record` computes it correctly, but with async commit the record reaches the disk before the blocks it covers. Source supports a writer.
- OWNER-005: log considered `chown` and `mke2fs -d` only; `-E root_owner` takes any value. Source supports a writer.
- SUPER-004: log says tune2fs and the kernel raise the revision before setting a feature. True of `ext4_set_feature_*` and tune2fs; not of the tune ioctl. Source supports a writer.
- INODE-011: log says libext2fs and the kernel store only valid values. `debug_want_extra_isize` stores any even N. Source supports a writer for the not-a-multiple-of-4 half.

Also noted: INODE-031 is agreed on the reading "the Hurd server is not one of the listed writers"; if the orchestrator counts an OS driver outside the pinned trees as a writer, the case stays.

## Undecided audit rows (step 3)

The brief names 3; the audit has 69 rows with `automatic_writer_found` no/unclear. 42 are retired and 26 get a `written_by` op in WRITER.patch; exactly one row has neither: **EXT4-INLINE-018** (`automatic_writer_found` no). Decision: writer found, keep. `misc/mke2fs.c` refuses `inline_data` only when `fs_param.s_inode_size == 128`; `s_inode_size` is assigned from `inode_size` only when that is non-zero (2816-2826), and `inode_size` comes from `-I` or the profile (2801-2802). With no `-I` and a `MKE2FS_CONFIG` file without `inode_size` it stays 0, the test passes, and `ext2fs_initialize` sets 128 (initialize.c, `set_field(s_inode_size, EXT2_GOOD_OLD_INODE_SIZE)`). The refusal exists since b451c8dd (v1.43). tune2fs and the kernel tune ioctl cannot set the bit. The patch sets `written_by`, `requires` (the old `-I 128` requirement is refused by mke2fs), `trigger`, `notes` and sources. The other two audit rows I could not identify: if the orchestrator has ids for them, send them.

## Anchor remap (step 4)

70 items were not available as a list; the script-derived set is the anchor-map rows whose cases would all be retired by WRITER.patch: 62 rows (none of them depends on the 5 un-retired cases). Result in `WRITER-map.tsv`: 13 mapped to live cases, 49 not-relevant. Five more rows reference cases retired by earlier waves and are outside WRITER's scope: `DX_HASH_LAST`, `EXT2_HASH_FLAG_INCOMPAT`, `EXT4_FT_MAX` (two lists), `ext4_super_block.s_encryption_level`; not decided here.

Mapped (a): `s_minor_rev_level` -> EXT4-SUPER-001; `bg_used_dirs_count_lo` -> EXT4-GROUPS-008; the three `bg_*_hi` -> EXT4-GROUPS-009; `i_obso_faddr` -> EXT4-INODE-001; `h_i_uid_high`, `h_i_gid_high` -> EXT4-OWNER-002 and EXT4-SUPER-010; `h_i_mode_high`, `h_i_author`, `h_i_reserved1` -> EXT4-SUPER-010; `eh_max` -> EXT4-EXTENTS-002, EXT4-EXTENTS-004; `EXT4_MMP_SEQ_MAX` (limits) -> EXT4-MMP-002, EXT4-MMP-004.
Not-relevant (b): never-written legacy feature bits (17 rows), never-written i_flags bits (24 rows), `EXT4_ORPHAN_FS` (in-memory mask), `EXT2_FEATURE_COMPAT_SUPP` and `EXT4_MAX_SUPP_REV` (compile-time), five unused superblock fields.

## Applying the patch

`WRITER-verify.patch.jsonl` (44 ops). Because `apply_patches.py` runs `retire` after all `set` ops, a `set status` cannot undo a retire: **drop WRITER.patch's `retire` ops for BLOCKMAP-022, JOURNAL-040, OWNER-005, SUPER-004, INODE-011, and its `set EXT4-SUPER-004 interacts_with []` op** (the verify patch restores `["EXT4-FEATURES-001"]`). Their other WRITER link-clearing ops are empty lists already. The anchor-map rows for these five were not all-retired, so no map change follows. If WRITER wrote invariant leads for any of the five (`WRITER.invariant-leads.jsonl`), they remain valid as failure classes.
