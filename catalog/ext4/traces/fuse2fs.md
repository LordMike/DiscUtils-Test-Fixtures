# Trace: fuse2fs (and e2fsdroid -s) builds, e2fsprogs v1.47.4

Sources read: `e2fsprogs` `v1.47.4` only (`linux` not needed: fuse2fs is user space and writes through libext2fs). Nothing was run.
Tree layout: only `misc/fuse2fs.c` exists at v1.47.4 (no `fuse4fs`). `misc/fuse2fs.1.in` exists (not read).
Marks: `traced` = followed in code; `assumed` = not followed (reason given); `unobserved` = code does not settle it (runtime, kernel, FUSE library).
Short names used below inside pointers' prose only: `fs.c` = `misc/fuse2fs.c`; every pointer is written in full.

## 0. What the inputs use

`inputs-fuse2fs.jsonl`: 19 build entries, all `build.by: writer`, no `recipe` lines, no `base_layout` lines (so section 12 has no base to describe; it
gives instead the layouts fuse2fs leaves for the forms the entries build).

| entry | writer | options | what it builds | sections |
|---|---|---|---|---|
| EXT4-EXTENTS-001 | fuse2fs | none | empty regular file, extents feature | 2, 3 |
| EXT4-EXTENTS-002 | fuse2fs | none | one contiguous run (<32769 blocks), regular file or directory; variants 2/3 extents in root, ee_len 1 | 3, 4, 5 |
| EXT4-EXTENTS-003 | fuse2fs | none | 8 blocks, 4 non-adjacent extents (punch or sparse write) | 5, 6, 7, 8 |
| EXT4-EXTENTS-004 | fuse2fs | none | 5 non-adjacent extents (root overflow, depth 1), block sizes 1024..65536 | 5, 6, 7, 8, 9 |
| EXT4-EXTENTS-005 | fuse2fs | none | more extents than one leaf (700 at 4096) | 6, 7 |
| EXT4-EXTENTS-006 | fuse2fs | none | 1021..1360 extents (3 full leaves .. 4 leaves) | 6 |
| EXT4-EXTENTS-007 | fuse2fs | none | >1360 extents (depth 2); depth 3 and 4 as variants | 6, 10 |
| EXT4-EXTENTS-009 / 010 | fuse2fs | none (`-b 1024` required by 010) | >4*84^3 and >4*84^4 extents (depth 4 / 5) | 6, 10 |
| EXT4-EXTENTS-011 | fuse2fs | none | exactly eh_max extents in first leaf plus one in a following leaf | 6 |
| EXT4-EXTENTS-012 | fuse2fs | none | leaf split by append or middle insert; fill levels one / half / other | 6 |
| EXT4-EXTENTS-013 | fuse2fs | none (`^metadata_csum` in image) | depth-1 tree without metadata_csum | 6, 11 |
| EXT4-EXTENTS-015 / 016 | fuse2fs | none (`64bit` in image) | file / leaf block past block 2^32 | 5, 6, 10a |
| EXT4-EXTENTS-017 / 018 | fuse2fs | none | 32768 / >=32769 contiguous blocks in one file | 5 |
| EXT4-EXTENTS-025 | fuse2fs | none | depth-1 tree, halves of one split extent in adjacent leaves | 6, 8 |
| EXT4-EXTENTS-026 | fuse2fs | none | depth-1 tree reduced to 1-3 extents, not collapsed | 8 |
| EXT4-EXTENTS-034 | e2fsdroid | `-s` (+`-f <dir>`, requires EXT4-SB-097) | two files / two blocks with identical content share a block | 13 |

fuse2fs is a mounted file system: every build is a sequence of POSIX calls from the host kernel into `op_*` (section 1). The image
itself is made by another tool (mke2fs); fuse2fs only opens an existing image. The `mke2fs.conf` defaults, image size class and block size
come from that tool and are not traced here; this trace states what fuse2fs does with whatever geometry it finds.

## 1. Operation map (FUSE operation table)

| POSIX call from the user | fuse op | pointer |
|---|---|---|
| open(O_CREAT) / creat / `touch` | `op_create` | e2fsprogs:misc/fuse2fs.c:3476 op_create; table e2fsprogs:misc/fuse2fs.c:4482 `.create` |
| mknod of a regular file | `op_mknod` returns -EINVAL (only chr/blk/fifo/sock accepted) | e2fsprogs:misc/fuse2fs.c:1316-1327 |
| mkdir | `op_mkdir` | e2fsprogs:misc/fuse2fs.c:1391 |
| write / pwrite | `op_write` | e2fsprogs:misc/fuse2fs.c:2805 |
| truncate / ftruncate / open(O_TRUNC) | `op_truncate` (FUSE 3: also for ftruncate), `fuse2fs_truncate` | e2fsprogs:misc/fuse2fs.c:2591 op_truncate, e2fsprogs:misc/fuse2fs.c:2543 fuse2fs_truncate, e2fsprogs:misc/fuse2fs.c:2720 |
| fallocate (modes 0, KEEP_SIZE, PUNCH_HOLE, ZERO_RANGE) | `op_fallocate` | e2fsprogs:misc/fuse2fs.c:4420 |
| close | `op_release` (flush no-sync if opened for write) | e2fsprogs:misc/fuse2fs.c:2878 |
| fsync | `op_fsync` (full `ext2fs_flush2`) | e2fsprogs:misc/fuse2fs.c:2907 |
| unmount | `op_destroy` | e2fsprogs:misc/fuse2fs.c:777 |

`op_fallocate` is compiled only when `FALLOC_FL_KEEP_SIZE` is defined (`SUPPORT_FALLOCATE`): e2fsprogs:misc/fuse2fs.c:176-181 and :4508-4510; and needs FUSE >= 2.9: e2fsprogs:misc/fuse2fs.c:4187.
Whether this holds in a given build (libc headers, libfuse version) is `unobserved`.

## 2. Mounting: `main`, `op_init`, `op_destroy`

**Path.** `main` (e2fsprogs:misc/fuse2fs.c:4680) -> `fuse_opt_parse` (:4695) -> `ext2fs_open2(device, "offset=N", flags, ...)` (:4774) -> `fuse2fs_check_support` (:4817)
-> journal handling (:4828-4859) -> bitmaps read (:4867-4876) -> superblock update + `ext2fs_flush2` (:4896-4907) -> `fuse_main` (:4953).
At unmount `op_destroy` (:777-828).

**Flags.** `EXT2_FLAG_64BITS | EXT2_FLAG_THREADS | EXT2_FLAG_EXCLUSIVE | EXT2_FLAG_RW` (:4688-4689); plus `EXT2_FLAG_DIRECT_IO` with `-o directio` (:4772-4773).
`EXT2_FLAG_SHARE_DUP` is never set by fuse2fs (traced: no occurrence in e2fsprogs:misc/fuse2fs.c), so fuse2fs never deduplicates blocks.

**Guards (all refuse the mount unless noted).**

