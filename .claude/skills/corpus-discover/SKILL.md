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

Phase 1 (this skill and `corpus-version-survey`) ends with a document nobody has to doubt: the complete scenario list, every claim
in it cited from a source that was actually read, none from memory, and no source skipped. Cases leave Phase 1 in status
`hypothesis`, meaning cited and not yet produced on disk. Producing them is Phase 2 (`corpus-prove-case`), so a record here says what
the source says and makes no forecast about whether the driver will cooperate.

## Workers

You are the orchestrator. Every step below is either yours or a set of worker units; the step says which. You decide the pins, write
briefs, dispatch, merge by script and report. You do not read the driver source yourself.

| Step | Unit | Worker writes (under `.corpus-work/<fs>/`) | Model tier |
|---|---|---|---|
| 1. Sources | (orchestrator) | `catalog/<fs>/sources.json` | - |
| 1. Fetch | one worker: fetch every source | `tools/corpus/<fs>/fetch-sources.sh`, a local cache | mid |
| 2. Anchors | one worker per anchor list | its extractor script (in `tools/corpus/<fs>/anchors/`), its TSV, a self-check result | mid |
| 3. Research | one worker per feature area | `research/<area>/out.jsonl` (case records) | mid |
| 4. Interactions | one worker per shared resource found in the anchors | `interactions/<resource>/out.jsonl` | mid |
| 5. Map | one worker per anchor list with unmapped items | `map/<list>/out.tsv` | small |
| 6a. Coverage triage | one worker per directory of uncited files with no anchor hits | `coverage/triage-<dir>/out.tsv` | small |
| 6a. Coverage reading | one worker per reading group of about 10,000 lines | `coverage/<group>/out.jsonl` (new cases), skips | mid |
| Review | after steps 3, 4, 5 and 6a: conventions section 0, "Review rounds" | `<step>/review/<batch>.jsonl` | small, mid to settle |

Every brief starts from [../_shared/brief-template.md](../_shared/brief-template.md), filled in with the sources, the cache path and
the official writers from `sources.json`.

## 1. Identify the authoritative source, choose the sources (orchestrator), then fetch them (worker)

**Start with the authoritative source of the format**: the one source that decides what the format is when others disagree. For a
format with an open driver it is the driver's own code at its tag: documentation describes, the code decides, and where they differ
the difference is itself a finding (a case, or a question for the user). For a closed driver it is the vendor's published
specification, with its revisions. Name it, and why, as `authority` in `sources.json` before choosing anything else. Every other
source supports it: documentation explains it, the format tools' code or documentation says what the official writers produce, and
release notes date it. A record that rests only on a supporting source says so in `basis`.

Write `catalog/<fs>/sources.json` (format in conventions section 1): the driver source at an exact tag, the format tools at an exact
version, the format documentation at an exact commit or date, and for each source its official writers (conventions section 3,
"Writers"). Every citation later points into these. On a rerun, keep the old file's content as `previous` and add the new versions,
so the difference between the two is the work to do.

**Work off now; do not ask which version to use.** The sources are the newest non-rc mainline release tag of the driver, the newest
upstream release of the format tools, and the documentation at the driver's tag. Stable and distribution branches are out of scope.
Older versions are not a choice made here: they come in through `since`, past forms (step 3) and `corpus-version-survey`, which
reads older releases for the specific changes found. Fetch the driver with history (`--filter=blob:none`, no `--depth`), because
`since` is found from it. Record in `sources.json` where each history starts (`history_from`); if the cut-off may be older
than that, the release archives in between are fetched as sources too.

