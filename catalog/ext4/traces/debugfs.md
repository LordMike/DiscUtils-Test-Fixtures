# Trace: debugfs as a field-edit build method (e2fsprogs v1.47.4)

Sources: `e2fsprogs` = `e2fsprogs/v1.47.4`, `linux` = `linux/v7.3`. Pointer form `path:line symbol`; paths are relative to the
source root. Marks: `traced` = followed in the code, `assumed` = not followed (reason given), `unobserved` = code does not settle it
(Phase 2 observes).

Inputs: 62 lines, 23 `field_edit` (cases) and 39 `break` (invariants). No `recipe` line and no `base_layout` line: the
**Base layouts** section therefore gives layout rules (extents, quota, inode, superblock, group descriptor), not per-base layouts.
Commands the inputs use: `ssv set_super_value`, `sif set_inode_field`, `set_bg set_block_group`, `setb`, `seti`, `clri`,
`copy_inode`, `link/ln`, `unlink`, `write`, `punch`, `fallocate`, `feature`, `zap_block`, `extent_open/root_node/split_node/
replace_node/extent_close`, `bmap`, `ffb`, plus read-only `ex`, `stat`, `bd`, `bmap`.

---

## 1. Session model (applies to every command)

| Topic | What the code does | Pointer |
|---|---|---|
| Command forms | `-R "<one request>"` runs exactly one request; `-f <file>` runs one command per line; interactive otherwise. Extent commands exist only after `extent_open` in the same session, so `extent_open ... split_node ... extent_close` needs `-f` | `debugfs/debugfs.c:2666-2677` main; `debugfs/debugfs.c:2487-2531` source_file; `debugfs/extent_inode.c:113` ss_add_request_table |
| Exit status | `-R`: nonzero only if the request line cannot be parsed. `-f`: counts only lines `ss_execute_line` rejects. A command that fails (`com_err`) returns void: **exit status 0 on a failed command**. The builder must read stderr/stdout | `debugfs/debugfs.c:2666-2672,2522-2526`; every `do_*` returns void |
| Read-write | needs `-w` (sets `EXT2_FLAG_RW`). Without it: `CHECK_FS_RW` commands print "Filesystem opened read/only"; `zap_block`, `setb`, `freeb`, `seti`, `features <arg>` check it | `debugfs/debugfs.c:2606-2608`; `debugfs/util.c:171-178,364`; `debugfs/zap.c:44` |
| Open flags | `EXT2_FLAG_SOFTSUPP_FEATURES | EXT2_FLAG_64BITS | EXT2_FLAG_THREADS` (+ RW with `-w`, + `IGNORE_CSUM_ERRORS` with `-n`, + `SKIP_MMP|IGNORE_SB_ERRORS` with `-c`) | `debugfs/debugfs.c:2544-2545,2602-2603,170-171` |
| Superblock checksum on open | invalid `s_checksum` (metadata_csum on): open retries 3 times, then debugfs retries once with `IGNORE_CSUM_ERRORS` and prints "Checksum errors in superblock!  Retrying..." | `lib/ext2fs/openfs.c:241-250`; `debugfs/debugfs.c:182-187` |
| Feature refusal on open | unknown incompat bit: refused (`EXT2_ET_UNSUPP_FEATURE`) unless `-f`/`EXT2_FLAG_FORCE`; unknown ro_compat bit refused only for RW open | `lib/ext2fs/openfs.c:275-302` |
| Group descriptor checksums on open | not verified (no `group_desc_csum_verify` in open) | `lib/ext2fs/openfs.c` (no call; grep of `csum` lists only 241-248, 389, 501-510) |
| Bitmaps | read at open unless `-c`. A stale **block/inode bitmap checksum** (metadata_csum) fails the read: "while reading allocation bitmaps", the filesystem is closed and every later command prints "Filesystem not open" (not with `-n`). A BLOCK_UNINIT/INODE_UNINIT group whose descriptor checksum verifies is not read, it is synthesised | `debugfs/debugfs.c:198-205`; `lib/ext2fs/rw_bitmaps.c:363-427` |
| MMP | with `mmp` feature and RW, open runs `ext2fs_mmp_start` (writes the MMP block, waits) | `lib/ext2fs/openfs.c:516-525` (`unobserved` timing) |
| Backups | `ext2fs_open` sets `EXT2_FLAG_MASTER_SB_ONLY` always. Flush then writes only the primary superblock and the primary descriptor blocks; **backup superblocks and backup descriptor tables stay as the earlier writer left them** (they only change with `close_filesys -a` inside a `-f` session) | `lib/ext2fs/openfs.c:149`; `lib/ext2fs/closefs.c:390-404`; `debugfs/debugfs.c:346-372` |
| Undo | `-z <file>` only; no undo file otherwise | `debugfs/debugfs.c:173-177` |
| Time | `SOURCE_DATE_EPOCH` / `E2FSPROGS_FAKE_TIME` fix "now" for `s_wtime` and new-inode timestamps | `lib/ext2fs/openfs.c:152-160` |
| Close (end of main) | `close_filesystem`: writes inode bitmap if `IB_DIRTY`, block bitmap if `BB_DIRTY`, then `ext2fs_close_free` | `debugfs/debugfs.c:324-344,2681-2682` |

### 1.1 What closing rewrites (`ext2fs_close2` -> `ext2fs_flush2`)

| Step | Condition | Effect | Pointer |
|---|---|---|---|
| bitmaps | `fs->write_bitmaps` set at read time and a dirty flag | `write_bitmaps`: for **every** non-UNINIT group writes the bitmap block, sets the bitmap checksum in the descriptor, calls `ext2fs_group_desc_csum_set(group)`, sets `EXT2_FLAG_DIRTY`. Groups with `BLOCK_UNINIT` (`INODE_UNINIT`) are skipped for the block (inode) bitmap and get no checksum update | `lib/ext2fs/rw_bitmaps.c:673-679,94-96,114-119,137-151` |
| `s_kbytes_written` | field non-zero (mke2fs sets 1 when flex_bg, huge_file, gdt_csum, dir_nlink, metadata_csum or extra_isize is on) and bytes were written | adds written KiB (+ descriptor blocks); if not DIRTY it forces `SUPER_ONLY|DIRTY`. So **any RW session that wrote anything rewrites the primary superblock** (new `s_wtime`, new `s_kbytes_written`, new `s_checksum`) | `lib/ext2fs/closefs.c:496-507`; `misc/mke2fs.c:3360-3366` |
| flush entry | DIRTY | `s_wtime = now`; `s_block_group_nr = 0` | `closefs.c:304-305` |
| backups | not `MASTER_SB_ONLY` | writes backup superblocks with `s_state` minus VALID_FS and `needs_recovery` cleared, `s_block_group_nr` = group, checksum recomputed. **Skipped in debugfs** (flag set at open) | `closefs.c:322-328,390-395,253-271` |
| descriptors | not `SUPER_ONLY` | writes the in-memory descriptor table to the primary location(s) (`old_desc_blk`, meta_bg blocks); **does not recompute any descriptor checksum** | `closefs.c:396-412` |
| primary superblock | always | restores `s_state` and `s_feature_incompat` from before the backup pass (so the primary keeps `needs_recovery` and VALID_FS), `ext2fs_superblock_csum_set` (only when metadata_csum is on), writes only the 16-bit words that differ from the copy read at open | `closefs.c:427-446,192-233` |
| not touched | | inode table, inode checksums, extent blocks, quota files, journal | |

### 1.2 Checksum matrix (who recomputes what)