| condition | effect | pointer |
|---|---|---|
| feature `quota` | refuse ("quotas not supported.") | e2fsprogs:misc/fuse2fs.c:751-754 |
| feature `verity` | refuse | e2fsprogs:misc/fuse2fs.c:755-758 |
| feature `encrypt` | refuse | e2fsprogs:misc/fuse2fs.c:759-762 |
| feature `casefold` | refuse | e2fsprogs:misc/fuse2fs.c:763-766 |
| `s_state & EXT2_ERROR_FS` | refuse | e2fsprogs:misc/fuse2fs.c:768-772 |
| feature `shared_blocks` | forced read-only (`ro=1`) | e2fsprogs:misc/fuse2fs.c:4825-4826 |
| `needs_recovery` and `-o norecovery`/`noload` | read-only, no replay | e2fsprogs:misc/fuse2fs.c:4829-4833 |
| `needs_recovery`, no norecovery, device opened read-only | refuse ("Cannot replay journal on read-only device.") | e2fsprogs:misc/fuse2fs.c:4834-4838 |
| `needs_recovery`, no norecovery, RW | replays journal (`ext2fs_run_ext3_journal`), re-checks support | e2fsprogs:misc/fuse2fs.c:4839-4852 |
| `has_journal`, no recovery needed | `ext2fs_check_ext3_journal`; failure refuses | e2fsprogs:misc/fuse2fs.c:4853-4859 |
| open EACCES/EPERM | retries read-only, sets `ro` | e2fsprogs:misc/fuse2fs.c:4776-4788 |
| `s_error_count != 0` | every write op returns -EROFS (`fs_writeable`) | e2fsprogs:misc/fuse2fs.c:608-611, e2fsprogs:misc/fuse2fs.c:2825-2828, e2fsprogs:misc/fuse2fs.c:4434-4437 |
| image has no `lockfile` option | no lock | e2fsprogs:misc/fuse2fs.c:4734-4766 (only with `-o lockfile=`) |

Other features are not checked: `extent`, `64bit`, `flex_bg`, `bigalloc`, `inline_data`, `metadata_csum`, `huge_file`, `sparse_super2` all mount.
A journal is never used: with `has_journal` and RW fuse2fs prints "does not support using the journal" (:4862-4866); no transaction is
written, the jbd2 superblock is not touched (traced: no journal write in e2fsprogs:misc/fuse2fs.c apart from replay at :4841).

**Defaults.** Disk cache: `default_cache_size` = min(32 MiB, RAM/20) (:4659-4678), applied as `cache_blocks=` (:4799-4814). No mke2fs.conf use: fuse2fs reads
no profile. Default FUSE mount options (unless `-o no_default_opts`): `-okernel_cache,subtype=<ext2|ext3|ext4 from argv0 else ext4>,fsname=<device>,attr_timeout=0` plus
`FUSE_PLATFORM_OPTS` (:4913-4918, :4641-4656). `-o kernel` adds `allow_other,default_permissions,suid,dev` and forces ACLs (:4932-4940).

**Writes at mount.** If RW: `s_mnt_count++`, `s_mtime = now`, `s_state &= ~EXT2_VALID_FS`, `ext2fs_flush2(fs, 0)` (e2fsprogs:misc/fuse2fs.c:4896-4907).
`ext2fs_flush2` stamps `s_wtime` and writes the primary superblock and group descriptors (e2fsprogs:lib/ext2fs/closefs.c:304); backups are written unless
`EXT2_FLAG_MASTER_SB_ONLY`/`SUPER_ONLY` is set (e2fsprogs:lib/ext2fs/closefs.c:390-399); fuse2fs sets neither flag at open (flags above), so backup superblocks
and backup descriptors are rewritten at every flush (`traced` for flags; `assumed` that SUPER_ONLY is not set later by the `s_kbytes_written` branch, closefs.c:496-506 not followed in detail).
At unmount (`op_destroy`): `s_state |= EXT2_VALID_FS` (plus `ERROR_FS` if `s_error_count`), `ext2fs_set_gdt_csum`, `ext2fs_flush2(fs, 0)` (:793-805).
`ext2fs_set_gdt_csum` (only with `gdt_csum`/`metadata_csum`): sets `BLOCK_UNINIT` on every non-last group whose free-block count equals `s_blocks_per_group`;
sets `INODE_UNINIT` + `itable_unused = s_inodes_per_group` on groups with all inodes free; otherwise clears `INODE_UNINIT` and sets `bg_itable_unused` from the last used inode
(e2fsprogs:lib/ext2fs/csum.c:823-870). After a clean unmount the image is therefore not guaranteed to keep the mke2fs flag values (`traced`).
An unclean end (process killed, no `op_destroy`) leaves `s_state` without `VALID_FS` and the bitmaps/descriptors as last flushed (`unobserved`: when `op_release` flushes).

**Parameter rules (options table, e2fsprogs:misc/fuse2fs.c:4541-4570).** Accepted by fuse2fs itself: `ro`, `rw`, `errors=panic`, `minixdf`, `bsddf`, `fakeroot`,
`fuse2fs_debug`, `no_default_opts`, `norecovery`, `noload`, `offset=N`, `kernel`, `directio`, `acl`, `noacl`, `lockfile=F`, `cache_size=N[KMG]` (1 block..INT32_MAX bytes,
:4585-4593). Ignored silently: `user_xattr`, `noblock_validity`, `nodelalloc`. Everything else goes to libfuse. `FUSE2FS_ALLOC_ALL_BLOCKS` (environment) disables the
reserve guard of `fs_can_allocate` (:4728-4732, :594-595). Environment `FUSE2FS_LOGFILE` redirects stdout/stderr (:922-927).
No option controls extents, block allocation policy or extent merging. `-o ro` makes every build impossible (write ops return -EROFS or libfuse rejects).

## 3. Empty regular file: `op_create` (EXT4-EXTENTS-001)

**Path.** `op_create` -> `fs_can_allocate(ff, 1)` -> `ext2fs_namei(parent)` -> `check_inum_access` -> `ext2fs_new_inode` -> `ext2fs_link` -> inode built in memory
-> `ext2fs_extent_open2` (when `extents` feature) -> `ext2fs_write_new_inode` -> `fuse2fs_write_inode` -> `ext2fs_inode_alloc_stats2` -> `__op_open`.
Pointers: e2fsprogs:misc/fuse2fs.c:3508, :3513, :3520, :3532, :3540, :3551-3570, :3572, :3580, :3586, :3593.

**Guards.**
- `fs_can_allocate(ff, 1)` (e2fsprogs:misc/fuse2fs.c:581-606): refuses (-ENOSPC) unless `free_blocks > r_blocks` (if `s_r_blocks_count == 0`, then 10 % of `blocks_count`) `+ num`. Needs at least that much free space even for an inode-only create.
- Parent permission check `A_OK|W_OK` (:3520) unless `fakeroot`/uid 0 (:613-618).
- `ext2fs_new_inode(fs, parent, mode, 0, &child)`: first free inode from the first inode of the parent's group, wrapping; never below `EXT2_FIRST_INODE` (e2fsprogs:lib/ext2fs/alloc.c:88-141).
- With the `extent` feature the inode gets an empty extent root: `i_flags &= ~EXTENTS_FL` then `ext2fs_extent_open2` finds all-zero `i_block`, writes header magic 0xF30A,
  `eh_entries=0`, `eh_max=4`, `eh_depth=0`, and sets `EXTENTS_FL` (e2fsprogs:lib/ext2fs/extent.c:250-263). Without the `extent` feature nothing is set: block-mapped file.
- `inline_data` is NOT honoured for regular files: `op_create` never sets `EXT4_INLINE_DATA_FL` (traced: no such assignment in :3476-3601). With `inline_data` + `extent` the file is extent-mapped (contrast e2fsdroid, section 13).

