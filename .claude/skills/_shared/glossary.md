# Corpus glossary

The one place the corpus's words are defined. `DESIGN.md`, `conventions.md` and every `corpus-*` skill use these meanings; where a
document needs more detail it points here and adds it, it does not redefine. A term with two meanings in use today is marked
**Open** with both meanings until the user decides.

**Record vocabulary is not defined here.** The fields of a case and an invariant, their allowed values (statuses, reader and
checker words, `checksum`, retirement reasons), past forms, placement and writer roles are defined once, with the test for each
value, in [record-format.md](record-format.md); the rows below name a word and point to its section.

## Phases

| Term | Meaning |
|---|---|
| Phase 1: Discover | Read the sources; write the catalog (cases, invariants, writer recipes, ledger, variation table). Spends its effort on recall. Rerun against newer source versions; never finished for good |
| Phase 2: Construct, observe and plan | Build each case on a scratch image with the official programs, prove it, observe the reference reader and checker; then pack the built cases into images (the image plan). Where truth is established |
| Phase 3: Build images | Run each image recipe on the origin driver; produce the corpus image and its build record |
| Phase 4: Describe | Write each image's manifest from oracles and check that every planned case is in it (evidence) |
| Phase 5: Consume | Run a parser (DiscUtils) against the images and manifests; record deviations. The only parser-specific phase |

## What is tested

| Term | Meaning |
|---|---|
| Feature | A capability of the format: extents, inline data, a differencing disk. Groups cases; not itself tested |
| Case | One on-disk form a reader must handle, with an ID (`EXT4-SYMLINK-004`). The unit of coverage. Names a form, never an operation |
| Form | What a case describes: the bytes and structures as they sit on disk. "Scenario" is the one-line text of a case's form (the `scenario` field); in prose, use case or form |
| Past form | A form no writer produces at its latest release; still a case, still built (record-format section 2) |
| State | A condition a whole image is in: clean, dirty journal, orphans present, mid-migration. An image holds exactly one |
| Invariant | A rule every valid image obeys (a field range, a checksum, a non-overlap); its record is in record-format section 3 |
| Break | The targeted edit that violates an invariant, applied to a copy of a base form; how Phase 2 makes the failure image (record-format section 4) |
| Variation | The ways an object can differ (name length, casing, directory format). `variation.tsv` lists them per object with the cases that cover each value; completeness is judged against it |
| Variant | A setting whose every value must appear in some image (the `variants` field, record-format section 6) |
| Reserved group | The reserved or unused fields of one structure, taken together: one record per group |

## Who acts

| Term | Meaning |
|---|---|
| Origin driver | The authoritative implementation of the format: the Linux kernel for ext4, Windows for NTFS and VHDX |
| Writer | A program that produces forms. Its roles, and why a debugging tool is never one, are in record-format section 9 |
| Reader | A program that reads images. The reference reader decides where a form nobody writes goes (record-format section 8) |
| Checker | The format's consistency checker (e2fsck, xfs_repair). Its verdict on one repair run gives its word (record-format sections 7 and 10) |
| Parser under test | The reader being tested in Phase 5 (DiscUtils). Never a source of truth |
| Oracle | A tool independent of the parser under test that reports what an image holds; used for proofs and manifests |
| Era | When a form appeared or stopped: `latest`, or the older writer and release that still produces it |

## How things are placed

| Term | Meaning |
|---|---|
| Placement | Deciding whether a form is a case or an invariant (record-format section 8) |
| Tolerated | Accepted by both the reference reader and the checker; a case (record-format section 8) |
| Reader-only | A case no writer produces (or none creates); built by a field edit (record-format section 2, `status`) |
| Invariant by transitivity | A form that fails only below the format (e.g. at the block device); still an invariant (record-format section 8) |

## What is made

