# Trace of `mke2fs` builds (e2fsprogs v1.47.4)

Pointers: `path:line symbol` in e2fsprogs v1.47.4 (`misc/` and `lib/...` paths relative to the source root). Marks: **traced** = followed
in the code; **derived** = computed by hand from traced rules, not run; **assumed** = not followed (reason given); **unobserved** =
runtime / kernel / host state, left to Phase 2. Only v1.47.4 was read; records with an `older:` era are listed at the end.
`BS` = block size, `L` = leaf capacity of an extent block = (BS-12)/12.

## 0. Pipeline of one `mke2fs` run (the order decides every layout)

| Step | Function | Pointer |
|---|---|---|
| 1 | read profile (`MKE2FS_CONFIG` env or built-in default) | misc/mke2fs.c:1772-1788 PRS |
| 2 | getopt, `-E` strings queued | misc/mke2fs.c:1816-2075 |
| 3 | size from arg, else device/file size | misc/mke2fs.c:2128-2218 |
| 4 | fs_types list + size type | misc/mke2fs.c:2235, 1424-1539 parse_fs_type |
| 5 | features: base_features, default_mntopts, `fs_types.<t>.features`, default_features, then `-O` | misc/mke2fs.c:2246-2298 |
| 6 | block size, cluster, inode ratio, profile `options`, then `-E` | misc/mke2fs.c:2350-2684 |
| 7 | consistency checks, inode count, reserved blocks | misc/mke2fs.c:2687-2899 |
| 8 | superblock + group geometry (`ext2fs_initialize`) | misc/mke2fs.c:3278; lib/ext2fs/initialize.c:88 |
| 9 | uuid, hash seed, label, checksum seed/type | misc/mke2fs.c:3377-3489 |
| 10 | group tables placed (`ext2fs_allocate_tables`) | misc/mke2fs.c:3512-3516; lib/ext2fs/alloc_tables.c:257 |
| 11 | zero tail of device, inode tables, root dir, lost+found, reserved inodes, bad-block inode, resize inode | misc/mke2fs.c:3590-3630 |
| 12 | journal (or none) | misc/mke2fs.c:3666-3697 |
| 13 | MMP block | misc/mke2fs.c:3699-3712 |
| 14 | overhead, bigalloc cluster counts, **quota inodes**, **orphan file** (in this order) | misc/mke2fs.c:3714-3738 |
| 15 | huge files, then `-d` populate | misc/mke2fs.c:3740-3756 |
| 16 | close: bitmaps, backup superblocks + descriptor copies, primary superblock last | misc/mke2fs.c:3763; lib/ext2fs/closefs.c:278 ext2fs_flush2 |

Consequences, all traced: quota usage is computed at step 14, **before** `-d` files exist (section 6); the orphan file is created
after the quota files (inode numbers, section 7); data blocks are handed out first-fit (section 8).

Determinism knobs: `SOURCE_DATE_EPOCH` / `E2FSPROGS_FAKE_TIME` set `fs->now` (lib/ext2fs/initialize.c:128-136); `-U <uuid>`
(misc/mke2fs.c:3377-3391); `-E hash_seed=<uuid>` (misc/mke2fs.c:908-920, 3409-3414); `MKE2FS_CONFIG` pins the profile (1772).

## 1. Profile, fs_type and size type (defaults every record depends on)

`misc/mke2fs.conf.in` at v1.47.4 (traced, whole file):

| Key | Value | Where |
|---|---|---|
| `[defaults] base_features` | sparse_super,large_file,filetype,resize_inode,dir_index,ext_attr | mke2fs.conf.in:2 |
| `default_mntopts` | acl,user_xattr | :3 |
| `enable_periodic_fsck` | 0 (so `s_max_mnt_count = -1`, `s_checkinterval 0`) | :4; mke2fs.c:3430-3442 |
| `blocksize` / `inode_size` / `inode_ratio` | 4096 / 256 / 16384 | :5-7 |
| `[defaults] fs_type` | **absent** | whole file |
| `ext3` features | has_journal | :11 |
| `ext4` features | has_journal,extent,huge_file,flex_bg,metadata_csum,metadata_csum_seed,64bit,dir_nlink,extra_isize,orphan_file | :14 |
| `small` (< 512 MiB) | blocksize 1024, inode_ratio 4096 | :16-19 |
| `floppy` (< 3 MiB) | blocksize 1024, inode_ratio 8192 | :20-23 |
| `big` (4 TiB..16 TiB) / `huge` (>= 16 TiB) | inode_ratio 32768 / 65536 | :24-29 |
| `hurd` | blocksize 4096, inode_size 128 | :41-45 |

fs_type resolution (traced, misc/mke2fs.c:1442-1471): `-t X` wins; else `mke3fs`/`mke4fs` program names; else `mkfs.<X>` from
`argv[0]`; else `[defaults] fs_type`, which is not in the file, so **`ext2`** (and `ext3` if a journal was requested by -j/-J,
:1469). So a bare `mke2fs ...` is an ext2 profile: no has_journal, no extent, no flex_bg, no metadata_csum, no 64bit.
`mkfs.ext4` or `-t ext4` is needed for the ext4 profile. The type list is `[ext_type, size_type]` (size_type only if it has a
section, :1501-1533), later entries override earlier ones (`get_int_from_profile` loops forward, :1558-1567; `get_string_from_profile`
loops backward and takes the last, :1541-1556).

Size type (traced, :1489-1499) uses `fs_blocks_count` in units of the block size known at that moment (1024 when `-b` is absent,
`-b` value when given, because `parse_num_blocks2(arg, s_log_block_size)` at :2129):

| Size type | Condition (meg = 1 MiB / BS) | Effect on `-t ext4` without `-b` |
|---|---|---|
| floppy | < 3 meg | BS 1024, ratio 8192 |
| small | < 512 meg | **BS 1024, ratio 4096** |
| default | < 4 Mi meg (4 TiB) | BS 4096, ratio 16384 |
| big / huge | < 16 Mi meg / more | ratio 32768 / 65536 |

Trap-level fact: `mke2fs -t ext4 img 64M` makes a 1024-byte-block fs (65536 blocks); `-b 4096` is needed for 4096
(`blocksize` only taken from the profile when `-b` is absent, :2350-2363). With `-b` the ratio of `small` still applies (:2503-2510,
:2503 `inode_ratio==0`), clamped up to BS and to the cluster size (:2506-2509).

## 2. Feature selection (`-O`) and its guards

Path: `-O` strings are concatenated with commas (misc/mke2fs.c:1995-2010) and applied last (`edit_feature(fs_features,...)`,
:2290-2291) through `e2p_edit_feature` (lib/e2p/feature.c:321-405): `^x`/`-x` clears, `+x` or `x` sets, a name unknown or not in
`ok_features` (mke2fs.c:1264-1300) aborts with `Invalid filesystem option set` (:1319). `ok_features` holds quota, project,
bigalloc, metadata_csum, huge_file, extra_isize, dir_nlink, gdt_csum, orphan_file, metadata_csum_seed (CSUM_SEED), inline_data,
64bit, flex_bg, extent, has_journal, resize_inode, filetype, meta_bg, ea_inode, mmp, encrypt, casefold, largedir, verity,
fast_commit, stable_inodes, sparse_super2 (all traced in the list). Names: `extent` and `extents` both exist (feature.c:97-99).

Guards after features are known (all traced; condition -> effect):

