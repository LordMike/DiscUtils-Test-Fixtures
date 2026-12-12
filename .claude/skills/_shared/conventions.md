# Corpus conventions

Shared by all `corpus-*` skills. `<fs>` is the lowercase format name (`ext4`, `btrfs`, `xfs`, `ntfs`, `vhdx`, ...), `<FS>` its
uppercase form in IDs. Every term used here is defined in [glossary.md](glossary.md).

**What the corpus is.** A reader test plan for disk formats, not an encyclopedia. Phase 1 discovers the scenarios a reader can meet,
with enough structure for Phase 2 to build each one. Phase 2 builds every scenario with the official programs on a running system and
observes what the official reader and checker do; that observation is where truth is established. So a wrong Phase 1 claim is cheap
(Phase 2 builds it, observes, and corrects it), while a missed scenario is expensive (nothing downstream finds it). Spend Phase 1
effort on recall, not on proving claims.

**The goal of the case set: no image in the wild falls outside it.** Cases are designed so that, once all are covered, we can
reasonably say we will not meet an image with a longer name, a casing, a directory format or any other variation we have never seen.
Completeness is judged against the variation a reader can meet, object by object (`variation.tsv`, corpus-discover step 5), not
against the sources read.
**The goal has a limit.** Classes come from what the sources define or produce: the specification, the reference reader and writers,
and known writers. A variant no source documents and no known writer produces is not hunted for, and nobody searches the wild for
sample images. Such a variant is indistinguishable from corruption and may be treated as corruption: it is an invariant (the reader
rejects or ignores it), not a case.

## 0. Roles, units and the run

Every `corpus-*` skill runs as an orchestrator with workers: a single context that reads kernel source, debugs scripts and then
merges hundreds of records runs out of room exactly when the merge needs it.

**The orchestrator** is the session that loaded the skill. It runs the pre-flight (corpus-discover step 2c), writes one brief per
unit, runs the queue (below), reads the driver's tables and the exceptions it reports, asks the user the questions only a person
decides as soon as they are raised, and writes the report. It does **not** read source, parse dumps, write or debug scripts, write
triggers or proofs, or build images: reading a worker's summary, a driver table or a script's output is fine; reading the raw
material a worker was given is not. When something needs looking up in the source, it dispatches a worker.

**The orchestrator never rules.** Scope comes from section 7 and the frozen rules file. A question they do not answer goes to the
user; the records it touches carry it in `open` until the answer comes. The orchestrator does not settle it by choosing, not even
by taking its own recommended option.

**A worker** is a subagent with one bounded unit. It gets a brief and only the inputs that unit needs, writes its result to the files
the brief names, and returns one summary of a few lines: what it wrote, counts, and what it could not do. Then it writes an empty
`DONE` file in its folder and stops; it does not send the summary again. A worker:

- writes only inside its own folder, `.corpus-work/<fs>/<step>/<unit>/`, and never deletes or rewrites a file it did not create.
  Temporary files go in `<unit>/tmp/`, never in `$TEMP`, `/tmp` or another shared place;
- runs nothing that needs elevation or an interactive answer (an administrator prompt, a `sudo` password, a confirmation dialog);
- starts no background process that outlives the unit; `driver.py done` kills what is left of the processes the unit recorded;
- appends to `log.md` as it works, in the format of the brief template ("Log as you go"); its context may be compacted mid-unit,
  and `coverage.py` reads the log's `READ` lines;
- runs the gates its brief names before `DONE`.

**Working material is not committed.** It lives in `.corpus-work/<fs>/`, which is git-ignored:

```
.corpus-work/<fs>/run-plan.json                   the run plan driver.py reads (below); never called plan.json
.corpus-work/<fs>/PROGRESS.md                     the run's state: decisions, open questions, one line per wave (wave.py)
.corpus-work/<fs>/briefs/<step>-<unit>.md         one brief per unit
.corpus-work/<fs>/<step>/<unit>/out.jsonl         the unit's output, merged into the catalog files by merge.py
.corpus-work/<fs>/<step>/<unit>/log.md            the worker's log, appended as it works
.corpus-work/<fs>/<step>/<unit>/tmp/              the worker's temporary files
.corpus-work/<fs>/<step>/<unit>/DONE              written once the worker has sent its summary
.corpus-work/<fs>/<step>/<unit>/packet/          the unit's packet: packet-<n>.md and context.md (packets.py, by the driver)
.corpus-work/<fs>/<step>/<unit>/given.jsonl       settle and fix units: the records the unit was given (by the driver)
.corpus-work/<fs>/<step>/<unit>/fix-list.txt      settle and fix units: the record IDs it may change (`+ID` for a new record)
.corpus-work/<fs>/<step>/<unit>.review-<i>/       review batch i of the unit's output; its out.jsonl holds the answers
.corpus-work/<fs>/<step>/<unit>.settle/           the settle of that output; <unit>.re-review/ its one re-review (sampled or not)
.corpus-work/<fs>/driver/                         driver.py's queue, locks and event log
```

