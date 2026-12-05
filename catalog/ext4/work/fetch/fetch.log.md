# fetch-sources log

Script: `tools/corpus/ext4/fetch-sources.sh` (POSIX sh; reads `catalog/ext4/sources.json`; python3 for JSON). Run from Git Bash.
Cache: `C:\Users\MichaelBisbjerg\.cache\corpus-src` (`$HOME/.cache/corpus-src`).

| source | path | commit | size |
|---|---|---|---|
| Linux v7.3 (+ doc source, shared checkout) | `linux/v7.3` | c03c1a14507dfaf8b856c2608f9ac216021fc222 | 3.6G (.git is most of it) |
| e2fsprogs v1.47.4 | `e2fsprogs/v1.47.4` | 7ee1d505ef3b37831215f490411f346fe57e9053 | 87M |

- Linux checkout is sparse (no-cone): the sources.json paths plus `fs/`, `include/`, `Documentation/filesystems/` (96080 tracked files checked out).
- Both commits verified equal to sources.json; second run skipped both ("already at ...").
- `core.autocrlf=false` set in both clones.
- kernel.org printed "filtering not recognized by server, ignoring" for `--filter=blob:none`, so both clones are full (not partial)
  clones: all history, all release tags, all blobs. Nothing is fetched on demand; `git log`/`git diff v6.1 v6.2 -- fs/ext4` work offline.
- Checks: `fs/ext4/ext4.h` and `lib/ext2fs/ext2_fs.h` exist; `git describe --tags` gives `v7.3`;
  `git log --oneline v7.2..v7.3 -- fs/ext4 | wc -l` gives 74.
- Anchor extractor re-run against the cache (`extract.py --linux ... --e2fsprogs ... --out <tmp>`): `diff -r` against
  `catalog/ext4/anchors/` is empty, all TSVs byte-identical.
- Unresolved: none. Note the cache holds a full Linux history, so the later sparse-checkout paths only limit the working tree.