| Guard | Condition | Effect | Pointer |
|---|---|---|---|
| orphan_file without journal | default had orphan_file and `has_journal` removed (e.g. `^has_journal`) | orphan_file cleared silently | mke2fs.c:2286-2294 |
| csum_seed without metadata_csum | default had csum_seed and `^metadata_csum` | csum_seed cleared silently | mke2fs.c:2288-2296 |
| csum_seed set explicitly without metadata_csum | feature present after step 5 | `The metadata_csum_seed feature requires ...`, **exit(1)** | mke2fs.c:3311-3316 |
| 64bit needs extents | 64bit and not extent | `Extents MUST be enabled for a 64-bit filesystem`, **exit(1)** | mke2fs.c:2459-2465 |
| verity needs extents | verity and not extent | exit(1) | mke2fs.c:2467-2473 |
| bigalloc needs extents | bigalloc and not extent | exit(1) | mke2fs.c:2746-2753 |
| meta_bg + resize_inode | both | exit(1) | mke2fs.c:2755-2762 |
| resize_inode needs sparse_super | resize_inode and not sparse_super | exit(1) | mke2fs.c:2775-2781 |
| metadata_csum and gdt_csum | both | gdt_csum cleared | mke2fs.c:2741-2744 |
| inline_data with 128-byte inodes | inline_data and inode size 128 | exit(1) | mke2fs.c:2833-2840 |
| flex_bg size without flex_bg | `-G` and no flex_bg | exit(1) | mke2fs.c:2806-2811 |
| project with 128-byte inodes | `-I 128` | exit(1); no `-I`: inode_size from profile, raised to 256 if <= 256 | mke2fs.c:2721-2739 |
| revision 0 | `-E revision=0` | all feature words zeroed, `-O` refused | mke2fs.c:2687-2707 |
| journal_dev | `-O journal_dev` | other features dropped, no group tables | mke2fs.c:2420-2457 |

Implication for records: **`mke2fs -t ext4 -O quota,^extent` aborts** at :2459-2465 because the ext4 profile also sets 64bit.
A build of EXT4-QUOTA-009 needs `-O quota,^extent,^64bit` (then no more guards fire; metadata_csum alone only prints a hint,
:3293-3309). `-O ^extent` alone has the same abort.

64bit above 2^32 blocks: `fs_blocks_count > 2^32 and 64bit` clears resize_inode (mke2fs.c:2385-2387); without 64bit it fails
(:2394-2402) unless profile `auto_64-bit_support` (default 0, :2388-2393). Inode count is capped at 2^32-1 for 64bit
(mke2fs.c:2854-2860; initialize.c:311-315). Upper device bound `2^(BS bits + 3 + 32) - 1` blocks (:2408-2416).

## 3. Block size, cluster size, inode size and counts

| Option | Parse | Guards | Pointer |
|---|---|---|---|
| `-b N` | `parse_num_blocks2(arg,-1)`; negative = minimum | N in 1024..65536 (`EXT2_MIN/MAX_BLOCK_SIZE`), else exit(1); `> 4096` prints a warning unless `/sys/fs/ext4/features/blocksize_gt_pagesize` exists; `BS > sys page size` later asks `proceed_question` unless `-F`: non-interactive stdin -> abort | :1819-1837, :2591-2602 |
| `-C N` | cluster size | only valid with bigalloc, else exit(1) (:2495-2499); `N <= 1024` or `> max` exit(1) (:1843); `cluster < block` exit(1) (:2488-2494); default `BS*16` (profile `cluster_size`) | :1841-1850, :2480-2501 |
| `-g N` | blocks per group | multiple of 8; 256 <= N <= 8*BS; with bigalloc it becomes clusters per group | :1881-1893, :2783-2799 |
| `-G N` | flex size | power of 2 <= 2^31; needs flex_bg | :1894-1913, :2803-2814 |
| `-i N` | bytes per inode | 1024 <= N <= 64 MiB (MAX_BLOCK_SIZE*1024) | :1914-1924 |
| `-I N` | inode size | power of two, 128 <= N <= BS, rev >= 1 | :1925-1932, :2816-2827 |
| `-N N` | inode count | <= 2^32-1 | :1984-1991, :2854-2873 |
| `-m N` | reserved percent | 0..50 | :1968-1977 |
| size arg | `parse_num_blocks2(arg, s_log_block_size)` | 0 -> exit(1) | :2129-2136 |

Computation (traced): `inode_ratio` default from profile (:2503-2510); `s_inodes_count = blocks*BS/inode_ratio` (:2877-2878) (or `-N`);
check `inodes*inode_size >= blocks*BS` -> exit(1) (:2880-2893). `ext2fs_initialize` then rounds (initialize.c:323-387):
`ipg = ceil(inodes/groups)`, `inode_blocks_per_group = ceil(ipg*isize/BS)`, `ipg = inode_blocks_per_group*BS/isize` (round up to fill
the table blocks), `ipg &= ~7`, `inodes_count = ipg*groups`; at least `first_ino + 1` inodes; `ipg <= BS*8` else block count
retried with `blocks_per_group -= 8` (:324-335). Group count `ceil((blocks - first_data_block)/blocks_per_group)` (:294-296).
`s_first_data_block` is 1 only when BS = 1024 and not bigalloc (initialize.c:181, `s_log_cluster_size ? 0 : 1`). Block count is
masked to whole clusters (:272). **A short last group is dropped** when its remainder `rem < overhead + 50`
(initialize.c:451-470) (overhead = 2 + itable blocks, +1+desc+reserved gdt when it has a backup), and a one-group fs with
`rem < overhead` fails `EXT2_ET_TOOSMALL` (:453-456). Reserved blocks = `reserved_ratio*blocks/100` (mke2fs.c:2898, default 5.0, :2441).

Group descriptor sizes: 32 bytes, or 64 with 64bit (`s_desc_size`, initialize.c:302-304; mke2fs.c:2587-2588); descriptors per
block = BS/desc_size; `desc_blocks = ceil(groups/that)` (initialize.c:306-307).
Reserved GDT blocks (`resize_inode`): `calc_reserved_gdt_blocks` (initialize.c:58-86): `max_blocks = min(2^32-1, blocks*1024)`,
`rsv_groups = ceil((max_blocks - first_data_block)/bpg)`, `rsv = ceil(rsv_groups/desc_per_block) - desc_blocks`, capped at `BS/4`.
If `rsv + desc_blocks > bpg*3/4`, meta_bg is turned on and resize_inode off (initialize.c:401-407).

Lazy tables: `lazy_itable_init` default 1 (kernel >= 2.6.37 or `/sys/fs/ext4/features/lazy_itable_init`, profile key, `-E lazy_itable_init`)
(mke2fs.c:2615-2625). With it, `write_inode_tables` writes only `ceil((ipg - itable_unused)*isize/BS)` blocks of each group
(:417-421); `EXT2_BG_INODE_ZEROED` is set only when not lazy or when the storage is known zeroed (:422-426). `-E assume_storage_prezeroed`
or a successful discard that zeroes forces `itable_zeroed` (mke2fs.c:3331-3355). Therefore **the target file must be new or
zero-filled**: mke2fs does not truncate an existing file, and the tail zeroing covers only the last 64 KiB (:3590-3610).
`discard` defaults to 1 (mke2fs.c:90) but is skipped when `dev_size == 0` (a file mke2fs just created, :2175-2182, :3344) and with undo.

File length (traced): `ext2fs_zero_blocks2` of the tail extends a regular file with `ftruncate` to `(block+count)*BS + offset`
(lib/ext2fs/unix_io.c:1625-1644, called from mke2fs.c:3605-3610); so length = `blocks_count * BS` (+ `-E offset`) when
`start > 0`. A file that did not exist is created only when a size argument is given (:2163-2183).

## 4. `-O flex_bg` and group tables (where bitmaps and inode tables land)

Path: `ext2fs_allocate_tables` -> `ext2fs_allocate_group_table` per group (alloc_tables.c:257-277, 84-255). With `packed_meta_blocks`
(`-E packed_meta_blocks`, profile) mke2fs uses its own `packed_allocate_tables` (mke2fs.c:3512-3514) and journal goal 0 (:971-972,
:2643-2644).

