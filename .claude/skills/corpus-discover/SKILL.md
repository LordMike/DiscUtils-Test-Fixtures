---
name: corpus-discover
description: Phase 1 of the disk format conformance corpus - discover the scenarios a reader of a filesystem or disk format can meet, and write them as a catalog of numbered cases with enough structure for Phase 2 to build each one. Use this when asked to find, list or enumerate the features, on-disk structures, scenarios or test cases of a format (ext4, Btrfs, XFS, NTFS, VHDX, ...), to start a catalog for a new format, to extend a catalog with missed scenarios, or to rerun discovery against a newer driver version. Also use it when asked "what should we test for <format>?".
---

# Discover: find every scenario a reader can meet

Produce `catalog/<fs>/cases.jsonl`: every form the format can take on disk that a reader might meet and have to handle, each as a
numbered case that says how to build it. The catalog is a reader test plan, not an encyclopedia. Do not look at any parser's code to
decide what is worth listing; a case exists because the format has it.

**The goal: no image in the wild falls outside the case set.** When all cases are covered, we can reasonably say we will not meet an
image with a longer file name, a casing, a directory format or any other variation we have never seen. Completeness is measured by
`catalog/<fs>/variation.tsv` (step 5): every structure's dimensions of variation, partitioned into classes, each class with a case.
The goal has a limit: classes come from what the specification, the reference reader and writers and known writers define or
produce. A variant no source documents and no known writer produces is not hunted for, and no one searches the wild for sample
images; it is indistinguishable from corruption and is recorded, if at all, as an invariant (the reader rejects or ignores it).

This is discovery. Phase 2 (`corpus-prove-case`) builds every case on a running system and observes the official reader and checker;
that is where truth is established. So a wrong claim here is cheap and a missed scenario is expensive. Spend the effort on recall:
two independent enumerations, the variation table, and source coverage as a recall aid. Spend exactness only
where Phase 2 runs the record as written: field-edit offsets and sizes, option keys, the files an image consists of.

Read [../_shared/conventions.md](../_shared/conventions.md) first: roles and the review pipeline (section 0), layout, the record
(section 3), and the default scope (section 7).

## Workers

You are the orchestrator. You choose the sources, write briefs, put units in `driver.py`'s queue, read its tables and exceptions,
and report. You do not read the source yourself, and you make no rulings: a question the rules file does not answer goes to the user.

| Step | Unit | Worker writes (under `.corpus-work/<fs>/`) | Model tier |
|---|---|---|---|
| 0. Pre-flight | (orchestrator), then the pilot: two areas through steps 3-5 | `catalog/<fs>/rules.md`, run plan in `STATE.md` | - / mid |
| 1. Sources | (orchestrator) | `catalog/<fs>/sources.json` | - |
| 1. Fetch | one worker: fetch every source, then `follow-includes.py` | `tools/corpus/<fs>/fetch-sources.sh`, the cache, headers to add | mid |
| 2. Anchors | one worker per anchor list | extractor in `tools/corpus/<fs>/anchors/`, its TSV, a self-check | mid |
| 2b. Writers table | `build-writers-table.py`, then one check worker | `catalog/<fs>/writers.tsv` | script / mid |
| 3. Enumerate | two passes per area, sliced differently | `enumerate-<pass>/<area>/out.jsonl` (stubs) | mid |
| 4. Elaborate | one worker per 10-15 stubs | `elaborate/<unit>/out.jsonl` | mid |
| 5. Variation | one worker per structure or structure group | `reader/<structure>/out.jsonl`, its rows of `variation.tsv` | mid |
| 6. Interactions | one worker per shared resource | `interactions/<resource>/out.jsonl` | mid |
| 7. Map | one worker per anchor list with unmapped keys | `map/<list>/out.tsv` | small |
| 8. Coverage | script triage, skim per directory, one reading worker per flagged group | `coverage/...` | script, small / mid |
| Review | per unit of steps 3 to 8: the fixed pipeline of conventions section 0 | `<step>/review/<batch>.jsonl` | small, mid to settle |

Every brief starts from [../_shared/brief-template.md](../_shared/brief-template.md).

## 0. Pre-flight: scope, pilot, frozen rules (orchestrator)