| Structure | Recomputed by | Not recomputed by | Pointer |
|---|---|---|---|
| inode (`i_checksum_lo`, and `_hi` when `i_extra_isize >= 4`) | every inode write through the library: `sif`, `clri`, `copy_inode`, `write`, `punch`, `fallocate`, extent commands (`link`/`unlink` only read the inode). Computed over the **whole** `s_inode_size` bytes with the checksum fields zeroed, seed = crc32c(~0, uuid) (or `s_checksum_seed`), then inum LE32, then `i_generation` | `zap_block` on an inode-table block; `sif <ino> checksum <v>` (written with `WRITE_INODE_NOCSUM`) | `lib/ext2fs/csum.c:621-649,694-714,33-41`; `lib/ext2fs/inode.c:960-964`; `debugfs/set_fields.c:232-233,908-914` |
| superblock `s_checksum` (offset 1020) | every flush of the primary (crc32c(~0, first 1020 bytes)) | backups (not written) | `csum.c:83-127`; `closefs.c:435` |
| group descriptor `bg_checksum` (offset 30:2) | `ext2fs_group_desc_csum_set` from: `write_bitmaps` (all non-UNINIT groups, only when a bitmap is dirty), `ext2fs_block_alloc_stats2`, `..._range`, `ext2fs_inode_alloc_stats2`, `clear_block_uninit`, `set_bg <n> checksum calc` | **`set_bg` with any other field; `ssv`; closing a session with no dirty bitmap** | `csum.c:716-804`; `rw_bitmaps.c:118,150`; `alloc_stats.c:48,79,145`; `debugfs/set_fields.c:714-725,975-978` |
| descriptor algorithm | metadata_csum: `crc32c(seed, group LE32, whole descriptor of EXT2_DESC_SIZE with checksum 0) & 0xFFFF`; gdt_csum (uninit_bg without metadata_csum): crc16(~0, uuid, group, descriptor except checksum) | | `csum.c:737-781` |
| block bitmap / inode bitmap checksum (in descriptor: lo 24:2 / 26:2, hi 56:2 / 58:2 when desc size >= 64 / >= 62) | `write_bitmaps` only. crc32c(seed, bitmap bytes) over `clusters_per_group/8` (block) or `inodes_per_group/8` (inode) bytes | `setb`/`freeb`/`seti`/`freei` update memory only; the checksum appears on close, through `write_bitmaps` | `csum.c:545-619`; `rw_bitmaps.c:75,82,114,146` |
| extent block tail (`et_checksum`) | `ext2fs_extent_block_csum_set` inside `update_path` (every extent-library write below the root), `extent_node_split` for the new block, `fix_extents_checksums`. crc32c(seed, inum LE32, `i_generation` LE32 of the **current inode on disk**, block bytes `0 .. 12+12*eh_max`); tail at `12 + 12*eh_max` | `zap_block`, any byte write, `sif` (the in-inode root has no tail) | `csum.c:468-543`; `lib/ext2fs/extent.c:589-616,1075` |
| directory block tail / dx tail | `ext2fs_link`/`ext2fs_unlink` via `ext2fs_write_dir_block4` (htree path: `traced` call sites; linear path through `ext2fs_dir_iterate`: `assumed`) | `zap_block` | `lib/ext2fs/link.c:370,433,440,546,551,609-674` |
| quota file | no checksum exists | | `lib/support/quotaio_v2.h:19-67` |
| journal superblock / blocks | not touched by these commands | | |

The extent-block checksum reads the inode with `ext2fs_read_inode` (checksum-verified), so an extent write on an inode whose own checksum is
stale fails first (`EXT2_ET_INODE_CSUM_INVALID`) unless `-n`: `csum.c:489-491`; `inode.c:873-875`.

---

## 2. `set_super_value` (`ssv`)

**Path.** `do_set_super` -> `find_field(super_fields)` -> `parse_*` fills the static copy `set_sb` -> copy back into `current_fs->super` ->
`ext2fs_mark_super_dirty`. `debugfs/set_fields.c:847-873`.

**Guards.** exactly 2 arguments (`-l` lists); fs open and RW (`CHECK_FS_RW`); unknown name -> "invalid field specifier", nothing
written (`:860-866`); value that does not parse (`strtoull` base 0, whole string) -> EINVAL, nothing written (`:481-486`); value above
the field limit -> "exceeds field ... maximum" (`:493-497`). Names accept an optional `s_` prefix and `_lo`/`_hi` suffix (`:384-425`).
No cross-field check: no feature test, no range test, no consistency with the bitmaps or descriptors.

**Writes (in memory, flushed on close, section 1.1).**

| Name | Superblock offset:size | Notes | Pointer |
|---|---|---|---|
| `free_blocks_count` | 12:4 and `s_free_blocks_hi` 344:4 | size 4 with a second pointer: the value limit is 64 bits; the high 32 bits are written to 344 **whether or not 64bit is on** | `set_fields.c:95-96,490-491,513-516`; `ext2_fs.h:657,726` |
| `feature_compat` / `feature_incompat` / `feature_ro_compat` | 92 / 96 / 100, 4 each | raw word replace | `set_fields.c:122-124` |
| `usr_quota_inum`, `grp_quota_inum`, `prj_quota_inum` | 576, 580, 620 (4 each) | raw number | `set_fields.c:164-166`; `ext2_fs.h:757-764` |
| `jnl_blocks[i]` | 268 + 4*i, i < 17 | array, 17 words: 15 words of the journal inode `i_block`, then `i_size_high`, `i_size`. Name syntax `jnl_blocks[3]` | `set_fields.c:147-148,430-434` |
| `state` 58:2, `errors`, `first_ino` 84:4, `inode_size` 88:2, `desc_size`, `checksum` 1020:4, `checksum_type` | | `checksum` is overwritten at flush when metadata_csum is on | `set_fields.c:109,119-120,142,170-171` |

**Checksums.** Superblock: recomputed at flush (primary only, only if metadata_csum). Nothing else changes: `ssv free_blocks_count` does
not change a descriptor or a bitmap. `ssv blocks_count`/`inodes_count` etc. do not resize any table.

**Defaults.** None from `mke2fs.conf`; the value is whatever is on disk (`set_sb = *current_fs->super`, `:868`).

**Parameter rules.** One field per call; several `-R` calls are separate opens (each flush rewrites `s_wtime` and `s_kbytes_written`).

---

## 3. `set_inode_field` (`sif`)

**Path.** `do_set_inode` -> `find_field(inode_fields)` -> `string_to_inode(argv[1])` -> `debugfs_read_inode2(..., sizeof(struct
ext2_inode_large)=160, flags)` -> `parse_*` edits `set_inode` -> `debugfs_write_inode2` -> `ext2fs_write_inode2`. `set_fields.c:875-915`.

**Guards.**

| Guard | Behaviour | Pointer |
|---|---|---|
| args | exactly `<ino> <field> <value>` | `set_fields.c:888-890` |
| inode spec | `<N>` form: N <= `s_inodes_count` (0 accepted by the range test but `if (!ino)` stops it); otherwise a pathname lookup from `root`/`cwd` | `debugfs/util.c:109-137` |
| inode checksum on read | metadata_csum and checksum wrong -> "Inode checksum does not match inode while reading inode N", nothing written. Skipped for the field `checksum` (`READ_INODE_NOCSUM`) and with `-n`. An all-zero first 128 bytes always passes | `inode.c:858,873-875`; `csum.c:686-691`; `set_fields.c:901-905` |
| bad inode number | `ino > s_inodes_count` -> `EXT2_ET_BAD_INODE_NUM` | `inode.c:788-789` |
| 128-byte inodes | read and write memcpy are clipped to `s_inode_size`: **a field beyond the inode record (`projid`, `extra_isize`, `crtime`, `*_extra`) is accepted and silently not stored** | `inode.c:871,949`; `set_fields.c:236-248` |
| value | EINVAL when the string does not parse or exceeds the field maximum; no semantic check (mode, flags, link count, block numbers are not validated) | `set_fields.c:481-497` |

