---
name: corpus-discover
description: Phase 1 of the filesystem conformance corpus - research a filesystem and write its feature catalog of numbered, cited test cases. Use this when asked to find, list or enumerate the features, on-disk structures or test cases of a filesystem (ext4, Btrfs, XFS, NTFS, ...), to start a catalog for a new filesystem, to extend a catalog with missed features, or to rerun discovery against a newer driver version. Also use it when asked "what should we test for <filesystem>?".
---

# Discover: build the feature catalog

Produce `catalog/<fs>/cases.jsonl`: every form the filesystem can take on disk that a reader might have to handle, each as a numbered
case with a citation. Cases come from what the filesystem can do. Do not look at any parser's code to decide what is worth listing;
a case exists because the filesystem has it, whether or not anything reads it today.

Read [../_shared/conventions.md](../_shared/conventions.md) first: it defines the layout, the IDs and the case record.

This skill ends with cases in status `hypothesis`. Proving them is `corpus-prove-case`; history is `corpus-version-survey`.

## 1. Pin the sources

Write `catalog/<fs>/sources.json` before reading anything: the driver source at an exact tag, the format tools at an exact version, the
format documentation at an exact commit or date. Every citation later points into these. On a rerun, keep the old file's content as
`previous` and add the new versions, so the difference between the two is the work to do.

## 2. Extract the anchor lists by script

Research alone cannot tell you what it missed. Anchor lists can: they are enumerable from the source, so every item either maps to a
case or is consciously set aside.

Write small scripts in `tools/corpus/<fs>/anchors/` that extract, from the pinned source, one TSV per list into
`catalog/<fs>/anchors/`:

- feature flag bits (compatible, read-only compatible, incompatible), with each flag's class
- inode or file-record flags, and file types
- fields of every on-disk struct
- format-time options and mount options
- ioctls or control codes that change on-disk state
- extended attribute namespaces, attribute types, stream types: whatever the filesystem's own extension points are

Extract by script even when the list is short. Retyping from memory is how an item gets skipped without anyone noticing.

## 3. Research cases, one feature area at a time

For each area (file data layout, directories, names, links, attributes, timestamps, journal or log, allocation, quotas, encryption,
compression, snapshots, ...), read the documentation and the driver source and write cases.

**Number cases, not features.** "Extents" is a feature. The cases are its distinct on-disk forms: stored in the inode, tree depth 1,
depth 2 or more, an unwritten extent, an extent past block 2^32. Ask of each feature: in how many different ways can this look on
disk, and where are the thresholds at which the driver switches from one to the next? Each form and each side of each threshold is
a case.

Feature areas are independent, so they can be researched in parallel by separate agents. Give each agent the pinned sources, the
anchor lists for its area, and the conventions file.

Also cover what the anchor lists do not catch:

- **Names:** maximum length, bytes that are not valid in the usual encoding, names differing only in case, reserved or special names,
  alternate name forms.
- **Timestamps:** below and above each representable limit, sub-second precision.
- **Numeric limits:** largest IDs, link counts, sizes, depths.
- **Sparse layout:** hole at the start, in the middle, at the end; a file that is entirely a hole.
- **States:** unclean journal, orphans, error flags, interrupted operations.

For each case fill in the record as far as research allows. `trigger` and `proof` may be a sentence at this stage; they become scripts
in `corpus-prove-case`. Mark `basis` honestly: `specified` only if the format documentation says it; otherwise `observed`.

## 4. Handle overlap without multiplying cases

A feature that applies to several kinds of object (an extended attribute on a file, a directory, a symlink) is still one set of cases.
Record the kinds in `applies_to`. The plan places it on each kind once; that is not Discover's concern.

Create a separate interaction case only when combining two features changes the on-disk form or the logic needed to read it. The test
is whether they share a resource: a field, a fixed-size area, a pointer. Two mechanical places to look:

- struct fields that more than one feature reads or writes (the anchor lists show these)
- places where one feature's driver code branches on file type or on another feature's flag

Record such a case with `interacts_with` naming both parents.

## 5. Map every anchor item

Fill `catalog/<fs>/anchor-map.tsv`: one row per anchor item, giving the case IDs it maps to, or `not-relevant` with a reason
("flag defined but never implemented", "in-memory only"). Write a script that reports unmapped items, and run it. The catalog is not
complete while that report is non-empty.

## 6. Have the cases checked from the source

For each case, a second agent gets the citation and the pinned source, and is asked what the source says about that structure. It is
not shown the case's wording. Compare its answer with the case; fix or annotate disagreements. This catches the case that sounds right
but misreads the code.

## Rerunning

On a newer driver version, or to pick up what was missed:

1. Update `sources.json`, regenerate the anchor lists.
2. Look only at anchor items now unmapped, plus changes to the driver's own source directory since the previous pin.
3. Append new cases with new IDs. Never rewrite or renumber existing ones; retire them if they are wrong.

## Report

Finish with: cases added by feature, anchor items still unmapped, cases marked `not-relevant` (a person should review these), and
anything that looked like it belongs in the version ledger.