Text every brief repeats is in [brief-template.md](brief-template.md); copy it into each brief and add the unit's own part.

### Running the queue

**Anything reusable is a script.** Gates, merges, commits, packets, status, counts, sampling, sibling scans, ready checks and
`PROGRESS.md` lines are done by the scripts in `tools/corpus/common/`, never by hand; a step that an agent or the orchestrator would
repeat becomes a script there. Every script prints as little as the job needs: one status or count line on stdout, details to a file
read only when needed.

`tools/corpus/common/driver.py` holds the queue, so the orchestrator's context holds decisions, not bookkeeping. The orchestrator
writes `run-plan.json`, runs `driver.py init --plan .corpus-work/<fs>/run-plan.json` once and `driver.py add` per unit, then loops:

1. `driver.py next`: the units ready to run, one JSON line each (unit, kind, folder, brief, model, packets). It runs ready gates
   itself and builds each unit's packet (`packet/` in its folder) when its step's plan names one.
2. Dispatch each as an Agent with its brief and its model, then `driver.py start <unit>`. The folder lock refuses a second writer, and
   a unit with `DONE` never runs again.
3. When the one-line reply arrives: `driver.py done <unit>` (a re-review adds `--errors-file` or `--disputes-file`, below), or
   `driver.py fail <unit> --reason <text>`. `done` reaps the unit's recorded processes, runs the step's gates and queues the next pass
   of the pipeline. After a failed gate is fixed in the unit, `driver.py retry-gate <unit>` reruns the gates.
4. When a wave's units are done: `wave.py --fs <fs> --step <step> --into <catalog file> --message <text>` merges them, runs the sibling
   scan, commits, draws the re-review sample and appends one line to `PROGRESS.md`; it prints that line.
5. `driver.py status --short`: one line per step and one per kind of exception; plain `status` gives the tables when a line needs
   explaining.

**The orchestrator reads status lines, not outputs.** It reads the lines above and the workers' one-line replies, never a unit's
`out.jsonl`, log or review answers. Its context grows with every wave, so it ends its session after each wave's `wave.py` line and the
next session starts from `PROGRESS.md`, the run plan and `driver.py status --short`.

**Unit kinds.** `produce` writes records and goes through its step's review (below); `settle` is queued by the driver when an output's
reviews are back; `fix` changes the records on its list; `xref` is queued by the driver for the owning area of each `ref:`
placeholder and writes `resolved.tsv` (`<placeholder><TAB><ID>`); `script` writes or runs a script (fetch, an extractor, an anchor
map, an assembler such as `merge.py`) with no gates and no review. `done` of a settle or fix unit runs `check-fix-scope.py` against
`given.jsonl`.

