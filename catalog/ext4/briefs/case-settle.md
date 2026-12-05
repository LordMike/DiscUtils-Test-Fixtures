# Unit: settle the source-check findings for case group `<GROUP>` (corpus-discover step 6)

Include `_common.md`. Read `.claude/skills/corpus-discover/SKILL.md` step 6 and `.claude/skills/_shared/conventions.md` sections 3 and 5.

Your check areas: `<AREAS>`. For each, inputs are `work/check/<area>.jsonl` (one line per citation: what the source at that ref
actually states, `found`, `version_named`), `work/check/packets/<area>.jsonl` (which case IDs and citations), any
`work/check/<area>.log.md`, and the lines in `work/dispatch-queue.md` and `work/wave2-notes.md` naming your case IDs.
Source cache: linux v7.3, e2fsprogs v1.47.4 (git repos with history; `git show <tag>:<path>`; WSL copy `~/csrc`).

For every case in your areas, compare the case record in `catalog/ext4/cases.jsonl` (read only) with its check lines:
1. **found false**: replace the citation with the correct ref named in the check line or found by you (`git log -S`,
   `git describe --contains`), or drop it if the claim stands on its other citations. Never leave a citation that does not show its claim.
2. **states contradicts the case** (wrong function, wrong threshold, behaviour differs, doc vs code conflict): fix the wording from the
   source. A doc/code conflict is written into `notes` naming both, the code is what the case follows.
3. **version_named contradicts `since`** or a version claim: apply the rule "earliest release, kernel or tool, that writes the form
   on disk" and cite it; a newer or older form that has no case: write the past-form case (`NEW-SETTLE-<GROUP>-NNN`, `since`,
   `written_by`, `superseded_by`; the current case `supersedes` it). Kernel-vs-e2fsprogs differences in what is written go in `notes`
   and in your log under "version-dependent".
4. **Settle items** from dispatch-queue.md for your IDs (split candidates, stale references to retired cases, etc.): settle each.
   Items marked "for the user" or listed as user review: do NOT decide; restate them in your log under "for the user" with the
   evidence.

Do not write cases.jsonl. Output in `catalog/ext4/work/settle/`: `<GROUP>.patch.jsonl` (area patch format of `briefs/wave2-area.md`,
each op with `why`), `<GROUP>.log.md` (per case: agree / fixed / new past form / for the user, plus a "version-dependent" section).
Self-check: apply to a scratch copy, run `python tools/corpus/common/lint-catalog.py <copy>` filtered to your IDs: 0 problems.
Return a short summary: ops by kind, cases fixed, past forms added, version-dependent items, items for the user.