**Writes.** `ext2fs_write_inode2` with `bufsize` 160 against an inode record of `s_inode_size` bytes: because `bufsize < length` it first
reads the whole record (`READ_INODE_NOCSUM`) and overlays the first 160 bytes (`inode.c:927-933,949`). Bytes 160..`s_inode_size`
(inline xattr area) are kept. Then the checksum is set over the whole record and the record is written back (read-modify-write of the
inode table block). Also updates the inode cache entry (`inode.c:936-944`).

Field map (byte offsets inside the inode record; `ext2_inode_large`, `ext2_fs.h:452-504`; hex comments in the header are hex, so
`/*28*/` = 40):

| `sif` name | Inode bytes written | Value handling | Pointer |
|---|---|---|---|
| `mode` | 0:2 | | `set_fields.c:197` |
| `uid` | 2:2 and `l_i_uid_high` 120:2 | value up to 32 bits, split | `:198-199` |
| `size` | `i_size` 4:4 and `i_size_high` 108:4 | 64-bit value split; `size 0x80000000` -> 4:4 = 0x80000000, 108:4 = 0 | `:200` |
| `atime` 8:4 / `ctime` 12:4 / `mtime` 16:4 (+ `*_extra` 140 / 132 / 136) | | value is `@N`, `now`, `YYYYMMDD[HHMM[SS]]` or a plain integer (`strptime` tried first); the `_extra` word is also written | `:201-206,615-641`; `util.c:219-277` |
| `dtime` | 20:4 | | `:207` |
| `gid` | 24:2 and `l_i_gid_high` 122:2 | | `:209-210` |
| `links_count` | 26:2 | | `:211` |
| `blocks` | `i_blocks` 28:4 and `l_i_blocks_hi` 116:2 | raw 512-byte units (no scaling, no HUGE_FILE test) | `:213-214` |
| `flags` | 32:4 | | `:215` |
| `version` | `l_i_version` 36:4 and `i_version_hi` 152:4 | | `:216-217` |
| `block[n]`, 0 <= n <= 11 | 40 + 4n : 4 | `n >= 12` is not found ("invalid field specifier"); words 12-14 are `block[IND]` (88), `block[DIND]` (92), `block[TIND]` (96) | `:220-224`; `find_field` `:430-434` |
| `generation` | 100:4 | changes every extent-block checksum of the inode | `:225` |
| `file_acl` | 104:4 and `l_i_file_acl_high` 118:2 | | `:227-228` |
| `faddr` 112:4, `frag` 116:1, `fsize` 117:1, `author` 116/... (Hurd aliases) | | | `:229-235` |
| `checksum` | `i_checksum_lo` 124:2 and `i_checksum_hi` 130:2 | `calc` computes and stores; any number is written raw and **not** recomputed (`WRITE_INODE_NOCSUM`) | `:232-233,727-786` |
| `extra_isize` | 128:2 | | `:236-237` |
| `crtime` | 144:4 (+ `crtime_extra` 148) | | `:244-247` |
| `projid` | 156:4 | only stored when `s_inode_size >= 160` | `:248` |
| `bmap[n]` | none directly | calls `ext2fs_bmap2(BMAP_ALLOC|BMAP_SET)`: allocates blocks / rewrites the map | `:249,690-712` |

**i_block word <-> extent header/entry** (for the extent-tree edits the inputs make; `ext3_extents.h:36-64`): `block[0]` = `eh_magic` (low 16, byte
40) | `eh_entries` (high 16, byte 42); `block[1]` = `eh_max` (44) | `eh_depth` (46); `block[2]` = `eh_generation` (48:4); entry `k`
starts at byte 52 + 12k = `block[3+3k]`: for a leaf extent `block[3+3k]` = `ee_block`, `block[4+3k]` = `ee_len` (low) |
`ee_start_hi` (high), `block[5+3k]` = `ee_start_lo`; for an index entry `block[3+3k]` = `ei_block`, `block[4+3k]` = `ei_leaf_lo`,
`block[5+3k]` = `ei_leaf_hi` (low) | `ei_unused` (high). Only `block[0..11]` are addressable by number: entry 3 (bytes 88-99)
needs `block[IND]`, `block[DIND]`, `block[TIND]` for its three words, and a root with 4 entries reaches byte 99 (`block[14]`).

**Checksums.** Inode checksum recomputed on every successful write (except `checksum`). No bitmap, descriptor or extent-block
update: `i_blocks`, extent contents and block bitmaps are independent edits.

**Defaults / parameter rules.** None. Fields that have a `_hi` pointer take a value wider than the low field (`uid`, `size`,
`blocks`, `file_acl`, times); `_lo`/`_hi` suffix selects one half.

---

## 4. `set_block_group` (`set_bg`)

**Path.** `do_set_block_group_descriptor`: table chosen by descriptor size: `EXT2_DESC_SIZE >= 64` (64bit feature) -> `ext4_bg_fields`
else `ext2_bg_fields`; `strtoul` group number (`<` `group_desc_count`); `find_field`; copy descriptor to `set_gd4` (or `set_gd`),
parse, copy back, `ext2fs_mark_super_dirty`. `set_fields.c:917-979`.

**Guards.** 4 arguments; RW; group number must be `< group_desc_count`; a descriptor larger than 64 bytes has only its first 64
bytes nameable (`:930-936`).

**Writes.** In memory; written to the primary descriptor block at close. **No descriptor checksum update** (the only way is
`set_bg <n> checksum calc`, `:714-725`) and no bitmap update. Descriptor offsets (64-byte `ext4_group_desc`, `ext2_fs.h:189-214`): `block_bitmap` 0, `inode_bitmap` 4,
`inode_table` 8 (hi 32/36/40), `free_blocks_count` 12:2 (hi 44), `free_inodes_count` 14 (hi 46), `used_dirs_count` 16 (hi 48),
`flags` 18, `exclude_bitmap` 20, `block_bitmap_csum` 24:2 (hi 56), `inode_bitmap_csum` 26:2 (hi 58), `itable_unused` 28 (hi 50),
`checksum` 30:2. With a 32-byte descriptor (no 64bit) the `ext2_bg_fields` set is used and `_hi` fields do not exist.

**When the checksum happens anyway.** Only if the same session leaves a bitmap dirty (`setb`, `seti`, `freeb`, `freei`, an allocating
command): `write_bitmaps` then recomputes the checksum of every non-UNINIT group from the in-memory descriptor, **including the new
value** (`rw_bitmaps.c:114-119`). Separate `-R` sessions: the later `set_bg` session has no dirty bitmap and leaves `bg_checksum` stale.
`unobserved`: ordering inside one `-f` session (bitmaps are flushed once, at the end).

---

## 5. Bitmap and inode-record commands

