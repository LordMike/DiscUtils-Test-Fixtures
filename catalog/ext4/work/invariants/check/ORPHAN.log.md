# inv-check ORPHAN log

19 packets, 19 lines (`ORPHAN.jsonl`). Sources: linux v7.3 fs/ext4 orphan.c, ialloc.c (ext4_orphan_get), super.c (ext4_handle_error, fill_super order), mballoc.c, inode.c; e2fsprogs v1.47.4 e2fsck super.c, pass1.c, unix.c, problem.c.

Where the checks run:
- ORPHAN-001..007: at mount in `ext4_orphan_cleanup`, which also runs on a read-only mount (it drops SB_RDONLY temporarily). It is skipped when the block device is read-only, when the fs already has the error state, or with unknown ro-compat features. An error here stops the list, mount continues. `ext4_error` follows the `errors=` policy: continue (default s_errors), remount-ro or panic; recorded `warn-continue`. If the user prefers `remount-ro` (strict per the table), 001-005 and 007 become strict.
- ORPHAN-008..012: `ext4_init_orphan_info` runs on every mount (before cleanup); failures refuse the mount (009..012).
- ORPHAN-018/019: free path during cleanup/truncate; recorded path `write`.

Open points:
- 008, 011, 012, 013, 014, 015: e2fsck's recreate/zero fix loses only orphan-list entries or an unused reserved inode; recorded `fix-no-data-loss`. The packet says "discarding the entries"; if that counts as data loss, 008 and 013-015 turn strict.
- 006: no loop detection in either code path; kernel_action `not-at-cited-site`; class strict by the table's loop rule.
- 004: not traced whether `e2fsck_read_inode_full` fails on an inode checksum error in `release_orphan_inode`; recorded `none`.
- 007: e2fsck has no range test on orphan-file entries (an entry above `s_inodes_count` hits `fatal_error`); recorded `none`.
- 003, 005: no e2fsck site found (read `release_orphan_inode`, `release_inode_blocks`).
- 013: kernel `none-on-read` assumes `ext4_iget` accepts any known file type; not traced further.
- 018: for extent files `ext4_iget` validates the root extents first (different rule).
