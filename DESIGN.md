# Filesystem conformance corpus: approach and pipeline

4 December 2026

## Purpose and scope

The goal is a set of filesystem disk images, each with a machine-readable description of exactly what it contains, that any filesystem parser can be tested against. DiscUtils is the first consumer, not the only one.

DiscUtils was ported from .NET Framework to .NET Core, and its current unit tests are thin. They do not tell us whether DiscUtils reads a filesystem the way the filesystem's own driver does, and they do not protect a refactor from silently losing or inventing data. This corpus is meant to fix both.

### What it gives us

- **Parity with the original filesystem.** For each image we know what the real driver sees. Any difference between that and what DiscUtils reports is a concrete, listable gap.
- **Safe refactoring.** Once DiscUtils' output for an image is recorded, any later change that alters that output is caught.
- **A seed set for mutation fuzzing.** Valid images that exercise every feature are the best starting point for a fuzzer.
- **A check on the write path.** The same tooling, run in reverse, can verify images that DiscUtils writes.

### What it is, and is not

Strictly, this is a conformance corpus with an independent oracle, not fuzzing. Fuzzing mutates inputs and looks for crashes. This corpus holds valid images produced by real drivers, and asks whether a parser reads them correctly. The two complement each other, and fuzzing is covered at the end of Phase 5.

### Filesystems in scope

The approach is meant to work for any filesystem: ext2, ext3, ext4, Btrfs, XFS, NTFS, FAT, exFAT and others. Each filesystem gets its own catalog, plan, images and manifests. The pipeline and the manifest core are shared.

### Terms used in this document

| Term | Meaning |
| --- | --- |
| Origin driver | The authoritative implementation of a filesystem: the Linux kernel for ext4, Btrfs and XFS; Windows for NTFS |
| Feature | A capability of the filesystem, e.g. extents, inline data, alternate data streams |
| Case | One specific, testable form of a feature, e.g. "extent tree of depth 2 or more". The unit of coverage |
| State | A condition the filesystem can be in, e.g. clean, mid-transaction, with orphaned inodes |
| Recipe | The script that builds an image on the origin driver |
| Manifest | The description of what an image holds, produced without the parser under test |
| Oracle | A tool that reports what is in an image and is independent of the parser under test |
| Deviation | A recorded, known difference between a parser's output and the manifest |

## Principles

Four principles drive every later decision. Where a phase has to make a trade-off, it is resolved by going back to these.

### 1. Features first, with no regard for the parser

Test cases are derived from what the filesystem can do, never from what DiscUtils happens to implement. A case exists because the filesystem has the feature, whether or not any parser supports it today.

Features are discovered from three sources:

- existing knowledge of the filesystem
- its documentation and on-disk format specifications
- the source code of the origin driver and its tools, where available

Images must exercise both features and their states. A half-applied journal is as much a test case as a symlink is.

### 2. Origin built

Every image comes from the true driver for its filesystem. Linux produces all ext4 images; Windows produces all NTFS images. No image is ever written by DiscUtils or any other third-party implementation, because that would test one guess against another.

- **Driver version.** The latest version is the default. Older drivers are loaded where the version survey finds a structure the newest driver no longer writes, a volume the newest driver migrates on mount, or a change that is not forward compatible. See Versions and format evolution.
- **Manipulation is a last resort.** Some states cannot be reached by official means, for example an interrupted operation. In those cases an image may be altered after the fact, as lightly as possible, and the manifest must record exactly what was done.

### 3. As few images as possible

Every extra image adds test-suite complexity and storage. An image can be gigabytes in logical size, even when mostly empty.

- One image can hold one of every file type, name type, directory type, tree depth and so on. Most cases coexist happily.
- Some features or states are mutually exclusive. Those get their own images, and each of those should be the smallest reproduction that still shows the feature.

### 4. Manifests from an independent source

An image may be impossible or expensive to revisit. Producing it can need a specific operating system, a specific version, or hours of work. So each image ships with a manifest that lets a test decide, with no access to the origin system, whether a parser read the image correctly.

The manifest has two parts:

- **How it was made.** The sequence of operations: this API call, then that one, this file created, that one removed. Reproduction should be possible, even if we rarely do it.
- **What it holds.** The complete list of objects and their attributes as the origin driver sees them. The contract is: you should find exactly these files, directories, names, attributes and security descriptors, and nothing else.

Two things make the second part hard, and Phase 4 is designed around them:

- **Choosing what to describe.** Short of dumping every structure to text, any manifest is a selection. A plain file listing lacks sizes. Add sizes and it still lacks SDDL strings on Windows, or symlink targets, or extended attributes. The schema has to be able to grow without invalidating what was captured earlier.
- **Independence.** DiscUtils cannot be the source of the manifest. The description must come from the origin driver or from tools that are independent of the parser under test.

## Pipeline overview

The work is a pipeline of five phases. Each phase produces one artefact, and the next phase consumes it.

```mermaid
flowchart LR
    V([New driver version]) -. rerun, append cases .-> P1
    P1["1 Discover<br/>Scenario catalog, failure scenarios, version ledger"] --> P2["2 Construct and observe<br/>Cases built and observed, image plan + not-covered list"]
    P2 --> P3["3 Build images<br/>Images + build record"]
    P3 --> P4["4 Describe<br/>Manifests + evidence report"]
    P4 --> P5["5 Consume<br/>Deviation list + snapshots"]
    P4 -. case not proven: fix the recipe .-> P3
    P5 -. unreached parser code or unexplained structure: a missing case .-> P1
```

Solid arrows are the forward flow; dashed arrows are feedback. Phases 1 to 4 are parser-independent; Phase 5 is per parser.

| Phase | What it does | Artefact | Nature of the work |
| --- | --- | --- | --- |
| 1. Discover | Find every scenario a reader can meet, from the sources, with enough structure to build each one | Scenario catalog, one per format: cases with build recipes, a variation table per structure | Research-heavy, rerunnable; recall matters most |
| 2. Construct and observe | **The building part.** Build each case on a scratch image with the official programs on a running system, prove it is on disk, observe what the official reader and checker do; then pack the built cases into as few images as possible | Cases proven and observed, image plan | Building is mechanical; the image count needs human judgement |
| 3. Build images | Assemble the proven triggers into the planned images on the origin driver | Images plus build provenance | Mostly mechanical |
| 4. Describe | Dump each image with independent oracles, and prove each case is really present | Manifests plus evidence report | Mostly mechanical |
| 5. Consume | Run a parser against the images and compare with the manifests | Deviation list and snapshots | Per parser; DiscUtils first |

**Phase 1 discovers; Phase 2 builds and establishes the truth.** Every fact the corpus finally asserts about a case comes from Phase 2's observation on a running system. A Phase 1 error is therefore cheap (Phase 2 builds the case, observes and corrects it), and a missed scenario is expensive (nothing downstream finds it). Phase 1 spends its effort on recall, and is exact only where Phase 2 runs a record as written: field-edit offsets and sizes, option keys, the files an image consists of.

Phase 2 exists because discovering features and building images are different problems. Deciding which cases share an image is a design step of its own, and it is where the "as few images as possible" principle is enforced.

Phase 4 is separate from Phase 3 because describing an image also verifies the build. A recipe can run without error and still not produce the structure it was meant to.

### Feedback loops

