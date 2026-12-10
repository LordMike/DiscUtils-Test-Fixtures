# Trace: e2fsck (e2fsprogs v1.47.4), builds of the quota and extent pilot records

Source tree: `e2fsprogs` = `C:/Users/MichaelBisbjerg/.cache/corpus-src/e2fsprogs/v1.47.4`. Pointers are `e2fsprogs:path:line symbol`.
Paths without a directory are in `e2fsck/` (`unix.c` = `e2fsck/unix.c`); `support/` = `lib/support/`; `ext2fs/` = `lib/ext2fs/`.
Marks: `traced` = followed in the code; `assumed` = not followed (reason given); `unobserved` = runtime state, Phase 2 must observe.
Inputs read: `.corpus-work/ext4/trace-pilot/inputs-e2fsck.jsonl` (18 lines, all build entries; no `recipe` line and no `base_layout` line).

## 0. Index: input record -> section

| record | e2fsck operation | section |
|---|---|---|
| EXT4-EXTENTS-018 | `-f -E bmap2extent` (extent rebuild, split at 32768) | 4, 5 |
| EXT4-QUOTA-001 | hide a visible quota inode (inode to 3 / 4) | 3.2 |
| EXT4-QUOTA-004, -017 | rewrite of an existing project quota file | 3.3, 3.5, 3.6 |
| EXT4-QUOTA-008, -009 | quota file rewrite with / without `extent` | 3.4, 3.5 |
| EXT4-QUOTA-016, -019 | usage computation (what is charged) | 3.7 |
| EXT4-QUOTA-018 | quota with `orphan_file` | 3.7, 3.9 |
| EXT4-QUOTA-020, -022, -024, -025, -027, -034 | quota file layout e2fsck writes | 3.5, 3.6 |
| EXT4-QUOTA-031 | limits and grace timers on rewrite | 3.8 |
| EXT4-QUOTA-693 | crash inside `move_quota_inode` | 3.2 |
| EXT4-QUOTA-7062 | `-f`, EA inode charging, rewrite on difference | 2, 3.7, 3.4 |
| `-f`, no option, `-y/-p/-n` | invocation, skip, answers | 1 |

## 1. Invocation of e2fsck (applies to every record)

**Path:** `main` -> `PRS` (option parse) -> open fs -> `check_super_block` -> `quota_init_context` -> `e2fsck_run` (passes 1..5, 1E) ->
`check_quotas` block -> cleanup (flush). Pointers: `e2fsck:unix.c:864 getopt`, `unix.c:1514-1531 open flags`, `unix.c:1885 check_super_block`,
`unix.c:1928-1936 quota_init_context`, `unix.c:1938 e2fsck_run`, `unix.c:2038-2059 check_quotas`, `unix.c:2074-2117 cleanup`. traced.

| item | behaviour | pointer |
|---|---|---|
| option letters | `panyrcC:B:dE:fvtFVM:b:I:j:P:l:L:N:SsDkz:`. No `-O`, no feature option: e2fsck cannot set a feature except through `-E bmap2extent` (4.3) and the repairs below | `unix.c:864` |
| `-p`/`-a`, `-n`, `-y` | at most one of them, else fatal | `unix.c:896-913` |
| `-n` | sets `E2F_OPT_NO` and then `E2F_OPT_READONLY`: nothing is written; hide-quota, orphan release, quota rewrite all skipped; every `fix_problem` answers no | `unix.c:1024-1025`, `unix.c:79` (`e2fsck_hide_quota`), `super.c:1297`, `problem.c:2558-2563` |
| `-p` | `def_yn` 1 unless the problem has `PR_PREEN_NO`; a problem without `PR_PREEN_OK` and with a prompt calls `preenhalt` (exit, nothing more is fixed) | `problem.c:2558-2563`, `2620-2621`, `2635-2637` |
| `-y` | answers yes to all prompts | `problem.c:2646`, `ask` |
| no `-p/-n/-y` | prompts on stdin for every `PROMPT_*` problem (interactive): a build must pass one of the three | `problem.c:2646` |
| `-f` | `E2F_OPT_FORCE`: skips the "clean, no check needed" exit in `check_if_skip`. Without `-f` a volume with `s_state` valid, no errors, no orphan_present, mount count and interval not due, is not checked at all (exit 0, nothing written, quota files untouched) | `unix.c:342-414`, force at `368`; orphan_file+orphan_present forces a check at `374-376` |
| `-E` tokens used | `bmap2extent` -> `E2F_OPT_CONVERT_BMAP`; `fixes_only` -> `E2F_OPT_FIXES_ONLY`; `no_optimize_extents`; `optimize_extents` | `unix.c:732-737`, `756-761` |
| mounted | refused (`Cannot continue, aborting`) in non-interactive mode when the device is mounted read-write; read-only runs only warn | `unix.c:237-287 check_mount` |
| `E2FSCK_FIXES_ONLY` env | same as `-E fixes_only` | `unix.c:1040-1041` |
| mutual refusal | `-n` with `-D`, `-c`, `-l/-L`; `-D` with `fixes_only`; `bmap2extent` with `fixes_only`: fatal | `unix.c:1008-1023`, `1042-1053` |
| final state | on a writable run with a valid fs: `s_state = VALID_FS`, `s_lastcheck`, `s_mnt_count = 0`, error info cleared, `ext2fs_set_gdt_csum`, superblock flush; this happens even when nothing else changed | `unix.c:2079-2097`, `2107-2117` |
| the quota loop runs only if | `ctx->qctx` non-NULL (feature `quota` set at open) and `!ctx->invalid_bitmaps` | `unix.c:1928`, `2039` |

Default: quota feature at open decides `qctx`; no other default is taken from `mke2fs.conf` (e2fsck reads `e2fsck.conf`, `unix.c:1055-1077`, only `no_optimize_extents`, `inode_count_fullmap`, report options). traced.

Writes when the run changes nothing: only the superblock fields of the final-state row (above). The block bitmaps/inode tables are untouched. A build that
needs "e2fsck did not change X" must still expect `s_lastcheck`, `s_mnt_count`, `s_state` and the superblock/group-descriptor checksums to change. traced.

## 2. `-f` (EXT4-QUOTA-7062, and the options-less e2fsck runs)

`-f` alone has no code of its own besides `check_if_skip` (above). Everything below happens only because pass 1 and the end-of-run quota block run on every forced check. traced.
For EXT4-QUOTA-7062 see 3.7 (EA inode charging) and 3.4 (when the file is rewritten): the rewrite needs `needs_writeout` (usage differs from the file) AND an
answer yes to `PR_6_UPDATE_QUOTAS`; with `-f` alone and no `-y/-p` the run asks (interactive).

