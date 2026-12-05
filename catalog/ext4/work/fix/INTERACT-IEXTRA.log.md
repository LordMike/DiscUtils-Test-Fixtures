# INTERACT-IEXTRA: the inode body beyond 128 bytes

Resource: bytes 128..s_inode_size of the inode: i_extra_isize and the fields it covers, then the in-inode xattr area.
Sources read: linux v7.3 fs/ext4/{inode.c (__ext4_iget, ext4_iget_extra_inode, __ext4_expand_extra_isize, ext4_try_to_expand_extra_isize, ext4_fill_raw_inode, ext4_inode_csum_verify), xattr.c (ibody_get, shift_entries, move_to_block, make_inode_space, expand_extra_isize_ea, inode get/set ref/hash, verify_hashes), xattr.h (IHDR, IFIRST, EXT4_INODE_HAS_XATTR_SPACE), inline.c (get_max_inline_xattr_value_size, ext4_get_max_inline_size, ext4_find_inline_data_nolock), ext4.h (EXT4_FITS_IN_INODE, xtime macros, ext4_has_inline_data), verity.c (begin_enable_verity), super.c (ea_inode/Hurd checks)}; e2fsprogs v1.47.4 lib/ext2fs/{ext_attr.c, inline_data.c, inode.c, csum.c, initialize.c}, e2fsck/pass1.c, misc/{mke2fs.c, tune2fs.c}, resize/resize2fs.c; kernel history for ac27a0ec112a, dec214d00e0d; e2fsprogs history for 50d0998c, 216d6b76. Scratch: scratchpad/INTERACT-IEXTRA (Windows mount, no libclang used).

## Pair table

| Pair | Site | Result |
|---|---|---|
| i_extra_isize x in-inode xattr start | IHDR (xattr.h): 128 + i_extra_isize | EXT4-XATTR-001, EXT4-INODE-009 |
| i_extra_isize x inline-data capacity | get_max_inline_xattr_value_size (inline.c) | EXT4-INLINE-017, EXT4-INLINE-005 |
| inode size 128/256/larger x inline capacity | same, s_inode_size term | EXT4-INLINE-016, -018, EXT4-INODE-004 |
| inline data x other in-inode xattrs (ACL, label, crypt context) | get_max_inline_xattr_value_size min_offs scan; ext4_xattr_make_inode_space skips system.data | EXT4-INLINE-014, EXT4-ACL-005, EXT4-CRYPT-004 |
| i_extra_isize growth x in-inode xattrs | ext4_expand_extra_isize_ea, ext4_xattr_shift_entries (entries move, values stay, e_value_offs reduced), ext4_xattr_move_to_block | result form is an ordinary inode with a larger i_extra_isize and possibly a block xattr: EXT4-INODE-009, EXT4-XATTR-003. No separate on-disk form. The growth fails with ENOSPC when only system.data is left to move: the inode keeps the smaller i_extra_isize (EXT4-INODE-003 form) |
| i_extra_isize x i_checksum_hi | ext4_inode_csum_verify, ext2fs_inode_csum_verify (has_hi) | EXT4-CSUM-009/-010; link TIME-016 <-> CSUM-009 added |
| i_extra_isize x extra timestamps, crtime | EXT4_FITS_IN_INODE per field | EXT4-TIME-016..021, -030 |
| i_extra_isize x i_version_hi, i_projid | EXT4_FITS_IN_INODE | EXT4-INODE-029, EXT4-PROJECT-007 |
| i_extra_isize 0 x in-inode xattr header at 128 | __ext4_iget skips ext4_iget_extra_inode; libext2fs skips; e2fsck pass1 reads magic at 128 | NEW-INTERACT-IEXTRA-001 (the existing INODE-007 text claimed the magic sits at 128; corrected by a `set`) |
| i_extra_isize 0 x inline data | ext4_get_max_inline_size, ext4_find_inline_data_nolock return 0 | stated in EXT4-INLINE-018 notes; link INLINE-018 <-> INODE-007 added; invariant lead written |
| EA inode (hash in i_atime, refcount in i_ctime/l_i_version) x extra time fields | ext4_xattr_inode_set_hash, EXT4_INODE_SET_XTIME_VAL | existing EXT4-EAINODE-003 note covers the kernel form with extra fields; new NEW-INTERACT-IEXTRA-002 (no extra fields) and -003 (libext2fs writer leaves extra bytes zero) |
| EA inode reference in an in-inode entry x ibody space | e_value_inum entries take 16 + name bytes, no value space | EXT4-EAINODE-002, EXT4-XATTR-018 |
| encryption context x ibody space, inline | ialloc.c clears MAY_INLINE_DATA for encrypted inodes; context lands in ibody first | EXT4-CRYPT-004, -022, -027 |
| ACL / security label x ibody space | ext4_xattr_set_handle: ibody first, block on ENOSPC | EXT4-ACL-001/-005, EXT4-XATTR-031; label is an ordinary xattr (index 6), no code branch of its own |
| verity x ibody | verity.c keeps the Merkle tree and descriptor past EOF, not in xattrs; ext4_convert_inline_data before enabling | no on-disk effect on the inode body; inline conversion is EXT4-VERITY-015 |
| fast commit inode tag x i_extra_isize | tag carries 128 + i_extra_isize bytes, or the whole inode for inline data | EXT4-FASTCOMMIT-018, -026 |
| tune2fs -I x extra area | resize_inode in tune2fs.c; update_inline_xattr_hashes reads magic at 128 + i_extra_isize | EXT4-INODE-015 |
| resize2fs inode renumbering x ibody ea_inode entries | resize2fs.c fix_ea_ibody_entries reads magic at 128 + i_extra_isize, skips when 0 | tool behaviour on an existing form (EXT4-EAINODE-002); no on-disk form |
| in-inode area size boundary (128 + i_extra_isize + 4 header, + 4 terminator) | EXT4_INODE_HAS_XATTR_SPACE (needs 8 bytes), libext2fs (needs more than 4), e2fsck (skips when i_extra_isize >= max - 4) | no entry fits below 24 bytes (4 header, 16 entry minimum, 4 terminator), so no on-disk effect between the readers' thresholds |
| ibody e_hash | kernel writes 0 for plain entries, hash for ea_inode entries | EXT4-XATTR-001, EXT4-EAINODE-006 |

