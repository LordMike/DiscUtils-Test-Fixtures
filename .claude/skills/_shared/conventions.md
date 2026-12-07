# Corpus conventions

Shared by all `corpus-*` skills. `<fs>` is the lowercase format name (`ext4`, `btrfs`, `xfs`, `ntfs`, `vhdx`, ...), `<FS>` its
uppercase form in IDs.

**What the corpus is.** A reader test plan for disk formats, not an encyclopedia. Phase 1 discovers the scenarios a reader can meet,
with enough structure for Phase 2 to build each one. Phase 2 is the building part: it constructs every scenario with the official
programs on a running system and observes what the official reader and checker do. That observation is where truth is established.
So a wrong Phase 1 claim is cheap (Phase 2 builds it, observes, and corrects it), while a missed scenario is expensive (nothing
downstream finds it). Spend Phase 1 effort on recall, not on proving claims.

**The goal of the case set: no image in the wild falls outside it.** Cases are designed so that, once all are covered, we can
reasonably say we will not meet an image with a longer name, a casing, a directory format or any other variation we have never seen.
Completeness is judged against the variation a reader can meet, structure by structure (`variation.tsv`, corpus-discover step 5), not
against the sources read.
**The goal has a limit.** Classes come from what the sources define or produce: the specification, the reference reader and writers,
and known writers. A variant no source documents and no known writer produces is not hunted for, and nobody searches the wild for
sample images. Such a variant is indistinguishable from corruption and may be treated as corruption: it is an invariant (the reader
rejects or ignores it), not a case.

## Contents

0. Roles, units and the run: orchestrator, driver, workers, rules file, review
1. Repository layout and sources
2. IDs and format families
3. The case record
4. Script contracts (trigger, proof)
5. Rules that keep agent work honest
6. Fitting in with the existing dataset
7. Default scope of Phase 1

## 0. Roles, units and the run

Every `corpus-*` skill runs as an orchestrator with workers. The source material is large and the corpus is large; a single context
that reads kernel source, debugs scripts and then merges hundreds of cases runs out of room exactly when the merge needs it.

**The orchestrator** is the session that loaded the skill. It:

- reads the skill, these conventions and the run's rules file, and records decisions (scope, cut-off, budgets) in the repository
- runs the pre-flight (corpus-discover step 0): scope, pilot, questions to the user, the frozen rules file, the run plan
- splits the work into units, writes one brief per unit, and puts the units in `driver.py`'s queue
- reads one table per step from `driver.py` plus the exceptions it reports (a failed gate, a stalled unit, a question)
- asks the user the questions only a person decides, as soon as they are raised, and writes the report

It does **not** read source, parse dumps, write or debug scripts, write triggers or proofs, build images, or run the queue in its own
context (dispatch bookkeeping, locks, tallies, gate runs: `driver.py` does those). Reading a worker's summary, a driver table or a
script's output is fine; reading the raw material a worker was given is not.

**The orchestrator never rules.** Scope comes from section 7 and the frozen rules file. A question they do not answer goes to the
user; the records it touches carry it in `open` until the answer comes. The orchestrator does not settle it by choosing, not even
by taking its own recommended option.

**A worker** is a subagent with one bounded unit. It gets a brief and only the inputs that unit needs, writes its result to the files
the brief names, and returns one summary of a few lines: what it wrote, counts, and what it could not do. Then it writes an empty
`DONE` file in its folder and stops; it does not send the summary again. A worker:

- writes only inside its own folder, `.corpus-work/<fs>/<step>/<unit>/`, and never deletes or rewrites a file it did not create.
  Temporary files go in `<unit>/tmp/`, never in `$TEMP`, `/tmp` or another shared place;
- runs nothing that needs elevation or an interactive answer (an administrator prompt, a `sudo` password, a confirmation dialog);
- starts no background process that outlives the unit (a watcher loop, a detached check, a server); `driver.py` kills what is left
  in the unit's process group at unit end and reports it;
- appends to `log.md` as it works: each file and line range it reads, each command it runs. Its context may be compacted mid-unit,
  and the coverage check trusts the log;
- runs the gates its brief names before `DONE`.

**Working material is not committed.** It lives in `.corpus-work/<fs>/`, which is git-ignored:

```
.corpus-work/<fs>/briefs/<step>-<unit>.md         one brief per unit
.corpus-work/<fs>/<step>/<unit>/out.jsonl         the unit's output, merged by script into the catalog files
.corpus-work/<fs>/<step>/<unit>/log.md            the worker's notes, appended as it works
.corpus-work/<fs>/<step>/<unit>/tmp/              the worker's temporary files
.corpus-work/<fs>/<step>/<unit>/DONE              written once the worker has sent its summary
.corpus-work/<fs>/<step>/<unit>/fix-list.txt      fix units only: the record IDs (or ID and field) the unit may change
.corpus-work/<fs>/<step>/review/<batch>.jsonl     review answers
.corpus-work/<fs>/driver/                         driver.py's queue, locks, tallies and gate results
.corpus-work/<fs>/STATE.md                        the orchestrator's state file
```

Text every brief repeats is in [brief-template.md](brief-template.md); copy it into each brief and add the unit's own part.

### The driver

`tools/corpus/common/driver.py` runs the queue, so the orchestrator's context holds decisions, not bookkeeping. It:

- holds the queue (step, brief, model, dependencies) and dispatches the next unit as soon as a slot is free: no waves, no barriers;
  an area's review starts when its production is done, its settle when its reviews are back;
- takes a lock per unit folder: a folder with a writer refuses a second one, and a unit with `DONE` is never dispatched again;
- runs the gates on each unit's output when it finishes, before review, and after each fix;
- runs the gated items: each cross-area `ref:` placeholder and each scripted rules migration is a queue item like any unit;
- keeps the tallies (units per model, review answers, scenarios added by review) and the budget per step;
- sizes parallelism from measured tool latency: it times a fixed probe while workers run, adds workers while the time stays near its
  idle value, and holds new dispatches when it grows;
- prints one table per step (done, running, failed, budget used) and a short list of exceptions. That is what the orchestrator reads.

**Unit sizes.** Small units fit a small model's context, fail cheaply and hold few errors. Defaults: elaboration 10 to 15 records; a
review batch about 20 records; a settle or decide unit one area or about 8 change points; a fix unit the records on its list. A unit
that runs far past its siblings is split, not waited on.

**Merges are scripts, and they can be resumed.** A merge applies each operation once, by record ID, and on a rerun skips what is
already in. It checks that a unit's output holds the number of records its log reports. Only one merge runs at a time (a lock file,
`.corpus-work/<fs>/merge.lock`). It writes a temporary file beside the catalog file and replaces it, retrying for a few seconds: on
Windows the replace fails while another process has the file open. A merge refuses to finish while a gated item for its records is
open.

**Models.** The orchestrator is the one session on the large model (Opus) and never does unit work. Every dispatch names its model;
a dispatch without one inherits Opus by accident.

| Work | Model |
|---|---|
| Coordinating: pre-flight, briefs, the rules file, questions to the user, the report | Opus (the orchestrator only) |
| Enumerating and elaborating scenarios; the variation step; settling; fix units | Sonnet |
| Writing and debugging scripts: fetchers, extractors, triggers, proofs, walkers | Sonnet |
| Review batches; coverage skims; anchor-map gap filling | Haiku |

Never dispatch an Opus worker; a unit that seems to need one is too large or too vague. A worker that ran short of room has its unit
split and the rest rerun. Report units per model in each step's summary.

### The rules file

One frozen, versioned rules file, `catalog/<fs>/rules.md`, is shared by every worker, reviewer and settler of the run. It starts from
[rules-template.md](rules-template.md), filled in at pre-flight from the default scope (section 7), the pilot's format-specific
exceptions and the user's answers, and is frozen as version 1 before production starts. Every brief names its version.

After the freeze it changes only by a user decision: a new version, sent by `driver.py` to running workers as an addendum, with a
scripted migration (a queue item) for finished records and a re-review of the records the migration changed. A reviewer or settler
who finds a gap writes a question, not a ruling.

### State and budget

`.corpus-work/<fs>/STATE.md` stays short: steps done, the user's decisions and open questions, the rules file version, the run plan
with a budget per step (units or hours), known problems. Queue, running units and tallies are in `driver.py`'s files. A paused run
resumes from both.

Reaching a step's budget ends the step: the driver starts nothing new in it, running units finish and merge, and the report says what
is left. A usage budget the user sets (a stop line) works the same way across the run, with a margin for the running units. A budget
comes from the user in the orchestrator's own session.

### Review rounds

