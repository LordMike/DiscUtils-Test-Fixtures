# check-r3 compare (second reader vs cases.jsonl)

Reader output: work/check-r3/r3.jsonl (64 citations, 1 found false). Fix ops: work/fix/R3CHECK.patch.jsonl (5 ops, not applied).

| case | verdict | note |
|---|---|---|
| EXT4-CASEFOLD-032 | minor | linear fallback runs on a not-found result or ERR_BAD_DX_DIR, not on any failed dx lookup (logical_effect wording) |
| EXT4-CRYPT-042 | agree | |
| EXT4-EAINODE-021 | agree | |
| EXT4-INLINE-039 | agree | reader notes b383a73f2b83's message lists three exclusive flags, not INLINE_DATA; the case does not claim otherwise |
| EXT4-INODE-040 | disagree (citation) | source[8] 040cb3786d9b adds i_projid to ext4_inode_info only (v4.5-rc1~22^2~3); struct ext4_inode gets it in 8b4953e13f4c (v4.4-rc1~83^2~14). since v4.4 stands. Also source[2],[6] omit the extra_isize feature condition |
| EXT4-JOURNAL-059 | agree | |
| EXT4-NAMES-019 | agree | |
| EXT4-STATE-029 | minor | e2fsck clearing is not conditional on the check result, only on a non-read-only run |
| EXT4-STATE-030 | agree | |
| EXT4-XATTR-035 | minor | e2fsprogs citation names ext2fs_xattrs_read; the range is read_xattrs_from_buffer |
