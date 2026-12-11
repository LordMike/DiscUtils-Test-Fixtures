# VHDX catalog

## Format

VHDX (Virtual Hard Disk v2) is Microsoft's virtual disk file format: a 1 MB header section (file type identifier, two headers,
two region table copies), a log, the block allocation table (BAT) with its sector bitmap blocks, a metadata region and, for a
differencing disk, a parent locator that links it to its parent. The authority is the specification [MS-VHDX] (`sources.json`
`authority`, class `specification`): the official driver, the Windows virtual disk stack, is closed. VHDX is treated as a
container only: the catalog covers the file's own structures, never the virtual disk's contents (payload is opaque bytes), and VHD
Set (`.vhds`) files are out of scope. The cases are the on-disk forms a VHDX reader must handle; the invariants are the rules every
valid file obeys, each with the edit that breaks it.

## Current as of

Accepted for Phase 2 by the user on 2026-12-11, at the audit's wave limit. The stopping rule is not met: wave 11 confirmed 4
major findings, all fixed, and waves 8-11 confirmed 4-8 majors each. Phase 2's builds and observations are left to catch the
residual errors; `.corpus-work/vhdx/phase1-stop.md` (local) lists the weak spots: qemu helpers, base fields, parent links and
field maxima. The catalog was last declared complete on 2026-12-08 for these sources:

- ms-vhdx: [MS-VHDX] revision 8.0 (2024-04-23), with revisions v1.00 (2012-08-25) to 7.0 and the [MS-WINERRATA] errata of
  2023-04-28 read for the version survey
- windows-sdk-virtdisk: `virtdisk.h` from NuGet Microsoft.Windows.SDK.CPP 10.0.26100.9457
- sdk-api at 656e9656bfae, win32 at bc82a65f74ef, windowsserverdocs at cadbfed605b5 (MicrosoftDocs repositories, pinned commits)
- learn-snapshots: learn.microsoft.com pages without a public repository, snapshot of 2026-12-06
- ms-dtyp: [MS-DTYP] revision 42.0 (2024-11-19), for the GUID byte layout only
- rfc3720: RFC 3720 section 12.1, for the CRC-32C term only
- qemu at v11.1.4 (a common writer and an open reader; a pointer, never the authority)
- windows: observed source, no builds recorded yet (Phase 2)

IDs are permanent from this line on: never renumbered or reused.

## State

- Cases: 375 records. Live 271: 225 `hypothesis` and 46 `reader-only`. Retired 104: 46 out-of-scope (operations moved to writer
  recipes), 44 duplicate, 14 moved-to-invariant.
- Live cases per area: header 27, region 20, log 66, metadata 41, bat 36, sbm 26, chain 55.
- Field edits on a qemu-img base set Required = 1 on the BAT and metadata region table entries (and recompute both table
  checksums) wherever the record expects `reads-as-valid`: qemu-img writes Required = 0 and the specification does not say what a
  reader does with it (audit wave 9; reader trace R10).
- Build routes of live cases: most forms are exact field edits on a traced qemu-img base, many with a Windows virtual disk stack
  route beside them; every writer route is era `latest` (no past form needs an older writer).
