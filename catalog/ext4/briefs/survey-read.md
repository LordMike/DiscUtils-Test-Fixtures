# Unit: read checkpoint release `<RELEASE>` (`<REPO>`) for its change points (corpus-version-survey step 4)

Include `_common.md`. Read `.claude/skills/corpus-version-survey/SKILL.md` (steps 2, 4) and `.claude/skills/_shared/conventions.md`
section 3. The cut-off is v2.6.28 (e2fsprogs v1.41.3): nothing older is in scope.

Your change points: the entries of `catalog/ext4/checkpoints.json` for release `<RELEASE>` list indexes into
`catalog/ext4/work/version/change-points.jsonl` (0-based line numbers; confirm by reading `work/version/change-points.log.md`).

Source at the tag: the cache is a git repository with history (`C:\Users\MichaelBisbjerg\.cache\corpus-src\<repo>\<pin>`, WSL copy
`~/csrc`). Read files at your tag with `git show <RELEASE>:<path>` or a scratch `git worktree add` in your scratchpad folder (remove
it when done); never check out a different revision in the cache itself. Find code by symbol, not by today's file names.

For each change point:
1. Read what the form looked like at `<RELEASE>`. If the past-form case already exists (`superseded_by` set), confirm its wording,
   `written_by` range and citation against the tag and write fixes. If none exists, write the past-form case: status `hypothesis`,
   `since` (earliest release writing it, `<= v2.6.28` at or before the cut-off), `written_by` {from, to}, `superseded_by` the current
   case (and a `set supersedes` op on the current case), a citation into this tag (`{"kind": "kernel"|"e2fsprogs", "ref":
   "<path>:<line>", "at": "<RELEASE>"}`).
2. If the change does not alter bytes on disk at all, say so with the citation; no case.
3. Run the anchor extractors in `tools/corpus/ext4/anchors/` against the tag (a scratch worktree) and diff with today's
   `catalog/ext4/anchors/*.tsv` by script. A flag, field or constant that differs, is in scope (on-disk), and is not yet a case
   becomes a past-form case (or a note that it was never written). List the diff counts in your log.

Do not write cases.jsonl. Output in `catalog/ext4/work/version/`: `<RELEASE>.patch.jsonl` (area patch format: `new` records
`NEW-V<RELEASE>-NNN`, `set`/`append` on existing cases, each op with `why`), `<RELEASE>.anchors-diff.tsv`, `<RELEASE>.log.md`
(per change point: what the release wrote, outcome). Self-check: apply your patch to a scratch copy, lint your IDs (no hedges,
unknowns, forecasts). Return a short summary: change points read, past forms added or fixed, anchor diff counts, anything unsettled.