1. **Scope.** The default scope is conventions section 7: naming the format implies it. Write `catalog/<fs>/rules.md` from
   [../_shared/rules-template.md](../_shared/rules-template.md). Decide the format family (conventions section 2).
2. **Run plan.** Record in `STATE.md` the steps, the areas and a budget per step, in units or hours; give it to `driver.py`.
3. **Pilot.** After steps 1, 2 and 2b, run two areas through steps 3 to 5 with the review pipeline: one structural area (the
   superblock or header) and one tool-heavy area (format options, a debugging tool's commands). Collect every scope question the format
   raises (a wrapper format, a peer writer, a reserved field group, a migration path) and the rules the template lacks.
4. **Ask every scope question at once.** Write each answer into `rules.md`, marked (user, date).
5. **Freeze `rules.md` as version 1**, then dispatch the other areas. The pilot's records are migrated to version 1 by script.

## 1. Authority, sources and writers (orchestrator), then fetch (worker)

**Name the authority** and its class (conventions section 1): an open driver's code at its tag, a vendor specification with its
revisions, or a reverse-engineered description. **Name the writers and readers with their roles** (conventions section 3, "Writers"):
reference writers including predecessor drivers of the same format, common writers whose forms a reader will meet, and the reference
reader. Write `catalog/<fs>/sources.json` with each source at an exact version, each writer's role and its source paths, and the
authority. On a rerun, keep the old content as `previous`.

**Work off now.** The newest non-rc mainline tag of the driver, the newest release of the tools, the documentation at the driver's
tag. Older versions come in through past forms (step 4) and `corpus-version-survey`. Fetch with history (`--filter=blob:none`).

**Paths.** The driver's own directory, its journal or log code, the headers that define its on-disk structures and ioctls (including
`uapi`), shared code it calls (encryption, verity, name folding, xattrs, quota), the format documentation and release notes, and the
tools' structure header and format, tune, check and debug programs. For ext4: `fs/ext4/`, `fs/jbd2/`, the ext4, jbd2, fscrypt and
fsverity headers, `fs/crypto/`, `fs/verity/`, `fs/unicode/`, `fs/quota/`, `Documentation/filesystems/ext4/`; e2fsprogs `lib/`,
`misc/`, `e2fsck/`, `debugfs/`, `resize/`, `contrib/android/`, `doc/`. Each writer brings its paths: a predecessor driver's code
(`fs/ext3/`, `until: v4.3`) is fetched at a tag where it exists, and only its files that write on-disk structures need coverage.

**A closed driver** (NTFS, ReFS, VHDX on Windows) has only documents: specifications and vendor documentation at recorded revisions.
Nothing on the session's machine is a source. What the documents do not say about the reader is `unobserved`; Phase 2 observes it.

**Fetch.** One worker writes `tools/corpus/<fs>/fetch-sources.sh`: it reads `sources.json`, fetches each source into
`${CORPUS_SRC:-$HOME/.cache/corpus-src}/<repo>/<tag>` (`git clone --branch <tag> --filter=blob:none --sparse`, then
`git sparse-checkout set --no-cone <paths>`), writes the resolved commit back, fails if a path is missing, and fetches an older tag
on request (`--tag v3.16`). The same worker then runs `follow-includes.py`, which follows `#include`s one level from the driver's own
files (project headers only) and the call targets the extractors know, and lists files not yet in the paths. Add them before step 2.

## 2. Extract the anchor lists by script (workers, one per list)

Research alone cannot tell you what it missed. Anchor lists can. Extract by script, one TSV per list into `catalog/<fs>/anchors/`.

**On-disk lists are the case sources**, and every row maps to a case or is set aside with a reason (step 7):

- fields of every on-disk struct; feature flag bits with their class; inode or file-record flags and file types; enum values; the
  format's extension points (xattr namespaces, attribute and stream types)
- for a specification: `spec-anchors.py` extracts every MUST, SHOULD and MAY sentence and every layout-table row (field, offset,
  size). The sentences seed invariants; the layout rows are the struct-field list and the source of field-edit offsets.

