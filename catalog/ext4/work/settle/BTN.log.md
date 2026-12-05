# Settle log, group BTN (areas: blockmap, time, names)

Inputs read: `work/check/{blockmap,time,names}.jsonl` (97 + 119 + 50 lines, all `found: true`), their packets, `work/dispatch-queue.md` and
`work/wave2-notes.md` lines for these IDs, and the pinned sources (linux v7.3, e2fsprogs v1.47.4, history by `git show <tag>:<path>` and
`git describe --contains`; Windows cache copy, not `~/csrc`). `cases.jsonl` was read only. Patch: `BTN.patch.jsonl` (42 ops: 31 set, 10 append,
1 new). Self-check: patch applied to a scratch copy of `cases.jsonl`, `lint-catalog.py` on the copy: 0 problems (whole file).

No check line had `found: false`; every disagreement is a "states" or version finding. Cases whose citations in `cases.jsonl` are newer than the
packets (TIME-015, TIME-029, NAMES-018, BLOCKMAP-017/019/022) were checked against the source by me for the claims I touched.

## Outcome per case

### BLOCKMAP (27 cases: 001-026, 032)
- 001, 002, 003, 005, 006, 007, 008, 009, 010, 011, 012, 013, 014, 015, 016, 018, 021, 022, 026: agree. Ranges checked by arithmetic against
  `ext4_block_to_path` (267/268, 523/524, 1035/1036 and 65803/65804, 262667/262668, 1049611/1049612). 021 also agrees with `ext4_max_bitmap_size`
  (2^32-1 sectors without huge_file, 2^48-1 with).
- 004: fixed (notes). blockmap.rst gives the 4 KiB end of the triple range as 1074791436, the block count; code accepts blocks below that count, last
  index 1074791435. Doc/code conflict written into notes, the case follows the code.
- 017: fixed. The 1da177e4c3f4 citation shows there was no punch in ext3, so `since <= v2.6.28` had no support. `8bad6fc813a3` ("add punching hole support
  for non-extent-mapped files") is first in v3.9-rc1; `since` is `v3.9`, citation swapped. The forms it produces are those of 009/012/013/016 (older kernels
  make them by seek/truncate); stated in notes. Judgement call, see "for the user".
- 019: fixed (notes + citation). "mke2fs enables large_file by default since 1.42" is wrong: `c6889a64` adds it to `mke2fs.conf.in`, first in v1.42.13; the
  RelNotes line is in the 1.42.13 section.
- 020: fixed. Same doc/code note as 004; `logical_effect` said no larger file exists, but `s_bitmap_maxbytes` can be lower (021).
- 023: fixed. Dispatch item (man page vs `ioctl.c`): `ext4_ioctl_setflags` v7.3 accepts clearing EXTENTS_FL (calls `ext4_ind_migrate`), and also
  e2fsprogs v1.47.4 `misc/chattr.c` has `e` in `flags_array` with no refusal (`bb21ddf5`, first in v1.42.8). The man page is the stale side: doc/code conflict
  in notes, trigger now `chattr -e` (the old text said a custom program is needed), `written_by` set (`v3.10`, option names chattr), two citations added.
- 024: fixed (citation). `12e9b892002d` only converts `i_flags` to bitops and does not introduce the flag (check line); replaced by `EXT4_EXTENTS_FL` at
  v2.6.28.
- 025: fixed (notes + citation). mke2fs `create_lost_and_found` loops `i < EXT2_NDIR_BLOCKS`, so lost+found has at most 12 blocks, direct only; the note said it
  reaches the IND level at 1 KiB.
- 032: agree on the claim; added the tool-side version (metadata_csum creatable from e2fsprogs v1.43, RelNotes v1.43.0) to notes and a citation. The
  814525f4df50 citation shows the inode checksum only; the "no checksum on indirect blocks" part rests on ifork.rst and the mke2fs message.

