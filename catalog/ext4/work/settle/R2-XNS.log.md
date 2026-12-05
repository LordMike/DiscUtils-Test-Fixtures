# R2 settle, group XNS (areas xattr, names, special)

Inputs: `work/check-r2/{xattr,names,special}.jsonl` and `work/check/packets-r2/*` (18 cases, 134 check lines, 0 found=false), dispatch-queue
lines from "round2-prep done" onward. Sources: linux v7.3 and e2fsprogs v1.47.4 caches (git history, tags). Output:
`work/settle/R2-XNS.patch.jsonl` (21 ops: 20 set, 1 new). Self-check: patch applied to a scratch copy of `cases.jsonl`, lint over the
whole copy: 0 problems.

## Per case

- EXT4-EAINODE-013: fixed + new past form. The clamp in `EXT4_INODE_SET_XTIME_VAL` (check #3) is not in every release: 4881c4971df0
  (v5.4-rc1) added it; v4.13 and v5.3 `EXT4_INODE_SET_XTIME` write `cpu_to_le32(tv_sec)` before the FITS test, and
  `ext4_xattr_inode_set_hash` is `i_atime.tv_sec = hash` in both. Past form `NEW-SETTLE-XNS-001` (v4.13..v5.3, bit-31 hash stored
  whole); 013 `supersedes` it, notes and two citations added. 013 keeps `since` v4.13 because the plain-field layout is identical
  since v4.13; the supersession covers only the bit-31 sub-case (said in the notes).
- EXT4-EAINODE-014: fixed (notes + citation). Check #3 holds; the kernel epoch-bit store is release-dependent: `ext4_encode_extra_time`
  at v4.13 computes the bits only when `sizeof(tv_sec) > 4`, 7b62b293200f (v4.19-rc1, timespec64) makes it unconditional, so 32-bit
  kernels v4.13..v4.18 leave epoch 0 like libext2fs. Listed under version-dependent.
- EXT4-EAINODE-015, -016, -018, -019, -020: agree (all citations found; EAINODE-019 #5 re-read: `inc_ea_inode_refs` once per block at
  first sight and once per in-inode area, as the case says).
- EXT4-EAINODE-017: fixed. Citation 3 reworded: the commit's own condition was `(s->end - s->base) == i_blocksize(inode)`; the tag v4.13
  and v7.3 pass `is_block`. Rule unchanged.
- EXT4-XATTR-008: fixed. Citation 3 now names the ext3 files of the initial import (no fs/ext4 there); notes say which writers produce
  the unsigned variant (kernel v6.2-rc1, e2fsprogs v1.46.6) and point to XATTR-010.
- EXT4-XATTR-010: fixed. #17 path is `fs/ext4/xattr.c`; #3 names the test files (`image.gz`, `script`, `expect.1`); #4 (kbuild
  3bc753c06dd0) kept, it is why the kernel's last signed writer is v6.1 (build commit, not an fs/ext4 file; `at` v6.2-rc1) and #5
  `at` v6.2-rc5; notes restated once (kernel and e2fsprogs sentences duplicated each other, no claim added or dropped).
  `written_by.to` v6.1 stays (kernel); e2fsprogs last signed writer is v1.46.5 (in notes).
- EXT4-XATTR-024: fixed. #1, #3, #5 (and #2 duplicate) merged into one citation of the v7.3 function showing both branches (feature off:
  `i_blocks - ea_blocks`, feature on: size test); #4 (RelNotes v1.36, says nothing on i_blocks) dropped, claim stands on the tests;
  #10 is `kernel-history` at v6.17-rc3. Notes: subtraction applies from v6.17-rc3 only when the feature is off, before it when the
  symlink inode lacks `EXT4_EA_INODE_FL` (which marks only the xattr inode).
- EXT4-XATTR-025: fixed. #2 labels the root inode only; #4 names the ext3 tree; line ranges of #5, #6, #8 corrected from the tags
  (v2.6.28 58-65; v3.16 65-73; v5.15 109-119). XATTR-025/030 pairing: no `supersedes` link (XATTR-025 covers trusted./security., which
  v7.1 did not change; XATTR-030 is a user. form on sockets), as already written in XATTR-025's notes; settled, not left open.
- EXT4-XATTR-030: fixed. Ranges of #3 (65-73), #4 (129-132), #6 (127-130). The notes' "or by a tool" now cites mke2fs -d.
- EXT4-XATTR-033, -034: agree.
- EXT4-NAMES-018: fixed. Citation 1: half MD4 and TEA use `str2hashbuf`, legacy calls `dx_hack_hash`; none has a signedness variant.
- EXT4-SYMLINK-010: fixed. Kernel history cited (407cd7fb83c0 v4.13-rc1, fc82228a5e38 v4.15-rc4, b4cc4a407726 v6.17-rc3); notes state the
  window in which an EA-inode fast symlink was classified slow (v4.15-rc4 to v6.17-rc2). Bytes on disk do not change: no past form.
- EXT4-SYMLINK-016: fixed, no new case. Read `__ext4_new_inode` (zeroes `i_data`, `ext4_ext_tree_init` for S_ISLNK) and `ext4_symlink`
  (memcpy of target and NUL only) at v2.6.28, v3.8, v4.19, v5.15, v6.12, v7.3: the bytes are the same, so the short-target form is this
  case at every release. Only the gate differs: at v2.6.28 `test_opt(sb, EXTENTS)` (mount option), removed by 83982b6f4720
  (v2.6.29-rc1) so the feature alone decides. `since` `<= v2.6.28` stays. Citation 3 names `ext4_fill_raw_inode`.

## Version-dependent

- Hash/refcount in an EA inode without time-extra fields: kernel v4.13..v5.3 store the low 32 bits, v5.4+ clamp to 0x7FFFFFFF
  (NEW-SETTLE-XNS-001); libext2fs stores the raw value.
- Epoch bits of `i_atime_extra` for a bit-31 hash: kernel sets them (64-bit kernels v4.13..v4.18, all kernels v4.19+), libext2fs v1.44.0+
  leaves 0 (EAINODE-014).
- xattr name hash signedness: kernel up to v6.1 and e2fsprogs up to v1.46.5 follow host `char`; unsigned from v6.2-rc1 / v1.46.6.
- Fast-symlink test with ea_inode: kernel classification differs v4.13 / v4.15-rc4 / v6.17-rc3 (SYMLINK-010, XATTR-024); e2fsprogs i_size
  based from v1.44.0.
- Fast-symlink extent-header residue: written only with `-o extents` at v2.6.28..v2.6.29-rc1, feature alone later.

## For the user

- XATTR-030 `since` v7.1: `mke2fs -d` (c84da2ee, v1.43) copies xattrs of a socket without a type test (`create_inode.c` S_IFSOCK then
  `set_inode_xattr`), so a tool could write `user.*` on a socket before v7.1 if its source had one; on Linux no source can (VFS refused it
  until dc0876b9846d). `since` left at v7.1 (kernel writer); decide whether a copying tool counts as a writer when its input cannot exist.

## Not in this group

huge_file `i_blocks` high bits, CRYPT-001, GROUPS-012, JOURNAL-033 and DIR-015 decisions concern other IDs; none of mine.