| Command | Path / guards | Writes | Does not do | Pointer |
|---|---|---|---|---|
| `setb <blk> [n]` | RW; bitmaps loaded; `blk` 0 refused ("Invalid block number 0"); each already-set block only warns; no range check against `s_blocks_count` here | sets bits in memory, `mark_bb_dirty` | no descriptor/superblock free count, no `BLOCK_UNINIT` clear: **on a BLOCK_UNINIT group the bit is never written** (`write_bitmaps` skips it) | `debugfs.c:1242-1260`; `util.c:391-413`; `rw_bitmaps.c:94-96` |
| `freeb <blk> [n]` | same | clears bits | same | `debugfs.c:1222-1240` |
| `seti <ino> [n]` / `freei` | RW; bitmaps; warns when already set | inode bitmap bits, `mark_ib_dirty` | no `bg_free_inodes_count`, no `s_free_inodes_count`, no `itable_unused`, no `INODE_UNINIT` clear | `debugfs.c:1144-1204` |
| `clri <ino>` | RW; reads the inode with checksum verify (`ext2fs_read_inode`, 128 bytes), memsets a `struct ext2_inode` (**128 bytes**), `ext2fs_write_inode` (`bufsize` 128) | first 128 bytes of the record become 0; checksum recomputed over the whole record. **Bytes 128..`s_inode_size` are read back from disk and kept** (i_extra_isize, i_checksum_hi, `*_extra`, i_crtime, i_projid, inline xattrs) | does not touch bitmaps, `i_links_count` is 0 now, blocks of the old file stay marked in the block bitmap | `debugfs.c:1128-1142`; `inode.c:927-933` |
| `copy_inode <src> <dst>` | RW; both specs via `string_to_inode`; reads `sizeof(buf)=4096` (clipped to `s_inode_size`) with checksum verify; writes the same | whole record (all `s_inode_size` bytes) of src into dst incl. `i_block`, `i_size`, `i_blocks`, `i_generation`, xattr area; dst checksum recomputed with dst's number | no bitmap, no directory entry, no link count, no block bitmap (both inodes then own the same blocks) | `debugfs.c:1635-1660`; `inode.c:871,949` |
| `link <src> <name>` (`ln`) | RW; src via `string_to_inode` (`<12>` ok); destination: if `name` resolves it uses the **source's last path component** as the entry name in that dir, otherwise `name` in `cwd`; reads src inode (checksum-verified) for the file type | `ext2fs_link`: new dirent in the directory (rec_len split, file type byte from the mode when `filetype` is on; dir block checksum recomputed; expands the directory if full; htree dir -> `dx_link`) | **does not change `i_links_count`**, does not touch bitmaps | `debugfs.c:1484-1546`; `lib/ext2fs/link.c:609-674` (`dx_link` 557-602 not followed: `assumed`) |
| `unlink <path>` | RW; `ext2fs_unlink(dir, name)` | removes the entry (merges rec_len into the previous entry, or inode 0 for the first) | no link count change, no inode/blocks freed | `debugfs.c:1603-1633` |
| `ffb [count [goal]]` | no RW check. Calls `ext2fs_new_block2` repeatedly: each result is the next free block `>=` previous+1 (not necessarily consecutive), starting at `goal` (default `s_first_data_block`) | prints block numbers; marks nothing. **`ext2fs_clear_block_uninit` runs on the found block's group**: a BLOCK_UNINIT group loses the flag, its descriptor checksum is recomputed and `SB`/`BB` dirty flags are set, so a following close rewrites the bitmaps | | `debugfs.c:1664-1716`; `alloc.c:42-55,150-202` |
| `bmap [-a] <file> <lblk> [pblk]` | read-only unless `-a` (allocate) or a `pblk` (set; `-a` and `pblk` refused together). Hole -> prints `0`; an unwritten extent prints `(uninit)` | `-a`: `ext2fs_alloc_block3` (zeroed block, bitmap + descriptor + superblock counts via `alloc_stats2`), `extent_set_bmap`, `i_blocks += 1 block`, inode write; **no `i_size` change** | | `debugfs.c:2063-2126`; `lib/ext2fs/bmap.c:203-278,302-361,471-479` |

---

## 6. `feature`

**Path.** `do_features`: for each argument `e2p_edit_feature(arg, &super->s_feature_compat, 0)` (compat, incompat, ro_compat are
consecutive words, order `E2P_FEATURE_COMPAT=0, INCOMPAT=1, RO_INCOMPAT=2`), `ext2fs_mark_super_dirty`, then prints the set.
`debugfs.c:2041-2060`; `lib/e2p/feature.c:321-405`.

**Guards.** With arguments needs RW. **No allowed-feature mask** (`ok_array` = 0): any known name can be set or cleared, including
those tune2fs refuses to clear (`extent`). Unknown name -> "Unknown feature", that argument skipped. Prefix `^` or `-` clears, `+`
sets; `none`/`clear` zero all three words. Names: `quota` (ro_compat 0x100), `project` (ro_compat 0x2000), `extent` and `extents`
(incompat 0x40), see `feature.c:69-70,79-80,96-99`.

**Writes.** Only the feature word(s) in the in-memory superblock; flush writes the primary superblock with a recomputed checksum.
**No other structure is created, converted or cleaned**: `feature quota` creates no quota inode (and does not set
`s_usr_quota_inum`); `feature ^quota` leaves `s_*_quota_inum` and the inodes; `feature ^project` leaves `s_prj_quota_inum`;
`feature extent` leaves existing block-mapped inodes block-mapped; `feature ^extent` leaves `EXT4_EXTENTS_FL` in inodes.
Descriptor checksum type does not change (the algorithm is chosen by the feature bits at the time of the next checksum computation,
so toggling `metadata_csum`/`uninit_bg` leaves every old checksum wrong: `csum.c:737`).

**Parameter rules.** Several names in one call are applied in order. Interaction with `ext2fs_open`: a set of feature bits that
this e2fsprogs does not support makes the next open fail without `-f`.

---

## 7. `zap_block` and `block_dump`

**Path.** `do_zap_block`: `getopt "b:f:l:o:p:"`; optional `-f <file>`: logical block -> physical through `ext2fs_bmap2(flags 0)`;
reads the whole block, modifies, writes it back through the io channel. `zap.c:28-172`.

**Guards.** fs open and RW (`:42-45`). `-p` is one byte (< 256) and fills `length` bytes with that one byte (`memset(buf+offset,
pattern, length)`, `:159`): a multi-byte value needs one call per differing byte. `offset < blocksize`; `offset + length <=
blocksize` (cannot cross a block); default `length` = rest of block, default `offset` 0, default pattern 0; `-b <bit>` flips one bit
(xor) and ignores `-p`/`-l`. `-o` with `-b` refused only when both are > 0 (`:101-104`). `-f` with a **hole** in the file: `bmap2`
returns physical block 0 and **block 0 of the filesystem is zapped** (no "hole" error) (`:132-139`; `bmap.c:225-232`). `-f` maps
through an extent tree with the library: a bad tree or stale extent checksum returns an error (the mapping verifies checksums
unless `-n`). The block number is the filesystem logical block, not a 1 KiB quota block.

**Writes.** One block via `io_channel_write_blk64`. **Recomputes nothing**: extent tail, directory tail, inode, bitmap, descriptor and
superblock checksums all stay stale unless a later flush of the same structure recomputes them. The inode cache and bitmaps held in
memory are not refreshed: a zap on an inode-table block followed in the same session by an inode write can be overwritten with the
cached block (`inode.c:992-1002`, `unobserved`).

`block_dump [-x] [-f ino] <blk>` is read-only and has no RW check. `ex <file>` (dump_extents) and `stat` are read-only.

---

## 8. `write` (host file -> new regular file)