## New cases

- NEW-INTERACT-IEXTRA-001 (EXT4-INODE): i_extra_isize 0 with an xattr header at 128. The little-endian magic bytes 00 00 02 EA make offset 128 read as i_extra_isize 0 and offset 130 read as 0xEA02 (where i_checksum_hi sits). Kernel and libext2fs expose no in-inode xattrs from it, e2fsck validates them.
- NEW-INTERACT-IEXTRA-002 (EXT4-EAINODE): EA inode on 128-byte inodes (or i_extra_isize < 16): hash stored in plain i_atime; kernel clamps a hash with bit 31 set when it writes.
- NEW-INTERACT-IEXTRA-003 (EXT4-EAINODE): EA inode written by libext2fs: i_atime_extra stays zero where the kernel writes epoch bits 1 for a hash with bit 31 set.

## Link fixes (append only)

New cases linked both ways. Existing pairs missing a link: INLINE-018 <-> INODE-001, XATTR-022, INODE-007; INLINE-016 <-> INODE-004; INLINE-017 <-> INODE-003, INODE-010; TIME-016 <-> CSUM-009; XATTR-001 <-> INODE-003, INODE-010. The INODE.patch (NEW-INODE-002 and TIME-017 set) was not touched; my appends do not clobber it.

## Other

- `set` EXT4-INODE-007 logical_effect: old text said any in-inode xattr magic sits at offset 128, which only e2fsck honours.
- Leads in INTERACT-IEXTRA.invariant-leads.jsonl: INLINE_DATA_FL with no system.data entry (PR_1_INLINE_DATA_NO_ATTR); EA inode hash vs clamped atime on inodes without i_atime_extra.
- Not cited, left for ledger/version workers: the e2fsprogs behaviour "ext2fs_xattrs_write sets i_extra_isize to s_want_extra_isize, or 4 when that is 0" is the way a libext2fs write makes an i_extra_isize = 4 inode with in-inode xattrs (EXT4-TIME-016 form); no release citation read for when that began, so written_by of TIME-016 is not set.

## Unresolved

- Whether kernel v7.3 can read back a kernel-written EA inode on a 128-byte-inode filesystem when the hash has bit 31 set: the source shows the clamp on write and the exact-equality check on read; running it is Phase 2.
- Version of the e2fsck rule that reads the magic at 128 when i_extra_isize is 0 (check_inode_extra_space): not traced, the case's `since` rests on the kernel ac27a0ec112a branch.

## For other resources

- EXT4-INODE-012 / s_want_extra_isize: superblock-vs-inode (SUPER resource): mke2fs sets s_min/want_extra_isize to 32 only when s_inode_size >= 160 (initialize.c).
- INLINE vs EXTENTS flags in e2fsck fix_inline_data_extents_file uses i_extra_isize to size the inline limit (i_block resource).
- Inode-number resource: ext3 initial copy skipped the extra-isize read for the reserved inodes below s_first_ino + 1 (ac27a0ec112a); not present in v7.3 (no case written, history only).