The pipeline is not one-way. Three loops keep it honest:

- **Phase 4 back to Phase 3.** The evidence check shows a case did not materialise in the image. The recipe is fixed and the image rebuilt.
- **Phase 5 back to Phase 1.** Parser code that no image reaches, or a structure in an oracle dump that no case explains, points to a missing case in the catalog.
- **A new driver version back to Phase 1.** The catalog is rerun against the new version. Only new cases flow through the later phases; existing images stay as they are.

### Phases 1 to 4 are parser-independent

Nothing in Phases 1 to 4 knows about DiscUtils. Their output is a general dataset. Phase 5 is the only place a specific parser appears, which is what makes the corpus reusable.

## Phase 1: Discover

Phase 1 produces the scenario catalog: a numbered list of every form a reader can meet on disk, each with a build recipe and pointers to where it comes from. It is a research step, designed to be rerun. Its goal is that no image in the wild falls outside the case set: when every case is covered, we can reasonably say we will not meet an image with a longer name, a casing, a directory format or any other variation we have never seen. Completeness is judged per structure, by listing its dimensions of variation (lengths and counts, encoding and casing, alternative representations, nesting, ordering, holes, layout-changing versions and feature combinations, redundant copies, damaged and interrupted states), partitioning each into classes and giving each class a case. The goal has a limit: classes come from what the specification, the reference reader and writers and known writers define or produce. A variant nothing documents and no known writer produces is not hunted for; it is treated as corruption.

Cases come from on-disk meaning, not from what a tool can set: one case per value class a reader interprets differently, a representative plus edges for plain data, and a case per enum value only where the reader branches on it. Tool options, mount options and configuration are build recipes for those cases.

### Number cases, not features

"Extents" is a feature, but it is too coarse to cover. What has to be covered is each distinct form it takes on disk. The catalog therefore has three levels:

- **Feature.** A named capability, e.g. `EXT4-EXTENTS`.
- **Case.** One specific form of the feature, e.g. `EXT4-EXTENTS-003`, "extent tree of depth 2 or more". Cases are the unit of coverage. Everything downstream refers to case IDs.
- **State**, where applicable. A condition that cuts across features: clean, mid-transaction, orphaned, marked as having errors.

As an illustration, the extents feature would break down into cases such as:

- extents stored in the inode itself (tree depth 0)
- tree depth 1
- tree depth 2 or more
- an unwritten (preallocated) extent
- an extent located beyond block 2^32

### IDs are permanent

A case ID is never renumbered and never reused. A case that turns out to be wrong or obsolete is retired with a status, and its ID stays reserved. Plans, recipes, manifests and deviation lists all reference these IDs, so stability matters more than tidiness.

### What each case records

A record is structured where a script or Phase 2 consumes it, and prose everywhere else. The full schema is in `.claude/skills/_shared/conventions.md` section 3.

| Field | Content |
| --- | --- |
| ID, area, scenario | Permanent ID, the owning discovery area, one line naming the on-disk form |
| Build | How Phase 2 makes it: a writer with its options and era (latest, or which older writer), or a field edit with exact offsets on a named base form |
| Requires, excludes | Format options and other cases it depends on or cannot coexist with |
| Expected | What the reference reader and checker do, in a fixed vocabulary (reads as valid, refuses, uses a redundant copy, ...), and what a correct reader exposes; soft in Phase 1, observed in Phase 2 |
| Files, device, reader parameters, lookup | The image's files by role, the device geometry, the reader's choices, and name-lookup vectors, where they matter |
| Confidence | Observed (on a running system, Phase 2), sourced (a source states it), or hypothesis (inferred) |
| Pointers | Where it comes from: file and line, spec section, commit, anchor key. Leads, not proofs |
| Status | Hypothesis, reader-only, proven, could not trigger, not relevant, or retired, with a reason |
| Applies to, interacts with, supersedes | Placement, real interactions, and past and current forms |
| Notes | Prose: rationale, history, what a reader gets wrong |

Phase 2 adds the trigger, the proof and the observed behaviour. A case is not finished until it has both a trigger and a proof: a case that cannot be triggered cannot be built, and one that cannot be proven cannot be counted as covered.

The requires and excludes fields are what make the image plan possible. Examples: `bigalloc` excludes certain block sizes, and `inline_data` requires a minimum inode size.

### Completeness check

Research on its own gives no signal about what it missed. Three mechanisms give one:

- **The variation table.** Per structure, the dimensions of variation partitioned into classes, each with a case. Review asks of it: could a real image fall outside every class listed here?
- **Anchor lists.** On-disk lists extracted mechanically from the sources: feature flag bits, inode flags and file types, struct fields, enum values, extension points, and a specification's layout rows. Every item maps to a case or is marked "not relevant, because...". Tool options, mount options and ioctls are extracted too, but only as build-recipe vocabulary and recall hints; they are not mapped row by row.
- **Two independent enumerations.** Each area is enumerated twice, sliced differently, and the two are unioned; the difference measures recall. Source coverage, every file triaged once, is a further recall aid.

### Rerunning

The catalog records the exact sources it was built from: kernel tag, tools version (e.g. e2fsprogs), documentation commit. A rerun against a newer version then does three things:

1. Regenerates the anchor lists at the new version.
2. Looks only at anchor items that are unmapped, plus the changes to the driver's source directory since the recorded version.
3. Appends new cases. Existing cases are never rewritten, only retired.

The same rerun mechanism handles cases that were simply missed the first time. They are added as new IDs, and they flow through Phases 2 to 4 like any other new case.

### Overlapping features

Many features apply to several kinds of object. Extended attributes can sit on a file, a directory or a symlink. Listing every combination as its own case would multiply the catalog without adding information, so overlap is handled in three parts.

- **A case belongs to one feature and declares what it applies to.** The extended attribute cases live under the extended attribute feature only. Each has an "applies to" field listing the kinds of object it can sit on. There is no separate symlink-xattr, directory-xattr and file-xattr case.
- **The cross product is a placement rule in Phase 2, not more cases.** The plan guarantees that every pair of feature and object kind appears at least once somewhere in the corpus. This costs a few extra objects in the kitchen-sink image and no new IDs. Because the manifest lists every object with all its attributes, the pairing is checked by the ordinary conformance comparison.
- **An interaction becomes its own case only when the on-disk form or the reading logic changes.** The test is whether the two features share a resource. Such a case records "interacts with", pointing at both parents.

For ext4 the shared resources are few and can be listed:

| Shared resource | Who competes for it | Resulting interaction cases |
| --- | --- | --- |
| The 60-byte `i_block` area | Extent tree, block map, fast symlink target, inline data | Already separate cases per use |
| The inode's extra space | In-inode xattrs, inline data overflow (stored as an xattr), extra timestamp fields | Inline data plus other xattrs in one inode; an xattr pushed out to a block because inline data took the space |
| Block count field | Data blocks and the xattr block | A fast symlink that also owns an xattr block |
| The xattr block pointer | Extended attributes and ACLs | An ACL and an xattr in one block |

A directory with an extended attribute shares nothing in that table, so it gets no case of its own. A fast symlink with an external xattr block does: a reader that decides "fast or slow" from the block count being zero will misread it.

Interactions are found from two mechanical sources: struct fields used by more than one feature, which the anchor lists already extract, and places where one feature's driver code branches on file type or on another feature's flag.