**Writes (traced).** Dirent: `ext2fs_link(..., EXT2_FT_REG_FILE | EXT2FS_LINK_EXPAND)` (:3540-3541). Inode: `i_mode` = kernel mode, `i_links_count=1`, `i_extra_isize = 32`
(`sizeof(struct ext2_inode_large)` 160 - 128; struct at e2fsprogs:lib/ext2fs/ext2_fs.h:452-504), uid/gid (gid from parent when parent has setgid), generation `ff->next_generation++` (random start, :4910),
atime/ctime/mtime(+extra)/crtime(+extra) = now, `i_version` incremented (e2fsprogs:misc/fuse2fs.c:443-453, :430-441). `ext2fs_write_new_inode` (e2fsprogs:lib/ext2fs/inode.c:1038-1074) sets
`i_extra_isize` and `i_crtime` in the on-disk copy; the later `fuse2fs_write_inode` writes the 160-byte structure again (:3580). No blocks allocated; `i_size=0`, `i_blocks=0`.
Inode bitmap bit, `bg_free_inodes_count`, `bg_used_dirs_count` (dirs only), `INODE_UNINIT` cleared, `bg_itable_unused` lowered, `s_free_inodes_count` (e2fsprogs:lib/ext2fs/alloc_stats.c:20-54).

**Inode size.** With 128-byte inodes (`mke2fs -I 128`) the large-inode fields do not exist: `EXT4_FITS_IN_INODE` is false, so `*_extra`, `crtime`, `i_version_hi` are skipped
(e2fsprogs:misc/fuse2fs.c:314-318, :359-380); `i_extra_isize` is truncated away by `ext2fs_write_inode2` (copies `min(bufsize, inode_size)`, e2fsprogs:lib/ext2fs/inode.c:949). The EXTENTS_FL/root header still fit in `i_block`.

**Result for EXTENTS-001.** Inode: `i_flags` has `EXT4_EXTENTS_FL` (0x80000), `i_block` = header only (12 bytes) `0A F3 00 00 04 00 00 00 00 00 00 00` then 48 zero bytes (`traced`: header fields at extent.c:256-262; `eh_generation` stays 0 from the zeroed `i_block`).
Requires only: image with `extent`. `touch` is enough, no data. (`unobserved`: kernel may call `mknod`+`open` instead of `create` only if create returns ENOSYS; this version implements create.)

## 4. Directory: `op_mkdir` (EXT4-EXTENTS-002 directory variant)

**Path.** `op_mkdir` -> `fs_can_allocate(ff, 1)` -> `ext2fs_mkdir2(fs, parent, 0, 0, EXT2FS_LINK_EXPAND, name, NULL)` -> inode fixup (uid/gid/mode/generation/times) -> dir-block checksum rewrite when `metadata_csum`.
Pointers: e2fsprogs:misc/fuse2fs.c:1425, :1447, :1459-1486, :1488-1503; e2fsprogs:lib/ext2fs/mkdir.c:40-202.

**Guards / defaults.**
- `inline_data` feature set and `ino >= EXT2_FIRST_INO`: the directory is created inline (`EXT4_INLINE_DATA_FL`, `i_size = 60`, no data block, no extent root) (e2fsprogs:lib/ext2fs/mkdir.c:54-56, :86-88, :109-111). A directory with an extent tree needs an image without `inline_data`.
- Data block goal: `ext2fs_new_block2(fs, ext2fs_find_inode_goal(fs, ino, &inode(empty), 0), NULL, &blk)` (mkdir.c:75-78). With an empty inode `find_inode_goal` returns the first block of the inode's group, rounded down to the flex group when `s_log_groups_per_flex` != 0 (e2fsprogs:lib/ext2fs/alloc.c:381-387); the block is the first free block at or after that.
- With `extent`: `EXTENTS_FL` set, then `ext2fs_extent_set_bmap(handle, 0, blk, 0)` on the empty root: exactly one extent `ee_block=0, ee_len=1, ee_start=blk` (mkdir.c:113-114, :139-147; empty-tree special case e2fsprogs:lib/ext2fs/extent.c:1315-1318). `i_size = blocksize`, `i_blocks = 1 block`, `i_links_count = 2`.
- Without `extent`: `i_block[0] = blk`.
- `op_mkdir` then rewrites uid/gid, `i_mode = S_IFDIR | (mode & ~S_ISUID)` (+S_ISGID if parent has it), generation, times, and rewrites the dir block so its checksum (seeded by generation) is right (:1474-1503). Skipped when `EXT4_INLINE_DATA_FL` or no `metadata_csum` (:1489-1491).

**Variant "extents in the root = 2 or 3"** (EXTENTS-002): not producible by a plain mkdir (always one extent). More extents in a directory need a directory that grows: `ext2fs_link` with `EXT2FS_LINK_EXPAND` adds directory blocks (not traced: dir expand path, `ext2fs_expand_dir` not read). Mark `assumed`. A regular file is the traced route (sections 5-7).

## 5. Data write path (EXTENTS-002, 017, 018, and every sparse build)

**Path.** `op_write` (e2fsprogs:misc/fuse2fs.c:2805) -> `ext2fs_file_open(ino, open_flags)` (:2835) -> `ext2fs_file_llseek` (:2841) -> `ext2fs_file_write` (e2fsprogs:lib/ext2fs/fileio.c:418) -> per block:
`sync_buffer_position` (:183) -> `load_buffer` (:208) -> `ext2fs_bmap2(..., BMAP_ALLOC, lblk)` (:492) -> `extent_bmap` (e2fsprogs:lib/ext2fs/bmap.c:203) -> `ext2fs_alloc_block3` (e2fsprogs:lib/ext2fs/alloc.c:225)
-> `ext2fs_extent_set_bmap` (e2fsprogs:lib/ext2fs/extent.c:1266). Then `ext2fs_file_flush` + close (:2853, :2861), then `update_mtime`.

**Guards.**
- `fs_writeable` (:2825); `fs_can_allocate(ff, ceil(len/bs))` per `write` call: refused with -ENOSPC if the call alone is larger than the volume or free space does not exceed `r_blocks` (10 % default when `s_r_blocks_count==0`) plus the call length (e2fsprogs:misc/fuse2fs.c:2830, :581-606). It counts only the data blocks of this call.
- Blocks past `2^32-2`, and for block-mapped files past the 12+ind+dind+tind limit, return `EXT2_ET_FILE_TOO_BIG` (e2fsprogs:lib/ext2fs/bmap.c:280-300, :336-337).
- Inline-data inodes take the inline route (`ext2fs_file_write_inline_data`, e2fsprogs:lib/ext2fs/fileio.c:435-442) and are expanded when they outgrow `i_block`+EA; not reached for files created by `op_create` (section 3).
- No zero-block skipping: every block of every `write` is allocated, including all-zero blocks (traced: `load_buffer` + `BMAP_ALLOC` unconditional, fileio.c:445-519). Holes appear only where no `write` covers a block (seek, `truncate` growth, punch).
- `EXT2_FLAG_SHARE_DUP` unset: no dedup (fileio.c:471).

**Allocation goal (the load-bearing rule).** In `extent_bmap` the goal is `phys(lblk-1)` when `lblk-1` is mapped; otherwise the inner lookup returns 0 with no error, and `ext2fs_find_inode_goal` is used ONLY on an error return (e2fsprogs:lib/ext2fs/bmap.c:248-251):
```
retval = extent_bmap(..., block-1, ..., &blk64);   /* flags 0: unmapped -> retval 0, blk64 stays 0 */
if (retval) blk64 = ext2fs_find_inode_goal(...);
ext2fs_alloc_block3(fs, blk64, ...)
```
`ext2fs_new_block3` turns goal 0 (or `>= blocks_count`) into `s_first_data_block` and returns the first zero bit of the block bitmap at or after it, wrapping once (e2fsprogs:lib/ext2fs/alloc.c:184-192).
Consequences (`traced`):
- First block of a file, or any block whose predecessor is a hole: the lowest free block of the whole volume, wherever the inode or its directory lives. Not the inode's group.
- Block `n` after mapped block `n-1`: first free block after `phys(n-1)` (`phys(n-1)+1` when free, so a sequential write is physically contiguous unless a used block intervenes).
- Writes with holes between them (blocks 0,2,4,6,8): `phys(0)=F`, `phys(2)=F+1`, `phys(4)=F+2`... physically adjacent but logically separated: set_bmap sees `logical != e_lblk+e_len`, so each is its own extent (merge tests below).
- Reverse-order writes do not merge either (block 6 gets F, block 4 gets F+1: the "prepend" test needs `physical == e_pblk-1`).
- Cluster-aligned for `bigalloc` (`blk64 &= ~CLUSTER_MASK`, bmap.c:260-261); not traced further.

