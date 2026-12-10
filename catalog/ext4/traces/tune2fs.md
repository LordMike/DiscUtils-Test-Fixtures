# Trace: tune2fs (e2fsprogs v1.47.4)

Sources: `e2fsprogs` v1.47.4 only (no older e2fsprogs tree is on this machine). Pointers are `e2fsprogs:path:line symbol`.
Marks: `traced` = followed in code; `assumed` = not followed (reason given); `unobserved` = runtime state, Phase 2 must observe.
Inputs: 25 build lines of EXT4-QUOTA-* records (writer `tune2fs`). The inputs file has **no `recipe` line and no `base_layout` line**
(checked all 25 lines); the "Base layouts" section therefore gives the layouts tune2fs leaves for the bases the build lines imply (section 10).

Option groups (one section each): 1 main flow and common guards; 2 `-O quota`; 3 `-O ^quota`; 4 `-O project` / `-O ^project` and
`-O quota,project`; 5 `-Q`; 6 quota file writer (inode, tree, blocks); 7 usage computation (`quota_compute_usage`);
8 `-I`; 9 other features the inputs use (`orphan_file`, `ea_inode`, `extent`); 10 base layouts; 11 records the code cannot serve; 12 traps.

## 1. Main flow and common guards (every option below passes through this)

Order of work in `main`, each step only if its flag was given (all traced):

| # | Step | Pointer |
|---|---|---|
| 1 | parse argv; `-O`, `-Q`, `-I`, `-E`, `-z` each set `open_flag = EXT2_FLAG_RW`; `-O` and `-o` once only | e2fsprogs:misc/tune2fs.c:1986 optstring; :2140-2155 case 'O','Q'; :2202-2220 case 'I' |
| 2 | exactly one device argument, else usage | e2fsprogs:misc/tune2fs.c:2227-2230 |
| 3 | `ext2fs_open2` with RW, 64BITS; external journal device refused | e2fsprogs:misc/tune2fs.c:3245-3276 |
| 4 | `-I` pre-checks (section 8) | e2fsprogs:misc/tune2fs.c:3279-3312 |
| 5 | `ext2fs_check_mount_point` fills `mount_flags` | e2fsprogs:misc/tune2fs.c:3338-3346 |
| 6 | journal with `needs_recovery`, RW, not mounted/busy: **replays it first** (`ext2fs_run_ext3_journal`); on failure exit 1. With `NO_RECOVERY` defined only a warning | e2fsprogs:misc/tune2fs.c:3348-3376 |
| 7 | `fs->flags |= EXT2_FLAG_SUPER_ONLY` (only the primary superblock is written unless a step clears it) | e2fsprogs:misc/tune2fs.c:3379 |
| 8 | `-o`, then `-O` (`update_feature_set`), then `-E`, journal add, orphan-file create, then **`-Q`/quota (`handle_quota_options`)**, then `-U`, then `-I`, then checksum rewrite | e2fsprogs:misc/tune2fs.c:3494-3554, :3556, :3697-3741 |
| 9 | close: `ext2fs_close_free` writes bitmaps, group descriptors (if SUPER_ONLY cleared), backup superblocks (MASTER_SB_ONLY was cleared at :3329), then the primary superblock | e2fsprogs:misc/tune2fs.c:3329, :3783; e2fsprogs:lib/ext2fs/closefs.c:483-512 ext2fs_close2 |

Close-time writes (all `traced`):
- `s_wtime` = now. e2fsprogs:lib/ext2fs/closefs.c:304.
- `fs->write_bitmaps` runs before group descriptors are written (bitmap checksums live in the descriptors). :316-320.
- Backup superblocks (`i` > 0, with a superblock) are written with `EXT2_VALID_FS` cleared and `needs_recovery` cleared, `s_block_group_nr` per group
  (`write_backup_super`); the primary gets `s_state` restored. :327-328, :390-395, :427-435.
- With SUPER_ONLY cleared, `old_desc_blocks` descriptor blocks are written at every group that has a copy (all groups when MASTER_SB_ONLY is clear). :396-412.
- `s_kbytes_written` is increased only if it was already nonzero. e2fsprogs:lib/ext2fs/closefs.c:496-507.

Common guards (apply to every section):

| Guard | Condition | Effect | Pointer |
|---|---|---|---|
| mounted/busy | `-Q` given, or quota changed through `-O`, and `mount_flags & (EXT2_MF_BUSY \| EXT2_MF_MOUNTED)` | message, exit 1, nothing written by the quota step | e2fsprogs:misc/tune2fs.c:3544-3550 |
| no fsck needed for quota | quota steps call neither `check_fsck_needed` nor clear `EXT2_VALID_FS` | `s_state`, `s_lastcheck`, `s_mtime` untouched | e2fsprogs:misc/tune2fs.c:1779-1896 (no call); the callers of `check_fsck_needed` are :1370,:1409,:1451,:1660,:3303,:3574 |
| dirty journal | `needs_recovery` set | replayed before any edit (step 6) | e2fsprogs:misc/tune2fs.c:3361-3375 |
| feature not in `ok_features` | any `-O name` outside the list | `Setting filesystem feature '%s' not supported.`, exit 1 | e2fsprogs:misc/tune2fs.c:1177-1195 |
| feature not in `clear_ok_features` | any `-O ^name` outside the list | `Clearing filesystem feature ... not supported.`, exit 1 | e2fsprogs:misc/tune2fs.c:1184-1189 |
| rc != 0 | any earlier step failed | `exit(1)` at `closefs`, **no close, nothing flushed** except what was already written to the device | e2fsprogs:misc/tune2fs.c:3773-3778 |

Feature lists (`traced`):
- `ok_features` (set allowed) includes: compat `has_journal`, `dir_index`, `fast_commit`, `stable_inodes`, `orphan_file`; incompat `filetype`,
  `extent`, `flex_bg`, `ea_inode`, `mmp`, `64bit`, `encrypt`, `metadata_csum_seed`, `largedir`, `casefold`; ro_compat `large_file`, `huge_file`,
  `dir_nlink`, `extra_isize`, `uninit_bg`(gdt_csum), `sparse_super`, **`quota`**, `metadata_csum`, `read-only`, **`project`**, `verity`. e2fsprogs:misc/tune2fs.c:182-212.
- `clear_ok_features` (clear allowed) includes: `has_journal`, `resize_inode`, `dir_index`, `fast_commit`, `orphan_file`; `filetype`, `flex_bg`, `mmp`, `64bit`,
  `metadata_csum_seed`, `casefold`; `large_file`, `huge_file`, `dir_nlink`, `extra_isize`, `uninit_bg`, **`quota`**, **`project`**, `metadata_csum`, `read-only`.
  **Not clearable:** `extent`, `ea_inode`, `encrypt`, `largedir`, `sparse_super`, `verity`, `stable_inodes`. e2fsprogs:misc/tune2fs.c:214-238.
- `FEATURE_ON(type,mask)` = bit absent in the saved old word and present after `e2p_edit_feature2`; `FEATURE_OFF` the reverse. Setting a bit that is already
  set, or clearing one already clear, is **not** a change: no branch below runs. e2fsprogs:misc/tune2fs.c:1166-1171.

## 2. `-O quota` (EXT4-QUOTA-001, 007, 008, 009, 016, 018, 019, 020, 022, 024, 025, 027, 031, 034, 660, 688, 7062)

