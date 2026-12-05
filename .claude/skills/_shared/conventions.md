# Corpus conventions

Shared by all `corpus-*` skills. `<fs>` is the lowercase filesystem name (`ext4`, `btrfs`, `xfs`, `ntfs`, ...), `<FS>` its uppercase
form in IDs.

## Contents

0. Roles: orchestrator and workers
1. Repository layout
2. IDs
3. The case record
4. Script contracts (trigger, proof)
5. Rules that keep agent work honest
6. Fitting in with the existing dataset

## 0. Roles: orchestrator and workers

Every `corpus-*` skill runs as an orchestrator with workers. This is how the skills are meant to work, not an optimisation. The source
material is large and the corpus is large; a single context that reads kernel source, debugs scripts and then merges hundreds of cases
runs out of room exactly when the merge needs it.

**The orchestrator** is the session that loaded the skill. It:

- reads the skill and these conventions, and records decisions (pins, budgets, scope) in the repository
- splits the work into units and writes one brief per unit
- dispatches workers, in parallel where units are independent
- merges worker output files with a script, and runs the mechanical checks (unmapped anchors, constraint checks, proof exit codes)
- asks the user the questions only a person decides, and writes the report

The orchestrator does **not** fetch or read driver source, parse dumps, write or debug extraction scripts, write triggers or proofs, or
build images itself. If it notices itself doing one of those, that is a unit it should have handed to a worker. Reading a worker's
summary, a merged file's line count or a check script's output is fine; reading the raw material a worker was given is not.

**A worker** is a subagent with one bounded unit. It gets a brief and only the inputs that unit needs. It writes its result to the file
the brief names, in the format the brief names, and returns a summary of a few lines: what it wrote, counts, and anything it could not
resolve. It does not return the content itself; the orchestrator reads files, not replies.

**Briefs and outputs live in the repository**, so a rerun, or the next filesystem, can reuse them:

```
catalog/<fs>/briefs/_common.md            text every brief for this filesystem shares (pins, conventions, rules)
catalog/<fs>/briefs/<step>-<unit>.md      one brief per unit
catalog/<fs>/work/<step>/<unit>.jsonl     the unit's output, merged by script into the catalog files
catalog/<fs>/work/<step>/<unit>.log.md    the worker's notes: what it tried, what it could not resolve
```

A brief states: the goal of the unit; the exact inputs (pinned source paths, anchor-list slice, case IDs); the output file and its
format, with one example record; the rules from section 5 that apply; and what "done" means for the unit.

**Models and parallelism.** Unless the user says otherwise:

| Work | Model tier |
|---|---|
| Research that reads driver source or documentation and decides what a case is | mid (e.g. Sonnet) |
| Writing and debugging scripts: fetchers, extractors, triggers, proofs, walkers | mid |
| Mechanical work with a clear rule: second-reader check of one citation, anchor-map gap filling, merge checks | small (e.g. Haiku) |

Run at most 10 to 15 workers at once. Size a unit so it finishes in one worker's context with room to spare. If a worker reports that
it ran short of room or skipped part of its input, split the unit and rerun it.

**Verification stays mechanical.** A worker's claim is checked by a file, a script, or a second worker that was given the source and
not the first worker's conclusion. The orchestrator never settles a disagreement by reading the source itself; it dispatches a worker
to look.

Each skill has a "Workers" section naming its units. Those are the default split; a finer split is fine, a coarser one is not.

## 1. Repository layout