Review asks two questions of a step's output: **could a real image fall outside every class listed here** (a yes is a missing
case), **and can each record be built** from what it says. It does
not ask whether a cited line says exactly what the record says; Phase 2 finds that out by building and observing. Every step that
writes records goes through a fixed pipeline with a fixed number of passes, so a step has an end:

1. **Produce.** A worker writes its unit.
2. **Gates, by script, before review:** `lint-catalog.py` (schema, vocabulary, links, duplicate IDs), `check-citations.py` (each
   pointer names a file and line, or section, that exists), `find-dups.py` (duplicate candidates). A unit that fails a gate is fixed
   before review.
3. **One review (Haiku, batches of about 20 records).** The reviewer gets the records, the area's anchor slice and the pointed-to
   source text and the structure's rows of `variation.tsv`, not the worker's notes. Per batch it answers: could a real image fall
   outside every class listed (each yes is a missing case, with a pointer or the reasoning);
   per record, `buildable`, or `not-buildable` with what is missing (an offset, an option, a base form), or `not-a-scenario` (an
   operation, a duplicate, outside scope).
4. **One settle (Sonnet).** Missing scenarios become stubs (elaborated like any other); `not-buildable` records are completed;
   `not-a-scenario` records are retired or moved, or the reviewer is overruled, and the settler says which.
5. **Gates again** on what the settle changed or added.
6. **One re-review of the changed records only**, then one settle. Anything still disputed is not sent round again: the record notes
   the dispute, `confidence` drops to `hypothesis`, and the question goes to the user.

**Fix units, never redos.** No area or unit is redone from scratch: a redo brings as many new errors as it removes and splits the area
differently. Every change after the first pass is a fix unit with an explicit list of record IDs in `fix-list.txt`;
`check-fix-scope.py` compares the catalog before and after and fails on any change outside the list. A settle's fix list is the
records it was given.

**What is reported.** Per step: records reviewed, scenarios the review added, records completed, retired, left disputed; and the
stubs only one enumeration pass found (corpus-discover step 3), which measures recall. No rate is a gate.

**Calibration happens between runs.** How well reviewers find missing scenarios and unbuildable records is measured by a few one-off
tests used to improve the skills (a script removes known scenarios or offsets from a packet and counts what reviewers catch). The
result goes in `IMPROVEMENTS.md`. A run does not seed errors or wait on a measured rate.

The orchestrator never settles anything by reading the source itself; it dispatches an agent to look.

## 1. Repository layout and sources

```
catalog/<fs>/                 the committed result: structured files and one short report, text only
  sources.json                the sources read, the authority, the writers with their roles
  rules.md                    the run's frozen rules file, with its version history
  writers.tsv                 writers table: each writer and option, its role, and its era (corpus-discover step 2b)
  anchors/                    anchor lists extracted by script: one TSV per list
  anchor-map.tsv              on-disk anchor key -> case IDs, or "not-relevant" + reason
  variation.tsv               per structure: dimension of variation, class, case or invariant IDs (the completeness table)
  cases.jsonl                 one scenario per line, sorted by ID
  invariants.jsonl            failure scenarios: one broken rule per line (corpus-invariants)
  invariants/                 the lists invariants are mapped against (checker problem codes, driver check sites, spec MUST sentences)
  writer-recipes.jsonl        operations and writer behaviour that is not an on-disk form, kept for Phase 2 (section 3)
  ledger-candidates.jsonl     version-dependent items seen during discovery, input to the version survey
  checkpoints.json            the cut-off and the releases read by the version survey
  ledger.jsonl                version ledger, one change per line
  sources-skipped.tsv         files under the source paths set aside by triage, with the reason
  observations/               transcripts of official programs run on a recorded OS build (Phase 2)
  report.md                   short: counts, decisions applied, budget used, notes for Phase 2
  plan.json                   image plan (Phase 2)
  not-covered.md              cases deliberately left out of the plan, with reasons (Phase 2)
tools/corpus/
  README.md                   setup on a fresh machine, and every tool with what it checks
  requirements.txt            Python packages for every kept script
  common/                     format-independent tools: driver.py, lint-catalog.py, check-citations.py, check-fix-scope.py,
                              find-dups.py, follow-includes.py, spec-anchors.py, build-writers-table.py, coverage.py,
                              triage-uncovered.py, unmapped-anchors.py
  <fs>/plugin.py              the format's plug-in for the common tools, or a JSON config
  <fs>/fetch-sources.sh       fetches every source into the cache below, records resolved commits
  <fs>/anchors/               the scripts that extract the anchor lists
  <fs>/invariants/            the scripts that extract the invariant lists
  <fs>/env/                   sets up the build environment (environments.md)
  <fs>/triggers/<CASE-ID>.sh  how to make the writer produce the case (Phase 2)
  <fs>/proofs/<CASE-ID>.sh    how to show the case is present in an image (Phase 2)
  <fs>/recipes/<image>.sh     generated: assembles triggers into one image (Phase 3)
  <fs>/walker/                the mounted walker (logical manifest)
dataset/<fs>/
  <image>.<ext>               the image (Git LFS); an image of several files keeps them side by side, named in the build record
  <image>.build.json          build record: recipe, driver and tool versions, format command, files with roles, SHA-256, manipulations
  <image>.logical.jsonl       logical manifest, from the mounted walker
  <image>.physical.jsonl      physical manifest, from the offline dumper
  <image>.evidence.json       proof result per planned case
  manifest.json               the provider inventory the existing loader expects (see section 6)
.corpus-work/<fs>/            git-ignored: briefs, worker outputs and logs, review rounds, driver files, scratch images and dumps
```