### Sources of cases beyond the driver

The anchor lists catch format features. Some cases come from elsewhere and need deliberate attention:

- **Names.** Maximum-length names, names that are not valid UTF-8 (ext stores bytes), unpaired surrogates (NTFS stores UTF-16 code units), names that differ only in case, case-folded directories, trailing dots and spaces, DOS 8.3 short names, reserved device names, names in the NTFS POSIX namespace.
- **Timestamps.** Before 1970, after 2038, the limits of the extended ext4 epoch bits, sub-second precision.
- **Numeric limits.** Maximum uid and gid, maximum link count, largest file size, deepest directory tree.
- **Sparse layout.** Holes at the start, middle and end of a file; files that are entirely a hole.
- **States.** Dirty journal, orphan list, filesystem flagged with errors, interrupted resize, Btrfs mid-balance or with a log tree, NTFS with a dirty `$LogFile`.

## Versions and format evolution

Filesystems change over time, and a parser meets volumes written at every point in that history. The catalog therefore includes a version survey: where each filesystem records its version, what each value means, and which changes between versions produce cases of their own.

The survey is part of Phase 1. It is the step that decides when the latest driver is not enough and an older one has to be loaded to build an image.

### How drivers handle their own history

A driver that meets an older volume does one of four things, and each leaves a different trace on disk:

- **Reads old, writes old.** The old form is kept for as long as the volume lives.
- **Reads old, writes new.** Old structures stay where they are, and anything newly written takes the new form. The volume becomes a mix of both.
- **Migrates.** The driver or its tools convert structures, either automatically on mount or on an explicit command. Older drivers can often no longer read the result.
- **Refuses.** The driver has dropped support for the old form.

### Four ways a version is recorded

| Signal | What it looks like | Examples |
| --- | --- | --- |
| Volume version number | One number, or major and minor, in the superblock or a volume record | NTFS, ReFS, exFAT, XFS |
| Feature flag sets | Bitmasks that say which optional structures are in use, usually in three compatibility classes | ext2/3/4, Btrfs, XFS version 5 |
| Per-structure versions | A version inside one structure, independent of the volume | Journal or log format, inode version, checksum type, directory entry format |
| No signal at all | The format is the same on paper, but a newer driver makes different on-disk choices | Allocation strategy, when a structure is converted, changed format-tool defaults |

The three compatibility classes of feature flags carry real meaning for a parser, and each flag's class is recorded in the catalog:

- **Compatible.** A driver that does not know the flag may still read and write.
- **Read-only compatible.** A driver that does not know the flag may read, but must not write.
- **Incompatible.** A driver that does not know the flag must refuse the volume.

The last row of the table is the dangerous one, because nothing on disk announces the change. Test-Fixtures documents exactly this for NTFS: the version is 3.1 on every Windows build, yet the features available and the driver's on-disk choices differ per build.

### Where versions are stored

This table is a starting point written from memory. Confirming every row against the format documentation and driver source is the first task of the survey for each filesystem.

| Filesystem | Where the version lives | What it means |
| --- | --- | --- |
| ext2/3/4 | Superblock revision level and minor revision; three feature bitmasks (compatible, incompatible, read-only compatible). The journal superblock has its own version and its own feature flags | There is no single version. ext2, ext3 and ext4 are names for sets of feature flags. A volume is defined by which flags are set |
| XFS | Superblock version number (4 or 5) with feature bits; for version 5, four feature bitmasks including one for the log. Inodes carry their own version | Version 5 added metadata checksums and self-describing metadata. Version 4 is deprecated in current kernels |
| Btrfs | Three feature bitmasks in the superblock, plus a checksum-type field. No version number | Defined by flags. Some changes are migrations, such as the move from the original free-space cache to the free-space tree |
| NTFS | Major and minor version in the `$Volume` file: 1.2 (NT 4), 3.0 (Windows 2000), 3.1 (XP and later). `$LogFile` has a separate version in its restart area | 3.1 for over twenty years, so most real change is unsignalled driver behaviour. The log version does change between Windows releases |
| ReFS | Major and minor version in the volume header | Changes often. Test-Fixtures records 3.1 on Server 2016, 3.4 on Server 2019 and 3.14 on Server 2025. Windows upgrades a volume when a newer build mounts it, after which older builds cannot read it |
| FAT | No version field that matters. FAT12, FAT16 or FAT32 is determined by the cluster count | Variants are a matter of geometry, plus optional structures such as long names |
| exFAT | Revision field in the boot sector | 1.00 in practice |

### The version ledger

The survey's output is a ledger with one row per change in the filesystem's history.

| Field | Content |
| --- | --- |
| Change | What was added, altered or removed |
| Introduced in | Driver version and tools version |
| Recorded on disk as | Version number, flag and its compatibility class, per-structure version, or "not recorded" |
| Old form still writable by the latest driver? | Yes with which option, or no |
| Old form still readable by the latest driver? | Yes, read-only, or no |
| Migration behaviour | None, automatic on mount, automatic on first write, or explicit command |
| Cases | The case IDs this change gives rise to |
| Driver needed | Latest, or the specific older version that must build the image |

The ledger is built from sources that record history directly:

- the list of feature flags and the commit that introduced each one
- the driver's source history between release tags, restricted to its own directory
- release notes of the format tools, including changes to their defaults
- vendor documentation of version numbers, where it exists
- for closed drivers, observation: build the same recipe on two OS builds and compare the structure dumps

### Cases that come from versions

A change in the ledger can give rise to up to five kinds of case.

| Kind | What it is | How it is built |
| --- | --- | --- |
| Old form | A structure the newest driver reads but no longer writes by default | With the latest driver and an option if one exists; otherwise with an older driver |
| Mixed volume | Created by an old driver, then written to by a new one, so both forms coexist | Build with the old driver, continue with the new one |
| Migrated volume | Converted automatically or by command | Build old, migrate, and keep the image from before and after |
| Interrupted migration | A conversion cut off part-way | As a state, using the methods in Phase 3 |
| New form | A structure only the newest driver writes | Latest driver |

### When to load an older driver

For each row of the ledger, the questions are asked in this order:

1. Does the change alter bytes on disk? If not, there is no case.
2. Can the latest driver or format tool still write the old form through an option? If so, build with the latest. No older driver is needed.
3. If not, can the latest driver still read the old form? Then an older driver builds the image, and the latest driver can serve as a second oracle.
4. If the latest driver cannot read it at all, the older driver is needed both to build the image and to describe it.
5. Does a newer driver change the volume merely by mounting it? Then a mixed or migrated case exists, and the image from before the mount must be kept.

Anything flagged "new and different, possibly not forward compatible" lands in steps 3 to 5. That is the signal to load an older driver and produce images there.

Where the change is not recorded on disk at all, the only test is to build the same recipe on two driver versions and compare the physical dumps. A difference is a case; no difference closes the row.

### What this adds to the later phases

- **Plan.** Driver version becomes an axis next to format options. It is used sparingly: only rows that reach steps 3 to 5 earn an image, and where possible an old-form case is folded into an existing image built with an option.
- **Build.** The build environment must be able to run older drivers: older kernels in a VM or older trees under LKL, and older Windows builds as VMs. The build record already names the driver version.
- **Describe.** An image built by an older driver is described twice: by the driver that built it, and by the latest driver, mounted read-only on a copy so that nothing is migrated. A difference between the two descriptions is itself a finding.
- **Consume.** A parser that reads a volume as the newest driver would, and one that reads it as the building driver would, are both defensible. As with dirty images, the parser declares which.