### NAMES (18 cases: 001-018)
- 001, 003, 004, 006, 008, 009, 010, 011, 012, 013, 014, 016: agree. Wording of 008-014 and 016 checked against the dispatch item: lookup does no '/', NUL or
  UTF-8 test (`__ext4_find_entry`), e2fsck flags only '/' and NUL; none of these cases claims otherwise.
- 002: fixed (`logical_effect`): "127+1 characters" did not match the trigger (63 four-byte + 3 ASCII = 66 characters; 85 x U+20AC = 85).
- 005: fixed (notes + citation). The dispatch note says VFS readdir rejects '/' and NUL: `verify_dirent_name` (fs/readdir.c) rejects length <= 0, length >=
  PATH_MAX and '/'; it does not test NUL. Notes now say that, and that e2fsck `check_name` flags both.
- 007: fixed (notes). Angstrom/Kelvin are not "compatibility" duplicates: `nfdi_init` skips compatibility-tagged decompositions, only canonical ones take part.
- 015: agree. `f99b25897a86` is first in v2.6.29-rc1; `since v2.6.29` and `written_by.from v2.6.29-rc1` name the same release (rc vs final spelling only).
- 017: fixed (notes). `ext4_mkdir` applies only `EXT4_DIR_LINK_MAX` of the parent (link count), so nesting depth is bound by inodes; the old sentence tied it to '..' links.
- 018: agree. v2.6.28 `hash.c` reads names through `const char *` (host signedness) in `dx_hack_hash` and the single `str2hashbuf`; `EXT2_FLAGS_*_HASH`
  defined and not used in fs/ext4 at that tag.

### TIME (27 cases: 001-021, 023-026, 029, 030)
- 001, 002, 005, 006, 007, 008, 009, 010, 011, 012, 014, 017, 018, 023, 024, 025, 030: agree. Epoch table dates and hex values (0x80000000, 0x100000000,
  0x180000000, 0x200000000, 0x27fffffff, 0x37fffffff, 0xEE6B27FC) checked. TIME-003/012 `since v5.4`: `4881c4971df0` is first in v5.4-rc1 and adds the clamp
  branch and the limits. TIME-011/019/020/023 `i_crtime_extra` citations "at v2.6.28" stay (field is already in v2.6.23, `ef7f38359ea8`; that commit is also
  cited, and it sets `i_crtime` at inode creation, which supports 024). TIME-001/002 keep 4d7bf11d649c (v2.6.22) and 1bc33893e79a.
