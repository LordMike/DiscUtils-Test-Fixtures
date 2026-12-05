# settle XATTR (areas: xattr; 47 cases, 275 check lines)

Inputs: work/check/xattr.jsonl, work/check/packets/xattr.jsonl, work/check/xattr.log.md, dispatch-queue.md and wave2-notes.md lines for these IDs.
Sources read: linux v7.3 and e2fsprogs v1.47.4 cache clones (git show / git log -S / git describe --contains; v2.6.28, v3.2, v3.8, v4.13, v4.13-rc1, v4.14 trees of fs/ext4/xattr.c).
Output: XATTR.patch.jsonl (21 set, 1 append, 1 new). Self-check: patch applied to a scratch copy of cases.jsonl, lint-catalog.py: 0 problems.
Note: cases carry citations added after the check packet (survey workers, indices beyond the packet); the check lines cover only the packet prefix, indices still line up.

## Per case

- ACL-001 .. ACL-007: agree (all citations found; ext3 initial import 1da177e4c3f4 carries the same layout).
- ACL-008: fixed. Citation 3 found false (fs/ext3 absent at v7.3); replaced by a kernel-history citation of the S_ISLNK tests in the v2.6.12-rc2 tree (ext3_set_acl, ext3_init_acl).
- EAINODE-001, -002, -004, -005, -007, -008, -012: agree.
- EAINODE-003: fixed. Citation 6 (Inode Timestamps section) dropped, found false. Doc/code conflict written into notes: inodes.rst puts the low reference-count half in i_ctime, code (kernel, e2fsprogs) puts the high half in i_ctime and the low half in i_version; the case follows the code.
- EAINODE-006: fixed. Citation 3 dropped (initial import has no EA inodes). Version stays v4.13 (dec214d00e0d first hashes the EA inode crc32c into e_hash; e50e5129f384, in the case's citation list, is in the same release).
- EAINODE-009: agree with a notes addition. `since` v4.14 kept: the refcount-1 and no-quota-uncharge behaviour the case describes comes from a6d05676047e (v4.14-rc1); v4.13 already reads the form through a hash-failure fallback (dec214d00e0d). The writer (Lustre ldiskfs) is out of tree; mainline e50e5129f384 wrote the i_mtime back-pointer but v4.13-rc1 xattr.c has no SET_PARENT, so no mainline release wrote it. All written into notes.
- EAINODE-010: fixed. Citation 2 dropped (initial import has no EA inodes); version stays on the e50e5129f384 citation.
- EAINODE-011: fixed. Citation 0 dropped (it words `ext4_xattr_inode_inc_ref_all` as running on block reuse; the call is in the new-block branch of `ext4_xattr_block_set`, the case's citation 3 already says so); citation 2 dropped (found false).
- XATTR-001 .. XATTR-009, -015, -017, -020, -029, -030, -031, -032: agree. (XATTR-029 notes already settle NEW-R16-002: a name with no handler prefix is refused by `xattr_resolve_name`, so index 0 is not reachable through the kernel.)
- XATTR-010: agree. `written_by.to` is the single writer `v6.1` (kernel, last release before the v6.2-rc1 `-funsigned-char` change); the e2fsprogs side (writes the signed variant on signed-char hosts through v1.46.5, unsigned from v1.46.6) is in notes. Dispatch item "free text written_by.to" is already resolved in the record.
- XATTR-011: agree (index 0 versus e2fsck `PR_1_EA_BAD_NAME` is already written into `logical_effect`).
- XATTR-012: fixed. Notes said `user.` is permitted only on regular files and directories; `xattr_permission` at v7.3 also allows sockets (v7.1, XATTR-030).
- XATTR-014: fixed (notes). `EXT4_XATTR_INDEX_LUSTRE` exists since v2.6.12-rc2 as the ext3 name; 617ba13b31fb is the rename. Indices 7 and 9 (absent from the handler map, written by inline.c and crypto.c) added.
- XATTR-018: agree; version-dependent note added (ibody-space test, v2.6.28 vs 179b14152dcb).
- XATTR-019: agree. Dispatch item recheck: `EXT4_XATTR_BLOCK_RESERVE` applies only with `ea_inode` (xattr.c `ext4_xattr_set_entry`), the case requires `^ea_inode`; stated in notes.
- XATTR-022: agree; same version-dependent note as XATTR-018.
- XATTR-023: agree, notes and one citation added. `since` e2fsprogs v1.42 kept (a block above 2^32 needs a 64bit filesystem; mke2fs cannot create one before v1.42). Kernel writes `i_file_acl_high` since v2.6.19-rc2 (a1ddeb7eaece) regardless of the 64bit feature.
- XATTR-024: fixed + new past form. Citations 5, 13 found false and 11 does not touch xattr code: dropped. Notes no longer cite f_fast_symlink_extents (no xattr in that image). Past form NEW-SETTLE-XATTR-001 added (bigalloc one-block charge, v3.2 to v3.8); 024 `supersedes` it. Wave2 item "non-bigalloc one-block form may need its own case": no, one block is one cluster without bigalloc, same arithmetic in every release.
- XATTR-025: fixed. `written_by.to` "v7.0" had no citation and contradicted the case (trusted./security. on these inode kinds are still written); set to null. Wave2 item "past form / superseded_by link to NEW-R16-003": no link, XATTR-030 (user. on sockets) does not replace the trusted./security. form; written into notes.
- XATTR-026: fixed. Citation 3 reworded (the crc32c phrase is the xattr.h comment, not in attributes.rst); citation 5 (e93376c20b70, mount support only) replaced by cc8e94fd126a (adds the xattr block checksum, v3.5-rc1). `written_by.from` "e2fsprogs 1.43" (no citation, disagreed with since v3.5) set to v3.5. Doc/code conflict written into notes: e2fsprogs `ext2_ext_attr.h` comment says inum when refcount = 1; kernel and `ext2fs_ext_attr_block_csum` use the block number always; the case follows the code. Closes the R07 item.
- NEW-SETTLE-XATTR-001: new past form (see XATTR-024).

## version-dependent

- Ibody xattr space test (XATTR-018, -022, -031): v2.6.28 `i_extra_isize != 0` only; v6.0-rc1 (179b14152dcb) adds `128 + i_extra_isize + 4 + 4 <= inode size`. Same result for valid 256-byte inodes.
- Signed/unsigned xattr name hash (XATTR-008/-010): kernel before v6.2-rc1 on signed-char hosts writes the signed variant, accepts either from v6.2-rc5 (f3bbac32475b); e2fsprogs through v1.46.5 writes it on signed-char hosts, v1.46.6 (38e98864) writes unsigned and accepts either.
- xattr block charge on bigalloc (XATTR-024): kernel one block through v3.8, cluster from v3.9-rc1 (1231b3a1eb57, Cc stable: stable releases not traced); libext2fs subtracts a cluster from i_blocks from v1.43.5 (6eae35c0).
- Block checksum (XATTR-026): kernel writes from v3.5-rc1 (cc8e94fd126a); libext2fs from 39f5659a (first contained in v1.43-WIP-2012-09-22).
- `i_file_acl_high` (XATTR-023): kernel writes it since v2.6.19-rc2 without testing 64bit; at v7.3 it is read only with 64bit; libext2fs sets it only with 64bit.
- EA inode forms (EAINODE-003/-009): Lustre back-pointer form read by v4.13 (fallback) and fully handled from v4.14; refcount/hash form v4.13.
- fast-symlink classification with ea_inode (XATTR-024 notes): changed in b4cc4a407726 (v6.17-rc3).
- ACL: e2fsprogs v1.44 to v1.44.4 mistranslated POSIX ACLs (RelNotes v1.44.5 line cited by ACL-001); the source does not say which bytes were written, so no case.

## for the user

- EAINODE-009 `since` v4.14: the rule "earliest release that writes the form" has no answer (writer is out-of-tree Lustre). Kept the first mainline release with the behaviour the case describes (v4.14, a6d05676047e); v4.13 reads the form with only a hash fallback. If you want `since` to be the first release that reads it at all, it is v4.13 (dec214d00e0d).
- XATTR-026 / XATTR-023 `since`: 026 uses the kernel (v3.5) because the kernel writes the block; 023 uses e2fsprogs v1.42 because the form needs a filesystem only mke2fs v1.42 can create. Same rule applied to different writers; say if you want one convention ("first release that can produce it from a fresh mkfs" would make 026 e2fsprogs v1.43).
- XATTR-013 (shared value region, listed for the user in the dispatch queue) is not in this area packet; no action here.

## not settled / outside this packet

- EAINODE-013 .. -020 and XATTR-033 were added after the check packet; not checked here.
- NEW-R10-001 (valid_blk.c e2fsprogs version) belongs to the SYMLINK group.
- NEW citations added after the packet by survey workers (e.g. XATTR-010 #8-#17, XATTR-025 #5-#6) were not in the check input; left as is.
