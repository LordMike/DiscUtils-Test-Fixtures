# wave 2 fix: INLINE (30 cases, INLINE-001..034 with gaps)

Sources read: fs/ext4/inline.c (header, get_max_inline_xattr_value_size, ext4_find_inline_data_nolock, truncate), fs/ext4/inode.c (ext4_setattr, __ext4_iget), fs/ext4/symlink.c, e2fsprogs misc/mke2fs.c, debugfs/debugfs.c do_features, lib/ext2fs/{mkdir,symlink,inline_data}.c, RelNotes 1.43.5 and 1.44.0, inlinedata.rst, plus git history in the cache. Scratch files in scratchpad/wave2-INLINE.

1. Lint: INLINE-001 logical_effect, -012 notes, -018 notes, -034 notes fixed. `requires`/`excludes` "not machine-readable" findings left to the other worker.
2. Notes items: none name INLINE; INLINE-009/-011 invariant classes belong to the invariants step. Doc-vs-code capacity (INLINE-005) settled: code gives 128 bytes for 256-byte inode, extra_isize 32 (132 at 28); doc's 160 is not computed by code; compact key present since v3.8 first commit.
3. Ledger (8 rows replaced, all now verified): v3.8 merge; dax=always check v4.15 (559db4c6d784); setattr convert v7.0 (ed9356a30e59); mke2fs 128-byte refusal v1.43 (b451c8dd); inline symlinks: kernel only reads (v6.0, 5a57bca9050d), ext4_symlink has no inline branch in v3.8, v4.0, v5.18, v7.3 so the old row claim "older kernels wrote them" is withdrawn; 60-byte symlink row gets exact range v1.43..v1.43.9; doc capacity row reworded; both-flags check v6.18 (1d3ad183943b).
   Not touched: row "Docs say system. (index 7) is for inline_data only" (area xattr, versions null, unverified): left to the XATTR worker.
   Past form added: NEW-INLINE-001 (60-byte inline symlink without system.data, e2fsprogs v1.43..v1.43.9); INLINE-030 supersedes it, it is superseded_by INLINE-030 (catalog convention: newer case `supersedes`; the brief's wording is the reverse).
4. Variants: INLINE-016 gets inode size variants (512, 1024). INLINE-026 checked (root block-based since ino 2 < EXT2_FIRST_INO; lost+found made inline by ino 0 then expanded): both end as block directories, no split.
5. Duplicates: none found.
6. INLINE-034 retired as failure case; 5 rules in INLINE.invariant-leads.jsonl.

Not applied (since is another worker's): INLINE-012 `since` should be v7.0 (ed9356a30e59), not v3.8; INLINE-014/-017/-018 since values came from EXT4_INODE_HAS_XATTR_SPACE (v6.0, a macro) and -016 from s_inode_size; the functions were present in v3.8 -- since-review should look.