- 003: agree.
- 004: fixed (notes): the CHECK from the dispatch queue. `ext2fs_inode_xtime_set` really stores `sec & 0xfffffff` (ext2fs.h line 622, v1.47.4). Notes now point at 026.
- 013: fixed (notes): version-dependent writer (32-bit kernels epoch 0 from v2.6.23, 64-bit kernels from v4.4-rc5, e2fsprogs v1.47.4).
- 015: fixed. (a) Doc/code conflict written into notes: inodes.rst says before 2310, ext4.h comment and `e2fsck/pass1.c` say before 2242 (code followed). (b) The
  v2.6.28 `ext4_encode_extra_time` that the case cites has no `& EXT4_EPOCH_MASK`, so before `c1fccc0696bc` (first in v2.6.32-rc3, "the epoch part overwrites
  the nsec part") a negative time on a 64-bit kernel wrote extra = 0xFFFFFFFF. The masked epoch-3 form this case describes starts at v2.6.32: `since` and
  `written_by.from` set to `v2.6.32`, `supersedes` NEW-SETTLE-BTN-001, citation added. (c) Citations dropped: the fuse2fs comment (version text "kernel 3.14?"
  is contradicted by `a4dad1ae24f8`, v4.4-rc5) and the RelNotes entry whose heading was a paraphrase (the exact RelNotes line stays).
- 016: fixed (notes): the extra_isize ladder skipped 8 and said 12 adds ctime and mtime extra; correct is 8 ctime, 12 mtime, 16 atime (as in 017/030).
- 019, 020: agree; citation `ef7f38359ea8` added (the only history citation was the v6.6 ctime accessor commit). 020 notes: the function is
  `__ext4_expand_extra_isize`, not `____ext4_expand_extra_isize`.
- 021: agree. Stale instruction about INODE-007 removed from notes: INODE-007 already lists TIME-021 in `interacts_with`. Kernel write-back of `i_extra_isize`
  (inode.c line 4861) read, agrees.
- 026: agree, citation fixed. Real: the mask comes from `ec1c87f8` (not `ca8bc9240a00`, which wrote `(__s32)sec`); both first in v1.47.1-rc1, so no release wrote the
  unmasked value; v1.47.0 has no `ext2fs_inode_xtime_set`. Callers listed in notes.
- 029: fixed. Dispatch item: `1da177e4c3f4` has no `s_mkfs_time` (`bd81d8eec043`, v2.6.19-rc2); `since v4.19` named the release of the `_hi` bytes, but the
  form (32-bit field, zero hi byte) is what every kernel writes and the hi bytes read zero before. `since` is `<= v2.6.28`, citation added, v4.19 kept as
  evidence in notes (SUPER-045 is the case for non-zero hi).

## New past form
- `NEW-SETTLE-BTN-001` (feature EXT4-TIME): legacy pre-1970 time with extra word all ones, written by 64-bit kernels up to v2.6.31 (`written_by.to`);
  `superseded_by` EXT4-TIME-015, which `supersedes` it. 32-bit kernels never wrote it (epoch is shifted in only when `sizeof(tv_sec) > 4`).

## Version-dependent (kernel vs e2fsprogs, or by release)
- Pre-1970 time encoding: 32-bit kernels epoch 0 since v2.6.23; 64-bit kernels extra = 0xFFFFFFFF until v2.6.31, masked epoch 3 v2.6.32..v4.3, epoch 0 from v4.4-rc5;
  e2fsprogs v1.47.4 epoch 0. Decode: kernels v4.4..v5.3 remap epoch 3 with bit 31 set to pre-1970, v5.4-rc1 and later do not (cd2d99229dc9).
- e2fsprogs inode times (TIME-026): base seconds masked to 28 bits from v1.47.1-rc1; kernel never does.
- Superblock hi bytes (TIME-029): kernel writes 8 bits from v4.19; e2fsprogs v1.47.4 writes `(seconds >> 32) & 3`.
- metadata_csum with block maps (BLOCKMAP-032): kernel inode checksums v3.5, mke2fs creates the feature from v1.43.
- Extent-to-block-map conversion (BLOCKMAP-023): kernel v3.10, `chattr -e` allowed from e2fsprogs v1.42.8 (older chattr refused).
- Hole punch on block-mapped files (BLOCKMAP-017): kernel v3.9.
- large_file default in mke2fs (BLOCKMAP-019): v1.42.13.
- Hash signedness (NAMES-015/018): kernels up to v2.6.28 use host `char`; v2.6.29-rc1 adds the superblock flags.

## For the user
No item in dispatch-queue.md or wave2-notes.md for these IDs is marked for the user. Two decisions that the user may want to look at:
- BLOCKMAP-017 `since v3.9`: the forms it produces exist from <= v2.6.28 (cases 009/012/013/016); only the punch operation is from v3.9. If `since` is meant to
  follow the on-disk form alone, 017 duplicates those cases and could be retired instead.
- TIME-026 describes e2fsprogs behaviour that stores a wrong base field (low 28 bits of the seconds, 1970-1978 for current clocks) next to a correct epoch
  field; the source in v1.47.4 does this, and the introducing commit is a Coverity cleanup (ec1c87f8). The catalog records it as a tool quirk; whether to report
  it upstream is outside the corpus.