## 3. Quota

### 3.1 Data flow (all quota behaviour, one table)

| step | function | what it does | pointer |
|---|---|---|---|
| a | `check_super_block` | `e2fsck_validate_quota_inodes` (clears an invalid `s_*_quota_inum`), then `e2fsck_hide_quota` | `super.c:1361`, `1381`; `quota.c:69-127` |
| b | `release_orphan_inodes` | only if `s_last_orphan != 0` or `orphan_present`, not `READONLY`: loads quota usage and limits from the files (`QREAD_USAGE|QREAD_LIMITS`), applies orphan truncation/removal, rewrites ALL quota files | `super.c:509-583`, `1297`, `266-315` |
| c | `main` | `quota_init_context(&qctx, fs, 0)`: one in-memory dict per quota type whose `s_*_quota_inum != 0` | `unix.c:1931`; `support/mkquota.c:294-332` |
| d | pass 1 | per inode `quota_data_add` (bytes) and `quota_data_inodes` (+count) into the dicts | `pass1.c:3598-3609` |
| e | passes 1b, 1E, 2, 3, 4 | corrections: `quota_data_sub` / `quota_data_inodes(-1)` | `pass1b.c:714-751`, `extents.c:216,275`, `pass2.c:1949-1956`, `pass4.c:70`, `rehash.c:1105-1111` |
| f | end of `main` | per type with `s_*_quota_inum != 0`: `quota_compare_and_update` (reads the file, compares); if different or error AND `fix_problem(PR_6_UPDATE_QUOTAS)` yes: `quota_write_inode` (full rewrite) | `unix.c:2038-2059` |

Types: `USRQUOTA 0`, `GRPQUOTA 1`, `PRJQUOTA 2` (`support/quotaio.h:45-50`). Superblock field per type: `s_usr_quota_inum`, `s_grp_quota_inum`,
`s_prj_quota_inum` (`support/quotaio.h:250-265 quota_sb_inump`). Reserved inode per type (`quota_type2inum`): user 3 (`EXT4_USR_QUOTA_INO`), group 4
(`EXT4_GRP_QUOTA_INO`), project = whatever `s_prj_quota_inum` holds (`support/quotaio.c:52-66`). traced.

### 3.2 Hide a visible quota inode (EXT4-QUOTA-001, -693)

**Path:** `check_super_block` -> `e2fsck_hide_quota` -> `fix_problem(PR_0_HIDE_QUOTA)` -> `move_quota_inode`. `quota.c:69-98`, `19-67`. traced.

Guards (`quota.c:79-96`):
- skipped when `E2F_OPT_READONLY` (`-n`) or feature `quota` not set;
- per type: acts only if `s_*_quota_inum != 0` AND `!= quota_type2inum(type)`. For the project type `quota_type2inum` returns the superblock value itself,
  so a project quota inode is never moved. Only user and group files can be moved, and only to inode 3 / 4;
- `PR_0_HIDE_QUOTA` is `PROMPT_NONE`, `PR_PREEN_OK`: no question is asked, answer is `def_yn` (`problem.c:439-441`, `2626-2630`);
- an error in `move_quota_inode` makes the loop `continue` WITHOUT updating the superblock (`quota.c:90-91`).

`move_quota_inode(from, to, type)` (`quota.c:19-67`):
1. `ext2fs_read_bitmaps` (inode bitmap needed).
2. read inode `from` (128-byte `struct ext2_inode`: the extra fields are not read).
3. set `i_links_count = 1`, `i_mode = S_IFREG|0600`, `i_flags = EXT2_IMMUTABLE_FL`, plus `EXT4_EXTENTS_FL` if feature `extent` is set (flag is set from the
   feature, not from the real mapping type of the old inode: a block-mapped quota file on an extent volume gets `EXTENTS_FL` with a block-map `i_block`).
   All other fields (`i_uid`, `i_size`, `i_blocks`, `i_block[]`, times) come from the old inode.
4. `ext2fs_write_new_inode(to)`: unconditionally overwrites inode 3 or 4 (no check that it is free or cleared); sets `i_extra_isize = 32` (large inodes),
   `i_crtime = now`, fills zero atime/ctime/mtime with now (`ext2fs/inode.c:1038-1074`).
5. `ext2fs_unlink(ROOT, "aquota.user" | "aquota.group", from)`. Name built by `quota_get_qf_name(type, QFMT_VFS_V1)` = `"aquota" "." "user"|"group"` (`support/quotaio.c:71-79`, `28-34`).
   A failure here returns the error AFTER step 4: that is the crash/error state of EXT4-QUOTA-693 (inode 3/4 written, old inode and root entry still there, superblock unchanged).
6. `ext2fs_inode_alloc_stats(from, -1)`; old inode zeroed (`memset` + `ext2fs_write_inode`). Blocks of the file are not freed and not copied: they stay referenced by `i_block` of the new inode.
7. back in the caller: `*quota_sb_inump = to`, `ext2fs_mark_super_dirty`.

The inode bitmap bit of `to` (3 or 4) is not touched here (that reserved inodes are marked in use by mke2fs: `assumed`, mke2fs not traced here). The root directory entry is removed; the link count of the root and
the inode link counts are repaired in later passes if needed. Inodes 3/4 and the old inode need pass-1 treatment: see 3.3. traced.

Preconditions a build must create (not made by mke2fs 1.47.4, see 3.5): a superblock `s_usr_quota_inum` (or group) that is non-zero and not 3 (4), pointing at a regular inode with the file, and a root entry `aquota.user` (`aquota.group`) linking it. `mke2fs -O quota` here writes 3 and 4
(`support/quotaio.c:323` takes `quota_type2inum`), so plain `mke2fs -t ext4 -O quota` followed by e2fsck gives hide = no-op. EXT4-QUOTA-001's `how` as written produces no move. unobserved for the old-tool route (needs tune2fs 1.42.x, outside the sources).

### 3.3 Validation of the quota inode numbers and of the inodes (EXT4-QUOTA-004, -017, -001)

`e2fsck_validate_quota_inodes` (`quota.c:100-127`, called at `super.c:1361`): for each type, if `s_*_quota_inum` is non-zero and is one of
bad(1), root(2), boot loader(5), undel dir(6), resize(7), journal(8), exclude(9), replica(10) or `> s_inodes_count`, and `PR_0_INVALID_QUOTA_INO` is answered yes
(`PROMPT_FIX`, no `PR_PREEN_OK`: `-p` halts, `problem.c:514-516`), the field is set to 0. Inode 3 and 4 and numbers 11..`s_first_ino-1` are accepted (the check at `quota.c:112-121` does not test `< first_ino`).
No check that feature `project` is set when `s_prj_quota_inum != 0`, or that feature `quota` is set at all (nothing in `super.c` refers to either except the lines above). traced.

