# Corpus conventions

Shared by all `corpus-*` skills. `<fs>` is the lowercase filesystem name (`ext4`, `btrfs`, `xfs`, `ntfs`, ...), `<FS>` its uppercase
form in IDs.

## Contents

0. Roles: orchestrator, workers and reviewers
1. Repository layout
2. IDs
3. The case record
4. Script contracts (trigger, proof)
5. Rules that keep agent work honest
6. Fitting in with the existing dataset

## 0. Roles: orchestrator, workers and reviewers

Every `corpus-*` skill runs as an orchestrator with workers. This is how the skills are meant to work, not an optimisation. The source
material is large and the corpus is large; a single context that reads kernel source, debugs scripts and then merges hundreds of cases
runs out of room exactly when the merge needs it.

**The orchestrator** is the session that loaded the skill. It:

- reads the skill and these conventions, and records decisions (scope, cut-off, budgets) in the repository
- keeps the run's state file, `.corpus-work/<fs>/STATE.md` (below), so the run can pause and resume
- splits the work into units and writes one brief per unit
- dispatches workers, in parallel where units are independent
- runs the review rounds below after every step that writes records
- merges worker output files with a script, and runs the mechanical checks (unmapped anchors, constraint checks, proof exit codes)
- asks the user the questions only a person decides, and writes the report

The orchestrator does **not** fetch or read driver source, parse dumps, write or debug extraction scripts, write triggers or proofs, or
build images itself. If it notices itself doing one of those, that is a unit it should have handed to a worker. Reading a worker's
summary, a merged file's line count or a check script's output is fine; reading the raw material a worker was given is not.

**A worker** is a subagent with one bounded unit. It gets a brief and only the inputs that unit needs. It writes its result to the
files the brief names, in the format the brief names, and returns one summary at the end, of a few lines: what it wrote, counts, and
what it could not do. It does not return the content itself; the orchestrator reads files, not replies. After that one summary it
writes an empty `DONE` file in its folder and stops; it does not send the summary again. The orchestrator ignores any further report
from a unit with `DONE`. A worker:

- writes only inside its own folder, `.corpus-work/<fs>/<step>/<unit>/`, and never deletes or rewrites a file it did not create in
  this unit. Its temporary files go in `<unit>/tmp/`, never in `$TEMP`, `/tmp` or any other shared place, where another worker's
  files look like stale ones. A stale file it finds elsewhere is reported in its summary, not removed;
- runs nothing that needs elevation or an interactive answer (an administrator prompt, a `sudo` password, a confirmation
  dialog): those land on the user's screen. Such a step is reported, not attempted;
- appends to `log.md` as it works, not at the end: each file and line range it reads, each command it runs. Its context may be
  compacted mid-unit, and a log rebuilt from memory cannot back the coverage check;
- stops rather than guesses. When it runs out of time, tools or sources, it reports the unit `incomplete` with what is missing, and
  writes no row it did not derive (section 5). A guess found later counts as a failed unit, and the unit is redone.

**Working material is not committed.** Briefs, worker outputs, worker logs and review results live in `.corpus-work/<fs>/`, which is
git-ignored:

```
.corpus-work/<fs>/briefs/<step>-<unit>.md         one brief per unit
.corpus-work/<fs>/<step>/<unit>/out.jsonl         the unit's output, merged by script into the catalog files
.corpus-work/<fs>/<step>/<unit>/log.md            the worker's notes, appended as it works: files read, what it tried, what it could not do
.corpus-work/<fs>/<step>/<unit>/tmp/              the worker's temporary files
.corpus-work/<fs>/<step>/<unit>/DONE               written once the worker has sent its summary
.corpus-work/<fs>/STATE.md                        the orchestrator's state file (below)
.corpus-work/<fs>/<step>/review/<batch>.jsonl     review verdicts (below)
```

Text every brief repeats is in [brief-template.md](brief-template.md); copy it into each brief and add the unit's own part: the goal;
the exact inputs (source paths at their tags, anchor-list slice, case IDs); the output file and its format, with one example record;
and what "done" means for the unit.

