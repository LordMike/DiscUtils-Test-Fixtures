# Unit: loose ends after the wave-2 merge

Include `_common.md`. Read `.claude/skills/_shared/conventions.md` sections 3 and 5 and `.claude/skills/corpus-discover/SKILL.md`
(step 1 pins, Done means).

1. **CSUM ledger rows.** Three rows in `catalog/ext4/ledger-candidates.jsonl` are still `unverified` (tune2fs uninit_bg on a
   mounted filesystem; metadata_csum in Linux 3.5; metadata_csum_seed in Linux 4.4). Verify each with a version-naming citation
   (`git log -S` + `git describe --contains` in the cache, or RelNotes) or drop its version text with a reason (status `dropped`,
   `drop_reason`). Write them as `work/fix/CSUM.ledger.jsonl` (`{"match", "row"}` format), not into the ledger directly.
2. **`fs/readdir.c`.** Earlier readers cited it but it is not in `catalog/ext4/sources.json` `paths` nor in the source cache's
   sparse checkout. Add it to `paths`, widen the sparse checkout of the linux v7.3 cache (both the Windows cache and the WSL copy
   at `~/csrc`), and run `python tools/corpus/ext4/coverage.py`: it must exit 0. If the new file has uncited content, list it in
   your log; do not set it aside without a reason.
3. **Single-valued links.** `supersedes` / `superseded_by` hold one ID. JOURNAL-034 supersedes JOURNAL-033 and JOURNAL-053 has
   `superseded_by` JOURNAL-034 without the reverse; SUPER-021 is superseded by SUPER-019 only, SUPER-020 not linked. Read
   conventions section 3: if lists are allowed, write the patch to make them lists; if not, record the missing link in each
   case's `notes` naming the other case. Output as `work/fix/LINKS.patch.jsonl` (area patch format).

Do not write cases.jsonl or ledger-candidates.jsonl: the merge script applies your files. Log in `work/fix/LOOSE.log.md`.
Return a short summary.