One question is left open here: how far back each filesystem's history is in scope. A cut-off version per filesystem keeps the ledger finite.

### Failure cases: a second Phase 1 artifact

The feature catalog covers what the driver writes. A reader also has to cope with volumes that break the format's rules. Counting bit
flips would give trillions of cases; almost every flip breaks one of a few hundred rules, so Phase 1 also produces
`invariants.jsonl`: one case per rule, with how to break it by a single targeted edit on a corpus image, and what the official
programs do when it is broken. The official driver's action (the Linux kernel for ext4, Windows for NTFS) is recorded per path
(read, write, mount) as one of: refuse the mount, mount read-only only, fail on access to the object, switch to read-only, log and
carry on, or not detect it; and with the mount option or setting it depends on. The checker's action is recorded as fix without loss, fix that discards data, report only, abort, or not
detect it; for formats that keep redundant copies, the reader may also fall back to a copy. Phase 1 points at the check site where it can; Phase 2 observes the behaviour.

The corpus records behaviour, not a reader policy. Whether a reader stops or carries on depends on what it is for: a recovery tool
reads as much as it can, a driver that aims to behave like the official one refuses where it refuses. A consumer derives its own
strict or lenient policy from the recorded facts. The rules are checked for completeness against lists extracted by script, such as
e2fsck's problem table and the driver's corruption-report sites. These failure images are the one place where editing bytes is the
point; the origin-built corpus itself never does it. Random bit flips stay with fuzzing in Phase 5.

### How history is found (revised after the first ext4 run)

Discovery works off "now", the newest driver, and nobody is asked which version to pin. Versions enter in three ways:

1. **Every case records which writer, and roughly which era, builds it** (the latest, or an older writer when the latest no longer writes the form). The era is coarse: enough to choose a build environment, not an exact release per claim.
2. **Past forms seen in today's code.** Where the current driver says "in the past we did X" (a compatibility branch, a legacy flag, a fallback for old volumes), both X and the current form become cases.
3. **Checkpoints.** The cut-off defaults to the first release that could write the format; a person may set a later one. The version-survey step reads the past forms and the version-dependent items found during discovery, derives the releases at which something changed, and reads only those releases, for only those changes, to describe the past forms. Their anchor lists are also diffed against today's.

The first ext4 run showed why: research on a single pinned release immediately met version-dependent forms (the xattr hash changed meaning in Linux 6.2), and had no place to put them.

Versions are mainline release tags for kernels and upstream release tags for tools. Stable and distribution branches are out of
scope, and back-ports are not traced: the corpus tests forms, not which build wrote them.

### Writers, and where a form goes (decided after the first ext4 run)

Writers have roles: reference writers (the format's own driver and tools, and predecessor drivers of the same format, such as ext3 for
ext4), common writers (peer writers whose forms a reader will meet), and the reference reader (whose behaviour decides where a form
nobody writes goes). A debugging tool's commands that build structures are writers; a manual field edit is a build method. DiscUtils
is never a writer of the corpus.

A form no writer produces goes by what the reference reader does with it: if the reader or checker refuses or repairs it, it is an
invariant; if the reader reads it as valid, it stays a case with status `reader-only`, built in Phase 2 by a field edit. A form is
retired only when no reader could meet it, never for lack of a writer.

Scope by default: every on-disk form a reader can meet, whoever wrote it, with crash, interrupted and corrupt states and migrated
volumes; formats that wrap or carry this one are separate runs, and a format's payload is opaque blocks; operations and invisible writer
behaviour are writer recipes for Phase 2, not cases; reserved fields are one invariant per field group.

### Recall over proof (decided after the second ext4 run and the VHDX run)

The second ext4 run cost 2.4 times the first, mostly on proving every claim from the sources (a verified quote per claim, a release per
claim, review rounds on whether a line says exactly X), while the cases grew only about 20% and the remaining problems were mainly
missing scenarios. So Phase 1 now spends its effort on recall and leaves truth to Phase 2:

- **Confidence, not proof.** A record says how its scenario is known (sourced, or a hypothesis) and points to where it came from. A
  scenario is recorded even without a source. Exactness is kept where Phase 2 runs the record as written: field-edit offsets and
  sizes, option keys, the files of an image.
- **Review asks what is missing and whether each record can be built.** A fixed pipeline per output: scripts check schema, links and
  that pointers exist; one small-model review; one settle; one re-review of what changed. Anything still disputed goes to a person.
  There are no whole-area redos: every later change is a fix unit with an explicit list of records, checked by script.
- **A frozen scope.** A default scope implied by naming the format, a short pilot for exceptions, every scope question asked at once,
  then one frozen rules file. A budget per step ends a step that runs long, with an honest report.
- **Building is the final arbiter.** Phase 2 produces every case with the official programs and observes them.

## Phase 2: Construct and observe, then plan

Phase 2 is the building part. Each case is built on a scratch image with the official programs on a running system (the build loop
under "Building cases with agents"), proven on disk, and the official reader and checker are observed on it. Their observed behaviour
replaces whatever Phase 1 expected. Then the built cases are packed into images.

Phase 2 turns the catalog into an image plan: a table of which image covers which case IDs. It is a packing problem, constrained by the requires and excludes fields from Phase 1.

### Three kinds of image

| Kind | Holds | Typical size |
| --- | --- | --- |
| Kitchen-sink image | Every case that can coexist: one of each file type, name type, directory type, tree depth, attribute and so on | Hundreds of MB logical, small when compressed |
| Format-configuration variants | The same population script run against a different set of format-time options | Same as above |
| Micro-images | One state or one mutually exclusive case, reproduced as small as possible | Tens of MB |

### One population script, a few format configurations

Most mutual exclusion comes from options fixed when the filesystem is created. For ext4 that means things like:

- block size (1 KiB, 4 KiB, 64 KiB)
- inode size (128 or 256 bytes and larger)
- `64bit`, `bigalloc`, `meta_bg`, `flex_bg`
- `inline_data`, `casefold`, `encrypt`, `verity`
- extents versus the older block maps of ext2 and ext3
- `metadata_csum` and the checksum type
- internal versus external journal
- `dir_index`, `large_dir`, `ea_inode`, quota and project quota

Rather than write a separate recipe per configuration, the plan uses one population script and runs it against a small set of configurations. The configurations are chosen by pairwise covering: every pair of option values appears together in at least one configuration. That covers interactions between options without building every combination.

### Micro-images for states

States generally cannot share an image with each other, because an image is in exactly one state. Each gets a micro-image. Examples: dirty journal, populated orphan list, Btrfs mid-balance, Btrfs with a log tree, NTFS with a dirty `$LogFile`.

### Metadata-only images for huge geometries

Some cases need a very large filesystem, for example structures that only appear beyond 16 TiB or beyond 2^32 blocks. These are captured as metadata-only images, which keep every structure but drop file data. A 20 TB filesystem becomes a few megabytes.

| Filesystem | Tool |
| --- | --- |
| ext2/3/4 | `e2image` |
| XFS | `xfs_metadump` |
| Btrfs | `btrfs-image` |
| NTFS | `ntfsclone --metadata` |

