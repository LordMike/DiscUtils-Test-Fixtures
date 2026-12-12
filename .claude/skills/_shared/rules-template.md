# Rules file template

The run's rules file is `catalog/<fs>/rules.md`, one file for every agent that writes, reviews or settles a record (conventions
section 0, "The rules file"). It follows [record-format.md](record-format.md) **version 2** and holds only what that file leaves to
the format (record-format section 13): nothing general is repeated here.

How to make the file (orchestrator, at pre-flight, corpus-discover step 2c):

1. Copy everything below the line into `catalog/<fs>/rules.md` and fill in the placeholders `<...>`, answering the known questions
   of record-format section 12.
2. Add the pilot's format-specific scope exceptions in section 1 and the format's own rulings in section 7, each as a question the
   user answered, marked `(user, <date>)`.
3. Set the header to version 1, frozen, and name that version in every brief.

After the freeze a change comes only from a user decision (conventions section 0, "The rules file"), with a line in "Changes". A
new record-format version is taken in the same way: a new rules version that names it. A gap in this file is a question for the
user, not a ruling.

---

# Rules for `<fs>` records

**Version:** 1, frozen `<date>`. **Record format:** version 2. **Changes:** none yet (one line per later version: number, date,
the user decision, the migration).

The record, its vocabulary, placement and the general rulings are in `.claude/skills/_shared/record-format.md`, at the version
above. This file holds only what is specific to `<fs>`. A rule marked (user, date) is a user decision and is not reopened by a
worker, reviewer or settler.

## 0. Run facts

- Sources: `<name>` `<tag or revision>` under `${CORPUS_SRC:-$HOME/.cache/corpus-src}/<name>/<version>`. Authority: `<source>`,
  class `<reference-implementation | specification | reverse-engineered>`.
- Cut-off: `<first release that could write the format, or the user's later cut-off>`.
- Areas (the `area` field), the features they own, and the owner of each cross-area topic: `<list>`.
- Audit wave limit: `<whole-catalog waves, default 3>`, plus one targeted wave on what each fix round touched (corpus-audit).

## 1. Scope

The default scope is conventions section 7, and the goal and its limit are at the top of the conventions.

Format-specific exceptions (from the pilot, each answered by the user):

- `<exception>` (user, `<date>`)

## 2. Writers

Record-format section 9. The entries are `writers` in `catalog/<fs>/sources.json`.

- Reference writers: `<driver, official tools, predecessor drivers with until>`.
- Common writers and foreign creators: `<list, or none>`.
- Reference reader: `<reader>`.
- Debugging tools of this format (never writers; build methods): `<debugfs, xfs_db, ...>`.

## 3. Checker and verdict mapping

Record-format sections 7 and 10.

- Checker: `<tool, or "none": then no checker entries>`. Repair run Phase 2 observes: `<command line, e.g. e2fsck -f -y>`.
- Verdicts:

| Verdict | `<checker>` result |
|---|---|
| clean | `<exit 0>` |
| fixed | `<exit 1, 2>` |
| problem left | `<exit 4>` |
| aborted | `<exit 8 and above>` |

- Edges: `<results that do not follow the table, e.g. a state flag that forces "fixed">`.
- The log: `<journal or log; what a replay by the reader and by the checker writes>`.
- The reader's open step and read (record-format section 7): `<mount and file reads | attach and range reads | ...>`, with the commands Phase 2 runs.

## 4. Key mapping and build host

Record-format sections 4 and 6.

- Option keys: `<tool>:<option>` for `<tools>`, rows of `catalog/<fs>/keys.tsv` (made from the recipe lists).
- Environment keys: `<tool>:env` for `<tools that read variables>`; configuration keys: `<file>:<key>` for `<files>`.
- Settings of this format that look like actions, and actions that look like settings: `<list, or none>`.
- Standard build host: `<OS, kernel or driver version, tool versions, modules>`, named in `sources.json` `environment`; its one-time
  setup by a person: `<VM, group membership, or none>`.
- Closed-writer base dumps: `<traces/base-<writer>.md per default base, or none>`.

## 5. Reference kinds

Record-format section 5. The closed list of references a field edit may use to locate an allocator-placed structure:

- `<the block named by <field> of <object>>`
- `<the block mapping file offset <n> of inode <n>>`

Locators: `catalog/<fs>/locators.tsv`. Edit values: `<notation for integers and byte order, byte strings, fills>`; expressions of
named fields of the base: `<allowed where ..., or not allowed>`.

## 6. Objects and granularity

Record-format section 11.

- Objects: `<one per object a reader resolves, with the structs each owns>`.
- Granularity: `<what one case is, fixed by the pilot>`.

## 7. Format-specific rulings

- `<ruling>` (user, `<date>`)
