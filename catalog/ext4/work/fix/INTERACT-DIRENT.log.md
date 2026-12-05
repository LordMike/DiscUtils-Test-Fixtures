# INTERACT-DIRENT log (resource DIRENT: directory entry and directory block layout)

Scratch: scratchpad/INTERACT-DIRENT (build.py generates the patch and leads; copy.jsonl is cases.jsonl plus the three new records, linted: 0 problems). Sources read from the Windows cache (no libclang scan needed). Files read: linux v7.3 fs/ext4/ext4.h (dirent structs, ext4_dir_rec_len, rec_len codec, EXT4_FT_*, feature SUPP masks), fs/ext4/namei.c (checksum tail, get_dx_countlimit, dx_root_limit, dx_node_limit, dx_probe, __ext4_read_dirblock, htree_dirblock_to_tree, ext4_insert_dentry, make_indexed_dir, ext4_dx_add_entry), fs/ext4/dir.c (__ext4_check_dir_entry, is_fake_dir_entry, ext4_readdir), fs/ext4/inline.c (ext4_inlinedir_to_tree), fs/ext4/ialloc.c, fs/ext4/crypto.c (ext4_set_context), fs/ext4/ioctl.c (CASEFOLD_FL change), Documentation/filesystems/ext4/directory.rst; e2fsprogs v1.47.4 lib/ext2fs/ext2_fs.h, csum.c, dir_iterate.c, link.c, e2fsck/rehash.c, pass1.c (htree root checks), pass2.c (check_filetype, parse_int_node, check_dir_block), misc/mke2fs.c and tune2fs.c (filetype handling).

## Pair table