Two caveats, both recorded in the plan and the manifest. First, file data reads back as zeros, so content checks do not apply. Second, these are the filesystem's official tools rather than the driver itself, which is a mild stretch of the origin-built principle.

### Output of the phase

- **The image plan.** Image name, format configuration, and the list of case IDs it is responsible for.
- **The not-covered list.** Cases deliberately left out, each with a reason: cannot be triggered by official means, needs hardware we do not have, not worth an image of its own.
- **The image count.** This is the point where a human decides how many images are acceptable. The trade-off between coverage and suite complexity is made here, explicitly, and not left to emerge from the build.

## Phase 3: Build images

Phase 3 runs a recipe against the origin driver and produces an image plus a record of how it was made. The recipe is generated from the image plan, and each step is tagged with the case IDs it is meant to produce.

### Recipe and environment

A recipe is a script plus a pinned environment. The script alone is not enough, because the result depends on the driver version.

- **The kernel is the driver.** For Linux filesystems a container does not pin anything useful, since containers share the host kernel. The build runs in a virtual machine (QEMU) with a recorded kernel version and a recorded version of the format tools.
- **LKL as an alternative.** The Linux Kernel Library builds the kernel as a userspace library, so the real ext4, Btrfs and XFS code can run without root and without a VM. This is an accepted build environment: an image is origin built as long as we can say the original driver code wrote it. The LKL tooling itself still has to be tried out.
- **Windows filesystems.** NTFS, exFAT and ReFS images are built on Windows, in a VM, against a VHD or VHDX that is then converted to a raw image.

### Provenance, not bit-reproducibility

Two runs of the same recipe will not produce identical bytes. UUIDs, timestamps, hash seeds and allocation decisions vary. Some of this can be pinned (a fixed UUID, a fixed directory hash seed, explicit timestamps), but change time and allocation order cannot be fully controlled.

The committed image is therefore the artefact. The recipe is provenance: it documents how the image came to be and allows a similar image to be rebuilt. The build record holds:

- the recipe, with case IDs per step
- kernel or OS version, and format tool versions
- the exact format command line
- the SHA-256 of the resulting image
- any post-build manipulation, described byte range by byte range

### Deterministic file content

File content is generated, not copied from anywhere. Each file's bytes are a function of a seed, the file's identity and the byte offset: `content = PRNG(seed, file id, offset)`.

This has three benefits:

- The manifest needs only the seed, the length and the hole map. No file data is stored outside the image.
- Any reader can verify any byte range of any file, including multi-gigabyte ones, without holding a reference copy.
- Random-access reads across extent boundaries and holes become testable. A sequential whole-file checksum does not exercise those paths.

It also removes any licensing question about the content of the images.

### Producing half-applied states

States such as a dirty journal need the filesystem to be interrupted. There are semi-official ways to do this without hand-editing bytes:

| Method | What it gives |
| --- | --- |
| `dm-log-writes` | Records every write to the device and can replay up to any barrier. Yields a crash-consistent image at any chosen point. Used by xfstests and CrashMonkey |
| `dm-flakey` | A device that starts dropping or failing writes on a schedule |
| VM hard kill or block-device snapshot while mounted | The simplest route to an unclean image |
| XFS shutdown ioctl | Forces the filesystem down with the log unflushed |
| `debugfs` journal commands | Writes journal transactions into an ext image without replaying them. Part of the official e2fsprogs |
| Windows VM hard power-off, or forced VHD detach | An NTFS volume with a dirty `$LogFile` |

Only where none of these reaches the required state is an image edited directly, and then the edit is recorded in the build record.

### Pitfalls the recipe must handle

- **Delayed allocation.** Data and structures may not be on disk until a sync. The recipe syncs explicitly, and unmounts cleanly unless an unclean state is the point.
- **Thresholds.** Many structures appear only past a limit: a directory becomes an htree only when it outgrows one block; inline data applies only below a size limit. The recipe must cross the limit deliberately, and Phase 4 checks that it did.
- **Mounting changes the image.** Any later mount can replay a journal or update access times. Once built, an image is only ever read from a copy.

### Storage

- **Location.** The corpus lives in this fixtures repository, with images stored through Git LFS. Manifests, recipes and build records are ordinary Git files.
- **Layout stays parser-independent.** Although the repository serves DiscUtils first, nothing in Phases 1 to 4 depends on DiscUtils, so the corpus folder can be consumed by other parsers as it is.
- **Encoding is an implementation detail.** The artefacts are full filesystem images. They may be compressed, and compressed in independently decodable blocks so tests can seek without unpacking the whole image. The choice does not affect the rest of the pipeline and is left open.
- **Raw content, whatever the wrapper.** The logical content of each artefact is the raw image, so that filesystem tests do not depend on a parser's virtual-disk format code.

## Phase 4: Describe

Phase 4 produces the manifest for each image and proves that every planned case is really present. It is the hardest part of the design, because the manifest must be complete, extensible and independent of the parser under test.

### Two layers

The manifest is split into two layers that answer different questions.

| Layer | Question it answers | Examples |
| --- | --- | --- |
| Logical | What should any correct reader expose? | Paths, object types, sizes, timestamps, owners, modes, extended attributes, streams, link targets, security descriptors, content |
| Physical | Was the feature really exercised on disk? | "This directory is an htree of depth 2", "this file is stored inline", "this file has 400 extents", "this file is resident in the MFT" |

The logical layer is what parsers are tested against. The physical layer is what makes the coverage claim true. Without it, a "large directory" case may silently not be an htree at all, and nobody would know.

### Two independent oracles per filesystem

Each image is described by two tools that share no code with each other or with the parser under test.

**A mounted walker.** A small purpose-built program that walks the mounted image through the operating system's own API and records everything it can ask for.

- On Linux: `statx`, `lstat`, `readlink`, `listxattr` and `getxattr`, `FIEMAP` for the extent and hole map, `FS_IOC_GETFLAGS` for inode flags, and the project-ID ioctl.
- On Windows: `GetFileInformationByHandleEx`, `FindFirstStreamW` and `BackupRead` for streams, `GetSecurityInfo` converted to SDDL, `FSCTL_GET_REPARSE_POINT`, `FSCTL_QUERY_ALLOCATED_RANGES`, `FSCTL_GET_RETRIEVAL_POINTERS`, and `FSCTL_GET_NTFS_FILE_RECORD` for raw records.

**An offline structure dumper.** A tool that reads the unmounted image and prints its structures.

| Filesystem | Tools |
| --- | --- |
| ext2/3/4 | `debugfs` (`stat`, `ls -l`, `dump_extents`, `htree_dump`, `logdump`), `dumpe2fs`, `e2fsck -fn` |
| Btrfs | `btrfs inspect-internal dump-tree` and `dump-super`, `btrfs subvolume list`, `btrfs check` |
| XFS | `xfs_db`, `xfs_repair -n` |
| NTFS | `ntfsinfo` from ntfs-3g, `fsutil` on Windows |
| Any | The Sleuth Kit: `fls`, `istat`, `fsstat` |

The mounted walker is the main source for the logical layer. The offline dumper is the main source for the physical layer. Where both report the same fact, they are compared. A disagreement between them is a finding in its own right, before any parser is involved.

