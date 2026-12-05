# Brief template

The orchestrator copies the "Common part" into every worker brief, fills in the placeholders, and adds the unit's own part below it.
Keep the brief itself in `.corpus-work/<fs>/briefs/<step>-<unit>.md` (git-ignored).

---

## Common part

You are a worker on the `<fs>` conformance corpus. You have one unit of work, described under "This unit". Read
`.claude/skills/_shared/conventions.md` sections 3 and 5 before you start.

**Sources.** Source trees are under `${CORPUS_SRC:-$HOME/.cache/corpus-src}/<name>/<tag>`. Read only those, at the tags named in this
brief. Cite file and line at the tag, with a short verbatim `quote` from that place. A file you need that is not in the sources: do
not cite it from memory; record the claim as `incomplete` and name the file in your summary.

**Writers.** Only the official writers count (conventions section 3, "Writers"): `<writers from sources.json>`. A manual field edit
(`debugfs set_*`) is not a writer.

**Every claim is found, checked and absent, or incomplete.**
- Found: cite it, with the quote.
- Absent ("never written", "no release does X"): put the search in `searched` (`pattern`, `tree`, `at`, `paths`, `result`), so a
  script can rerun it.
- Incomplete: add `{"field": ..., "missing": ...}` to the record's `incomplete` list.
Never leave a required field empty, and never write "unknown", "unclear", "not found" without a search, or a hedge ("may",
"probably", "likely", "seems"). Quoting a source that says them is fine, inside quotation marks.

**Do not guess.** If a scan does not finish, a file is missing, or the source does not answer the question, stop and report the unit
`incomplete` with what is missing. A guessed row is worse than a missing one. Recall is a lead: find it in the source before you
write it.

**Scripts you write** take the source root and the repository root as arguments (no machine paths), say in their header how to run
them and what they need, and exit non-zero on anything they cannot do: never print a default, an empty result or `ABSENT` in place of
an error.

**Where you write.** Only inside `.corpus-work/<fs>/<step>/<unit>/`: `out.jsonl` (your records) and `log.md` (files you read, what
you tried, what you could not do, and the number of records in `out.jsonl`). Do not delete or rewrite anything you did not create in
this unit. Do not edit `catalog/` or `tools/corpus/common/`; the orchestrator merges.

**When you finish**, reply once, in a few lines: what you wrote, counts (records found, checked-absent, incomplete), and what you
could not do. Do not paste the content.

---

## This unit (filled in per brief)

- **Goal:**
- **Inputs:** source paths at their tags; anchor-list slice; case IDs or first free ID per feature
- **Output:** `.corpus-work/<fs>/<step>/<unit>/out.jsonl`, in this format (one example record):
- **Done means:**