**Recipe lists are hints, not case sources:** format-time and tune options, debugging-tool commands, mount options, ioctls,
configuration keys and environment variables. They give `build` its vocabulary (option keys for `requires`) and may point at a meaning
no on-disk list shows yet. They are not mapped row by row and not counted in coverage. An option with no on-disk effect is out of
scope.

Every row carries the anchor key `item|group|value` (empty parts allowed: `mkfs.ext4|-O|bigalloc`, `feature-flags|incompat|EXTENTS`)
and a pointer (`path:line`). The map, the merges and every check join on the key.

Every extractor narrows by text first and parses only the files that matter, with time limits; uses a real parser for struct fields
(libclang, clang's AST dump, pycparser), not regular expressions; exits non-zero when an expected input or table is missing or a parse
fails, so a short list cannot pass as complete; has a self-check that counts the items a second way; and takes `--at-tag` so the
version survey can rerun it. It declares, per input file or table, the tag from which that input is required: before it, a missing
input gives one "not present at <tag>" row instead of a failure. Struct offsets and sizes must be exact: field edits use them.

## 2b. Build the writers table (script, then one check worker)

`build-writers-table.py` builds `catalog/<fs>/writers.tsv`: one row per writer and option or path, its role, its coarse era (first
release or format version that has it) and a pointer. One worker checks the table against the sources and fixes rows it can point
to. Records spell writers as the table does; `lint-catalog.py` checks it.

## 3. Enumerate stubs, twice (workers)

Finding scenarios and filling records are separate steps, so that recall can be measured.

**A stub** is the case ID, the one-line scenario, its anchor keys and one pointer. Nothing else.

**Two passes, sliced differently.** Pass A takes each area by on-disk anchor list (its structs, fields, flags, enums); pass B by source file (the
files the area's code and documents live in). Neither sees the other's output. A script unions them by anchor key and pointer;
`find-dups.py` proposes matches the key does not settle, and one Sonnet unit per area decides them. The stubs only one pass found
measure recall: report their count per area.

**Number cases, not features, and not options.** "Extents" is a feature. Its cases are its distinct on-disk forms: in the inode,
tree depth 1, depth 2 or more, an unwritten extent, an extent past block 2^32. Ask of each feature: in how many ways can this look on
disk, and where are the thresholds at which the reader's interpretation changes? Each such form and each side of each threshold is a
stub. Cases come from on-disk meaning (conventions section 3, "Where cases come from"): one per value class a reader interprets
differently (layout, size, which fields are valid, which algorithm applies); plain data (counts, timestamps, UUIDs, labels) gets one
representative case, its edges coming from step 5; an enum gets a case per value only where the reader branches on it, otherwise a
representative and an unknown-value invariant. A tool or mount option is never a stub of its own: it is a recipe for a case, and an
option that reaches a meaning already listed adds a recipe to that case.

**A case names an on-disk form.** An operation (resize, compact, convert) or invisible writer behaviour goes to
`writer-recipes.jsonl`; the forms it leaves on disk are stubs.

**Areas and IDs.** Areas (data layout, directories, names, links, attributes, timestamps, journal or log, allocation, quotas,
encryption, compression, snapshots, ...) are independent units. Each brief gives the area's paths, its anchor slice, the first free
case number per feature, and its output folder. Together the briefs cover all of `sources.json`. IDs are fixed at the union.

**References between areas.** A worker that meets a topic another area owns does not write a stub for it. Where a record points at a
case in another area (`interacts_with`, `requires`), it writes `ref:<area>/<short description>`, never a guessed ID. Each placeholder
becomes a gated item in `driver.py` for the owning area, which resolves it to an ID or adds the stub. The merge refuses to finish
while any is open.

## 4. Elaborate the stubs (workers, 10 to 15 records each)

Each unit fills the record fields of conventions section 3 for 10 to 15 fixed-ID stubs of one area. It adds no IDs: a scenario it
finds without a stub goes in its summary as a lead and becomes a stub by the same route as a cross-area reference.

What matters most:

- **`build`.** How Phase 2 makes it: the writer and options and the era, or the field edit with exact offsets from the anchors. A
  form no writer produces is still a case (`reader-only`, built by a field edit) or an invariant: conventions section 3, "Where a
  form goes".
- **`requires` / `excludes`** with option keys from the anchors; `variants` for volume-wide settings; `files`, `device`,
  `reader_parameters` and `lookup` where they apply.
- **`expected`**: what the sources say the reference reader and checker do, or `unobserved`.
- **Past forms.** When code or documents say "in the past we did X" (a compatibility branch, a legacy flag, a fallback for old
  volumes), record the past form and the current form, linked by `supersedes` / `superseded_by`, the past one with an older era.
- **Version-dependent items** (a changed default, a removed option, a migration) go as a line to `ledger-candidates.jsonl` for the
  version survey.
- **`confidence`** honestly: `sourced` or `hypothesis`. A scenario without a source is still recorded.

Also look for what anchor lists do not catch: names (maximum length, invalid bytes, names differing only in case, reserved names,
alternate name forms with `lookup` vectors); timestamps at and beyond each limit, sub-second precision; numeric limits (largest IDs,
link counts, sizes, depths); sparse layout (holes at start, middle, end, all hole); states (unclean journal, orphans, error flags,
interrupted operations).

## 5. Partition each structure's variation (workers, one per structure)

This step is the completeness criterion. Transcribing the sources misses the forms where readers fail, so after elaboration one unit
per structure (or small group) asks: what can vary in this structure across the images a reader will meet? It lists the dimensions of
variation, partitions each into classes, and gives each class a case or an invariant, writing its rows of `catalog/<fs>/variation.tsv`
(`structure`, `dimension`, `class`, `ids`; a class with no case yet gets a new stub). Dimensions to check for every structure:

- **lengths and counts:** 0, 1, typical, the format's maximum, and where a value spills into another block or a different
  representation (a name too long for the inline slot, a directory that outgrows one block, an attribute that leaves the inode);
- **character set, encoding, casing and normalisation:** invalid bytes, names differing only in case or in normalisation form, code
  pages, with `lookup` vectors where matching is the point;
- **alternative representations of the same data:** linear, hashed and inline directories; direct, indirect and extent mapping;
  resident and non-resident attributes;
- **nesting and depth:** tree depth 1, 2 and the maximum; chains of parents (a middle file missing or partial, a child larger than its
  parent, mixed block sizes, a cycle);
- **ordering:** sorted and unsorted entries, out-of-order log records, entries split across a ring end;
- **holes, sparse and unwritten regions:** at the start, middle and end, all hole, unwritten extents;
- **field values:** for each value class a reader interprets differently, a case; for plain data, the edges (minimum, maximum,
  out-of-range, non-zero reserved slack); for an enum, the values the reader branches on and an unknown value;
- **versions and feature combinations that change the layout:** each layout-changing feature on and off, each pair that shares a
  field or space;
- **redundant copies, damaged and interrupted states:** two copies that disagree, one bad copy, a checksum that fails on one copy, a
  dirty log on a read-only open or in a parent of a chain, an interrupted operation;
- **device and reader parameters:** sector size (512, 4096, 2048), a device grown after creation, a truncated file, a view
  preference the result depends on.

Classes come from what the sources define or produce (the limit above): a class the specification or the reference reader defines
is in, even when no writer produces it; a variant nothing documents and no known writer produces is treated as corruption, an
invariant at most. Each class becomes a case or an invariant lead by "Where a form goes", built by a field edit when no writer
produces it. Retire a form
only when no reader could meet it. The new stubs are elaborated as in step 4. Review of this step asks the completeness question
directly: could a real image fall outside every class listed here?

## 6. Interactions (one worker per shared resource)

A feature that applies to several kinds of object is one set of cases with `applies_to`. A separate interaction case exists only when
combining two features changes the on-disk form or the logic to read it: they share a field, a fixed-size area or a pointer. From the
struct-field anchors, find the fields more than one area touches, and give each such shared resource to one worker.

## 7. Map every anchor key (workers per list)

`catalog/<fs>/anchor-map.tsv` maps each key of the on-disk anchor lists (structs, fields, flags, enums, spec layout rows) to case IDs,
or to `not-relevant` with a reason. Many keys share a case: a field of plain data maps to its representative case, an enum value the
reader does not branch on to the representative. `unmapped-anchors.py` reports the keys left. For each list with unmapped keys, one
worker maps each key or writes the missing stub. Repeat until the report is empty. Recipe lists (options, ioctls, configuration) are
not mapped.

## 8. Source coverage: a recall aid

Source coverage is not the measure of completeness (step 5 is); it finds structures and meanings the other steps missed. Every file
under the `paths` is triaged once, and nothing is skipped by a rule fixed in advance:

1. `coverage.py` lists every file under `paths`, marked read (a worker's log says so) or pointed to.
2. `triage-uncovered.py` greps each uncovered file for the names of structures, fields, flags and enum values from the on-disk
   anchors, and for block I/O calls. Flagged files go to reading.
3. A small-tier worker per directory skims the unflagged files by name and first lines, and sets aside those that cannot affect the
   on-disk format (build glue, translations, man pages, test harness code, in-memory-only code). A checker's test suite (e2fsprogs
   `tests/`) is set aside with the reason "read by corpus-invariants". Anything unsure goes to reading. Set-aside rows go to
   `sources-skipped.tsv`.
4. A mid-tier worker per reading group of about 10,000 lines reads the flagged files and adds stubs, elaborated as in step 4, and
   adds any structure or dimension it finds to step 5.

## Review

Every unit of steps 3 to 8 goes through the fixed pipeline of conventions section 0, "Review rounds": produce, gates, one review that
asks what scenario is missing and whether each record can be built, one settle, gates, one re-review of the changed records, then
anything still disputed is noted, marked `hypothesis` and put to the user. Later changes are fix units with lists checked by
`check-fix-scope.py`; no area is redone. Settle each area as soon as its reviews are back.

## Done means

The completeness criterion comes first: every structure has its rows in `variation.tsv`, every class there names a case or
invariant, and the review of each structure answered "no" to "could a real image fall outside every class listed here?" (or its
yes became a case). The rest is checked by script:

- `lint-catalog.py catalog/<fs>/cases.jsonl --done` reports nothing: schema and vocabulary, every link resolves and is mirrored, no
  duplicate ID, writer names from `writers.tsv`, every live case has a `build` and an `expected.reader`
- `check-citations.py` finds every pointer in `cases.jsonl` and every anchor TSV
- no record in `cases.jsonl` or `invariants.jsonl` has an `open` entry (`lint-catalog.py --done` counts them)
- `find-dups.py` reports no undecided pair
- `lint-catalog.py` finds every ID in `variation.tsv` in `cases.jsonl` or `invariants.jsonl`, and every structure of the struct-field
  anchors in `variation.tsv`
- `coverage.py` reports every file under `paths` triaged: read, or in `sources-skipped.tsv` with a reason (a recall aid)
- `unmapped-anchors.py` reports nothing
- `driver.py` reports no open unit and no open gated item, and every fix unit passed `check-fix-scope.py`
- every unit went through the review pipeline once; every disputed record is noted and its question put to the user
- `rules.md` is frozen and every record was written under its current version
- `catalog/<fs>/` holds only the files listed in conventions section 1; kept scripts run from a fresh shell with only `CORPUS_SRC` set
- nothing a later phase needs exists only in a reply

A step that reached its budget first is not done: the report says so, with what is left.

## Rerunning

1. Update `sources.json`; run `fetch-sources.sh`, `follow-includes.py` and the anchor scripts, and diff the lists against
   `anchor-map.tsv` by key. Rebuild `writers.tsv` and check the changed rows.
2. Enumerate stubs for the unmapped keys and for the areas whose source changed; elaborate and review them as above.
3. Append new cases with new IDs. Never renumber; retire what is wrong.

## Report

`catalog/<fs>/report.md`, short:

- **Summary:** cases by status and confidence, structures and classes in `variation.tsv`, anchor keys mapped and not-relevant, stubs
  only one enumeration pass found (recall), scenarios the variation step, coverage and the reviews added, records left disputed.
- **Decisions applied:** the `rules.md` version and its changes.
- **Budget:** per step, budget and use; any step that hit it, and what is left.
- **Notes for Phase 2:** build environments and older writers needed, images to keep before a migrating mount, the writer recipes.

Questions for the user go to the user as soon as they arise, not into the repository.
