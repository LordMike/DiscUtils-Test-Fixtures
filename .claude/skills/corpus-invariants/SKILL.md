---
name: corpus-invariants
description: Phase 1 of the filesystem conformance corpus, second artifact - list every rule a filesystem's on-disk structures must satisfy (checksums, bounds, counts, tree shape, no loops) as numbered failure cases, each with how to break it and what the official driver and checker actually do when it is broken. Use this when asked about corruption handling, validation, strict or lenient reading, failure or error cases, robustness tests, fsck problem codes, or what a reader should do with a damaged volume.
---

# Invariants: the failure-case catalog

The feature catalog (`corpus-discover`) lists the forms a filesystem takes when its official writers write it. This skill lists the
other side: the rules those forms obey, so that a reader can be tested on what happens when one is broken. It is part of Phase 1 and
has its own artifact, `catalog/<fs>/invariants.jsonl`.

Flipping any bit of an image is a failure, which would make trillions of cases. Almost every flip breaks one of a few hundred rules,
so the catalog counts rules, not bits: one case per rule. Random bit flips are left to fuzzing (`corpus-consume`), which needs no
expected answer beyond "no crash, no hang".

Read [../_shared/conventions.md](../_shared/conventions.md) first: layout, IDs, the orchestrator and worker roles and the review
rounds (section 0), the record rules (section 3) and the rules in section 5 all apply here.

## Record behaviour, not a policy

Whether a reader stops or carries on when a rule is broken is the reader's policy, and it depends on what the reader is for: a
recovery tool reads as much as it can, while a driver that aims to behave like the official one refuses where it refuses. The corpus
does not choose. It records, as cited facts, what the official programs do, and a consumer derives its own policy from them later.

For each invariant:

- **What the kernel does**, per path where they differ (`read`, `write`, `mount`), as one of:

  | Action | Meaning |
  |---|---|
  | `refuse-mount` | the mount fails |
  | `mount-ro-only` | a read-only mount goes on; a read-write mount is refused |
  | `error-on-access` | it mounts, and accessing the object returns an error (`-EIO`, `-EFSCORRUPTED`, `-EFSBADCRC`, `-EINVAL`) |
  | `remount-ro` | meeting it remounts the filesystem read-only |
  | `warn-continue` | it logs the problem and carries on |
  | `not-detected` | the kernel does not check it (with the search that shows it, in `searched`) |

  A check made only on allocate, free or lazy-init paths is recorded on the `write` path. When the action depends on a mount option
  or a superblock setting (`errors=continue` against `errors=remount-ro`, a feature flag), record that in `depends_on`, and the
  default that `mke2fs` sets.
- **What the checker does** (for ext4, `e2fsck`), as one of `fix-no-loss`, `fix-discards-data`, `report-only`, `abort` or
  `not-detected`, with the problem code. Say what the fix changes when data is lost.

Each action is cited at the check site, with a quote. The VFS layer counts as the kernel when it makes the check
(`verify_dirent_name` in `fs/readdir.c`).

## Where the rules come from

Anchor-style lists, extracted by script, so the catalog can be checked for completeness:

- **The checker's problem table.** For ext4, `e2fsck/problem.c` and `problem.h`: every inconsistency e2fsck knows, with a code, a
  description and the fix. Each problem code maps to an invariant or is set aside with a reason.
- **The driver's own checks.** Every site that reports corruption (for ext4: `ext4_error`, `EXT4_ERROR_INODE`, `-EFSCORRUPTED`,
  `-EFSBADCRC`) and every validation function (`__ext4_check_dir_entry`, `ext4_ext_check`, ...). Each site maps to an invariant.
- **Checksums.** Every checksummed structure is an invariant of its own ("checksum matches").
- **The checker's test suite.** For ext4, e2fsprogs `tests/`: mostly a damaged image plus the expected repair. Each test is a
  ready-made example of one or more invariants; cite it. These tests are read here, not in `corpus-discover`.
