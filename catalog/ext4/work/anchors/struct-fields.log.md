# anchors-redo: struct-fields

Script: `tools/corpus/ext4/anchors/struct-fields.py` (run in WSL with `~/.venvs/corpus/bin/python`; libclang 18 via `clang.cindex`, gcc 13 for the second method).
Output: `catalog/ext4/anchors/struct-fields.tsv` (old columns plus `offset`, `size` in bytes from clang; `Nb` = bit-field width). Diff: `struct-fields.diff.tsv`. Unlisted-struct report: `struct-fields.unlisted.tsv`.

## How the headers are parsed
- Flags: `-nostdinc -D__KERNEL__ -ffreestanding -std=gnu11 -target x86_64-linux-gnu -DCONFIG_64BIT=1 -DCONFIG_X86_64=1 -DCONFIG_HZ=250 -include linux/kconfig.h -include linux/types.h -I include -I include/uapi -I fs/ext4 -I <linux root>` plus a temp stub dir.
- The pinned checkout has no `arch/` tree and no `generated/` headers. Every missing include is stubbed in a temp dir (found by `gcc -M -MG`, then by clang "file not found" retries). Stubs are EMPTY, except these five which map to the generic version (what x86 uses): `asm/types.h`, `asm/bitsperlong.h` (defines `__BITS_PER_LONG 64`), `asm/posix_types.h`, `asm/byteorder.h` (little endian), `asm/ioctl.h`.
- Stubbed (57 for the listed structs, 72 after the discovery scan): asm/atomic.h asm/auxvec.h asm/barrier.h asm/bitops.h asm/bug.h asm/cache.h asm/cacheflush.h asm/cfi.h asm/compat.h asm/current.h asm/device.h asm/div64.h asm/elf.h asm/errno.h asm/fcntl.h asm/hardirq.h asm/io.h asm/ipcbuf.h asm/irqflags.h asm/kmap_size.h asm/linkage.h asm/mmiowb.h asm/mmu.h asm/module.h asm/page.h asm/param.h asm/percpu.h asm/percpu_types.h asm/pgtable.h asm/preempt.h asm/processor.h asm/ptrace.h asm/resource.h asm/rwonce.h asm/sembuf.h asm/shmparam.h asm/siginfo.h asm/signal.h asm/socket.h asm/sockios.h asm/stat.h asm/string.h asm/swab.h asm/thread_info.h asm/timex.h asm/topology.h asm/uaccess.h asm/unistd.h generated/autoconf.h generated/bounds.h generated/rq-offsets.h generated/timeconst.h (and more for the discovery files).
- The rest of the kernel code in these TUs has thousands of errors from the stubs; they are irrelevant: a struct is accepted only if every field type resolved and the layout self-check passes. The kernel config is not set, so the structs are read in the no-`CONFIG_*` form except 64BIT/X86_64. `unsigned long` (quota v1 `dqb_btime`, `dqb_itime`) is the x86_64 size, 8 bytes; the source comment says it differs on 32-bit.
- `fsverity_descriptor` is read with `__KERNEL__` defined: fields `sig_size` (offset 4) and `signature[]`. The userspace form names the same 4 bytes `__reserved_0x04` and has no `signature`.

## Self-check (independent method, fails the script on mismatch)
Per struct: clang leaf-field count must equal a leaf count taken from the text of the struct in `gcc -E -P` output (brace matching, top-level `;` split, comma-separated declarators), and last leaf offset+size must be inside the struct with less than one alignment of tail padding. All 49 structs pass. Output of the final run:

