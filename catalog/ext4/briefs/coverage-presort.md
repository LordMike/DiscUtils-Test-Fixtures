# Unit: coverage list fixes and pre-sort (corpus-discover step 6a, items 1-2)

Include `_common.md`. Read `.claude/skills/corpus-discover/SKILL.md` step 6a and conventions section 5 first.
Inputs: `tools/corpus/ext4/coverage.py`, `catalog/ext4/work/coverage/{cited,uncited}.tsv`, `coverage.log.md`.

1. **Reconcile the counts.** The last run reported 2,004 files in scope but only 155 cited + 846 uncited rows. Make the script
   account for every file: each file under `paths` is exactly one of cited / uncited / inside a test-directory unit (and the unit is
   cited or uncited). Print the reconciliation; exit non-zero if any file is unaccounted for.
2. **Fix the citation issues** it reported, without editing cases.jsonl: write `catalog/ext4/work/coverage/citation-fixes.jsonl`
   (`{"id", "old_ref", "new_ref"}`) for directory citations (e.g. `fs/jbd2` -> the specific file the claim rests on; open the case
   and the source to pick it), citations with trailing text (split the path), and citations of files not in the cache (find the
   right file or report it). Add cited files outside `paths` (e.g. e2fsprogs `lib/support/quotaio*.c`, `include/linux/uidgid.h`) to
   the `paths` of `catalog/ext4/sources.json`, and make sure the cache has them (rerun `tools/corpus/ext4/fetch-sources.sh` if the
   sparse checkout needs widening). Make coverage.py apply citation-fixes.jsonl when deciding what is cited.
3. **Pre-sort by script.** For each uncited file, count uses of anchor symbols (every `item` in `catalog/ext4/anchors/*.tsv` that is
   a C identifier, plus struct names and field names from struct-fields.tsv) and of block I/O calls (`sb_bread`, `ext4_bread`,
   `__bread`, `bh_submit_read`, `submit_bio`, `io_channel_read_blk*`, `io_channel_write_blk*`, `ext2fs_read_*`, `ext2fs_write_*`,
   and similar; list the set you use in the log). Write `catalog/ext4/work/coverage/presort.tsv`: `repo\tpath\tlines\tanchor_hits\
   tio_hits\tbucket` with bucket `read` (any hit) or `triage` (none), and `catalog/ext4/work/coverage/triage-dirs.tsv` listing each
   directory with triage files, its file count and lines.

Note: in WSL, `$CORPUS_SRC` is not set; pass `/mnt/c/Users/MichaelBisbjerg/.cache/corpus-src` explicitly, or run from Git Bash.
Exit codes through `wsl.exe` may not propagate: check them inside the WSL shell.

Done: reconciliation, fix and bucket counts in `catalog/ext4/work/coverage/presort.log.md`.