**Path.** `parse_tune2fs_options` (`-O` stored in `features_cmd`) -> `update_feature_set` -> `e2p_edit_feature2` sets the quota bit in `sb` ->
`FEATURE_ON(quota)` branch (sets defaults, **clears the bit again in memory**) -> `handle_quota_options` -> `quota_init_context` ->
`quota_compute_usage` -> per type: `quota_file_exists`/`quota_read_all_dquots` -> `quota_write_inode` -> `quota_file_create` -> `quota_inode_init_new`
-> `v2_new_io` -> `write_dquots` -> `quota_set_sb_inum`; then the quota bit is set again.
Pointers: e2fsprogs:misc/tune2fs.c:1548-1565 (FEATURE_ON quota); :1779-1896 handle_quota_options; e2fsprogs:lib/support/mkquota.c:294 quota_init_context, :472
quota_compute_usage, :165 quota_write_inode; e2fsprogs:lib/support/quotaio.c:312 quota_file_create, :271 quota_inode_init_new; e2fsprogs:lib/support/quotaio_v2.c:298 v2_new_io.

**Guards.**

| # | Condition | Effect | Pointer |
|---|---|---|---|
| G1 | quota bit already set on the volume | `FEATURE_ON` false: **no-op, exit 0** (does not add a missing project/usr/grp file) | e2fsprogs:misc/tune2fs.c:1548 |
| G2 | `-Q` also given (so `Q_flag` already 1) | the "enable usr and grp by default" loop is **skipped**; only the types named in `-Q` are enabled | e2fsprogs:misc/tune2fs.c:1554-1563 vs :2150 |
| G3 | `-Q` not given | `quota_enable[USR]=quota_enable[GRP]=QOPT_ENABLE`, **`quota_enable[PRJ]=QOPT_DISABLE`** | e2fsprogs:misc/tune2fs.c:1556-1562 |
| G4 | the quota bit is cleared in memory at :1564 and set again only at :1857-1860, after the first file is written | a failure before that leaves the bit **off** on disk | e2fsprogs:misc/tune2fs.c:1564, :1857 |
| G5 | `quota_enable[PRJ]==ENABLE` and `s_inode_size == 128` | `Cannot enable project quota; inode size too small.`, return 1, **nothing created** (also checked in the feature branch :1569) | e2fsprogs:misc/tune2fs.c:1795-1800 |
| G6 | for each type: enable requested but `s_*_quota_inum != 0` | that type is skipped (no rewrite of an existing file) | e2fsprogs:misc/tune2fs.c:1803-1805, :1834-1835 |
| G7 | all requested types already match (enable with inum set, disable with inum 0) | `return 0` before `quota_init_context` | e2fsprogs:misc/tune2fs.c:1802-1817 |
| G8 | type is usr/grp: file goes to inode **3 / 4 whatever the superblock holds** (`EXT4_USR_QUOTA_INO`, `EXT4_GRP_QUOTA_INO`); type prj with `s_prj_quota_inum==0`: new inode from `ext2fs_new_inode` | see section 6 | e2fsprogs:lib/support/quotaio.c:52-66, :323-333; e2fsprogs:lib/ext2fs/ext2_fs.h:68-69 |
| G9 | existing regular file `aquota.user` / `aquota.group` / `aquota.project` in the root directory (name from `quota_get_qf_name(type, QFMT_VFS_V1)`) | its **limits** are read (`QREAD_LIMITS`) and merged into the new file; usage is recomputed; the file itself is not removed or touched | e2fsprogs:misc/tune2fs.c:1836-1848; e2fsprogs:lib/support/mkquota.c:72-89, :581-619; e2fsprogs:lib/support/quotaio.c:71-79 |
| G10 | `quota_file_open` of that file: wrong endianness, version not 0 or 1, bad size, `dqi_free_blk`/`dqi_free_entry >= dqi_blocks` | `EIO`, tune2fs prints `while updating quota limits (%d)`, **exit 1**, nothing created | e2fsprogs:lib/support/quotaio_v2.c:212-233, :238-293; e2fsprogs:lib/support/quotaio.c:248-259 |
| G11 | `ext2fs_read_bitmaps` fails | error, exit 1 | e2fsprogs:lib/support/mkquota.c:185-189; e2fsprogs:lib/support/quotaio.c:203 |
| G12 | volume too full for the quota blocks | `ext2fs_new_block` fails -> `quota_file_close` error path calls `quota_inode_truncate`, tune2fs exit 1 | e2fsprogs:lib/support/mkquota.c:207-215 |

**Defaults.**

| Value | Default | Pointer |
|---|---|---|
| quota types when only `-O quota` | usr and grp (not prj) | e2fsprogs:misc/tune2fs.c:1556-1562 |
| file format | `QFMT_VFS_V1` -> quota tree **version 1** (`V2_VERSION_R1`), 72-byte entries; v0 is read but never written | e2fsprogs:lib/support/mkquota.c:172; e2fsprogs:lib/support/quotaio_v2.c:304-312 |
| `dqi_bgrace`, `dqi_igrace` | `MAX_DQ_TIME` = `MAX_IQ_TIME` = 604800 | e2fsprogs:lib/support/quotaio.h:95-96; e2fsprogs:lib/support/quotaio_v2.c:315-316 |
| `dqi_flags` | 0; every value is masked with `V2_DQF_MASK` (0) | e2fsprogs:lib/support/quotaio_v2.c:317; e2fsprogs:lib/support/quotaio_v2.h:25 |
| inode mapping | extents if the `extent` feature is set **at this moment**, else block map | e2fsprogs:lib/support/quotaio.c:298-299 |
| block size, inode size | those of the existing volume (tune2fs never reads `mke2fs.conf`) | traced: no profile call in e2fsprogs:misc/tune2fs.c |
| volume timestamps in the quota inode | `now = fs->now ? fs->now : time(0)` | e2fsprogs:lib/support/quotaio.c:291 |

**Writes.** Inode 3 and/or 4 (and the project inode), their data blocks, block bitmap + group descriptor counts, `s_usr_quota_inum` (0x240) /
`s_grp_quota_inum` (0x244) / `s_prj_quota_inum` (0x26C) via `quota_set_sb_inum`, the feature words (`quota`, plus `project` for prj), free counts, backup superblocks.
Layouts: sections 6 and 10. Offsets of the three superblock fields: `assumed` (e2fsprogs:lib/ext2fs/ext2_fs.h not re-read for offsets; the field names are
`s_usr_quota_inum`, `s_grp_quota_inum`, `s_prj_quota_inum` as used at e2fsprogs:lib/support/quotaio.h:250-265).

**Parameter rules.**
- `-O quota` + `-Q <list>`: only the listed types; `usrquota`/`grpquota`/`prjquota` accepted by prefix (section 5).
- `-O quota,project` in one `-O`: both `FEATURE_ON` branches run, quota first (:1548) then project (:1567); the project branch **overrides** the default `QOPT_DISABLE` for prj with `QOPT_ENABLE` (:1575). Result: usr + grp + prj.
- `-O quota,^project`: the project branch is a `FEATURE_OFF` (only if project was set before): sets prj `QOPT_DISABLE`.
- Volume has `project` but not `quota`, command `-O quota` (EXT4-QUOTA-007): usr and grp are created, prj is `QOPT_DISABLE` (G3); `handle_quota_options` then reaches the prj disable branch and **clears the `project` feature** (:1866-1877) although `s_prj_quota_inum` was 0 (`quota_remove_inode` returns 0 at :120-121 before touching anything). The result has `quota` and **no** `project`. Detail in section 4.
- `-O quota` + `-O orphan_file` in one command (EXT4-QUOTA-018): orphan file is created first (:3525-3542), quota second (:3544); the orphan inode is then excluded from usage (section 7).
- tune2fs `-O quota` needs no `-I`/extent/journal; it does **not** require any other feature. `extent` absent => block-mapped quota files (EXT4-QUOTA-009 path).

### 2a. Interrupted creation (EXT4-QUOTA-688, crash recipe; all `unobserved` at run time, order `traced`)

