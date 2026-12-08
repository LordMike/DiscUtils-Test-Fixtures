# VHDX: Phase 1 (Discover) report, amendment

This report replaces the attempt-1 report. The amendment re-ran recall with two independent enumeration passes per object, built
`variation.tsv` for all seven objects, renumbered and re-elaborated the catalog, and repeated the invariant, map, ledger and
duplicate steps. Branch `claude/vhdx-attempt-1-4d8133`.

## Round F (2026-12-08): fixes after the independent review

This section supersedes the counts below where they differ. Commits d6dbbe5..65bf8af. Disk2vhd is a writer (HEADER-017
revived; INV-LAYOUT-004 narrowed); INV-BAT-062 stays an invariant for Phase 2. Added qemu-img default-output classes
(R-037/R-038, BLOCK-010/-020, PARAM-020, LAYOUT-008), PLOC-042, INV-BAT-063. Edit values now use one notation (JSON integers,
`bytes ..`, `fill 0xNN`; rules section 4). Duplicates and products merged (19 cases, 3 invariants retired net; writer
behaviour moved to recipes R-039..R-043); 326 boilerplate pointers trimmed. Ledger V-002 and V-027 corrected. 35 cases with
no scriptable route got exact field-edit builds; LOG-032 is built by qemu-img log_size. One review finding rejected
(INV-BAT-061 stays: Addendum 1).
- Result: 263 live cases, 103 live invariants, 43 recipes, 27 ledger entries. Checks rerun by the parent session: lint --done 0
  problems on all seven files; find-dups 0 undecided on both signals across areas; check-citations 4825 pointers, 0 problems;
  every live case in a variation row; no open entries.
- Leftover points settled by the existing rules (parent session): Disk2vhd era is `latest` (eras are coarse; the release was
  from memory); HEADER-019 stays merged into INV-LAYOUT-034 (one rule, bad values in notes); INV-BAT-063 stays an invariant
  (spec silent, no writer, Addendum 1; Phase 2 moves it if Windows ignores padding entries); PLOC-014 (volume_path value form)
  and PLOC-003 (which keys are present) are different dimensions and both stay; field-edit base preconditions (4 MB New-VHD
  layout, first block at 4 MB, 32 MB block size) are checked by Phase 2 before editing.

## Round 3 (2026-12-08): rules v2 placement, gaps and coverage

This section supersedes the counts below where they differ. Rules v2 (the spec stands in for the closed reader): a field the spec
says a reader ignores is a case; "must be" with no read rule and no writer is an invariant; reserved groups are one record per
structure.
- Re-placed: 6 cases became invariants (HEADER-017 into INV-LAYOUT-004; HEADER-020, -023 into INV-LAYOUT-009; BLOCK-022,
  SBM-017, SBM-026 into new INV-BAT-062, FileOffsetMB 0 where reserved), 1 invariant became a case (INV-LAYOUT-030 into the
  revived HEADER-011), 2 reserved-group merges (INV-META-022 into -002, -023 into -011).
- Counts: live cases 278 -> 273 (240 hypothesis, 33 reader-only), live invariants 117 -> 115; retired 83 cases, 13 invariants;
  ledger 27 rows; variation.tsv 529 rows.
- Duplicates: 126 candidate pairs decided, all keep-apart; no undecided pair on both signals across areas.
- Older [MS-VHDX] revisions (v1.00 to 7.0, errata) diffed against 8.0: 29 stored-form changes, 25 already in the ledger,
  VHDX-V-029 (log entry Tail base) and VHDX-V-030 (CDA348C7 label in 1.0) added; renames left out as editorial.
- Phase-2 nits fixed: DIFF-030 wording, DIFF-037 and DIFF-044 requires; REGION-009 and -010 built by qemu-img.
- Variation review of the seven objects: no class missing for an in-scope writer.
- Checks (rerun by the parent session): lint --done 0 problems on cases, ledger, variation.tsv, both maps, writers.tsv; on
  invariants only the 7 open entries; find-dups per area exit 0, across areas 0 undecided on both signals; check-citations 5114
  pointers, 0 problems.
