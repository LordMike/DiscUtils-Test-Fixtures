# VERITY invariants log

Output: VERITY.jsonl (18 invariants, all strict), VERITY.map.tsv (8 rows, all mapped or set aside).
Files read (linux v7.3, Windows cache; no libclang needed): fs/ext4/verity.c, fs/verity/{open.c,verify.c,enable.c,hash_algs.c,signature.c,fsverity_private.h,Kconfig},
include/uapi/linux/fsverity.h, include/linux/fsverity.h (FS_VERITY_MAX_DESCRIPTOR_SIZE), fs/ext4 grep of every verity reference (file.c ext4_file_open, inode.c, ioctl.c, ext4.h);
e2fsprogs v1.47.4 e2fsck/pass1.c (VERITY_FL uses), tests/f_verity/{script,mkimage.sh,expect.1}. Not read: fs/verity/{read_metadata.c,measure.c,init.c,pagecache.c}
(no format rules; reading metadata and measuring are outside the lists).

## Class
All 18 are strict: every site returns -EFSCORRUPTED, -EINVAL, -EFBIG, -EMSGSIZE or an I/O error (hash mismatch) to the caller of open or read.
e2fsck has no problem code for any of them: it only exempts VERITY_FL inodes from past-i_size complaints (pass1.c lines 2996 and 3654), so the kernel sets every class.
Class not settled: EXT4-INV-VERITY-018 (builtin signature). The check runs only with CONFIG_FS_VERITY_BUILTIN_SIGNATURES and depends on the keyring, not on the stored bytes;
recorded strict from fsverity_verify_signature, with a reader that has no keyring unable to check it.

## 64K alignment claim (fs/verity/Kconfig)
Settled from source: the Kconfig comment ("Filesystems cache the Merkle tree at a 64K aligned offset in the pagecache", PAGE_SHIFT <= 16) is about ext4's own layout.
ext4_verity_metadata_pos() = round_up(i_size, 65536) is a file offset; ext4 writes the tree through the inode's own page cache (pagecache_write via aops->write_begin),
so the on-disk logical offset equals the page-cache offset, independent of the filesystem block size. Covered by EXT4-VERITY-002/003/004 (cases) and invariant 017.
Descriptor: starts at round_up(metadata_pos + tree_size, blocksize); trailer in the last 4 bytes of the last block (cases 002, 013; invariants 003, 004).

## Version facts (verified, git describe --contains)
- ext4 verity.c with the 64K position, descriptor and trailer: c93d8f885809, v5.4-rc1. Descriptor validation, level/log_blocksize checks: fd2d1acfcadf (v5.4-rc1); signature: 432434c9f8e1 (v5.4-rc1); hash algs: 671e67b47e9f (v5.4-rc1).
- Sub-page tree block size (log_blocksize range check with i_blkbits, past-EOF zero check in verify_data_block): 5306892a50bf, v6.3-rc1. Before it log_blocksize had to equal PAGE_SHIFT (past form of invariant 013).
- "Too many blocks in Merkle tree" (1 << 23 limit): 284d5db5f99e, v6.3-rc1.
No unverified claims; nothing to add to ledger-candidates.

## Not written as invariants
- verify_data_block "Data past EOF is not zeroed" (verify.c): applies to blocks fully past i_size inside the last page when tree block size < page size; ext4_mpage_readpages zeroes such blocks itself, so there is no stored form to break. Left out.
- MAX_LEVELS/arity arithmetic for 8 levels is unreachable with SHA-256 and 4K blocks within s_maxbytes; invariant 014 breaks it with 1K tree blocks and SHA-512.

## For the orchestrator
- applies_to_cases: EXT4-INLINE-029 does not exist in the cases.jsonl I read (the merge is in progress); invariant 001 omits it. Add it once merged (verity files are never inline).
- Case notes with hedges (cases.jsonl, VERITY fix worker): VERITY-016 notes "Probably status could-not-trigger" and VERITY-017 "may end as could-not-trigger" are forecasts the common brief forbids; VERITY-008 notes "Unverified that enabling on an empty file succeeds" (enable.c build_merkle_tree handles data_size == 0 explicitly: root hash all zero, no tree).
- VERITY-018 source cites "fs/verity/open.c: validate_descriptor"; the function is validate_fsverity_descriptor.
- VERITY-010 note ("Whether the 6.3 note refers to this exact limit is from reading fsverity.rst") is settled: the range check is fs/verity/open.c fsverity_init_merkle_tree_params, introduced by 5306892a50bf in v6.3-rc1.
- VERITY-001 `since` names e2fsprogs 1.44.4; the kernel side is v5.4-rc1 (c93d8f885809).
- Whether e2fsck should have a check for the descriptor: none exists in v1.47.4.