Pass 1 (`pass1.c:1725-1879` if-chain over inode numbers, `quota_inum_is_reserved` at `1826`):
- `quota_inum_is_reserved(ino)` is true for 3, 4 and for the number in `s_prj_quota_inum` (any value, since `quota_type2inum(PRJQUOTA)` is the field), `pass1.c:1196-1205`.
  A project quota inode of ordinary number (>= `s_first_ino`) therefore goes through the quota branch, not the regular-file branch.
- if feature `quota` is set and the number equals one of the three superblock fields (`quota_inum_is_super`, `pass1.c:1180-1189`): not a regular file -> `PR_1_QUOTA_BAD_MODE`
  (`PROMPT_CLEAR`, `PREEN_OK`) sets `i_mode = S_IFREG` (no permission bits); then `check_blocks` (mapping check, quota not charged: see 3.7), `continue` (`pass1.c:1828-1841`).
- otherwise (a reserved quota inode not named by the superblock): if `i_links_count || i_blocks || i_block[0]`, `PR_1_QUOTA_INODE_NOT_CLEAR` (`PREEN_OK`) zeroes the inode (`pass1.c:1842-1852`). This is what happens to inode 3/4 on a volume whose superblock names another inode.
- pass 4 skips the project inode, orphan file inode, bad inode and 2 < ino < first_ino (`pass4.c:212-215`): no link count repair for them.
- `PR_1_QUOTA_INODE_NOT_HIDDEN` exists (`problem.c:1073`) but no use was found in `unix.c`, `super.c`, `pass1.c`, `pass1b.c`, `pass2.c`, `pass4.c`, `extents.c`, `quota.c` (grep of those files for `quota`): the hide is done in `e2fsck_hide_quota` only. traced for those files, other files `assumed`.

e2fsck never creates a quota inode: with `s_*_quota_inum == 0` no dict exists (`support/mkquota.c:315`), the loop at `unix.c:2043` skips the type, so a missing project inode stays missing,
and `quota_file_create`'s branch that allocates a project inode (`support/quotaio.c:324-330`) is unreachable from e2fsck (`quota_write_inode` skips types without dict, `support/mkquota.c:195-197`). That
matches the record text "does not create the inode". traced.

### 3.4 When e2fsck rewrites a quota file (EXT4-QUOTA-008, -009, -016, -7062)

Two routes, both call `quota_write_inode(qctx, 1 << type)`:

**Route A, end of run** (`unix.c:2042-2057`): per type with `s_*_quota_inum != 0` (`unix.c:2043`):
1. `quota_compare_and_update(qctx, type, &needs_writeout)` (`support/mkquota.c:626-678`): opens the existing file (`quota_file_open`, ino 0 = take the superblock number), scans every
   entry (`qtree_scan_dquots`), and per entry: creates the dict entry when e2fsck did not count that id (`get_dq`), marks it SEEN, flags inconsistency when `curspace` or `curinodes` differ
   (`scan_dquots_callback`, `mkquota.c:534-575`), copies the four limit fields from the file into the dict (`update_limits = 1`), does not copy usage (`update_usage = 0`) and does not copy
   the timers `dqb_btime`/`dqb_itime`. After the scan, any dict entry not SEEN (e2fsck counted usage for an id absent from the file) sets inconsistent (`mkquota.c:657-666`).
2. `needs_writeout` or a non-zero return (file unreadable, see Guards) -> `fix_problem(PR_6_UPDATE_QUOTAS)` (`PROMPT_NULL`, `PR_PREEN_OK`, `problem.c:2288-2290`): `-y`, `-p` yes; `-n` never gets here (`READONLY`: `fix_problem` answers 0); interactive asks.
3. `quota_write_inode`. A failure prints `PR_6_WRITE_QUOTAS` and the run goes on.

Guards on route A:
- `ctx->invalid_bitmaps` set (bitmaps unreadable/invalid) -> whole quota block skipped (`unix.c:2039`).
- unreadable file: `quota_file_open` fails (checks in 3.5 `v2_check_file`, `v2_init_io`) -> returns error -> rewrite is attempted without comparison.
- **a consistent file is not rewritten**: usage equal and no id missing -> the file keeps whatever bytes its creator wrote (tree shape, free-entry list, padding, grace periods, version 0 vs 1, i_size, mapping type, block placement). e2fsck is then not the writer of that form.
- usage equal and the file holds ids that e2fsck did not count: those entries were added to the dict with the file's usage; they differ from e2fsck's zero only if the file's usage is non-zero. Entries with all-zero usage and limits are invisible (`qtree_entry_unused`, `quotaio_tree.c:35-43`; scan skips them, `quotaio_tree.c:581`).
- the comparison covers usage only: a changed limit, grace period, `dqi_flags` or padding never triggers a rewrite.

**Route B, orphans** (`super.c:509-583`): when `s_last_orphan != 0` or feature `orphan_present` is set (and not `READONLY`, not `EXT2_ERROR_FS`), `e2fsck_read_all_quotas` loads usage AND limits from each file (`quota_read_all_dquots` with `QREAD_USAGE|QREAD_LIMITS`, `mkquota.c:581-619`); orphans are truncated/deleted with
`quota_data_sub` / `quota_data_inodes(-1)` (`super.c:176-177`, `254-255`, `346-347`); then `e2fsck_write_all_quotas` rewrites EVERY type that has a dict, unconditionally, without comparing. The context is released and a fresh one is made at `unix.c:1931`, so route A afterwards still runs. If `EXT2_ERROR_FS` is set the context is dropped and nothing is written (`super.c:542-546`). Quota-write failure leaves the volume marked not valid (`super.c:1297-1300`). traced.

Other rewrite triggers inside passes that change usage: pass 1B duplicate block cloning/deletion (`pass1b.c:714-751`), pass 2 deleting a bad inode (`pass2.c:1949-1956`), pass 4 clearing an unreferenced inode (`pass4.c:70`), rehash shrinking a directory (`rehash.c:1104-1111`), extent rebuild freeing tree blocks (`extents.c:216,275`; see 4.4). Each only changes the dict; the file is rewritten by route A because usage then differs. traced.

### 3.5 What `quota_write_inode` writes (the quota file as e2fsck leaves it)