```
catalog/<fs>/
  sources.json            pinned sources: per source its repo, tag, resolved commit and the paths fetched (see below)
  ledger-candidates.jsonl version-dependent items seen during research, input to the version survey
  anchors/                anchor lists extracted by script: one TSV per list (feature-flags.tsv, inode-flags.tsv, ...)
  anchor-map.tsv          anchor item -> case IDs, or "not-relevant" + reason
  cases.jsonl             one case record per line, sorted by ID
  invariants.jsonl        failure cases: one rule per line, with how to break it and strict/lenient (corpus-invariants)
  invariants/             the lists invariants are checked against (checker problem codes, driver check sites)
  ledger.jsonl            version ledger, one change per line
  evidence/<CASE-ID>/     scratch recipe, dumps and proof output from proving the case
  plan.json               image plan (Phase 2)
  not-covered.md          cases deliberately left out, with reasons
  briefs/                 one brief per worker unit (section 0)
  work/<step>/            worker outputs and notes, merged by script into the files above
tools/corpus/<fs>/
  fetch-sources.sh        fetches every pinned source into the cache below, records resolved commits
  env/                    sets up the proving and build environment on the pinned versions (environments.md)
  anchors/                the scripts that extract the anchor lists
  triggers/<CASE-ID>.sh   how to make the driver produce the case
  proofs/<CASE-ID>.sh     how to show the case is present in an image
  recipes/<image>.sh      generated: assembles triggers into one image
  walker/                 the mounted walker (logical manifest)
dataset/<fs>/
  <image>.<ext>           the image (Git LFS)
  <image>.build.json      build record: recipe, driver and tool versions, format command, SHA-256, manipulations
  <image>.logical.jsonl   logical manifest, from the mounted walker
  <image>.physical.jsonl  physical manifest, from the offline dumper
  <image>.evidence.json   proof result per planned case
  manifest.json           the provider inventory the existing loader expects (see section 6)
```

Source trees never live in the repository or in a session's temporary folder. They are fetched into
`${CORPUS_SRC:-$HOME/.cache/corpus-src}/<name>/<tag>`, and every script takes that root as an argument. A `sources.json` entry:

```json
{"name": "linux", "repo": "https://git.kernel.org/pub/scm/linux/kernel/git/stable/linux.git", "tag": "v7.3",
 "commit": "<filled by fetch-sources.sh>", "paths": ["fs/ext4/", "fs/jbd2/", "include/linux/jbd2.h"]}
```

Phases 1 and 2 read only `catalog/` and `tools/`, so a checkout without the LFS image content is enough for them.

## 2. IDs