- Answered (user, 2026-12-08): v1.00's "not validated" read rule counts, so every Reserved group is a tolerated case (b7e68c3).
  Nine invariants became reader-only cases, one per group: INV-BAT-001 -> BAT-071, INV-META-002 -> META-038, INV-META-011 ->
  META-039, INV-META-015 -> PARAM-029, INV-DIFF-001 -> PLOC-041, INV-LOG-007 -> LOG-123, INV-LOG-013 -> LOG-124, and the
  reserved spaces INV-LAYOUT-031 -> IDENT-006, INV-LAYOUT-032 -> LAYOUT-006 (which also holds the unassigned 320 KB-1 MB tail of
  the header section, tolerated like free space). Counts now: live cases 282, live invariants 106; no open entries. Checks rerun:
  lint --done 0 problems on all seven files, find-dups clean per area and 0 both-signal pairs across areas, check-citations 5168
  pointers, 0 problems.

## Scope (unchanged from attempt 1)

- **Container only** (user decision). VHDX is treated as a container of bytes: a block device. The catalog covers the VHDX file itself: header section, region table, log, BAT and sector bitmap, metadata region, parent locator and differencing chains, and the official operations that change the stored form (create, resize, compact, convert, mirror, merge). The virtual disk's contents are not modelled. No partition table or filesystem is assumed, and test images hold whatever payload a case needs: zeros or sentinel bytes.
- **VHD Set (.vhds) is out of scope** (user decision): it holds no disk data. Pages about VHD Set files were set aside in `sources-skipped.tsv`.
- **Cut-off:** Windows 8 / Windows Server 2012, [MS-VHDX] v1.00 (2012-08-25). Decided by the user: VHDX first shipped there, so no VHDX form predates it.
- **Evidence: published documents only.** [MS-VHDX] (v1.00 and revisions 1.0 to 8.0, with errata) is the authority. Official Microsoft documentation (PowerShell Hyper-V module, Virtual Disk API, WMI, diskpart pages) is used for writers and options. Two definition sources were added:
  - [MS-DTYP] for the GUID byte layout;
  - RFC 3720 section 12.1, for the CRC-32C term only, by user decision.

  Nothing was run on this machine. No Windows program, cmdlet, help text, registry key or system file was used as evidence. Everything only Windows can show is in `observe`.

## Counts before and after

| | Before (attempt 1) | After |
|---|---|---|
| Cases | 218: 187 hypothesis, 9 reader-only, 22 retired | 356: 242 hypothesis, 36 reader-only, 78 retired |
| Invariants | 95 (none retired) | 127: 117 hypothesis, 10 retired |
| variation.tsv rows | none | 535 |
| Version ledger rows | 24 | 25 (recorded_as: none 23, latest-driver 1, older-driver 1) |
| Writer recipes | | 36 |
| Decided duplicate pairs | | 4,543 |

- Live records per area (cases / invariants): header 31/12, region 20/15, log 60/31, metadata 40/24, bat 40/14, sbm 28/0
  (sector bitmap invariants sit in INV-BAT), chain 59/21.
- Retired records keep `moved_to`; the retired count grew because pass 2 found finer and coarser forms of the same case, and
  rules section 2 (granularity) merged them.
- Anchors: 226 on-disk keys in `anchor-map.tsv` and 158 normative keys in `invariant-map.tsv`, all mapped. New anchor lists:
  `anchors/recipe/qemu-img.tsv` (109 rows) and 23 rows in `anchors/on-disk/structure-extra.tsv`, both reproduced by kept scripts
  under `tools/corpus/vhdx/anchors/`.

## Recall: pass 1 against pass 2

Matched = pass-2 stubs covered by or the same as a pass-1 record. Only-pass-2 stubs were kept as new records.

| Object | Cases: matched / only pass 1 / only pass 2 | Invariants: matched / only pass 1 / only pass 2 |
|---|---|---|
| log | 27 / 6 / 16 | 28 / 4 / 5 |
| metadata | 37 / 6 / 9 | 37 / 0 / 3 |
| BAT | 19 / 12 / 3 | 10 / 0 / 2 |
| file identifier and headers | 28 / 5 / 10, plus 1 lead | 8 / 1 / 5 |
| region table | 9 / 0 / 8, plus 1 lead | 10 / 1 / 4 |
| sector bitmap | 32 / 0 / 2 | 10 / 0 / 1 |
| parent locator and chain | 37 / 7 / 16, plus 3 leads | 19 / 0 / 3 |

