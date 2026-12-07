# Rules file template

The run's rules file is `catalog/<fs>/rules.md`, one file for every agent that writes, reviews or settles a record (conventions
section 0, "The rules file"). This template is its start. The rules below are format-generic, learnt in the ext4 and VHDX Phase 1
runs. Keep them; add the format's own exceptions from the pilot.

How to make the file (orchestrator, at pre-flight, corpus-discover step 0):

1. Copy everything below the line into `catalog/<fs>/rules.md` and fill in the placeholders `<...>`.
2. Add the pilot's format-specific scope exceptions in section 1, each as a question the user answered, marked `(user, <date>)`.
3. Set the header to version 1, frozen, and name that version in every brief.

After the freeze a change comes only from a user decision: a new version with a line in "Changes", an addendum to running workers
(`driver.py`), and a scripted migration of finished records with a re-review of what it changed. A gap in this file is a question
for the user, not a ruling.

---

# Rules for `<fs>` records

**Version:** 1, frozen `<date>`. **Changes:** none yet (one line per later version: number, date, the user decision, the migration).

A rule marked (user, date) is a user decision and is not reopened by a worker, reviewer or settler.

## 0. Run facts

- Sources: `<name>` `<tag or revision>` under `${CORPUS_SRC:-$HOME/.cache/corpus-src}/<name>/<version>`. Authority: `<source>`,
  class `<reference-implementation | specification | reverse-engineered>`.
- Cut-off: `<first release that could write the format, or the user's later cut-off>`.
- Writers and roles: `catalog/<fs>/writers.tsv`.
- Areas and their owners for cross-area topics: `<list>`.

## 1. Scope

The default scope is conventions section 7: every on-disk form a reader can meet, whoever wrote it, including crash, interrupted and
corrupt states and migrated volumes; cases come from on-disk meaning, and tool and mount options are build recipes; other formats that wrap or carry this one are out, and the payload is opaque blocks; operations
and invisible writer behaviour go to `writer-recipes.jsonl`; reserved fields are one invariant per field group; time runs from the
cut-off to the pinned latest.

Format-specific exceptions (from the pilot, each answered by the user):

- `<exception>` (user, `<date>`)

## 2. What a record is for

- A record is a scenario a reader can meet, with enough structure for Phase 2 to build it. Phase 2 builds and observes, and settles
  what the reader and checker really do. A missed scenario costs more than a wrong one: when in doubt, record it with
  `confidence: hypothesis` and say in `notes` what it is inferred from.
- Cases come from on-disk meaning (conventions section 3, "Where cases come from"): one case per value class a reader interprets
  differently; plain data gets one representative plus the edges; an enum value gets its own case only where the reader branches on
  it. A tool option, mount option, configuration key or ioctl is a build recipe, not a case: an option that reaches an existing
  meaning adds a recipe to that case, and an option with no on-disk effect is out of scope. A volume-wide setting whose every value a
  reader must handle is one case with `variants`.
- A case names an on-disk form. An operation (resize, compact, convert) or an observation of a program goes to
  `writer-recipes.jsonl`, and the forms it leaves on disk are cases.
- Prose belongs in `notes`: rationale, history, introducing release, what a reader gets wrong.

## 3. Writers and placement

- Writers are the rows of `writers.tsv`, spelled as there: `reference-writer`, `common-writer`, `reference-reader`. A component a
  page merely mentions (a library, a parser) is not a writer.
- A debugging tool's commands that build structures are writers; its commands that set named fields or bytes are field edits. A
  binary editor (a byte write at an offset) is never a writer, only a build method.
- Placement follows conventions section 3, "Where a form goes". Never retire a form for lack of a writer; retire only when no reader
  could meet it, and name what absorbed it in `moved_to`.
- A form the text forbids, with no writer, is an invariant lead.

## 4. The build recipe

- `build.by: writer`: the writer and its options as Phase 2 will run them, and `era` (`latest`, or `older:<writer> <release or era>`
  when the latest no longer writes the form). The era is coarse: enough to choose a build environment.