**Path:** `quota_write_inode` (`mkquota.c:165-233`) -> per requested type with a dict: `quota_file_create` (`quotaio.c:312-379`) -> `quota_inode_init_new` (`quotaio.c:271-307`) -> `v2_new_io` (`quotaio_v2.c:298-331`) -> `write_dquots` (`mkquota.c:149-163`) per dict entry in ascending id order (dict ordered by `dict_uint_cmp`, `mkquota.c:239-253`) -> `v2_commit_dquot` (`quotaio_v2.c:361-371`) -> `qtree_write_dquot` (`quotaio_tree.c:315-351`) -> `quota_file_close` (`quotaio.c:384-399`) -> `quota_set_sb_inum` -> `ext2fs_write_bitmaps`.

Guards:
- `qctx == NULL` -> returns 0, nothing (`mkquota.c:174-175`).
- `ext2fs_read_bitmaps` failure -> returns error (`mkquota.c:185-189`).
- type has no dict -> skipped (`mkquota.c:195-197`).
- `quota_file_create`: `qf_inum = quota_type2inum(type)`; 0 and type project -> allocates a new inode (not reached from e2fsck, 3.3); 0 otherwise -> `EXT2_ET_BAD_INODE_NUM` (`quotaio.c:323-333`).
- `quota_inode_init_new`: if `EXT2_I_SIZE(inode) != 0` -> `quota_inode_truncate` first (`quotaio.c:283-287`). Truncate of a reserved/superblock inode (`ino == quota_type2inum(any type)`): sets dtime, returns immediately if the inode has no valid blocks, else `ext2fs_punch` of all blocks, then zeros the whole inode (`quotaio.c:108-135`). So every rewrite frees all old blocks and allocates new ones; physical placement may change (unobserved, allocator goal: `ext2fs_find_inode_goal`, `ext2fs/bmap.c:251,373`).
- `v2_new_io` fails unless `fmt == QFMT_VFS_V1` (always, `quotaio.c:319-320`).
- `qtree_write_dquot` with `dqb_off == 0` inserts a new tree entry. The dict entries never get `dqb_off` from the scan callback, so a rewrite re-inserts every entry into the fresh file. traced.
- `v2_commit_dquot`: an entry with curspace, curinodes and all four limits zero is deleted instead of written (`quotaio_v2.c:365-367`; `qtree_delete_dquot` returns at once when `dqb_off == 0`, `quotaio_tree.c:439-440`): zero entries do not appear.

**Defaults taken from elsewhere:** magic from `INITQMAGICS` by type (`quotaio.h:73-77`); version always R1 (=1): the 72-byte entry; grace times `MAX_DQ_TIME = MAX_IQ_TIME = 604800` (`quotaio.h:95-96`, `quotaio_v2.c:315-316`); `dqi_flags = 0` (`V2_DQF_MASK = 0`, `quotaio_v2.h:25`); never from `mke2fs.conf`. traced.

**Inode as written** (`quota_inode_init_new`, `quotaio.c:289-306`, then `ext2fs_write_new_inode`, `ext2fs/inode.c:1038-1074`): all zero except `i_atime = i_ctime = i_mtime = fs->now or time(0)`, `i_links_count = 1`, `i_mode = 0100600`, `i_flags = IMMUTABLE_FL (0x10)` | `EXTENTS_FL (0x80000)` if feature `extent`, `i_blocks = 0` until data is written. `i_uid, i_gid, i_generation, i_file_acl, i_dtime` = 0. Large inodes: `i_extra_isize = 32`, `i_crtime = now` (fs->now or time), other extra fields 0, `i_projid = 0`. `i_size` and `i_blocks` are set by the writes (below). With `extent`: header (magic 0xF30A, `eh_max` 4, depth 0) created by `ext2fs_extent_open2` on first write (`ext2fs/extent.c:250-263`). Without `extent`: block map (direct/indirect). The inode checksum is computed on the inode write (metadata_csum). traced.

**File content** (4 tree levels, `QT_TREEDEPTH 4`, 1024-byte tree blocks `QT_BLKSIZE` regardless of the fs block size, `quotaio_tree.h:12-15`):

| 1 KiB block | content | pointer |
|---|---|---|
| 0, offset 0 | `dqh_magic` (le32) by type, `dqh_version = 1` | `quotaio_v2.c:307-311` |
| 0, offset 8 (`V2_DQINFOOFF = sizeof header`) | `v2_disk_dqinfo` 24 bytes: `dqi_bgrace 604800`, `dqi_igrace 604800`, `dqi_flags 0`, `dqi_blocks`, `dqi_free_blk 0`, `dqi_free_entry` | `quotaio_v2.h:14,28-38`; `quotaio_v2.c:314-328` |
| 1 (`QT_TREEOFF`) | root: 256 le32 refs, slot `id>>24` | `quotaio_tree.h:12`, `quotaio_tree.c:51-54 get_index` |
| 2, 3 | tree levels 1 and 2 (slots `id>>16 & 255`, `id>>8 & 255`) | `quotaio_tree.c:252-302` |
| 4 | level 3, slot `id & 255` -> data block number | |
| 5 | data block: 16-byte header (`next_free`, `prev_free`, `dqdh_entries` le16, pad1 le16, pad2 le32), then 72-byte `v2r1_disk_dqblk` entries | `quotaio_tree.h:22-30`; `quotaio_v2.h:54-67` |

Block numbers 2..5 are allocated in order of first use by `get_free_dqblk` (`quotaio_tree.c:89-117`): for the first id the path root(1) -> 2 -> 3 -> 4 -> data 5, `dqi_blocks = 6`, `dqi_free_entry = 5`, `i_size = 6144` (last write is block 5 of 1024 bytes; no `end_io` op exists so `i_size` comes only from `ext2fs_file_write`, `quotaio_v2.c:33-42`, `ext2fs/fileio.c:529-532`). Each further id with a new path prefix adds tree blocks (up to 3 more) and, when the current data block is full, a data block. traced.

`v2r1_disk_dqblk` (72 bytes, `quotaio_v2.h:54-67`): `dqb_id` le32 @0, `dqb_pad` le32 @4 (written 0 because `ddquot` is zeroed first, `quotaio_tree.c:333`), `ihardlimit` @8, `isoftlimit` @16, `curinodes` @24, `bhardlimit` @32 (1 KiB units), `bsoftlimit` @40, `curspace` @48 (bytes), `btime` @56, `itime` @64 (le64 each). Data block entries per block: `(1024-16)/72 = 14` (`quotaio_tree.c:45-49`). Header `dqdh_pad1/2` are 0 in a file e2fsck writes. traced.

