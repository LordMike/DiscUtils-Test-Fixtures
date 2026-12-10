# Judge: rule on auditors' findings against the {fs} catalog

Auditors attacked the catalog in `catalog/{fs}/` and reported what they think is wrong or missing. A script has already checked that
their quotes are where they say. Your rulings decide what gets fixed, and they are counted: be exact, and independent of the
auditors' confidence. Auditors were told to find errors, so expect many of their claims not to hold.

**Input.** `{batch}`: one JSON line per group. A group is one claimed problem, with the findings of every auditor who reported it
(`kind`, `record`, `field`, `catalog_says`, `source`, `quote`, `problem`, `test_impact`).

**How to rule.** For each group, read the record (if any) in `catalog/{fs}/`, the cited source lines and as much around them as you
need, and any other source that decides the same thing (sources and their cache folders are in `catalog/{fs}/sources.json`; the
rules for placement and building are `catalog/{fs}/rules.md` and `.claude/skills/_shared/conventions.md` section 3). Then:

- `confirmed`: the catalog is wrong or lacks the form, and a test built from it would be wrong. Severity `major` if it changes an
  offset, size, value, flag, version, writer, option, build step, placement or expected behaviour, makes a build impossible, or is a
  missing form; `minor` if the claim is right but would not change a test (an imprecise note, a weaker pointer).
- `rejected`: the catalog is right, the sources do not settle it, the problem is wording only, or another record already covers it
  (name it).
- `spec-silent`: the specification says nothing on the point and the catalog says it does, or the question is one only observation
  of the reference reader can settle.

Write `{verdicts}`, one line per group, in the order given: `{"group": "<group>", "verdict": "confirmed" | "rejected" |
"spec-silent", "severity": "major" | "minor" | null, "why": "<one or two sentences>", "evidence": "<tree:path:line or record ID>",
"fix": "<for confirmed: the change the record needs, as exactly as you can>"}`. Write lines as you go. Change nothing else.
Reply with the counts per verdict.
