# INTERACT-XBLOCK: external xattr block and EA inodes

Scope: shared blocks (refcount, mbcache) across files of different features, metadata_csum on xattr blocks, bigalloc cluster charge,
ea_inode values (refcount, hash), quota charging of xattr blocks and EA inodes, xattrs on special files, symlinks and inline-data
directories.

Files read: fs/ext4/xattr.c (set_handle, ibody_set, block_set, set_entry, release_block, inode_create/lookup_create/cache_find,
inode_iget, dec_ref_all, inc_ref_all, get_inode_usage, move_to_block, make_inode_space, block csum, cmp, cache_find), xattr.h,
inode.c (ext4_inode_is_fast_symlink, check_igot_inode, __ext4_iget i_file_acl, ext4_getattr), balloc.c ext4_new_meta_blocks, mballoc.c
(ext4_mb_new_blocks quota), extents.c (xattr fiemap), super.c (csum seed, Hurd checks), fs/quota/dquot.c (__dquot_alloc_space,
__dquot_transfer), include/linux/quotaops.h; e2fsprogs lib/ext2fs/ext_attr.c, csum.c, openfs.c, blknum.c, e2fsck/pass1.c
(check_ext_attr, check_ea_in_inode, check_large_ea_inode, check_blocks), e2fsck/pass4.c (check_ea_inode). Git history in the cache
for dec214d00e0d, 9c6e7853c531, 9e1ba00161a6, 7a9ca53aea10, 50d0998c, 1231b3a1eb57. No libclang scan; WSL copy not used.

## Pair table

| Pair / set | Site | Existing case or new ID |
|---|---|---|
| xattr block x i_blocks / quota, one cluster with bigalloc | xattr.c ext4_xattr_block_set (dquot_alloc_block C2B), mballoc.c ext4_mb_new_blocks | EXT4-XATTR-024 (existing) |
| shared block x each sharer's i_blocks | xattr.c ext4_xattr_block_set reuse branch | EXT4-XATTR-006, -024 (existing) |
| shared block x quota owners (uid/gid) | xattr.c reuse branch dquot_alloc_block, release_block dquot_free_block; e2fsck check_ext_attr / check_blocks | NEW-INTERACT-XBLOCK-007 |
| shared block x metadata_csum | xattr.c ext4_xattr_block_csum (seed + block number, no inode number) | EXT4-XATTR-026 (existing, notes cover shared blocks) |
| shared block x refcount limit | xattr.c reuse branch ref >= EXT4_XATTR_REFCOUNT_MAX | EXT4-XATTR-007, -032 (existing) |
| shared block x h_hash == 0 | xattr.c ext4_xattr_block_cache_find | EXT4-XATTR-009 (existing) |
| shared block across file types / features (regular, directory, symlink, special, inline) | ext4_xattr_cmp compares entries only; no inode attribute enters the key | no on-disk effect: nothing but the block content decides sharing; EXT4-XATTR-006 applies_to lists all kinds |
| shared block x encryption context | context holds a per-inode nonce, so blocks with it never compare equal (crypto.c ext4_xattr_set_handle call) | EXT4-CRYPT-027 (existing); no case |
| ACL x shared block / same block | acl.c via ext4_xattr_set_handle | EXT4-ACL-006 (existing) |
| ea_inode entry x block content equality | xattr.c ext4_xattr_cmp (e_value_inum compared) | covered in NEW-INTERACT-XBLOCK-005 notes |
| ea_inode x block space (reserve) | xattr.c ext4_xattr_set_entry, EXT4_XATTR_BLOCK_RESERVE | NEW-INTERACT-XBLOCK-003; EXT4-EAINODE-004 notes corrected |
| ea_inode x i_blocks of the owning inode | xattr.c ext4_xattr_inode_alloc_quota; e2fsck check_blocks | NEW-INTERACT-XBLOCK-001 |
| ea_inode x bigalloc | xattr.c round_up_cluster; e2fsck size_to_quota_blocks | NEW-INTERACT-XBLOCK-002 |
| ea_inode x quota charging (value + one inode per entry, transfer on chown) | xattr.c ext4_get_inode_usage, ext4_xattr_inode_alloc_quota | EXT4-EAINODE-010 (existing) |
| ea_inode dedup x owners | xattr.c ext4_xattr_inode_create owner[], ext4_xattr_inode_cache_find | NEW-INTERACT-XBLOCK-004 |
| ea_inode refcount x shared block | xattr.c ext4_xattr_block_set (inc_ref_all only in new-block branch), release_block; e2fsck pass1 check_ext_attr, pass4 check_ea_inode | EXT4-EAINODE-011 (existing; name, notes, source corrected) + NEW-INTERACT-XBLOCK-005 |
| ea_inode written by libext2fs (owner 0, no dedup, no value charge, no block sharing) | lib/ext2fs/ext_attr.c xattr_create_ea_inode, prep_ea_block_for_write | NEW-INTERACT-XBLOCK-006 |
| ea_inode x metadata_csum / csum_seed (seed derived from uuid with ea_inode alone) | super.c ext4_init_metadata_csum, csum.c ext2fs_init_csum_seed | EXT4-CSUM-018 notes, EXT4-CSUM-019 notes, EXT4-EAINODE-006 (existing) |
| ea_inode x fast symlink | inode.c ext4_inode_is_fast_symlink | EXT4-SYMLINK-010 (existing) |
| ea_inode x inline data (system.data refuses EA inode) | inline.c / EXT4-INLINE-033 | EXT4-INLINE-033 (existing) |
| ea_inode x Hurd creator OS | super.c ext4_check_feature_compatibility | EXT4-INV-SUPER-033 (existing invariant) |
| ibody EA-inode entry moved into the block on extra_isize expansion | xattr.c ext4_xattr_move_to_block (in_inode = !!e_value_inum, goes through block_set and the same lookup_create) | no on-disk effect beyond the ibody and block cases already listed |
| EA inode with its own xattrs | inode.c check_igot_inode | EXT4-INV-XATTR-019 (existing invariant) |
| Lustre-style EA inode x shared block | xattr.c ext4_xattr_inode_iget, ext4_xattr_inode_get | no case: the kernel write path never produces it (ext4_xattr_cmp needs equal e_value_inum); lead in INTERACT-XBLOCK.invariant-leads.jsonl |
| xattrs on special files | inode.c __ext4_iget (init_special_inode regardless of i_file_acl) | EXT4-XATTR-024 (merged SPECIAL-012), EXT4-XATTR-025 (existing) |
| xattrs on symlinks (fast symlink with block or EA inode) | inode.c ext4_inode_is_fast_symlink | EXT4-SYMLINK-010, -015 (existing) |
| xattr block on inline-data files and directories | inline.c; no i_file_acl branch in inline.c | EXT4-INLINE-015 (existing, files); directories: no on-disk difference, no case |
| xattr block x huge_file i_blocks unit | one block is a whole number of units | no on-disk effect |
| xattr block x 64bit i_file_acl high | inode.c __ext4_iget reads the high half only with 64bit | EXT4-XATTR-023 (existing); Hurd x 64bit refused (EXT4-INV-SUPER-033) |