Sequence for one type, usr (inode 3), extents feature on:
1. `ext2fs_read_inode(3)`; if `EXT2_I_SIZE != 0` -> `quota_inode_truncate` first. e2fsprogs:lib/support/quotaio.c:277-287.
2. `ext2fs_write_new_inode(3)` with `i_mode 0100600`, `i_links_count 1`, `i_flags = IMMUTABLE_FL | EXTENTS_FL`, `i_size 0`, `i_blocks 0`: first write to disk. :289-301 (the call record 688 cites is the `quota_inode_init_new` call at e2fsprogs:lib/support/quotaio.c:339).
3. `ext2fs_file_open`; `v2_new_io` writes the header (8 bytes at offset 0) and info (24 bytes at 8): first data block allocated here (bitmap in memory only). e2fsprogs:lib/support/quotaio_v2.c:310-327.
4. tree inserts (`do_insert_tree`), each `get_free_dqblk` writes 1 KiB of zeros "to assure allocation": more blocks allocated and the inode rewritten by `ext2fs_bmap2`. e2fsprogs:lib/support/quotaio_tree.c:89-117.
5. `quota_file_close`: (no `end_io`, only `ext2fs_file_close`, which flushes the buffer). e2fsprogs:lib/support/quotaio.c:384-399.
6. `quota_set_sb_inum(3)`, `ext2fs_mark_bb_dirty`, **SUPER_ONLY cleared**. e2fsprogs:lib/support/mkquota.c:218-221.
7. after all types: `ext2fs_write_bitmaps` (:224). Group descriptors and superblock only at close.
8. back in tune2fs: feature bit set (:1857-1860), `ext2fs_mark_super_dirty` (:1893-1894).
Consequence for a kill: the superblock on disk is still the old one (feature off, inum fields 0) through step 8; the **block bitmap on disk is also still old until step 7**,
while inode 3 already maps data blocks (steps 2-4). A kill after step 2 gives inode 3 with i_size 0; after step 3 with i_size 32 (the info block ends at byte 32: 8+24) and `dqi_blocks` 2 in memory only;
the record's "header and info written, i_size 32, dqi_blocks 2" stage is the state after step 3 once the file is flushed (the buffer is flushed on `file_close`, so a kill before `file_close`
leaves i_size at what `ext2fs_file_set_size2` wrote: it is written by `ext2fs_file_write` at each call, e2fsprogs:lib/ext2fs/fileio.c:528-535). `dqi_blocks` on disk at that stage: the info
struct is written once at step 3 (value 2) and rewritten at `quota_file_close` only if `IOFL_INFODIRTY` (:386-391), so a kill in the tree phase leaves `dqi_blocks` 2 on disk while i_size already covers more blocks. Mark `unobserved`.
An in-process kill needs a debugger or fault injection; a tune2fs run cannot be stopped at a chosen line by a builder script (`unobserved`: the builder has no hook).

## 3. `-O ^quota` (EXT4-QUOTA-690) and `-Q ^usr|^grp|^prj`

**Path.** `update_feature_set` -> `FEATURE_OFF(quota)` branch -> `handle_quota_options` -> per type `quota_remove_inode` -> `quota_inode_truncate` -> `ext2fs_punch`.
Pointers: e2fsprogs:misc/tune2fs.c:1584-1597; :1866-1877; e2fsprogs:lib/support/mkquota.c:108-147; e2fsprogs:lib/support/quotaio.c:108-135.

**Guards.**

| # | Condition | Effect | Pointer |
|---|---|---|---|
| D1 | `^quota` with `-Q` also given | warning `'^quota' option overrides '-Q'`; `-Q` values are overwritten with DISABLE | e2fsprogs:misc/tune2fs.c:1590-1596 |
| D2 | `^quota` sets **all three** types DISABLE, including prj | the **`project` feature is cleared too** (:1874-1877 runs for prj even when `s_prj_quota_inum` was 0) | e2fsprogs:misc/tune2fs.c:1595-1596, :1866-1877 |
| D3 | `s_*_quota_inum == 0` for the type | `quota_remove_inode` returns 0 after `ext2fs_read_bitmaps`; nothing written | e2fsprogs:lib/support/mkquota.c:113-121 |
| D4 | mounted/busy | refusal (common guard) | e2fsprogs:misc/tune2fs.c:3544-3550 |
| D5 | quota bit is cleared in `sb` by `e2p_edit_feature2` itself (no re-set) | feature off even if a later step fails | e2fsprogs:misc/tune2fs.c:1177 |
| D6 | after the loop, `!qtype_bits` and every `s_*_quota_inum == 0` | `ext2fs_clear_feature_quota` (already clear for `-O ^quota`; **this is what clears the bit for `-Q ^usr ^grp` ...**) | e2fsprogs:misc/tune2fs.c:1882-1892 |

**Writes (per type, in order USR, GRP, PRJ).**
1. `quota_inode_truncate(ino)`: for ino == 3, 4 or `s_prj_quota_inum` (compared with `quota_type2inum`): sets dtime in memory, `ext2fs_punch` frees all blocks
   (`ext2fs_block_alloc_stats2` each: bitmap in memory, group free counts, `s_free_blocks_count`), SUPER_ONLY cleared, `memset(inode, 0, 128)` then **`ext2fs_write_inode`
   writes the inode as all-zero for the first 128 bytes** (inode 3/4 are not freed in the inode bitmap: reserved). e2fsprogs:lib/support/quotaio.c:117-134.
   If the inode has no valid blocks (`i_size 0` / fast form) it returns before the punch with only dtime set in memory (:122-124).
2. project inode (`qf_ino >= EXT2_FIRST_INODE`): re-read, `memset(0)`, `ext2fs_write_inode`, `ext2fs_inode_alloc_stats2(-1)` (inode bitmap bit cleared, group free inodes +1). mkquota.c:125-135.
   Note: `ext2fs_write_inode` writes only 128 bytes (`struct ext2_inode`) of a 256-byte inode: the **extra part (offset 128..255) of the freed project inode keeps its old bytes**, including `i_extra_isize` and the old checksum_hi. `traced` (`struct ext2_inode` at :110/:126; `ext2fs_write_inode` = `ext2fs_write_inode2(..., sizeof(struct ext2_inode), 0)` e2fsprogs:lib/ext2fs/inode.c:1030-1031); effect on the inode checksum: `assumed` (csum.c not read).
3. `quota_set_sb_inum(fs, 0, type)` (memory), `ext2fs_mark_super_dirty`, **`fs->flags &= ~EXT2_FLAG_SUPER_ONLY`**, `ext2fs_write_bitmaps` (bitmaps hit the disk here). mkquota.c:137-145.
4. after the loop: project bit cleared for prj (:1875); quota bit cleared when no type remains (:1888).
5. close: group descriptors, backups, primary superblock (section 1).
Crash recipe EXT4-QUOTA-690 (kill after `quotaio.c:133` and before the close): at that point on disk the zeroed inode 3 (or 4) and the **old** bitmaps (the freed blocks still marked used), old group descriptors,
old superblock (`s_usr_quota_inum` 3, quota bit on). If the kill is after `mkquota.c:141` (bitmaps written) the bitmaps are new and descriptors/superblock old. Both `unobserved`; no builder hook.
Project variant: ordinary inode zeroed in its first 128 bytes, and **freed in the inode bitmap only in memory until `ext2fs_write_bitmaps`** (:133-134 vs :141).

**Parameter rules.** `^quota` removes all; `-Q ^usr` removes only user quota (quota bit stays while any other inum is nonzero, :1882-1892); `^prj`/`-O ^project` removes the project file and clears the `project` bit while keeping `quota` if usr/grp remain.

## 4. `-O project`, `-O ^project`, and `-O quota,project` (EXT4-QUOTA-004, 005, 007, 015, 017, 019)