**`run-plan.json`:** `concurrency`, and per step `units` and `hours` (its budget), `gates` (command lines; `{out}`, `{unit}`, `{fs}`,
`{work}` are filled in), `review` (`full`, the default, or `sample`), `review_batches`, and `packet` (`rules`: the rules sections
its units need; `traces`: true to add the trace sections their records name; `add --trace-match` gives a unit its area's sections).

**What the driver does not do:** dispatch agents, read briefs or outputs, message workers, or decide anything. A failed gate, a
failed unit or a question stops that output until the orchestrator acts.

**Unit sizes.** Small units fit a small model's context, fail cheaply and hold few errors. Cost is context size times turns, so a
unit reads its packet, not whole files (brief template, "Read your packet"). Defaults: elaboration 10 to 15 records; a
review batch about 20 records; a settle one area or about 8 change points; a fix unit the records on its list. A unit that runs far
past its siblings is split, not waited on.

**Merges are scripts.** `merge.py` merges finished units into the catalog files under a lock, once per record ID (a rerun skips what
is already in), checks each unit's record count against its log, replaces the `ref:` placeholders the xref units resolved, and ends
with `lint-catalog.py --fix-symmetric`. It refuses while an xref unit of the step is open.

**Models.** The orchestrator is the one session on the large model (Opus) and never does unit work. Every dispatch names its model;
a dispatch without one inherits Opus by accident. Use the smallest model that does the job:

| Work | Model |
|---|---|
| Orchestration decisions: pre-flight, briefs, the rules file, questions to the user, the report | Opus (the orchestrator only) |
| corpus-audit's judges | Opus |
| Writing and checking: enumerating, tracing, elaborating, check units, the variation step, settling, re-reviews, fix units, auditors | Sonnet |
| Writing and debugging scripts: fetchers, extractors, triggers, proofs, walkers | Sonnet |
| Mechanical units: review batches against a packet, coverage skims, map gap filling, text cleanup, lint fixes, script units that only run a shipped tool | Haiku |

Never dispatch an Opus worker; a unit that seems to need one is too large or too vague. The one exception is corpus-audit's judges,
whose rulings on auditors' findings are the quality gate of Phase 1. A worker that ran short of room has its unit split and the rest
rerun. Report units per model in each step's summary.

### The rules file

One frozen, versioned rules file, `catalog/<fs>/rules.md`, is shared by every worker, reviewer and settler of the run. It starts from
[rules-template.md](rules-template.md), is filled in at pre-flight from the default scope (section 7), the pilot's format-specific
exceptions and the user's answers, and is frozen as version 1 before production starts. Every brief names its version.

After the freeze it changes only by a user decision: a new version, which the orchestrator sends to running workers as an addendum; a
script unit migrates the finished records, and a fix unit re-reviews the records the migration changed. A reviewer or settler who
finds a gap writes a question, not a ruling.

### State and budget

`.corpus-work/<fs>/PROGRESS.md` stays short: steps done, the user's decisions and open questions, the rules file version, known
problems, and the line `wave.py` appends per wave. The steps, budgets and gates are in `run-plan.json`; the queue is in the driver's files. A paused run resumes from all three.

Reaching a step's budget ends the step: the driver hands out nothing new in it, running units finish and merge, and the report says
what is left. A usage budget the user sets (a stop line) works the same way across the run, with a margin for the running units. A
budget comes from the user in the orchestrator's own session.

### Review rounds

Review asks two questions of a step's output: **could a real image fall outside every class listed here** (a yes is a missing
case), **and can each record be built** from what it says. It does not ask whether a pointed-to line says exactly what the record
says; Phase 2 finds that out by building and observing. A step's `review` in the run plan picks one of two pipelines, each with an
end.

**Sampled re-review** (`review: sample`): for records checked against the traces while they are written (corpus-discover steps 4
and 4b) and for corpus-audit's fix units. The unit's own check replaces the review and the settle. Produce or fix, then gates, and the output waits
for its wave. `wave.py` (through `driver.py sample --every 4`) then picks one in four of the wave's units, at least one per area, and
queues a Sonnet re-review of a few records of each, with the trace sections in its packet. The re-review writes `errors.tsv`
(`ID<TAB>what is wrong`, empty when none) for `driver.py done --errors-file`: a sample with errors queues a re-review of the whole
unit, and a whole-unit re-review with errors queues the unit's `rework` fix unit with those records. A unit whose sample is clean
ends there.

**Full pipeline** (`review: full`, the default) for the other produce steps:

1. **Produce.** A worker writes its unit.
2. **Gates, by script:** the step's `gates`, normally `lint-catalog.py`, `check-citations.py` and `find-dups.py`; as a per-unit gate,
   `find-dups.py catalog/<fs>/cases.jsonl --new {out}` compares only the unit's records with the catalog and each other. A unit
   that fails a gate is fixed, then `driver.py retry-gate`.
3. **One review** (Haiku, batches of about 20 records, from the packet). The driver builds each batch's packet when it queues the review (`batch.jsonl` and `packet-<n>.md` in the review unit's folder;
`next` hands them out as `batch_records` and `packets`; on a failure `packets_error`, and `packets.py` can be run by hand): the records, the area's anchor
   slice, the pointed-to source excerpts (one copy per excerpt, split beyond 1,500 lines) and the objects' rows of `variation.tsv`;
   not the worker's log. Answers as in the rules file, section 8.
4. **One settle** (Sonnet), as in the rules file, section 9.
5. **Gates** on what the settle changed or added.
6. **One re-review of the changed records**, and the output ends. There is no second settle.

**Disputes.** A disagreement still standing after the re-review is not sent round again. The re-review lists them in a file, one
`ID<TAB>question` per line; the orchestrator passes it to `driver.py done <unit> --disputes-file <file>`, and the driver queues a fix
unit whose only allowed change is an `open` entry of kind `dispute` on those records. `next` hands that unit out with its
`set-open.py` command, which the orchestrator runs (the same script writes `open` entries of kind `user`), then `done`. `confidence`
is left as it is.

**Fix units, never redos.** No area or unit is redone from scratch: a redo brings as many new errors as it removes. Every change
after the first pass is a fix unit with an explicit list of record IDs in `fix-list.txt`; `check-fix-scope.py` compares the records
before and after and fails on any change outside the list.