## Existing-case corrections written to the patch

- EXT4-EAINODE-004: notes said a value of exactly EXT4_XATTR_MIN_LARGE_EA_SIZE is not moved. With the ea_inode feature the kernel
  also applies EXT4_XATTR_BLOCK_RESERVE in ext4_xattr_set_entry; the notes now state both. The case's `logical_effect` and `proof` still
  describe the libext2fs result (value in block); the worker who owns EAINODE should split writer forms or keep it as the tool form.
- EXT4-EAINODE-011: name, notes and one source replaced; its source named `ext4_xattr_inode_inc_ref_all on block reuse`, which the
  reuse branch does not call.

## Findings not applied (belong to other workers)

- EXT4-EAINODE-011 `since` is `<= v2.6.28` and `version_signal` is `flag:incompat`; the form needs ea_inode, introduced in v4.13
  (e50e5129f384, v4.13-rc1~85^2~45). The since worker should look.
- EXT4-INLINE-015 cites `fs/ext4/inode.c: ext4_getattr (stat->blocks for inline data with xattr block)`; ext4_getattr at v7.3 has
  no such branch (it calls generic_fillattr and sets attribute bits only). The citation names no symbol that exists in that form.
- EXT4-XATTR-019 says the single-value ceiling in a block is about 968 at 1024; the word `about` is a hedge-like value, and with
  ea_inode set the reserve rule lowers the kernel ceiling (NEW-INTERACT-XBLOCK-003). Notes correct only with `^ea_inode` as required.

## For other resources

- fast symlink x xattr block / EA inode (SYMLINK resource): existing SYMLINK-010 and -015 cover it.
- encrypted symlink or directory with the context in an xattr block (CRYPT x SYMLINK): CRYPT-027.
- EA inode `l_i_version` as refcount half x Hurd osd1 layout (INODE resource): INV-SUPER-033 is the refusal; INODE-028 notes the reuse.
- ea_inode x csum_seed x UUID change (CSUM resource): CSUM-018, -019.
- Project quota charge of the xattr block and EA values (PROJECT resource): the charge path is the same `dquot_alloc_*` on the inode;
  not written as a separate case because no project-specific branch exists in xattr.c.

## Not settled

- None of the new cases is run; the claims in -005 (reference counts after mbcache reuse) come from reading ext4_xattr_block_set and
  e2fsck check_ext_attr and are for Phase 2 to confirm with the driver.
- The merge script regex `NEW-(?!R\d\d-)[A-Z0-9]+-\d{3}` (tools/corpus/ext4/apply_patches.py) does not match the id form
  `NEW-INTERACT-XBLOCK-NNN` the brief prescribes (it has two hyphens before the number), so references to these IDs inside strings
  and `interacts_with` are not rewritten unless the regex is widened to `NEW-(?!R\d\d-)[A-Z0-9]+(?:-[A-Z0-9]+)*-\d{3}`.
