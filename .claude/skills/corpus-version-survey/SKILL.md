---
name: corpus-version-survey
description: Survey how a filesystem's on-disk format changed across driver versions, back to a cut-off, and add the past forms to the conformance corpus catalog. Use this when asked about filesystem versions, format evolution, backward or forward compatibility, feature flags and their compat classes, migrations or upgrades on mount, whether an older kernel or Windows build is needed to produce test images, or what changed between two driver versions. Part of Phase 1 (Discover), run after corpus-discover.
---

# Version survey: past forms, back to a cut-off

`corpus-discover` works off "now": the newest driver. Along the way it records, on every case, the version that introduced it
(`since`), and wherever today's code says "in the past we did X" it records both the past form and the current one. This skill takes
those findings back in time: it fixes how far back to go, picks the releases worth reading, and reads them for the changes already
identified, adding the past forms as cases.

Output: new cases in `cases.jsonl` (past forms, with `written_by` ranges and `supersedes` links), `catalog/<fs>/checkpoints.json`,
and `catalog/<fs>/ledger.jsonl` (per change, which driver can build the past form). See
[../_shared/conventions.md](../_shared/conventions.md) for layout and IDs, and its section 0 for the orchestrator and worker roles.

## Workers

You are the orchestrator: you agree the cut-off with the user, compute the checkpoints by script, write briefs, dispatch, merge by
script and report.

| Step | Unit | Worker writes | Model tier |
|---|---|---|---|
| 1. Cut-off | (orchestrator, with the user) | `checkpoints.json` (`cutoff`) | - |
| 2. Change points | one worker writes the script once, kept in `tools/corpus/common/` | `work/version/change-points.jsonl` | mid |
| 3. Checkpoints | (orchestrator runs the script) | `checkpoints.json` (`releases`) | - |
| 4. Read checkpoints | one worker per checkpoint release | `work/version/<release>.jsonl` (past-form cases) | mid |
| 5. Decide | one worker per batch of changes | `work/version/ledger-<batch>.jsonl` | mid |

## 1. Agree the cut-off

How far back to go is a person's decision: a balance between effort and the likelihood of ever meeting a volume that old. Effort is
counted twice: discovering the old forms now, and implementing a reader for each of them later. Propose a release about 10 to 15
years back with the reason (the oldest release a maintained distribution or OS still ships, or a release where the format took the
shape it has today), say what an older cut-off would add, and ask. Do not adopt the proposal yourself if no answer comes; steps
2 and the reading of change points after the newest checkpoint can go ahead meanwhile. Record the answer, and who gave it, as
`cutoff` in `checkpoints.json`. Everything
older than it is out of scope: a case whose form predates it has `since: "<= <cutoff>"`.

## 2. Collect the change points

A change point is a version at which something in the catalog changed. Collect them by script from what discover already recorded:

- every case's `since` that falls after the cut-off
- every past-form case (`supersedes` set) and its `written_by.to`
- every line in `ledger-candidates.jsonl`

One line per change point: the version, the cases involved, and what changed.

## 3. Choose the checkpoints

The checkpoints are the releases worth reading: the release just before each change point (where the past form still was), plus
the cut-off release itself. Many change points share a release, so this is a short list; merge neighbouring ones where nothing in
between matters. Compute it by script and write it to `checkpoints.json` with, per release, the change points it covers.

## 4. Read each checkpoint for the identified changes

One worker per checkpoint release. Its brief lists the change points that release covers, and gives the source at that tag (fetched
the same way as the pins, `${CORPUS_SRC}/<name>/<tag>`) or, for a closed driver, the documentation for that version. It finds the
code by symbol, not by today's file names, because files move between releases.

For each change point the worker writes what the form looked like at that release, as a past-form case: `since` and
`written_by.to`, `supersedes` naming the current case, a citation into that tag. It also runs the anchor extractors at that tag and
diffs them against today's lists by script; a flag, field or constant that differs and is not yet a case becomes one. The same
rules hold as in discover: definite statements only, every claim cited, nothing from memory.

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

```json
{"id": "EXT4-V-007", "change": "...", "at": "v6.2", "cases": ["EXT4-XATTR-010", "EXT4-XATTR-031"],
 "recorded_as": "none", "past_form_writable_by_latest": "no", "past_form_readable_by_latest": "yes",
 "migration": "none|on-mount|on-first-write|explicit: <command>", "driver_needed": "v6.1", "source": [...]}
```

A change can give rise to more than the past form. Add each that applies:

| Kind | What |
|---|---|
| Past form | What the release before the change wrote |
| Mixed volume | Created by the old driver, then written by the new: both forms coexist |
| Migrated volume | Converted automatically or by command; keep before and after |
| Interrupted migration | A conversion cut off part-way; a state, see `corpus-build` |

## Report

Finish with: the cut-off and its reason, the checkpoint releases and what each covers, past-form cases added, and the driver versions
that will have to be available for building.
