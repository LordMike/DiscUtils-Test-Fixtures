# Settle log: group DIR (area dir; 47 cases, 280 citations; 4 `found: false`)

Method: each case record compared with its check lines (work/check/dir.jsonl), plus dispatch-queue.md and wave2-notes.md items for these IDs.
Git checks in the pinned caches: linux v7.3 (`git describe --contains`, `git log --grep`), e2fsprogs v1.47.4 (`git log -S`, `git show <tag>:<path>`).
The patch is `DIR.patch.jsonl` (43 ops: 42 `set`, 1 `new`). Self-check: applied to a scratch copy of cases.jsonl, `lint-catalog.py`: 0 problems.

## Per case

Agree (check lines show what the case says; no change): DIR-001, DIR-003, DIR-005, DIR-007, DIR-008, DIR-011, DIR-018, DIR-019, DIR-021, DIR-023, DIR-024, DIR-025,
HTREE-001, -003, -004, -009, -014, -016, -017, -020, -021, -022, -026, -028, -033.

Fixed:
- DIR-002: citation 3 said the doc describes file_type as "present only if" the filetype feature is set; the doc says ext4_dir_entry_2 is used "unless the filetype feature flag is not set". Ref reworded.
- DIR-004: dropped `EXT4_BASE_DIR_LEN` (not used by `ext4_dir_rec_len`; shows nothing about the rounding).
- DIR-006: added b0336e8d2108 (v3.5-rc1, the commit that makes the kernel write and verify the leaf tail; e61539189606 only defines the layout). `written_by.from` was "e2fsprogs 1.43" against `since v3.5`: now "v3.5" (rule: earliest release, kernel or tool, that writes the form); e2fsprogs 1.43 goes into notes.
- DIR-009: dropped `e2fsck/emptydir.c` citation: `add_empty_dirblock` / `process_empty_dirblock` are not called anywhere and emptydir.c is not in e2fsck/Makefile.in at v1.47.4 (dead code). Said so in notes.
- DIR-010: citation of the Linear section for "." and ".." was wrong (that section does not mention them); replaced by the Hash Tree Directories sentence "by ext2 custom the '.' and '..' entries must appear at the beginning of the first block".
- DIR-014: the kernel never writes a block without a tail (it refuses it), the form comes from tune2fs. `since` v3.5 -> "e2fsprogs v1.43", `written_by.from` the same, citation 761b76a4 (adds `rewrite_dir_block` / `request_dir_fsck_afterwards`, first contained in v1.43-WIP-2012-09-22 so release 1.43).
- DIR-015: citation 89910cccb8fe `at` was v2.6.24, the commit is first contained in v2.6.24-rc1 (it is an ext2 commit, said so). Added `ext4_check_large_folio` (super.c, v7.3) for the notes sentence on 64 KiB blocks on a 4 KiB-page host (nothing cited it).
- DIR-017: three citations did not show "root '.' and '..' name inode 2" (directory.rst never mentions the root; `ext4_init_dirblock` takes the parent as an argument; `ext3_mkdir` at 1da177e4c3f4 has no root case). Dropped; added `misc/mke2fs.c: create_root_dir` (`ext2fs_mkdir(fs, EXT2_ROOT_INO, EXT2_ROOT_INO, 0)`) at v1.47.4 and v1.41.3 (the v1.41.3 one names a version before the cut-off); `e2fsck/pass3.c: check_root` and `ext2fs_mkdir2` stay. Garbled notes sentence reworded.
- DIR-022: citation said fix_dotdot at 0.5b "exists as a prototype"; the check shows the full `fix_dotdot` and `fix_dotdot_proc` (sets only the inode). Ref reworded.
- HTREE-002, -005, -024: doc/code conflict on `indirect_levels` written into notes (see below).
- HTREE-005: dropped the duplicate citation of e08ac99fa2a2 (it was cited at v4.13-rc1 and at v4.13; describe --contains gives v4.13-rc1).
- HTREE-006: check line 3 `found: false`: `PRS` in mke2fs.c has no hash_alg handling; the default is in `main()` (profile "hash_alg", default "half_md4"). Citation replaced. Doc/code conflict on hash versions 3 to 5 added.
- HTREE-007: trigger named `mke2fs -E ...`; mke2fs has no such option (hash_alg is read only from the mke2fs.conf profile, mke2fs.c main). Trigger reworded. Doc/code conflict added.
- HTREE-008: its notes already said 3..5 are never written; now names the doc as well as the code.
- HTREE-018: check line 2 `found: false`: 885bf6b83252 only refactors the feature macros; the code that clears INDEX_FL on htree directories when clearing dir_index with metadata_csum is 514fde02 (first contained in v1.46.0). Citation replaced. Version-dependent note added (below).
- HTREE-019: `written_by.from` "e2fsprogs 1.43" against `since v3.5`: now "v3.5" (dbe89444042a, v3.5-rc1); e2fsprogs 1.43 (5d914d72, first commit with `struct ext2_dx_tail`) cited and put in notes. Notes said the dx_tail "is not at the end of the block"; directory.rst says last 8 bytes, and the kernel formulas (`dx_root_limit` (bs-32-8)/8, `dx_node_limit` (bs-8-8)/8) put it exactly there. Reworded.
- HTREE-023: name and trigger said 2 GiB / i_size >= 2^31, but `i_size_high` is non-zero only from 2^32 bytes. Renamed ("4 GiB or more") and trigger fixed; the 2 GiB figure is the e2fsprogs threshold for setting the feature (version-dependent below). Dropped 9b90e5e02896 (v3.3 reserves the flag code point only, does not show the form) and the duplicate e08ac99fa2a2 citation. Notes cited retired EXT4-DIR-012 ("readdir skips holes"): reference removed, replaced by "failure case, see invariants".
- HTREE-024: added RelNotes v1.44.0 (the "about 10M / 100k entries" sentence in notes had no citation). Doc/code conflict added.
- HTREE-027: release note vs code (below); `since` v1.41.10 -> "<= v2.6.28", `written_by.from` "e2fsprogs v1.40.5" (d66c3832, already cited): that release writes the same form when dir_index is off; v1.41.10 only adds the `retry_nohash` path. New past form NEW-SETTLE-DIR-001 and `supersedes` link.
- HTREE-030: notes: past form of the `dx_get_block` mask decided (below).
- HTREE-031, -032: check line 3 `found: false`: fs/ext3/hash.c does not exist at v7.3. Replaced by a kernel-history citation at 1da177e4c3f4 (`str2hashbuf`, `TEA_transform`; `half_md4_transform` is in lib/halfmd4.c there).