- **Leads from discover.** Forms no official writer produces that the official driver or checker refuses or repairs
  (conventions section 3, "Where a form goes").

The extractors follow the same rules as discover's anchor extractors: narrow by text first, parse only the files that matter with
time limits, fail with a non-zero exit instead of writing a short list, and a self-check that counts the items a second way.

Closed drivers have no problem table; use the vendor's checker output (`chkdsk` messages) and the documentation, and say in the
report that the list cannot be checked for completeness the same way.

## Workers

| Step | Unit | Worker writes (under `.corpus-work/<fs>/invariants/`) | Model tier |
|---|---|---|---|
| 1. Lists | one worker per source list above | its extractor script (in `tools/corpus/<fs>/invariants/`), its TSV in `catalog/<fs>/invariants/` | mid |
| 2. Invariants | one worker per feature area (the same areas as discover) | `<area>/out.jsonl` | mid |
| 3. Map | one worker per list with unmapped items | `map-<list>/out.tsv` | small |
| Review | after steps 2 and 3: conventions section 0, "Review rounds". The reviewer gets the cited check sites, not the record's wording, and says what the code does when the rule is broken | `review/<batch>.jsonl` | small, mid to settle |

Every brief starts from [../_shared/brief-template.md](../_shared/brief-template.md). Merge by script, as in discover. Feature cases
and invariants link both ways: an invariant names the feature cases whose structures it constrains (`applies_to_cases`), so a test
can break it on an image that has that structure.

## The record

One JSON object per line in `catalog/<fs>/invariants.jsonl`. IDs are `<FS>-INV-<AREA>-<NNN>`, e.g. `EXT4-INV-DIR-007`.

```json
{
  "id": "EXT4-INV-DIR-007",
  "rule": "A directory entry's rec_len keeps the entry inside its block and is at least 12 plus the name length rounded up to 4",
  "kernel": [
    {"path": "read", "action": "error-on-access", "depends_on": null,
     "source": [{"ref": "fs/ext4/dir.c:92 __ext4_check_dir_entry", "at": "v7.3", "quote": "if (unlikely(rlen < ext4_dir_rec_len(1, fake ? NULL : dir)))"}]}
  ],
  "checker": [
    {"tool": "e2fsck", "action": "fix-discards-data", "problem": "PR_2_DIR_CORRUPTED",
     "fix": "PROMPT_SALVAGE: salvage_directory rewrites the damaged entry, and entries it cannot recover are lost",
     "source": [{"ref": "e2fsck/problem.c:1569", "at": "v1.47.4", "quote": "@d @i %i, %B, offset %N: @d corrupted"}]}
  ],
  "applies_to_cases": ["EXT4-DIR-001"],
  "break": {"tool": "debugfs", "how": "set rec_len of the second entry in a directory block to past the block end"},
  "examples": [{"kind": "e2fsprogs-test", "ref": "tests/f_baddir"}],
  "since": "<= v2.6.28",
  "source": [{"ref": "Documentation/filesystems/ext4/directory.rst:50", "at": "v7.3", "quote": "- rec_len"}],
  "searched": [],
  "incomplete": []
}
```

`break` describes one targeted edit on a copy of a corpus image; it is how Phase 2 produces the failure image. Same honesty rules
as the feature catalog: every claim found, checked and absent, or incomplete; nothing from memory.

## Done means

- every item in every list from step 1 maps to an invariant or is set aside with a reason
- every invariant has a `rule`, a `break`, and at least one `kernel` and one `checker` entry, each with a cited action or, for
  `not-detected`, a `searched` entry
- `lint-catalog.py --done` and `check-citations.py`, run on `invariants.jsonl`, report nothing
- every review round is finished

## Report

Add to `catalog/<fs>/report.md`: invariants by area and by kernel action, the review round counts, and any rule whose behaviour
depends on a mount option or setting. List items set aside, for a person to review, in your message to the user, not in the
repository.
