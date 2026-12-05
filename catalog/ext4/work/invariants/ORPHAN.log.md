# ORPHAN invariants log

Rows assigned: 36 (22 problem codes, 6 kernel check sites, 1 checksum, 7 tests). All 36 appear in ORPHAN.map.tsv. Invariants: 19 (strict 14, lenient 5).
Read: kernel fs/ext4/{orphan.c, ialloc.c (ext4_orphan_get), inode.c (ext4_can_truncate), ext4.h (NEXT_ORPHAN, orphan block tail)}, super.c (mount order);
e2fsprogs e2fsck/{super.c, unix.c, pass1.c, problem.c}, tests f_orphan, f_orphan_extents_inode, f_orphan_indirect_inode, f_orphquot, f_bigalloc_orphan_list, f_clear_orphan_file, r_orphan_file.
Version data came from `git log -S` / `git describe --contains` in the pinned clones (Windows cache; the ~/csrc copy has no .git).

## Set aside
Informational (PR_0_ORPHAN_CLEAR_INODE), latch header (PR_1_ORPHAN_LIST_REFUGEES), repair failures (PR_6_ORPHAN_FILE_TRUNC_FAILED, _CREATE_FAILED, _BITMAP_INVALID), kernel initialiser line 1385, and all 7 tests (each exercises a valid orphan list or file; none breaks a rule, so `examples` is empty on every record).
f_badorphan (corrupted orphan list, PR_1_ORPHAN_LIST_REFUGEES / PR_1_LOW_DTIME output) is in the JOURNAL rows; PR_1_LOW_DTIME and the dtime-on-linked-inode rule belong to the INODE worker.

## Class not settled
- EXT4-INV-ORPHAN-013 (orphan file inode mode): class lenient from e2fsck's fix (mode set to regular, data kept); the kernel's ext4_iget with EXT4_IGET_SPECIAL was not read for a mode check.
- EXT4-INV-ORPHAN-015 (orphan_file needs a journal): lenient from e2fsck's fix and from ext4_init_orphan_info loading without a journal check; the fix truncates the orphan file without looking at its entries.
- EXT4-INV-ORPHAN-018, -019 (blocks of an orphan inode inside the fs / marked allocated): only e2fsck was read (it abandons orphan processing, PROMPT_NONE, no repair); written strict. The kernel's behaviour on such blocks during truncate belongs to the EXTENTS/GROUPS reading and was not read here.
- EXT4-INV-ORPHAN-008: kernel tolerates (drops a partial block); strict by the table because e2fsck's fix recreates the file and discards entries.

## Other notes
- Kernel ext4_orphan_get on an orphan file entry failure only skips that entry (`continue` in ext4_orphan_cleanup) but still raises ext4_error; written strict.
- Rule 002: kernel checks only the upper bound of a link directly; the lower bound is enforced when the link is followed as an inode number.
- Rule 009 (512-block cap) is from Linux 6.18; earlier kernels have no such check. EXT4-ORPHAN-011's note about the e2fsprogs 8 MiB cap was not re-verified here.
- The `ssv`/`sif` debugfs forms in `break` were not run (Phase 1).
