# Coverage triage: e2fsprogs lib/ext2fs/tdb (+ tdb/patches)

- Inputs: 8 presort rows (1 directly in tdb/, 7 in tdb/patches/). Zero anchor hits and zero block I/O hits on all.
- Read the files directly: build-tdb (shell script) and every quilt patch in the tdb/patches/ series.
- The directory vendors Samba's TDB key-value database (standalone build). Its patches rename symbols, adjust includes and
  statics, and change a copyright header. None of it describes or produces ext4 structures.
- Decisions: 8 skip, 0 read. Unresolved: none.
