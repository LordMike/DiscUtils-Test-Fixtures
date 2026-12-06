---
name: corpus-version-survey
description: Survey how a filesystem's on-disk format changed across driver versions, back to a cut-off, and add the past forms to the conformance corpus catalog. Use this when asked about filesystem versions, format evolution, backward or forward compatibility, feature flags and their compat classes, migrations or upgrades on mount, whether an older kernel or Windows build is needed to produce test images, or what changed between two driver versions. Part of Phase 1 (Discover), run after corpus-discover.
---

# Version survey: past forms, back to a cut-off

`corpus-discover` works off "now": the newest driver. Along the way it records, on every case, the version that introduced it
(`since`), and wherever today's code says "in the past we did X" it records both the past form and the current one. This skill takes
those findings back in time: it fixes how far back to go, picks the releases worth reading, and reads them for the changes already
identified, adding the past forms as cases.

Output: new cases in `cases.jsonl` (past forms, with `written_by` ranges and `superseded_by` links), `catalog/<fs>/checkpoints.json`,
and `catalog/<fs>/ledger.jsonl` (per change, which driver can build the past form). See
[../_shared/conventions.md](../_shared/conventions.md) for layout and IDs, and its section 0 for the orchestrator and worker roles.

## Workers

You are the orchestrator: you agree the cut-off with the user, compute the checkpoints by script, write briefs, dispatch, merge by
script and report.

| Step | Unit | Worker writes (under `.corpus-work/<fs>/version/`) | Model tier |
|---|---|---|---|
| 1. Cut-off | (orchestrator, with the user) | `catalog/<fs>/checkpoints.json` (`cutoff`) | - |
| 2. Change points | one worker writes the script once, kept in `tools/corpus/common/` | `change-points/out.jsonl` | mid |
| 3. Checkpoints | (orchestrator runs the script) | `catalog/<fs>/checkpoints.json` (`releases`) | - |
| 4. Read checkpoints | one worker per checkpoint release | `<release>/out.jsonl` (past-form cases) | mid |
| 5. Decide | one worker per batch of change points | `decide-<batch>/out.jsonl` | mid |
| Review | after steps 4 and 5: conventions section 0, "Review rounds" | `<step>/review/<batch>.jsonl` | small, mid to settle |

Every brief starts from [../_shared/brief-template.md](../_shared/brief-template.md).

**Versions are mainline.** Every version here is a mainline release tag for kernels and an upstream release tag for tools. Stable and
distribution branches are out of scope, and back-ports are not traced: stable branches should not carry format features, and the
corpus tests forms, not which build wrote them.

**Releases older than the git history** (conventions section 1, "History has a start") are read from release archives: fetched by
`fetch-sources.sh --archive <release>`, read by symbol like any checkpoint, with the extractors run on the unpacked tree. Change
points inside that span are found by comparing archives, oldest first, since there is no `git log` to search.