**Merge rules in `ext2fs_extent_set_bmap`** for an unmapped block (e2fsprogs:lib/ext2fs/extent.c:1400-1441), `max_len = EXT_INIT_MAX_LEN = 32768` (e2fsprogs:lib/ext2fs/ext3_extents.h:99):
1. append to the extent before it: `logical == e_lblk+e_len && physical == e_pblk+e_len && same uninit state && e_len < max_len-1` -> `e_len++`;
2. prepend to the extent holding the hint: `logical == e_lblk-1 && physical == e_pblk-1 && ... e_len < max_len-1`;
3. prepend to the next leaf extent (same test with `next_extent`);
4. otherwise insert a new 1-block extent (`INSERT_AFTER`, or before when `logical < e_lblk`), then `ext2fs_extent_fix_parents`.
Because of `e_len < max_len-1` an initialized extent built by writes tops out at **32767** blocks, never 32768: when `e_len == 32767` the next contiguous block starts a new 1-block extent, which later blocks then extend.
A 32768-block contiguous write therefore gives extents (32767, 1); 32769 blocks give (32767, 2) (`traced`: extent.c:1407, :1413, :1422).
EXTENTS-017 (one extent of ee_len 32768) cannot be produced by `write`; the 32768 boundary is not reachable from this path. EXTENTS-018 needs only >=32769 blocks and gives several extents.
The `fallocate` path produces only unwritten extents, max 32767 (section 9), so it cannot make `ee_len = 32768` either (`traced`).

**Inode updates per allocated block.** `ext2fs_bmap2` adds `i_blocks` (blocksize/512 per block) and writes the inode when `blocks_alloc` > 0 (bmap.c:477-480); `extent_bmap` re-reads the inode after set_bmap (:270-273). `i_size` is extended in `ext2fs_file_write` when `pos > i_size` (fileio.c:528-535) after the loop, i.e. once per `write` call.
`ext2fs_alloc_block3` zero-fills the new block, then the data block is overwritten at flush (alloc.c:251-257; fileio.c:170).

**What arrives per `write` is the host kernel's choice** (`unobserved`): sizes of FUSE write requests (max_write), page-size splitting when the fs block is smaller than the host page, ordering of writeback. With the default `kernel_cache` and no `writeback_cache`, writes are sent as the application issues them (assumed, libfuse/kernel not traced). Block sizes larger than the host page (16384..65536) work in user space (no kernel block-size limit applies); mke2fs must create such an image first.

## 6. Extent tree growth (EXTENTS-003..013, 025, depth variants)

**Capacity facts (traced).** Root in the inode: `eh_max = (60-12)/12 = 4` entries (e2fsprogs:lib/ext2fs/extent.c:259-261). Leaf or index block: `eh_max = (bs-12)/12`
(e2fsprogs:lib/ext2fs/extent.c:1062-1065 for new nodes), the 12-byte tail slot at offset `12 + 12*eh_max` holds the csum (e2fsprogs:lib/ext2fs/csum.c:468-469):

| block size | eh_max | tail offset | spare bytes after tail slot |
|---|---|---|---|
| 1024 | 84 | 1020 | 0 (tail is 4 bytes: offsets 1020-1023) |
| 2048 | 169 | 2040 | 4 |
| 4096 | 340 | 4092 | 0 |
| 8192 | 681 | 8184 | 4 |
| 16384 | 1364 | 16380 | 0 |
| 32768 | 2729 | 32760 | 4 |
| 65536 | 5460 | 65532 | 0 |

(Computed from the formula; 4096 and 1024 agree with the record texts, 340 and 84.)

**Insert path.** `ext2fs_extent_insert` (extent.c:1168): if `entries >= max_entries` -> `extent_node_split(handle, expand_allowed=1)` (:1199) unless `INSERT_NOSPLIT`. set_bmap uses flags 0 or `INSERT_AFTER` only, so it always splits.

