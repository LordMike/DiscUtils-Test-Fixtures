# inv-check DIR log

39 packets, 39 lines written (`DIR.jsonl`, same order as the packet). Sources read from the cache copy under `C:\Users\MichaelBisbjerg\.cache\corpus-src` (not the WSL copy; plain grep/sed only): linux v7.3 fs/ext4/{dir.c,namei.c,inode.c,symlink.c,inline.c,super.c,ext4.h,ialloc.c}, fs/readdir.c, fs/dcache.c (d_splice_alias_ops), super.c ext4_handle_error; e2fsprogs v1.47.4 e2fsck/{pass1.c,pass2.c,pass3.c,pass4.c,rehash.c,problem.c}.

Class rule: skill table literal; kernel acts only on write/alloc path (rename, rmdir, append): class follows e2fsck action.
Mapping for `ext4_error*` sites with no explicit error return: `remount-ro` (ext4_handle_error remounts read-only unless `errors=continue`).

Open points for the orchestrator:
- DIR-013/014: the rejection is in the VFS (`fs/readdir.c: verify_dirent_name`, `-EIO`), not in ext4, and `-EIO` is not `-EFSCORRUPTED`. Recorded `error-return`/strict (the readdir fails); by the e2fsck action alone DIR-014 would be lenient (rewrite '/' to '.'). DIR-013 is strict either way (entry cleared).
- DIR-006: the kernel check fires only when '.' ends exactly at the block end; e2fsck splits any '.' with rec_len > 24. Class strict from the kernel site.
- DIR-007/009/010: kernel checks only on rename / rmdir (write path); lookup/readdir do not check '.' / '..'. 007 and 009 strict via the e2fsck fix overwriting the entry; 010 lenient (`PR_3_BAD_DOT_DOT` rewrites '..' only).
- DIR-025 (rmdir path, write), DIR-027 (`ext4_append`, alloc): class follows e2fsck `PR_1_BAD_I_SIZE` (resizes `i_size`, no data lost) => lenient. DIR-025 has no e2fsck check of the exact "size < 24" condition; the pass-1 size checks (`PR_1_BAD_I_SIZE`, and `PR_1_ZERO_LENGTH_DIR` for a block-less dir) cover it only when the block count disagrees (for a size 0 directory with `s_prealloc_dir_blocks` >= block count the check does not fire). Judged by what I read, not tested.
- DIR-026: kernel site reached only via callers that pass a block number (htree index, rmdir scan); e2fsck cited fix is `PR_1_BAD_I_SIZE`, which is a size repair, not a check of index blocks (that is `PR_2_HTREE_BADBLK`, not read here).
- DIR-030: the e2fsck fix is not uniformly lossless: for an encrypted directory the later duplicate is dropped (`PR_2_NON_UNIQUE_FILE_NO_RENAME`); recorded `fix-no-data-loss` (same-inode duplicate is redundant; other-inode duplicates are renamed). Lenient.
- DIR-032: no ext4 site; the kernel refusal is the VFS `-ELOOP` in `d_splice_alias_ops` only when the aliased directory is an ancestor. Strict anyway by the table ("a loop ... strict, always").
- DIR-034: `PR_3_LPF_NOTDIR` unlinks a non-directory named lost+found; the inode is then unreferenced and pass 4 reconnects it (`PR_4_UNATTACHED_INODE`), except a zero-length block-less file, which `PR_4_ZERO_LEN_INODE` may clear. Recorded `fix-no-data-loss`.
- DIR-035: `ext4_inode_is_fast_symlink` decides the fast form by `i_blocks` (no `ea_inode` feature) or by size < 60 (with `ea_inode`); the length check runs only outside an orphan-recovery mount.
- DIR-038: the kernel's only use of `EXT4_INODE_INDEX` in `__ext4_iget` is for a filesystem without `dir_index` but with `metadata_csum`, for any file type; otherwise none-on-read for a symlink.
- DIR-039: the cited packet had no kernel site; I found `__ext4_iget` rejecting inline+extents flags (read) and `ext4_read_inline_link` tolerating a size mismatch. Recorded the iget refusal.
- DIR-011, 016, 017, 019, 020, 031, 037: no kernel site cited; `none-on-read` is from reading `ext4_lookup`/`ext4_search_dir`/`ext4_readdir`/`ext4_iget` and grep (EXT4_BAD_INO, itable_unused in fs/ext4/*.c), not an exhaustive search of every kernel caller. DIR-017: VFS `d_splice_alias_ops` moves an existing non-ancestor directory alias.
- DIR-005: the packet's `break_target` names superblock/inode/dir block; all cited kernel sites check the entry's inode number against `s_inodes_count` / `s_first_ino`.
- No e2fsck site found (recorded `none`): none; every packet has an e2fsck site. DIR-025/026/027 rely on the pass-1 size check, as noted.