| Pair / set | Site | Result |
|---|---|---|
| encrypt + casefold: hash after the name, rec_len grows by 8 | ext4.h ext4_dir_rec_len, ext4_hash_in_dirent; namei.c ext4_insert_dentry | existing EXT4-CASEFOLD-015, -017 |
| encrypt + casefold + dir_index: dx_root hash_version SIPHASH, keys from dirent hashes | namei.c dx_probe, make_indexed_dir, dx_make_map | existing EXT4-CASEFOLD-016 |
| encrypt + casefold + metadata_csum: tail and '.' '..' carry no hash | dir.c __ext4_check_dir_entry (fake, has_csum), namei.c htree_dirblock_to_tree (top) | existing EXT4-CASEFOLD-019 |
| encrypt + casefold + dir_index: interior dx_node limit | namei.c dx_node_limit uses ext4_dir_rec_len(0, dir) = 16; dx_probe checks it; dx_root_limit uses NULL (unchanged) | NEW-INTERACT-DIRENT-001 (kernel form), links added to CASEFOLD-016, HTREE-003/005/020/022 |
| same, e2fsprogs writers | e2fsck/rehash.c set_int_node, lib/ext2fs/link.c dx_grow_tree: (blocksize - (8 + csum))/8; pass2 parse_int_node expects the same for every directory | NEW-INTERACT-DIRENT-002 (e2fsprogs form); kernel rejects it, e2fsck pass 2 rejects the kernel value (leads file) |
| metadata_csum without filetype: tail byte 7 (0xDE) in the file_type position | namei.c ext4_initialize_dirent_tail (unconditional), ext4_set_de_type (only with filetype), e2fsprogs EXT2_DIR_NAME_LEN_CSUM 16-bit compare | NEW-INTERACT-DIRENT-003 |
| filetype + metadata_csum (both on) | same bytes | existing EXT4-DIR-006, -019 |
| filetype enabled later (type 0 entries) | tune2fs.c request_fsck_afterwards | existing EXT4-DIR-003 |
| filetype + htree: dx_root '.' '..' and dx_node fake entry | e2fsck rehash set_root_node (type DIR iff filetype), set_int_node (zeroed) | no on-disk effect beyond DIR-003 (file_type of '.'/'..' follows the feature; node fake entry is type 0 in both) |
| 64 KiB blocks + htree: dx_node fake dirent rec_len 65535 | ext4.h ext4_rec_len_from_disk/to_disk; namei.c get_dx_countlimit (rlen == blocksize) | existing EXT4-DIR-015 (notes) and EXT4-HTREE-004 |
| 64 KiB blocks + metadata_csum: whole-block entry is blocksize-12 (65524), not 65535 | ext4_rec_len_to_disk | existing EXT4-DIR-015 (notes) |
| rec_len encoding of "whole block" (0 / 65535) inside inline areas, relative to the area size | inline.c passes inline_size as the block size; ext4_rec_len_to_disk never writes 0 or 65535 for len < 65536 | no on-disk effect (no writer emits it; readers only) |
| inline_data + metadata_csum: no dirent tail | inline.c ext4_add_dirent_to_inline | existing EXT4-INLINE-025 |
| inline_data + casefold | ioctl.c ext4_ioctl_setflags (ext4_empty_dir), namei.c ext4_match | existing EXT4-CASEFOLD-011 |
| inline_data + encrypt (+ casefold): hash in dirent | inline.c:1347 branches on ext4_hash_in_dirent; ialloc.c (no MAY_INLINE_DATA for ENCRYPT_FL), crypto.c ext4_set_context (ext4_convert_inline_data) | no on-disk effect: the form cannot exist; existing EXT4-CRYPT-022; link CASEFOLD-015 -> CRYPT-022 added |
| inline_data converted to a block directory under metadata_csum (tail appears) | inline.c conversion | existing EXT4-INLINE-023 (notes) |
| inline_data + large_dir / dir_index (is_dx_dir true for inline dirs) | dir.c is_dx_dir | existing EXT4-INLINE-021/023 and HTREE-023 notes; no new form |
| large_dir 3-level + metadata_csum / casefold | namei.c ext4_dir_htree_level, dx_probe | existing EXT4-HTREE-005, -019, -020; the encrypted + casefold node limit is covered by the new case (applies to every interior level) |
| casefold + dir_index: hash over folded name | hash.c ext4fs_dirhash | existing EXT4-CASEFOLD-006 |
| encrypt without casefold + dir_index: hash over ciphertext | namei.c htree_dirblock_to_tree | existing EXT4-CRYPT-021 |
| dirdata (incompat 0x1000) + any dirent feature | ext4.h EXT4_FEATURE_INCOMPAT_DIRDATA defined; absent from EXT4_FEATURE_INCOMPAT_SUPP (kernel) and EXT2_LIB_FEATURE_INCOMPAT_SUPP (e2fsprogs); no code reads dirdata | no case: both drivers refuse the feature; EXT4-FEATURES-013 covers the flag. No dirent layout is defined, so there is no interaction |
| deleted entry + hash in dirent | namei.c ext4_generic_delete_entry memset of the whole rec_len; htree_dirblock_to_tree (hash read only when name_len && inode) | no new form: same zeroed gap as EXT4-DIR-007/008; both land in v5.13 |

## Invariant leads (INTERACT-DIRENT.invariant-leads.jsonl)

1. Node limit mismatch between kernel and e2fsprogs for encrypted + casefolded interior nodes.
2. Trailing margin of 20 bytes for entries in hash-in-dirent directories without metadata_csum.
3. Minimum rec_len 20 for non-fake entries of hash-in-dirent directories.

## For other resources

- encryption policy / contexts (CRYPT area): none beyond the pairs above.
- HTREE-022 text says the node limit is (blocksize - 8)/8 for all directories; the new case shows the encrypted + casefolded exception. HTREE-022's notes could name NEW-INTERACT-DIRENT-001 (the reverse link is added by the merge).
- HTREE-005 (3-level) and HTREE-030 share the large_dir resource with the DIRENT node limit only through the new case.

## Unresolved / notes

- The merge script's NEWREF pattern (`NEW-(?!R\d\d-)[A-Z0-9]+-\d{3}`) does not match `NEW-INTERACT-DIRENT-001` (the brief's naming has a hyphen inside the feature part). The new records reference each other by that name; apply_patches.py needs the pattern widened, or the IDs renamed (for example `NEW-INTERACTDIRENT-001`), before merging.
- Whether mke2fs accepts `^filetype` with `metadata_csum` was not found refused anywhere in mke2fs.c, tune2fs.c or the kernel; proving is Phase 2's job.
- e2fsprogs after v1.47.4 was not read; the e2fsprogs form (002) is stated for v1.47.4.