| Term | Meaning |
|---|---|
| Catalog | `catalog/<fs>/`: cases, invariants, writer recipes, ledger, variation table, writers, rules, sources. The output of Phase 1 |
| Catalog README | `catalog/<fs>/README.md`, the catalog's one living document: format, Current as of, State, Known gaps, For the next phase, and the feature registry (one line per feature prefix and invariant area). Every skill that changes the catalog updates its sections |
| Current as of | The source versions a catalog is complete for, in its README. Phase 1 is never finished for good; this line is what "done" means, and IDs are permanent from the first one |
| Rules file | `catalog/<fs>/rules.md`: the frozen scope and format-specific rulings for one format, naming the record-format version it follows |
| Record format | `_shared/record-format.md`: the one source for the record, its vocabulary, placement and the general rulings, versioned |
| Ledger | Version-survey records: format changes over time and what each decides (e.g. "older driver needed") |
| Scratch image | A throwaway image made in Phase 2 to build and prove one case. Never shipped |
| Subject / control | The scratch image with the case, and the nearest ordinary image without it; the proof must pass on one and fail on the other |
| Trigger | The script that creates a case's form (`triggers/<CASE-ID>.sh`) |
| Proof | The script that shows the form is on disk, from a dump, not from side effects (`proofs/<CASE-ID>.sh`) |
| Proven | Status of a case whose trigger and proof both worked. Other statuses: `hypothesis`, `reader-only`, `could-not-trigger`, `not-relevant`, `retired` |
| Image | A corpus image: one built in Phase 3 from the image plan, holding many cases. Unqualified, "image" means this |
| Image plan | The Phase 2 table of which image covers which case IDs, under which format configuration; plus the not-covered list and the image count |
| Format configuration | One set of format-time options (block size, feature flags). Chosen by pairwise covering |
| Kitchen-sink image | An image holding every case that can coexist under one configuration |
| Micro-image | The smallest image showing one state or one mutually exclusive case |
| Metadata-only image | An image of a huge geometry with file data dropped (`e2image`, `xfs_metadump`) |
| Build record | How an image was made: plan entry, recipe with case IDs per step, versions, hash |
| Manifest | What an image holds, from oracles, and how it was made. The contract a parser is tested against |
| Evidence | Per image, each planned case's proof run against the built image |
| Deviation | A recorded, known difference between the parser under test and the manifest |

## Recipe and build

| Term | Meaning |
|---|---|
| Build method | How a case is made: by a writer, or by a field edit (debugging tools included) |
| Field edit | A build that writes exact bytes at exact offsets into a base form (record-format sections 4 and 5) |
| Route | One way to build a case: an entry of `build` (record-format section 4) |
| **Open: recipe** | Used two ways today: (1) a **writer recipe**, an operation that is not a case (resize, convert) kept in `writer-recipes.jsonl`; (2) the Phase 3 script that builds an image (`recipes/<image>.sh`). Until decided, always qualify: writer recipe, image recipe |
| **Open: build** | Used two ways: building one case on a scratch image (Phase 2, the `build` field) and building a corpus image (Phase 3, `corpus-build`). Until decided, say "build a case" or "build an image" |

## Running the work

| Term | Meaning |
|---|---|
| Orchestrator | The session that runs a `corpus-*` skill: writes briefs, runs the queue, asks the user; never rules and never reads raw sources |
| Worker | A subagent with one bounded unit, its brief and its own folder |
| Unit | One bounded piece of work for one worker |
| Round | One pass of produce, review and fix over a set of units |
| Open entry | A question on a record (`open`) that only the user or a dispute settles; no "Current as of" line is written while any remain |

## Auditing

| Term | Meaning |
|---|---|
| Audit | Phase 1's last step (corpus-audit): independent agents attack the finished catalog from the sources and report only what is wrong or missing |
| Auditor | A worker of one wave with one starting point; reports findings, never fixes |
| Wave | One round of auditors seeded together, checked, judged and fixed before the next |
| Starting point | What makes auditors differ: their material (source slices or records), lens, reading order and name |
| Slice | A piece of one source file (up to about 1,500 lines, cut at a heading or blank line) given to a source auditor |
| Lens | The angle an auditor attacks from (a fuzzer author, a historian of versions, an image-builder) |
| Twin | An auditor of the first wave given exactly another's slices with a different starting point; twins' overlap is a first estimate of what auditors miss |
| Wave limit | The number of whole-catalog audit waves after which Phase 1 is "accepted at the wave limit" (`rules.md` section 0, default three; corpus-audit) |
| Finding | One claim that the catalog is wrong (`wrong`), lacks a form (`missing`) or misstates a specification (`silent`), with a verbatim source quote |
| Group | Findings of several auditors about the same problem, judged once |
| Judge | The Opus worker that rules on a group: confirmed (major or minor), rejected, or spec-silent |
| Major finding | One that would change a test: offset, size, value, version, placement, writer, option, build or expected behaviour wrong, or a form missing |
| Sampled audit | A judge's verdicts on a random, stratified sample of one round's changes, giving the round's error rate with an interval |