**A closed driver** has no history to search. Its versions are OS builds (for Windows, the build number and its release name).
`since` and the change points come from dated documentation (the specification's change history, release notes) and from
the documentation published for successive builds; the checkpoints are OS builds instead of tags, and step 4 reads a checkpoint
from the documents published for that build. Running the official programs on a checkpoint build (in a VM with that build,
`_shared/environments.md`) is Phase 2 work: a change only an observation could confirm goes in `observe` with the build to observe
(best effort, conventions section 3). The rest of
this skill holds.

## 1. Agree the cut-off

How far back to go is a person's decision: a balance between effort and the likelihood of ever meeting a volume that old. Effort is
counted twice: discovering the old forms now, and implementing a reader for each of them later. Propose a release about 10 to 15
years back with the reason (the oldest release a maintained distribution or OS still ships, or a release where the format took the
shape it has today), say what an older cut-off would add, and ask. Do not adopt the proposal yourself if no answer comes; steps
2 and the reading of change points after the newest checkpoint can go ahead meanwhile. Record the answer, and who gave it, as
`cutoff` in `checkpoints.json`. Everything
older than it is out of scope: a case whose form predates it has `since: "<= <cutoff>"`.

## 2. Collect the change points

A change point is a version at which the on-disk form of something already in scope changed, so that an older release wrote it
differently. Collect them by script from what discover already recorded:

- every past-form case (`superseded_by` set) and the end of its last `written_by` range
- every line in `ledger-candidates.jsonl` that describes a changed form, meaning or default (not merely "introduced in")
- every `since` of a case that adds a value to an existing field or flag set, where older releases wrote that field differently

A plain `since` on a new feature is **not** a change point. "Introduced in v4.4" means older releases did not write the feature at
all, which the case's version range already says; there is no older form to read. Those cases only tell Phase 2 which driver
versions can build them.

**One change point per change**, identified by what changed: the field, flag or structure, and the kind of change (new meaning, new
default, new layout, removed form). The same change seen at several releases (a kernel change and the tool release that followed, or
a change and its later fix) is one change point that lists those releases; two unrelated changes at one release are two change
points. The script groups by that key, and a check fails on a change point whose cases come from unrelated areas.

One line per change point: the change key, what changed, the releases at which it happened, the cases involved, and the range of
releases that wrote the older form.

## 3. Choose the checkpoints

The checkpoints are the releases worth reading. Each change point needs one release inside the range that wrote its older form;
choose the smallest set of releases that has one inside every range (sort the ranges by their end, take each range's last release
unless an already-chosen release falls inside it). Prefer long-term releases when a range contains one. Add the cut-off release. Compute
it by script and write it to `checkpoints.json` with, per release, the change points it covers. The list should be short: if it
approaches one release per change point, check that plain `since` values have not been counted as change points.

## 4. Read each checkpoint for the identified changes

One worker per checkpoint release. Its brief lists the change points that release covers, and gives the source at that tag (fetched
by `fetch-sources.sh --tag <tag>` into `${CORPUS_SRC}/<repo>/<tag>`, and added to `checkpoints.json`) or, for a closed driver, the documentation for that version. It finds the
code by symbol, not by today's file names, because files move between releases.

For each change point the worker writes what the form looked like at that release, as a past-form case: `since`, its `written_by`
ranges with the writer of each, `superseded_by` naming the current case (and `supersedes` on the current case naming it), a citation
with a quote into that tag. A claim that no release in a range wrote something carries its search in `searched`.

It also runs the anchor extractors at that tag (`--at-tag`) and diffs them against today's lists by script; a flag, field or
constant that differs and is not yet a case becomes one. Before the diff, each extractor's self-check runs at the oldest checkpoint.
An extractor that fails there is fixed or reported first, because a failed parse that reads as "absent" would hide a real
difference or invent one.

The same rules hold as in discover: every claim found, checked and absent, or incomplete; nothing from memory.

## 5. Decide, per change, which driver can build the past form

Ask in this order and stop at the first answer that settles it:

1. Does the change alter bytes on disk? If not, close it: no case.
2. Can the latest driver or format tool still write the past form through an option? Then build with the latest. Record the option.
3. If not, can the latest driver still read it? Then an older driver builds the image, and the latest can act as a second oracle.
4. If the latest cannot read it at all, the older driver both builds and describes the image.
5. Does a newer driver change the volume merely by mounting it? Then a mixed or migrated case exists, and the image from before that
   mount must be kept.

Step 2 is worth real effort: an option on the current tools is far cheaper than an old driver. The decision is recorded from the
source and documentation here; trying it out is part of proving (Phase 2).

One ledger row per change point:

```json
{"id": "EXT4-V-007", "change_key": "xattr entry hash: signedness of name bytes", "change": "...", "at": ["v6.2"],
 "cases": ["EXT4-XATTR-010", "EXT4-XATTR-031"], "recorded_as": "older-driver",
 "past_form_writable_by_latest": "no", "past_form_readable_by_latest": "yes",
 "migration": "none|on-mount|on-first-write|explicit: <command>", "driver_needed": "v6.1",
 "source": [...], "searched": [], "incomplete": []}
```

A row closed at question 1 (no bytes change) has `recorded_as: "none"`, `driver_needed: "none"`, and the evidence that the stored
bytes are the same; it is never left with an empty field.

A change can give rise to more than the past form. Add each that applies:

| Kind | What |
|---|---|
| Past form | What the release before the change wrote |
| Mixed volume | Created by the old driver, then written by the new: both forms coexist |
| Migrated volume | Converted automatically or by command; keep before and after |
| Interrupted migration | A conversion cut off part-way; a state, see `corpus-build` |

## Done means

- every change point has exactly one ledger row, and every live past-form case is named in one (a script checks both)
- `lint-catalog.py --done` on `cases.jsonl` and `check-citations.py` on `cases.jsonl` report nothing
- every ledger row has `recorded_as` and `driver_needed` filled, and an empty `incomplete` list
- every review round is finished

## Report

Add to `catalog/<fs>/report.md`: the cut-off, who decided it and why; the checkpoint releases and what each covers; the driver and
tool versions that will have to be built (and any build flags, such as a configure option an old release needs); the review round
counts.
