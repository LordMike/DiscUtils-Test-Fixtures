---
name: corpus-invariants
description: Phase 1 of the filesystem conformance corpus, second artifact - list every rule a filesystem's on-disk structures must satisfy (checksums, bounds, counts, tree shape, no loops) as numbered failure cases, each with how to break it, which check in the reference driver or checker enforces it, and whether a reader must reject it (strict) or may tolerate it (lenient). Use this when asked about corruption handling, validation, strict or lenient reading, failure or error cases, robustness tests, fsck problem codes, or what a reader should do with a damaged volume.
---

# Invariants: the failure-case catalog

The feature catalog (`corpus-discover`) lists the forms a filesystem takes when its driver writes it. This skill lists the other
side: the rules those forms obey, so that a reader can be tested on what happens when one is broken. It is part of Phase 1 and has
its own artifact, `catalog/<fs>/invariants.jsonl`.

Flipping any bit of an image is a failure, which would make trillions of cases. Almost every flip breaks one of a few hundred rules,
so the catalog counts rules, not bits: one case per rule. Random bit flips are left to fuzzing (`corpus-consume`), which needs no
expected answer beyond "no crash, no hang, and strict mode throws a defined error".

Read [../_shared/conventions.md](../_shared/conventions.md) first: layout, IDs, the orchestrator and worker roles (section 0) and
the rules in section 5 all apply here.

## Strict and lenient

A reader runs in one of two modes. In **strict** mode every violation is an error. In **lenient** mode, violations classed lenient
are tolerated (and reported), while violations classed strict are still errors. Each invariant gets its class from what the
reference implementation does, not from opinion:

| Reference behaviour | Class |
|---|---|
| The driver refuses to mount, returns a corruption error, or remounts read-only | strict |
| A loop, a structure that contains itself, or a size that cannot be bounded | strict, always |
| The driver tolerates it and carries on; or the checker fixes it without data loss (a summary count, a hint flag) | lenient |
| Only the checker notices, and its fix discards data | strict |

Record the evidence for the class: the check site in the driver, or the checker's problem code and its fix.

## Where the rules come from

Anchor-style lists, extracted by script, so the catalog can be checked for completeness:

- **The checker's problem table.** For ext4, `e2fsck/problem.c` and `problem.h`: every inconsistency e2fsck knows, with a code, a
  description and the fix. Each problem code maps to an invariant or is set aside with a reason.
- **The driver's own checks.** Every site that reports corruption (for ext4: `ext4_error`, `EXT4_ERROR_INODE`, `-EFSCORRUPTED`,
  `-EFSBADCRC`) and every validation function (`__ext4_check_dir_entry`, `ext4_ext_check`, ...). Each site maps to an invariant.
- **Checksums.** Every checksummed structure is an invariant of its own ("checksum matches").
- **The checker's test suite.** For ext4, e2fsprogs `tests/`: mostly a damaged image plus the expected repair. Each test is a
  ready-made example of one or more invariants; cite it. These tests are read here, not in `corpus-discover`.

Closed drivers have no problem table; use the vendor's checker output (`chkdsk` messages) and the documentation, and say in the
report that the list cannot be checked for completeness the same way.

## Workers

| Step | Unit | Worker writes | Model tier |
|---|---|---|---|
| 1. Lists | one worker per source list above | its extractor script (in `tools/corpus/<fs>/invariants/`), its TSV in `catalog/<fs>/invariants/` | mid |
| 2. Invariants | one worker per feature area (the same areas as discover) | invariant records for that area | mid |
| 3. Map | one worker per list with unmapped items | the mapping | small |
| 4. Check | one worker per area, given the cited check site, not the record | what the code enforces | small |

Merge by script, as in discover. Feature cases and invariants link both ways: an invariant names the feature cases whose structures
it constrains (`applies_to_cases`), so a test can break it on an image that has that structure.

## The record

One JSON object per line in `catalog/<fs>/invariants.jsonl`. IDs are `<FS>-INV-<AREA>-<NNN>`, e.g. `EXT4-INV-DIR-007`.

```json
{
  "id": "EXT4-INV-DIR-007",
  "rule": "A directory entry's rec_len keeps the entry inside its block and is at least 12 plus the name length rounded up to 4",
  "class": "strict",
  "class_evidence": [{"kind": "kernel", "ref": "fs/ext4/dir.c: __ext4_check_dir_entry", "at": "v7.3"}],
  "checker": [{"kind": "e2fsck", "ref": "e2fsck/problem.h: PR_2_DIR_CORRUPTED"}],
  "applies_to_cases": ["EXT4-DIR-001"],
  "break": {"tool": "debugfs", "how": "set rec_len of the second entry in a directory block to past the block end"},
  "expected": {"strict": "error", "lenient": "error"},
  "examples": [{"kind": "e2fsprogs-test", "ref": "tests/f_baddir"}],
  "since": "<= v2.6.28",
  "source": [{"kind": "doc", "ref": "Documentation/filesystems/ext4/directory.rst"}]
}
```

`break` describes one targeted edit on a copy of a corpus image; it is how Phase 2 produces the failure image. `expected` is what a
reader must do in each mode: `error`, or `tolerate` (with a reported warning). Same honesty rules as the feature catalog: definite
statements, every claim cited, nothing from memory.

## Done means

- every item in every list from step 1 maps to an invariant or is set aside with a reason
- every invariant has a class with evidence, a `break`, and `expected` for both modes
- `lint-catalog.py` (run on `invariants.jsonl`) reports no hedged wording and no missing citations

## Report

Invariants by area and class, list items set aside (a person reviews these), and any rule whose class the reference behaviour did
not settle.