**Path.** `do_write` -> `do_write_internal(fs, cwd, src, dest, flags=0, root)` -> `ext2fs_new_inode` -> `ext2fs_link` ->
`ext2fs_inode_alloc_stats2` -> `ext2fs_write_new_inode` -> `copy_file`. `debugfs.c:1760-1772`; `misc/create_inode.c:768-863`.

**Guards.** 2 arguments (`<native file> <new file>`); RW; destination name must not exist (`EXT2_ET_FILE_EXISTS`); a host
`open` failure aborts; no free inode -> error.

**Defaults.**

| Value | Source | Pointer |
|---|---|---|
| inode number | first free inode `>= s_first_ino` searching from the group of the parent directory (cwd = root -> group 0), per the inode bitmap | `lib/ext2fs/alloc.c:88-135`; `create_inode.c:811` |
| `i_mode` | host permission bits `| S_IFREG` | `create_inode.c:825` |
| owner | `i_uid`/`i_gid` 0 (never set) | `create_inode.c:824-830` |
| times | atime = ctime = mtime = now (or `E2FSPROGS_FAKE_TIME`); `i_crtime` = now for large inodes | `create_inode.c:826-829`; `inode.c:1047-1069` |
| `i_links_count` | 1 | `create_inode.c:830` |
| `i_size` | host file size (`ext2fs_inode_size_set`); holes keep the size | `create_inode.c:831` |
| `i_extra_isize` | 32 (`sizeof(ext2_inode_large) - 128`) for inode size > 128 | `inode.c:1066-1067` |
| mapping type | **`inline_data` feature on -> `EXT4_INLINE_DATA_FL`** (checked first); else **`extents` feature on -> an empty extent header is created** (`ext2fs_extent_open2` on an all-zero `i_block` writes magic 0xF30A, entries 0, `eh_max` 4, depth 0, sets `EXT4_EXTENTS_FL`); else block map | `create_inode.c:834-844`; `extent.c:252-263` |
| directory entry | file type byte `EXT2_FT_REG_FILE` | `create_inode.c:817` |

**Writes.** Data copied block by block (`SEEK_DATA/SEEK_HOLE`, else FIEMAP, else sequential); **a block that is all zero in the
host file is skipped** (hole), the final size stays `i_size` (`create_inode.c:462-465,708-753`). Blocks come from
`ext2fs_bmap2(BMAP_ALLOC)` with the library goal (`find_inode_goal`); each allocation updates bitmap, descriptor free count,
superblock free count and clears BLOCK_UNINIT (`alloc_stats2`) (`bmap.c:244-276`, `traced`). Merging of contiguous blocks into one
extent and "each isolated logical block is its own extent" come from `ext2fs_extent_set_bmap` (`extent.c:1266-1632`), **not
followed: `assumed`**. The root extent node holds 4 entries; an insert into a full node calls `extent_node_split(expand_allowed=1)`
(`extent.c:1191-1204`): at level 0 all entries move into a new block, root becomes `eh_entries 1`, `eh_depth 1` (section 11,
`traced`). Inode written with checksum; directory block rewritten with its tail checksum (`assumed` for the linear dir path).

**Parameter rules.** `write` allocates exactly one inode per call; `inode.i_flags` gets no flags (`flags` 0). A zero-length file has
`i_size 0`, extent header with 0 entries.

---

## 9. `punch` (alias `truncate`)

**Path.** `do_punch` -> `ext2fs_punch(fs, ino, NULL, NULL, start, end)` -> `ext2fs_punch_extent` (EXTENTS_FL) / `ext2fs_punch_ind`
(block map) / `ext2fs_punch_inline_data`. `debugfs.c:2322-2356`; `punch.c:489-521`.

**Guards.** 3-4 arguments (`<file> start [end]`, `end` default `~0`); RW **and bitmaps loaded**; `start > end` -> EINVAL; a freed
range outside the filesystem -> `EXT2_ET_BAD_BLOCK_NUM`. Inline-data files: `start > 0` is a no-op; `start == 0` clears `i_block`,
sets `i_size 0`, removes the `system.data` xattr. `punch.c:211-214,497-498,467-483`.

**Writes (extent file).** The extent covering `start` is shortened/removed/split, `ext2fs_extent_replace`/`insert`/`delete` (inode
checksum, extent block checksums through `update_path`); freed blocks go through `ext2fs_block_alloc_stats2(-1)` (bitmap, descriptor
free count and checksum, superblock free count); then `ext2fs_iblk_sub_blocks(freed)` and the inode is written.
- `punch <f> a b` with `a > e_lblk` and `b < e_lblk + e_len - 1` -> case 3: the extent is **split in two** (first keeps `[e_lblk, a)`,
  new one covers `[b+1, end)`, pblk advanced), `freed = b-a+1` (`punch.c:349-382`). Inserting the second extent into a full node
  splits it.
- An extent that becomes empty is deleted; an empty non-root node is freed with its parent entry, `i_blocks` reduced by one
  block, block released (`extent.c:1683-1701`).
**Does not change `i_size`, mtime, or the quota/xattr state.** An unwritten extent keeps its flag.

---

## 10. `fallocate`

**Path.** `do_fallocate` -> `ext2fs_fallocate(fs, EXT2_FALLOCATE_INIT_BEYOND_EOF, ino, NULL, ~0ULL, start, end-start+1)` ->
`extent_fallocate` -> `ext_falloc_helper` (extent files) or per-block `ext2fs_bmap2(BMAP_ALLOC)` + `ext2fs_zero_blocks2`
(block-mapped files). `debugfs.c:2358-2393`; `fallocate.c:809-879`.

**Guards.**
- 3-4 arguments; RW; bitmaps. `end` default `~0` makes `len = ~0 - start + 1`: **larger than the block count -> `EXT2_ET_BLOCK_ALLOC_FAIL`**
  (`fallocate.c:823-824`). So the end block is mandatory in practice; `fallocate <f> S S` allocates exactly one block (`len 1`).
- `len == 0` returns success without a write.
- flags: only `INIT_BEYOND_EOF` is passed; **no `FORCE_INIT`, no `ZERO_BLOCKS`** (`debugfs.c:2384`).

**Behaviour for an extent-mapped file (flags as passed).**
| Case | Result | Pointer |
|---|---|---|
| range in a hole or past the last extent | new extent(s) with `e_flags = UNINIT`: **`ee_len = 0x8000 + length` (unwritten)** | `fallocate.c:605-612` |
| adjacent **initialized** extent | not extended (`fillable = 0` unless `ZERO_BLOCKS`); the new unwritten extent is separate, never merged into it | `fallocate.c:336-343,268-271` |
| adjacent unwritten extent | extended (up to 32767) | `fallocate.c:338-339` |
| data blocks | **not zeroed** (`ZERO_BLOCKS` not set): the unwritten extent maps whatever the block holds | `fallocate.c:653-658` |
| allocation | `ext2fs_new_range(fs, 0 or FIXED_GOAL, goal, len)`; goal = physical position implied by the neighbour extent (`left.pblk + (start - left.lblk)`), `s_first_data_block` when the goal is past the end of the filesystem or 0, scanning upward then wrapping; a free run longer than requested is cut to the request | `fallocate.c:705-785,618-621`; `alloc.c:404-508,442-443` |
| bookkeeping | `claim_range`: `ext2fs_block_alloc_stats_range(+1)` (bitmap, descriptor free count + checksum, superblock free count, BLOCK_UNINIT cleared), `ext2fs_iblk_add_blocks`; the inode is written | `fallocate.c:83-93`; `alloc_stats.c:110-154` |
| `i_size` | **unchanged** | no `inode_size_set` in `fallocate.c` |
| a node full | `ext2fs_extent_insert` splits (`expand_allowed=1`) | `extent.c:1191-1204` |

