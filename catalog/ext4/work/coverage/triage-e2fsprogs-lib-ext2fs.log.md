# Triage: e2fsprogs lib/ext2fs (triage bucket, 68 files)

Source: e2fsprogs v1.47.4, read from the source cache by name and skim only (no cases written).

Result: 49 skip, 19 read.

Judgement calls, made conservatively:
- Checksum and hashing code (crc16, crc32c, gen_crc32ctable, sha256, sha512, digest_encode) set to read: they produce on-disk checksums or key identifiers, so the algorithm details could matter.
- native.c, ext2_types.h.in, ext2fsP.h, dupfs.c, lookup.c, inline.c, e2image.h, and utf8data.h / utf8n.h set to read: they touch byte order, types, handle state, directory lookup, inline data, the e2image format, or casefold tables.
- gen_bitmap.c, dblist.c, and the blkmap/brel/irel in-memory maps set to skip: the on-disk reads and writes sit in files that are already in the read bucket (read_bitmaps, write_bitmaps, dblist_dir).
- Platform I/O managers (dosio, nt_io, windows_io), qcow2, sparse_io, inode_io, progress, version, and test programs (tst_*) set to skip.

Unresolved: none for the triage decision. Whether the read-bucket files confirm any of the skipped I/O managers have no format logic is for the reading workers.