**Paths.** Each entry lists the source paths that matter: the driver's own directory, the journal or log code it uses, the headers
that define its on-disk structures and ioctls (including `uapi` headers), shared code it calls for encryption, verity or name
folding, the generic code it calls for directories, names, ownership, extended attributes and quota, the format documentation and
release notes, and the format tools' structure header and format, tune and check programs. For ext4 on Linux: `fs/ext4/`,
`fs/jbd2/`, `include/linux/jbd2.h`, `include/linux/fs.h`, `include/uapi/linux/fs.h`, `include/uapi/linux/ext4.h`,
`include/uapi/linux/fscrypt.h`, `include/uapi/linux/fsverity.h`, `fs/crypto/`, `fs/verity/`, `fs/unicode/`, `fs/quota/`,
`fs/xattr.c`, `fs/posix_acl.c`, `fs/readdir.c`, `fs/namei.c`, `fs/inode.c`, `kernel/user.c`, `kernel/user_namespace.c`,
`Documentation/filesystems/ext4/`; e2fsprogs `lib/ext2fs/`, `lib/e2p/`, `lib/support/`, `misc/`, `e2fsck/`, `debugfs/`,
`resize/`, `doc/`. Err on the side of too many: one missing header makes an anchor list silently short, and triage (step 6a) keeps
the cost of extra files low. A file a worker needs later is added the same way (conventions section 5, "Citations name files inside
the sources"), never cited from outside.

**A closed driver** (NTFS and ReFS on Windows) has no source to fetch. Its sources are the published specifications and vendor
documentation, each fetched at a recorded version and converted to text (conventions section 1, "Sources"). In Phase 1 these
documents are the only sources: the official programs' behaviour on the session's own machine is not a source (conventions section 1,
"Never the machine the session runs on"), and observations on a recorded OS build in a VM come in Phase 2. What the closed driver
does beyond what its documents say is best effort: a claim only an observation could settle goes in the record's `observe` list
(conventions section 3), not in `incomplete`, and does not block Done. The writers are the Windows driver and
Windows' own format and repair tools, as their documentation lists them. Everything else in this skill holds; where it says "the
source", read "the documents".

Then dispatch one worker to write `tools/corpus/<fs>/fetch-sources.sh`. The script reads `sources.json`, fetches each source into a
cache outside the repository (`${CORPUS_SRC:-$HOME/.cache/corpus-src}/<repo>/<tag>`, where `<repo>` is the last part of the repository
URL: `linux`, `e2fsprogs`) with `git clone --branch <tag> --filter=blob:none --sparse` followed by
`git sparse-checkout set --no-cone <paths>` (cone mode rejects single files), writes the commit each tag resolved to back into
`sources.json`, and fails if any listed path is missing. It also fetches an older tag on request (`fetch-sources.sh --tag v3.16`), for
the version survey. Every later script and brief refers to the cache path, never to a session's temporary folder.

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

An anchor list is only useful if it is complete, because an item the extractor drops never shows up as unmapped. So every extractor:

- **narrows first, parses second.** A plain text pass (grep for the list's symbol pattern: a flag prefix, `_csum`, `struct ext4_`)
  picks the few files to parse; only those go through the C parser, one file at a time, with a time limit per file and in total
  (named in the brief). Headers that define the structs are parsed on their own. A whole-tree parse with full includes does not
  finish in a worker's time.
- uses a real C parser for struct fields (clang's AST dump or libclang, or pycparser on preprocessed headers), not regular
  expressions, which trip on unions, typedefs, arrays, several declarators on one line and `#ifdef` blocks
- records per row how it was found (`parsed`, or `text-only` where the parser was not needed), so the self-check can count both
- exits non-zero when any expected input file, struct, enum or table is not found, or a parse fails or times out, so a short list
  cannot pass as a complete one; the worker shows this by running it once against a wrong source root and recording the exit code.
  It never writes `ABSENT` or an empty list in place of an error: "absent" is a claim, and only a successful parse that did not
  find the item may make it.
- has a self-check that counts the same items a second, independent way (for structs: `pahole` on a BTF-enabled build, or the field
  tables in the format documentation; for flags: a plain count of the `#define` lines with the flag prefix) and fails on a mismatch
- takes the tag as an argument (`--at-tag`) and works at older releases too, because the version survey reruns it there. Where the
  source structure changed between releases (mount options in a `tokens[]` table before the kernel's `fs_parser`), the extractor
  handles both forms, or fails at the older tag; it does not report the items as absent.

A worker whose extractor cannot finish reports the list `incomplete` with what is missing, and writes no rows it did not extract
(conventions section 5).

For a closed driver the anchor lists come from the same kind of enumerable material, extracted by script: the specification's tables
(attribute types, flags, structure layouts) from the document's text, and the vendor tools' documented lists (the published
command references for `fsutil` and `format` options, `chkdsk` messages), never the tools' output on the session's machine. The
self-check counts the items a second way, for example the table rows against the document's own index, or two documents that list
the same thing.

## 3. Research cases, one feature area at a time (workers, one per area)

For each area (file data layout, directories, names, links, attributes, timestamps, journal or log, allocation, quotas, encryption,
compression, snapshots, ...), read the documentation and the driver source and write cases.

**Number cases, not features.** "Extents" is a feature. The cases are its distinct on-disk forms: stored in the inode, tree depth 1,
depth 2 or more, an unwritten extent, an extent past block 2^32. Ask of each feature: in how many different ways can this look on
disk, and where are the thresholds at which the driver switches from one to the next? Each form and each side of each threshold is
a case.

Feature areas are independent: dispatch one worker per area, in parallel. The brief for an area gives the source paths that matter for
it, its slice of the anchor lists, the first free case number for each feature in it, and its output folder
`.corpus-work/<fs>/research/<area>/`. Allocating number ranges in the brief keeps two workers from taking the same ID. Every source
file goes to some area's brief, so that together the briefs cover all of `sources.json`; each worker lists the files it read in its
`log.md`.

**Topics between areas.** Some topics touch several areas (a hash's signedness: directories and xattrs; revision 0: superblock and
inodes; inline data with encryption). Before dispatching, list these topics in every research brief with the one area that owns each. A
worker that meets a topic owned elsewhere does not write a case for it. When a case needs to point at a case in another area
(`interacts_with`, `requires`), it writes a placeholder `ref:<area>:<short topic>`, never a guessed ID.

When the workers are done, merge their files into `cases.jsonl` with a script. It checks for duplicate IDs, invalid records and
missing citations, resolves each `ref:` placeholder against the owning area's cases and fails on any it cannot resolve, and reports
pairs of cases from different areas with near-identical titles or the same anchor items. Those pairs go to a worker to settle; the
script deletes nothing. Do not merge by reading the files into your own context.

Also cover what the anchor lists do not catch:

- **Names:** maximum length, bytes that are not valid in the usual encoding, names differing only in case, reserved or special names,
  alternate name forms.
- **Timestamps:** below and above each representable limit, sub-second precision.
- **Numeric limits:** largest IDs, link counts, sizes, depths.
- **Sparse layout:** hole at the start, in the middle, at the end; a file that is entirely a hole.
- **States:** unclean journal, orphans, error flags, interrupted operations.

For each case fill in the record. `trigger` and `proof` may be a sentence at this stage; they become scripts in `corpus-prove-case`.
Mark `basis` honestly: `specified` only if the format documentation says it; otherwise `observed`.

Every claim in a record is found (cited, with a quote), checked and absent (with the search in `searched`), or incomplete (in the
record's `incomplete` list) (conventions section 5). When a worker meets a question it cannot settle from the source, it records it
as incomplete and says so in its summary; you dispatch a follow-up unit for it (read further in the source, its history or the
documentation). Write this into the research brief, with two examples of the difference: "Probably becomes an htree directory" is a
guess; "Becomes an htree directory when the entries no longer fit one block (`ext4_add_entry`, namei.c)" is a statement. Name
identifiers in backticks (`EXT4_FT_UNKNOWN`) so they are not read as hedges, and say "optional" for a check a reader is allowed but
not required to make.

**Which forms become cases.** A form an official writer produces is a case. A form no official writer produces goes by what the
official driver does with it (conventions section 3, "Where a form goes"): it reads it as valid, so the case has status
`reader-only`; or it refuses or repairs it, so it is an invariant, written as a lead for `corpus-invariants`. Out-of-tree writers
(other operating systems' drivers, forks) and manual field edits do not make a form a case.

Some things in the record are easy to leave for later, and must not be:

- **Variants.** When a case is about a volume-wide setting and a reader has to handle each of its values (a hash's signedness, a
  checksum type, a block size), list the values in `variants`. That is what makes Phase 2 build one image per value; a remark in the
  worker's summary does not.
- **Since and written_by, on every case.** `since` is the first release of an official writer that produces the form; the release
  that only defines or reads it goes in `notes`. So a feature the kernel defined in v3.6 but no tool wrote before e2fsprogs v1.43 has
  `since: "e2fsprogs v1.43"`. `written_by` lists the ranges in which an official writer produces it, each with the writer; the first
  range's `from` equals `since`. With source history, the worker finds both by script: the first commit that makes the writer produce
  the form (`git log -S'<SYMBOL>' --reverse`, which follows content across renamed files) and the first release containing that
  commit (`git describe --contains`). A symbol already in the first commit of the history falls under conventions section 1,
  "History has a start". A claim the worker remembers but cannot find is recorded as incomplete and goes to
  `ledger-candidates.jsonl` as `unverified` until a follow-up worker settles it. Put this rule in the research brief.
- **Past forms.** When today's code says "in the past we did X" (a compatibility branch, a legacy flag, a fallback for old
  volumes, a comment about older kernels or tools), the worker records two cases: the past form X and the current form, linked by
  `supersedes` / `superseded_by`. Both get tested. Where the past form's last writer is not yet established, its last
  `written_by` range is recorded as incomplete; `corpus-version-survey` completes it.
- **Everything version-dependent.** Whenever the source shows that something depends on version (a flag with an introducing
  release, a compatibility path that reads an older form, a migration, a deprecated or removed option, a changed default), the
  worker appends a line to `ledger-candidates.jsonl`: the case ID if there is one, what differs, the evidence, and `verified` or
  `unverified`. The version survey starts from this file, so nothing seen here has to be found twice.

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

## 6a. Source coverage: triage, then read what matters (script, small workers, then reading workers)

Every file under the pinned `paths` must be read or set aside with a reason (conventions section 5). Most files outside the
driver's core cannot change the catalog, so sort them before anyone reads them in full:

1. **List by script.** Every file under `paths`, marked `cited` if a case cites it. Citations that name a directory, or a file
   outside `paths`, are reported: fix the citation, or add the path.
2. **Pre-sort by script.** For each uncited file, count its uses of anchor symbols (any struct, flag, constant or ioctl in the
   anchor lists) and of block I/O calls. Files with hits go to reading. Files with none go to step 3.
3. **Triage (small tier, one worker per directory).** The worker looks at the files with no hits, by name and a quick skim, and sets
   aside those that cannot affect the on-disk format: build glue, translations, man pages, test harness code and test expectations,
   in-memory-only code. The checker's test suite (e2fsprogs `tests/`) is set aside here as a whole with the reason "read by
   corpus-invariants": its damaged images are failure cases. A test that describes a form the driver writes is picked up there and
   passed back as a feature-case lead. A whole directory may be set aside with one reason. Anything it is not sure about goes to reading. It writes
   `.corpus-work/<fs>/coverage/triage-<dir>/out.tsv`; a script appends the set-aside rows to `sources-skipped.tsv`.
4. **Read (mid tier).** The remaining files go to reading groups of about 10,000 lines each, one worker per group. Each worker reads
   its files in full and either adds cases (with the same rules as step 3) or sets a file aside with a specific reason.

## 6. Review every record (conventions section 0, "Review rounds")

After each of steps 3, 4, 5 and 6a, run a review round on the records that step wrote: the mechanical checks
(`check-citations.py`, the `since` recheck), then fresh Haiku reviewers who get only the records and the cited source text, then a
Sonnet settler for each disagreement, then fix or redo by the 1% rule. This catches the case that sounds right but misreads the code,
which the round-2 checks of the first ext4 run found in every area.

A citation that does not support the specific claim counts as a disagreement, not as "unconfirmed". This is where version claims are
settled: the settler finds a citation that names the version, or records the claim as incomplete and moves it to
`ledger-candidates.jsonl` as `unverified`. None of this is left for a later phase.

## Done means

Phase 1 is finished when all of these hold, each checked by script:

- `python tools/corpus/common/lint-catalog.py catalog/<fs>/cases.jsonl --done` reports nothing: no hedged wording or soft verdicts,
  no "unknown" values, no case without a citation and quote, without `since` or without `written_by`, no negative claim without
  `searched`, no `incomplete` entry left
- `python tools/corpus/common/check-citations.py catalog/<fs>/cases.jsonl catalog/<fs>/sources.json` reports nothing
- every file under the `paths` in `sources.json` was read by a worker (its log says so) or is in `sources-skipped.tsv` with a reason,
  and every citation names a file inside `paths` (step 6a)
- the unmapped-anchor report is empty
- every review round is finished: every disagreement settled in the record, every unit above 1% redone and reconciled
- every case whose subject is a volume-wide setting with several values has `variants`
- `catalog/<fs>/` holds only the files listed in conventions section 1
- the kept scripts (fetch, extractors, checks) run from a fresh shell with only `CORPUS_SRC` set and the setup in
  `tools/corpus/README.md`, and contain no machine paths
- nothing that a later phase needs exists only in a reply: worker summaries and your own notes to the user have been turned into
  fields, `notes`, `ledger-candidates.jsonl` or `report.md`

If the report you are about to write contains "pass to phase 2" or "the next phase will check", that item belongs in the catalog
instead.

## Rerunning

On a newer driver version, or to pick up what was missed:

1. Update `sources.json`; run `fetch-sources.sh` and the existing anchor scripts, and diff the lists against `anchor-map.tsv`.
2. Dispatch workers (briefs from the template) only for anchor items now unmapped, and one worker per changed area of the driver's
   own source directory since the previous release.
3. Append new cases with new IDs. Never rewrite or renumber existing ones; retire them if they are wrong.

## Report

Write `catalog/<fs>/report.md`, short, with only what the structured files do not hold:

- **Summary:** cases by status, anchor items mapped and not-relevant, and the counts from every review round (claims checked,
  agreed, corrected, redone).
- **Rules and decisions applied** during the run, each with its reason: anything the skills left open that the run had to settle,
  documentation and code that disagree and which was followed, records folded, split or retired as a group.
- **Notes for Phase 2:** build hosts, configure flags, kernel configuration, images to keep before a migrating mount.

No lists that repeat the structured files. Questions for the user go to the user in your message, not into the repository: anchor
items set aside as not-relevant, cases retired, and any decision only a person makes. Their answers land in the records or in the
report's decisions.