**Path.** `update_feature_set` -> `FEATURE_ON(project)` -> `Q_flag=1`, prj ENABLE -> `handle_quota_options` -> prj file created -> project and quota bits set.

**Guards.**

| # | Condition | Effect | Pointer |
|---|---|---|---|
| P1 | `s_inode_size == 128` | `Cannot enable project feature; inode size too small.`, **return 1** (nothing written; the project bit set by `e2p_edit_feature2` is not flushed because tune2fs exits) | e2fsprogs:misc/tune2fs.c:1567-1573 |
| P2 | project bit already set | no-op | e2fsprogs:misc/tune2fs.c:1567 |
| P3 | `-O project` on a volume **without** the quota bit | allowed: only prj enabled; `quota` bit is set after the prj file is written (:1857-1860). Result: `quota` + `project`, `s_usr_quota_inum` 0, `s_grp_quota_inum` 0, `s_prj_quota_inum` = new inode | e2fsprogs:misc/tune2fs.c:1567-1576, :1856-1865 |
| P4 | project inode number | `ext2fs_new_inode(fs, EXT2_ROOT_INO, ...)`: lowest free inode **>= `EXT2_FIRST_INODE`** in group 0 first, wrapping to later groups. Never a number in 11..first_ino-1; tune2fs cannot make the second variant of EXT4-QUOTA-004 | e2fsprogs:lib/ext2fs/alloc.c:104-141; e2fsprogs:lib/support/quotaio.c:324-330 |
| P5 | bitmap `check_inode_uninit` on the chosen group | clears INODE_UNINIT and BLOCK_UNINIT of that group's descriptor | e2fsprogs:lib/ext2fs/alloc.c:60-80, :117 |
| P6 | the project inode is excluded from usage computation when `s_prj_quota_inum` is set | on a later `-O quota` run it is not counted; at first creation `s_prj_quota_inum` is 0 so the check compares with 0 and the new inode (allocated **after** `quota_compute_usage`) is not yet in the scan | e2fsprogs:lib/support/mkquota.c:510-513; e2fsprogs:misc/tune2fs.c:1831 vs :1849 |
| P7 | `-O ^project` | prj DISABLE, `Q_flag=1`; `handle_quota_options` removes the prj file and clears `project` (:1874-1876), clears `quota` only if usr and grp inums are also 0 | e2fsprogs:misc/tune2fs.c:1578-1582, :1866-1892 |
| P8 | `-O quota` on a volume with `project` and **without** quota (EXT4-QUOTA-007 base) | project bit **cleared** (section 2 parameter rules); `s_prj_quota_inum` stays 0 | e2fsprogs:misc/tune2fs.c:1556-1562, :1866-1877 |

**Defaults.** prj entries use `i_projid` at inode offset 0x9C when `i_extra_isize >= 32` (`ext2fs_inode_includes(128 + i_extra_isize, i_projid)`), else id **0**.
e2fsprogs:lib/support/mkquota.c:260-280 get_qid; e2fsprogs:lib/ext2fs/ext2_fs.h:503 (`i_projid` at `/*9c*/`), :515-517 ext2fs_inode_includes. `struct ext2_inode_large` is 160 bytes (0xA0): e2fsprogs:lib/ext2fs/ext2_fs.h:452-504.
`project_quota_valid` is `s_inode_size > 128`. e2fsprogs:lib/support/mkquota.c:255-258.

**Writes.** project quota file: magic `0xd9c03f14` (`INITQMAGICS[PRJQUOTA]`), version 1. e2fsprogs:lib/support/quotaio.h:73-77. Inode flags as section 6. Feature words: `quota` (ro_compat 0x100) and `project` (ro_compat 0x2000) `assumed` (values not re-read).

**Parameter rules.**
- mke2fs side (not tune2fs, noted because the inputs depend on it): `mke2fs -O project` with no `quota` makes the `project` bit and **no quota inodes** (`create_quota_inodes` only if the quota bit is set); `quotatype_bits` defaults to usr|grp and project adds the prj bit. `-I 128` with project: mke2fs refuses. e2fsprogs:misc/mke2fs.c:110, :2721-2732, :3720-3721.
- EXT4-QUOTA-019 (inodes with `i_extra_isize < 32` beside inodes with a project id): tune2fs makes the first kind only by `-I` growing the inode size (section 8: all existing inodes get `i_extra_isize` 0); then `-O project` / `-O quota,project` can be enabled because `s_inode_size` is now 256. Inodes created after that by a writer that sets `i_extra_isize = 32` carry a project id. The charge for the old inodes goes to project id 0 (get_qid above).
- EXT4-QUOTA-015/017 (`older:tune2fs v1.46.3` vs `v1.46.4`): **not traceable** (no older source tree); in v1.47.4 `-O quota,project` creates all three files in one run (above). `unobserved`.

## 5. `-Q` quota options (EXT4-QUOTA-002 group variant, 016, 031 variants)

**Path.** `parse_tune2fs_options` case `'Q'` -> `Q_flag = 1`, `parse_quota_opts(optarg, option_handle_function)` -> `quota_enable[type]` -> `handle_quota_options` (section 2).
Pointers: e2fsprogs:misc/tune2fs.c:2149-2155; e2fsprogs:lib/support/mkquota.c:680-707 parse_quota_opts; e2fsprogs:misc/tune2fs.c:1898-1923 option_handle_function.

**Guards.**

| # | Condition | Effect | Pointer |
|---|---|---|---|
| Q1 | token matches by **prefix**: `usr*` / `grp*` / `prj*` enable; `^usr*` / `^grp*` / `^prj*` disable (so `usrquota`, `grpquota`, `prjquota` and also `usrfoo` pass) | otherwise `Bad quota options specified.`, **`exit(1)` before the filesystem is opened** | e2fsprogs:misc/tune2fs.c:1898-1923, :2151-2153 |
| Q2 | `-Q` only, quota bit absent | allowed: quota bit set after the first file is written; project bit set if prj | e2fsprogs:misc/tune2fs.c:1856-1865 |
| Q3 | type already enabled (inum nonzero) | skipped (G6); types **not named** are left as they are, not disabled | e2fsprogs:misc/tune2fs.c:1803-1812 |
| Q4 | `-Q prjquota` with 128-byte inodes | refused (G5) | e2fsprogs:misc/tune2fs.c:1795-1800 |
| Q5 | mounted/busy | refused | e2fsprogs:misc/tune2fs.c:3544-3550 |
| Q6 | `-Q` and no `-O` | fine: `Q_flag` alone drives the step | e2fsprogs:misc/tune2fs.c:3544 |

**Parameter rules / results.**
- `tune2fs -O quota -Q grpquota` on a volume without quota: only the group file (inode 4); `s_usr_quota_inum` 0, `s_grp_quota_inum` 4. (EXT4-QUOTA-002 group variant.) The record's text "tune2fs -O quota -Q grpquota" matches the code; `-Q grpquota` alone gives the same result.
- `tune2fs -O quota -Q usrquota`: only inode 3.
- `-Q` types are applied in the fixed order usr, grp, prj, whatever the order on the command line.
- The `-E`/`quotatype=` option is **mke2fs only**; tune2fs `-E` has no `quotatype` (parse_extended_opts tokens at e2fsprogs:misc/tune2fs.c:2292-2437 do not include it; `traced` for the tokens shown up to 2437, the remainder of the list `assumed` not to add it).

## 6. The quota file writer (what `quota_write_inode` leaves)

Shared by sections 2, 4, 5. All `traced` unless marked.

**Inode (3, 4, or the project inode)** from `quota_inode_init_new` + `ext2fs_write_new_inode`:

| Field | Value | Pointer |
|---|---|---|
| i_mode | `0100600` (`LINUX_S_IFREG \| 0600`) | e2fsprogs:lib/support/quotaio.c:296 |
| i_uid, i_gid (+ high) | 0 (inode zeroed first) | e2fsprogs:lib/support/quotaio.c:289 |
| i_links_count | 1 | :295 |
| i_flags | `EXT2_IMMUTABLE_FL` (0x10) plus `EXT4_EXTENTS_FL` (0x80000) **iff** the `extent` feature is set | :297-299 |
| i_atime, i_ctime, i_mtime | `time(0)` (or `fs->now`) | :291-294 |
| i_dtime, i_generation, i_file_acl | 0 | :289 |
| i_size | `dqi_blocks * 1024` after the writes (largest byte written = end of the highest tree block); set by `ext2fs_file_write` | e2fsprogs:lib/ext2fs/fileio.c:528-535 |
| i_blocks | 512-byte units of **all** blocks allocated: data blocks (+ extent-tree blocks, none for <= 4 extents) | e2fsprogs:lib/ext2fs/bmap.c:477-479 |
| i_extra_isize (inode size > 128) | `sizeof(struct ext2_inode_large) - 128` = **32** | e2fsprogs:lib/ext2fs/inode.c:1066-1067; e2fsprogs:lib/ext2fs/ext2_fs.h:452-504 |
| i_crtime | `time` (the fs time) when 0 | e2fsprogs:lib/ext2fs/inode.c:1068-1069 |
| bytes 128+4 .. of the large part not named above | 0 (`memset(buf,0,size)`) | e2fsprogs:lib/ext2fs/inode.c:1062 |
| inode checksum | `ext2fs_write_inode_full` computes it when `metadata_csum` | `assumed` (csum.c not read) |
| i_block with EXTENTS_FL | extent header written by `ext2fs_extent_open2` when i_block is all zero: magic 0xF30A, entries 0, `eh_max` 4 (60-12)/12, depth 0 | e2fsprogs:lib/ext2fs/extent.c:250-263 |

**File contents (quota tree, version 1).** Tree blocks are 1024 bytes (`QT_BLKSIZE`) whatever the filesystem block size. e2fsprogs:lib/support/quotaio_tree.h:12-16.

| Item | Offset in file | Content | Pointer |
|---|---|---|---|
| header magic | 0 (u32 LE) | `0xd9c01f11` usr / `0xd9c01927` grp / `0xd9c03f14` prj | e2fsprogs:lib/support/quotaio_v2.c:308; e2fsprogs:lib/support/quotaio.h:73-77 |
| header version | 4 (u32) | 1 | e2fsprogs:lib/support/quotaio_v2.c:309 |
| `dqi_bgrace` | 8 | 604800 | :315 |
| `dqi_igrace` | 12 | 604800 | :316 |
| `dqi_flags` | 16 | 0 | :317 |
| `dqi_blocks` | 20 | starts 2 (`QT_TREEOFF+1`), grows by `get_free_dqblk`; rewritten at close only if info dirty (it is, after any insert) | :318; e2fsprogs:lib/support/quotaio_tree.c:112-114; e2fsprogs:lib/support/quotaio.c:386-391 |
| `dqi_free_blk` | 24 | 0 | :319 |
| `dqi_free_entry` | 28 | number of the first data block with free entries (5 for one entry) | e2fsprogs:lib/support/quotaio_tree.c:222 |
| block 1 (root, depth 0) | 1024 | 256 x u32 refs, index `id >> 24` | e2fsprogs:lib/support/quotaio_tree.c:51-54 get_index |
| blocks 2, 3 (depths 1, 2) | 2048, 3072 | refs by `(id >> 16) & 0xff`, `(id >> 8) & 0xff` | same |
| block 4 (depth 3, leaf index) | 4096 | refs by `id & 0xff` to data blocks | same |
| data block 5 | 5120 | 16-byte header (`next_free` u32, `prev_free` u32, `entries` u16, pad u16 + u32), then entries of 72 bytes: 14 per block, slack 0 | e2fsprogs:lib/support/quotaio_tree.h:22-30; quotaio_tree.c:45-49 |

One-entry file (id 0): `dqi_blocks` 6, i_size 6144, blocks 1..4 each with one non-zero ref (root[0]=2, b2[0]=3, b3[0]=4, b4[0]=5), data block 5 with `dqdh_entries` 1 and
entry 0 at byte 5136. Ids are inserted in ascending order (dict compare `dict_uint_cmp`), each into the **first unused 72-byte slot** of `dqi_free_entry`'s block; when a block becomes full
(`entries+1 >= 14`) it leaves the free list and the next insert takes a new block (`get_free_dqblk` -> next number). e2fsprogs:lib/support/quotaio_tree.c:194-249, :252-302; e2fsprogs:lib/support/mkquota.c:149-163, :239-253.

**Entry (v1, 72 bytes)** `v2r1_mem2diskdqblk`: id@0 (u32), pad@4 (0), ihardlimit@8, isoftlimit@16, curinodes@24, bhardlimit@32, bsoftlimit@40, curspace@48 (bytes), btime@56, itime@64 (all u64). e2fsprogs:lib/support/quotaio_v2.h:54-67; e2fsprogs:lib/support/quotaio_v2.c:133-149.
- An entry is **not written** when curspace, curinodes and all four limits are 0 (`qtree_delete_dquot` with `dqb_off` 0 is a no-op). e2fsprogs:lib/support/quotaio_v2.c:361-371; quotaio_tree.c:435-442.
- If the bytes would be all zero the writer sets `dqb_itime` = 1 (cannot happen with a non-zero count). :147-148.
- `update_grace_times` (called for every entry at write): `btime = now + dqi_bgrace` if `bsoftlimit != 0` and `toqb(curspace) > bsoftlimit` and btime was 0, else 0; same for inodes (`itime`). `now = time(0)`. So timers are non-zero only when limits were carried over from an `aquota.*` file (G9) with usage above the soft limit. e2fsprogs:lib/support/quotaio.c:84-106.

**Block allocation (data blocks), `traced`, physical numbers `unobserved`.**
- Each distinct file block is allocated at its **first write**, not at flush: `ext2fs_file_write` calls `ext2fs_bmap2(BMAP_ALLOC)` when `physblock` is 0. e2fsprogs:lib/ext2fs/fileio.c:469-496.
- Goal: extent path: previous logical block's physical (`extent_bmap(block-1)`); if the previous block is not mapped the goal is 0 and `ext2fs_new_block3` then takes the first free block from `s_first_data_block`. Block-map path (blocks 0..11 direct): `i_block[block-1]`, or `ext2fs_find_inode_goal` for block 0 (group-first-block, flex-aligned) when the inode has no block yet. e2fsprogs:lib/ext2fs/bmap.c:244-262, :363-387; e2fsprogs:lib/ext2fs/alloc.c:147-202, :347-388.
- Tree blocks are first touched in this order: 0 (header), 2, 3, 4, 5 (each by `get_free_dqblk` writing zeros) and **block 1 last** (the root is rewritten after the recursion; the earlier read of block 1 allocates nothing). e2fsprogs:lib/support/quotaio_tree.c:252-302.
- Consequence by filesystem block size (`bs`), file with 6 tree blocks (one id):