- Builds and readers traced (corpus-discover step 4b) for every live case and invariant: writer traces `traces/new-vhd.md` (with
  the cmdlets' parameter sets), `traces/createvirtualdisk.md` (closed writer, from documentation) and `traces/qemu-img.md` (qemu
  `block/vhdx*.c`, with base layouts); reader traces `traces/qemu-reader.md`, `traces/qemu-reader-log.md` (qemu, branch by
  branch), `traces/ms-vhdx-reader.md` (the specification's reader rules for the closed reference reader) and
  `traces/windows-api-outcomes.md` (the documented outcomes of the closed reader and checker APIs: ValidateVirtualHardDisk,
  Test-VHD, OpenVirtualDisk, AttachVirtualDisk, GetVirtualDiskInformation; every live record was checked against it). Each trace ends with
  its corrections. Every live record was checked against them and reviewed; `expected` follows the reader traces.
- Invariants: 134 records. Live 104 (81 sourced, 23 hypothesis), all `hypothesis` status. Retired 30: 17 moved-to-case, 10
  moved-to-invariant, 3 out-of-scope.
- Live invariants per area: INV-BAT 14, INV-DIFF 19, INV-LAYOUT 24, INV-LOG 26, INV-META 21.
- Expected reader action (rules version 3): set from a MUST or SHALL reader rule of the specification where one decides the
  image (159 live cases `reads-as-valid`; 26 live invariants with a refusal on some path), otherwise `unobserved` with the rule
  quoted in `notes` (lines starting `v3:`); qemu's outcome is stated from its code where a record names it. Checker actions
  (Test-VHD, Msvm ValidateVirtualHardDisk) are `unobserved`, except ValidateVirtualHardDisk `report-only` where its page documents
  the outcome (a broken or cyclic chain: VHDX-DIFF-028, -036, VHDX-PLOC-007, VHDX-INV-DIFF-014; audit wave 6).
- Writer recipes: 43 (`writer-recipes.jsonl`): compact, convert, mirror, resize, merge, state changes and writer behaviour.
- Version ledger: 27 rows (recorded_as none 25, latest-driver 1, latest-tools-option 1).
- `variation.tsv`: 537 rows over 7 objects (BAT, file identifier and headers, log, metadata, parent locator and chain, region
  table, sector bitmap), 9 dimensions each plus `members`; 527 classes (376 case, 123 invariant, 19 out-of-limit, 9 n/a).
- `map.tsv`: 384 keys from 6 lists, 291 mapped and 93 not-relevant (on-disk: constants, spec-layout, structure-extra; invariant:
  spec-rules, error-codes, checker-outcomes). Recipe lists are vocabulary and not mapped.
- `dups-decided.tsv`: 4,725 decided candidate pairs. `sources-skipped.tsv`: 80 files set aside.
- Audit (corpus-audit attack waves): 11 waves, 125 auditors; confirmed per wave (major/minor): wave 1 2/3, wave 2 13/3, wave 3
  4/8, wave 4 4/1, wave 5 2/1, wave 6 5/3, wave 7 1/1, wave 8 8/4, wave 9 4/2, wave 10 7/2, wave 11 4/0. Every source slice has
  been attacked (84/84). Waves 4 to 11 ran on the whole catalog (12 auditors each, twins, noise mix). Every confirmed finding of
  waves 1 to 11 is fixed, with the sibling scan after each fix round. The run stopped at its wave limit, not the stop rule; why,
  and the step behind each finding since wave 8, are in `.corpus-work/vhdx/phase1-stop.md`. Twins: in wave 10 the two twins
  found disjoint problems (0/7), so what is still missed cannot be estimated as small.
- No record carries an `open` entry. `rules.md` version 3 (frozen 2026-12-11) is in force and every record was migrated to it:
  forms the text forbids with no writer are placed by what the reference reader does (VHDX-LOG-091 `reader-only`;
  VHDX-HEADER-009 moved to VHDX-INV-LAYOUT-105; VHDX-INV-LOG-001, -003, -004, -023 moved to VHDX-LOG-127, -128, -129, -126),
  and build routes that reach a form another way carry their own `requires`.

## Known gaps

- Coverage (`coverage.py`, `unmapped-anchors.py`) is checked against the [MS-VHDX] 8.0 text only. The older revisions were diffed
  against 8.0 for the ledger (stored-form changes) but their anchor lists are not mapped.
- The closed driver's behaviour is undocumented: almost every expected reader and checker action is `unobserved`, and 88 live
  cases and 21 live invariants rest on inference (`confidence: hypothesis`). Self-contradicting specification text (for example
  parent_linkage2) is recorded both ways as hypotheses; Phase 2 observation decides.
- The spec-layout list (`spec-anchors.py`) counts a bit field from bit 0 of its own word, so the field after it gets a wrong offset
  (Metadata Table Entry Reserved2 at 24:4, truly 28); `structure-extra` holds the right offsets (SI-092, still open).
- Spec-silent rulings, for Phase 2 to observe: VHDX-INV-LAYOUT-105 (the specification never says a nonzero LogGuid with no entry
  must be refused; wave 5) and VHDX-INV-LAYOUT-014 (the rule says a region table copy with a bad checksum "is not valid", but the
  specification defines only the checksum, not validity or which copy a reader uses; wave 7; the rule's wording is not changed).
- Question for the user: VHDX-DIFF-028, -036 and VHDX-PLOC-007 keep ValidateVirtualHardDisk `report-only` (audit wave 6
  rulings), while `traces/windows-api-outcomes.md` marks "a missing parent file is a broken link" as inferred, not stated; and
  GetVirtualDiskInformation's documented `ParentResolved = FALSE` has no action word in the catalog's checker vocabulary.
- Question for the user: edit `offset` is counted from the start of the named structure in some records (VHDX-HEADER-005: 32)
  and is an absolute file offset in others (VHDX-INV-DIFF-017, VHDX-SBM-027); both are self-consistent, but the catalog needs one
  convention (audit waves 9 and 10).
- `find-dups.py --done` reports 836 undecided candidate pairs (904 before this round), all on the pointer signal alone (records
  citing the same reader-rule lines); no unit has decided them.
- VHDX-INV-LOG-002 (entry checksum) is broken on the third entry of three, which reads as valid on both paths like the records moved
  to cases under version 3; it is kept an invariant because many breaks name it in `also_breaks` (a question for the user).
- `rules.md` and some record notes still name the files from before the flat layout: `writers.tsv` is now `sources.json`
  `writers`, `checkpoints.json` is `sources.json` `survey`, and `anchors/...` lists are regenerated into
  `.corpus-work/vhdx/lists/`.

## For the next phase

- Writers (`sources.json` `writers`): Windows virtual disk stack (reference writer and reader, from Windows 8; options
  `SectorSizeInBytes=4096` from Windows 8, `DataAlignment` from Windows 10 version 1709); qemu-img (common writer, from QEMU 1.7;
  options `subformat=fixed`, `block_state_zero=off`, `block_size`, `log_size`); Disk2vhd (common writer of the identical-headers
  form, era `latest`). No case needs an older writer.
- Version survey: cut-off Windows 8 / Windows Server 2012 with [MS-VHDX] v1.00 (2012-08-25), decided by the user. Checkpoints:
  v1.00 (Windows 8 / Server 2012) and revision 1.0 (2016-07-14, assumed in use, not dated further by user decision); the ledger
  rows each covers are in `sources.json` `survey.releases`.
- Field edits: most live cases and every invariant break are built by exact field edits. No document gives the layout of a fresh
  Windows file (`traces/new-vhd.md`), so edits sit on the qemu-img bases `traces/qemu-img.md` lays out (8 MiB file, log at 1 MiB,
  BAT at 2 MiB, metadata at 3 MiB, Required 0 in the region table), or state offsets as expressions of named fields of a Windows
  base (differencing forms, which qemu cannot create); Phase 2 reads those fields from the built file before editing.
- Observations: every invariant needs what Windows (attach, read, write) and Test-VHD / ValidateVirtualHardDisk do with it.
  VHDX-INV-BAT-062 (FileOffsetMB nonzero where reserved) stays an invariant for Phase 2; VHDX-INV-BAT-063 (padding entries of a
  differencing BAT) stays an invariant and moves to a case if Windows ignores the padding entries.
- Writer recipes (43) are the operations Phase 2 runs to produce their `forms`. Observing Windows needs an environment with a
  recorded build.

## Features

Cases:

- VHDX-IDENT (header): file type identifier: signature and Creator string forms, reserved space.
- VHDX-HEADER (header): the two headers: which is current, SequenceNumber, log GUID and version fields.
- VHDX-LAYOUT (header): header section slots, structure placement, alignment, free and trailing space.
- VHDX-REGION (region): region table copies, entry counts, region offsets and lengths.
- VHDX-LOG (log): log region, entries, descriptors, sequences, ring wrap and replay states.
- VHDX-BAT (bat): BAT entry encoding, size and padding, chunk ratio, last-block and end-of-file forms.
- VHDX-BLOCK (bat): payload block states and their offsets in dynamic, fixed and differencing files.
- VHDX-SBM (sbm): sector bitmap entries and blocks: states, bit order, placement.
- VHDX-META (metadata): metadata table and known items: order, alignment, flags, unknown items.
- VHDX-PARAM (metadata): File Parameters: block size, LeaveBlockAllocated, HasParent, sector sizes, reserved bits.
- VHDX-SIZE (metadata): virtual disk size limits: zero, one sector, minimum, 64 TB maximum.
- VHDX-USERMETA (metadata): user metadata items: count, length, ItemID sharing, flags.
- VHDX-DIFF (chain): differencing disks: linkage to the parent, chain depth, block reads through the chain.
- VHDX-PLOC (chain): parent locator: keys, path and GUID value forms, stale and resolving paths.
  or merged into the features above.

Invariants:

- VHDX-INV-LAYOUT (header, region): signatures, header and region table checksums and agreement, region entries, overlap.
- VHDX-INV-LOG (log): log entry and descriptor fields, sequence validity, alignment, no overlap.
- VHDX-INV-BAT (bat): BAT entry states and offsets, uniqueness, no overlap, sector bitmap entries, BAT region size.
- VHDX-INV-META (metadata, chain): metadata table and item fields, known and required items, sizes and their relations.
- VHDX-INV-DIFF (chain): parent locator entries and keys, linkage values, chain without cycles.

## See also

- [`rules.md`](rules.md): the frozen scope and placement rulings for these records.
- [Glossary](../../.claude/skills/_shared/glossary.md) and [conventions](../../.claude/skills/_shared/conventions.md) (record
  shapes, layout, writers, retirement reasons).