`catalog/<fs>/` holds only the files listed. Questions for the user are not committed: they are answered first, and the answers land
in the records, in `rules.md` or in `report.md`.

**Which scripts are kept.** Fetch, extractors, the common tools and the plug-in are committed: a later run reruns them on a new
release (extract, diff against `anchor-map.tsv`, and the difference is the features with no case yet). Merge, packet and lookup
helpers tied to one run stay in `.corpus-work/`. A format-specific copy of a common tool is not kept: the difference goes into the
plug-in. A change to a common tool is its own unit, tested on the formats already in the repository.

**Kept scripts run on another machine.** No machine paths: source trees come from `${CORPUS_SRC:-$HOME/.cache/corpus-src}`, repository
paths are relative to the repository root, and both are arguments. Each script's header says how to run it and what it needs; every
Python package is in `tools/corpus/requirements.txt`. A script fails with a non-zero exit on anything it cannot do. A script that
checks many records batches its git calls; it never starts one process per record.

**Sources.** Every source is a set of text files at a version, kept outside the repository in
`${CORPUS_SRC:-$HOME/.cache/corpus-src}/<name>/<version>/`. Three kinds:

- **A git tree at a tag** (an open-source driver and its tools). `<name>` is the last part of the repository URL (`linux`,
  `e2fsprogs`), `<version>` the tag. Fetched with history, so the era of a form can be found.