| bs | file blocks | allocation order (logical) | i_size | i_blocks | mapping |
|---|---|---|---|---|---|
| 1024 | 6 | 0, 2, 3, 4, 5, 1 | 6144 | 12 | extents: 3 extents [0,1) [1,2) [2,6), with the middle one **physically after** the others (p, p+5, p+1..p+4), if all those blocks are free; block map: `i_block[0..5]` = p, p+5, p+1, p+2, p+3, p+4 |
| 2048 | 3 | 0, 1, 2 | 6144 | 12 | one contiguous extent if free blocks are contiguous |
| 4096 | 2 | 0, 1 | 6144 | 16 | one extent of 2 blocks |
| 8192 .. 65536 | 1 | 0 | 6144 | bs/512 | one extent of 1 block (64 tree blocks per fs block at 65536) |
Table is code-derived assuming contiguous free space from the first free block; `unobserved` in detail (the chosen blocks depend on the volume).

**Bitmaps and counts.** `ext2fs_block_alloc_stats2` per block (bitmap bit, group `free_blocks`, clear BLOCK_UNINIT, descriptor checksum, `s_free_blocks_count`); `ext2fs_inode_alloc_stats2` for the project inode only (inodes 3 and 4 are already marked used). e2fsprogs:lib/ext2fs/alloc_stats.c:18-54, :61-87.
Writes on disk: bitmaps at `ext2fs_write_bitmaps` (mkquota.c:224), descriptors and superblocks at close.

## 7. Usage computation `quota_compute_usage` (feeds every `-O quota`, `-Q` enable; EXT4-QUOTA-016, 018, 019, 7062)

**Path.** `quota_init_context(qtype_bits)` builds a dict per enabled type (`qtype_bits` nonzero: only those; zero: those with an inum) -> `quota_compute_usage` scans all inodes. e2fsprogs:lib/support/mkquota.c:294-332, :472-524; called at e2fsprogs:misc/tune2fs.c:1830-1831.

**Rules (every inode scanned by `ext2fs_get_next_inode_full`):**

| Rule | Condition | Pointer |
|---|---|---|
| counted | `i_links_count != 0` **and** (`ino == 2` **or** (`ino >= s_first_ino` **and** `ino != quota_type2inum(PRJQUOTA)` **and** `ino != s_orphan_file_inum`)) | e2fsprogs:lib/support/mkquota.c:508-513 |
| not counted | inodes 1, 3..10 (bad blocks, quota, resize, journal) and every inode below `s_first_ino` other than root; the orphan file; the project quota inode when `s_prj_quota_inum` is set | same |
| not counted | inodes with `i_links_count == 0` (deleted) | :508-509 |
| space charged | `ext2fs_get_stat_i_blocks(...) << 9` = `i_blocks` (plus `l_i_blocks_hi` with `huge_file`; times fs-blocks/512 if `HUGE_FILE_FL`) x 512: data, extent-tree, indirect and xattr-block blocks; **inline data and fast symlinks have i_blocks 0** | e2fsprogs:lib/ext2fs/blknum.c:91-102; mkquota.c:514 |
| inode charged | +1 per counted inode | :517 |
| owner | usr: `i_uid \| l_i_uid_high << 16`; grp same; prj: `i_projid` if `i_extra_isize >= 32` else 0 | e2fsprogs:lib/ext2fs/ext2_fs.h:540-542; mkquota.c:260-280 |
| prj skipped entirely | `s_inode_size == 128` | mkquota.c:404, :433, :461 |
| EA inodes | counted **on their own owner ids** like any inode (they have links); the inode that references them is charged only its own `i_blocks` + 1 | no special case in :508-517 (EXT4-QUOTA-7062) |
| ids above 65535 | combined with the `*_high` halves | ext2_fs.h:540-541 |
| the quota files themselves | inodes 3, 4 not counted; the project inode is not in the scan (allocated after); **their blocks are charged to nobody** | mkquota.c:511-513; tune2fs.c:1831 vs :1849 |

The journal, resize inode and root's lost+found: journal (8) and resize (7) are < first_ino: not counted. `lost+found` (11) and root (2) are, owned by uid/gid 0 (as created).
Dict entries are created lazily per id (`get_dq`); ids with no owning inode never exist. e2fsprogs:lib/support/mkquota.c:365-383.
When a file in the root directory (G9) has limits for an id with no inode, a limits-only entry is created and written. e2fsprogs:lib/support/mkquota.c:534-567.

## 8. `-I new_size` (inode size change; EXT4-QUOTA-019 base)

**Path.** `-I` parse -> `check_fsck_needed` + undo setup at open -> (after `-O`/`-Q`) `resize_inode` -> `get_move_bitmaps`, `move_block`, `inode_scan_and_fix`, `group_desc_scan_and_fix`, `expand_inode_table` -> `rewrite_metadata_checksums`.
Pointers: e2fsprogs:misc/tune2fs.c:2202-2220, :3279-3312, :3697-3741, :2877-2959, :2497-2544, :2572-2641, :2682-2751, :2758-2781, :2783-2857, :969-995.

**Guards (in order).**

| # | Condition | Effect | Pointer |
|---|---|---|---|
| I1 | not a power of two | `Inode size must be a power of two`, usage exit | e2fsprogs:misc/tune2fs.c:2210-2216 |
| I2 | `new == current` | `The inode size is already %lu`, rc 1 | :3285-3290 |
| I3 | `new < current` | `Shrinking inode size is not supported`, rc 1 | :3291-3296 |
| I4 | `new > blocksize` | `Invalid inode size`, rc 1 | :3297-3302 |
| I5 | `check_fsck_needed`: `!(s_state & VALID_FS)` or `s_state & ERROR_FS` or `s_lastcheck < s_mtime` | prints "please run e2fsck -f", rc 1 | :468-480, :3303-3306 |
| I6 | interactive tty or `TUNE2FS_FORCE_PROMPT` | 5-second `proceed_question`; non-tty: no prompt | :483-488 |
| I7 | undo file: `-I` forces `undo_file`; default dir `$E2FSPROGS_UNDO_DIR` or `/var/lib/e2fsprogs`; if the dir is `none`, empty, or not writable -> **silently no undo file**, continue. Otherwise an `e2undo` file `tune2fs-<basename>.e2undo` is (re)created and the io manager is swapped and the fs reopened | :3311-3326, :2961-3034 |
| I8 | mounted/busy | refused | :3698-3704 |
| I9 | **`flex_bg` feature set** | `Changing the inode size not supported for filesystems with the flex_bg feature enabled.`, rc 1. **`mke2fs -t ext4` has `flex_bg` in its profile**, so `-I` needs a volume made with `-O ^flex_bg` | e2fsprogs:misc/tune2fs.c:3705-3712; e2fsprogs:misc/mke2fs.conf.in:13-14 |
| I10 | not enough free blocks to move the data that sits after each inode table, a bad block there, or no free block in the **same group** for a bitmap that must move | `Not enough space to increase inode size`, ENOSPC; `Failed to relocate blocks` | e2fsprogs:misc/tune2fs.c:2497-2544, :2606-2614 |

**Writes.** In place: the inode table of each group is rewritten with `new_size` records per inode: `memcpy` of the old 128 (or old size) bytes then **zero fill of the new bytes**
(so `i_extra_isize` = 0 for **every** pre-existing inode, in use or not). `s_inode_size` = new; `inode_blocks_per_group` = ceil(ipg x new / bs); blocks after the table
are copied elsewhere (new block = first free from the previous new block) and every referencing inode/EA-block/bitmap pointer is patched. e2fsprogs:misc/tune2fs.c:2798-2847, :2586-2636, :2682-2781.
State: `s_state &= ~VALID_FS` during, restored to VALID after `expand_inode_table`; `ext2fs_calculate_summary_stats(fs, 1)`; `ext2fs_update_dynamic_rev`. :2883, :2906, :2938-2943.
`rewrite_checksums = REWRITE_ALL` after success: `rewrite_metadata_checksums` re-inits the csum seed, recomputes all descriptor checksums, **rewrites every inode** with `ext2fs_write_inode_full(... new size)` (in-use inodes as they are; inodes not in the bitmap are zeroed), fixes extent block and directory block checksums, sets `s_checksum_type`, clears SUPER_ONLY. e2fsprogs:misc/tune2fs.c:3723-3741, :969-995, :831-879.
It does not set `i_extra_isize`, `s_min_extra_isize` or `s_want_extra_isize` (no assignment in resize_inode or the rewrite). `traced` by absence over :2877-2959 and :831-879.
Effect on the inode checksum width of inodes with `i_extra_isize` 0: `assumed` (the `EXT4_INODE_CSUM_HI_EXTRA_END` rule in csum.c was not read).

