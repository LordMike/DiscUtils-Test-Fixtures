---
name: corpus-invariants
description: Phase 1 of the disk format conformance corpus, second artifact - discover the rules a format's on-disk structures must satisfy (checksums, bounds, counts, tree shape, redundant copies, no loops) as numbered failure scenarios, each with the exact edit that breaks it and what the reference reader and checker are expected to do. Use this when asked about corruption handling, validation, strict or lenient reading, failure or error cases, robustness tests, fsck problem codes, redundant copies, or what a reader should do with a damaged volume.
---

# Invariants: the failure scenarios

The feature catalog (`corpus-discover`) lists the forms the writers produce. This skill lists the other side: the rules those forms
obey, so a reader can be tested on what happens when one is broken. It is part of Phase 1 and writes `catalog/<fs>/invariants.jsonl`.

Flipping any bit is a failure, which would make trillions of cases. Almost every flip breaks one of a few hundred rules, so the
catalog counts rules, not bits: one record per rule. Random bit flips are left to fuzzing (`corpus-consume`).

As in discovery, recall comes first. Phase 2 builds each break and observes what the reference reader and checker do; that settles
the behaviour. What must be exact here is the break itself: the structure, field, offset, size and checksum handling, because Phase 2
runs it as written.

Read [../_shared/conventions.md](../_shared/conventions.md) first: roles and the review pipeline (section 0), the record and the action
vocabulary (section 3), the scope (section 7). The rules file's section 7 applies to every record.

## Record behaviour, not a policy

Whether a reader stops or carries on when a rule is broken is the reader's policy. The corpus records what the reference programs do,
and a consumer derives its own policy. Per invariant:

- **What the reference reader does**, per path where they differ (`read`, `write`, `mount`), from the vocabulary in conventions
  section 3: `refuse-mount`, `mount-ro-only`, `error-on-access`, `remount-ro`, `warn-continue`, `uses-redundant-copy`,
  `refuses-attach`, `attaches-read-only`, `read-range-fails`, `not-detected`, `unobserved`. A check made only on allocate, free or
  lazy-init paths is a `write` entry. When it depends on a mount option or volume setting (ext4 `errors=`), say so in `depends_on`.
- **What the checker does**, if the format has one: `fix-no-loss`, `fix-discards-data`, `report-only`, `abort`, `not-detected`,
  `unobserved`, with the problem code where there is one. A checker entry is left out when the format has no checker.

Write what the sources say, with a pointer to the check site or the document; `unobserved` where they do not say. Phase 2 observes it.

## Where the rules come from

Anchor-style lists, extracted by script, so the catalog can be mapped for completeness:

- **The checker's problem table.** For ext4, `e2fsck/problem.c`: every inconsistency e2fsck knows. Each code maps to an invariant or
  is set aside with a reason.
- **The reader's own checks.** Every site that reports corruption (`ext4_error`, `-EFSCORRUPTED`, `-EFSBADCRC`) and every validation
  function. A closed driver's documented error codes and event messages take their place.
- **Specification requirements.** For a specification, `spec-anchors.py` gives every MUST, SHOULD and MAY sentence and the layout
  rows; each sentence about stored bytes maps to an invariant, and the layout rows give the break offsets.
- **Checksums and redundant copies.** Every checksummed structure is an invariant ("checksum matches"); every duplicated structure
  (backup header, second region table, footer copy) gives "the copies agree" and "one copy is bad", where `uses-redundant-copy` is the
  usual action.
- **Reserved or unused fields.** One invariant per field group: non-zero bytes there (conventions section 7).
- **The checker's test suite.** For ext4, e2fsprogs `tests/`: mostly a damaged image plus the expected repair. Each test is an example
  of one or more invariants; point to it.
- **Leads from discover.** Forms no writer produces that the reference reader or checker refuses or repairs, and the variation
  pass's redundancy and range items.