New past form: NEW-SETTLE-DIR-001 "Directory rebuilt by e2fsck -fD as a compact linear directory, entries sorted by name" (e2fsprogs 1.28 to 1.40.4), `superseded_by` HTREE-027.
Evidence: d66c3832 message ("previously ... sorted the directory alphabetically by name", first contained v1.40.5), e2fsck/rehash.c at v1.40.4 (`qsort(harray+2 ...)` with `name_cmp`), 850d05e9 (introduced `-D` with `compress` and `name_cmp`, first contained in 1.28-WIP-0817).

## Settle items from dispatch-queue.md / wave2-notes.md
- `directory.rst` indirect_levels (3/2) vs `dx_probe` (2/1): doc/code conflict written into HTREE-002, -005, -024 notes naming both; the code is followed.
- Unsigned hash versions 3 to 5 not valid in the root: doc/code conflict in HTREE-006, -007, -008 notes.
- e2fsck `emptydir.c` dead code: DIR-009 (citation dropped, note).
- HTREE-027 release note vs code: RelNotes v1.41.10 says directories that fit one block are no longer rehashed; `f4e14505` (`retry_nohash`) still rewrites them, as the non-indexed form. Case follows the code (notes).
- Past form `dx_get_block` mask 0x00ffffff before v4.13 (HTREE-030): no case written. The case is about a reader limit: a dx_entry block number from 2^24 needs a directory of at least 2^24 blocks, which is above the 4 GiB limit that applied without large_dir (super.rst) and large_dir exists from v4.13, so no earlier release wrote the form. Stated in HTREE-030 notes.
- Dirent not wiped before v5.13: DIR-023 / DIR-024 exist and agree with the 6c0912739699 diff (checked, `written_by.to` v5.12 right: not contained in v5.12).
- NEW-DIR-001 / NEW-DIR-004 items in wave2-notes (unfolded NAMES-015, e2fsck 1.30 empty dirent): already merged as cases; DIR-025 checked (fe5b72d1, 1.30 release), agree.
- HTREE-023: stale reference to retired EXT4-DIR-012 fixed. Other stale text: DIR-002, DIR-006, DIR-014, HTREE-019 notes say "Merged EXT4-SPECIAL-010 / CSUM-012 / CSUM-014 / CSUM-013"; those IDs no longer exist (merged away, not retired). Left as history; the orchestrator can strip the sentence prefixes if wanted.

