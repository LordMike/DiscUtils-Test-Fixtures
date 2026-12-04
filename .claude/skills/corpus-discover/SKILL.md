---
name: corpus-discover
description: Phase 1 of the filesystem conformance corpus - research a filesystem and write its feature catalog of numbered, cited test cases. Use this when asked to find, list or enumerate the features, on-disk structures or test cases of a filesystem (ext4, Btrfs, XFS, NTFS, ...), to start a catalog for a new filesystem, to extend a catalog with missed features, or to rerun discovery against a newer driver version. Also use it when asked "what should we test for <filesystem>?".
---

# Discover: build the feature catalog

Produce `catalog/<fs>/cases.jsonl`: every form the filesystem can take on disk that a reader might have to handle, each as a numbered
case with a citation. Cases come from what the filesystem can do. Do not look at any parser's code to decide what is worth listing;
a case exists because the filesystem has it, whether or not anything reads it today.

Read [../_shared/conventions.md](../_shared/conventions.md) first: it defines the layout, the IDs, the case record and, in section 0,
the orchestrator and worker roles this skill is written for.

Phase 1's output is the complete scenario list, with every record definite. This skill writes the cases (status `hypothesis`);
Phase 1 also includes `corpus-version-survey` (history) and `corpus-prove-case` (each case tried on a scratch image), and it is not
finished until no case is left in `hypothesis`. A question such as "can the driver produce this at all?" is answered here, by
trying it, not carried to Phase 2 as "may be impossible".

## Workers

You are the orchestrator. Every step below is either yours or a set of worker units; the step says which. You decide the pins, write
briefs, dispatch, merge by script and report. You do not read the driver source yourself.

| Step | Unit | Worker writes | Model tier |
|---|---|---|---|
| 1. Pin | (orchestrator) | `sources.json` | - |
| 1. Fetch | one worker: fetch every pinned source | `tools/corpus/<fs>/fetch-sources.sh`, a local cache | mid |
| 2. Anchors | one worker per anchor list | its extractor script, its TSV, a self-check result | mid |
| 3. Research | one worker per feature area | `work/research/<area>.jsonl` (case records) | mid |
| 4. Interactions | one worker per shared resource found in the anchors | `work/interactions/<resource>.jsonl` | mid |
| 5. Map | one worker per anchor list with unmapped items | `work/map/<list>.tsv` | small |
| 6. Source check | one worker per feature area | `work/check/<area>.jsonl` | small |

Write `catalog/<fs>/briefs/_common.md` once, before the first dispatch: the pins, the path of the source cache, the case record format
with one example, the rules from conventions section 5, and the instruction to return a short summary, not content.

## 1. Pin the sources (orchestrator), then fetch them (worker)

Decide the pins and write `catalog/<fs>/sources.json`: the driver source at an exact tag, the format tools at an exact version, the
format documentation at an exact commit or date. Every citation later points into these. On a rerun, keep the old file's content as
`previous` and add the new versions, so the difference between the two is the work to do.

Then dispatch one worker to write `tools/corpus/<fs>/fetch-sources.sh`. The script reads `sources.json`, fetches each pinned source
into a cache outside the repository (`${CORPUS_SRC:-$HOME/.cache/corpus-src}/<name>/<tag>`), and records the commit each tag resolved
to. Every later script and brief refers to the cache path, never to a session's temporary folder.

## 2. Extract the anchor lists by script (workers, one per list)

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

Give each list to its own worker. The brief names the list, the source files it comes from, the script and TSV to write, and asks the
worker to take the source root as an argument (no absolute paths in the script). You check each worker's result by its line count and
its self-check, not by reading the TSV against the headers.

## 3. Research cases, one feature area at a time (workers, one per area)

For each area (file data layout, directories, names, links, attributes, timestamps, journal or log, allocation, quotas, encryption,
compression, snapshots, ...), read the documentation and the driver source and write cases.

**Number cases, not features.** "Extents" is a feature. The cases are its distinct on-disk forms: stored in the inode, tree depth 1,
depth 2 or more, an unwritten extent, an extent past block 2^32. Ask of each feature: in how many different ways can this look on
disk, and where are the thresholds at which the driver switches from one to the next? Each form and each side of each threshold is
a case.

Feature areas are independent: dispatch one worker per area, in parallel. The brief for an area gives the source paths that matter for
it, its slice of the anchor lists, the first free case number for each feature in it, and its output file
`catalog/<fs>/work/research/<area>.jsonl`. Allocating number ranges in the brief keeps two workers from taking the same ID.

When the workers are done, merge their files into `cases.jsonl` with a script that checks for duplicate IDs, invalid records and
missing citations. Do not merge by reading the files into your own context.

Also cover what the anchor lists do not catch:

- **Names:** maximum length, bytes that are not valid in the usual encoding, names differing only in case, reserved or special names,
  alternate name forms.