### Schema

- **A common core plus per-filesystem namespaces.** The core holds what every filesystem has: path, type, size, timestamps, link identity, content. Each filesystem adds its own namespace: `ext4.*`, `ntfs.*`, `btrfs.*`.
- **One JSON object per line, one line per filesystem object**, sorted by the raw bytes of the path. This diffs cleanly and streams.
- **Names are bytes.** ext names are byte strings with no guaranteed encoding. NTFS names are UTF-16 code units and may contain unpaired surrogates. The schema stores the raw form (hex or base64) alongside a display form.
- **Timestamps are raw integers at full precision**, in the filesystem's own unit, with the unit stated.
- **Hardlinks are link sets.** Objects that share an inode or file record are grouped, so a reader that reports them as separate files is distinguishable from one that understands they are the same.
- **Content is seed, length and hole map**, plus a SHA-256 for convenience. See deterministic content in Phase 3.
- **"Absent" and "not captured" are different values.** A field the oracle looked for and did not find is absent. A field the oracle never looked for is not captured. This is what lets the schema grow: adding a new field later does not turn old manifests into false claims.
- **Volume-level record.** Label, UUID, feature flags, block size, block and inode counts, free counts, and the state the filesystem is in.

### The closed world

The contract is "exactly these objects and nothing else". That needs an explicit policy for objects a reader might or might not surface:

- `lost+found` and other driver-created directories
- system files such as `$MFT`, `$Bitmap` and `$LogFile` on NTFS
- orphaned inodes that exist but have no name
- deleted entries that are still recoverable from disk

Each of these is listed in the manifest under its own category, so a parser can declare which categories it exposes and be held to exactly that.

### Dirty images get two manifests

An image with an unreplayed journal has two legitimate readings:

- **As-is:** what the structures show without replaying the journal.
- **Replayed:** what the origin driver shows after it mounts and replays. This is produced by mounting a copy of the image and dumping it.

Both are stored. A reader declares which one it implements and is compared against that one.

### Protecting the image

The oracles always work on a copy. The image is hashed before and after the describe step, and the step fails if the hash changed. For the mounted walker the copy is mounted read-only, with journal replay disabled where the as-is view is wanted.

### Evidence report

Finally, every case's proof assertion from the catalog is run against the physical manifest. The result is the evidence report:

- each planned case ID, with proven or not proven
- for not proven: what the dump showed instead

If the recipe claims a depth-2 extent tree and the dump shows depth 1, the build fails and goes back to Phase 3. The headline number for the corpus is cases proven out of cases catalogued. This is feature coverage, measured without reference to any parser.

## Phase 5: Consume

Phase 5 is where a specific parser meets the corpus. For DiscUtils it yields two kinds of test, a list of known gaps, a way to check the write path, and a seed set for fuzzing.

### A DiscUtils dumper

A single test helper opens an image with DiscUtils, enumerates the filesystem completely, and emits what it finds in the manifest schema. Everything below builds on that one dumper.

### Test kind 1: conformance against the manifest

The dumper's output is compared with the logical manifest. This answers "are we on par with the original filesystem?".

DiscUtils will not match on day one. Differences are recorded in a checked-in known-deviations file, per image, with a reason for each: "extended attributes on ext are not exposed", "timestamps truncated to 100 ns", and so on.

- A difference that is in the file passes.
- A difference that is not in the file fails the test.
- An entry in the file that no longer applies also fails, so the file can only shrink.

The deviations file is the parity backlog. Its length over time is the measure of progress.

### Test kind 2: snapshot (Verify-style)

The dumper's full output, including anything DiscUtils exposes that the manifest does not cover, is stored as a snapshot. A later run must produce identical output. This answers "did a refactor invent or lose anything?".

The two kinds differ in what they guard. Conformance compares DiscUtils with the truth. Snapshots compare DiscUtils with its earlier self. A snapshot alone would faithfully preserve existing bugs, which is why the manifest comparison comes first.

### Beyond enumeration

A full walk and a sequential read do not exercise every code path. The tests also cover:

- opening objects directly by path, without enumerating the parent
- random-access reads at seeded offsets, across extent boundaries and into holes, verified against the deterministic content function
- reading past end of file, and zero-length reads
- each name form the manifest lists for an object (long name, short name, hardlink aliases)

### Coverage as a gap finder

The corpus is designed without looking at DiscUtils code, and that stays true. But once it exists, code coverage of DiscUtils while running the corpus is a useful signal. A parser branch that no image reaches is either dead code or evidence of a missing case, and the second kind feeds back to Phase 1.

### The write path

The corpus tests reading. The same tooling can test writing by running the pipeline in reverse:

1. DiscUtils creates an image and writes a known set of objects to it.
2. The origin's checker validates it: `e2fsck -fn`, `chkdsk`, `btrfs check`, `xfs_repair -n`.
3. The image is mounted on the origin driver and dumped with the same oracle walker.
4. The dump is compared with what DiscUtils was asked to write.

This reuses the schema and the walker unchanged. Checkers that work on an unmounted image run in an ordinary container; the mount step needs a VM or a Linux CI runner.

There is also an indirect benefit. Images that DiscUtils writes are read back by DiscUtils' own readers, and readers hardened against the corpus are better judges of them.

### Mutation fuzzing

Valid images that exercise every feature are the ideal seed set for a fuzzer such as SharpFuzz.

- **The invariant** is not correct output but safe failure: for any input, the parser returns or throws an expected exception type. It never hangs, never exhausts memory, never overflows the stack.
- **Checksums need fixing up.** With metadata checksums enabled, almost every mutation is rejected at the first check and nothing deeper is exercised. The fuzzer either recomputes checksums after mutating, or runs against images built without them.
- **Micro-images are the best seeds**, because fuzzers work faster on small inputs.

## Comparison with the LTRData guidelines and Test-Fixtures

The two upstream sources agree with this document's principles, but conflict with it on seven practical points, most sharply on where the corpus lives and what the manifest looks like.

Sources read on 4 December 2026:

- LTRData/DiscUtils, default branch: [AGENTS.md](https://github.com/LTRData/DiscUtils/blob/LTRData.DiscUtils-initial/AGENTS.md), [CONTRIBUTING.md](https://github.com/LTRData/DiscUtils/blob/LTRData.DiscUtils-initial/CONTRIBUTING.md), [IMPLEMENTATION\_GUIDELINES.md](https://github.com/LTRData/DiscUtils/blob/LTRData.DiscUtils-initial/IMPLEMENTATION_GUIDELINES.md) (sections 3, 6, 8 and 10) and [BUILD.md](https://github.com/LTRData/DiscUtils/blob/LTRData.DiscUtils-initial/BUILD.md).
- [LTRData/Test-Fixtures pull request 2](https://github.com/LTRData/Test-Fixtures/pull/2) (open, unmerged, by ldy985): its description, the READMEs at its head, the NTFS recipe, and the manifest walk, seeded content and coverage sources. The NTFS and ReFS builders themselves were not read line by line.

### What Test-Fixtures already is

It is a working version of our Phases 3 and 4 for NTFS and ReFS. Generators run on Windows lab VMs, write a scenario to an image, and read a manifest back through Windows. An orchestrator drives the VMs over SSH from JSON recipes. It has kitchen images, cluster-size and file-record-size variants, and cut-off (dirty) images. Images are stored through Git LFS. It has no Linux filesystems yet, but its README says a Linux generator can be added and a POSIX shell is already supported.

### Where the sources agree with us

- **Independent fixtures and oracles.** The implementation guide asks for fixtures "created by established implementations" with commands, tool versions and provenance, and says to prefer independent oracles over values generated by the implementation under test. This is our origin-built and manifest principles.
- **Tests designed from the contract, not the implementation.** Same as our "features first".
- **Dirty images have two views.** Test-Fixtures stores a `before` state in the manifest of a cut-off image and a separate `-readback` manifest after Windows replays it. That is our as-is and replayed pair, already built.
- **Images are read-only, tests work on copies.** Stated in both sources.
- **Git LFS for images, plain Git for manifests and tools.**
- **Seeded synthetic content and a SHA-256 per image.**

### Conflicts

| # | Topic | This document | Upstream | Note |
| --- | --- | --- | --- | --- |
| 1 | Where the corpus lives | In this fixtures repository, a fork of Test-Fixtures | BUILD.md: large fixtures are "maintained separately" in Test-Fixtures. The implementation guide: keep checked-in fixtures "compact". CI is not assumed to have the dataset | No longer a conflict in substance: the corpus sits in a fixtures repository, separate from the library source, as upstream intends. What remains open is whether it is merged back into LTRData/Test-Fixtures |
| 2 | Manifest schema | One JSON object per line, common core plus per-filesystem namespaces, names stored as bytes, sorted by raw path bytes | One `<stem>.manifest.json` per image with a flat `entries` array, names as strings, sorted ordinally within each directory. The DiscUtils tests already read this format, and the dataset README says to preserve it | Two schemas for the same job. Either ours extends theirs, or NTFS and ReFS keep theirs and ours starts with ext4 |
| 3 | Image encoding | Compressed, possibly block-wise; raw content, no virtual-disk wrapper | Fixtures contribution guide: keep images uncompressed when consumed directly by DiscUtils; prefer compact dynamic VHDX or sized raw. Cut-off images are converted to sparse VHDX | Theirs leans on DiscUtils' own VHDX reader to open the fixtures, which is the coupling we wanted to avoid |
| 4 | Driver versions | Latest by default; older only when a case needs it | Images are built on Windows Server 2016, 2019, 2025 and a vNext preview, because the driver's on-disk choices and the ReFS version differ per build | Their evidence suggests "latest is enough" is too optimistic, at least on Windows. This revision adds the version survey, which decides case by case when an older driver is needed |
| 5 | Role of parser coverage | A gap finder only. Images are chosen from the feature catalog | The `coverage` tool measures which DiscUtils lines each image adds, and an image that adds none is moved to `unused` | Pruning by DiscUtils coverage makes the corpus parser-specific. An image a parser ignores today is exactly the one that shows a missing feature |
| 6 | Rebuilding an image | Phase 4 failure sends the image back to be rebuilt | Keep existing fixture names and contents stable; publish changes under a new name | Easy to adopt: a rebuilt image gets a new name once it has been published |
| 7 | Driver source as a discovery source | Phase 1 reads driver code and anchors completeness on it | AGENTS.md: consult authoritative specifications, record revision and sections, and "do not infer standards from existing implementations alone" | Partly a difference in purpose. For ext4 the kernel documentation is the specification. The catalog should still mark each case as specified or observed |

### Tensions short of conflict

- **Snapshot tests.** Upstream treats values generated by the implementation under test as supplementary evidence only. Our Verify-style snapshots are exactly that. The document already ranks manifest conformance first; snapshots must not be presented upstream as proof of correctness.
- **Third-party samples.** Test-Fixtures holds some samples from another project that cannot be rebuilt. Our origin-built principle would exclude them, or keep them in a separate, clearly marked group.
- **Environment variable.** BUILD.md says `DISCUTILS_DATASET` points at the folder holding the provider folders. The pull request says it points at the repository checkout. The two upstream sources disagree with each other.

### Upstream requirements this document does not yet cover

These are not conflicts, but Phase 5 would not pass upstream review without them:

- tests through the generic DiscUtils APIs and detection, as well as format-specific paths
- equivalent sync and async paths exercised with the same scenarios
- all test target frameworks: net46, net48, net10.0 and net11.0. Whether the Verify library supports net46 needs checking
- skip rules: an unconfigured dataset may skip; a configured dataset with a listed file missing must fail
- a provider inventory `manifest.json` listing every image and sidecar with its length, with unique image names
- negative tests: truncated, malformed and unsupported images must fail cleanly
- core tests runnable without platform-specific dependencies, so the write-path check against a real driver must be optional
- before publishing an image, inspect it for sensitive data, including free space and deleted data

### Where this process goes further

| Area | Test-Fixtures | This document |
| --- | --- | --- |
| What to cover | Named scenarios (`kitchen`, `dedup`, `dirtydata`). No list of features the scenarios are meant to cover | A numbered catalog of cases with citations, checked for completeness against flag bits, struct fields and options, and rerunnable for new driver versions |
| Proof that a feature is present | Notes record steps Windows refused. Nothing checks that a written feature took the intended on-disk form | Each case has a proof assertion, run against a physical dump. An unproven case fails the build |
| Oracles | One: the generator reads back through Windows | Two independent ones, a mounted walker and an offline structure dumper, cross-checked |
| On-disk form | A few physical fields (allocated ranges, compressed size, file record size) | A full physical layer per object |
| Closed world | The walk skips `System Volume Information` and does not list system files, orphans or deleted entries | Every category is listed explicitly, so "and nothing else" can be asserted |
| Names | Strings | Raw bytes or code units, so invalid encodings survive |
| Missing data | Not distinguished | "Absent" and "not captured" are different values, so the schema can grow |
| Content checks | Whole-file SHA-256 | Content derivable from seed and offset, so any byte range can be verified |
| Choosing images | Kitchen image times a few hand-picked format variants | A planning phase with requires and excludes, and pairwise covering of format options |
| Known gaps in the parser | Not tracked | A deviations file that can only shrink |
| Parser independence | Manifest shaped by what the DiscUtils tests read | Phases 1 to 4 know nothing about any parser |
| Scope | NTFS and ReFS | Any filesystem, plus the write path and fuzz seeds |

Most of these differences reflect labour, not a disagreement about design. Cases, images and proofs are expensive to produce by hand, and Test-Fixtures covers what its contributors had time for. The agent approach described below is what makes the exhaustive version affordable.

### Where Test-Fixtures is ahead

- It exists and runs. Ours is a design.
- A real matrix of driver versions, with the build number checked against the recipe.
- Orchestration: parallel VMs, hash-checked transfers, per-image logs, nothing left on the VM.
- Windows-specific know-how that is easy to get wrong: running as LocalSystem for EFS, avoiding preallocation so small files stay resident, re-reading the listed size after a handle closes.

### Suggested way to fit together

Build on Test-Fixtures and do not replace it. Our ext4 builder can be a generator in their framework. Phases 1 and 2 (catalog and plan) and the evidence check in Phase 4 are the parts they do not have, and they can be added on top of the existing NTFS and ReFS recipes without rebuilding any image. The location and schema conflicts need a conversation with the maintainer and the contributor before either side builds much more.

## Building cases with agents

Producing cases, images and proofs by hand is slow, and much of what existing fixture sets lack is simply time nobody had. The process is designed so that agents can do the labour, with every result checked by a tool and not by an agent's opinion.

### Where the labour is

| Work | Why it is slow by hand | Unit an agent can take |
| --- | --- | --- |
| Finding cases | Reading format documentation and driver source for every flag, field and option | One anchor list, or one feature area |
| Version survey | Reading a checkpoint release for the changes found at it | One checkpoint release |
| Writing a trigger | Finding the sequence of operations that makes the driver produce a given structure | One case |
| Writing a proof | Working out what in a structure dump shows the case is present | One case |
| Getting the image right | Build, dump, find the case did not materialise, adjust, repeat | One image |
| Triage of differences | Deciding whether a parser difference is a bug, an oracle disagreement or a schema gap | One image's diff |

Every unit is independent of the others, so the work fans out. Many agents can research cases or build images at the same time.

### The build loop for one case

This loop is the core of the approach. It runs without a human until it ends in one of two outcomes.

1. Take one case from the catalog, with its citation.
2. Write the trigger: the recipe step meant to produce it.
3. Write the proof: the assertion on the physical dump.
4. Build a small scratch image on the origin driver.
5. Dump it with the offline oracle and run the proof.
6. If the proof fails, read the dump, work out what the driver did instead, adjust the trigger and go back to step 4.
7. Stop when the proof passes, or after a fixed number of attempts.

The two outcomes are "proven", with a trigger and proof that go into the catalog, or "could not trigger", with the attempts and dumps attached as evidence for the not-covered list.

Once cases are proven one at a time on scratch images, Phase 3 assembles their triggers into the real images, and Phase 4 runs all the proofs again on the result.

### What keeps it honest

Agents make confident mistakes, and an agent asked to confirm something tends to confirm it. The process is built so that this cannot leak into the corpus.

- **Agents write recipes and assertions. They never write expected values.** Manifest content comes only from the oracles, which are deterministic tools.
- **Whether a case is covered is decided by the proof, mechanically.** No agent's statement that a feature is present counts.
- **Discovery is reviewed for what is missing.** A second agent, given the sources and the variation table, is asked whether a real image could fall outside every class listed, and whether each case can be built as written.
- **The proof itself is tested.** It must fail on an image that lacks the case, as well as pass on one that has it. A proof that passes everywhere proves nothing.
- **The completeness anchors are extracted by script.** Flag lists and struct fields come from the source by a tool, so an agent cannot overlook one unnoticed.
- **Build environments are disposable.** Each build starts from a clean VM or LKL instance, so one run cannot contaminate another.

### What stays with a human

- the image budget in Phase 2
- review of everything marked "not relevant" or "could not trigger"
- scope exceptions to the default, and a later cut-off than the first release of the format
- which view of dirty and old-version images the parser is held to
- confirming triage results before a difference is filed as a parser bug

### How the phases map to agent work

| Phase | Agents do | Checked by |
| --- | --- | --- |
| 1. Discover | Enumerate scenarios twice per area, partition each structure's variation, read the checkpoint releases for past forms | Variation table; scripted anchor mapping; review for missing and unbuildable scenarios; schema lint |
| 2. Construct and observe | Run the build loop per case; propose a packing from requires and excludes | The proof; constraint check by script; a human sets the budget |
| 3. Build | Assemble proven triggers into image recipes; run them | Build record and image hash |
| 4. Describe | Run the oracles; investigate oracle disagreements | Evidence report, hash before and after |
| 5. Consume | Write the dumper and tests; triage differences | Manifest comparison; a human confirms bugs |

## Turning the phases into skills

The skills live in this repository under `.claude/skills/`. The main skill, `corpus-pipeline`, holds the phases as designed and names the next skill; see [.claude/skills/README.md](.claude/skills/README.md) for the list and the order to run them in.

The intent is for each phase to become a repeatable skill, parameterised by filesystem, so the pipeline can be run for ext4, then Btrfs, then NTFS with the same steps.

| Skill | Input | Output | Notes |
| --- | --- | --- | --- |
| Discover | Format name, pinned source versions, existing catalog if any | New or extended scenario catalog | The only research-heavy skill. A rerun appends |
| Construct and observe | Catalog | Cases built, proven and observed | The building part; where truth is established |
| Plan | Catalog | Image plan and not-covered list | Stops for a human decision on image count |
| Build | Image plan | Images and build records | Needs a VM with the origin driver |
| Describe | Images, catalog | Manifests and evidence report | Fails the build when a case is not proven |
| Consume | Images, manifests | Deviation file and snapshots | One per parser |

Once the first filesystem has been taken through all five, Build and Describe should be largely mechanical for the next one. Discover is new work every time.

## Prior art to check

These are cited from memory and should be verified before we rely on them. Several may save real work, either as sources of cases for Phase 1 or as ready-made images.

- **e2fsprogs `tests/` directory.** Hundreds of tiny crafted ext images with expected checker output. Many are deliberately corrupt, which makes them more useful for fuzz seeds than for conformance.
- **btrfs-progs test images.** The equivalent for Btrfs.
- **xfstests.** The kernel community's filesystem test suite. A source of triggers, and of the crash-consistency tooling mentioned in Phase 3.
- **libyal and dfvfs** (Joachim Metz). Independent read-only implementations of many filesystems, with format documentation and per-filesystem scripts that generate test images.
- **The Sleuth Kit.** A third-party reader usable as an extra oracle, and its body-file listing is an existing cross-filesystem manifest format worth looking at, though it is limited.
- **Forensic test image sets** such as NIST CFReDS.
- **syzkaller.** Its filesystem image corpus is a source of fuzz seeds.

## Where to start

ext4 is the first filesystem, taken end to end with two images: one kitchen-sink image and one dirty-journal micro-image. Everything needed is free and scriptable, and the two images between them exercise every phase, including the two-manifest handling of dirty state.

The manifest schema, however, should be designed against NTFS from the first day. NTFS has several names per file, several data streams per file, security descriptors and reparse points. A schema shaped around POSIX will not stretch to fit them later.

## Decisions so far

| Topic | Decision |
| --- | --- |
| Where the corpus lives | In the DiscUtils test fixtures repository (this repository), next to the existing NTFS and ReFS datasets |
| Large files | Git LFS, for now |
| Image encoding | An implementation detail. Compression and block-wise decompression for random seeking are options, decided later |
| LKL as a build environment | Acceptable. The requirement is only that the original driver code wrote the image |

## Open questions

- [ ] Which view of a dirty image does DiscUtils aim to serve? DiscUtils is currently unclear on this. The replayed view is what normal users want: open a filesystem, have logs replayed automatically, write changes. Serving the as-is view and everything in between needs far more code. The corpus stores both manifests either way; the decision sets which one DiscUtils is held to.
- [ ] How many images per filesystem are acceptable? This sets the budget for Phase 2.
- [ ] Which categories of the closed world (system files, orphans, deleted entries) should DiscUtils be held to?
- [ ] How do we reconcile with the existing Test-Fixtures work: manifest schema, location and image format? See the comparison section.
- [ ] Is measuring kernel-side code coverage of the driver while a recipe runs worth the effort, as a second check on the catalog's completeness?
- [ ] Which filesystem comes second, after ext4?