| Item | Rule (traced) | Pointer |
|---|---|---|
| flex size | `-G`, else profile `flex_bg_size` default 16 -> `s_log_groups_per_flex = log2` | mke2fs.c:2803-2814 |
| without flex_bg | bitmaps and table at the start of each group after sb/gdt/reserved gdt; stride shifts them when `-E stride` | alloc_tables.c:110-121 |
| with flex_bg | per flex group of `F` groups: `block_bitmap(g)` consecutive, then `inode_bitmap(g)` at `block_bitmap(first) + table_offset + (g-first)`, then `inode_table(g)` at `inode_bitmap(first)+table_offset + (g-first)*inode_blocks_per_group` | alloc_tables.c:123-217 |
| `table_offset` | `F`, except for the **last** flex group: `(last_grp & (F-1))`, `+1` if nonzero, `F` if zero | alloc_tables.c:126-139 |
| search start | first free block from the flex group's first block, skipping sb/gdt/reserved gdt blocks already marked | alloc_tables.c:38-82 flexbg_offset |
| side effect | block groups that receive tables lose `BLOCK_UNINIT`, free counts adjusted | alloc_tables.c:157-163, 190-196, 228-250 |

So with fewer groups than `F` the gaps stay (e.g. one group: bitmap at B, inode bitmap at B+16, table at B+32, 15 free blocks
between), and later first-fit allocations fill those holes (journal, section 8).

## 5. Journal (`-O has_journal`, `-j`, `-J`)

| Item | Rule | Pointer |
|---|---|---|
| requested | feature in the fs type, or `-j` / `-J size=` (MB, `journal_size` -1 = default) | mke2fs.c:1933-1938, 2436-2437, 3319-3321 |
| default size | blocks: <2048 -> **no journal** (message `Filesystem too small for a journal`); <32768 -> 1024; <256Ki -> 4096; <512Ki -> 8192; <4Mi -> 16384; <8Mi -> 32768; <16Mi -> 65536; <32Mi -> 131072; else 262144 | lib/ext2fs/mkjournal.c:359-378; misc/util.c:267-276 |
| explicit `-J size=N` | blocks = N*1024/(BS/1024); must be 1024..10240000 and `<= free blocks / 2`, else exit(1) | util.c:278-305; mkjournal JBD2_MIN 1024 (kernel-jbd.h:60) |
| fast commit | `+fast_commit` adds `journal/64` blocks (or `-J fast_commit_size=KB`) | mkjournal.c:411-413; util.c:285-291 |
| journal dropped | `num_journal_blocks == 0` -> `has_journal` **and `orphan_file`** cleared in sb and param | mke2fs.c:3675-3680 |
| `-O has_journal` without `-j` | still creates it (`ext2fs_has_feature_journal(&fs_param)`) | mke2fs.c:3319-3320, 3666-3667 |
| goal | `journal_location` unset -> midpoint group: group of block `(blocks-first_data)/2`; when `s_log_groups_per_flex` and that group > flex size, round to flex start and skip groups with no free blocks; else candidates `group-1..group+1`, pick the one with strictly most free blocks (ties keep the lowest) | mkjournal.c:248-272 |
| write | `write_journal_inode` -> `ext2fs_fallocate(FORCE_INIT [|ZERO_BLOCKS])`, inode `i_mode 0100600`, links 1, `EXTENTS_FL` iff extents, size = BS*(journal+fc blocks); jsb written at logical block 0; sb gets `s_jnl_blocks[0..14]=i_block, [15]=i_size_high, [16]=i_size`, `s_jnl_backup_type = 1` | mkjournal.c:277-350 |
| placement | `ext2fs_new_range` with flags 0 returns **any** free run (`EXT2_NEWRANGE_MIN_LENGTH` not set), each extent <= 32768 blocks, so the journal fills free holes first and may be several extents | fallocate.c:601-667; alloc.c:445-491 |
| jsb | magic 0xC03B3998, blocktype 4 (v2; 3 with `-J v1_superblock`), `s_blocksize`, `s_maxlen = journal+fc`, `s_nr_users 1`, `s_first 1`, `s_sequence 1`, uuid = fs uuid | mkjournal.c:46-84 |
| `^extent` | journal inode block-mapped: `ext2fs_bmap2` per block, zeroing runs | fallocate.c:843-870 |

Lazy journal (`lazy_journal_init`) skips zeroing only (mkjournal.c:310-311).

## 6. Quota: `-O quota`, `-O project`, `-E quotatype=`

**Path.** PRS stores `quotatype_bits` (default `QUOTA_USR_BIT|QUOTA_GRP_BIT`, mke2fs.c:110) -> `-E quotatype=` rewrites it (1141-1162) ->
project feature forces the PRJ bit (2721-2725) -> main: after journal/MMP/overhead, `if quota feature: create_quota_inodes`
(3720-3721; 3149-3170) -> `quota_init_context` (mkquota.c:294) -> `quota_compute_usage` (472) -> `quota_write_inode` (165) ->
per type `quota_file_create` (quotaio.c:312), `write_dquots`, `quota_file_close`, `quota_set_sb_inum` (mkquota.c:191-222, 94-106).

**Guards and defaults** (traced):

| Item | Condition | Effect | Pointer |
|---|---|---|---|
| quota feature | `-O quota` (profile `ext4` does not set it) | needed for any quota inode; `-E quotatype=` alone does **not** set it | mke2fs.c:3720 |
| quotatype parse | `quotatype=` resets bits to 0 first, then tokens `usr|usrquota|grp|grpquota|prj|prjquota`, `^` removes, separators `:` or `,`; unknown token -> usage, exit(1); no `=value` -> usage | mke2fs.c:1141-1162; parse_qtype.c:17-75 |
| `quotatype=^usr` | start 0, remove usr -> empty set; `quota_init_context` with 0 bits looks at sb inodes (all 0) so no dict; nothing written | feature stays set, `s_usr/grp/prj_quota_inum` 0 | mkquota.c:309-327, 191-222 |
| `quotatype=prj` (no -O project) | `quotatype_bits & PRJ` sets the project feature | `project` feature, then inode size forced >= 256 | mke2fs.c:2721-2739 |
| project feature | PRJ bit added to the set; `-I 128` exit(1); `-I` absent: `inode_size` from profile, if <= 256 becomes 256 | | mke2fs.c:2724-2739 |
| `-O project` without `-O quota` | no quota inodes at all (create_quota_inodes not called) | feature only | mke2fs.c:3720 |
| user / group inode numbers | fixed 3 and 4 (`EXT4_USR_QUOTA_INO`, `EXT4_GRP_QUOTA_INO`), stored `s_usr_quota_inum` (0x240), `s_grp_quota_inum` (0x244) | | quotaio.c:52-66; ext2_fs.h:68-69, 757-758 |
| project inode | `s_prj_quota_inum` (0x26C) is 0 -> `ext2fs_new_inode(root, ...)` = first free inode >= `s_first_ino` (11) after lost+found: **12** on a fresh fs; `inode_alloc_stats` +1 | quotaio.c:324-330; alloc.c:88-141 |
| order | usr, grp, prj (loop by type) | mkquota.c:191 |
| quota inode | zeroed then `i_mode 0100600`, `i_links_count 1`, `i_flags = IMMUTABLE_FL (0x10) | EXTENTS_FL (0x80000 only if extents)`, atime/ctime/mtime = now, uid/gid 0, via `ext2fs_write_new_inode` (large inode: `i_extra_isize 32`, crtime = now) | quotaio.c:271-307; inode.c:1038-1074 |
| hard failure | I/O failure -> truncate, exit(1) | mke2fs.c:3161-3166 |

**What is charged** (`quota_compute_usage`, mkquota.c:472-524): inode scan; skips `i_links_count == 0`; counts inode 2 and every inode
>= `s_first_ino` **except** the project-quota inode and `s_orphan_file_inum`; `space = i_blocks << 9` (`ext2fs_get_stat_i_blocks`), +1
inode per id (usr = `i_uid` incl. high, grp = `i_gid` incl. high, prj = `i_projid` only when `i_extra_isize >= 32`, else 0;
PRJ skipped entirely when inode size is 128). So on a fresh fs: id 0 only; `curinodes = 2` (root + lost+found); `curspace` = root
blocks + lost+found blocks (+ extent-index/xattr blocks, none) in bytes; journal (8), resize (7), quota (3,4), reserved inodes
are not charged. This runs **before** the orphan file exists (mke2fs.c:3720 vs 3722) and **before `-d`**.
`create_inode.c` never touches quota (grep: no "quota" match) so **files copied with `-d` are not in the quota files**; ids present are
only the id-0 entry. The in-memory sets stay as computed (:3167 releases the context).

