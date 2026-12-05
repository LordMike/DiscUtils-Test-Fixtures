# tool-options anchor list

Script: tools/corpus/ext4/anchors/tool-options.py (libclang AST; run in WSL venv). Source: e2fsprogs v1.47.4.

## Self-check output (exit 0)
```
mke2fs: getopt letters=34 ; token comparisons AST=27 regex-over-file=27
mke2fs: options in code not in man page: ['K', 'R', 'r', 's']
mke2fs: options in man page not in code: []
mke2fs: tokens in code not in man page: [('E', 'android_sparse'), ('E', 'desc-size'), ('E', 'desc_size'), ('E', 'stripe-width')]
mke2fs: tokens in man page not in code: []
tune2fs: getopt letters=23 ; token comparisons AST=21 regex-over-file=21
tune2fs: options in code not in man page: ['s']
tune2fs: options in man page not in code: []
tune2fs: tokens in code not in man page: [('E', 'clear-mmp'), ('E', 'hash-alg'), ('E', 'stripe-width'), ('Q', '^grp'), ('Q', '^prj'), ('Q', '^usr'), ('Q', 'grp'), ('Q', 'prj'), ('Q', 'usr')]
tune2fs: tokens in man page not in code: []
wrote 105 rows to /mnt/n/Personal/DiscUtils-Test-Fixtures/catalog/ext4/anchors/tool-options.tsv
```

Self-checks: (1) AST token-comparison count equals regex count over the file (27 mke2fs, 21 tune2fs); (2) man-page cross-check above (reported, not failing).

## Diff vs old TSV
105 old rows, 105 new rows; 0 added, 0 removed, 6 renamed: tune2fs usr/^usr/grp/^grp/prj/^prj were -E tokens in the old list; they are -Q quota tokens (option_handle_function, called from parse_quota_opts for -Q at tune2fs.c). New kind column value: quota. anchor-map.tsv needs the six keys renamed.

## Unresolved
- Man-page gaps (code only): mke2fs -K -R -r -s; tune2fs -s; -E android_sparse, desc-size, desc_size, stripe-width (mke2fs); clear-mmp, hash-alg, stripe-width (tune2fs); -Q tokens usr/grp/prj not listed as tokens (man documents usrquota/prjquota under -O).
- Old man-vs-code differences: none (every man page option and token exists in code).
- Man parsing is a heuristic over troff .TP entries.