The extractors follow discover's rules (conventions section 5; corpus-discover step 2): narrow by text, parse with time limits, fail
loudly, a self-check, the anchor key on every row.

## Workers

| Step | Unit | Worker writes (under `.corpus-work/<fs>/invariants/`) | Model tier |
|---|---|---|---|
| 1. Lists | one worker per source list above | its extractor (in `tools/corpus/<fs>/invariants/`), its TSV in `catalog/<fs>/invariants/` | mid |
| 2. Enumerate | two passes per area: by list item and by structure | `enumerate-<pass>/<area>/out.jsonl` (stubs) | mid |
| 3. Elaborate | one worker per 10-15 stubs | `elaborate/<unit>/out.jsonl` | mid |
| 4. Map | one worker per list with unmapped items | `map-<list>/out.tsv` | small |
| Review | per unit of steps 2 to 4: the fixed pipeline of conventions section 0. The reviewer asks which broken rules are missing and whether each break can be built as written | `review/<batch>.jsonl` | small, mid to settle |

Enumeration works as in corpus-discover step 3: a stub is the ID, the rule in one line, its list keys and one pointer; the two passes
are unioned by script, `find-dups.py` proposes matches, and the stubs only one pass found measure recall. Use the same areas as
discover. Every brief starts from [../_shared/brief-template.md](../_shared/brief-template.md).

## The record

One JSON object per line in `catalog/<fs>/invariants.jsonl`. IDs are `<FS>-INV-<AREA>-<NNN>`.

```json
{
  "id": "EXT4-INV-DIR-007",
  "area": "dir",
  "rule": "A directory entry's rec_len keeps the entry inside its block and is at least 12 plus the name length rounded up to 4",
  "status": "hypothesis",
  "confidence": "sourced",
  "break": {"base": "EXT4-DIR-001",
            "edits": [{"structure": "ext4_dir_entry_2", "field": "rec_len", "offset": 4, "size": 2, "value": "block size + 4"}],
            "checksum": "stale: the directory block checksum is not recomputed",
            "also_breaks": ["EXT4-INV-CSUM-004"],
            "how": "second entry of the first directory block"},
  "expected": {"reader": [{"path": "read", "action": "error-on-access", "depends_on": "errors="}],
               "checker": [{"tool": "e2fsck", "action": "fix-discards-data", "problem": "PR_2_DIR_CORRUPTED"}]},
  "applies_to_cases": ["EXT4-DIR-001"],
  "examples": ["e2fsprogs tests/f_baddir"],
  "pointers": ["fs/ext4/dir.c:92 __ext4_check_dir_entry", "e2fsck/problem.c:1569"],
  "notes": ""
}
```

`break` is one targeted edit on a copy of a corpus image form named in `base`; it is how Phase 2 builds the failure image. Its
offsets and sizes come from the struct-field or layout anchors and are exact. It says what happens to the structure's checksum and
lists in `also_breaks` the other invariants the edit breaks. A rule that no single edit can isolate keeps `also_breaks` and says why
in `notes`. `confidence` and `pointers` are as in conventions section 3.

## Done means

- `lint-catalog.py catalog/<fs>/invariants.jsonl --done` reports nothing: schema and action vocabulary, links resolve, no duplicate
  ID, every live invariant has a `rule`, a `break` with exact edits, and at least one `expected.reader` entry
- `check-citations.py` finds every pointer, in `invariants.jsonl` and in every list in `catalog/<fs>/invariants/`
- `unmapped-anchors.py` reports every item of every list from step 1 mapped to an invariant or set aside with a reason
- `find-dups.py` reports no undecided pair
- `driver.py` reports no open unit, and every fix unit passed `check-fix-scope.py`
- every unit went through the review pipeline once; disputed records are noted and put to the user

## Report

Add to `catalog/<fs>/report.md`: invariants by area and by expected reader action, the stubs only one pass found, the scenarios the
reviews added, and any rule whose behaviour depends on a mount option or setting. Items set aside go to the user in your message.