Pass 2 found something pass 1 missed in every object; the largest gaps were the log, the header and the chain. Every gap from
the outside (Fable) review was either named as covered by an existing record or kept as a new stub.

## Variation (variation.tsv, 535 rows)

| Object | Rows |
|---|---|
| log | 107 |
| parent locator and chain | 93 |
| metadata | 81 |
| BAT | 76 |
| file identifier and headers | 67 |
| sector bitmap | 62 |
| region table | 49 |

Each object has the 9 dimensions, one `typical:` per dimension, `members` rows naming on-disk anchor struct groups, and no ID
twice in a dimension. The reader-driven pass and the variation pass added stubs that were elaborated in 10 to 15 record units.

## Units and time

207 driver units: 199 done, 8 marked failed. The 8 are re-reviews folded into other units (named with reasons in
`driver.py status`). About 11.6 worker-hours in total; about 2.1 hours wall time between the first unit start and the last unit
end recorded in the driver state. Up to 8 workers ran at once. Workers were Sonnet (produce, settle, fix, script) and Haiku
(review).

## Done means (all green)

- `lint-catalog.py --done`: 0 problems on cases (356), invariants (127) and ledger (25).
- `variation.py --done`: 535 rows, 0 problems.
- `check-citations.py`: 5,413 pointers, 0 problems.
- `find-dups.py --all-areas --done` against `dups-decided.tsv`: exit 0.
- `unmapped-anchors.py`: 0 unmapped on both maps.
- `coverage.py`: passes (see the caveat below).
- Driver: no open units, 0 open disputes, 0 questions.

## Decisions applied

- **Granularity** (delegated to the orchestrator): decided with the pilot (log, metadata, BAT) and frozen in `rules.md` version 1,
  section 2.
- **Rules Addendum 1** (after the freeze, recorded in `rules.md`, no version bump):
  - an undocumented variant is treated as corruption and recorded as an invariant;
  - truncation is an invariant whose break is a file-length edit;
  - a kind change before catalog entry is a renumbering;
  - self-contradicting spec text is noted both ways (for example parent_linkage2), as hypotheses with the question in `observe`;
  - every base needs an exact build route.
- Pilot dispute rulings: `.corpus-work/vhdx/leads/pilot-disputes-decided.tsv` (uncommitted work file).
- IDs were renumbered where the kind changed (for example DIFF-027 to INV-DIFF-017, PLOC-020 and 022 to INV-DIFF-018 and 019).
- Attempt-1 gaps now closed: chain cycles (VHDX-INV-DIFF-014); DIFF-011 retired into VHDX-INV-DIFF-009.

## Open user questions

None. No `open` entry of kind user was recorded.

## Caveats and notes for Phase 2

- **Coverage is checked against the pinned [MS-VHDX] 8.0 text only.** The `paths` of the ms-vhdx source now name only
  `ms-vhdx.txt`; older revisions were read by workers but are not coverage-checked. Coverage ran on a local mirror of the source
  cache with local git tags, because the tag check failed on the shared cache.
- Small open nits for elaboration in Phase 2: DIFF-030 wording; DIFF-037 `requires`; DIFF-044 `requires` -SizeBytes on the
  child; REGION-009 and 010 may equal the base.
- Writers, field-edit forms and observations: as in attempt 1. Every invariant still needs an observation of what Windows and
  Test-VHD do; none is documented.

## Tool quirks

- `driver.py` has no command to reset a unit's status or set gates for a new step; these were edited in `state.json` by hand.
- `check-fix-scope.py` refuses a `+ID` line for a stub already in the given set, and a settle that renumbers needs filtered
  given and fix-list files.
- `merge.py` does not split by kind; a work script (`merge_split.py`) routes "-INV-" IDs to invariants.jsonl.
- `variation.py` rejects `members` rows that do not name an anchor struct group, and IDs that no longer exist.
- Workers sometimes created a repo-level `tmp/`; it was moved into `.corpus-work/vhdx/stray-repo-tmp/`.