**Behaviour for a block-mapped file.** every unmapped block in the range is allocated with `BMAP_ALLOC` and **zeroed**
(`fallocate.c:843-877`).

**Directories.** Treated as any inode: a directory with `fallocate d S S` gets an unwritten extent at logical block S and no size
change (`unobserved`: no directory-specific guard found in `ext2fs_fallocate`).

---

## 11. Extent-tree commands (`extent_open` family)

**Path.** `extent_open <ino>` -> `ext2fs_extent_open2` keeps a handle across commands until `extent_close` (which only frees the
handle: it writes nothing). Each modifying command writes immediately through `update_path`: level 0 -> `ext2fs_write_inode` (inode
checksum), deeper levels -> `ext2fs_extent_block_csum_set` + block write. `extent_inode.c:68-139`; `extent.c:589-616`.

**Guards of `ext2fs_extent_open2`.** inode number in range; `i_block` **all zero** -> a fresh header is built (magic, entries 0, depth
0, `eh_max` 4) and `EXT4_EXTENTS_FL` is set **in the memory copy** (not written unless an edit follows); else `EXT4_EXTENTS_FL`
required (`EXT2_ET_INODE_NOT_EXTENT`); `ext2fs_extent_header_verify` of the root (size 60): magic, `eh_entries <= eh_max`, `eh_max` in
`[(size-12)/12 - 2, (size-12)/12]` = 2..4 for the in-inode root (so `eh_max` 1 or 0 or 5 is refused with `EXT2_ET_EXTENT_HEADER_BAD`); the
depth is trusted. `extent.c:218-301,166-189`.

**Guards when descending (`down`, `goto`, `next` ...).** block read; header verify with `blocksize` (`eh_max` must be within two
of `(blocksize-12)/12`: 82..84 at 1 KiB, 338..340 at 4 KiB; bad magic, `eh_entries > eh_max` -> `EXT2_ET_EXTENT_HEADER_BAD`); the
tail checksum is verified (unless `-n`) and a failure is reported **after** the move (`EXT2_ET_EXTENT_CSUM_INVALID`, handle
already at the child); 0 entries -> `EXT2_ET_EXTENT_NO_DOWN`; a child block equal to an ancestor's -> `EXT2_ET_EXTENT_CYCLE`. The
expected depth of the child is **not** checked against the parent. `extent.c:457-533`.

| Command | Requirements | Writes | Pointer |
|---|---|---|---|
| `replace_node [--uninit] <lblk> <len> <pblk>` | RW + bitmaps; a current node | overwrites the current entry: leaf -> `ee_block`, `ee_len` (`+0x8000` with `--uninit`, refused above 32767/32768), `ee_start_hi/lo`; index -> `ei_leaf`, `ei_leaf_hi`, `ei_block`, **`ei_unused` = 0**. Then `update_path` (inode or block + checksum). No parent fix-up, no bitmap or `i_blocks` change. The return code of `update_path` is ignored | `extent_inode.c:265-308`; `extent.c:830-881` |
| `split_node` | RW + bitmaps; a current node; at level 0 needs `eh_entries >= 1` (else `EXT2_ET_CANT_SPLIT_EXTENT`) | allocates one block (`ext2fs_alloc_block2`: new block zeroed, bitmap + descriptor + superblock counts), goal = first physical block of the node minus 1; copies the entries (root: all; else half) to it, header copied from the current node with `eh_entries` and `eh_max = (blocksize-12)/12` (**84 at 1 KiB, 340 at 4 KiB, tail position 1020 / 4092**), tail checksum set, block written; root: `eh_entries 1`, `eh_depth += 1`, `ei_block` = first entry's block, `ei_leaf` = new block, `ei_unused` 0; `i_blocks += blocksize/512`; inode written. **No depth limit** (`ext2fs_max_extent_depth` is not consulted): six `root`+`split_node` rounds give root depth 6 over single-entry blocks of depth 5,4,3,2,1,0 | `extent_inode.c:310-325`; `extent.c:906-1161` (goal 948-965, root 1008-1015, header 1059-1064, csum 1075, depth 1089-1099, i_blocks 1149) |
| `insert_node [--after] [--uninit] <lblk> <len> <pblk>` | same | inserts an entry, splitting a full node first (`expand_allowed` 1); entry fields as `replace` | `extent_inode.c:327-384`; `extent.c:1168-1242` |
| `delete_node` | RW + bitmaps | removes the entry; an emptied non-root node is freed (block released, `i_blocks` reduced); emptied root -> `eh_depth 0` | `extent.c:1633-1712` |
| `set_bmap [--uninit] <lblk> <pblk>` | RW + bitmaps | `ext2fs_extent_set_bmap` (single-block map/unmap/remap, may split extents) | `extent_inode.c:386-433` (`extent.c:1266-` not followed further: `assumed`) |
| `fix_parents` | RW | rewrites index `ei_block` up the path | `extent_inode.c:487-501` |

A `replace_node`/`insert_node` that lengthens a leaf extent or points an index at an arbitrary block does **not** mark any blocks in
the bitmap or adjust `i_blocks`: the form's duplicate-block / counting consequences are real (section 13 traps).

`ext2fs_extent_goto` positions on the extent containing a logical block, or on the nearest lower extent when the block is in a hole.

---

## 12. Layout rules the edits must keep

### 12.1 Extent structures (`lib/ext2fs/ext3_extents.h:28-66,99-100`)

| Structure | Size | Fields (offset:size inside it) |
|---|---|---|
| `ext3_extent_header` | 12 | `eh_magic` 0:2 (0xF30A), `eh_entries` 2:2, `eh_max` 4:2, `eh_depth` 6:2, `eh_generation` 8:4 |
| `ext3_extent` (leaf entry) | 12 | `ee_block` 0:4, `ee_len` 4:2, `ee_start_hi` 6:2, `ee_start_lo` 8:4; `ee_len > 32768` = unwritten with length `ee_len - 32768`; `ee_len == 32768` = initialized, length 32768 |
| `ext3_extent_idx` (index entry) | 12 | `ei_block` 0:4, `ei_leaf_lo` 4:4, `ei_leaf_hi` 8:2, `ei_unused` 10:2 |
| `ext3_extent_tail` | 4 | `et_checksum` 0:4, at block offset `12 + 12*eh_max` (`EXT3_EXTENT_TAIL_OFFSET`, `csum.c:468-469`) |

Placement: header at inode byte 40; entry `k` at 52 + 12k (k = 0..3, `eh_max` 4 for a 60-byte `i_block`); in a block, entry `k` at
12 + 12k. Capacity of a block = `(blocksize - 12)/12` = 84 (1 KiB), 169 (2 KiB), 340 (4 KiB); the tail then sits at 1020 / 2040 / 4092
(bytes after the tail are unused). The tail position follows **the block's own `eh_max`** (4068 for `eh_max` 338 at 4 KiB). Library
verification accepts `eh_max` in `[capacity-2, capacity]` for node blocks (`extent.c:166-189`).

Checksum coverage (block): `crc32c(csum_seed, inum_le32)`, then `i_generation` (4 bytes LE), then block bytes `[0, 12+12*eh_max)`;
seed = `crc32c(~0, s_uuid)` or `s_checksum_seed` with the `metadata_csum_seed` feature; `csum_seed` also exists with `ea_inode`
(`csum.c:33-41,477-500`). Not checksummed: the in-inode root (the inode checksum covers it).

