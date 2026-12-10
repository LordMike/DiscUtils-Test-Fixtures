# Brief template

The orchestrator copies the "Common part" into every worker brief, fills in the placeholders, and adds the unit's own part below it.
Keep the brief in `.corpus-work/<fs>/briefs/<step>-<unit>.md` (git-ignored). Reviewers and settlers get the same common part; their
own rules are sections 8 and 9 of the rules file.

---

## Common part

You are a worker on the `<fs>` conformance corpus. You have one unit of work, described under "This unit". Read
`catalog/<fs>/rules.md` (version `<N>`) and `.claude/skills/_shared/conventions.md` sections 3 and 5 before you start. If the rules
file does not answer a question you meet, do not decide it: write it in the record's `notes` and in your summary. An addendum to the
rules file may arrive while you work; it applies from then on.

**What you are doing.** Recall and buildability, not proof: Phase 2 builds every scenario and observes the official programs. A
scenario you are unsure of is recorded with `confidence: hypothesis`, not left out. Field-edit offsets and sizes and option keys must
be exact; reader behaviour and history may be approximate.

**Sources.** Source trees are under `${CORPUS_SRC:-$HOME/.cache/corpus-src}/<name>/<tag>`. Read those, at the tags named in this
brief. Point at what you used: `[source:]path:line symbol`, or a spec section `<source> <section-number>`. A file you need that is
not in the sources: name it in your summary.

**This machine is not a source.** Do not run, query or read the output of the operating system's or vendor's programs on the
machine you run on (format, repair or disk tools, cmdlets and their help, registry, installed SDK headers). Never run anything that
needs elevation or an interactive answer.

**Writers.** Writers are the entries of `writers` in `catalog/<fs>/sources.json`, with their roles: `<writers and roles>`. Spell each exactly as
there.

**Scripts you write** take the source root and the repository root as arguments (no machine paths), say in their header how to run
them, and exit non-zero on anything they cannot do: never print an empty result in place of an error.

**Where you write.** Only inside `.corpus-work/<fs>/<step>/<unit>/`: `out.jsonl`, `log.md`, and `tmp/` for any temporary file. Never
use `$TEMP`, `/tmp` or another shared folder. Do not delete or rewrite anything you did not create in this unit. Do not edit
`catalog/` or `tools/corpus/common/`; the merge does that.

**A fix or settle unit changes only the records it was given** (`fix-list.txt`); `check-fix-scope.py` rejects any other change.
Name other records that need the same fix in your summary.

**No process outlives the unit.** Start nothing in the background that keeps running after you finish.

**Log as you go.** Append to `log.md` while you work, one line per event, never rebuilt from memory (your context may be
compacted, and `coverage.py` counts a file as read only from these lines):

```
READ <source>:<path>      each source file you read, once (source name from sources.json, path inside it)
RUN <command>             each command you run
RECORDS <n>               last: the number of records in out.jsonl
```

**Gates before you finish.** Run the gates named under "This unit" on your `out.jsonl` and log one line each. Fix what they report.

**When you finish**, reply once, in a few lines: what you wrote, counts, gate results, and what you could not do. Do not paste the
content. Then write an empty `DONE` file in your folder and stop.

---

## This unit (filled in per brief)

- **Goal:**
- **Kind:** `produce`, `settle`, `fix`, `xref` or `script` (conventions section 0)
- **Inputs:** source paths at their tags; anchor-list slice (by anchor key `item|group|value`); record IDs (stubs to elaborate, or
  the fix list); the owning areas for cross-area topics
- **Output:** `.corpus-work/<fs>/<step>/<unit>/out.jsonl`, in this format (one example record):
- **Size:** conventions section 0, "Unit sizes"
- **Gates:** the step's gates from `run-plan.json` (normally `lint-catalog.py`, `check-citations.py`); for a settle or fix unit also
  `check-fix-scope.py`; none for a script unit
- **Done means:**