- `build.by: field-edit`: the base form (a case ID, or a fresh image with named options), and each edit as structure, field, offset,
  size and value, with a pointer to the layout table or struct that gives the offset. These must be exact. Say whether the edit
  leaves the structure's checksum valid, recomputes it, or leaves it stale. A multi-byte value a byte-fill tool cannot write in one
  call needs one edit per byte, or a named-field edit.
- `requires` lists only options without which the form cannot arise; such an option stays even when it is the tool's default (the
  builder passes it explicitly). (user, ext4 run) A probe value or a size that only makes the form fit a small image goes in
  `build.how`, labelled as a choice.
- Option keys come from the tool-options anchor list. Never free text in `requires` or `excludes`.
- A form that needs a feature another tool sets first names that tool in `build.how`.

## 5. Expected result

- `expected.reader` and `expected.checker` use the fixed vocabulary of conventions section 3. Write what the sources say the
  reference reader and checker do, or `unobserved` when they do not say. Phase 2 observes and corrects it.
- `logical_effect` says what a correct reader should expose, in prose. Timestamps are stated raw, as stored.
- When the result depends on a mount option, a volume setting or a reader's choice, say which in prose, or put the choice in
  `reader_parameters`.

## 6. Pointers and confidence

- A pointer is `path:line symbol` in a source of `sources.json`, a spec section, a commit, or an anchor key. It must exist; it is a
  lead, not a proof. Point at the place a builder or reviewer should look first.
- `confidence`: `sourced` when a pointed-to source states the scenario; `hypothesis` when you inferred it (from the structure, from
  what a reader must decide, from analogy, from memory). Never `sourced` from memory.
- No hedging in `scenario`: name the form. Uncertainty goes in `confidence` and `notes`.

## 7. Invariants

- One record per rule, not per check site, problem code or test. A rule two areas both state is one record under the area that owns
  the structure.
- `rule` is one sentence a test can break: the structure, the field, the condition. For a specification, the MUST/SHOULD/MAY
  sentence from the spec anchors.
- Not invariants: a rule about a program's behaviour rather than stored bytes, an evaluation order, a state the text permits.
- `break` is one field edit on a named base form, exact as in section 4. List in `also_breaks` the other invariants the edit breaks
  (a stale checksum is the usual one). State what the image must already hold for the edit to make sense (free space, a count
  limit).
- `expected` as in section 5. A checker entry is optional when the format has no checker.

## 8. Reviewers

Review a batch for two things:

1. **Missing scenarios.** For each structure in the batch, with its rows of `variation.tsv`: could a real image fall outside every
   class listed here? Check every dimension: lengths and counts (0, 1, typical, maximum, spill into another block or representation);
   character set, encoding, casing, normalisation; alternative representations of the same data; nesting and depth; ordering; holes,
   sparse and unwritten regions; layout-changing versions and feature combinations; redundant copies, damaged and interrupted states.
   Each yes is a missing case: one line, with the dimension, the class and a pointer or the reasoning. Only classes some source
   defines or a known writer produces count; an undocumented variant nothing produces is corruption, an invariant at most.
2. **Buildable.** Per record: `buildable`; `not-buildable` with what Phase 2 would lack (an offset, an option key, a base form, a
   file); or `not-a-scenario` (an operation, a duplicate, outside scope), with why.

Do not judge whether a pointed-to line states the claim word for word; that is Phase 2's job. One JSON line per answer: `id` (or
`new`), `answer`, `detail`. Do not start agents; do not read worker logs; run no format program. Reply once with the counts, write
your `DONE` file, and stop.

## 9. Settlers

- Turn each missing scenario into a stub (or say why it is already covered, by ID). Complete each `not-buildable` record. Retire or
  move each `not-a-scenario` record, or overrule the reviewer and say why.
- Change only the records on your fix list; list other records that need the same fix by ID.
- A question this file does not answer goes to the user, not into a ruling.