Depth limit used by the checker (not by debugfs): `ext2fs_max_extent_depth` = `1 + (log2(2^32-1) - log2(4)) / log2(entries per block)`:
5 at 1 KiB (84 entries), 4 at 4 KiB (340) (`extent.c:1746-1765`, arithmetic `assumed` from the formula).

### 12.2 Inode record (`ext2fs/ext2_fs.h:404-508`)

Offsets: `i_mode` 0:2, `i_uid` 2:2, `i_size` 4:4, `i_atime` 8, `i_ctime` 12, `i_mtime` 16, `i_dtime` 20, `i_gid` 24:2,
`i_links_count` 26:2, `i_blocks` 28:4, `i_flags` 32:4, `l_i_version` 36:4, `i_block[15]` 40:60, `i_generation` 100:4, `i_file_acl` 104:4,
`i_size_high` 108:4, `i_faddr` 112:4, `l_i_blocks_hi` 116:2, `l_i_file_acl_high` 118:2, `l_i_uid_high` 120:2, `l_i_gid_high` 122:2,
`l_i_checksum_lo` 124:2, `i_extra_isize` 128:2, `i_checksum_hi` 130:2, `i_ctime_extra` 132, `i_mtime_extra` 136, `i_atime_extra` 140,
`i_crtime` 144, `i_crtime_extra` 148, `i_version_hi` 152, `i_projid` 156:4; end of the struct 160. Checksum: `i_checksum_hi` is used
only when `s_inode_size > 128` and `i_extra_isize >= 4` (`ext2_fs.h:506-508`; `csum.c:662-663,704-705`).
`EXT4_EXTENTS_FL` = 0x80000, `EXT4_IMMUTABLE_FL` = 0x10 (`flags 0x80010` is both). `i_blocks` unit = 512 bytes unless HUGE_FILE + `EXT4_HUGE_FILE_FL`
(`i_block.c:30-51`).

### 12.3 Superblock and descriptor offsets
Superblock (at byte 1024 of the device): `s_inodes_count` 0:4, `s_blocks_count` 4:4, `s_free_blocks_count` 12:4, `s_first_ino` 84:4,
`s_inode_size` 88:2, `s_feature_compat` 92, `s_feature_incompat` 96, `s_feature_ro_compat` 100, `s_jnl_blocks` 268:68, `s_free_blocks_hi`
344:4, `s_usr_quota_inum` 576:4, `s_grp_quota_inum` 580:4, `s_prj_quota_inum` 620:4, `s_checksum_seed` 624, `s_checksum` 1020:4
(`ext2_fs.h:654-778` hex comments). Descriptor table: block after the superblock group's block (block 2 at 1 KiB, block 1 at >= 2 KiB),
descriptor size 32, or 64 with `64bit` (`closefs.c:71-130`, `ext2_fs.h:284`). Field offsets in section 4.

### 12.4 Quota file (format `QFMT_VFS_V1`, `v2r1`)

| Item | Value | Pointer |
|---|---|---|
| block size | **always 1 KiB** (`QT_BLKSIZE_BITS` 10 / `V2_DQBLKSIZE_BITS` 10), independent of the filesystem block size; quota block `N` starts at file byte `N*1024` | `lib/support/quotaio_tree.h:12-16`; `linux fs/quota/quotaio_v2.h:74`; `linux fs/quota/quota_v2.c:152-153` |
| header, block 0 | `v2_disk_dqheader`: `dqh_magic` 0:4 (user 0xd9c01f11, group 0xd9c01927, project 0xd9c03f14), `dqh_version` 4:4 (1) | `linux fs/quota/quotaio_v2.h:15-31`; `quotaio_v2.c:308-309` |
| info, file byte 8 (`V2_DQINFOOFF`) | `dqi_bgrace` +0, `dqi_igrace` +4, `dqi_flags` +8, `dqi_blocks` +12 (file byte 20), `dqi_free_blk` +16 (24), `dqi_free_entry` +20 (28); all le32 | `quotaio_v2.h:13-38` |
| tree | root at block `QT_TREEOFF` 1; depth 4 for 1 KiB blocks; a tree block is 256 le32 slots; slot of an id at depth d is `(id >> (8*(3-d))) & 0xff`; the last level's slot holds the data block of the id | `quotaio_tree.h:12-13`; `quotaio_tree.c:51-54`; kernel `quota_tree.c:32-40` (depth `dqi_qtree_depth` set in `quota_v2.c:154`, value for 1 KiB `assumed` = 4) |
| data block | `qt_disk_dqdbheader` 16 bytes: `dqdh_next_free` 0:4, `dqdh_prev_free` 4:4, `dqdh_entries` 8:2, pad 10:2, pad 12:4; entries start at byte 16, entry size 72 (`v2r1_disk_dqblk`) -> 14 entries (`(1024-16)/72`) | `quotaio_tree.h:22-30`; `quotaio_tree.c:45-49` |
| `v2r1_disk_dqblk` (72) | `dqb_id` 0:4, `dqb_pad` 4:4, `dqb_ihardlimit` 8:8, `dqb_isoftlimit` 16:8, `dqb_curinodes` 24:8, `dqb_bhardlimit` 32:8, `dqb_bsoftlimit` 40:8, `dqb_curspace` 48:8, `dqb_btime` 56:8, `dqb_itime` 64:8 | `quotaio_v2.h:54-67` |
| a fresh file | `v2_new_io` writes header + info with `dqi_blocks = QT_TREEOFF + 1 = 2`; inserting id 0 allocates tree blocks 2, 3, 4 (the root block 1 is passed in) and data block 5: **`dqi_blocks` 6, blocks 0..5** | `quotaio_v2.c:298-331`; `quotaio_tree.c:255-312,89-118` |
| free lists | `get_free_dqblk` takes `dqi_free_blk` when non-zero (next = its `dqdh_next_free`), else `dqi_blocks++` | `quotaio_tree.c:89-118`; kernel `quota_tree.c:115-146` |
| kernel read checks | magic must equal the type's magic, version `<=` 1; `dqi_blocks*1024 <= i_size`; `dqi_free_blk` and `dqi_free_entry` zero or in `(1, dqi_blocks)` | `quota_v2.c:78-84,164-183` |
| e2fsprogs read checks | big-endian magic swap -> "wrong endianness"; version 0 or 1; `dqi_blocks` vs file size; `dqi_free_blk`/`dqi_free_entry` `< dqi_blocks` | `quotaio_v2.c:212-231,261-290` |
| checksum | none | |

---

## 13. Base layouts

No `base_layout` line is in the inputs (62 lines: 23 `field_edit`, 39 `break`), so there is no per-base layout to give here; the bases
the records name are built by `mke2fs`, `debugfs write` and `e2fsck` and belong to those tools' traces. The debugfs-side facts
a base's layout depends on: where `write` puts the inode and the file (section 8, `traced`), what an extent root looks like after each
step (section 11), and the structure offsets above. Image size effects specific to debugfs commands: none (it never resizes; it
only reads `s_blocks_count`).

---

## 14. Traps (guards or defaults a build written from "what the option is for" would miss)

1. **Exit status is 0 on a failed command** (`-R` and `-f`). Check the output; verify with a read command afterwards. Section 1.
2. **`clri <ino>` clears only 128 bytes.** Inodes larger than 128 keep `i_extra_isize`, `i_crtime`, `i_projid`, the inline xattr area, and
   the checksum is recomputed (so the record is not all zero). Affects records that say "all bytes 0, size 256" (EXT4-QUOTA-010, EXT4-QUOTA-690).
   `copy_inode` copies the full record.
