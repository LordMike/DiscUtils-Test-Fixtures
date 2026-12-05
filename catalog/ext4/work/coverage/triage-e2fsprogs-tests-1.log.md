# triage e2fsprogs tests, first third (SLUG e2fsprogs-tests-1)

Slice: the first 123 of 367 bucket-triage rows under tests/ in C-locale path order (ceil(367/3)). Rows run from tests/Makefile.in to tests/f_inlinedata_dirblocks.

Decisions: skip 9, read 114. Skips are harness, glue or in-memory structures (Makefile.in, README, defaults, d_dumpe2fs_group_only, e_brel_bma, e_icount_normal, e_icount_opt, e_irel_ima, f_detect_junk), each with a specific reason. Every f_ and d_ test with a crafted image or a script that builds on-disk state is read. Image-bearing tests were judged from image.gz; tests with image.bz2 or debugfs-built state were judged from their name and script head only.

Unresolved: tests/e_icount_normal and tests/e_icount_opt have no script file, so their skip rests on the name alone. tests/f_ea_unsigned_hash has no name file, so its reason was written by hand.