```
self-check (struct, size, clang leaves, gcc-text leaves, tail pad bytes, ok):
  ext4_super_block                1024  105  105   0 True
  ext4_group_desc                   64   23   23   0 True
  ext4_inode                       160   42   42   0 True
  ext4_dir_entry                   264    4    4   1 True
  ext4_dir_entry_2                 264    5    5   1 True
  ext4_dir_entry_hash                8    2    2   0 True
  ext4_dir_entry_tail               12    5    5   0 True
  mmp_struct                      1024    9    9   0 True
  ext4_orphan_block_tail             8    2    2   0 True
  ext4_extent_header                12    5    5   0 True
  ext4_extent                       12    4    4   0 True
  ext4_extent_idx                   12    4    4   0 True
  ext4_extent_tail                   4    1    1   0 True
  ext4_xattr_header                 32    6    6   0 True
  ext4_xattr_ibody_header            4    1    1   0 True
  ext4_xattr_entry                  16    7    7   0 True
  fake_dirent                        8    4    4   0 True
  dx_countlimit                      4    2    2   0 True
  dx_entry                           8    2    2   0 True
  dx_root                           32   10   10   0 True
  dx_node                            8    2    2   0 True
  dx_tail                            8    2    2   0 True
  ext4_acl_entry                     8    3    3   0 True
  ext4_acl_entry_short               4    2    2   0 True
  ext4_acl_header                    4    1    1   0 True
  ext4_fc_tl                         4    2    2   0 True
  ext4_fc_head                       8    2    2   0 True
  ext4_fc_add_range                 16    2    2   0 True
  ext4_fc_del_range                 12    3    3   0 True
  ext4_fc_dentry_info                8    3    3   0 True
  ext4_fc_inode                      4    2    2   0 True
  ext4_fc_tail                       8    2    2   0 True
  journal_header_s                  12    3    3   0 True
  journal_block_tag3_s              16    4    4   0 True
  journal_block_tag_s               12    4    4   0 True
  jbd2_journal_block_tail            4    1    1   0 True
  jbd2_journal_revoke_header_s      16    2    2   0 True
  commit_header                     64    9    9   4 True
  journal_superblock_s            1024   22   22   0 True
  fscrypt_context_v1                28    6    6   0 True
  fscrypt_context_v2                40    8    8   0 True
  fscrypt_symlink_data               2    2    2   0 True
  fsverity_descriptor              256   10   10   0 True
  v2_disk_dqheader                   8    2    2   0 True
  v2_disk_dqinfo                    24    6    6   0 True
  v2r0_disk_dqblk                   48    9    9   0 True
  v2r1_disk_dqblk                   72   10   10   0 True
  qt_disk_dqdbheader                16    5    5   0 True
  v1_disk_dqblk                     40    8    8   0 True
structs: 49, fields: 380, self-check failures: 0
discover: 4 unlisted on-disk-looking structs -> catalog/ext4/work/anchors/struct-fields.unlisted.tsv
stubbed after discover: 72
exit=0
```

During development the check caught one real defect: clang gave `dx_root` 6 leaves and the text gave 10 because a tagged struct defined inside another (`struct dx_root_info {...} info;`) has the file, not the outer struct, as its semantic parent in C. Fixed by testing the source extent.

## Diff against the old list (373 -> 380 items)
- added 8: `v1_disk_dqblk.*` (struct `v1_disk_dqblk`, fs/quota/quotaio_v1.h, quota v1 on-disk record; not in the old STRUCTS).
- renamed 5: `dx_root.<f>` -> `dx_root.info.<f>` for `reserved_zero hash_version info_length indirect_levels unused_flags` (field `info` of tagged inner `struct dx_root_info`; old extractor dropped the member name). Anchor-map entries on the old keys need re-keying by the map step.
- removed 1: `fsverity_descriptor.__reserved_0x04`. It is the `#else` branch of `#ifdef __KERNEL__`; the old regex read both branches. Same bytes as `sig_size`.
- Old list had no struct with 0 coverage change otherwise; all other 48 structs have identical field sets.

## On-disk structs the pinned sources have that are not covered
Discovery scan (structs defined in fs/ext4, fs/jbd2, fs/crypto, fs/verity, fs/quota, a few uapi headers, that have any `__le*/__be*` field, `__packed`, or "disk" in the name): `struct-fields.unlisted.tsv`. Result:
- `v1_disk_dqblk`: on-disk, added to STRUCTS (found by name, not by `__le`).
- `dx_root_info`: on-disk, now covered as `dx_root.info.*`.
- `fsverity_formatted_digest` (include/uapi/linux/fsverity.h): not stored on disk; it is the structure that is hashed/signed (magic, digest_algorithm, digest_size, digest[]). Not added.
- `Indirect` (indirect.c), `ext4_inode_info` (ext4.h): in-memory, not added.
- Not found by the heuristic but checked by listing struct names in the headers: fscrypt uapi policy structs (`fscrypt_policy_v1/v2`, key specifiers) are ioctl arguments, not on-disk (the on-disk forms are `fscrypt_context_v1/v2`, covered).
- e2fsprogs v1.47.4 (not parsed, names listed from lib/ext2fs headers): its on-disk structs mirror the kernel's (`ext2_super_block`, `ext4_group_desc`, `ext2_inode_large`, `ext2_dir_entry*`, `ext3_extent*`, `ext2_ext_attr_*`, `ext2_dx_*`, `mmp_struct`, `ext4_fc_*`, `commit_header`, `v2_*`). Only `ext2_group_desc` (the 32-byte prefix of `ext4_group_desc`) and `ext2_inode` (the 128-byte prefix of `ext4_inode`) are separate struct names with no kernel counterpart; they are prefixes, not separate structures. Not added.
- Unresolved: `ext4_xattr_entry.e_name[]` / `signature[]` flexible arrays are size 0 by design. Nothing else open.