- **Timestamps:** below and above each representable limit, sub-second precision.
- **Numeric limits:** largest IDs, link counts, sizes, depths.
- **Sparse layout:** hole at the start, in the middle, at the end; a file that is entirely a hole.
- **States:** unclean journal, orphans, error flags, interrupted operations.

For each case fill in the record as far as research allows. `trigger` and `proof` may be a sentence at this stage; they become scripts
in `corpus-prove-case`. Mark `basis` honestly: `specified` only if the format documentation says it; otherwise `observed`.

Every sentence in a record is a statement, not a guess (conventions section 5). When a worker meets a question it cannot settle from
the source, it says so in its summary and leaves the record out or the field `null`; you dispatch a follow-up unit for it (read
further, or prove it on a scratch image). Write this into the research brief, with two examples of the difference: "Probably becomes
an htree directory" is a guess; "Becomes an htree directory when the entries no longer fit one block (`ext4_add_entry`, namei.c)" is
a statement. Name identifiers in backticks (`EXT4_FT_UNKNOWN`) so they are not read as hedges, and say "optional" for a check a
reader is allowed but not required to make.

Two things in the record are easy to leave for later, and must not be:

- **Variants.** When a case is about a volume-wide setting and a reader has to handle each of its values (a hash's signedness, a
  checksum type, a block size), list the values in `variants`. That is what makes Phase 2 build one image per value; a remark in the
  worker's summary does not.
- **Version claims.** Fill `since` and `written_by` only from a citation that names the version. A claim the worker remembers but
  cannot find in the pinned source or its history goes to `ledger-candidates.jsonl` as `unverified`, and the field stays empty. Put
  this rule in the research brief.

## 4. Handle overlap without multiplying cases (research workers, then one worker per shared resource)

A feature that applies to several kinds of object (an extended attribute on a file, a directory, a symlink) is still one set of cases.
Record the kinds in `applies_to`. The plan places it on each kind once; that is not Discover's concern.

Create a separate interaction case only when combining two features changes the on-disk form or the logic needed to read it. The test
is whether they share a resource: a field, a fixed-size area, a pointer. Two mechanical places to look:

- struct fields that more than one feature reads or writes (the anchor lists show these)
- places where one feature's driver code branches on file type or on another feature's flag

Record such a case with `interacts_with` naming both parents.

Research workers record the interactions they meet within their own area. Interactions between areas need a separate pass: from the
struct-field anchor list, find the fields more than one area touches, and dispatch one worker per such shared resource to write its
interaction cases.

## 5. Map every anchor item (workers per list, orchestrator runs the check)

`catalog/<fs>/anchor-map.tsv` has one row per anchor item, giving the case IDs it maps to, or `not-relevant` with a reason ("flag
defined but never implemented", "in-memory only"). Research workers fill most of it as they write cases. Then run a script that reports
unmapped items. For each anchor list with unmapped items, dispatch one worker with those items and the cases already written; it maps
each item or writes the missing case. Repeat until the report is empty. The catalog is not complete while it is not.

## 6. Have the cases checked from the source (workers, one per area)

For each case, a second worker gets the citation and the pinned source, and is asked what the source says about that structure. It is
not shown the case's wording. One worker per feature area handles all of that area's cases and writes its answers to
`work/check/<area>.jsonl`. A script compares the answers with the cases; dispatch a worker to settle each disagreement and fix or
annotate the case. This catches the case that sounds right but misreads the code.

A citation that does not support the specific claim counts as a disagreement, not as "unconfirmed". This is where version claims are
settled: the settling worker finds a citation that names the version, or empties the field and moves the claim to
`ledger-candidates.jsonl` as `unverified`. None of this is left for a later phase.

## Done means

Phase 1 is finished when all of these hold, each checked by script:

- `python tools/corpus/common/lint-catalog.py catalog/<fs>/cases.jsonl --final` reports nothing: no hedged wording, no "unknown"
  values, no case left in `hypothesis`, every proven or untriggerable case says how it is produced (`producible_by`)
- the unmapped-anchor report is empty
- every case has at least one citation, and every disagreement from step 6 is resolved in the record
- no `since` or `written_by` is filled without a version-naming citation
- every case whose subject is a volume-wide setting with several values has `variants`
- nothing that a later phase needs exists only in a reply: worker summaries and your own notes to the user have been turned into
  fields, `notes`, or `ledger-candidates.jsonl`

If the report you are about to write contains "pass to phase 2" or "the next phase will check", that item belongs in the catalog
instead.

## Rerunning

On a newer driver version, or to pick up what was missed:

1. Update `sources.json`; run `fetch-sources.sh` and the existing anchor scripts (reuse the briefs in `catalog/<fs>/briefs/`).
2. Dispatch workers only for anchor items now unmapped, and one worker per changed area of the driver's own source directory since
   the previous pin.
3. Append new cases with new IDs. Never rewrite or renumber existing ones; retire them if they are wrong.

## Report

Finish with: cases added by feature, anchor items still unmapped, cases marked `not-relevant` (a person should review these), and
anything that looked like it belongs in the version ledger.