**Quota file format written** (`quota_file_create` -> `v2_new_io`, quotaio_v2.c:298-331; tree ops quotaio_tree.c):

| Item | Value (traced) | File offset |
|---|---|---|
| header magic | `0xd9c01f11` usr, `0xd9c01927` grp, `0xd9c03f14` prj (little endian) | 0, 4 bytes (quotaio.h:73-77) |
| header version | 1 (`V2_VERSION_R1`) | 4, 4 bytes |
| info: `dqi_bgrace`, `dqi_igrace` | 604800, 604800 | 8, 12 |
| `dqi_flags` | 0 (mask `V2_DQF_MASK` 0) | 16 |
| `dqi_blocks` | initial 2 (`QT_TREEOFF+1`), final per tree growth | 20 |
| `dqi_free_blk`, `dqi_free_entry` | 0 / data block holding a free slot | 24, 28 |
| tree block size | 1024 (`QT_BLKSIZE`), depth 4 (`QT_TREEDEPTH`), root at block 1 (`QT_TREEOFF`) | quotaio_tree.h:12-15 |
| entry | `v2r1_disk_dqblk` 72 bytes: id u32, pad u32, ihard, isoft, curinodes, bhard, bsoft, curspace, btime, itime (u64 each); itime forced 1 if all-zero | quotaio_v2.h:54-67; v2.c:133-149 |
| data block header | `qt_disk_dqdbheader`: next_free u32, prev_free u32, entries u16, pad1 u16, pad2 u32 = 16 bytes; `(1024-16)/72 = 14` entries | quotaio_tree.c:45-49 |
| grace times | `update_grace_times` zero unless a soft limit is exceeded (limits 0) | quotaio.c:84-106 |

Tree walk for one dquot of id 0 (derived from quotaio_tree.c:252-302, 194-249): the root (block 1) is read as zero; depth 0..2 each
take a new block (2, 3, 4), the leaf level takes block 5 (data) via `find_free_dqentry`; ref slot `(id >> 24-8*depth) & 0xff` = 0 at
every level; block 5 gets `dqdh_entries = 1`, the entry at offset 16 of block 5 (file offset 5136), `dqi_free_entry = 5`
(1 < 14 so it is not removed from the free list), final `dqi_blocks = 6`. **File size = 6144 bytes (6 tree blocks)** because the
last write is the 1024-byte block 5 at offset 5120 and `ext2fs_file_write` sets `i_size` to the write end (fileio.c:527-535).
This differs from the "5 tree blocks / i_size 5120" in the text of EXT4-QUOTA-685 (derived; Phase 2 to confirm). Data written
with the final `write_info` at close (`IOFL_INFODIRTY`, quotaio.c:384-399). A dquot whose every value is 0 is deleted, not written
(`v2_commit_dquot`, quotaio_v2.c:361-371): an fs where id 0 has no inodes/space would give a 2-block file; a fresh fs always has
`curinodes >= 2`.

Mapping of the file in the fs: written block by block by `ext2fs_file_write`/`write_blk` (partial writes of 1024 bytes into BS-sized
buffers; read-modify-write when BS > 1024) through `ext2fs_bmap2(BMAP_ALLOC)`; so the file occupies `ceil(6144/BS)` fs blocks: 6
(BS 1024), 3 (2048), 2 (4096), 1 (>= 8192). Extent-mapped (depth 0, one extent if allocation is contiguous) when extents are on,
direct block pointers otherwise. `i_blocks` = fs blocks * BS/512 (bigalloc: one cluster, e.g. 128 for 64 KiB, derived).

Parameter rules: `-O quota` needs no other feature; quota + `^extent` is blocked by the ext4 profile's 64bit (section 2);
quota + bigalloc works (`fix_cluster_bg_counts` runs first, mke2fs.c:3718-3721); quota + `-d`: see above; quota + `orphan_file`
(profile default): orphan inode gets the next free number.

## 7. Orphan file (profile default `orphan_file`) and reserved inode numbers

Path: `ext2fs_has_feature_orphan_file` -> requires has_journal (`cannot set orphan_file feature without a journal`, exit(1),
mke2fs.c:3722-3727) -> size `orphan_file_size` (`-E orphan_file_size=`) else `ext2fs_default_orphan_file_blocks`
(mke2fs.c:3728-3731) -> `ext2fs_create_orphan_file` (orphan.c:122-217).

| Item | Rule (traced) | Pointer |
|---|---|---|
| default blocks | `num_blocks < 128*1024` -> 32; `< EXT4_DEFAULT_ORPHAN_FILE_SIZE` (2 << 20, **no parentheses**) -> `num_blocks / BS`; else `2 << 20 / BS`, which C parses as `2 << (20/BS)` = 2 for BS > 20; then rounded up to a cluster | orphan.c:224-234; ext2fs.h:1822-1823 |
| inode | `ext2fs_new_inode(root)` = first free >= 11 after the quota inodes: **12** (no project) or **13** (project quota took 12) | orphan.c:142-146 |
| mapping | `ext2fs_block_iterate3(BLOCK_FLAG_APPEND)` with `ext2fs_new_block2(goal=last block, initially 0)`; contiguous | orphan.c:75-120, 177-180 |
| block content | zero + tail `ob_magic = 0x0b10ca04`, checksum when metadata_csum | orphan.c:163-166, 99-107 |
| inode | `EXTENTS_FL` iff extents, mode 0100600, links 1, size = BS*blocks, `i_blocks` allocated | orphan.c:149-204 |
| sb | `s_orphan_file_inum` (0x280), feature set | orphan.c:206-207; ext2_fs.h:776 |

Note: for fs with 4096-byte blocks and < 128Ki blocks (512 MiB) the file is 32 blocks (128 KiB).

## 8. Block and inode allocation order (first-fit rules used by every base)

- Inodes: `ext2fs_new_inode(dir, ...)` scans from the first inode of `dir`'s group, never below `s_first_ino` (alloc.c:88-141). The
  fresh fs: root 2, lost+found 11, then the order of section 0.
- Blocks, directories: `ext2fs_mkdir2` takes `ext2fs_new_block2(goal = ext2fs_find_inode_goal(..., zero inode))`; with no blocks the goal
  is the first block of the inode's flex group (alloc.c:347-388) and `new_block` scans forward for the first zero bit (alloc.c:147-202).
  First free block of the fs after the metadata is therefore the root directory block (mkdir.c:73-81).
- lost+found: `ext2fs_mkdir`, then up to 11 `ext2fs_expand_dir` calls: it stops when size >= 16 KiB and >= 2 blocks
  (mke2fs.c:573-585): BS 1024 -> 12 blocks, 2048 -> 8, 4096 -> 4, 8192 -> 2, 16384 and larger -> 2. Blocks are the next free ones.
  With `inline_data`, `ext2fs_mkdir2` makes lost+found inline (ino >= 11, mkdir.c:54-56) and `expand_dir` converts it; the **root
  is never inline** (`ino == 2`).
- Directory block: `.` `rec_len 12`, `..` the rest (minus 12 with metadata_csum); tail `0xDE` entry with the csum (newdir.c:29-93).
  Root/lost+found `i_links_count 2`; `lost+found` mode 0700 (`fs->umask = 077`, mke2fs.c:558); root mode 0755.
  Root inode ownership/perms from `-E root_owner / root_perms` (mke2fs.c:489-518).
- Resize inode (7): `ext2fs_alloc_block(goal = sb_blk + desc_blocks + reserved + 2 + itable blocks)`, i.e. the first free block at or after
  that number; `i_mode 0100600`, links 1, `i_size = (apb^2 + apb + 12) * BS`, dind in `i_block[13]` (index 13 = EXT2_DIND_BLOCK),
  `i_blocks` counts the dind block + each reserved-gdt block + backup gdt copies (res_gdt.c:82-249).