## version-dependent
- Kernel v3.5 vs e2fsprogs 1.43 for the metadata_csum leaf tail (DIR-006) and dx tail (HTREE-019; HTREE-020 and DIR-019 have `since v3.5` and are unchanged): the kernel writes both from v3.5 (b0336e8d2108, dbe89444042a) once the feature is set; no mke2fs/tune2fs could set it before 1.43 (81683c6a, 5d914d72, 761b76a4).
- DIR-014: the no-tail block is written only by tune2fs from 1.43; kernels from v3.5 verify it and refuse it.
- HTREE-018: tune2fs rewrites directories and clears INDEX_FL when clearing dir_index with metadata_csum only from v1.46.0 (514fde02); before that the form also arises with metadata_csum (case requires `^metadata_csum` for current tools).
- HTREE-023: e2fsprogs `ext2fs_inode_size_set` sets large_dir at a directory size of 2 GiB (0x80000000); the kernel reads `i_size_high` of a directory only with large_dir; the doc names 4 GiB as the limit without it. e2fsck support of directories over 2 GiB is v1.44.6 (RelNotes, already cited).
- HTREE-005 (existing notes): e2fsck 3-level support from 3f0cf647 (v1.44.0-rc1); checked, describe agrees.
- HTREE-027 / NEW-SETTLE-DIR-001: inode order from e2fsprogs v1.40.5, name order before; `retry_nohash` from v1.41.10; v1.28 used a block threshold of 3 (`< 3` blocks) for `compress`, v1.47.4 uses 2.
- HTREE-022: `dx_probe` rejects a wrong limit with an error at v7.3; at 1da177e4c3f4 the same check is an `assert`. Behaviour on a damaged volume only; case content unchanged.
- DIR-015: the rec_len encoding for a 64 KiB block is the same at v2.6.28, v3.16, v6.1 and v7.3 (cited in the case); `ext4_rec_len_*` was compiled only under `PAGE_SIZE >= 65536` at v6.1, and at v7.3 a block size above PAGE_SIZE is refused only for encrypted filesystems (`ext4_check_large_folio`). Notes already say this.

## for the user (not decided here)
- Invariant classes from the DIR / HTREE inv-check, restated: VFS-level checks (`fs/readdir.c` `verify_dirent_name` -> -EIO; `d_splice_alias` -> -ELOOP) counted as strict (INV DIR-013/-014/-032); the htree `ERR_BAD_DX_DIR` fallback to a linear scan counted as tolerated; metadata_csum-conditional kernel errors counted strict (INV HTREE-002/-004/-018); INV HTREE-024 (kernel tolerates invalid names in a strict casefold directory, e2fsck rewrites the bytes) lenient vs strict unsettled. These are invariant entries, not cases in this group; nothing in cases.jsonl follows from them.
- `fs/readdir.c` set aside in sources-skipped.tsv (only `verify_dirent_name` matters): whether DIR gets a case for it, or not.
- DIR-023 has `requires ^dir_index`, but its trigger (five files, unlink the third) needs no linear directory; the current form DIR-007 has no requires. Left as is (requires/excludes are outside this unit's items); the orchestrator can decide whether to drop it.
- HTREE-026 (past form) has `trigger` and `proof` null; left (Phase 2 fills them).

## Not resolved
Nothing in the group is left open after the items above.