**What is reported.** Per step: records reviewed, scenarios the review added, records completed, retired, left disputed; and
`union.py`'s only-pass-1 and only-pass-2 counts (corpus-discover step 3), which measure recall. No rate is a gate.

**Calibration happens between runs:** a few one-off tests (a script removes known scenarios or offsets from a packet and counts what
reviewers catch) improve the skills, with the result in `IMPROVEMENTS.md`. A run does not seed errors or wait on a measured rate.

## 1. Repository layout and sources

```
catalog/<fs>/                 the committed catalog, flat, text only
  README.md                   the entrypoint and living state: format, current as of, state, known gaps, feature registry
  rules.md                    the frozen scope and placement rulings, with version history
  sources.json                sources at pinned versions and the authority; `writers` (section 3, "Writers"); `survey`, the
                              version cut-off and the releases the version survey read
  cases.jsonl                 the cases: one on-disk form a reader must handle per line
  invariants.jsonl            the invariants: one rule every valid image obeys per line, with its break (corpus-invariants)
  writer-recipes.jsonl        operations and writer behaviour that are not on-disk forms, kept for Phase 2 (section 3)
  traces/<tool>.md            what each tool's code does per option: guards, defaults, writes, base layouts (corpus-discover 3b)
  ledger.jsonl                format changes over time, one per line, with what each decides
  variation.tsv               per object, dimension and class: the case or invariant IDs (the completeness table)
  map.tsv                     list, key, cases, not_relevant_reason: every extracted list item to record IDs or a reason
  dups-decided.tsv            a, b, decision: duplicate candidates find-dups.py proposed, as decided
  sources-skipped.tsv         files under the source paths set aside by triage, with the reason
  -- added by Phase 2, absent until it starts --
  observations/               transcripts of official programs run on a recorded OS build
  plan.json                   image plan
  not-covered.md              cases deliberately left out of the plan, with reasonstools/corpus/
  README.md                   setup on a fresh machine, and every tool with what it checks
  requirements.txt            Python packages for every kept script
  common/                     format-independent tools. Queue and assembly: driver.py, merge.py, union.py, packets.py,
                              variation.py, set-open.py. Gates: lint-catalog.py, check-citations.py, check-fix-scope.py,
                              find-dups.py. Recall: follow-includes.py, spec-anchors.py, coverage.py, triage-uncovered.py,
                              unmapped-anchors.py. Versions: change-points.py, checkpoints.py
  <fs>/plugin.py              optional: what the common tools need to know about the format's git trees (releases, include
                              roots, block-I/O patterns); a spec-only format needs none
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
.corpus-work/<fs>/            git-ignored: run plan, briefs, worker outputs and logs, review rounds, driver files, scratch images
  lists/{on-disk,recipe,invariant}/<list>.tsv   extracted lists, regenerated by the extract scripts each run
  ledger-candidates.jsonl     version-dependent items seen during discovery, input to the version survey
```

`catalog/<fs>/` holds only the files listed. Every `.jsonl` file there is sorted by ID. Questions for the user are not committed:
they are answered first, and the answers land in the records, in `rules.md` or in `README.md`.
**What is committed.** A file is committed when it is the product, or when comparing it over time in git is useful: the records,
the map, the variation table and the decisions a rerun must not ask again. A file used only for work (extracted lists, candidates,
briefs, worker output) is regenerated from scratch each run in `.corpus-work/<fs>/` and never committed: the scripts that make it
are committed instead, and the pinned versions in `sources.json` make it reproducible.

**A catalog is a workable product, not a ledger.** Someone opening `catalog/<fs>/` cold reads `README.md` and can start
the next phase from the records without reading any history. `README.md` always describes the catalog as it is now; history is in
git, never in the README (no "Round 3" or "Amendment" sections).

**`README.md`** is the catalog's one living document, and the only prose file besides `rules.md`. Every skill that changes the
catalog updates the sections it owns before it finishes, and rewrites them rather than appending. Sections, in this order:

1. **Format.** One paragraph: what the format is, the authority (`sources.json`), and that the cases are the forms a reader must
   handle. Phase 1 (corpus-discover).
2. **Current as of.** The source versions the catalog covers, as `sources.json` pins them (name and tag per source, the
   specification revision for a document), and the date of the run. Phase 1 is never finished for good: a format gains releases,
   and a later run against newer tags brings the catalog up to date. This line is what "done" means: the catalog is complete for
   these versions. It is written only when the run's checks pass (corpus-pipeline, "Work out the state"); a paused run leaves the
   previous line and says so under Known gaps. Phase 1 (corpus-discover).
3. **State.** Counts as they are now: cases by status and confidence, invariants by area and by expected reader action, objects and
   classes in `variation.tsv`, anchor keys mapped and not-relevant, ledger rows; the `rules.md` version in force (one line, the
   rulings stay in `rules.md`); from Phase 2 on, cases proven and could-not-trigger, and images planned, built and described.
   Each skill rewrites the counts it changes.