Free-entry list when filling: a new data block becomes `dqi_free_entry`; when the 14th entry goes in (`entries + 1 >= 14`, `quotaio_tree.c:227-229`) the block is removed from the list (`dqi_free_entry` = its `next_free` = 0, `next_free = prev_free = 0` written into the block). The 15th id makes a second data block (`dqi_free_entry` = new block, `dqdh_entries` 1). Placement inside a data block is first free slot, by insertion order = ascending id, not by tree path. So:
- 1 id (typical, id 0 = root, lost+found): one data block, `dqdh_entries = 1`, `dqi_free_entry = 5` (partly filled block, EXT4-QUOTA-027 usual state). traced.
- 14 ids (EXT4-QUOTA-024): one full data block 14 x 72 + 16 = 1024 bytes, `dqi_free_entry = 0`; tree blocks depend on the ids' prefixes. traced.
- 15 ids (EXT4-QUOTA-025): two data blocks; `dqi_free_entry` names the second. traced.
- ids that share no prefix each need up to 3 more tree blocks (e.g. an id above 2^24 starts a second branch at the root). The record's "dqi_blocks 6" holds only for ids that share the whole path with id 0 (all ids below 256 share the path). traced.
- deleting entries (free-entry reinsert at `quotaio_tree.c:354-393`) is only exercised if `v2_commit_dquot` deletes a zero entry that already has `dqb_off` (never in the rewrite flow: `dqb_off == 0`). The "partly filled block with zeroed slots" and "block one entry short re-inserted" variants of EXT4-QUOTA-027 cannot be made by e2fsck's rewrite. traced.

File length per fs block size (`i_size` 6144 for one id; the same tree blocks are packed into fs blocks):

| fs block size | allocated fs blocks for the 6 tree blocks (one id) | `i_blocks` (512-byte units) | note |
|---|---|---|---|
| 1024 | 6 | 12 | one tree block per fs block (EXT4-QUOTA-034) |
| 2048 | 3 (blocks 0-1, 2-3, 4-5) | 12 | |
| 4096 | 2 (blocks 0-3, 4-5), i_size 6144 not a multiple of 4096 | 16 | |
| 65536 | 1 | 128 | 64 tree blocks per fs block, i_size 6144 |

(`i_blocks` includes extent-tree blocks: none here, the mapping is in `i_block`; bigalloc multiplies by cluster ratio: assumed, not followed.) The write order is header/info (block 0), then tree blocks 2,3,4,5 as `get_free_dqblk` zero-writes them, then the data; hole-free. traced for the packing, `unobserved` for the physical block numbers.

Reading side checks of the file e2fsck opens (a file failing them is rewritten, route A returns an error, 3.4):
- `v2_check_file` (`quotaio_v2.c:212-233`): fails when the header cannot be read, or when `be32(magic) == expected magic` (wrong endianness), or when `version` is neither 0 nor 1. **The little-endian magic is not compared with the type's magic**: a file with the wrong-type magic passes.
- `v2_init_io` (`quotaio_v2.c:238-293`): version 0 (48-byte entries) and 1 (72-byte) are accepted. Fails (`EIO`) if `file size > 2^31`, or `dqi_blocks > ceil(size/1024)`, or `dqi_free_blk >= dqi_blocks`, or `dqi_free_entry >= dqi_blocks`. A zero-entry freshly created file (32 bytes, `dqi_blocks = 2`) would fail the second test: the files e2fsck reads always hold at least the entries of root and lost+found (id 0). traced.
- `qtree_scan_dquots` (`quotaio_tree.c:659-687`) fails on any tree reference `>= dqi_blocks`.
- A version-0 file that is consistent is left as is; one that is rewritten becomes version 1 (`v2_new_io` always R1). EXT4-QUOTA-024 variant "21 entries of 48 bytes" is therefore not made by e2fsck. traced.

### 3.6 Project quota (EXT4-QUOTA-004, -017, -019)

- Context: the project dict exists only if `s_prj_quota_inum != 0` at `quota_init_context` (`mkquota.c:315-317`). Not driven by the `project` feature bit.
- Charging: `quota_data_add/sub/inodes` skip the project type when `EXT2_INODE_SIZE(sb) <= 128` (`project_quota_valid`, `mkquota.c:255-258`, `404-405`, `433-434`, `461-462`). So `-I 128` volumes with a project inode never get project usage (and with the dict empty, `quota_compare_and_update` sees "missing entries"). `-I 256` in the records is consistent.
- Project id of an inode: `get_qid` returns `i_projid` only when `128 + i_extra_isize` covers `i_projid` (`ext2fs_inode_includes(inode_size, i_projid)`), else 0 (`mkquota.c:269-273`). Inodes with `i_extra_isize < 32` (offset of `i_projid` is at 128 + 28..32, so `i_extra_isize >= 32` is needed) are charged to project id 0 (EXT4-QUOTA-019). The pointed code takes `i_extra_isize` straight from the inode with no validation here; pass 1 `check_inode_extra_space` may have already repaired a wrong `i_extra_isize` (`pass1.c:1967`). traced; the exact `i_projid` offset not followed here (struct `ext2_inode_large`, assumed).
- The project quota inode is excluded from charging (`pass1.c:3598`, `mkquota.c:512`, `rehash.c:1105`, `pass2.c:1949`) and skipped in pass 4. Its own blocks are therefore not in any dquot. It is an ordinary inode number: written by `quota_file_create` using the number in the superblock, so the rewrite keeps the same number (`quotaio.c:323`) and resets its inode as in 3.5. traced.
- e2fsck's mke2fs analogue creates the project inode inside `quota_write_inode` (`quotaio.c:324-330`) from `mke2fs` (`misc/mke2fs.c:3149-3167`, `3720-3721`); e2fsck cannot.

### 3.7 What pass 1 charges (EXT4-QUOTA-016, -018, -019, -7062)