- Journal: after the resize inode (section 5). Quota files then orphan file: next free blocks from `goal` 0/parent (sections 6-7).
- Data of `-d`: next free blocks, first-fit (section 9).
- Reserved inodes: with metadata_csum, inodes 1..10 are written as zeroed inodes with correct checksums (mke2fs.c:339-362, 471-473);
  inodes 3 (usr quota) and 4 (grp quota) are rewritten by the quota code; inode 5, 6, 9, 10 stay zero; bad-block inode 1 is created via
  `create_bad_block_inode` (mke2fs.c:588-601); `reserve_inodes` marks 3..10 used (:603-610).

## 9. `-d <directory>` (misc/create_inode.c) and how files land

Path: `populate_fs3` (create_inode.c:1189) -> `__populate_fs` (939): `chdir`, `scandir` alphabetical, per entry `lstat`, hard links via
`add_link`, then by type: regular `do_write_internal` (768), directory `do_mkdir_internal` -> `ext2fs_mkdir2` (378), symlink `ext2fs_symlink`,
special `do_mknod_internal` (260); then `set_inode_extra` (123) and `set_inode_xattr` (151).

| Item | Rule (traced) | Pointer |
|---|---|---|
| source kind | a **regular file** argument is parsed as a tarball (libarchive), `-` is stdin tar; a directory is walked | create_inode.c:1222-1240 |
| populate flags | `POPULATE_FS_LINK_APPEND` default: new dirents appended, not reusing holes; `-E no_copy_xattrs` | mke2fs.c:106, 948-950; create_inode.c:1215-1217 |
| new file inode | `ext2fs_new_inode(parent, ...)`; `i_mode` from host (type forced REG), times now, links 1, `i_size = st_size` set **before** data | create_inode.c:811-831 |
| mapping choice | `inline_data` feature -> `EXT4_INLINE_DATA_FL` + `ext2fs_inline_data_init`; else `extents` feature -> `ext2fs_extent_open2` on a zero `i_block` (header magic 0xF30A, `eh_entries 0`, `eh_max 4`, depth 0) and `EXTENTS_FL`; else block map | create_inode.c:834-854; extent.c:250-263 |
| flags copied | host `lsattr` flags `& COPY_FLAGS_MASK` (immutable, append, nodump, noatime, projinherit, casefold, ...); **EXTENTS_FL is not copied**; VERITY only with libfsverity | create_inode.c:53-58, 845, 984-985 |
| data copy | `try_lseek_copy` (SEEK_DATA/SEEK_HOLE), else FIEMAP, else whole file | create_inode.c:476-509, 727-739 |
| **hole creation** | in `copy_file_chunk`, every **BS-sized piece of the host file that is all zero is skipped** (`memcmp` with a zero block); only non-zero pieces are written with `ext2fs_file_write` at their offset. Holes come from zero **content**, not from host sparseness; a dense host file with zero blocks and a sparse one give the same image | create_inode.c:437-474, 458-465 |
| unwritten extents | never made: `-d` never passes `BMAP_UNINIT`/fallocate | fileio.c:492-496; no fallocate in create_inode.c |
| punch | `punch.c` is not called by `-d` (grep: no match) | create_inode.c |
| owner | `set_inode_extra` sets uid/gid (incl. high halves), permission bits and a/c/mtime from the host `stat` **after** the data; `i_ctime` is copied too | create_inode.c:123-148 |
| quota | not updated (section 6) | create_inode.c (no match) |
| xattrs | host `llistxattr` copied (`security.*`, `user.*`), unless `no_copy_xattrs`; `ENOTSUP` ignored | create_inode.c:151-248 |
| names | no htree: `ext2fs_link` only appends in linear blocks (expand dir on `DIR_NO_SPACE`); an indexed directory needs `e2fsck -fD` | create_inode.c:303, 817 |
| lost+found | an existing `lost+found` in the source directory is reused, not recreated | create_inode.c:1088-1090 |

Allocation of file blocks (traced): `ext2fs_file_write` -> `ext2fs_bmap2(BMAP_ALLOC)` -> `extent_bmap` (bmap.c:203-278):
goal = physical block of `lblk-1` when `lblk-1` is mapped, **otherwise 0, which means the first free block of the fs**
(retval is 0 for an unmapped `lblk-1`, so `ext2fs_find_inode_goal` is not used, bmap.c:248-251); `ext2fs_alloc_block3` takes the
first zero bit at or after the goal (alloc.c:225-264, 147-202), zeroes the block, and `ext2fs_extent_set_bmap(lblk, pblk)` maps a
**single** block (extent.c:1266). Therefore: consecutive written blocks are physically consecutive; a block after a hole gets the
lowest free block, which on a fresh fs is the block right after the previous data (earlier holes in the metadata area get
filled first, section 4).

Extent merging (`ext2fs_extent_set_bmap`, extent.c:1400-1441): mapping an unmapped block extends the neighbour extent when
logically and physically adjacent and `e_len < EXT_INIT_MAX_LEN - 1` (EXT_INIT_MAX_LEN = 32768, ext3_extents.h:99), so **an extent made
by `-d` never exceeds 32767 blocks**; 32768 contiguous blocks make two extents (32767 + 1). Extents made by fallocate (journal) may reach
32768 (`max_init_len`). A written 32769-block file is 32767 + 2.

Extent tree growth under append (all traced, extent.c:906-1161, 1168-1242; ordering of `-d` writes is ascending):

| Event | Rule | Result |
|---|---|---|
| 1..4 extents | in `i_block` (`eh_max 4`, 60 bytes, `EXT4_EXTENTS_FL`) | depth 0 |
| 5th extent | root full -> `extent_node_split(expand_allowed)` at level 0: **all 4** entries move to a new leaf block, root keeps 1 index (depth 1); the new extent is then inserted after | leaf has 5; leaf `eh_max = L` |
| leaf full, append at end of file | `splitting_at_eof` (current extent last in its leaf and every parent index last) -> `no_balance`, `tocopy = 1`: the **last 1** entry moves to a new leaf, then the new extent follows it | old leaf keeps `L-1`, new leaf has 2 |
| leaf full, insert in middle | half split `tocopy = entries/2` | two half-full leaves |
| root index full (4 leaves) and another leaf is needed | split the parent first: level 0 -> all 4 index entries move to a new index block (depth +1), root keeps 1 | depth 2; deeper the same way, index block capacity `L` |
| new index/leaf block goal | first block of the node being split minus one cluster, rounded to a cluster, then first free | extent.c:948-965, 1044-1050 |
| checksum | `ext2fs_extent_block_csum_set` on every new node (tail after `12 + eh_max*12`) | extent.c:1075 (function not read: **assumed** layout) |
| `i_blocks` | +1 block per node block added | extent.c:1148-1153 |

Leaf capacity `L = (BS-12)/12`: 1024: 84; 2048: 169; 4096: 340; 8192: 681; 16384: 1365; 32768: 2730; 65536: 5460
(extent.c:1062-1064; extent header 12 bytes, extent and index entries 12 bytes). Derived thresholds for ascending single-block extents:
leaf `k` (k >= 2) exists from extent number `(k-1)*(L-1)+2`; depth 1 holds at most `4L-3` extents (L=340: 1357; L=84: 333); a 4-leaf
tree needs extent number `>= 3L-1` (1019 at 4096); **depth 2 starts at extent `4L-2`** (1358 at 4096; 334 at 1024). The numbers in
EXT4-EXTENTS-005/006/007/011 (`340`, `1021..1360`, `1360`) assume balanced full leaves and are off by a few extents for `-d`: leaves
hold `L-1` after their split, not `L` (derived). Depth 3 and above: each full node keeps `cap-1` entries, capacity of depth `d`
about `4*(L-1)^(d-1)` leaf-level extents (derived approximation); `ext2fs_max_extent_depth` (extent.c:1746) is used only by the checker, the
writer does not stop at it (set_bmap has no depth check), so depth beyond e2fsck's limit can be written.
`ext2fs_file_block_offset_too_big`: lblk >= 2^32-1 -> `EXT2_ET_FILE_TOO_BIG` (bmap.c:280-300).

Cost (traced from the rules): every extent in these records is one non-zero host block, i.e. one data block plus 1/(L-1) of a node
block; a 2,370,816-extent file at BS 1024 needs about 2.4 GB of image and a 4.7 M-block host file (sparse is enough).

