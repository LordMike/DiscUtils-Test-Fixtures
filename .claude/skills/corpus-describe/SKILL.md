---
name: corpus-describe
description: Phase 4 of the filesystem conformance corpus - describe a built disk image with independent oracles, write its logical and physical manifests, and prove every planned case is really present. Use this when asked to write, generate or update a manifest for a filesystem image, to dump or list everything an image contains (files, attributes, xattrs, streams, security descriptors, extents), to verify an image contains the features it was built for, to produce an evidence or coverage report for an image, or to describe a dirty or old-version image.
---

# Describe: manifests and evidence

An image may be impossible or expensive to revisit, so each one ships with a description that lets a test decide, with no access to
the origin system, whether a parser read it correctly. The contract is: exactly these objects with exactly these attributes, and
nothing else.

Input: `dataset/<fs>/<image>.<ext>`, its build record, the plan and the proofs.
Output: `<image>.logical.jsonl`, `<image>.physical.jsonl`, `<image>.evidence.json`.
Read [../_shared/conventions.md](../_shared/conventions.md) and [../_shared/environments.md](../_shared/environments.md).

**No agent writes manifest content by hand.** Every value in a manifest comes from a tool's output. The work is to run the oracles,
write the code that transforms their output, and investigate disagreements. A hand-typed size or hash defeats the purpose.

## Workers

You are the orchestrator (see conventions section 0).

| Unit | Worker writes | When |
|---|---|---|
| Mounted walker for the filesystem | `tools/corpus/<fs>/walker/` | once per filesystem, before any image |
| Physical dumper transform | `tools/corpus/<fs>/physical/` | once per filesystem |
| Describe one image (sections 1 to 7) | the image's manifests and evidence | one worker per image, in parallel |
| Investigate one oracle disagreement | a note in the manifest, or a fix to a tool | one worker per disagreement |

You read each image worker's summary: evidence figure, disagreements, checker verdict, hash check. A disagreement goes to its own
worker; a case not proven goes back to `corpus-build`.

## 1. Protect the image

Hash the image. Copy it. Do everything below on the copy. Hash the original again at the end and fail if it changed.

## 2. Logical manifest: the mounted walker

The logical manifest says what any correct reader should expose. Its source is a small purpose-built walker
(`tools/corpus/<fs>/walker/`) that goes through the mounted copy using the operating system's own API and records everything it can
ask for.

- **Linux:** `statx`, `readlink`, `listxattr`/`getxattr` (all namespaces, as root), `FIEMAP` for the extent and hole map,
  `FS_IOC_GETFLAGS`, project ID.
- **Windows:** file information by handle, stream enumeration, security descriptor as SDDL, reparse data, allocated ranges, object ID,
  short name. The generators in `tools/lab` already do much of this.

Mount read-only. Enumerate each directory on its own so names differing only in case stay distinct; do not follow symlinks or reparse
points.

Schema rules (one JSON object per line, one line per object, sorted by the raw bytes of the path):

- **Names are bytes.** Store the raw name (hex or base64) beside a display form. Names are not always valid text.
- **Timestamps are raw, as stored**: integers in the format's own unit, with the unit stated once in the volume record, or the
  structured local-time fields for formats that store them so (ISO 9660, FAT, UDF), and both halves of a both-endian field.
- **Hardlinks are link sets**: objects sharing an inode or file record carry the same link-set ID.
- **Content** is seed, length and hole map, plus a SHA-256.
- **"Absent" and "not captured" are different values.** A field the walker asked for and did not find is absent. A field the walker
  never asked for is not captured. This lets the schema grow without old manifests becoming false claims.
- **A common core plus a `<fs>.*` namespace** for what only that filesystem has.
- **A volume record** first: label, UUID, feature flags, block size, counts, state, the device geometry (sector size, length) and
  the image's files with their roles.
- **Lookup results** for the cases with `lookup` vectors: per name, the object it opened or that it was absent, as the reference
  reader resolved it, with the `reader_parameters` used.

## 3. Physical manifest: the offline dumper

The physical manifest says how each object is stored, which is what shows a feature was really exercised. Its source is the
filesystem's own offline tools on the unmounted copy.

| Filesystem | Tools |
|---|---|
| ext2/3/4 | `debugfs` (`stat`, `dump_extents`, `htree_dump`, `logdump`), `dumpe2fs`, `e2fsck -fn` |
| Btrfs | `btrfs inspect-internal dump-tree` / `dump-super`, `btrfs check` |
| XFS | `xfs_db`, `xfs_repair -n` |
| NTFS | `ntfsinfo`, and `fsutil` on Windows |
| Any | The Sleuth Kit (`fls`, `istat`, `fsstat`) as a third opinion |

One line per object, keyed the same way as the logical manifest: storage form (inline, extent tree and its depth, block map, resident
or not), extent list, directory index form, where each attribute lives, flags as raw bits.

Also run the filesystem checker in no-change mode and record its verdict in the volume record. An image meant to be clean that the
checker faults is a build failure.

## 4. Cross-check the two oracles

Where both report the same fact (sizes, link counts, flags, extent maps, xattr names), compare them. A disagreement is a finding in
its own right, before any parser is involved. Investigate it, record the explanation in the manifest's notes, and do not paper over
it by picking one.

## 5. The closed world

"Nothing else" needs a rule for objects a reader may or may not surface. List each under its own category so a parser can declare which
categories it exposes:

- ordinary objects reachable from the root
- driver-created directories (`lost+found`, `System Volume Information`)
- system or metadata files
- orphans: objects that exist but have no name
- deleted entries still recoverable from disk

## 6. Dirty and old-version images get two descriptions

- **Unclean image:** describe it *as-is* (journal replay disabled, structures as they stand) and *replayed* (mount a copy normally on
  the origin driver, let it recover, then walk it). Store both, as `<image>.logical.jsonl` and `<image>.replayed.logical.jsonl`.
- **Image built by an older driver:** describe it with the driver that built it, and with the latest driver on a read-only copy so
  nothing is migrated. Record any difference between the two.

A parser declares which view it implements. The corpus holds both either way.

## 7. Evidence report

Run each planned case's proof against the built image and write `<image>.evidence.json`: per case ID, the object it was checked on, the
proof's exit code and the dump lines it printed.

- All planned cases exit 0: the image is done.
- Any case exits 1: the build failed for that case. Report what the dump showed instead and go back to `corpus-build`. Do not edit
  the plan to make the failure disappear.

The figure to report is **cases proven in the image / cases planned for it**. Across a filesystem it is the corpus's coverage,
measured with no reference to any parser.

## 8. Update the inventory

After adding sidecars, regenerate the provider inventory as described in the conventions, so the existing loader's view of the folder
stays consistent.

## Report

Finish with: the evidence figure, oracle disagreements found and how each was resolved, the checker's verdict, and confirmation that
the original image's hash is unchanged. Update images described, and the cases proven in a built image, under State in
`catalog/<fs>/README.md` (conventions section 1); a case not present in its image goes under Known gaps until it is rebuilt.
