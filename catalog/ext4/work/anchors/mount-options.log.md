# mount-options anchors redo

Script: tools/corpus/ext4/anchors/mount-options.py (libclang in ~/.venvs/corpus, WSL; gcc -E for the independent expansion).

## Self-check output
```
param table: 84 fsparam entries (libclang macro instances), 84 `.name =` in gcc -E output, 84 raw fsparam_ calls; conditionals enabled: CONFIG_EXT4_DEBUG
mntopt_list: 12 entries (libclang tokens), 12 by raw-text count
self-check passed; wrote 96 rows
```

- Table entries come from libclang macro-instantiation cursors (fsparam_* macros defined in the real include/linux/fs_parser.h text) with their argument tokens from the real lexer. Independent counts: `.name =` designators in `gcc -E` output of the same text, and raw `fsparam_x (` calls with comments removed. All three equal 84 and the option-name sequences match.
- Conditional inside the table: CONFIG_EXT4_DEBUG (enabled so every entry is listed, matching the old list).
- mntopt_list (e2fsprogs lib/e2p/mntopts.c): 12 entries, libclang tokens vs raw-text count equal.
- Item keys repeat for 5 options declared twice in the source (barrier, dax, auto_da_alloc, init_itable, test_dummy_encryption); both rows kept as in the old list. Anchor-map consumers should know item is not unique for these.

## Diff vs old TSV
added 0, removed 0, renamed 0 (file byte-identical, 96 rows).