3. **`fallocate` makes unwritten, unzeroed extents** (`ee_len = 0x8000+n`), never extends an initialized extent, does not change
   `i_size`, and needs the end block (`fallocate f S E`). Affects EXT4-QUOTA-707 ("zero-filled block"), EXT4-INV-EXTENTS-018 (second form: leaf
   `ee_len 1`), and any record that expects an initialized extent. For a block-mapped file it zeroes.
4. **`set_bg`, `ssv` never recompute descriptor checksums**; only a session that dirties a bitmap does (and then for every non-UNINIT
   group). Add `set_bg <n> checksum calc`, or end the session with a bitmap-dirtying command. Affects EXT4-EXTENTS-010, EXT4-INV-EXTENTS-8100
   (free-count edits after `setb`) on metadata_csum / gdt_csum volumes.
5. **`setb`, `freeb`, `seti`, `freei` do not adjust any free count and `setb`/`freeb` on a BLOCK_UNINIT group is lost** (the bitmap of that
   group is not written). `ffb` may clear BLOCK_UNINIT as a side effect and then forces a bitmap rewrite. Groups other than 0 are
   BLOCK_UNINIT on a fresh `uninit_bg`/`metadata_csum` image (`csum.c:842-844`, `unobserved` for a given size). Affects every "choose a free block X" edit outside group 0
   (EXT4-EXTENTS-3250, -3251, -3252).
6. **Backups are not rewritten**: after any debugfs edit the backup superblocks and backup descriptor tables hold the pre-edit values
   (`MASTER_SB_ONLY`). Records that edit the superblock or a descriptor leave backups that disagree with the primary
   (visible to `e2fsck -b`, to a reader that falls back to a backup, and to redundancy-class cases).
7. **Primary superblock changes on every writing session** (`s_wtime`, `s_kbytes_written` when non-zero, checksum) even for an inode-only edit,
   so an "edit only field X" claim holds for the edited structure, not for the superblock. `SOURCE_DATE_EPOCH` / `E2FSPROGS_FAKE_TIME`
   make `s_wtime` reproducible; `s_kbytes_written` depends on bytes written.
8. **`sif` of a field beyond the inode record is silently dropped** on 128-byte inodes (`projid`, `extra_isize`, `crtime`). EXT4-QUOTA-3500
   needs `-I 256` (it states it).
9. **`zap_block` writes one repeated byte** (`-p` < 256) over `-l` bytes at `-o`, inside one block, and recomputes nothing. A multi-byte
   little-endian number needs one call per differing byte; a tail checksum needs an external calculation (rules section 3: a byte
   editor is a build method). With `-f` and a hole in the file it **zaps filesystem block 0**.
10. **A stale extent tail makes the later extent commands in the same debugfs session report `EXT2_ET_EXTENT_CSUM_INVALID`** when they descend into
    that block; run the byte-level edit as the last step, or use `-n`.
11. **A stale inode checksum blocks later `sif`/`clri`/`copy_inode`/`link` on that inode** ("Inode checksum does not match"), and a stale bitmap checksum
    makes debugfs fail to open ("while reading allocation bitmaps", then "Filesystem not open") unless `-n`.
12. **`feature` has no allowed mask and converts nothing**: `feature quota` makes a volume with the quota feature and no quota inode;
    `feature ^extent` leaves `EXTENTS_FL` inodes; toggling `metadata_csum` leaves all checksums of the old algorithm.
13. **`link` does not change `i_links_count`; `unlink` frees nothing; `seti` leaves descriptor/superblock free inode counts and `itable_unused` untouched.**
    Affects EXT4-QUOTA-010, EXT4-QUOTA-693 (the record notes the stale count).
14. **`write` picks `inline_data` before `extents`** when both features are on, writes the host file's permission bits, uid/gid 0, and skips
    all-zero blocks (holes), so a "sparse five-block file" needs five non-zero blocks and a "contiguous" file needs no zero block
    (`create_inode.c:462`).
15. **`split_node` has no depth limit and gives `eh_max` = `(blocksize-12)/12` (84 at 1 KiB, 340 at 4 KiB) to the new blocks**; a root with `eh_max` 4 stays 4.
    The allocation goal is the node's first physical block minus 1 (first free block at or above it, wrapping); the block is zeroed, then
    written with a valid tail on metadata_csum. `ext2fs_max_extent_depth` is 5 at 1 KiB and 4 at 4 KiB (section 12.1, formula
    `traced`, arithmetic and the checkers' use of it `assumed`): six splits exceed it at both sizes. `i_blocks` grows by one block per split;
    the new blocks' bitmap bits and the free counts are updated by the allocator (no manual `setb` needed on this path).
16. **`replace_node` leaves `ei_unused` 0, leaves bitmaps and `i_blocks` alone, ignores the write result**, and fixes no parent (a
    leaf extent lengthened over the next leaf's range has no matching `ei_block`: EXT4-INV-EXTENTS-015).
17. **`punch` and `fallocate` leave `i_size`.** `punch <f> a b` inside one extent splits it into two and frees blocks through the
    allocator (bitmap, descriptor count, superblock count, `i_blocks`), so only the extent list differs from what a raw edit would
    give (EXT4-INV-QUOTA-8160 expects exactly that).
18. **The quota fresh-file numbers in the records differ**: EXT4-QUOTA-707 says `dqi_blocks 5`, `i_size 5120`; EXT4-QUOTA-4000/-4001/-4261 say data block 5, root
    block 1, 4 tree levels (root + 3 index = blocks 1-4), i.e. `dqi_blocks 6`. The code gives 6 (section 12.4, `traced` for the insertion path;
    the resulting `i_size` is the written length, 6144 if block 5 is fully written, `quota_write_inode` size handling not followed: `assumed`).
19. **Quota blocks are 1 KiB at any filesystem block size**, so with a 4 KiB filesystem quota blocks 0-3 share filesystem logical block 0 (`zap_block -f <3> -o <N*1024 + k> ... 0`).
20. `extent_open` (and `fallocate`, `punch`, `bmap -a`) on an inode whose `i_block` is all zero builds an empty extent header and sets `EXTENTS_FL` in
    memory; the first library write stores it. A "no extent header" inode becomes an extent inode as a side effect.
21. `ssv free_blocks_count N` writes the high word (344:4) too, from the upper 32 bits of the value; a value above 2^32 on a volume without `64bit` still lands there.
22. `set_inode_field` times: use `@<seconds>` or `YYYYMMDD...`; a plain number such as `20240101` is read as a date, one such as `1700000000` falls back to seconds
    (`util.c:225-236`, `strptime` result `unobserved`).

---

## 15. `unobserved` for Phase 2

- Which group the first five free blocks of a given image fall in, and whether those groups are BLOCK_UNINIT (depends on image size, `flex_bg`, journal size).
- Final `i_size` of a fresh quota file and whether `quota_write_inode` leaves block 1 etc. unmapped (holes) (`mke2fs` trace).
- Exact physical placement of nodes allocated by `split_node` / `write` (allocator goal arithmetic is traced; free-space layout is not).
- Kernel read result of an unwritten quota block (`fallocate` output); `ext4_bread` handling of unwritten extents is a driver question.
- Sequencing of several commands inside one `-f` session (bitmaps are flushed once at the end; cached inode buffer vs `zap_block`).
- MMP start delay when the `mmp` feature is on.