**`extent_node_split` rules** (e2fsprogs:lib/ext2fs/extent.c:906-1161):
- New block goal: `first_entry_pblk - cluster_ratio` of the node being split (leaf: first extent's `ee_start`; index: first `ei_leaf`), via `ext2fs_alloc_block2` -> first free block at or after that (:948-965, :1044-1048). The new leaf lands just before the file's first data block when that block is free, otherwise at the first free block after it.
- Parent full (`entries >= max_entries` one level up): split the parent first (recursively; for the root this raises depth by one) (:967-989).
- Root (`level == 0`): ALL root entries are moved into one new block; root keeps 1 index entry, `eh_depth++` (:1008-1012, :1089-1099, :1112-1121). The leaf is a 4-entry leaf at that moment; the pending insert then lands in it (5 entries).
- Non-root: `no_balance = expand_allowed ? splitting_at_eof(handle, path) : 0` (:1002). `splitting_at_eof` is true when the current entry is the last one at its level and at every level above (extent.c:883-899). Then `tocopy = 1` (only the last entry moves); else `tocopy = entries/2` (:1016-1021).
- New node header copied from the old (`eh_depth` preserved), `eh_entries = tocopy`, `eh_max = (bs-12)/12`, checksum set with `ext2fs_extent_block_csum_set` (:1059-1076). Then the old node's count is lowered, parent index inserted `INSERT_AFTER`, `i_blocks` +1 block, inode written (:1101-1153).
- No depth limit is enforced anywhere in split (traced: no check in extent.c; `ext2fs_max_extent_depth` at :1746 is only a query used by e2fsck).

**Resulting shapes for a sequential append of single-block extents (writes 0,2,4,... or punches), 4096-byte blocks (traced by following the rules above; `unobserved` until built):**

| extents in file | shape |
|---|---|
| 1..4 | depth 0, all in the inode root |
| 5 | root split: depth 1, one leaf of 5 entries; root = 1 index |
| 6..340 | depth 1, one leaf, filling to 340 |
| 341 | leaf split at EOF: `tocopy=1`: leaf 1 keeps 339, leaf 2 gets the 340th extent, then the new 341st is inserted after it: leaf 2 has 2 entries |
| 341..679 | two leaves; leaf 1 stays at 339 |
| 680 | leaf 2 (340) splits: 339 + 2 (leaf 3 has 2) |
| up to 1357 | depth 1, root has up to 4 index entries (leaves 339, 339, 339, up to 340) |
| 1358 | 4th leaf full and a 5th leaf needed but root has 4 index entries: root splits first (depth 2), then the leaf split proceeds |
Sequential append therefore leaves every leaf but the last at **eh_max-1** entries and the newest leaf with 2..eh_max. A leaf holding exactly 1 entry does not arise from an append split (the inserted extent joins the moved one); it can only arise from other operations (a punch emptying a leaf to one entry).
The record thresholds "1021" and "1360" (3 and 4 full leaves) do not hold for fuse2fs appends: depth 1 ends at 1357 extents (4096), depth 2 starts at 1358. Same arithmetic for other block sizes: depth 1 maximum = `3*(eh_max-1) + eh_max` = `4*eh_max - 3`.
Middle inserts split in half (`tocopy = entries/2`), leaving half-full leaves: this is the route to "half full" and "any other count" (EXTENTS-012).

**Depth growth beyond 2.** Index nodes also split with `no_balance` when appending (same function), so a depth-3 tree starts earlier than `4*eh_max^2`: the 5th level-1 node is not needed until the root's 4 slots hold 4 level-1 nodes of `eh_max-1` entries each (appends). Exact thresholds `unobserved`; the code has no cap, so depth 3, 4, 5 are reachable in principle. Cost: at 1024-byte blocks depth 5 (EXTENTS-010) needs > 4*84^4 = 199,148,544 extents (> 199 M data blocks plus > 2.3 M leaf blocks, about 190 GiB of data) and logical offsets up to 2*that (4.0e8 < 2^32-1, within `ext2fs_file_block_offset_too_big`, bmap.c:287). Feasibility of that run time through FUSE is `unobserved`.

**Checksums.** With `metadata_csum` every new or rewritten non-root node gets `et_checksum = crc32c(csum_seed, inode_number_le32, i_generation_le32, node[0 .. 12+12*eh_max))` stored at offset `12+12*eh_max` (e2fsprogs:lib/ext2fs/csum.c:477-500, :524-543, `update_path` e2fsprogs:lib/ext2fs/extent.c:589-616). The inode's `i_generation` is read at call time: ok because `op_create` fixes the generation before any data is written (:3578). Root (in inode) has no own checksum; the inode checksum covers it.
Without `metadata_csum` the tail is not written (`ext2fs_extent_block_csum_set` returns 0, csum.c:531-532); header and entries are identical; the 4 tail bytes stay zero (the block was zero-filled by `ext2fs_alloc_block2`).

**Header/entry layout (traced, e2fsprogs:lib/ext2fs/ext3_extents.h:36-66).** Header 12 bytes: `eh_magic` u16 (0xF30A) @0, `eh_entries` u16 @2, `eh_max` u16 @4, `eh_depth` u16 @6, `eh_generation` u32 @8.
Leaf entry 12 bytes: `ee_block` u32 @0, `ee_len` u16 @4 (> 32768 means unwritten, `ee_len - 32768` blocks), `ee_start_hi` u16 @6, `ee_start` u32 @8. Index entry 12 bytes: `ei_block` u32 @0, `ei_leaf` u32 @4, `ei_leaf_hi` u16 @8, `ei_unused` u16 @10.
In the inode the root starts at `i_block` = inode offset 0x28 (e2fsprogs:lib/ext2fs/ext2_fs.h:472, `/*28*/`), so entry `k` is at inode offset `0x28 + 12 + 12k`.

**EXTENTS-025 (adjacent halves of one split extent in adjacent leaves).** Reachable only if a leaf boundary falls inside what was one extent: `set_bmap` and `punch` split extents only by inserting a new extent after the current one (:1594-1609; e2fsprogs:lib/ext2fs/punch.c:354-367), and a leaf split puts the split point between entries, never inside one. A logically and physically contiguous pair of extents in neighbouring leaves arises when an extent hits 32767 (merge cap above) and the next block's extent lands as the first entry of the next leaf, or after a punch that splits an extent exactly at a leaf boundary. Which of these happens is `unobserved`; the first is constructible by the 32767 cap with a leaf already full at that point.

## 7. Sparse files, `truncate`, holes

**Growing with truncate.** `op_truncate` -> `fuse2fs_truncate` -> `ext2fs_file_open` + `ext2fs_file_set_size2(new_size)` (e2fsprogs:misc/fuse2fs.c:2551-2566; e2fsprogs:lib/ext2fs/fileio.c:652-688):
- sets `i_size` (error `EXT2_ET_FILE_TOO_BIG` if the last block index is >= 2^32-1 or beyond the block-map limit, fileio.c:660-662);
- zeroes the tail of the last partial block (`ext2fs_file_zero_past_offset`, fileio.c:602-646) only if that block is mapped and not unwritten;
- no blocks are allocated: growth makes a hole. Truncating to `<` size punches `[ceil(size/bs), ~0]` (fileio.c:683-687).
- Truncate to the *same* size also punches everything past EOF (`fuse2fs_punch_posteof`, fuse2fs.c:2585-2586, :2519-2541): this removes unwritten extents past EOF.
- **Trap:** `op_truncate` ends with `return err;` where `err` is the last `ext2fs_namei` result (0), not `ret` (e2fsprogs:misc/fuse2fs.c:2607-2628). Permission or I/O failures from `check_inum_access`/`fuse2fs_truncate` are dropped: the user sees success. A build script must check the result by re-reading the file.

**Hole-making by writes.** A build such as "write blocks 0, 2, 4, 6" uses `pwrite` at offsets `k*bs` of `bs` bytes (or `dd seek=`/`conv=notrunc`). Non-written blocks stay unmapped.
Do not use tools that write zeros: all-zero writes allocate (section 5). `cp --sparse=auto` of a sparse host file seeks over holes (host behaviour, `unobserved`).

**Physical layout of those builds.** Because allocation takes the lowest free block when the predecessor is unmapped (section 5), data blocks of non-adjacent logical blocks are physically adjacent: for blocks 0,2,4,6 the physical blocks are consecutive. That does not merge extents (merge needs logical adjacency). The extent tree is: `[0,1)->F`, `[2,3)->F+1`, `[4,5)->F+2`, `[6,7)->F+3` (assuming nothing else used F..F+3 in between: another file allocating between two writes would shift later blocks).

**Dense-then-punch builds** (as in EXTENTS-003 "punch every second block"): section 8.

## 8. Punch, truncate shrink: `ext2fs_punch` (EXTENTS-003/004/025/026)

**Path.** `fallocate(fd, FALLOC_FL_PUNCH_HOLE|FALLOC_FL_KEEP_SIZE, off, len)` -> `op_fallocate` -> `punch_helper` -> (`clean_block_edge` / `clean_block_middle`) -> `ext2fs_punch(fs, ino, inode, NULL, start, end-1)` -> `ext2fs_punch_extent` -> `ext2fs_extent_insert` / `replace` / `delete` + `punch_extent_blocks`.
Pointers: e2fsprogs:misc/fuse2fs.c:4420-4448, :4324-4408; e2fsprogs:lib/ext2fs/punch.c:489-521, :273-458, :201-271.

**Guards.**
- `punch_helper` returns -EINVAL unless `FALLOC_FL_KEEP_SIZE` is set (:4343-4345) (`fallocate -p` sets both; a bare `PUNCH_HOLE` is refused by the kernel anyway).
- Unknown mode bits -> -EOPNOTSUPP (:4429-4431). `ZERO_RANGE` on a block-mapped file -> -EOPNOTSUPP (:4369-4370).
- Range arithmetic: `start = ceil(off/bs)`, `end = floor((off+len)/bs)`; only whole blocks are unmapped, `[start, end-1]`, and only if `start < end` (:4353-4354, :4392-4397). Partial edge blocks are zeroed in place, not unmapped (`clean_block_edge`, `clean_block_middle`; both skip unmapped/unwritten blocks, :4253-4322). An unaligned or sub-block punch leaves the extent tree unchanged.
- No `fs_can_allocate` check on punch (but splitting an extent may need a new leaf block when the root or leaf is full: `ext2fs_extent_insert` allocates without the reserve guard; ENOSPC then comes from libext2fs).
- Block-mapped inodes use `ext2fs_punch_ind` (not traced; all inputs are extent-mapped).

**Extent edits (traced, punch.c:314-388):** punch covers the first part of an extent -> extent start moves; covers the tail -> `ee_len` shrinks; covers the whole extent -> entry deleted; covers a middle part -> the extent is split by inserting `[end+1, next)` after the shortened extent (`INSERT_AFTER`, :349-382).
Each affected extent's blocks are freed with `ext2fs_block_alloc_stats2(..., -1)` and `i_blocks` is reduced by the total at the end (:216-221, :454). Unwritten flag is carried to the split-off piece (`newex.e_flags = extent.e_flags`, :358).
Single-block punches at blocks 1, 3, 5, 7 of a contiguous 8- or 9-block file give extents at 0, 2, 4, 6 (+8 for nine blocks): the 5th extent of a 9-block file triggers the root split of section 6 during the punch. Punching in ascending order inserts after the current extent each time (`splitting_at_eof` is true when the split piece is the last extent: then `tocopy=1`).
Punching from the last block downwards instead inserts in the middle of the extent list only for the middle cases; the resulting leaf contents are the same extents, but split points differ (`unobserved`).

**No collapse (EXTENTS-026).** After deletions `ext2fs_extent_delete` keeps the tree shape: an emptied leaf block is removed from its parent and freed; when the root has no entries `eh_depth` is reset to 0 (e2fsprogs:lib/ext2fs/extent.c:1680-1710). Nothing moves a leaf's 1-3 remaining extents back into the inode (traced: no such code in punch.c or extent.c). So punching a 5-extent depth-1 file to 1-3 extents leaves depth 1 with a 1-3-entry leaf (the form EXTENTS-026 names). Leaf not emptied -> not freed. Truncate (`ext2fs_punch(..., ~0ULL)`) frees leaves wholly beyond the cut the same way.

**Truncate shrink path.** `ext2fs_file_set_size2` calls `ext2fs_punch(fs, ino, inode, 0, truncate_block, ~0ULL)` (e2fsprogs:lib/ext2fs/fileio.c:686) -> same function. `i_size` is lowered first (fileio.c:669), so an interrupted truncate would leave size < mapped blocks (`unobserved`: not an input).

## 9. fallocate modes (not named by an input, but the option fuse2fs offers for "preallocate")

`fallocate_helper` (e2fsprogs:misc/fuse2fs.c:4189-4251): refuses block-mapped files (-EOPNOTSUPP, :4218-4220); calls `ext2fs_fallocate(fs, flags, ino, inode, ~0ULL, start, len)` with `flags = EXT2_FALLOCATE_INIT_BEYOND_EOF` unless `FALLOC_FL_KEEP_SIZE` (then 0) (:4223-4227). Neither `FORCE_INIT` nor `ZERO_BLOCKS` is passed, so new extents are **unwritten** (`EXT2_EXTENT_FLAGS_UNINIT`) of at most `EXT_UNINIT_MAX_LEN = 32767` blocks (e2fsprogs:lib/ext2fs/fallocate.c:605-612; e2fsprogs:lib/ext2fs/ext3_extents.h:100). `ENOSPC`-like `EXT2_ET_BLOCK_ALLOC_FAIL` is swallowed (:4228). `i_size` is raised unless KEEP_SIZE (:4232-4240).
Goal: with no extent yet, first free block at or after `ext2fs_find_inode_goal` (the inode's group start) plus `start` (e2fsprogs:lib/ext2fs/fallocate.c:700-710); with an extent present, adjacent to it. So `fallocate` allocates near the inode's group, unlike `write` (section 5). Extents allocated by `fallocate` merge with an existing unwritten neighbour only (`try_left` fillable = 0 for initialized, fallocate.c:338-343).
`FALLOC_FL_ZERO_RANGE` = punch then fallocate, giving unwritten extents (:4410-4418). Mixed initialized/unwritten forms are therefore available through fuse2fs, but no input uses them.

## 10. Volumes with more than 2^32 blocks (EXTENTS-015/016) and 64-bit physical blocks

**What fuse2fs needs.** `EXT2_FLAG_64BITS` is always set (:4688), so a `64bit` image opens with 64-bit block numbers; extent entries store `ee_start_hi` (16 bits) and `ee_start`, `ei_leaf_hi` + `ei_leaf` (e2fsprogs:lib/ext2fs/extent.c:858-860, :874-875): block numbers past 2^48 are not representable.
**Allocation does not follow the inode** (section 5): data goal is 0 unless the previous logical block is mapped. A file in a directory located in a group past block 2^32 still gets its first data block from the lowest free block of the volume. EXTENTS-015's "allocation goal lies in a block group past 2^32" is therefore reached only if no free block exists below 2^32 (the lower groups are full) or if the file's earlier block is already mapped past 2^32.
Ways to satisfy that with this tool (code-implied, `unobserved`): fill all lower free blocks first (large files or an image whose lower region is marked used), or format so that the lower groups hold no free blocks (not an mke2fs option in this trace).
**Leaf blocks (EXTENTS-016)** are allocated at the first free block at or after `first_extent_pblk - 1` (section 6). If the file's data lies past 2^32 the leaf follows it; the leaf is past 2^32 only when its first extent is. If the free space is exhausted past the goal the search wraps to `s_first_data_block` once (alloc.c:190-192).
**Guards:** `fs_can_allocate`: free blocks must exceed the 5 % (mke2fs default `s_r_blocks_count`) reserve (or 10 % when it is 0) plus the request (:597-605); fine on a large volume.
**Memory/time:** `ext2fs_read_block_bitmap` for the whole volume at mount (:4872) - for a >16 TiB image with 4096-byte blocks the in-memory bitmap is rb-tree based and the read touches every group descriptor and bitmap (BLOCK_UNINIT groups are synthesised, e2fsprogs:lib/ext2fs/alloc.c:42-55 comment); run time and RAM `unobserved`.
`ee_len`: unaffected. e2fsck side not part of this trace.

## 11. Image without `metadata_csum` (EXTENTS-013)

fuse2fs has no code depending on the image being created with a particular profile; with `^metadata_csum` `ext2fs_extent_block_csum_set` is a no-op (csum.c:531-532), inode checksums (`ext2fs_inode_csum_set`, written inside `ext2fs_write_inode2`, inode.c:960-962) are skipped when the feature is off (traced for the call, `assumed` for the body: csum.c:694 not read), and `op_mkdir` skips the dir-block rewrite (:1489-1491). `uninit_bg`/`gdt_csum` may still be on: group-descriptor checksums are then crc16 not crc32c and `ext2fs_set_gdt_csum` still runs at unmount (section 2).
The tree built is identical to the one with `metadata_csum` except the 4 tail bytes of each non-root node are 0 (section 6).

## 12. Base layouts

**No `base_layout` line is in the inputs**: every entry is `build.by: writer` on a fresh or described volume; none starts from an image written by fuse2fs with a field edit.
The layouts below are the ones fuse2fs leaves for the forms the entries build (so a later field edit or check can start from them). All offsets inside an inode are relative to the inode start; inode size and location come from the image (mke2fs), `assumed` here (not a fuse2fs property).

| structure | location and size | value fuse2fs writes | status |
|---|---|---|---|
| inode of a new file | inode table slot `(ino-1) mod s_inodes_per_group`, `s_inode_size` bytes (128 or >=256); 160 bytes written when inode size allows | `i_mode`, `i_links_count=1`, `i_flags` includes `EXT4_EXTENTS_FL` (0x80000) when `extent`; `i_extra_isize=32` (offset 0x80); `i_crtime` offset 0x90; generation random (offset 0x64) | traced (section 3) |
| extent root in the inode | `i_block`, offset 0x28, 60 bytes: header 12 bytes, 4 entries of 12 bytes | `eh_magic=0xF30A`, `eh_max=4`, `eh_depth` 0 or 1 or more, `eh_generation=0` | traced (extent.c:256-262, :1099) |
| depth-1 root | header (`eh_entries=1`, `eh_depth=1`) + index entry `ei_block`=lblk of first leaf entry (0 after fix_parents), `ei_leaf`/`ei_leaf_hi` = leaf block | | traced (extent.c:1105-1121) |
| leaf block | one fs block, header + `eh_max` entries + 4-byte tail slot | see section 6 table for `eh_max`; checksum at `12+12*eh_max` when `metadata_csum` | traced |
| directory block (dir with extent) | one block; dir entries `.` and `..`, tail with csum if `metadata_csum` | `ext2fs_new_dir_block`; csum rewritten after generation set | traced (fuse2fs.c:1488-1503; mkdir.c:90, :135) |
| quota inodes | not created or updated: images with `quota` are refused at mount | | traced (fuse2fs.c:751-754) |
| journal | untouched when `has_journal`; the log is not written, not replayed unless `needs_recovery` (then replay by `ext2fs_run_ext3_journal`) | | traced (section 2) |
| superblock | offset 1024, 1024 bytes; `s_mnt_count`+1, `s_mtime`, `s_wtime`, `s_state` (VALID cleared while mounted, set at unmount), free block/inode counts, `s_checksum` recomputed by flush | backups rewritten (see section 2 caveat) | traced for the mount/unmount writes |
| group descriptors | per touched group: `bg_free_blocks_count`, `bg_free_inodes_count`, `bg_used_dirs_count`, flags (`BLOCK_UNINIT`/`INODE_UNINIT` cleared on use, re-set at unmount for empty groups), `bg_itable_unused`, `bg_checksum` | | traced (alloc_stats.c:34-48, :77-79; csum.c:835-866) |
| file length of the image | unchanged: fuse2fs never resizes or extends the image file; writes go to existing blocks of the image (`offset=` shifts all I/O) | | traced for absence of any resize call; `unobserved` for a sparse host file (writes into holes grow its allocation only) |

## 13. `e2fsdroid -s -f <dir>` (EXTENTS-034)

**Tool.** `contrib/android/e2fsdroid.c`; it is a library client, not a mounted file system. `-s` sets `EXT2_FLAG_SHARE_DUP` in the open flags (e2fsprogs:contrib/android/e2fsdroid.c:269-271); `-f` names the source directory (:263-265).

**Path.** `main` (:203) -> `ext2fs_open(in_file, flags, 0, 0, io_mgr, &fs)` (:301) -> `ext2fs_read_bitmaps` (:308) -> `populate_fs2(fs, EXT2_ROOT_INO, src_dir, EXT2_ROOT_INO, &fs_callbacks)` (:322) -> `populate_fs3` (e2fsprogs:misc/create_inode.c:1189) -> `__populate_fs` (:939) -> per regular file `do_write_internal` (:768) -> `copy_file` (:708) -> `try_lseek_copy`/`try_fiemap_copy`/`copy_file_chunk` -> `write_all` -> `ext2fs_file_write` (e2fsprogs:lib/ext2fs/fileio.c:418). Then `ext2fs_close_free` (:369).

**Critical guard: image I/O manager.** Without `-e`, `android_sparse_file = 1`: `io_mgr = sparse_io_manager` and the image name is wrapped as `"(<image>)"` (e2fsprogs:contrib/android/e2fsdroid.c:43, :291-296). The sparse manager (a) is `EXT2_ET_UNIMPLEMENTED` unless libext2fs was built with `ENABLE_LIBSPARSE` (e2fsprogs:lib/ext2fs/sparse_io.c:14-36); (b) otherwise imports the file as an Android sparse image, and if that fails requires block size and block count in the name (`(file):blocks:blocksize`), else returns `EINVAL` (sparse_io.c:82-124, :136-144, :206-235);
(c) on a RW open truncates the file (`O_CREAT|O_RDWR|O_TRUNC`, sparse_io.c:161-163) and writes an **Android sparse image container** at close (sparse_io.c:301-327).
So a build for a raw ext4 image must pass **`-e`** (`android_sparse_file = 0`, `unix_io_manager`, name used as is, :266-268, :297-300). The input entry has options `["-s"]` only: as written it uses the sparse manager.

**`-s` effect (traced).**
- `ext2fs_open2` creates `fs->block_sha_map` and **sets feature `shared_blocks` in the in-memory superblock** (e2fsprogs:lib/ext2fs/openfs.c:527-535). It is written at close. The record's `requires` EXT4-SB-097 (shared_blocks) is thereby satisfied by `-s` itself; no prior `mke2fs`/`tune2fs` step is needed for the feature bit.
- In `ext2fs_file_write` (fileio.c:469-519): only for a logical block that is not yet mapped (`!file->physblock`): SHA-512 of the **whole block buffer** (the file's buffer: for a partial last block the data padded with zeros from `load_buffer`, fileio.c:221-229); lookup in the map; if found: `physblock = old`, `BMAP_SET` (no allocation), then `ext2fs_iblk_add_blocks(+1)` and `ext2fs_write_inode`; if not found: normal allocation, then the (hash -> physblock) pair is added.
- The hash map lives per open (`fs`), spans files and blocks within one run, and is not persisted.
- The shared block is not refcounted anywhere: the bitmap bit is set once; both files' extents point to it.
- A block that is already mapped is never re-hashed; so a file that overwrites does not dedup.

**Guards on the data path.**
- All-zero blocks are skipped (holes) in every copy route: `copy_file_chunk` compares each fs block with a zero buffer and does not write it (e2fsprogs:misc/create_inode.c:458-470). "Identical content" for dedup must be non-zero.
- `SEEK_DATA/SEEK_HOLE` first, then `FIEMAP`, then plain chunk copy (create_inode.c:728-739); data is aligned to fs blocks (:496-498).
- With the `inline_data` feature a regular file gets `EXT4_INLINE_DATA_FL` at creation (create_inode.c:834-835), contents under about 60 bytes (plus EA) are inline and never reach block dedup. With `extent` and no `inline_data` the inode gets an empty extent root (:836-844). The file is created with `i_size` set first (:831) and data then copied.
- Files are processed in `scandir`+`alphasort` order (create_inode.c:965), directory recursion in the same order: deterministic block assignment: the first file in name order owns the first copy of a duplicate block, later files point to it.
- Block allocation for new (non-duplicate) blocks is the same `bmap2`/`extent_bmap` path as section 5 (lowest free block when the predecessor is unmapped), so `e2fsdroid` data blocks are placed from the start of the volume.
- Other `-` options (`-T -C -S -p -u -g`) set `android_configure` (:226-246, :272-281) and call `android_configure_fs` (not traced); the input uses none.
- `-d basefs_in` would change allocation via `base_fs_alloc_*` (not used by the input; not traced).

**Result forms (traced).** Two files with a first block of identical content: both files' first extent points at the same physical block; extent lengths: a physically contiguous run in file A is `ee_len` long, and file B's identical first block is a 1-block extent at the shared pblock unless its following blocks are also shared in order. For "a file with two identical blocks": the second block maps to the first block's physical block; the two logical blocks are logically adjacent but physically identical, so extent merging (needs `physical == e_pblk+e_len`) does not merge them: two 1-block extents. `i_blocks` counts both. e2fsck behaviour with `shared_blocks`: `unobserved` (e2fsck not part of this trace).

## 14. Per-entry trace result (what the code allows; not a judgment of the record)

| id | result of the trace |
|---|---|
| 001 | Code produces it: `op_create` on an `extent` image gives an empty extent root (section 3). |
| 002 | Regular file: code produces 1 extent per contiguous run up to 32767 blocks; 2 or 3 extents in the root only by deliberate holes (sections 5-7). Directory variant: one extent only; with `inline_data` the directory is inline (section 4). |
| 003 | Code produces 4 extents through hole writes or single-block punches of a dense 8-block file (sections 7, 8). |
| 004 | Code produces the 5th extent, root split, depth 1, one leaf of 5; leaf placement per section 6. Block sizes 1024..65536 all supported by the code. |
| 005 | Depth 1 with two leaves from 341 extents at 4096 (the 340-extent first leaf fills, then 339+2). "More than 340" is true, but the first leaf holds 339 after the split. |
| 006 | Thresholds differ: depth 1 holds up to 1357 extents at 4096 (4 leaves of 339/339/339/340 at most); the record's 1021..1360 range partly falls in depth 1 (up to 1357) and depth 2 (from 1358). |
| 007 | Depth 2 from 1358 extents at 4096; depth 3 and 4: no code cap, thresholds `unobserved` (section 6). |
| 009, 010 | No depth guard in split; sizes in section 6; time/space `unobserved`. 010 needs `mke2fs -b 1024` in the image (the record's `requires` lists it). |
| 011 | Leaf with exactly `eh_max` extents plus one in the next leaf: after a sequential append the first leaf holds `eh_max-1` (section 6). A first leaf with exactly `eh_max` entries is reached only before the 341st extent; one more in a following leaf needs a mid-file insert or another route. |
| 012 | Append split gives new leaf of 2 entries (not 1); middle insert gives halves (section 6). "one entry" fill is reachable only by punching a leaf down. |
| 013 | Same as 004 on an image without `metadata_csum` (section 11). |
| 015, 016 | Allocation is not group-local; reachable only as in section 10. |
| 017 | NOT reachable via fuse2fs: merge cap 32767 (section 5). |
| 018 | Reachable: gives several extents (32767 + ...). |
| 025 | Constructible only as discussed in section 6; `unobserved`. |
| 026 | Code leaves the 1-3 extent leaf uncollapsed (section 8). |
| 034 | e2fsdroid requires `-e` for a raw image; `-s` sets `shared_blocks`; zero blocks are skipped (section 13). |

## 15. Traps (what a build written from what an option is *for* would miss)

1. **`e2fsdroid` without `-e` opens an Android-sparse I/O manager**, truncates the image file and writes a sparse container (or fails with `EINVAL`/`UNIMPLEMENTED`). The input lists only `-s`. (e2fsprogs:contrib/android/e2fsdroid.c:291-300; sparse_io.c:14-36, :161-163, :325)
2. **`e2fsdroid -s` sets `shared_blocks` by itself** (openfs.c:534); a plan that adds a `tune2fs -O shared_blocks` step or treats SB-097 as a separate prerequisite is redundant, and the result is not the same as a hand-edited feature word on an image with no sharing.
3. **fuse2fs refuses images with `quota`, `verity`, `encrypt`, `casefold`, or with `s_state & ERROR_FS`** (fuse2fs.c:751-772). A base with these cannot be modified by fuse2fs. fuse2fs also never updates quota usage.
4. **No journaling**: a `has_journal` image mounts RW with a warning; data/metadata are not journaled and `needs_recovery` makes fuse2fs replay the log (changing the image) unless `-o norecovery` (read-only).
5. **Merge cap 32767**: no write-built initialized extent has `ee_len = 32768`; 32768 contiguous blocks make (32767, 1) (extent.c:1407).
6. **Allocation goal is "first free block" unless the previous block is mapped**, not the inode's group (bmap.c:248-251, alloc.c:184-186). Group-local or past-2^32 placement (015/016) is not obtained by locating the directory in that group. `fallocate` is group-local (fallocate.c:703-710) but gives unwritten extents.
7. **Writes allocate zero blocks**: sparse results need real holes (seek, truncate growth, punch), never zero-filled writes. (fileio.c:445-519; compare `e2fsdroid`/`mke2fs -d`, which skip zero blocks, create_inode.c:462)
8. **`fallocate` makes unwritten extents of max 32767 blocks** (never initialized, never 32768), and `punch` needs `KEEP_SIZE`; sub-block punches only zero bytes.
9. **Append leaf split yields eh_max-1 / 2 entries** (not half/half and not 1): fill levels "one entry" and "half" need different operations; the 1021/1360 thresholds shift to 1357/1358 at 4096 (`4*eh_max-3`).
10. **Root split moves all four extents to the new leaf**; the leaf is allocated near the *first data block of the file* (goal first pblk - 1), so with data starting right after metadata the leaf block is placed *before* the data (or just after, if that slot is used).
11. **No collapse on punch/truncate**: removing extents never returns a tree to depth 0 unless the last entry goes; a depth-1 tree with 1-3 extents stays depth 1 (this is what 026 needs, but a build that expects fuse2fs to produce a fully collapsed inode from a punch will not get it).
12. **`op_truncate` returns success even when it fails** (fuse2fs.c:2628). Verify truncation by re-reading.
13. **`inline_data` image**: `mkdir` makes inline directories, `op_create` does not inline files; mixed expectations break EXTENTS-002's directory variant. e2fsdroid and `mke2fs -d` *do* inline files.
14. **`fs_can_allocate` reserve**: even `create` is refused when free blocks <= reserved + n (default reserved = `s_r_blocks_count`, or 10 % of the volume if 0), so a nearly full image refuses file creation (fuse2fs.c:597-605). `FUSE2FS_ALLOC_ALL_BLOCKS` disables it.
15. **Unmount flips `BLOCK_UNINIT`/`INODE_UNINIT`/`itable_unused`** on groups with `gdt_csum`: a "fresh mke2fs" group descriptor state is not preserved by a mount/unmount cycle even if no file touched the group (csum.c:842-857). Backups are rewritten too (closefs.c:390-399).
16. **Mount state**: while mounted `VALID_FS` is cleared (fuse2fs.c:4899); an image captured before `op_destroy` is flagged "not cleanly unmounted" (`unobserved` which tools copy it that way).
17. **Per-record buildability limits not decided by code**: FUSE request sizes/order, `FALLOC` support in the compiled binary, FUSE version, `/dev/fuse` access, root or `allow_other` requirements, and the time to create 2.4 M to 199 M extents are `unobserved` (Phase 2).

## 16. Unobserved (Phase 2)

- FUSE write request sizes and order for block sizes below or above the page size; whether single-block writes at bs 1024/2048 arrive as single-block `op_write` calls.
- Whether the compiled fuse2fs has `SUPPORT_FALLOCATE` and which FUSE ABI (2.9 vs 3).
- Exact depth-3/4/5 extent-count thresholds for each block size (rules in section 6; simulate or build).
- Whether a clean `op_release`/`op_destroy` always produces the shape in section 12 (flush ordering).
- Cost/feasibility of 2.37 M and 199 M extent builds; RAM and time of mounting a >16 TiB image.
- e2fsck's view of any of the produced forms (not a trace task).
- Directory growth (`ext2fs_link` expand) path for EXTENTS-002's "2 or 3 extents in a directory" variant: not traced (`ext2fs_expand_dir` not read).
- `ext2fs_inode_csum_set` body and `ext2fs_punch_ind` (block-mapped punch): not read; no input needs them.