- **A release archive** (a release older than the project's git history), unpacked as plain files.
- **Documents at a published version** (specifications, vendor documentation, release notes), converted to plain text by the fetch
  script. A specification's revisions and errata are one source with a `revisions` list.

**The authority.** `sources.json` names one `authority`, the source that decides what the format is when others disagree, with its
class: `reference-implementation` (an open driver's code at its tag), `specification` (a vendor's published specification), or
`reverse-engineered` (no vendor specification: DMG, registry hives, VDI; the best available description, such as a libyal document).

```json
{"name": "linux", "kind": "git", "repo": "https://git.kernel.org/pub/scm/linux/kernel/git/torvalds/linux.git", "tag": "v7.3",
 "commit": "<filled by fetch-sources.sh>", "paths": ["fs/ext4/", "fs/jbd2/", "include/linux/jbd2.h"],
 "writers": [{"writer": "ext4 driver", "role": "reference-writer", "paths": ["fs/ext4/"]},
             {"writer": "ext4 driver", "role": "reference-reader", "paths": ["fs/ext4/"]},
             {"writer": "ext3 driver", "role": "reference-writer", "paths": ["fs/ext3/"], "until": "v4.3"}]}
```

A path that exists only at older tags (a predecessor driver) carries its range (`until`) and is fetched at a tag where it exists. A
closed driver's programs are listed in their own entry, `{"name": "windows", "kind": "observed", "builds": [], "writers": [...]}`;
Phase 2 fills `builds` with the OS builds it observes them on.

**Never the machine the session runs on.** Phase 1 reads published sources only. Nothing on the session's machine is run, queried
or read as evidence (no vendor tool, cmdlet help, registry key or installed SDK header): its versions are unrecorded and running
official programs has side effects. Observing the official programs is Phase 2's job, on an environment with a recorded build
(`environments.md`).

## 2. IDs and format families

- Feature: `<FS>-<FEATURE>`, e.g. `EXT4-EXTENTS`.
- Case: `<FS>-<FEATURE>-<NNN>`, e.g. `EXT4-EXTENTS-003`. Three digits, allocated in order within the feature.
- Invariant: `<FS>-INV-<AREA>-<NNN>`.
- Ledger row: `<FS>-V-<NNN>`.
- Writer recipe: `<FS>-R-<NNN>`.

IDs are permanent. Never renumber, never reuse. A wrong or obsolete record gets `status: retired` and keeps its ID. Enumeration
(corpus-discover step 3) allocates IDs; elaboration fills fixed-ID stubs and allocates none.

**Format families.** One catalog per format. A family shares one catalog only when its members are really similar (FAT12, FAT16 and
FAT32 are one catalog if their structures differ only in a few fields). A format keeps its own extensions (ISO 9660 with Joliet, Rock
Ridge and El Torito) unless an extension is large enough to be a format of its own. There are no shared sub-catalogs: a format's
payload is opaque blocks (section 7), and a codec is catalogued with the format that uses it.

## 3. The case record

A record is structured where a script or Phase 2 consumes it, and prose everywhere else. One JSON object per line in `cases.jsonl`:

```json
{
  "id": "EXT4-SYMLINK-004",
  "area": "links",
  "feature": "EXT4-SYMLINK",
  "scenario": "Fast symlink that also owns an external xattr block",
  "status": "hypothesis",
  "confidence": "sourced",
  "build": {"by": "writer", "writer": "ext4 driver", "options": [], "era": "latest",
            "how": "mkfs with 128-byte inodes; create a short symlink, then set an xattr too large for the inode"},
  "requires": [{"option": "mkfs.ext4:-I", "value": "128"}],
  "excludes": [{"option": "mkfs.ext4:-O", "value": "inline_data"}],
  "expected": {"reader": "reads-as-valid", "logical_effect": "readlink returns the short target; one xattr trusted.big"},
  "variants": [],
  "applies_to": ["symlink"],
  "interacts_with": ["EXT4-SYMLINK-001", "EXT4-XATTR-002"],
  "supersedes": null,
  "superseded_by": null,
  "pointers": ["fs/ext4/inode.c:154 ext4_inode_is_fast_symlink"],
  "notes": "A reader that decides fast-vs-slow from block count == 0 misreads this."
}
```

| Field | Meaning |
|---|---|
| `id`, `area`, `feature` | Identity. `area` is the discovery area that owns the record |
| `scenario` | One line: the on-disk form a reader meets. A case names an on-disk form; an operation is not a case (below) |
| `status` | `hypothesis` (not yet built; every record leaves Phase 1 so, or as `reader-only`), `reader-only` (no writer produces it, or none creates it; built by a field edit), `proven`, `could-not-trigger`, `not-relevant`, `retired`. Phase 2 sets the others |
| `confidence` | How the scenario is known: `observed` (seen on a running system; Phase 2 sets it), `sourced` (a pointed-to source states it), `hypothesis` (inferred: from structure, from a reader's needs, from analogy). All three are welcome in Phase 1; the label just has to be honest |
| `build` | How Phase 2 builds it. `{"by": "writer", "writer", "options", "era", "how"}`: the writer as `writers.tsv` spells it, its options, its era (`latest`, or `older:<writer> <release or era>` when the latest no longer writes it), and the steps in prose. Or `{"by": "field-edit", "base": "<case ID or 'fresh image'>", "edits": [{"structure", "field", "offset", "size", "value"}], "how"}`. A field edit's offsets and sizes are exact and pointed to a layout table or struct: Phase 2 cannot guess them. When several writers or options reach the same form, `build` is a list of such recipes: a second option adds a recipe, not a case |
| `requires` / `excludes` | Packed by script in Phase 2. Each entry is a format option `{"option": "<tool>:<option>", "value": "<value>"}` with the key from the tool-options anchor list, a mount option `{"mount": "<option>"}`, or a case of the same catalog `{"case": "<CASE-ID>"}`. Never free text, never another format's case |
| `expected` | What the reference reader and checker do, in the fixed vocabulary, plus prose: `{"reader": "<action>", "checker": "<action>", "logical_effect": "<prose>"}`. Reader actions: `reads-as-valid`, `refuse-mount`, `mount-ro-only`, `error-on-access`, `remount-ro`, `warn-continue`, `uses-redundant-copy`, `refuses-attach`, `attaches-read-only`, `read-range-fails`, `not-detected`, `unobserved`. Checker actions: `no-change`, `fix-no-loss`, `fix-discards-data`, `report-only`, `abort`, `not-detected`, `unobserved`. This may be soft: Phase 2 observes it. Use `unobserved` when the sources do not say. Timestamps in `logical_effect` are raw, as stored |
| `files` | Only when the image is more than one file: `[{"role": "image"}, {"role": "parent", "case": "VHDX-DIFF-001"}]`. Roles: `image`, `descriptor`, `extent`, `parent`, `log`, `journal`, or one the format names. Absent means one file, role `image` |
| `device` | Only when where a structure sits depends on the device: `{"sector_size": 4096, "length": "<bytes, or 'grown by 1 MiB after creation'>"}` |
| `reader_parameters` | Choices a reader makes that change the expected result: `{"oem_code_page": "cp437"}`, `{"prefer": "rock-ridge"}` |
| `lookup` | Lookup vectors where name matching is the point: `[{"name": "README.TXT", "opens": "subject"}, {"name": "readme.txt", "absent": true}]` |
| `variants` | Volume-wide settings for which every listed value must appear in some image: `[{"setting": "directory hash signedness", "values": ["signed", "unsigned"]}]` |
| `applies_to` | Kinds of object the case can sit on; do not create one case per kind |
| `interacts_with` | Cases whose form or reading logic changes in combination (a shared field or space). Mirrored by script |
| `supersedes` / `superseded_by` | A past form and the form that replaced it: the newer `supersedes` the older. Both get built. Mirrored by script |
| `pointers` | Where the scenario comes from: `path:line symbol` inside a source of `sources.json`, a spec section (`MS-VHDX 2.2.2`), a commit, or an anchor key. A pointer is a lead for Phase 2 and the reviewer, not a proof; `check-citations.py` checks only that it exists. A `hypothesis` record may point at the structure it reasons from |
| `retired_reason`, `moved_to` | For `retired`: `wrong`, `duplicate` (`moved_to` the case kept), `out-of-scope` (outside section 7 or `rules.md`; an operation moved to `writer-recipes.jsonl` names the recipe in `moved_to`), `moved-to-invariant`. Never for lack of a writer |
| `notes` | Prose: rationale, history, the release that introduced it, what a reader gets wrong |
| `open` | Only while something is unresolved: `[{"question": "<text>", "kind": "user" or "dispute", "unit": "<unit that raised it>"}]`. A question for the user, or a dispute still standing after the one re-review. Removed when answered; Phase 1 is not done while any record has one |

Phase 2 writes `trigger`, `proof`, `producible_by` and observed `expected` values into the same record; Phase 1 leaves them out.
Everything a later phase needs is in the record, never only in a worker's reply or a message to the user.

**Rigor follows what Phase 2 can catch.** A field edit's offset, size and checksum handling must be exact, and so must option keys
in `requires` (Phase 2 runs them as written). The reader's and checker's behaviour, the era and the history may be approximate:
Phase 2 observes them. A scenario must not be dropped for lack of a source: record it with `confidence: hypothesis`.

**A case names an on-disk form.** An operation (resize, compact, convert, mirror) or writer behaviour not visible on disk goes to
`writer-recipes.jsonl` (`{"id": "<FS>-R-<NNN>", "what", "writer", "options", "pointers", "forms": ["<case IDs it produces>"]}`); the
forms it leaves on disk are cases.

### Writers

`writers` in `sources.json` and `writers.tsv` is a ranked set, with a role per entry:

| Role | What it is | What it decides |
|---|---|---|
| `reference-writer` | The format's own driver and official tools, and predecessor drivers of the same format (ext3 up to v4.3 for ext4). For a format with no origin (MBR), the most widely used writer | its forms are cases; its era is what `build.era` names |
| `common-writer` | A peer writer whose forms a reader will meet (another OS's driver, an independent formatter, the only writer of an extension) | its forms are cases; it never sets authority |
| `reference-reader` | The reader whose behaviour decides where a form nobody writes goes: the format's own driver, or for a read-only format (SquashFS) the kernel reader | placement (below) |

An open secondary implementation (a Linux driver of a Windows format, libyal) is a useful pointer, never the authority. A debugging
tool's commands that build structures through its own library (debugfs `write`, `mkdir`, `journal_write`) are writers; its commands
that set named fields or bytes are field edits, a build method. An environment variable or configuration file of a writer counts as
an option of it. Outside open-source implementations the work is best effort: discover the cases, build the images, observe.

**The writers table**, `catalog/<fs>/writers.tsv`, has one row per writer and option or path: `writer`, `option`, `role`, `era`
(coarse: the first release or format version that has it, enough to choose a build environment), `pointer`. It is built by
`build-writers-table.py` before discovery (corpus-discover step 2b) and is the spelling every record uses. Formats without release
tags use the on-disk format version (`format-version:4.0`); software releases are not tracked for them.

### Where a form goes

| What the programs in scope do with the form | Where it goes |
|---|---|
| A reference or common writer produces it | a case, built by that writer (if the reference reader refuses it, that is also an invariant lead) |
| Another tool creates it and a reference writer maintains it (the kernel updates quota files `quotacheck` created) | a case, `reader-only` for its creation, built from a starting file made by the foreign tool or a field edit |
| No writer produces it; the reference reader or checker refuses or repairs it | an invariant (corpus-invariants) |
| No writer produces it; the reference reader reads it as valid | a case, `reader-only`, built by a field edit |
| Wrong, a duplicate, outside scope, or an operation | retired, with `retired_reason` and `moved_to` |

Retire a form only when no reader could meet it. "No writer produces it" is never a reason: decide by the table.

### Where cases come from: on-disk meaning

Cases come from what a reader parses, not from what a tool can set. The case sources are the structures, fields, flags and enum
values on disk.

- **A field** gets one case per value class that changes how a reader interprets the structure: its layout, its size, which other
  fields are valid, which algorithm applies. Plain-data values (counts, timestamps, UUIDs, labels) are parsed by the same code: one
  representative case, plus the edges (minimum, maximum, unknown or reserved value).
- **An enum** gets one case per value only where the reader branches on the value; otherwise one representative value, and an
  invariant for unknown values.
- **Tool options, configuration keys, environment variables, mount options and ioctls** are build recipes and recall hints. They fill
  a case's `build` ("produced by mke2fs -O metadata_csum") and may point at a meaning not yet listed; they do not get a case each and
  are not counted in anchor coverage. An option that only reaches a meaning another option already reaches adds a recipe to the
  existing case. An option with no on-disk effect (a runtime mount option, checker configuration, an environment variable that only
  changes tool behaviour) is out of scope. When the sources do
not say what the reference reader does, record a case with `expected.reader: unobserved`; Phase 2 decides by observing.

## 4. Script contracts

Triggers and proofs (Phase 2) are small shell scripts so that people and agents can run them one at a time, and so that Phase 3 can
assemble triggers without understanding them.

**Trigger** `triggers/<CASE-ID>.sh`

- Input: `$MNT`, the mount point of a freshly formatted filesystem. Format-time needs are not the trigger's job; they go in `requires`.
- Writes everything under `$MNT/cases/<CASE-ID>/`. The object that carries the case is named `subject`.
- Where it makes sense, also writes `control`: the nearest object that does *not* have the case. The proof is tested against it.
- File content comes from the deterministic content generator (see `corpus-build`), never from host files.
- Ends with `sync`. Leaves the filesystem mounted.

**Proof** `proofs/<CASE-ID>.sh`

- Input: `$IMG`, the unmounted image, and `$OBJ`, the path of the object inside it (default `/cases/<CASE-ID>/subject`).
- Uses the offline dumper only (`debugfs`, `dumpe2fs`, `btrfs inspect-internal`, `xfs_db`, ...). It does not mount.
- Exit 0: the case is present. Exit 1: absent. Exit 2: the proof could not run.
- Prints the dump lines it relied on, so a reviewer sees why it decided what it did.

A proof must exit 0 on `subject` and 1 on `control`. A proof that passes on both proves nothing.

## 5. Rules that keep agent work honest

- **Recall first.** A scenario a reader can meet is recorded even when no source states it outright: with `confidence: hypothesis`
  and a note saying what it is inferred from. A missed scenario costs more than a wrong one.
- **Label honestly.** `confidence` says how the scenario is known. Something remembered rather than read is `hypothesis`, never
  `sourced`. A pointer must exist (`check-citations.py`).
- **Exact where Phase 2 runs it as written.** Field-edit offsets, sizes and checksum handling, option keys and values, and the files
  an image consists of. Everything else may be approximate and says so in prose.
- **Workers stop rather than invent structure.** A worker that cannot find an offset or an option a build needs writes the scenario
  anyway and names what is missing in `notes`; it does not make up an offset.
- **Scripts fail loudly.** Every script exits non-zero on anything it cannot do: a missing source file, a structure it cannot parse, a
  count that disagrees with its self-check. It never prints an empty result in place of an error. The one explicit absence is an
  extractor's "not present at <tag>" row for an input it declares as required only from a later tag.
- **Anchor lists come from scripts.** Never retype a flag list from memory. Every anchor row carries the key `item|group|value` (empty
  parts allowed) that the map and every check join on. Only on-disk anchor lists (structs, fields, flags, enums, spec layout rows)
  must have every row mapped to a case or set aside with a reason; tool-option, mount-option, ioctl and configuration lists are recall
  hints and build-recipe vocabulary (section 3, "Where cases come from").
- **Completeness is measured by variation, not by sources.** Every structure has its dimensions of variation partitioned into classes
  in `variation.tsv`, each class with a case or invariant. Source coverage (`coverage.py`, corpus-discover step 8) is a recall aid
  that finds structures and meanings not yet listed; every file is triaged once, with set-aside reasons in `sources-skipped.tsv`, but
  coverage is not the measure of completeness.
- **Files outside the sources.** When a worker needs a file outside the `paths`, it names it in its summary; the orchestrator adds and
  fetches it. `follow-includes.py` finds most such files before discovery starts.
- **Write recipes and assertions, never expected values** in manifests (Phase 4): manifest content comes only from oracle tools.
- **Coverage is decided by the proof's exit code** (Phase 2 onwards), not by an agent's statement.
- **Clean environment per build.** A scratch image from an earlier attempt is not reused.

## 6. Fitting in with the existing dataset

This repository already holds NTFS and ReFS datasets built by `tools/lab`, with their own per-image `<stem>.manifest.json` schema and a
provider inventory `dataset/<provider>/manifest.json` that the DiscUtils test loader reads. Do not change those.

- New sidecars use other suffixes (`.logical.jsonl`, `.physical.jsonl`, `.build.json`, `.evidence.json`) so nothing collides.
- Image stems must be unique within a provider, and names are stable: a rebuilt image that has already been published gets a new stem.
- After adding or removing files in a provider folder, regenerate its inventory (`lab-orchestrator manifest --path dataset/<fs>`).
- Whether the two manifest schemas should merge is an open question in DESIGN.md. Until it is settled, keep both.

## 7. Default scope of Phase 1

Naming a format implies this scope. The pilot (corpus-discover step 0) only adds format-specific exceptions, each a user decision
recorded in `rules.md`.

1. **In:** every on-disk form a reader can meet in an image of the format, whoever wrote it: the reference driver and tools,
   predecessor drivers of the same format, and common (peer) writers; and crash, interrupted-operation and corrupt states.
2. **In:** volumes migrated or converted from an older version of the same format.
3. **Out:** any other format that wraps or carries this one (qcow2, e2image, Android sparse, a container holding a filesystem). Each
   is its own run. A format's payload is opaque blocks: a VHDX holding NTFS, or an ext4 file that is itself a VHDX, is catalogued for
   its own structures only.
4. **Out as cases:** writer behaviour a reader cannot observe on disk (allocation policy, ordering, timing) and operations (resize,
   compact, convert). They go to `writer-recipes.jsonl` for Phase 2.
5. **Cases come from on-disk meaning** (section 3, "Where cases come from"): one case per value class a reader interprets
   differently, a representative plus edges for plain data, a case per enum value only where the reader branches on it. Tool,
   mount and configuration options are build recipes, not cases; options with no on-disk effect are out of scope.
6. **Reserved or unused fields:** one invariant per field group (what the reference reader and checker do with non-zero bytes there),
   never a case per field or per value.
7. **Time:** from the first release that could write the format to the pinned latest. That is the default cut-off; a later one is a
   user decision made at pre-flight.
8. **Anything else** is a question for the user, asked at once; the records it touches note the question until it is answered.