- Feature: `<FS>-<FEATURE>`, e.g. `EXT4-EXTENTS`.
- Case: `<FS>-<FEATURE>-<NNN>`, e.g. `EXT4-EXTENTS-003`. Three digits, allocated in order within the feature.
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
  "source": [{"kind": "kernel", "ref": "fs/ext4/inode.c: ext4_inode_is_fast_symlink", "at": "v6.12"}],
  "since": "<= v4.19",
  "version_signal": "none",
  "written_by": {"from": null, "to": null, "option": null},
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
  "notes": "A reader that decides fast-vs-slow from block count == 0 misreads this."
}
```

| Field | Meaning |
|---|---|
| `status` | `hypothesis` (found, not yet proven), `proven`, `could-not-trigger`, `not-relevant`, `retired`. Anything but `proven` carries a reason in `notes`. `hypothesis` means cited from the source and not yet produced on disk; proving it is Phase 2 |
| `producible_by` | Filled in Phase 2. How an image with this case can be made, as established by proving it: `latest-driver`, `latest-tools-option` (name the option), `older-driver` (name the version), `format-tools-only` (e.g. `debugfs`, name the command), `none` (only by editing bytes). Required for `proven` and `could-not-trigger` |
| `basis` | `specified` (the format documentation says so) or `observed` (seen in driver behaviour or source only) |
| `source` | Citations a second reader can open: document + section, or file + symbol, each pinned to a version |
| `since` | Driver or format version that introduced it ("introduced in v3.8"). Required on every case, with a citation that names the version (section 5). Where source history exists, find it mechanically: the first commit containing the defining symbol (`git log -S'<SYMBOL>' --reverse`, which searches content and so survives renamed files) and the first release containing that commit (`git describe --contains`). For closed drivers, the first documented or observed OS build. If the form is older than the cut-off, write `"<= <cut-off>"` |
| `supersedes` / `superseded_by` | Links between a past form and the form that replaced it, in the English sense: the newer form `supersedes` the older, and the older is `superseded_by` the newer. So the past-form case carries `superseded_by: <current case>` and the current case carries `supersedes: <past case>`. When code says "in the past we did X" (a compatibility branch, a legacy flag, a fallback for old volumes), record two cases: the past form X, with `written_by.to` set to the last version that wrote it, and the current form. Both get tested |
| `version_signal` | How it is recorded on disk: `version-number`, `flag:compat`, `flag:ro_compat`, `flag:incompat`, `structure-version`, `none` |
| `written_by` | Range of driver versions that produce it, and the option needed if the latest still can. Same citation rule as `since` |
| `applies_to` | Kinds of object the case can sit on. Used by the plan's placement rule; do not create one case per kind |
| `interacts_with` | Other cases whose on-disk form or reading logic changes in combination. Only for real interactions (a shared field or space) |
| `requires` / `excludes` | Machine-readable, because Phase 2 packs images from them by script. Each entry is either a format option, `{"option": "<tool>:<option>", "value": "<value>"}` with the option key taken from the tool-options anchor list (`mkfs.ext4:-O` with value `bigalloc`, or `^bigalloc` for off), a mount option `{"mount": "<option>"}`, or another case `{"case": "<CASE-ID>"}`. Never free text; a condition that is not an option (a file larger than the inode can hold) belongs in `trigger` |
| `variants` | Volume-wide settings for which *every* listed value must appear in some image, e.g. `[{"setting": "directory hash signedness", "values": ["signed", "unsigned"]}]`. Use it when the point of the case is that a reader handles each value; one image per value follows in Phase 2 |
| `logical_effect` | What a correct reader should expose |

**Everything a later phase needs is in the record.** If a case needs two images, depends on an unverified claim, or must be revisited
in another phase, that goes in a field or in `notes`, never only in a worker's reply or the orchestrator's message to the user. Phase 2
reads `cases.jsonl` and nothing else from Phase 1.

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

Agents make confident mistakes, and an agent asked to confirm something tends to confirm it. These rules stop that from reaching the
corpus.

- **The catalog states facts, not maybes.** Phase 1's output is the complete scenario list, and every record in it is definite. No
  "may", "possibly", "likely", "probably", "seems", "unclear", "unknown" or "TBD" in a record's own words; quoting a source or a tool
  message that contains them is fine, inside quotation marks. A question a worker cannot answer from the source is not written down
  as a hedge: it becomes a unit for another worker (read further in the source, its history or the documentation) and the record
  waits until the answer is in. Whether the driver can actually produce a case is not a Phase 1 question: Phase 1 records what the
  source says, and proving (Phase 2) finds out what the driver does. So a record makes no forecast about that ("may end as
  could-not-trigger"). A missing value is `null`, never the string "unknown". `tools/corpus/common/lint-catalog.py` checks this.
- **Every pinned source is accounted for, none skipped silently.** Each research worker lists in its log the files it read. A script
  checks that every file under the `paths` in `sources.json` was read by some worker, or is set aside with a reason in
  `catalog/<fs>/sources-skipped.tsv`. Setting aside is decided by triage (corpus-discover, "Source coverage"), not by a worker's
  impression: a file that touches the on-disk format is read in full. A whole directory may be set aside with one reason. Phase 1 is
  not finished while a file is neither read nor set aside.
- **Citations name files.** A citation points at a file (and a function, struct or line), never only at a directory. A cited file
  outside the `paths` in `sources.json` means the paths are incomplete: add it.
- **Recall is a lead, never a citation.** Anything an agent remembers rather than read in the pinned source must be found in the
  source before it goes into a record. Version claims are the usual case: `since`, `written_by`, or a description of an older form
  needs a citation that names the version (the introducing commit, a release note, a dated documentation section). If none can be
  found, leave the field empty and write the claim to `catalog/<fs>/ledger-candidates.jsonl` marked `unverified`.
- **Write recipes and assertions, never expected values.** Manifest content comes only from the oracle tools. If you find yourself
  typing a size, hash, timestamp or block number into a manifest, stop: run the tool that reports it.
- **Coverage is decided by the proof's exit code.** "I created a sparse file, so the sparse case is covered" does not count.
- **Second reader gets the source, not the conclusion.** When a case is checked by another agent, hand it the citation and ask what the
  source says. Compare afterwards. Do not ask "is this right?".
- **Anchor lists come from scripts.** Never retype a flag list from memory; extract it from the pinned source so nothing is skipped.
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