Per inode, `check_blocks` end (`pass1.c:3598-3609`): charged only if ALL of
- `ino != quota_type2inum(PRJQUOTA)` (the project inode),
- `ino != s_orphan_file_inum` (orphan file, EXT4-QUOTA-018),
- `ino == EXT2_ROOT_INO || ino >= EXT2_FIRST_INODE(sb)` (so inodes 3-10, including 3 and 4 quota files, resize 7, journal 8 are never charged; inodes from `s_first_ino` up are; with a non-default `s_first_ino` the boundary moves),
- `!(i_flags & EXT4_EA_INODE_FL)` (EA inodes are not charged themselves).
Space: `pb.num_blocks * EXT2_CLUSTER_SIZE` bytes, where `num_blocks` (in clusters) counts data blocks, indirect blocks, extent tree blocks, the EA block (`pass1.c:3506-3510`, one fs block per referencing inode even when shared) and the EA-inode value space of this inode (`ea_ibody_quota->blocks`, `pass1.c:3483`; block EA: `pass1.c:2688-2701`). Inode count `+1` plus the number of EA inodes it references (`3605-3608`). It is computed from the walk, not from `i_blocks`, so a wrong stored `i_blocks` does not affect the charge (it is repaired later in `check_blocks`). traced.

Per EA inode reference (`check_large_ea_inode`, `pass1.c:328-379`): referenced inode number must be in `[first_ino, inodes_count]`; `e_value_size` must be non-zero and equal the EA inode's `i_size`; the entry hash must match (or the legacy Lustre test: `i_mtime == referencing ino` and equal generation, charge 0) else `PR_1_ATTR_VALUE_*`/`PR_1_ATTR_HASH` fire and the reference is cleared. The charge is `size_to_quota_blocks(e_value_size)` = value size rounded up to a cluster (`pass1.c:316-322`), not the EA inode's `i_blocks`. If feature `ea_inode` is missing, `PR_1_EA_INODE_FEATURE` sets it (`pass1.c:556-559`, `2690-2694`). traced.
EXT4-QUOTA-7062: with "several referencing inodes sharing one EA inode" each referencing inode is charged the value size and +1 inode; the EA inode is not charged. A volume written by an ext4 driver that uses the same rule gives equal usage and e2fsck would not rewrite; the rewrite happens only for a volume with different usage (tune2fs `quota_compute_usage` route: `mkquota.c:472-524` counts every inode with `i_links_count != 0` from `s_first_ino` up by `i_blocks << 9`, the EA inode on its own ids, referencing inodes without the EA inode data). Note that route differs on two more points: it counts `i_links_count == 0` inodes as unused (e2fsck counts by used-map), and uses `i_blocks`. traced.

Mount-state precondition recorded as `{"mount": "user_xattr"}` for 7062: e2fsck does not look at mount options. unobserved for the driver's side.

### 3.8 Limits and timers on a rewrite (EXT4-QUOTA-031)

- Limits (`dqb_isoftlimit`, `dqb_ihardlimit`, `dqb_bsoftlimit`, `dqb_bhardlimit`): copied from the old file into the dict by the compare scan (`mkquota.c:562-567`) and written back. Kept. But only if the rewrite comes from route A. On route B the limits come from `quota_read_all_dquots` with `QREAD_LIMITS` (`super.c:284`). Both kept. traced.
- Timers (`dqb_btime`, `dqb_itime`): never read from the old file into the dict; recomputed on write by `update_grace_times` (`quotaio.c:84-106`, called at `mkquota.c:159`): if `bsoftlimit != 0` and `toqb(curspace) > bsoftlimit` then `btime = now + dqi_bgrace` (604800), else 0; same for inodes with `isoftlimit`/`curinodes`. A timer value in the file is replaced by `now + 604800` (over soft limit) or 0 (not over). The record's "grace timers set: ... nonzero absolute epoch seconds" survives only if the file is NOT rewritten, or equals `rewrite time + 604800`. traced.
- Info-block grace periods: not read from the old file for the rewrite: always 604800 / 604800 after a rewrite (new_io), so a volume with other `dqi_bgrace/igrace` (set by quotactl) loses them when e2fsck rewrites it. traced (EXT4-QUOTA-020 variant 2 is consistent only for an unrewritten file).
- `dqb_pad` / `dqdh_pad*` / `dqi_flags`: written 0 (3.5) on a rewrite; a non-zero value survives only without rewrite. traced.
- A setquota entry with limits and zero usage: kept (limits non-zero, the entry is not "all zero"). A usage-only entry stays. An entry with limits 0 and usage 0 vanishes (3.5). traced.

### 3.9 Quota with `orphan_file` (EXT4-QUOTA-018) and with the journal inode

Nothing in e2fsck's quota code depends on `orphan_file` except: the orphan file inode is not charged (`pass1.c:3599`, `mkquota.c:513`, `rehash.c:1106`), and `unix.c:374-376` forces a check when `orphan_present` is set. With `orphan_file` and a non-empty file, `release_orphan_inodes` (route B, 3.4) runs and rewrites every quota file. traced.

## 4. Extent rebuild: `-E bmap2extent` and `fixes_only` (EXT4-EXTENTS-018)

### 4.1 Option parsing and global effects

- `-E bmap2extent` -> `E2F_OPT_CONVERT_BMAP` (`unix.c:756-758`). Refused together with `-E fixes_only` (`unix.c:1048-1053`). It does NOT imply `-f` (only `unshare_blocks` sets `E2F_OPT_FORCE`, `unix.c:762-765`): on a clean volume without `-f` the run exits in `check_if_skip` with no work (`unix.c:342-414`, force test at `368`). traced.
- `check_super_block` then sets feature `extent` in the superblock unconditionally and marks it dirty (`super.c:1086-1089`): `-O extent` at mkfs is not required for the conversion to start. Under `-n` the edit stays in memory and is never flushed (`unix.c:2107` flush skipped). traced.
- `E2F_OPT_NO` (`-n`): `e2fsck_rebuild_extents_later` and `e2fsck_rebuild_extents` return 0 without doing anything (`extents.c:32-35`, `388-391`). traced.
- `fixes_only` (`E2F_OPT_FIXES_ONLY`): in `scan_extent_node` the per-level statistics are not collected (`pass1.c:2953-2955`) and in `e2fsck_check_rebuild_extents` the scan stops after the depth check (`extents.c:514-515`); with `check_blocks_extents` the call to `e2fsck_should_rebuild_extents` still runs (`pass1.c:3412`) on empty statistics, which decides nothing. Only a tree deeper than the maximum is rebuilt (`PR_1_EXTENT_BAD_MAX_DEPTH`, `force_rebuild`, `pass1.c:3376-3380`). traced.
- `no_optimize_extents` / `e2fsck.conf [options] no_optimize_extents`: `e2fsck_should_rebuild_extents` returns 0 unless `force_rebuild` (`extents.c:578-582`; `unix.c:732-737`, `1069-1072`); does not stop `bmap2extent` (that path calls `e2fsck_rebuild_extents_later` directly, `pass1.c:3409-3410`). traced.

### 4.2 Which inodes are scheduled