**Parameter rules.** `-I` and quota in one command: quota steps run first (:3544) at the **old** inode size; `-O project` with `-I 256` in the same command would hit P1 first. Put them in two commands (`-I 256`, then `-O quota,project`).
`-I` with `-O ^flex_bg` in one command: the feature step runs first (:3499-3503) but `flex_bg` clear itself is refused by group layout logic? `unobserved` (not followed: `FEATURE_OFF flex_bg` branch at e2fsprogs:misc/tune2fs.c:1300-1500 region not read).

## 9. Other features the inputs name

### 9a. `-O orphan_file` / `-O quota,orphan_file` (EXT4-QUOTA-018)
- Set: requires `has_journal` (`orphan_file feature can be set only for filesystems with journal`, rc 1); sets `orphan_file_blocks = ext2fs_default_orphan_file_blocks(fs)` and the bit; the file is created later at :3525-3542 (`ext2fs_read_bitmaps` then `ext2fs_create_orphan_file`). e2fsprogs:misc/tune2fs.c:1258-1271, :3525-3542.
- Inode: `ext2fs_new_inode(fs, EXT2_ROOT_INO, ...)` = lowest free >= first_ino (so **12** on a fresh volume that has lost+found at 11 and nothing else; before the project quota inode when both are made in one command, because orphan creation runs first). Flags `EXTENTS_FL`, mode `0100600`, links 1. e2fsprogs:lib/ext2fs/orphan.c:122-206.
- Clear: refused while mounted; `orphan_present` set and no `-f -f` => refuse; frees file and inode. e2fsprogs:misc/tune2fs.c:1223-1256.
- Usage computation skips `s_orphan_file_inum` (section 7).
- `-E orphan_file_size=` is the size option of this tune2fs run (:2429-2437).

### 9b. `-O ea_inode` (EXT4-QUOTA-7062 base)
- Setting is allowed (in `ok_features`), clearing is not. The base for 7062 is a volume made by mke2fs (record `requires` `mkfs.ext4:-O ea_inode`, mount `user_xattr`) with EA-inode files written **by the kernel**; tune2fs then adds quota (section 2) and the usage rules in section 7 apply: EA inode counted on its own ids, referencing inode not charged for the value.
- `-O ea_inode` in the same command as `-O quota`: no interaction code between the two branches. `traced` by absence.

### 9c. `-O extent` (EXT4-QUOTA-008 / 009 interplay)
- Setting `extent` after the fact is allowed (`ok_features`), clearing is refused. Quota files created **after** that get `EXTENTS_FL`; quota files created before stay block-mapped (nothing converts them). e2fsprogs:misc/tune2fs.c:191; e2fsprogs:lib/support/quotaio.c:298-299.
- For EXT4-QUOTA-009 (quota file on a volume without `extent`) the route with tune2fs is `mke2fs -O ^extent` first (clearing `extent` by tune2fs is not allowed), then `tune2fs -O quota`: block-mapped quota inode, `i_flags` 0x10, `i_block[0..5]` as in section 6 (1 KiB blocks).

## 10. Base layouts (what tune2fs leaves)

No `base_layout` line exists in the inputs. Layouts below are the quota structures after `tune2fs -O quota` (and `-O quota,project`) for the volumes the build lines imply.
Position of an inode record: `inode_table_start(group) * bs + ((ino-1) mod ipg) * inode_size`; for inodes 3, 4 and the project inode (12) in group 0 on **inode size 256**:
inode 3 at `itable*bs + 512`, inode 4 at `itable*bs + 768`, inode 12 at `itable*bs + 2816`. The itable block, `s_first_ino`, `s_inodes_per_group` and `bs` come from mke2fs
(`unobserved`; mke2fs not traced here). Smallest size that allows the build: the quota blocks need up to 6 blocks (1 KiB) beyond the used blocks; the build lines of the inputs name no size, so
the layouts are given for **one id (id 0, as on a fresh volume), `bs` 1024 and 4096**.

| Structure | Location | Content / value | Mark |
|---|---|---|---|
| quota inode 3 (user) | inode table, group 0, record 3 | mode 0100600, links 1, flags 0x80010 (extents) / 0x10 (no extents), size 6144, extra_isize 32 | traced |
| quota inode 4 (group) | record 4 | same, magic of grp in the file | traced |
| project quota inode | lowest free inode >= `s_first_ino` (12 on a fresh volume without orphan file; 13 if the orphan file already holds 12) | same fields; magic `0xd9c03f14` | traced (rule) / unobserved (number) |
| `s_usr_quota_inum` | superblock | 3 when user quota present, else 0 | traced |
| `s_grp_quota_inum` | superblock | 4 when group quota present, else 0 | traced |
| `s_prj_quota_inum` | superblock | the project inode number, else 0 | traced |
| extent header in i_block (`bs` 1024) | inode offset 0x28 | magic 0xF30A, entries 3, max 4, depth 0; extents (lblk, len, pblk) = (0,1,p), (1,1,p+5), (2,4,p+1) | traced order, `unobserved` pblk |
| extent header (`bs` 4096) | same | entries 1: (0,2,p) | traced order, `unobserved` pblk |
| file block 0 | first free block (goal 0 -> first free from `s_first_data_block`) | tree blocks 0 (header, info), 1 (root), 2, 3 for bs 4096 | traced / unobserved |
| quota info | file offset 8 | bgrace 604800, igrace 604800, flags 0, blocks 6, free_blk 0, free_entry 5 | traced |
| data block (tree block 5) | file offset 5120 | header 16 bytes; entry 0 at 5136: id 0, curinodes = number of counted inodes owned by 0, curspace = sum of their i_blocks x 512 | traced |
| block bitmap | group of the blocks | bits of the quota blocks set (and project inode in inode bitmap) | traced |
| group descriptor | group 0 | `bg_free_blocks_count` reduced by the quota blocks; BLOCK_UNINIT cleared; checksum recomputed; project inode: `bg_free_inodes_count` -1, `bg_itable_unused` lowered, INODE_UNINIT cleared | traced |
| superblock | offset 1024 | feature words with `quota` (+`project`), quota inums, `s_free_blocks_count`, `s_free_inodes_count`, `s_wtime`, checksum | traced |
| backup superblocks / descriptors | every backup group | updated (MASTER_SB_ONLY cleared); state field without VALID_FS | traced |
| file length of the image | unchanged (tune2fs never grows the image except `resize` which it does not call) | | traced |

Expected sizes of `dqi_blocks` and `i_size` for **n** counted-owner ids: the tree has blocks 0..4 plus data blocks; 14 entries per data block; ids sharing a `(id>>24, id>>16, id>>8)` prefix share
tree blocks 2-4; each distinct prefix costs up to 3 more tree blocks. For the one-id volume: 6 blocks / 6144 bytes. Counted-owner ids on a fresh volume: id 0 only. Data blocks = ceil(n / 14) when the entries land in the same leaf-index block
(ids differing only in the low byte); otherwise each distinct prefix has its own data block. `traced` as to rules, `unobserved` as to counts.

**Bases that tune2fs leaves for the other build lines:**