Other `-d` forms: symlinks `ext2fs_symlink` (fast < 60 bytes unless inline), devices `i_block[0]` encoded (create_inode.c:318-330),
directories `ext2fs_mkdir2` with `COPY_FLAGS_MASK` flags (create_inode.c:399). File type bits from host.

## 10. `-O extent` / `^extent`, `-O huge_file`, `-O 64bit`, `-O bigalloc`, `-O metadata_csum`, `-O inline_data`

| Option | Writes / effect (traced) | Pointer |
|---|---|---|
| `extent` | `EXT3_FEATURE_INCOMPAT_EXTENTS` 0x40; root, lost+found, journal, quota, orphan, resize? (resize inode is **always block-mapped**, FIXME-64 comment) and `-d` files get `EXTENTS_FL` | mkdir.c:113-116; res_gdt.c:89; quotaio.c:298; orphan.c:150 |
| `^extent` | root/lost+found: `i_block[0] = blk` (block map); journal and orphan file via block map and indirect blocks; quota file block-mapped | mkdir.c:116; fallocate.c:843-870 |
| `huge_file` | sets the feature only at mke2fs; `i_blocks` unit stays 512 until a file exceeds 2^32 sectors | mke2fs.c:3360-3366 |
| `64bit` | `s_desc_size = 64`, `s_blocks_count_hi`; needs extents; > 2^32 blocks clears resize_inode | initialize.c:302-304; mke2fs.c:2385 |
| `bigalloc` | `s_log_cluster_size` from `-C` or `BS*16`; `s_first_data_block 0`; `s_clusters_per_group = BS*8` clusters (or `-g`); `s_blocks_per_group = clusters*ratio`; inode ratio raised to the cluster size; `fix_cluster_bg_counts`; warns if cluster > 16 * BS | mke2fs.c:2480-2501, 2764-2769; initialize.c:236-264 |
| `metadata_csum` | `s_checksum_type = 1`; superblock csum at 0x3FC; group desc csum + bitmap csums; inode csum (lo 0x7C, hi 0x82); extent block, dir block, orphan block csums; `s_checksum_seed` only when metadata_csum_seed | mke2fs.c:3393-3397, 3488-3489; csum.c:716-760 |
| `^metadata_csum` | no group-descriptor checksum at all unless `uninit_bg` is added (profile ext4 lacks it): no BG flags, no `bg_itable_unused` | mke2fs.c:2741-2744; initialize.c:530-562 `csum_flag` |
| `inline_data` | files in `-d` get `EXT4_INLINE_DATA_FL`; > 60 bytes (+ ea) expands to extent/block map; needs inode size >= 256 | create_inode.c:834-835; mke2fs.c:2833-2840; fileio.c:347-415 |
| `^dir_index`, `^resize_inode`, `^flex_bg` | clear the corresponding default; no guard except resize/sparse and flex size | mke2fs.c:2775-2781, 2806-2811 |
| `sparse_super2` | `-E num_backup_sb=0..2` | mke2fs.c:951-965, 2901-2906 |

## 11. `-E` options the inputs rely on

| Option | Effect | Guards | Pointer |
|---|---|---|---|
| `quotatype=` | section 6 | needs value | mke2fs.c:1141-1162 |
| `lazy_itable_init[=0|1]` | section 3 | | :1079-1083 |
| `assume_storage_prezeroed` | itable not zeroed, journal lazy | | :1084-1088, 3331-3341 |
| `lazy_journal_init` | skip zeroing of the journal | | :1089-1094 |
| `offset=N` | image starts N bytes in; with no explicit size the fs shrinks by N | | :921-933, 2709-2719 |
| `resize=N` | reserved gdt for growth to N blocks: needs `N > current`; `rsv_gdb` capped at BS/4; rev 0 refused | `resize` must precede `desc-size` | :1002-1058 |
| `stride`, `stripe_width` | sb fields; stride shifts non-flex tables | warns if width % stride | :973-1001, 1236-1240 |
| `root_owner`, `root_perms` | root inode uid/gid/mode | | :1095-1121; 489-518 |
| `num_backup_sb` | 0..2, only with sparse_super2 | > 2 usage error | :951-965 |
| `packed_meta_blocks` | tables contiguous from the start, journal goal 0 | needs flex_bg | :966-972; 3512-3514 |
| `orphan_file_size=N` | orphan file blocks | N > 0 | :1185-1199 |
| `encoding`, `hash_seed`, `mmp_update_interval`, `test_fs`, `discard`/`nodiscard` | as named | | :877-921, 1077, 1137-1139, 1165-1184 |
| profile `[fs_types] options=` | parsed before the command line | | mke2fs.c:2673-2684 |

Any unknown token prints the option list and exits (:1200-1235).

## 12. Base layouts

All layouts below are for a **fresh, zero-filled, never-mounted** image written by mke2fs v1.47.4 with `-U`/timestamps free. Where a
number depends on the image size the record leaves open, two concrete geometries are given (chosen because they are the
smallest-effort probes the records name; the size is the choice of the builder, say so in the build):

- **G1** = `mke2fs -t ext4 <img> 64M`: BS 1024 (small), 65536 blocks, 8 groups, 16384 inodes.
- **G2** = `mke2fs -t ext4 -b 4096 <img> 64M`: BS 4096, 16384 blocks, 1 group, 16384 inodes. (Same as the size named by EXT4-QUOTA-685.)

### 12.1 Common structure offsets (valid for every base with 256-byte inodes, 64-byte descriptors)

| Structure | Where | Size | Checksum | Mark |
|---|---|---|---|---|
| boot area | byte 0..1023 | 1024 | none (`zap_sector` clears sectors 0-1 only with ZAP_BOOTBLOCK, mke2fs.c:3596-3598 compiled-in conditional) | traced |
| primary superblock | byte 1024 (block 1 for BS 1024, block 0 for BS > 1024) | 1024 | `s_checksum` 0x3FC, crc32c of sb[0..0x3FB] (when metadata_csum) | traced (closefs.c:192-233, 435; ext2_fs.h:778) |
| backup superblocks | first block of groups 1, 3, 5, 7, 9, 25, 27, 49, ... (sparse_super: group 0, 1 and powers of 3, 5, 7; sparse_super2 `-E num_backup_sb`) | 1024 | recomputed | traced closefs.c:36-55, 253-271 |
| backup superblock content | same as the primary except `s_block_group_nr = group` (capped 65535) and **`s_state` has `EXT2_VALID_FS` cleared** (state 0) and `journal_needs_recovery` cleared | | | traced closefs.c:327-328, 263 |
| group descriptor table | block after the superblock (`first_data_block + 1`, i.e. block 2 for BS 1024, block 1 otherwise), `desc_blocks` blocks, backup copies after each backup superblock | 64 B per group | `bg_checksum` at desc+0x1E, `crc16` (gdt_csum) or crc32c low 16 bits over `[seed][group][desc with csum 0]` (metadata_csum) | traced csum.c:716-770; ext2_fs.h:189-214 |
| descriptor field offsets | bb 0x00, ib 0x04, it 0x08, free_blocks 0x0C, free_inodes 0x0E, used_dirs 0x10, flags 0x12, block_bitmap_csum_lo 0x18, inode_bitmap_csum_lo 0x1A, itable_unused 0x1C, checksum 0x1E, hi parts at 0x20-0x3B (bb_hi, ib_hi, it_hi, ..., itable_unused_hi 0x32, bb_csum_hi 0x38, ib_csum_hi 0x3A) | | | traced ext2_fs.h:189-214 |
| reserved GDT | the next `s_reserved_gdt_blocks` blocks after the GDT in each backup group and group 0 | | | traced alloc_sb.c:44-80 |
| block bitmap, inode bitmap, inode table | flex_bg: section 4, usually all in group 0; else per group | 1 block, 1 block, `ceil(ipg*256/BS)` blocks | bitmap csums in the descriptor (lo16 + hi16) when metadata_csum | traced (bitmap content and csum computation **assumed**: rw_bitmaps.c not read) |
| inode N | `group = (N-1)/ipg`, offset `inode_table(group)*BS + ((N-1) % ipg) * 256` | 256 | `i_checksum_lo` 0x7C, `i_checksum_hi` 0x82 (needs `i_extra_isize >= 4`), crc32c(seed, ino, generation, inode) | traced csum.c:700-714; ext2_fs.h:452-504 |
| `i_block` | inode + 0x28, 60 bytes | | | traced ext2_fs.h:472 |
| extent header in `i_block` | inode + 0x28: magic 0xF30A (bytes 0A F3), `eh_entries` +2, `eh_max` +4 = 4, `eh_depth` +6 = 0, `eh_generation` +8; first extent at +12: `ee_block` +0, `ee_len` +4, `ee_start_hi` +6, `ee_start_lo` +8 | 12 + 4*12 | none in inode | traced extent.c:250-263, 855-870 |
| `i_extra_isize` | 32; `i_crtime` = now | | | traced inode.c:1065-1069 |
| journal superblock | logical block 0 of the journal | BS | none (jbd2 v2 csum off) | traced mkjournal.c:46-84, 333-337 |

