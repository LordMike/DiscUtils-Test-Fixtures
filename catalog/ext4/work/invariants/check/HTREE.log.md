# inv-check HTREE log

25 packets, 25 lines (`HTREE.jsonl`). Read: linux v7.3 fs/ext4 namei.c (dx_probe, __ext4_read_dirblock, get_dx_countlimit, ext4_dx_csum_verify, ext4_check_dx_root, ext4_dx_find_entry, ext4_htree_next_block, ext4_htree_fill_tree), dir.c, inode.c, super.c, ext4.h, fs/libfs.c; e2fsprogs v1.47.4 e2fsck pass1.c handle_htree, pass2.c parse_int_node / e2fsck_pass2 / process_dir_block / encoded_check_name, problem.c, super.c, unix.c.
Read from the Windows cache (/mnt/c), not ~/csrc; no libclang used.

Readings applied
- `fallback` (ERR_BAD_DX_DIR -> linear search) = tolerated = lenient, except HTREE-017 (cycle): strict by the table's loop row.
- Where the cited site is only partly the kernel's check, the strongest kernel behaviour on the read path is recorded and the condition is stated in `enforces`: HTREE-002 (iget error only with metadata_csum and no dir_index), HTREE-004 and 018 (error only with metadata_csum). Class is strict there but depends on metadata_csum; without it the kernel tolerates.

Open points
- HTREE-002: cited sites (`is_dx`, `is_dx_dir`) do not refuse; the refusal is `__ext4_iget` (inode.c, "Dir with htree data on filesystem without dir_index feature", needs metadata_csum, tests no mode).
- HTREE-018: `ext4_check_dx_root` is called only from `make_indexed_dir` (write path, before the directory is indexed); it does not test an existing index. No htree-specific e2fsck site (e2fsck_action none; generic check_dot/check_dotdot only).
- HTREE-004/009: with metadata_csum a bad `limit` (tail outside the block) or bad `reserved_zero`/`info_length` already fails the checksum verify. For 009 kept as `fallback` (the cited site); the csum case is in `enforces`.
- HTREE-005..010, 017: readdir falls back to a linear scan; with metadata_csum that scan reports "directory fails checksum" (EXT4_ERROR_FILE) on each index block and skips it, because an index block has no dirent tail. Lookup (`ext4_find_entry`) skips the check via `is_dx_internal_node`. Not reflected in the action (`fallback`).
- HTREE-010: e2fsck tests only count > limit; a zero count (kernel failure) is not tested.
- HTREE-013, 014, 016: e2fsck PROMPT_NONE codes only mark the directory bad; the clear is `PR_2_HTREE_CLEAR`.
- HTREE-024: e2fsck replaces bytes of the name (data change) -> `fix-discards-data`, but the kernel tolerates (no refusal), so class lenient by the table's "driver tolerates it" row. The alternative row ("only the checker notices, fix discards data" -> strict) was not applied because the kernel logs and continues. Flag for review.
- HTREE-021: class lenient (kernel falls back to its own char signedness); path recorded `mount`.
- HTREE-025: no e2fsck problem code; e2fsck_action none.
