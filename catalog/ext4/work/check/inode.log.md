# check-read inode: log
402 citations (288 distinct refs) read in v7.3 / v1.47.4 caches and by `git show`; commits resolved with `git describe --contains`.
found=false (11): IFLAGS-019 pf.c (no snapshot flags), IFLAGS-013 doc table (no 0x2000000 row), INODE-005 e2fsprogs 0.5c commit (no s_inode_size yet), INODE-015 832381536ee2 (e2label move, not -I), INODE-026 d5b8f31007a9 (bitmap init, not i_blocks), INODE-031 3103084afcf2 (doc escaping), INODE-033 ext4_free_inode (no i_dtime there), INODE-034 blockgroup.rst (bg_itable_unused is in group_descr.rst), INODE-036 493024ea1d74 (blocks count, not inodes), INODE-028/029 ef7f38359ea8 (timestamps commit, no i_version).
Citation 1da177e4c3f4 was checked per case against fs/ext3 and include/linux/ext3_fs.h at that commit.
Limits: RelNotes and man-page citations were read at the cited lines only; ext4_free_inode was checked by grep for i_dtime, not read in full.