Superblock values common to all ext4-profile bases (traced): `s_rev_level 1`, `s_first_ino 11`, `s_inode_size 256`, `s_min_extra_isize` and
`s_want_extra_isize` 32 (initialize.c:215-219), `s_state 1`, `s_errors 1` (continue; profile `errors`/`-e`), `s_max_mnt_count -1`,
`s_def_hash_version 1` (half_md4), `s_log_groups_per_flex 4`, `s_checksum_type 1`, `s_creator_os 0` (Linux), `s_flags` signed-hash
bit 0x1 or unsigned 0x2 **by the platform's `char` signedness** (initialize.c:577-582, x86 signed), `s_default_mount_opts 0xC`
(acl|user_xattr, assumed values of the constants), `s_desc_size 64`, `s_kbytes_written` nonzero (mke2fs.c:3360-3366), `s_jnl_backup_type 1`,
`s_overhead_clusters` = used clusters after table allocation + journal blocks + first-data cluster (mke2fs.c:3549-3556, 3668, 3714-3716),
`s_checksum_seed = crc32c(~0, uuid)` with metadata_csum_seed (mke2fs.c:3393-3395; 0x270), `s_lpf_ino` 0 (never set).

### 12.2 Worked geometry G2 (`-t ext4 -b 4096`, 64 MiB; derived from the traced rules)

| Quantity | Value | Derivation |
|---|---|---|
| blocks / groups | 16384 / 1 | size arg in 4096 units; bpg 32768 |
| inode ratio, inodes | 4096 (`small`), 16384 | mke2fs.c:2503-2510, 2877; itable 1024 blocks, ipg 16384 |
| reserved GDT | 7 | `max_blocks 16777216`, `rsv_groups 512`, `ceil(512/64) - 1` |
| r_blocks | 819 | `5.0*16384/100` truncated |
| block 0 | superblock at byte 1024 | |
| block 1 | GDT (1 block; descriptor 0 at byte 4096) | |
| blocks 2-8 | reserved GDT | |
| block 9 | block bitmap | first free after reserved GDT |
| block 25 | inode bitmap | `table_offset` 16 (one-group last flex group) |
| blocks 41-1064 | inode table (inode N at `41*4096 + (N-1)*256`; root inode 2 at byte 168192) | |
| blocks 10-24, 26-40 | free holes (first-fit fills them) | |
| block 10 | root directory (1 block, 1 extent) | first free |
| blocks 11-14 | lost+found (4 blocks, one extent of 4) | section 8 |
| block 1065 | resize inode dind block | goal 1034 lands in the table, first free = 1065 |
| journal | 1024 blocks (4 MiB), inode 8, 3 extents: 15-24 (10), 26-40 (15), 1066-2064 (999), `s_jnl_blocks` mirrors them | mkjournal goal 0, any-length runs (section 5) -- **derived; `fallocate` helper not followed line by line: unobserved** |
| quota inodes 3, 4 | file 6144 bytes, 2 blocks (1 extent of 2); `i_blocks 16` | after the journal |
| orphan file inode 12 | 32 blocks, `i_size 131072` | after the quota files |
| file length | 67108864 bytes | tail zeroing |

G2 free-space accounting, bitmap padding, `bg_itable_unused` (assumed `ipg - 12` before orphan etc. then updated by `ext2fs_inode_alloc_stats2`),
`bg_flags` (INODE_UNINIT cleared by first inode allocation in the group, BLOCK_UNINIT cleared by table allocation, INODE_ZEROED absent with
lazy_itable_init) are **assumed**: rw_bitmaps.c, alloc_stats and csum bitmap code were not read.

### 12.3 Worked geometry G1 (`-t ext4`, 64 MiB, BS 1024)

| Quantity | Value | Derivation |
|---|---|---|
| blocks / first data block / groups | 65536 / 1 / 8 (bpg 8192, last group 8191 blocks) | initialize.c:181, 294 |
| inodes | 16384 (ratio 4096), ipg 2048, itable 512 blocks/group | |
| reserved GDT | 256 (capped at BS/4) | `max_blocks 67108864`, `rsv_groups 8192`, `512 - 1 = 511 -> 256` |
| flex table_offset | 8 (last flex group with 8 groups) | alloc_tables.c:126-139 |
| block 1 / 2 / 3-258 | superblock / GDT / reserved GDT | |
| blocks 259-266 | block bitmaps of groups 0..7 | first free |
| blocks 267-274 | inode bitmaps | `bb + 8` |
| blocks 275-4370 | inode tables (512 blocks each) | |
| block 4371 | root directory | first free |
| blocks 4372-4383 | lost+found, 12 blocks | |
| block 4384 | resize inode dind (goal 772 inside tables) | |
| journal | 4096 blocks starting at 16385 (group 2 start = 1 + 2*8192), 1 extent | midpoint group 2 (ties keep lowest), mkjournal.c:248-272 |
| quota file | 6 blocks of 1024, 1 extent | |
| orphan file | inode 12, 32 blocks | |
| file length | 67108864 | |

### 12.4 Per `base_layout` line

**fresh image** (EXT4-EXTENTS-010/6050/934/944/956/983, EXT4-QUOTA-4260/4261/667/668/688/707/743): the layout is whatever the options in the
edit give; for the records that name no options use G1 or G2 above with the profile defaults of the build. `traced` for formulas.

**EXT4-DIR-002** (`mke2fs -O filetype`, then mount + files; used by EXT4-INV-EXTENTS-017/018): as written the command is a **bare
`mke2fs`** with no `-t`: fs_type `ext2` (section 1). Layout: features sparse_super,large_file,filetype,resize_inode,dir_index,ext_attr
only; **no extents, no journal, no flex_bg, no metadata_csum**; 128 or 256-byte inodes: `[defaults] inode_size 256` applies to every type
(mke2fs.conf.in:6), `blocksize` and ratio by size type; root and lost+found are block-mapped (`i_block[0]` = the dir block). Files the
kernel makes afterwards on a mounted ext2-profile fs are block-mapped (no `extents` feature, unless the kernel mounts it through
the ext4 driver, which then creates extents only if the feature is on). The extent-header edits of the two users (INV-EXTENTS-017/018) need
`-t ext4` or `-O extent` explicitly; with `-t ext4` the base is G1/G2 plus the mounted files. Group descriptors are 32 bytes (no 64bit),
no checksums (no csum feature unless `uninit_bg`/`metadata_csum` is added). traced.

**EXT4-JOURNAL-002** (`mke2fs -O has_journal,extent`, `mkfs.ext4` named in how; used by EXT4-INV-EXTENTS-8100): with the program name
`mkfs.ext4` the ext4 profile applies (G1/G2 form: journal inode 8, extents, csum, 64bit). With `mke2fs -O has_journal,extent` (program
`mke2fs`) it is an **ext2 profile plus journal and extents**: no 64bit/flex_bg/metadata_csum/huge_file/dir_nlink/extra_isize
and no orphan file; journal size by the default table; inodes 256 bytes. Journal inode 8 extent-mapped at goal = midpoint group. traced.