**Path:** pass 1 `check_blocks` (`pass1.c:3467`) -> for a block-mapped file with `CONVERT_BMAP` (`pass1.c:3550-3557`) -> `e2fsck_rebuild_extents_later`; for an extent file `check_blocks_extents` end (`pass1.c:3404-3412`); directories via `rehash.c:1113`; `e2fsck_check_rebuild_extents` (`extents.c:468-566`, used by rehash) schedules block-map files at `extents.c:480-484`.

Guards (`e2fsck_rebuild_extents_later`, `extents.c:28-51`):
1. feature `extent` set (it is, by `super.c:1086`);
2. not `-n`;
3. `ino == ROOT || ino >= s_first_ino` (system inodes never converted);
4. if `E2F_FLAG_ALLOC_OK` (set at the end of pass 1, `pass1.c:2184`): rebuild at once; else mark in `inodes_to_rebuild` and rebuild in pass 1E (`extents.c:405-465 rebuild_extents`, run by `e2fsck_pass1e`, `extents.c:620-623`).
5. Pass 1E drops the whole list when the fs is not valid or `invalid_bitmaps` (`extents.c:416-422`).
6. Directories that pass 2 will rehash (`e2fsck_dir_will_be_rehashed`) are skipped by pass 1 (`pass1.c:3554-3556`, `3405-3407`), `rehash.c:1113` handles them.
7. In `rebuild_extent_tree` (`extents.c:349-380`): skipped (returns 0) when `i_links_count == 0` or `EXT4_INLINE_DATA_FL` (`extents.c:362-365`). Inline-data files are not converted.
8. Bigalloc volumes: block-mapped regular files and directories are scheduled regardless of the option (`pass1.c:3706-3712`).
9. `PR_1E_PASS_HEADER` (`PROMPT_NONE`, `PREEN_NOMSG`) and the optimize problems 1E: see 4.5 for prompts. traced.

### 4.3 Rebuild (`rebuild_extent_tree` -> `rewrite_extent_replay`)

