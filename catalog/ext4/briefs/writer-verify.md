# Unit: independent check of the writer retirements, and the anchor remap

Include `_common.md`. Read conventions section 3 and `.claude/skills/corpus-discover/SKILL.md` step 5. Do not read
`work/fix/WRITER.log.md` until step 1 is done for every ID (form your own view first). No commit; do not write cases.jsonl.

Rule: a case stays if some automatic writer produces its form at or after the cut-off (kernel v2.6.28 / e2fsprogs v1.41.3):
a kernel code path (also behind a mount option or ioctl), mke2fs, tune2fs, e2fsck, resize2fs, fuse2fs, mke2fs -d. Manual debugfs
field pokes (`set_super_value`, `set_inode_field`, `debugfs feature`) do not count. Source cache: linux v7.3, e2fsprogs v1.47.4,
git history for other tags (`git log -S`, `git describe --contains`).

1. For each ID in `work/fix/WRITER.patch.jsonl` with op `retire` (42), read the case record in `catalog/ext4/cases.jsonl` and search
   the source yourself for an automatic writer of exactly that form. Record `agree` (no writer) or `disagree` (writer found: cite it).
2. Then read `WRITER.log.md` and, for each disagreement, state which reading the source supports.
3. Find the 3 audit rows of `work/fix/writer-audit.tsv` (automatic_writer_found no/unclear) that WRITER did not decide (no retire,
   no written_by op), and decide them by the same rule.
4. **Anchor remap.** For each of the 70 anchor items WRITER listed (they appear in `anchor-map.tsv` rows whose cases would all be
   retired), decide: (a) map to a live case whose structure contains the item (a field every filesystem carries, such as
   `bg_used_dirs_count_lo`, `eh_max`, `s_minor_rev_level`, belongs to the basic case of its structure: find it by searching cases for
   the struct), or (b) `not-relevant` with a specific reason (never written; compile-time limit; in-memory mask). Write
   `work/fix/WRITER-map.tsv` (`item\taction\tcases_or_reason`).

Output: `work/fix/WRITER-verify.md` (per ID: your verdict, evidence, and final recommendation), `work/fix/WRITER-verify.patch.jsonl`
with ops that undo a wrong retirement (`set status` back and `set written_by`, each with `why`) or settle the 3 undecided cases, and
`WRITER-map.tsv`. Return a short summary: agree/disagree counts, IDs to un-retire, anchor items mapped vs not-relevant.
