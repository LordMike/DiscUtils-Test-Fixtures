# invariants FASTCOMMIT
Read: fs/ext4/fast_commit.c (ext4_fc_value_len_isvalid, ext4_fc_replay_scan, ext4_fc_replay, ext4_fc_replay_inode, ext4_fc_record_regions, ext4_fc_replay_add_range region), fs/ext4/fast_commit.h, fs/ext4/extents.c: ext4_ext_replay_update_ex, fs/jbd2/recovery.c: fc_do_one_pass and its caller, e2fsprogs e2fsck/journal.c: ext4_fc_replay_scan, tests/j_recover_fast_commit/{script,commands,expect}. since from git log -S / git describe --contains in the linux cache.
Rules beyond the list: 001 (length validation), 002 (tag numbers), 004 (stop after last valid TAIL), 005 (HEAD first and tid), 006 (HEAD features) come from ext4_fc_replay_scan itself.
Kernel vs e2fsck: e2fsck does not validate tag lengths (INV-001 is kernel-only, since v6.2); on HEAD tid mismatch e2fsck returns -EINVAL where the kernel stops quietly (INV-005 classed from the kernel).
Class not settled: INV-005 (a stale area is a defined legal state, EXT4-FASTCOMMIT-021, so strict mode has no violation to report; expected is tolerate in both modes).
Not covered here: s_num_fc_blks / area geometry versus journal size (journal superblock, JOURNAL area); replay_link/unlink/create failures reported as ECANCELED/ENOENT were not in the assigned list; fc_record_regions only fails on ENOMEM (not a format rule).
Set aside: kernel-checks fast_commit.c:2481, tests/j_recover_fast_commit (see map).
Unverified: since for INV-006 cites the v5.10 recovery commit; the EXT4_FC_SUPPORTED_FEATURES symbol first appears in aa75f4d3daae (same release).
