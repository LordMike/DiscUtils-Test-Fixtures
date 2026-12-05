# xattr-namespaces anchor list: log

Script: tools/corpus/ext4/anchors/xattr-namespaces.py (run in WSL with ~/.venvs/corpus; libclang + gcc). Self-check output of the run:

```
PASS index fs/ext4/xattr.h: clang macros 10 == #define lines 10
  note: gcc -dM -E fs/ext4/xattr.h exited 1: ['In file included from /mnt/c/Users/MichaelBisbjerg/.cache/corpus-src/linux/v7.3/include/linux/slab.h:15,']
PASS index fs/ext4/xattr.h: clang 10 == gcc -dM -E 10
PASS index fs/ext4/xattr.h: values agree between clang and gcc (10/10)
PASS handler map ext4_xattr_handler_map: AST designated initialisers 6 == lexical [INDEX]=&name scan 6
PASS handler map: AST (line,index,handler) triples == token scan triples
PASS handler map index EXT4_XATTR_INDEX_USER is a macro of xattr.h
PASS handler map index EXT4_XATTR_INDEX_POSIX_ACL_ACCESS is a macro of xattr.h
PASS handler map index EXT4_XATTR_INDEX_POSIX_ACL_DEFAULT is a macro of xattr.h
PASS handler map index EXT4_XATTR_INDEX_TRUSTED is a macro of xattr.h
PASS handler map index EXT4_XATTR_INDEX_SECURITY is a macro of xattr.h
PASS handler map index EXT4_XATTR_INDEX_HURD is a macro of xattr.h
PASS names fs/ext4/ext4.h: clang macros 0 == #define lines 0
  note: gcc -dM -E fs/ext4/ext4.h exited 1: ['In file included from /mnt/c/Users/MichaelBisbjerg/.cache/corpus-src/linux/v7.3/include/linux/types.h:5,']
PASS names fs/ext4/ext4.h: clang 0 == gcc -dM -E 0
PASS names fs/ext4/ext4.h: values agree between clang and gcc (0/0)
PASS names fs/ext4/xattr.h: clang macros 1 == #define lines 1
  note: gcc -dM -E fs/ext4/xattr.h exited 1: ['In file included from /mnt/c/Users/MichaelBisbjerg/.cache/corpus-src/linux/v7.3/include/linux/slab.h:15,']
PASS names fs/ext4/xattr.h: clang 1 == gcc -dM -E 1
PASS names fs/ext4/xattr.h: values agree between clang and gcc (1/1)
PASS names fs/ext4/inline.c: clang macros 0 == #define lines 0
  note: gcc -dM -E fs/ext4/inline.c exited 1: ['In file included from /mnt/c/Users/MichaelBisbjerg/.cache/corpus-src/linux/v7.3/include/linux/types.h:5,']
PASS names fs/ext4/inline.c: clang 0 == gcc -dM -E 0
PASS names fs/ext4/inline.c: values agree between clang and gcc (0/0)
PASS names fs/ext4/crypto.c: clang macros 0 == #define lines 0
  note: gcc -dM -E fs/ext4/crypto.c exited 1: ['In file included from /mnt/c/Users/MichaelBisbjerg/.cache/corpus-src/linux/v7.3/include/linux/fs_dirent.h:5,']
PASS names fs/ext4/crypto.c: clang 0 == gcc -dM -E 0
PASS names fs/ext4/crypto.c: values agree between clang and gcc (0/0)
wrote catalog/ext4/anchors/xattr-namespaces.tsv: 17 rows (index 10, handler 6, names 1)
```

Diff old vs new: 0 added, 0 removed, 0 renamed (17 rows each; value/comment/source columns also identical unless listed in the diff output).

Notes: gcc -dM -E cannot resolve the kernel include tree without generated headers, so the script falls back to preprocessing a copy with #include lines removed; the macro names and values compared are unaffected. Handler entries are the ACL and security ones guarded by CONFIG_EXT4_FS_POSIX_ACL / CONFIG_EXT4_FS_SECURITY; the script defines both so all six are seen. inline.c, crypto.c and ext4.h contain no matching name macros (same as the old list). Unresolved: none.