4. **Known gaps.** What the catalog does not yet cover for the versions in "Current as of", and for a paused run what is left, in
   enough detail to resume from the repository alone (`.corpus-work/` may be gone). Stated per class, not per record ("21
   superblock cases still one per value", not 21 lines); the detail is in the records' `open` and `notes`. Each skill rewrites what
   it left and removes what it closed.
5. **For the next phase.** Build environments and older writers needed, foreign-creator tools, images to keep before a migrating
   mount, the writer recipes, rules whose behaviour depends on a mount option or setting; the cut-off and the checkpoints from the
   version survey. Phase 1 writes it; Phase 2 removes what it has done.
6. **Features.** The feature registry: one line per case feature prefix (`EXT4-SYMLINK`) and per invariant area (`EXT4-INV-DIR`),
   with the area that owns it and what it covers in a few words. A run that adds a prefix adds its line. No counts and no file list.
7. **See also.** Links to `rules.md`, the glossary and these conventions.

Sections 1 to 5 together stay under about 150 lines; a section that grows past that is listing records instead of classes.
**Which scripts are kept.** Fetch, extractors, the common tools and the plug-in are committed: a later run reruns them on a new
release (extract, diff against `map.tsv`, and the difference is the features with no case yet). Helpers tied to one run stay in
`.corpus-work/`. A format-specific copy of a common tool is not kept: the difference goes into the plug-in. A change to a common tool
is its own unit, tested on the formats already in the repository.

**Kept scripts run on another machine.** No machine paths: source trees come from `${CORPUS_SRC:-$HOME/.cache/corpus-src}`, repository
paths are relative to the repository root, and both are arguments. Each script's header says how to run it and what it needs; every
Python package is in `tools/corpus/requirements.txt`. A script fails with a non-zero exit on anything it cannot do. A script that
checks many records batches its git calls; it never starts one process per record.

**Sources.** Every source is a set of text files at a version, kept outside the repository in
`${CORPUS_SRC:-$HOME/.cache/corpus-src}/<name>/<version>/`. Its `kind` is one of:

- `git`: a git tree at a tag (an open-source driver and its tools). `<name>` is the last part of the repository URL (`linux`,
  `e2fsprogs`), `<version>` the tag. Fetched with history, so the era of a form can be found.
- `archive`: a release older than the project's git history, unpacked as plain files.
- `document`: documents at a published version (specifications, vendor documentation, release notes), converted to plain text by
  the fetch script. A specification's revisions and errata are one source with a `revisions` list.
- `observed`: a closed driver's programs, `{"name": "windows", "kind": "observed", "builds": [], "writers": [...]}`; Phase 2 fills
  `builds` with the OS builds it observes them on.

**The authority.** `sources.json` names one `authority`, the source that decides what the format is when others disagree, with its
class: `reference-implementation` (an open driver's code at its tag), `specification` (a vendor's published specification), or
`reverse-engineered` (no vendor specification: DMG, registry hives, VDI; the best available description, such as a libyal document).
Under a `reverse-engineered` authority a record is `confidence: sourced` only when two independent descriptions state it; otherwise
it is `hypothesis`.

```json
{"authority": {"name": "linux", "class": "reference-implementation"},
 "sources": [
  {"name": "linux", "kind": "git", "repo": "https://git.kernel.org/pub/scm/linux/kernel/git/torvalds/linux.git", "tag": "v7.3",
   "commit": "<filled by fetch-sources.sh>", "paths": ["fs/ext4/", "fs/jbd2/", "include/linux/jbd2.h"],
   "writers": [{"writer": "ext4 driver", "role": "reference-writer", "paths": ["fs/ext4/"]},
               {"writer": "ext4 driver", "role": "reference-reader", "paths": ["fs/ext4/"]},
               {"writer": "ext3 driver", "role": "reference-writer", "paths": ["fs/ext3/"], "until": "v4.3"}]}]}
```

A path that exists only at older tags (a predecessor driver) carries its range (`until`) and is fetched at a tag where it exists.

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

Enumeration passes write provisional keys (`P1-<n>`, `P2-<n>`); `union.py` allocates the IDs (corpus-discover step 3), and
elaboration allocates none. IDs may be renumbered until the catalog's first "Current as of" line is written (section 1; user: "Nothing is
settled"). From then on they are permanent: never renumber, never reuse; a wrong or obsolete record gets `status: retired` and keeps
its ID, and a later run against newer sources only appends.

**Format families.** One catalog per format. A family shares one catalog only when its members are really similar (FAT12, FAT16 and
FAT32 are one catalog if their structures differ only in a few fields). A format keeps its own extensions (ISO 9660 with Joliet, Rock
Ridge and El Torito) unless an extension is large enough to be a format of its own. There are no shared sub-catalogs: a format's
payload is opaque blocks (section 7). A codec is catalogued with the format that uses it; that is the orchestrator's call, which the
user may overrule.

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
  "pointers": ["linux:fs/ext4/inode.c:154 ext4_inode_is_fast_symlink"],
  "notes": "A reader that decides fast-vs-slow from block count == 0 misreads this."
}
```

| Field | Meaning |
|---|---|
| `id`, `area`, `feature` | Identity. `area` is the discovery area that owns the record |
| `scenario` | One line: the on-disk form a reader meets. A case names an on-disk form; an operation is not a case (below) |
| `status` | `hypothesis` (not yet built; every record leaves Phase 1 so, or as `reader-only`), `reader-only` (no writer produces it, or none creates it; built by a field edit), `proven`, `could-not-trigger`, `not-relevant`, `retired`. Phase 2 sets the others |
| `confidence` | How the scenario is known: `observed` (seen on a running system; Phase 2 sets it), `sourced` (a pointed-to source states it), `hypothesis` (inferred: from structure, from a reader's needs, from analogy). All three are welcome in Phase 1; the label just has to be honest |
| `build` | How Phase 2 builds it. `{"by": "writer", "writer", "options", "era", "how"}`: the writer as `sources.json` `writers` spells it, its options (elements free: strings or objects, as the writer takes them), its era (`latest`, or `older:<writer> <release or era>` when the latest no longer writes it), and the steps in prose. Or `{"by": "field-edit", "base": "<case ID or 'fresh image'>", "edits": [{"structure", "field", "offset", "size", "value"}], "checksum": "recompute" or "leave-stale", "how"}`, with `checksum` when the edited structure has one. A field edit's offsets and sizes are exact and pointed to a layout table or struct: Phase 2 cannot guess them. When several writers or options reach the same form, `build` is a list of such recipes: a second option adds a recipe, not a case |
| `requires` / `excludes` | Packed by script in Phase 2. Each entry is a format option `{"option": "<tool>:<option>", "value": "<value>"}` with the key from a recipe list (`.corpus-work/<fs>/lists/recipe/`), a mount option `{"mount": "<option>"}`, or a case of the same catalog `{"case": "<CASE-ID>"}`. Never free text, never another format's case. A build route may carry its own `requires` / `excludes`, which replace the case's for that route: the case's own lists describe the default route, which Phase 2 packs by; a route that reaches the form another way (the feature set later by a tune tool, so off at creation) states its own (user, 2026-12-11) |
| `expected` | What the reference reader and checker do, in the fixed vocabulary, plus prose: `{"reader": "<action>", "checker": "<action>", "logical_effect": "<prose>"}`. Reader actions: `reads-as-valid`, `refuse-mount`, `mount-ro-only`, `error-on-access`, `remount-ro`, `warn-continue`, `uses-redundant-copy`, `refuses-attach`, `attaches-read-only`, `read-range-fails`, `not-detected`, `unobserved`. Checker actions: `no-change`, `fix-no-loss`, `fix-discards-data`, `report-only`, `abort`, `not-detected`, `unobserved`. Soft in Phase 1: use `unobserved` when the sources do not say. Phase 2 puts what it observed in `expected.observed` (an object); Phase 1 never writes it. Timestamps in `logical_effect` are raw, as stored |
| `files` | Only when the image is more than one file: `[{"role": "image"}, {"role": "parent", "case": "VHDX-DIFF-001"}]`. Roles: `image`, `descriptor`, `extent`, `parent`, `log`, `journal`, or one the format names. Absent means one file, role `image` |
| `device` | Only when where a structure sits depends on the device: `{"sector_size": 4096, "length": "<bytes, or 'grown by 1 MiB after creation'>"}` |
| `reader_parameters` | Choices a reader makes that change the expected result: `{"oem_code_page": "cp437"}`, `{"prefer": "rock-ridge"}` |
| `lookup` | Lookup vectors where name matching is the point: `[{"name": "README.TXT", "opens": "subject"}, {"name": "readme.txt", "absent": true}]` |
| `variants` | Volume-wide settings for which every listed value must appear in some image: `[{"setting": "directory hash signedness", "values": ["signed", "unsigned"]}]` |
| `applies_to` | Kinds of object the case can sit on; do not create one case per kind |
| `interacts_with` | Cases whose form or reading logic changes in combination (a shared field or space). Mirrored by script |
| `supersedes` / `superseded_by` | One ID each: a past form and the form that replaced it; the newer `supersedes` the older. Both get built. Mirrored by script. A **past form** is a record with `superseded_by` set or a `build.era` starting `older:` |
| `pointers` | Where the scenario comes from: a lead for Phase 2 and the reviewer, not a proof; `check-citations.py` checks only that it exists. Each is one word, then free text (the symbol): `[source:]path:line[-line][@tag]` (the source name from `sources.json` when the path is ambiguous; `@tag` for a past form at an older tag), a spec section `<source> <section-number>` (a numbered heading of that source's text), a commit, or an anchor key. Paths with spaces are not supported. Empty only for `confidence: hypothesis`, which may point at the structure it reasons from |
| `retired_reason`, `moved_to` | For `retired`: `wrong`, `duplicate` (`moved_to` the record kept, of the same kind), `out-of-scope` (outside section 7 or `rules.md`; an operation moved to `writer-recipes.jsonl` names the recipe in `moved_to`), `moved-to-invariant` (a case; `moved_to` the invariant), `moved-to-case` (an invariant; `moved_to` the case). Never for lack of a writer |
| `notes` | Prose: rationale, history, the release that introduced it, what a reader gets wrong |
| `open` | Only while something is unresolved: `[{"question": "<text>", "kind": "user" or "dispute", "unit": "<unit that raised it>"}]`, written by `set-open.py`. Removed when answered; no "Current as of" line is written while any record has one |

Phase 2 writes `trigger`, `proof`, `producible_by` and `expected.observed` into the same record. Everything a later phase needs is in
the record, never only in a worker's reply or a message to the user.

**What the lint leaves open.** `lint-catalog.py` does not check `requires` option keys against the anchor lists, does not restrict
`files` roles or the shape of `build.options` elements, and treats an invariant's `expected.reader[].path` as optional. A stub's
anchor keys go in `anchors` (the lint also accepts `anchor_keys`). `variation.tsv` separates IDs with commas (the lint also accepts
`;` and spaces).

**A case names an on-disk form.** An operation (resize, compact, convert, mirror) or writer behaviour not visible on disk goes to
`writer-recipes.jsonl` (`{"id": "<FS>-R-<NNN>", "what", "writer", "options", "pointers", "forms": ["<case IDs it produces>"]}`); the
forms it leaves on disk are cases.

### Writers

`writers` in `sources.json` is a ranked set, with a role per entry:

| Role | What it is | What it decides |
|---|---|---|
| `reference-writer` | The format's own driver and official tools, and predecessor drivers of the same format (ext3 up to v4.3 for ext4). For a format with no origin (MBR), the most widely used writer | its forms are cases; its era is what `build.era` names |
| `common-writer` | A peer writer whose forms a reader will meet (another OS's driver, an independent formatter, the only writer of an extension) | its forms are cases; it never sets authority |
| `reference-reader` | The reader whose behaviour decides where a form nobody writes goes: the format's own driver, or for a read-only format (SquashFS) the kernel reader | placement (below) |
| `foreign-creator` | A tool outside the format's own that creates a form a reference writer then maintains (`quotacheck` creating quota files the kernel updates) | the starting file of a `reader-only` case |

An open secondary implementation (a Linux driver of a Windows format, libyal) is a useful pointer, never the authority. A debugging
tool (debugfs, xfs_db, a format's repair shell) is never a writer, whichever command is used: it is a build method, like a field
edit (user, 2026-12-08: "Maybe debugfs is a horrible writer"). A form only a debugging tool makes counts as "no writer produces it"
and is placed by the table below. An environment variable or configuration file of a writer counts as
an option of it. Outside open-source implementations the work is best effort: discover the cases, build the images, observe.

**The writers**, `writers` in `catalog/<fs>/sources.json`, are few and written by one worker (corpus-discover step 2b), no script.
One object per entry with keys `writer option role era pointer`, and optionally `via` (prose: how the writer reaches the format,
for example through a library), `paths` (the writer's source paths) and `until` (the last release that has a predecessor writer): one per writer (empty `option`), plus an option row only where a form needs an older writer or
an option from a specific era. `era` is coarse: the first release or format version that has it, enough to choose a build
environment; formats without release tags use the on-disk format version (`format-version:4.0`). Records spell writers as the list
does; `lint-catalog.py` checks the header and that every writer a build recipe names is in it.

### Where a form goes

| What the programs in scope do with the form | Where it goes |
|---|---|
| A reference or common writer produces it | a case, built by that writer (if the reference reader refuses it, that is also an invariant lead) |
| A `foreign-creator` creates it and a reference writer maintains it | a case, `reader-only` for its creation, built from a starting file made by the foreign tool or a field edit |
| No writer produces it; the reference reader or checker refuses or repairs it | an invariant (corpus-invariants) |
| No writer produces it; the reference reader reads it as valid | a case, `reader-only`, built by a field edit |
| Wrong, a duplicate, outside scope, or an operation | retired, with `retired_reason` and `moved_to` |

Retire a form only when no reader could meet it. "No writer produces it" is never a reason: decide by the table.

How to read the table when the programs disagree (user, 2026-12-08, ext4 questions):

- **The checker decides against the reader.** No writer produces the form, the reference reader accepts it, the checker refuses or
  repairs it: an invariant. The reader's leniency is a fact in `notes`, not a behaviour to test.
- **Failure further down the stack counts.** No writer produces the form and nothing in the format's own code checks it, but it can
  only fail below the format (a write past the end of the device): an invariant, by transitivity. Do not fetch more sources to prove
  the lower layer fails.
- **Tolerated by both means tolerated.** The reference reader and the checker both accept the form (a reserved bit both ignore, a
  field of another OS's layout, a size at the format's own limit): a case. The expected result is that the reader accepts it, as the
  reference reader does.
- **A limit of the host's API is not a refusal.** A system-call or library limit (a getxattr buffer cap) that stops a caller from
  reading a value the reference reader accepts on disk is not the reader refusing the form.
- **Reserved field groups follow the same split.** One record per field group, never per bit or value: a case where reader and
  checker ignore non-zero bytes, an invariant where either refuses or repairs them.
- **Spec-only formats.** The spec's words stand in for the programs: "must be ignored" on read is tolerated (a case); "must be" with
  no read rule, and no writer that produces anything else, is an invariant.
- Stay strict: these readings place a form that is already in the catalog. They are not a reason to enumerate new forms.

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
  changes tool behaviour) is out of scope.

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
  and a note saying what it is inferred from.
- **Label honestly.** `confidence` says how the scenario is known. Something remembered rather than read is `hypothesis`, never
  `sourced`. A pointer must exist (`check-citations.py`).
- **Exact where Phase 2 runs it as written.** Field-edit offsets, sizes and checksum handling, option keys and values, and the files
  an image consists of. Everything else may be approximate and says so in prose.
- **Workers stop rather than invent structure.** A worker that cannot find an offset or an option a build needs writes the scenario
  anyway and names what is missing in `notes`; it does not make up an offset.
- **Scripts fail loudly.** Every script exits non-zero on anything it cannot do: a missing source file, a structure it cannot parse, a
  count that disagrees with its self-check. It never prints an empty result in place of an error. The one explicit absence is an
  extractor's "not present at <tag>" row for an input it declares as required only from a later tag.
- **Anchor lists come from scripts.** Never retype a flag list from memory. Every anchor row has a `key` column holding the full
  `item|group|value` (empty parts allowed), and the maps and every check join on it. Only the on-disk lists must have
  every key mapped to a case or set aside with a reason; the recipe lists are recall hints and build-recipe vocabulary.
- **Source coverage is a recall aid, not the measure of completeness** (the variation table is: see the top of this file).
  `coverage.py` (corpus-discover step 8) finds structures and meanings not yet listed; every file is triaged once, with set-aside
  reasons in `sources-skipped.tsv`.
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

Naming a format implies this scope. The pilot (corpus-discover step 2c) only adds format-specific exceptions, each a user decision
recorded in `rules.md`.

1. **In:** every on-disk form a reader can meet in an image of the format, whoever wrote it: the reference driver and tools,
   predecessor drivers of the same format, and common (peer) writers; and crash, interrupted-operation and corrupt states.
2. **In:** volumes migrated or converted from an older version of the same format.
3. **Out:** any other format that wraps or carries this one (qcow2, e2image, Android sparse, a container holding a filesystem). Each
   is its own run. A format's payload is opaque blocks: a VHDX holding NTFS, or an ext4 file that is itself a VHDX, is catalogued for
   its own structures only. A container is just a container: no case or invariant depends on what the payload holds (a filesystem,
   an image file, any bytes), and no record names another catalog's IDs. Catalogs never reference each other.
4. **Out as cases:** writer behaviour a reader cannot observe on disk (allocation policy, ordering, timing) and operations (resize,
   compact, convert). They go to `writer-recipes.jsonl` for Phase 2.
5. **Cases come from on-disk meaning** (section 3); tool, mount and configuration options are build recipes, and options with no
   on-disk effect are out of scope.
6. **Reserved or unused fields:** one invariant per field group (what the reference reader and checker do with non-zero bytes there),
   never a case per field or per value.
7. **Time:** from the first release that could write the format to the pinned latest. That is the default cut-off; a later one is a
   user decision made at pre-flight.
8. **Anything else** is a question for the user, asked at once; the records it touches note the question until it is answered.
