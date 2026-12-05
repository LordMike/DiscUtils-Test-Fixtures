# Unit: fetch the pinned sources into the cache

Include `_common.md`.

Goal: every later worker reads pinned source from a durable cache, not from a session's temporary folder.

1. Write `tools/corpus/ext4/fetch-sources.sh` (POSIX sh, runs in Git Bash and in WSL). It reads `catalog/ext4/sources.json`, and for
   each source clones the repo at the pinned tag into `${CORPUS_SRC:-$HOME/.cache/corpus-src}/<name-lowercased>/<tag>` (names:
   `linux`, `e2fsprogs`; the doc source shares the linux checkout), checks out the tag, verifies the resolved commit equals the
   `commit` in sources.json (fail otherwise), and is idempotent (skips a source already present at the right commit). Use
   `core.autocrlf=false`. Parse JSON with python3 (available in both shells).
2. Linux: a full checkout of v7.3 is fine but large; a sparse checkout of the paths listed in sources.json plus `fs/`, `include/`,
   `Documentation/filesystems/` is enough. History is needed later by the version survey, which diffs fs/ext4 and fs/jbd2 between
   kernel releases: make the clone a blobless or treeless partial clone with full history and all release tags (`--filter=blob:none`
   or `tree:0`), so `git log`/`git diff v6.1 v6.2 -- fs/ext4` work on demand. Same for e2fsprogs (small; a full clone is fine).
3. Run it from Git Bash so the cache lands in `C:\Users\MichaelBisbjerg\.cache\corpus-src`. Check: `fs/ext4/ext4.h` and
   `lib/ext2fs/ext2_fs.h` exist; `git -C <linux> describe --tags` gives v7.3; `git -C <linux> log --oneline v7.2..v7.3 -- fs/ext4 | wc -l`
   works.
4. Re-run the anchor extractor against the cache and confirm the TSVs are byte-identical to the committed ones:
   `python tools/corpus/ext4/anchors/extract.py --linux <cache>/linux/v7.3 --e2fsprogs <cache>/e2fsprogs/v1.47.4 --out <tmp>` then
   diff with `catalog/ext4/anchors/`. Report any difference.

Output: the script, and `catalog/ext4/work/fetch/fetch.log.md` (what was fetched, sizes, commits, the diff result).
