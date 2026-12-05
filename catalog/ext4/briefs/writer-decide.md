# Unit: writer decisions for cases with no automatic writer

Include `_common.md`. Read conventions section 3, `work/fix/merge5.log.md`, `work/fix/writer-audit.tsv`.
Orchestrator rule (already applied to FEATURES-015/-016, SUPER-082/-083 and the 0x800 ECOMPR flag): manual debugfs field pokes
(`set_super_value`, `set_inode_field`, `debugfs feature ...`) do not count as a writer; an automatic writer does (kernel code path,
including behind a mount option; mke2fs, tune2fs, e2fsck, resize2fs, e2fsck -D, fuse2fs, mke2fs -d) at any release from the cut-off
on (kernel v2.6.28 / e2fsprogs v1.41.3), or before the cut-off if it continued after it.

For each case with `automatic_writer_found` = no or unclear (69 rows), plus EXT4-FEATURES-007 (lazy_bg; check whether mke2fs
`-O lazy_bg` existed and in which releases) and EXT4-JOURNAL-046 (null `since`: set it from the source):
1. Read the case's citations and the source (cache: linux v7.3, e2fsprogs v1.47.4, git history for other tags) and find the
   first automatic writer at or after the cut-off. If found: set `written_by` (and `since` if it is wrong), cite it.
2. If none exists:
   - a state that is only reachable by damage or hand editing but that a reader handles (accepts, ignores or refuses): retire with
     reason "no automatic writer: see invariants" and write a lead `{"rule","source","case"}` to
     `work/fix/WRITER.invariant-leads.jsonl` unless an existing invariant in `catalog/ext4/invariants.jsonl` already covers it (name it
     in the log);
   - a field or flag defined but never written: retire with reason "defined, never written by kernel or e2fsprogs (manual debugfs
     pokes do not count)" and list its anchor items.
   Fix links of neighbours (`supersedes`, `interacts_with`, `requires`/`excludes`, notes naming the ID).
3. Also: `lint-catalog.py` did not flag JOURNAL-046's null `since`; fix the lint (`tools/corpus/common/lint-catalog.py`) so a null
   or missing `since` on a non-retired case is a problem.

Output: `work/fix/WRITER.patch.jsonl` (each op with `why`), `WRITER.log.md` (per case: writer found / retired-invariant /
retired-never-written, evidence), the leads file. Self-check on a scratch copy: lint 0, check_refs OK. No commit.
Return a short summary: counts per outcome, the retired IDs, anchor items to set not-relevant, leads written.
