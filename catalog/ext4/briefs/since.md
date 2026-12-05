# Unit: find `since` for every case, by script

Include `_common.md`. Conventions section 3 (`since`), skill `corpus-discover`.

Write `tools/corpus/ext4/find_since.py`:

1. For each case in `catalog/ext4/cases.jsonl`, take the defining symbol(s) from its `source` refs (macro, struct field, function,
   mkfs/tune2fs option string, doc heading). Choose the symbol that defines the on-disk form, not a helper. Record which you chose.
2. Kernel symbols: `git -C <linux> log -S'<SYMBOL>' --reverse --format=%H -- fs include Documentation` for the first commit, then
   `git describe --contains <commit>` for the first release tag (strip `~N`/`^N`). ext4 was copied from ext3 in 2.6.19 with renamed
   prefixes: when the first hit is that copy, also search the ext3/ext2 spelling (`EXT3_`, `EXT2_`, `ext3_`) and report the earliest.
   Kernel git history starts at v2.6.12; a form present in the first commit gets `"<= v2.6.12"`.
3. e2fsprogs-only symbols and options: the same against the e2fsprogs checkout (tags `v1.xx`).
4. Output `catalog/ext4/work/since/since.jsonl`: `{"id", "symbol", "repo", "commit", "release", "citation": {"kind": "kernel-history"
   | "e2fsprogs-history", "ref": "<commit> <subject>", "at": "<release>"}, "method": "log-S"}`. Cases where the symbol is ambiguous,
   too common (thousands of hits), or not found go to `catalog/ext4/work/since/unresolved.jsonl` with the reason.
5. Parallelise the git calls (many symbols are slow); cache results per symbol.

Do not edit cases.jsonl. Done: every case is in exactly one of the two files; the log `catalog/ext4/work/since/since.log.md` gives
counts and runtime.
