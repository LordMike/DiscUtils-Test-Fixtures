---
name: corpus-version-survey
description: Survey how a filesystem's on-disk format changed across driver versions and write the version ledger for the conformance corpus. Use this when asked about filesystem versions, format evolution, backward or forward compatibility, feature flags and their compat classes, migrations or upgrades on mount, whether an older kernel or Windows build is needed to produce test images, or what changed between two driver versions. Part of Phase 1 (Discover).
---

# Version survey: build the ledger

Filesystems change, and a reader meets volumes from every point in that history. This skill finds where a filesystem records its
version, what each value means, and which changes need cases of their own. Its main decision: when is the latest driver not enough,
so that an older one has to be loaded to build an image?

Output: `catalog/<fs>/ledger.jsonl`, plus new `hypothesis` cases in `cases.jsonl`. See
[../_shared/conventions.md](../_shared/conventions.md) for layout and IDs, and its section 0 for the orchestrator and worker roles.

## Workers

You are the orchestrator: you agree the cut-off version with the user, write briefs, dispatch, merge by script and report. Workers read
the source and its history.

| Step | Unit | Worker writes | Model tier |
|---|---|---|---|
| 1. Signals | one worker for all four kinds of version signal | `work/version/signals.jsonl` | mid |
| 2. Changes | one worker per adjacent pair of driver versions back to the cut-off | `work/version/<from>-<to>.jsonl` | mid |
| 3. Decide | one worker per ledger row that needs a test build (step 2 of section 3, or a no-signal change) | the row's decision and its evidence | mid |
| 4. Cases | one worker per batch of decided rows | `work/version/cases-<batch>.jsonl` | mid |

Start the change workers from `catalog/<fs>/ledger-candidates.jsonl` where discover left one: it lists changes research workers saw
already. Merge worker files into `ledger.jsonl` and `cases.jsonl` with a script that checks for duplicate IDs and rows without a
citation.

## 1. Find where versions are recorded

A version shows up in up to four ways. Look for all four and write what you find at the top of the ledger as a `kind: "signal"` row
each, with a citation.

| Signal | Look for |
|---|---|
| Volume version number | A major/minor or revision field in the superblock, boot sector or a volume record |
| Feature flag sets | Bitmasks of optional features, usually in three classes |
| Per-structure versions | A version inside the journal or log header, the inode, a checksum-type field, a directory entry format |
| No signal | Same format on paper, different on-disk choices by a newer driver |

For flags, record each flag's class, because it tells a reader what to do when it does not know the flag:
**compatible** (may read and write), **read-only compatible** (may read, must not write), **incompatible** (must refuse).

Do not copy version tables from memory or from DESIGN.md into the ledger. Confirm each against the pinned source or the vendor's
documentation and cite it.

## 2. List the changes

One ledger row per change in the format's history, back to the agreed cut-off version. If no cut-off has been agreed, ask; the ledger
has to be finite.

Sources that record history directly:

- the commit that introduced each feature flag (the anchor lists give you the flags)
- the driver's source history between release tags, limited to its own directory
- release notes of the format tools, including changes to their *defaults*
- vendor documentation of version numbers
- for closed drivers: build the same recipe on two OS builds and compare the structure dumps

Adjacent version pairs are independent, so one agent per pair works well. Give each the two tags and the driver directory.

```json
{"id": "EXT4-V-007", "kind": "change", "change": "...", "introduced_in": {"driver": "...", "tools": "..."},
 "recorded_as": "flag:incompat EXAMPLE_FLAG", "old_form_writable_by_latest": "yes: mkfs option ...",
 "old_form_readable_by_latest": "yes", "migration": "none|on-mount|on-first-write|explicit: <command>",
 "cases": [], "driver_needed": "latest", "source": [...]}
```

## 3. Decide, per row, whether an older driver is needed

Ask in this order and stop at the first answer that settles it:

1. Does the change alter bytes on disk? If not, close the row: no case.
2. Can the latest driver or format tool still write the old form through an option? Then build with the latest. Record the option.
3. If not, can the latest driver still read the old form? Then an older driver builds the image, and the latest can act as a second
   oracle.
4. If the latest cannot read it at all, the older driver both builds and describes the image.
5. Does a newer driver change the volume merely by mounting it? Then a mixed or migrated case exists, and the image from before that
   mount must be kept.

"New and different, possibly not forward compatible" lands in 3 to 5. That is the signal to load an older driver.

Step 2 is worth real effort: an option on the current tools is far cheaper than an old kernel. Try it before concluding it is
impossible, and record the attempt.

For changes with no on-disk signal, there is only one test: run the same recipe on both driver versions and compare the physical
dumps. A difference is a case. No difference closes the row.

## 4. Write the cases

A change can give rise to up to five kinds of case. Add each that applies to `cases.jsonl` as `hypothesis`, and list the IDs in the
ledger row.

| Kind | What | Built by |
|---|---|---|
| Old form | A structure the newest driver reads but no longer writes by default | Latest with an option, else an older driver |
| Mixed volume | Created old, then written by new: both forms coexist | Old driver, then new |
| Migrated volume | Converted automatically or by command | Old, then migrate; keep before and after |
| Interrupted migration | A conversion cut off part-way | A state; see `corpus-build` |
| New form | A structure only the newest driver writes | Latest |

Set `written_by` and `version_signal` on each case.

## Report

Finish with: the signals found, the number of ledger rows by outcome (closed, latest-with-option, older-driver-needed), the list of
driver versions that will have to be available for building, and any row you could not decide.