1. Collect the mappings: extent file -> `load_extents` (`extents.c:61-139`); block-mapped file -> `ext2fs_block_iterate3(BLOCK_FLAG_READ_ONLY)` with `find_blocks` (`extents.c:141-197`, `375-376`).
   - `load_extents`: walks the tree; internal-node blocks are freed immediately (`ext2fs_block_alloc_stats2(-1)`, `blocks_freed++`, `extents.c:81-89`); a leaf extent is merged into the previous list entry when `last.pblk + last.len == pblk`, `last.lblk + last.len == lblk`, same uninit flag, and the sum `< 2^32` (`extents.c:93-110`). So adjacent extents (including the kernel's 32768-block pieces) are merged into one run longer than 32768 before writing.
   - `find_blocks`: data block by block; indirect blocks (`blockcnt < 0`) are freed and counted, **not** part of any run (`extents.c:148-156`); merge when `lblk` and `pblk` are both consecutive and `len + 1 < 2^32` (`extents.c:159-173`). A physical block taken by an indirect block between data blocks therefore ends the run: a block-mapped file written by an allocator that interleaves indirect blocks with data (data block 12 follows the single-indirect block, and so on) has a physical break at every indirect block (`unobserved`: depends on the allocator that wrote it).
2. `rewrite_extent_replay` (`extents.c:199-287`): clears `EXT4_EXTENTS_FL` and `i_block[]` (`extents.c:212-213`), `quota_data_sub(blocks_freed * blocksize)` and `ext2fs_iblk_sub_blocks`, then `ext2fs_extent_open2` on the zeroed `i_block` (re-creates the header, sets `EXTENTS_FL`: `ext2fs/extent.c:250-263`, header `eh_magic 0xF30A`, `eh_max 4`, `eh_depth 0`), then inserts every run in order with `ext2fs_extent_insert(INSERT_AFTER)` + `ext2fs_extent_fix_parents` (`extents.c:231-270`).
3. Split rule (`extents.c:232-254`): flags masked to `UNINIT` only; a run with `UNINIT` and `len > EXT_UNINIT_MAX_LEN (32767)` is written as 32767 blocks and the remainder (pblk, lblk advanced by 32767) is processed again; a run without `UNINIT` and `len > EXT_INIT_MAX_LEN (32768)` is written as 32768 and the remainder processed again (`extents.c:246-253`; constants `ext2fs/ext3_extents.h:99-100`). So a contiguous initialized run of N blocks becomes `floor(N/32768)` full extents (len 32768) followed by one extent with the remainder, in lblk order; an unwritten run splits at 32767 (the input text says only "initialized runs over 32768").
4. Quota: `quota_data_add(delta << 9)` with delta = `i_blocks` change from allocating new tree blocks (`extents.c:272-275`).
5. Write: `e2fsck_write_inode` (`extents.c:281`); `i_blocks` is adjusted by `ext2fs_iblk_sub_blocks` (step 2) and by the allocations inside `ext2fs_extent_insert` (`extents.c:218`). The separate `e2fsck_rewrite_extent_tree` (`extents.c:289-318`, recounts with `ext2fs_count_blocks`) is not on this path. traced.
6. Tree shape produced: up to 4 extents in the inode (`i_block` holds 4); more than 4 extents -> `ext2fs_extent_insert` splits the root into a leaf block allocated by `ext2fs_extent_node_split` (new extent tree block, allocated near the goal; `unobserved` physical position). A 40000-block contiguous file gives 2 extents (32768 + 7232), depth 0, inside the inode. traced.

For a file bigger than 4 x 32768 blocks (> 512 MiB at 4 KiB blocks, and contiguous) the rebuild needs one tree block (depth 1). traced for the rule, tree block placement unobserved.

### 4.4 Quota side effect (record sets with `quota`)

Rebuild frees indirect/extent-tree blocks and allocates new tree blocks: `quota_data_sub`/`quota_data_add` change the dict (`extents.c:216`, `275`); the quota files are then different from the dict (the old usage counted the freed indirect blocks via `pb.num_blocks`), so the file is rewritten at the end of the run (route A, 3.4). A `bmap2extent` run on a quota volume rewrites the quota files. traced.

### 4.5 Prompts and exit

- `bmap2extent` scheduling does not call `fix_problem`; only `PR_1E_PASS_HEADER` (`PROMPT_NONE`, `problem.c:1427-1429`) and `PR_1E_OPTIMIZE_EXT_ERR` on failure (`PROMPT_NONE`, `1432-1435`) are printed.
- the shape optimisation (no `bmap2extent`) asks `PR_1E_CAN_COLLAPSE_EXTENT_TREE`/`PR_1E_CAN_NARROW_EXTENT_TREE` (`PROMPT_OPTIMIZE`, flags `NO_OK|PREEN_NO|PREEN_OK|NOT_A_FIX`, `problem.c:1458-1465`): under `-p` the default is no (`PR_PREEN_NO`, `problem.c:2560-2563`), under `-y` yes, under `-n` not asked (`e2fsck_rebuild_extents_later` refuses under `-n`). So an optimisation rebuild needs `-y` or interactive; `bmap2extent` works under `-p` too.
- "rebuild" decision rule when not converting (`e2fsck_should_rebuild_extents`, `extents.c:569-618`): rebuild when the tree can lose a level (`num_extents` of level i < `max_extents` of a shallower level j < i) or a level has more than one block's worth of free entry slots (`max_extents - num_extents > (blocksize - 12) / 12`), or `max_depth > 4` (`MAX_EXTENT_DEPTH_COUNT`: assumed 5, defined in `e2fsck.h`, not followed). A tree already minimal (inline, 4 extents or fewer, depth 0) is never rewritten. A file with depth 0 and 2 extents is not touched. traced.

### 4.6 Does EXT4-EXTENTS-018 produce its form from the build in the record?

- Premise "run longer than the limit" exists only in memory: on disk an initialized extent is at most 32768 blocks, so the pre-state never contains an over-limit entry; the rebuild re-splits what `load_extents` merged. The on-disk result of the rebuild equals the kernel's usual split (32768 + remainder). A reader test of "extent of exactly 32768 initialized blocks" is produced by any writer; what only e2fsck adds is the re-merge and re-split. traced.
- A block-mapped input needs a physically contiguous data run across the indirect blocks, which an indirect-mapped file normally lacks (4.3 step 1). With `-E bmap2extent` on such a file the result is many extents of at most one indirect-block span (about 12, then 256 or 1024 per piece for 1 KiB/4 KiB blocks) and does not reach 32768. Build the premise from an extent file (the kernel or an `fs->now` writer wrote 32768-block extents; e2fsck merges and re-splits them to the same shape) or with a non-extent file whose run was created contiguous by direct block writes (debugfs/field edits). unobserved.
- To exercise the split of an unwritten run: 32767 (4.3 step 3).
- The input's `requires extent` is not what makes the rebuild possible (e2fsck sets the feature, 4.1), but a volume without the `extent` flag at mke2fs has block-mapped files by default: that is how a block-mapped premise is obtained (`mke2fs -O ^extent`, then e2fsck sets the feature). traced.

## 5. Base layouts

None. The input file has no `base_layout` line and no `recipe` line (all 18 lines are build entries; `how` text of EXT4-QUOTA-001/-004/-008/-009/-017/-018 names `mke2fs`, which has its own trace unit).
For the check units: the quota files that e2fsck leaves (when it rewrites) are laid out in 3.5; the inode it leaves in 3.5; the moved inode in 3.2; the extent root it leaves in 4.3. Layout of the volume itself (superblock, descriptors, bitmaps, inode table, journal) is produced by `mke2fs`, not by e2fsck, and is not traced here.

e2fsck changes, on any writable run: superblock `s_state`, `s_lastcheck`, `s_mnt_count`, `s_kbytes_written` (unchanged), error fields, `s_checksum`; every group descriptor checksum and, where flags are recomputed, `bg_flags` (`ext2fs_set_gdt_csum`, `unix.c:2093`); bitmaps are rewritten by `e2fsck_write_bitmaps` (`unix.c:2108`), unchanged content when nothing is wrong. traced for the call, bitmap bytes `assumed`.

## 6. Traps

1. **A consistent quota file is not rewritten** (3.4). Builds that need "the file as e2fsck writes it" (layout 3.5, grace 604800, version 1, free-entry list, 14 entries per block) must first make the file differ in usage (or have orphans, route B). `-f` alone on a correct volume leaves the creator's bytes.
2. **Limits survive, timers and info grace periods do not** (3.8): EXT4-QUOTA-031's timer variants and EXT4-QUOTA-020's grace-period variant are not preserved by a rewrite.
3. **e2fsck never creates a quota inode** and cannot set `-O quota` or `-O project`; with `s_prj_quota_inum == 0` the project file is ignored (3.3).
4. **Hide only moves user and group files to 3 and 4** and only when the superblock holds another number (3.2); plain `mke2fs -O quota` already uses 3 and 4: EXT4-QUOTA-001's `how` yields no hide. A step that makes a visible quota inode needs a field edit of `s_usr_quota_inum` plus a regular inode and an `aquota.user` entry in the root.
5. **`move_quota_inode` sets `EXTENTS_FL` from the feature, not from the file's mapping**, and overwrites inode 3/4 blindly (3.2).
6. **Wrong magic type is accepted** by `v2_check_file`; version 0 accepted for reading but only version 1 written (3.5).
7. **Quota charge uses the pass-1 walk, not `i_blocks`; inodes 3..10 never charged; `s_first_ino` moves the boundary; orphan file, project inode, EA inodes excluded; EA inode references charge the referencing inode by value size** (3.7).
8. **Project usage needs inode size > 128 and `i_extra_isize` covering `i_projid`**; otherwise charged to project id 0 / skipped (3.6).
9. **`-p` halts on `PR_0_INVALID_QUOTA_INO`**; `PR_6_UPDATE_QUOTAS`, `PR_0_HIDE_QUOTA`, `PR_1_QUOTA_*` are `PREEN_OK` (3.3, 3.4). `-n` writes nothing at all.
10. **No `-f`, no check**: a clean volume exits before pass 1 (1). `orphan_file` + `orphan_present` forces a check.
11. **`-E bmap2extent` does not imply `-f`, sets feature `extent` itself, refuses `-n` silently (nothing is converted), skips inodes below `s_first_ino`, inline files, zero-link inodes, and directories that will be rehashed** (4.1, 4.2).
12. **bmap2extent on a quota volume rewrites the quota files** (4.4), so the result shows 3.5's layout.
13. **A block-mapped file rarely holds a physically contiguous run across indirect blocks**, so "run over 32768" cannot come from a block-mapped file written normally (4.3, 4.6). Merging of adjacent kernel extents is the realistic route.
14. **Every rewrite of a quota file frees and reallocates its blocks and resets the inode** (`i_uid`, `i_generation`, times, `i_crtime` set to the rewrite time): physical block numbers and inode times change between runs (3.5).
15. Under `-p`, extent optimisation (not `bmap2extent`) defaults to no (`PR_PREEN_NO`) (4.5).