**Merges are scripts, and they can be resumed.** A merge applies each operation once, by record ID, logs what it applied, and on a
rerun skips what is already in. Before merging a unit, it checks that the unit's output holds the number of records its log reports,
so a missing or truncated file stops the merge instead of passing as "no findings". Only one merge runs at a time: a merge takes a
lock file, `.corpus-work/<fs>/merge.lock`, and stops if another holds it. It writes a catalog file to a temporary file beside it and
replaces the original, retrying the replace for a few seconds: on Windows the replace fails while another process (a worker reading
the file, a virus scanner, an indexer) has it open.

**Models and parallelism: one large-model orchestrator, many small workers.** The orchestrator is the one session on the large
model (Opus). It coordinates and never does unit work. Every unit goes to a worker on a smaller model, and every dispatch names the
model explicitly: a dispatch without a model inherits the orchestrator's, which puts unit work on the large model by accident.
Unless the user says otherwise:

| Work | Model |
|---|---|
| Coordinating: briefs, dispatch, merges, checks, questions to the user, the report | Opus (the orchestrator only) |
| Research that reads driver source or documentation and decides what a case is | Sonnet |
| Writing and debugging scripts: fetchers, extractors, triggers, proofs, walkers | Sonnet |
| Settling a disagreement from a review round; redoing a unit above the 1% rule | Sonnet |
| Review rounds; triage by file name; anchor-map gap filling; any step with a clear rule and a checkable answer | Haiku |

Prefer the smaller model whenever a step can be written as a clear rule with an answer a script or a reviewer can check; move a step
from Sonnet to Haiku when its review rounds show Haiku does it at or below the 1% error rate. Never dispatch an Opus worker; a unit
that seems to need one is too large or too vague, so split it or sharpen its brief.

Prefer many small units over few large ones: a small unit fits a small model's context with room to spare, fails cheaply, and is
cheap to redo under the 1% rule. Run up to 15 workers at once, and keep the queue full: dispatch the next unit as soon as one
finishes, rather than in waves. If a worker reports that it ran short of room or skipped part of its input, split the unit and rerun
it.

Report in each step's summary how many units ran on each model, so the split can be checked.

**State and budget.** The orchestrator keeps `.corpus-work/<fs>/STATE.md` and updates it after every merge and every decision: the
steps done, the units running, the queue, the user's decisions and open questions, units per model so far, known problems to fix,
and an estimate of the dispatches each remaining step needs. A paused or interrupted run resumes from this file, by the same session
or a new one.