| Build line | Base state after tune2fs | Mark |
|---|---|---|
| 001, 016, 020, 022, 024, 025, 027, 034 (`-O quota`) | usr + grp quota, quota bit on, project bit as before; each file as above with the ids present at that time (025: 15 ids -> 2 data blocks, 024: 14 -> 1 block, 0 slack) | traced |
| 002 group variant (`-O quota -Q grpquota`) | group file only (inode 4), `s_usr_quota_inum` 0 | traced |
| 004, 005, 017 (`-O quota,project` / `-O project`) | usr + grp + prj (005, 017); prj only (004 via `-O project`/`-Q prjquota`) | traced |
| 007 | usr + grp quota; **project feature off** | traced |
| 018 | quota + orphan file; the orphan inode (12) is not charged | traced |
| 019 | needs `-I` first (section 8): old inodes `i_extra_isize` 0 | traced |
| 7062 | usage counts the EA inode on its own ids | traced |

## 11. Records the code in the sources cannot settle

| Record | Reason |
|---|---|
| EXT4-QUOTA-010 (`older:tune2fs v1.42.4`) | needs the v1.42.4 tree. In v1.47.4 the same input (an `aquota.user` made by quotacheck in the root dir) is read by `quota_file_open` and its **limits** carried over (G9); both version 0 and 1 are accepted by `v2_check_file` (e2fsprogs:lib/support/quotaio_v2.c:229-231) and a v0 file is read with 32-bit limit fields (`v2r0_disk2memdqblk`, :47-66). The output is always version 1. |
| EXT4-QUOTA-660 (v1.42 to v1.42.4: quota inodes with resize and journal inode) | needs the old tree; not present here. |
| EXT4-QUOTA-015 (v1.46.3) | needs the old tree. |
| EXT4-QUOTA-031 | the record names `quota_update_inode`; **no function of that name exists in `lib/support/mkquota.c` v1.47.4** (whole file read). Limits reach the new file only through `quota_read_all_dquots(QREAD_LIMITS)` of an existing `aquota.<type>` file in the root directory (G9) at the moment quota is enabled. tune2fs refuses to run on a mounted volume (e2fsprogs:misc/tune2fs.c:3544-3550), so "setquota on a mounted volume, then unmount" is the kernel's writer, not tune2fs; and a second `tune2fs -O quota` on a volume with quota is a no-op (G1). Grace timers come from `update_grace_times` (section 6). Reported, not decided. |
| EXT4-QUOTA-688, 690 (crash recipes) | order of writes `traced` (sections 2a, 3); a stop at a chosen line is `unobserved` (no hook). |
| EXT4-QUOTA-020 non-default grace periods / non-zero `dqi_flags` | not producible by tune2fs: values are fixed (section 6); recipe belongs to the kernel writer. |
| EXT4-QUOTA-022 id classes above 255 and `0xffffffff` | tune2fs only writes ids that own a counted inode (section 7); high ids need files with those owners (`i_uid`/`i_gid` high halves) created before the run. |
| EXT4-QUOTA-027 states other than "usual" | need deletions in the tree (`qtree_delete_dquot`) which tune2fs's creation path never performs. |

## 12. Traps (what a build from the option's purpose would miss)

1. **`tune2fs -O quota` clears `project`** when project quota is disabled by default (usr+grp only): on a volume made with `-O project` and no quota, the command removes the project feature (section 4, P8). EXT4-QUOTA-007's result has no `project` bit. e2fsprogs:misc/tune2fs.c:1556-1562, :1866-1877.
2. **`-O ^quota` also clears `project`**, even when no project file exists. e2fsprogs:misc/tune2fs.c:1595-1596, :1874-1877.
3. `-O quota` on a volume that already has the quota bit is a **silent no-op** (no new types are added). `-Q prjquota` is the way to add prj. e2fsprogs:misc/tune2fs.c:1548.
4. `-O quota,project` needs `inode size > 128` or the whole command fails with nothing written (project bit is not flushed). The default `mke2fs.conf` inode size is 256, including for `small`/`floppy` size types; only `hurd` sets 128. e2fsprogs:misc/mke2fs.conf.in:6, :16-23, :41-45; e2fsprogs:misc/tune2fs.c:1569, :1795.
5. **Mounted or busy refuses the quota step**; a loop-attached image counts as mounted only if the kernel reports it so (`unobserved`). e2fsprogs:misc/tune2fs.c:3545.
6. tune2fs **replays a dirty journal before editing**, so a "dirty journal + quota added by tune2fs" image cannot exist (the journal is empty after the run). e2fsprogs:misc/tune2fs.c:3361-3375.
7. **`-I` is refused on any `flex_bg` volume**, i.e. on every default `mke2fs -t ext4` volume; it also needs a freshly checked volume (`VALID_FS`, no `ERROR_FS`, `s_lastcheck >= s_mtime`) and free blocks next to each inode table. e2fsprogs:misc/tune2fs.c:3305-3312, :3705-3712; e2fsprogs:misc/mke2fs.conf.in:13-14.
8. `-I` zero-fills the inode growth: **every** inode, including the quota, journal, resize and root inodes, gets `i_extra_isize` 0 afterwards, and none of `s_min_extra_isize`/`s_want_extra_isize` is changed. e2fsprogs:misc/tune2fs.c:2823-2831.
9. The quota file is **always version 1** with 72-byte entries and 14 entries per data block, whatever the old file had (a version 0 file with 21 entries of 48 bytes is only readable, never written by tune2fs). EXT4-QUOTA-024's second variant is not reachable from tune2fs. e2fsprogs:lib/support/quotaio_v2.c:309; e2fsprogs:lib/support/quotaio_tree.c:45-49.
10. The quota inode's own blocks are charged to nobody; the usage of id 0 on a fresh volume covers root, lost+found and every other counted inode. The journal (inode 8) is not counted. e2fsprogs:lib/support/mkquota.c:508-513.
11. The project inode number is the lowest free inode >= `s_first_ino`, not a fixed reserved number; the orphan file, if created first (same command or earlier), takes 12 and pushes it to 13. e2fsprogs:lib/ext2fs/alloc.c:104-141; e2fsprogs:lib/ext2fs/orphan.c:142.
12. A quota file's physical blocks are not contiguous with the logical order at 1024-byte blocks (tree block 1, the root, is allocated **last**): the mapping is 3 extents, not 1. e2fsprogs:lib/support/quotaio_tree.c:252-302; e2fsprogs:lib/ext2fs/fileio.c:469-496.
13. `-Q` tokens are matched by prefix and an unknown token exits before the image is opened; `-Q` never disables a type that is not named (`^usr` etc. is needed). e2fsprogs:misc/tune2fs.c:1898-1923, :2151-2153.
14. `quotatype=` exists only in mke2fs `-E`; tune2fs has no equivalent; `-O quota -Q usrquota` is the tune2fs form. e2fsprogs:misc/mke2fs.c:1141-1150.
15. Existing `aquota.user` / `aquota.group` / `aquota.project` files in the root of the volume change what tune2fs writes (limits carried over, timers started) and a **corrupt one aborts the command**. e2fsprogs:misc/tune2fs.c:1836-1848; e2fsprogs:lib/support/quotaio_v2.c:266-291.
16. The e2fsprogs version matters for several inputs (v1.42.4, v1.46.3); the trace is of v1.47.4 only.

Files needed that are not in the sources: e2fsprogs v1.42.4 `misc/tune2fs.c`, `lib/quota/mkquota.c` (EXT4-QUOTA-010, 660) and v1.46.3 `misc/tune2fs.c` (EXT4-QUOTA-015); `lib/ext2fs/csum.c` (inode checksum width after `-I`, not read); `lib/e2p/feature.c` (`e2p_edit_feature2`, not read: assumed to apply the whole `-O` list left to right in one pass).
