# check-read layout (worker log)

558 citations in 103 cases read; 31 found=false. Sources read from the Windows cache (not WSL).

Policy: citations of 1da177e4c3f4 (Linux-2.6.12-rc2 initial import) are found=false everywhere: the commit names no feature. Initial-import e2fsprogs
commits (3839e657, 50e1e10f) are found=true only where the commit really adds the cited file.

Not read to the line (states say so): ext2fs_allocate_group_table and ext2fs_check_desc bodies, ext4_run_li_request, add_new_gdb, reserve_backup_gdb,
mke2fs.8.in num_backup_sb / resize= / mklost+found.8.in sentence on pre-allocation, super.rst field rows, ext4_convert_meta_bg resize_inode handling,
ext2fs_initialize group-count/last-group arithmetic and inode-per-group computation, mke2fs PRS inode_ratio code, mke2fs stride parsing, e2fsck read_bad_blocks_file line.

Version notes: BIGALLOC kernel commit 281b59959707 is dated 2011-09-09 (v3.2-rc1~85^2~81), not 2012-01-04; EXT4_MAX_CLUSTER_LOG_SIZE is 28 at v7.3 (30 in 9e47a4c9fc58, v4.10);
mke2fs -C refuses cluster_size <= EXT2_MIN_CLUSTER_SIZE at v1.47.4 ('<' at v1.42); 49a7360b is v1.41-WIP-0427~54 (not v1.41.0); 0684a4f3 is an xattr commit (cited wrongly twice);
v1.43.0.txt line 4 is not the 64-bit conversion note (line 39 is); ext4.5.in 'kernel 3.2' is in the table at line 753, not the bigalloc paragraph.