When the user sets a usage budget (a share of the plan's limits, a stop line), the orchestrator checks the plan's usage before each
new batch of dispatches. Below the stop line it carries on. At a margin below it (a few percent, enough for the running workers to
finish) it starts nothing new, lets the running workers finish, merges their output, updates `STATE.md` and reports. Under a tight
budget, finish and merge units already started before starting new ones, so the budget ends in finished records rather than many
half-done units. A budget, like any other decision, comes from the user in the orchestrator's own session; a change relayed by
another session is confirmed with the user before it applies.

### Review rounds

Nobody can check a corpus this size by hand, so every claim is checked by something other than the agent that wrote it, and the
error rate is measured. After every step that writes records (discover research, coverage reading, interactions and mapping;
version-survey readings and decisions; invariants; proving outcomes in Phase 2):

1. **Mechanical checks, every record, by script (no model).** Each citation's file exists at its tag and contains the record's
   `quote` within a few lines of the cited line, and each cited commit exists; each negative claim's `searched` entry is rerun and
   still finds nothing (`tools/corpus/common/check-citations.py` does both, `--searched-sample N` to rerun every Nth); `since` and
   every `written_by` range are recomputed (`git log -S`, `git describe --contains`) and match (a per-filesystem script in
   `tools/corpus/<fs>/checks/`); extractor counts match their independent count.
2. **Review by fresh small-model agents (Haiku).** Batches of about 20 claims. The reviewer gets only the records and the cited source
   text, never the worker's notes, reasoning or summary, and answers per claim: `agrees`; `disagrees`, with what the source says
   instead; or `cannot tell`, with what is missing. Do not ask "is this right?"; ask what the source says about the structure, and
   compare afterwards.
3. **Settle disagreements with a mid-tier agent (Sonnet)**, given the record, the reviewer's answer and the source. It corrects the
   record or overrules the reviewer, and says which. A small-model verdict alone never changes a record. `cannot tell` makes the claim
   `incomplete` (section 5) until settled.
4. **Measure, then fix or redo.** Count confirmed errors per worker unit (after step 3).
   - At or below 1% of the unit's claims: fix the flagged records.
   - Above 1%: a fresh worker redoes the whole unit from the same brief, without seeing the first output. A script diffs the two
     claim by claim. Claims that agree stand; claims that differ go to step 3 with both versions and the source. If the redo agrees
     with the corrected first version, the first worker's errors were isolated and the unit is done. If the two differ widely, the
     brief or the step is at fault: report it as a skill issue instead of trying a third time.
   - Record per round: claims checked, agreed, corrected, `cannot tell`, the path taken, and the agreement rate of any redo. The
     round counts go in the report.

The orchestrator never settles a disagreement by reading the source itself; it dispatches an agent to look.

Each skill has a "Workers" section naming its units. Those are the default split; a finer split is fine, a coarser one is not.

## 1. Repository layout

```
catalog/<fs>/                 the committed result: structured files and one short report, text only
  sources.json                the sources read, and the official writers (below)
  anchors/                    anchor lists extracted by script: one TSV per list (feature-flags.tsv, inode-flags.tsv, ...)
  anchor-map.tsv              anchor item -> case IDs, or "not-relevant" + reason. The coverage lookup: is this driver feature tested?
  cases.jsonl                 one case record per line, sorted by ID
  invariants.jsonl            failure cases: one rule per line, with how to break it and what the official programs do (corpus-invariants)
  invariants/                 the lists invariants are checked against (checker problem codes, driver check sites)
  ledger-candidates.jsonl     version-dependent items seen during research, input to the version survey
  checkpoints.json            the cut-off and the releases read by the version survey
  ledger.jsonl                version ledger, one change per line
  sources-skipped.tsv         files under the source paths set aside, with the reason
  observations/               transcripts of official programs run on a recorded OS build, cited like source files (closed drivers)
  report.md                   short: counts, drivers and builds needed, rules and decisions applied, notes for Phase 2
  plan.json                   image plan (Phase 2)
  not-covered.md              proven cases deliberately left out of the plan, with reasons (Phase 2)
tools/corpus/
  README.md                   setup on a fresh machine: what to install, how to fetch, how to run the checks
  requirements.txt            Python packages for every kept script
  common/                     filesystem-independent checks (lint-catalog.py, check-citations.py, ...)
  <fs>/fetch-sources.sh       fetches every source into the cache below, records resolved commits
  <fs>/anchors/               the scripts that extract the anchor lists
  <fs>/invariants/            the scripts that extract the invariant lists
  <fs>/checks/                filesystem-specific checks (coverage, ledger, references)
  <fs>/env/                   sets up the proving and build environment (environments.md)
  <fs>/triggers/<CASE-ID>.sh  how to make the driver produce the case
  <fs>/proofs/<CASE-ID>.sh    how to show the case is present in an image
  <fs>/recipes/<image>.sh     generated: assembles triggers into one image
  <fs>/walker/                the mounted walker (logical manifest)
dataset/<fs>/
  <image>.<ext>               the image (Git LFS)
  <image>.build.json          build record: recipe, driver and tool versions, format command, SHA-256, manipulations
  <image>.logical.jsonl       logical manifest, from the mounted walker
  <image>.physical.jsonl      physical manifest, from the offline dumper
  <image>.evidence.json       proof result per planned case
  manifest.json               the provider inventory the existing loader expects (see section 6)
.corpus-work/<fs>/            git-ignored: briefs, worker outputs and logs, review rounds, merge plumbing, scratch images and dumps
```

`catalog/<fs>/` holds only the files listed; a Done check in each skill says so. The committed output must be enough for two uses:
building images and writing parser tests from the records, and finding out later whether a given feature of the official driver is
covered (`anchors/` plus `anchor-map.tsv`). Questions for the user are not committed: they are answered first, and the answers land
in the records or in `report.md`.

**Which scripts are kept.** Fetch, extractors and checks are committed: a later run reruns them on a new release (extract, diff
against `anchor-map.tsv`, and the difference is the features with no case yet) and they guard the catalog when anyone edits it.
Merge, apply, normalise, packet and lookup helpers are tied to one run's worker output; they stay in `.corpus-work/`.

**Kept scripts run on another machine.** No machine paths: source trees come from `${CORPUS_SRC:-$HOME/.cache/corpus-src}`, repository
paths are relative to the repository root, and both are arguments. Each script's header says how to run it and what it needs
(operating system, packages, libraries); every Python package is in `tools/corpus/requirements.txt`, and `tools/corpus/README.md`
says how to set up a fresh machine. A script fails with a non-zero exit on anything it cannot do (section 5). A script that rewrites a
file writes a temporary file beside it and replaces the original, retrying the replace briefly when it fails (on Windows a replace
fails while another process has the file open).

**Sources.** Every source is a set of text files at a version, kept outside the repository in
`${CORPUS_SRC:-$HOME/.cache/corpus-src}/<name>/<version>/`, never in a session's temporary folder. Three kinds:

- **A git tree at a tag** (an open-source driver and its tools). `<name>` is the last part of the repository URL (`linux`,
  `e2fsprogs`), `<version>` the tag. Fetched with full history, because `since` is found from it.
- **A release archive** (a release published as a tarball, or a release older than the project's git history), unpacked as plain
  files. `<version>` is the release.
- **Documents at a published version** (specifications, vendor documentation, release notes of a closed driver), converted to
  plain text by the fetch script, one file per document. `<version>` is the document's own revision or date. A specification's
  published revisions and its errata are one source, not several: one entry with a `revisions` list (each revision or erratum with
  its version or date), each fetched to its own `<name>/<version>/` folder. Cite the revision that states the claim; an erratum supersedes the text it corrects,
  and the revision history dates each change, which is how `since` is found without code history.

**History has a start.** A git history often begins later than the project: Linux's starts at v2.6.12-rc2 (commit 1da177e4c3f4),
and a project moved from CVS or Subversion may have imported only part of its past. Each git source records `history_from`, the
first release its history covers. A symbol already present in the first commit was introduced at or before that release, not in it.
When the cut-off is older than `history_from`, the releases in between come in as release archives, and `since` and the version
survey search those (below).

```json
{"name": "linux", "kind": "git", "repo": "https://git.kernel.org/pub/scm/linux/kernel/git/torvalds/linux.git", "tag": "v7.3",
 "commit": "<filled by fetch-sources.sh>", "paths": ["fs/ext4/", "fs/jbd2/", "include/linux/jbd2.h"],
 "writers": ["ext4 driver (fs/ext4/)", "ext3 driver (fs/ext3/, removed in v4.3)"]}
{"name": "ms-fscc", "kind": "document", "url": "https://learn.microsoft.com/...", "version": "<revision or date>",
 "sha256": "<filled by fetch-sources.sh>", "paths": ["ms-fscc.txt"], "writers": []}
```

`writers` names the official writers in that source (section 3, "Writers"). For a closed driver they are listed by program in
their own entry, each cited to the documentation that names it, for example `{"name": "windows", "kind": "observed", "builds": [],
"writers": ["ntfs.sys", "format.com", "chkdsk.exe"]}`. `builds` stays empty in Phase 1; Phase 2 fills it with the recorded OS
builds of the VMs it observes them on.

**Observations.** What a closed driver does can only be seen by running it. A transcript of an official program run on a recorded
OS build (the command, the full output, the build number, the date) is committed in `catalog/<fs>/observations/<name>.txt` and cited
like a source file, with line and quote. It is a source, not a proof: proving a case is still Phase 2.

**Never the machine the session runs on.** Observations are taken only in a VM or other environment with a recorded OS build
(`environments.md`), from Phase 2 on. The machine running the session is not a source: its OS build, installed features, module and
help versions are unrecorded and differ from the next contributor's, and running official programs on it has side effects (an
elevation prompt, a mounted disk). Phase 1 therefore reads published documents only, for a closed driver as for any other. Nothing
on the session's machine is run, queried or read as evidence: no vendor tool, cmdlet, `Get-Help` text, registry key, system header
or SDK file. A header or tool reference comes from a published, versioned download or page. A claim that only running the program
could settle goes in the record's `observe` list (section 3). What a closed driver does beyond its documents is best effort:
Phase 2 observes what it can on a recorded OS build, and what stays unobserved is listed in the report, not treated as a gap.

Phases 1 and 2 read only `catalog/` and `tools/`, so a checkout without the LFS image content is enough for them.

## 2. IDs

- Feature: `<FS>-<FEATURE>`, e.g. `EXT4-EXTENTS`.
- Case: `<FS>-<FEATURE>-<NNN>`, e.g. `EXT4-EXTENTS-003`. Three digits, allocated in order within the feature.
- Invariant: `<FS>-INV-<AREA>-<NNN>`.
- Ledger row: `<FS>-V-<NNN>`.

IDs are permanent. Never renumber, never reuse. A wrong or obsolete case gets `status: retired` and keeps its ID, because plans,
recipes, manifests and parser deviation lists all point at IDs and may live in other repositories.

To allocate a new ID, take the highest existing number in that feature (including retired ones) and add one.

## 3. The case record

One JSON object per line in `cases.jsonl`:

```json
{
  "id": "EXT4-SYMLINK-004",
  "feature": "EXT4-SYMLINK",
  "name": "Fast symlink that also owns an external xattr block",
  "status": "proven",
  "basis": "observed",
  "source": [{"ref": "fs/ext4/inode.c:154 ext4_inode_is_fast_symlink", "at": "v7.3",
              "quote": "int ea_blocks = EXT4_I(inode)->i_file_acl ?"}],
  "searched": [],
  "since": "<= v2.6.28",
  "version_signal": "none",
  "written_by": [{"from": "<= v2.6.28", "to": null, "writer": "ext4 driver", "option": null}],
  "supersedes": null,
  "superseded_by": null,
  "applies_to": ["symlink"],
  "interacts_with": ["EXT4-SYMLINK-001", "EXT4-XATTR-002"],
  "producible_by": "latest-driver",
  "requires": [{"option": "mkfs.ext4:-I", "value": "128"}],
  "excludes": [{"option": "mkfs.ext4:-O", "value": "inline_data"}],
  "variants": [],
  "trigger": "tools/corpus/ext4/triggers/EXT4-SYMLINK-004.sh",
  "proof": "tools/corpus/ext4/proofs/EXT4-SYMLINK-004.sh",
  "logical_effect": "readlink returns the short target; one xattr trusted.big",
  "incomplete": [],
  "notes": "A reader that decides fast-vs-slow from block count == 0 misreads this."
}
```

| Field | Meaning |
|---|---|
| `status` | `hypothesis` (found and cited, not yet produced on disk; proving it is Phase 2), `reader-only` (no official writer produces it, the official driver reads it as valid; see "Where a form goes"), `proven`, `could-not-trigger`, `not-relevant`, `retired`. Anything but `proven` carries a reason in `notes` |
| `retired_reason`, `moved_to` | For `retired` only. The reason is one of `wrong` (the source does not support it), `duplicate` (`moved_to` names the case kept), `out-of-scope` (every writer of the form predates the cut-off), `moved-to-invariant` (`moved_to` names the invariant) |
| `producible_by` | Filled in Phase 2. How an image with this case can be made, as established by proving it: `latest-driver`, `latest-tools-option` (name the option), `older-driver` (name the version), `format-tools-only` (e.g. `debugfs`, name the command), `none` (only by editing bytes). Required for `proven` and `could-not-trigger`. A `reader-only` case is built by a field edit, like an invariant break |
| `basis` | `specified` (the format documentation says so) or `observed` (seen in driver behaviour or source only) |
| `source` | Citations a second reader can open: `{"ref": "<path>:<line> <symbol>", "at": "<tag>", "quote": "<short verbatim text at that line>"}`, the path inside a source from `sources.json` (a file in a git tree, a document's text file, or `catalog/<fs>/observations/<name>.txt`), so a script can confirm it (section 0, review rounds). `at` is the tag, the document version, or the OS build. A commit is cited as `{"ref": "<sha> <subject>", "at": "<first release containing it>"}`. Never a directory, never only a function name |
| `searched` | For every negative claim in the record ("never written", "no release does X", "not detected"): the search that shows it, `{"pattern": "EXT4_FOO\|ext4_foo", "tree": "linux", "at": "v3.16", "paths": ["fs/ext4/"], "result": "no match"}`. `check-citations.py` reruns it as `git grep -E <pattern> <at> -- <paths>`, or as a search of the document's text files. `tree` is the source's cache folder (`linux`, `e2fsprogs`, `ms-fscc`). For a closed driver, a claim that it does not do something is backed by a committed observation instead |
| `since` | The first release of an official writer that produces the form (see "Writers"). The release that only defines or reads it goes in `notes`. Versions are mainline release tags for kernels and upstream release tags for tools; stable and distribution branches are out of scope. Found mechanically where source history exists: the first commit that makes the writer produce the form (`git log -S'<SYMBOL>' --reverse`, which searches content and so survives renamed files) and the first release containing it (`git describe --contains`). When the form is already in the first commit of the git history, `since` is `"<= <history_from>"`, unless the cut-off is older:
then the release archives between the cut-off and `history_from` are searched for the symbol, oldest first, and `since` is the first
archive that has it (each archive searched is recorded in `searched`). For closed drivers, which have no history to search: the first OS build whose dated documentation describes the form, or on which a committed observation shows an official writer producing it; the version survey's checkpoints are then OS builds. If the form is older than the cut-off, write `"<= <cut-off>"` |
| `written_by` | List of ranges in which an official writer produces the form: `{"from", "to", "writer", "option"}`. `to` is null while the latest still writes it; `option` names the option the latest needs, if any. Required on every live case; usually one range, whose `from` equals `since`. Two separate periods, or two writers with different paths, are two ranges. Same citation rule as `since` |
| `supersedes` / `superseded_by` | Links between a past form and the form that replaced it, in the English sense: the newer form `supersedes` the older, and the older is `superseded_by` the newer. When code says "in the past we did X" (a compatibility branch, a legacy flag, a fallback for old volumes), record two cases: the past form X, with its last `written_by` range ending at the last version that wrote it, and the current form. Both get tested |
| `version_signal` | How it is recorded on disk: `version-number`, `flag:compat`, `flag:ro_compat`, `flag:incompat`, `structure-version`, `none` |
| `applies_to` | Kinds of object the case can sit on. Used by the plan's placement rule; do not create one case per kind |
| `interacts_with` | Other cases whose on-disk form or reading logic changes in combination. Only for real interactions (a shared field or space) |
| `requires` / `excludes` | Machine-readable, because Phase 2 packs images from them by script. Each entry is either a format option, `{"option": "<tool>:<option>", "value": "<value>"}` with the option key taken from the tool-options anchor list (`mkfs.ext4:-O` with value `bigalloc`, or `^bigalloc` for off), a mount option `{"mount": "<option>"}`, or another case `{"case": "<CASE-ID>"}`. Never free text; a condition that is not an option (a file larger than the inode can hold) belongs in `trigger` |
| `variants` | Volume-wide settings for which *every* listed value must appear in some image, e.g. `[{"setting": "directory hash signedness", "values": ["signed", "unsigned"]}]`. Use it when the point of the case is that a reader handles each value; one image per value follows in Phase 2 |
| `logical_effect` | What a correct reader should expose |
| `observe` | Closed drivers only. Claims the documents cannot settle and only running the official program could: `[{"field": "driver[0]", "what": "does the driver refuse to attach a VHDX whose log GUID is set but whose log is empty"}]`. Best effort: not a gap, does not block Done; Phase 2 observes what it can on a recorded OS build and moves each observed answer into the field, with the observation as its citation. A driver or checker entry waiting on one has the action `unobserved` |
| `incomplete` | What could not be established yet: `[{"field": "written_by", "missing": "kernel/user.c is not in the sources; reported for adding"}]`. Empty when the record is finished. Every phase ends with this empty on every record, or each entry raised as a question for the user (section 5) |

**Everything a later phase needs is in the record.** If a case needs two images, depends on an unverified claim, or must be revisited
in another phase, that goes in a field or in `notes`, never only in a worker's reply or the orchestrator's message to the user. Phase 2
reads `cases.jsonl` and nothing else from Phase 1.

### Writers

A **writer** is an official program that produces the form in normal use: the filesystem's own driver, and the official user-space
tools for that filesystem. For ext4 that is the kernel's ext4 driver (with the in-tree ext3 driver up to its removal in v4.3, for
volumes the ext4 driver reads) and e2fsprogs (mke2fs, tune2fs, resize2fs, e2fsck, fuse2fs, debugfs and the rest). The writers are
listed in `sources.json`, with the commands that count for a tool that also edits fields.

**A debugging tool is a writer for the commands that build structures** through the tool's own library code: for debugfs, creating
files, directories, links and special files (`write`, `mkdir`, `symlink`, `mknod`, `ln`, ...) and writing journal transactions
(`journal_open`, `journal_write`, `journal_close`, `journal_run`). People do run these tools, so their forms will be met, and they
can produce forms no other writer does. Its commands that set bytes or fields the user names are field edits, below. These are not
writers:

- out-of-tree and other-OS drivers and tools (the Hurd, Lustre, BSD or Windows drivers, DiscUtils itself). Many programs can write a
  filesystem; the corpus targets what the official driver writes and reads.
- a manual field edit (`debugfs set_super_value`, `set_inode_field`, `set_bg`, `modify_inode`, `feature`, `zap_block`). That is
  how Phase 2 makes invariant breaks and `reader-only` cases.

An environment variable or configuration file of an official tool counts as an option of it (`E2FSCK_CONFIG`).

### Where a form goes

| What the official programs do with the form | Where it goes |
|---|---|
| An official writer produces it | a case |
| No official writer produces it; the official driver or checker refuses or repairs it | an invariant (corpus-invariants) |
| No official writer produces it; the official driver reads it as valid | a case with status `reader-only` |
| The record is wrong, a duplicate, or every writer predates the cut-off | retired, with `retired_reason` and, where it applies, `moved_to` |

Retirement hides a form from Phase 2, so it is only for those four reasons. A form "defined but never written" is not retired for
that alone: decide by the table.

## 4. Script contracts

Triggers and proofs are small shell scripts so that both people and agents can run them one at a time, and so that Phase 3 can assemble
triggers without understanding them.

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

Agents make confident mistakes, and an agent asked to confirm something tends to confirm it. The corpus is far too large for anyone to
check by hand, so a mistake or a gap that passes silently is found only when a test fails years later, and then nobody can tell which
other records were made the same way. These rules make every gap loud.

- **Every claim has one of three outcomes, and the record says which.**
  - **Found**, with a citation and its quote.
  - **Checked and absent**, with the search in `searched`, so anyone can rerun it.
  - **Incomplete**, in the record's `incomplete` list, with what is missing and why.

  There is no fourth state. An empty required field, "unknown", "unclear", "not found" without a search, "not traced" and
  "convention-only" are errors. `tools/corpus/common/lint-catalog.py` checks this.
- **Incomplete blocks Done.** A phase ends with every `incomplete` list empty, or each remaining entry raised as a question for the
  user. It is never carried quietly into the next phase. The one exception is a closed driver's behaviour that only observation can
  show: that goes in `observe` (section 3), which is best effort and listed in the report.
- **The catalog states facts, not maybes.** No "may", "possibly", "likely", "probably", "seems" or "TBD" in a record's own words;
  quoting a source or a tool message that contains them is fine, inside quotation marks. A question a worker cannot answer from the
  source becomes an `incomplete` entry and a unit for another worker (read further in the source, its history or the documentation).
  Whether the driver can actually produce a case is not a Phase 1 question: Phase 1 records what the source says, and proving
  (Phase 2) finds out what the driver does. So a record makes no forecast about that ("may end as could-not-trigger").
- **Workers stop rather than guess.** A worker that cannot finish (a scan that does not complete, a file it cannot get, a question
  the source does not answer) reports `incomplete` with what is missing. A guessed row is worse than a missing one, because no check
  can see it.
- **Scripts fail loudly.** Every script exits non-zero on anything it cannot do: a missing source file, a structure it cannot parse, a
  count that disagrees with its self-check. It never prints a default value, an empty result or `ABSENT` in place of an error.
- **Every source is accounted for, none skipped silently.** Each research worker lists in its log the files it read. A script checks
  that every file under the `paths` in `sources.json` was read by some worker, or is set aside with a reason in
  `catalog/<fs>/sources-skipped.tsv`. Setting aside is decided by triage (corpus-discover, "Source coverage"), not by a worker's
  impression: a file that touches the on-disk format is read in full. A whole directory may be set aside with one reason. Phase 1 is
  not finished while a file is neither read nor set aside.
- **Citations name files inside the sources.** A citation points at a file and a line (and a function or struct), never only at a
  directory. When a worker needs a file outside the `paths` in `sources.json`, it does not cite it from memory or leave the claim
  bare: it records the claim as `incomplete` and names the file in its summary. The orchestrator adds the file to `sources.json`,
  fetches it, adds it to the coverage list, has it read, and only then merges the claim.
- **Recall is a lead, never a citation.** Anything an agent remembers rather than read in the source must be found in the source
  before it goes into a record. Version claims are the usual case: `since`, `written_by`, or a description of an older form needs a
  citation that names the version (the introducing commit, a release note, a dated documentation section). Until one is found, the
  claim is `incomplete` and goes to `catalog/<fs>/ledger-candidates.jsonl` marked `unverified`.
- **Write recipes and assertions, never expected values.** Manifest content comes only from the oracle tools. If you find yourself
  typing a size, hash, timestamp or block number into a manifest, stop: run the tool that reports it.
- **Coverage is decided by the proof's exit code.** "I created a sparse file, so the sparse case is covered" does not count.
- **Every record is reviewed by someone who did not write it** (section 0, review rounds), and the reviewer gets the source, not
  the conclusion.
- **Anchor lists come from scripts.** Never retype a flag list from memory; extract it from the source so nothing is skipped.
- **Clean environment per build.** A scratch image from an earlier attempt is not reused.
- **Report what happened.** `could-not-trigger` with the attempts attached is a good result. A `proven` status without a passing proof
  on file is not.

## 6. Fitting in with the existing dataset

This repository already holds NTFS and ReFS datasets built by `tools/lab`, with their own per-image `<stem>.manifest.json` schema and a
provider inventory `dataset/<provider>/manifest.json` that the DiscUtils test loader reads. Do not change those.

- New sidecars use other suffixes (`.logical.jsonl`, `.physical.jsonl`, `.build.json`, `.evidence.json`) so nothing collides.
- Image stems must be unique within a provider, and names are stable: a rebuilt image that has already been published gets a new stem.
- After adding or removing files in a provider folder, regenerate its inventory (`lab-orchestrator manifest --path dataset/<fs>`).
- Whether the two manifest schemas should merge is an open question in DESIGN.md. Until it is settled, keep both.