**EXT4-QUOTA-001** (`mke2fs -t ext4 -O quota`; used by INV-QUOTA-001/3452/4001/8160/8260, QUOTA-010/690/693): G1 or G2 plus
quota inodes 3 (usr) and 4 (grp) as in section 6 (inode 3 at `itable + 512`, inode 4 at `itable + 768`; each: mode 0100600, flags 0x80010,
links 1, size 6144, `i_block` extent header with one extent of `ceil(6144/BS)` blocks); `s_usr_quota_inum 3` (0x240), `s_grp_quota_inum 4`
(0x244), `s_prj_quota_inum 0` (0x26C), `s_orphan_file_inum 12` (0x280). User file: header `11 1F C0 D9 | 01 00 00 00`, info
`604800, 604800, 0, 6, 0, 5`, one entry id 0, `curinodes 2`, `curspace = root + lost+found bytes` at file offset 5136 (entry) (G2: 4096 + 16384 =
20480; G1: 1024 + 12288 = 13312), limits 0. Group file likewise with magic `27 19 C0 D9`. traced/derived. Other writers in these
`base_build` lines (tune2fs, e2fsck, ext4 driver) are outside this trace.

**EXT4-QUOTA-005** (`-I 256 -O quota,project` without `-E quotatype`; used by EXT4-QUOTA-3500): as QUOTA-001 plus the project quota
inode **12** (`ext2fs_new_inode`), `s_prj_quota_inum 12`, file magic `14 3F C0 D9`; the orphan file moves to inode **13**; project dquot id 0 has the
same numbers (the project id of root/lost+found is 0, `i_extra_isize 32` includes `i_projid`). Feature `project` set (0x2000 ro_compat is
named, value assumed). traced.

**EXT4-QUOTA-008** (`-t ext4 -O quota,extent`): identical to QUOTA-001 because the ext4 profile already has `extent`. traced.

**EXT4-QUOTA-016** (several uid/gid files on a mounted quota volume; used by EXT4-INV-QUOTA-005): the mke2fs part is QUOTA-001; the kernel
updates the files afterwards. This trace stops at the mke2fs image: ids above 0 appear only after mounting (or after `e2fsck`). unobserved.

## 13. Traps (guards or defaults a build from intent would miss)

1. Bare `mke2fs` is **ext2** (no `[defaults] fs_type`, mke2fs.c:1465-1471; mke2fs.conf.in): any record whose how says "default features"/"ext4
   default" needs `-t ext4` or `mkfs.ext4` (EXT4-DIR-002, JOURNAL-002 bases, EXTENTS-651).
2. Images < 512 MiB default to **1024-byte blocks** and inode ratio 4096 (`small`); < 3 MiB: `floppy`. Every record that says BS 4096 must pass `-b 4096`.
3. `-t ext4 -O ...,^extent` **aborts** (64bit needs extents, mke2fs.c:2459-2465): EXT4-QUOTA-009 needs `^64bit` too.
4. `-b` > 4096 needs `-F` (non-interactive) and images with fewer than 2048 blocks get **no journal and no orphan file** (mkjournal.c:359-362,
   mke2fs.c:3675-3680): 64 MiB with BS 32768/65536 is 2048/1024 blocks; EXT4-QUOTA-034 at 65536 has no journal.
5. Quota files do not include `-d` files and are written before them; EXT4-QUOTA-016/024/025 style "ids with several owners" cannot come from
   `mke2fs -d` alone (needs mount, `e2fsck`, or `quotacheck`-style rewrite by another writer).
6. Quota file i_size is **6144** (6 tree blocks) for the single id-0 dquot, not 5120 (EXT4-QUOTA-685 text); `dqi_blocks 6`; at BS 4096 it is
   2 fs blocks, at 65536 one. A zero-usage dquot would be deleted and not written.
7. `-E quotatype=...` without `-O quota` makes no quota file; `quotatype=prj` alone turns on the `project` feature and forces 256-byte inodes.
   `-O project` alone makes no quota inode.
8. `project` quota inode is the first free inode (12), so the orphan file inode moves to 13; both are > `s_first_ino`, which is why they are
   counted/uncounted differently (mkquota.c:510-513).
9. `-d` makes holes only from all-zero **blocks of content**; the sparse/dense state of the host file is irrelevant; no unwritten
   extents and no `punch` ever; extents never exceed 32767 blocks; leaves end with `L-1` entries after a split at end-of-file, so
   thresholds in EXT4-EXTENTS-005..007/011 shift by a few extents and the first-leaf-full-plus-one case (011) comes out as `L-1` + 2.
10. `-d` sets uid/gid/mode/times from the host after writing, does not copy EXTENTS_FL, makes linear dirs only (no htree), appends
   dirents (`LINK_APPEND`), treats a regular-file argument as a tar archive, and needs a POSIX host (`chdir`, `scandir`, `lstat`).
11. Extent files with `inline_data`: `-d` files start inline and expand on write; with `inline_data` lost+found is created inline then expanded;
   the root never is.
12. `lazy_itable_init` is on by default: inode tables are not zeroed and `INODE_ZEROED` is clear, so reuse of a dirty image file gives garbage
   inodes (use a new file, `-E lazy_itable_init=0`, or `assume_storage_prezeroed`); mke2fs never truncates an existing file.
13. ext4 profile enables `orphan_file` and `metadata_csum_seed` by default: an inode (12/13) and 32+ blocks are used, `s_checksum_seed` is set,
    and they are cleared silently when `^has_journal` / `^metadata_csum` (mke2fs.c:2286-2296). The default orphan size has a macro precedence slip
    for >= 128Ki blocks (orphan.c:224-234); under that size it is 32 blocks.
14. Backup superblocks carry `s_state = 0` and `s_block_group_nr`; a field edit of the primary does not touch them; descriptor copies follow
    each backup superblock (closefs.c:390-413); sparse_super leaves only groups 0, 1, 3, 5, 7, 9, 25, 27, 49...
15. flex_bg leaves 15 free blocks between bitmaps and table when there is one group; first-fit data (root, lost+found, journal pieces) fills them,
    so inode-table adjacent blocks are not "after the table" (section 4, 12.2).
16. A journal made on a small flex_bg image can be 2-3 extents (any-length runs), so "journal is one extent" is false on G2-type images.
17. 64bit > 2^32 blocks: resize_inode cleared, inode count capped at 2^32-1, inode_ratio from `big`/`huge`; the image is a sparse file of full length
    (tail zeroing by `ftruncate`); EXTENTS-015/016 need `-O 64bit,extent` and an explicit size (not an existing smaller file).
18. Record `era` entries (`older:mke2fs v1.41.14`, `v1.42.4`, `v1.46.3`) cannot be traced here: only v1.47.4 was read. Known from the v1.47.4
    code: root and lost+found are extent-mapped when the feature is on (mkdir.c:113), contrary to the v1.41 text in EXT4-EXTENTS-651; the
    project-quota inode creation is in `quota_file_create` (quotaio.c:324-330); whether v1.46.3 differs is **unobserved**.

## 14. Coverage of the inputs

| Input group | Section |
|---|---|
| EXT4-EXTENTS-001..026 (`-d`, `-O extent`, 64bit) | 9, 10, 4, 3 |
| EXT4-EXTENTS-651 (older mke2fs) | 13.18 |
| EXT4-QUOTA-001/002/004/005/006/008/009/016/017/018/019/020/022/024/025/027/034/667/685/660/015 | 6, 7, 10, 13 |
| base_layout lines | 12.4 |
| recipe lines | none in the inputs |

Source files not in the tree and needed for full closure: `lib/ext2fs/rw_bitmaps.c`, `lib/ext2fs/alloc_stats.c` (bitmap content, `bg_itable_unused`,
BG flags), `lib/ext2fs/extent.c` `ext2fs_extent_block_csum_set` area (csum offsets), `lib/ext2fs/csum.c` bitmap/dir/inode csum bodies. All present in
the e2fsprogs tree; named here because they were not read (marked assumed above).
