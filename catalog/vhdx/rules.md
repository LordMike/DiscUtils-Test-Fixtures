# Rules for `vhdx` records

**Version:** 4, frozen 2026-12-12. **Record format:** version 2. **Changes:**
- 4, 2026-12-12 (user: "Apply proposed and fables edits", then "Apply all of it"): the general text moved to
  `.claude/skills/_shared/record-format.md` version 2; this file keeps only what is specific to VHDX. Filled in: the checker and its
  verdict mapping (VHDX checkers cannot repair), the key mapping, the reference kinds and edit values, the writers (a debugging
  tool is never a writer), the standard build host. Fable's wording fixes of the VHDX rulings are in section 7. Migration (scripts in
  `tools/corpus/vhdx/`): reader words, `checksum` on every field edit, `requires` token rules (base cases out, API flags as
  `CreateVirtualDisk:Flags`, later calls out), `variants` machine-readable (18 to a setting, 42 under `prose`), `keys.tsv`,
  `locators.tsv`, edit structures starting with a locator name.
- 3 (2026-12-11), 2 (2026-12-08), 1 (after the pilot: log; metadata with the BAT): the rulings of those versions are the ones
  restated in sections 1, 2 and 7 below; what record-format version 1 and 2 now say in general is not repeated.

The record, its vocabulary, placement and the general rulings are in `.claude/skills/_shared/record-format.md`, at the version
above. A rule marked (user, date) is a user decision and is not reopened by a worker, reviewer or settler.

## 0. Run facts

- Sources: `catalog/vhdx/sources.json`, under `${CORPUS_SRC:-$HOME/.cache/corpus-src}/<name>/<version>`. Authority: `ms-vhdx`
  ([MS-VHDX]), class `specification`, read at revision `8.0` (the last revision entry, `errata-2023-04-28`, is errata only; older
  revisions are cited with `@<revision>`). The official driver is closed: what the documents do not say about the reader is
  `unobserved`.
- Cut-off: [MS-VHDX] v1.00 (2012-08-25), Windows 8 / Windows Server 2012, the first release that writes VHDX. Only coarse era
  matters in records: `build.era` is `latest` unless the latest writer no longer writes the form.
- Areas, each owning the objects of section 6: `header` (file identifier, headers, overall layout, file length), `region` (region
  table), `log`, `bat` (BAT, payload block states, disk type fixed/dynamic), `sbm` (sector bitmap), `metadata` (metadata table and
  items, user metadata), `chain` (differencing disks, parent locator, chain resolution). A topic touching two areas is owned by the
  area of the structure whose bytes carry the form.
- Features per area (IDs `<FEATURE>-<NNN>`): header: VHDX-IDENT, VHDX-HEADER, VHDX-LAYOUT; region: VHDX-REGION; log: VHDX-LOG;
  bat: VHDX-BAT (entries, disk type), VHDX-BLOCK (payload block states); sbm: VHDX-SBM; metadata: VHDX-META (table), VHDX-PARAM
  (file parameters, sector sizes), VHDX-SIZE (virtual disk size), VHDX-USERMETA (user items); chain: VHDX-DIFF (differencing disk,
  chain resolution), VHDX-PLOC (parent locator). Invariants: `VHDX-INV-<AREA>-<NNN>` with AREA one of LAYOUT (header and region),
  LOG, BAT (bat and sbm), META, DIFF (chain).
- Recipes: `writer-recipes.jsonl` (`VHDX-R-<NNN>`) holds operations (resize, compact, convert, merge, mirror, set-parent) and writer
  behaviour not visible on disk; the forms they leave are cases.
- Audit wave limit: three whole-catalog waves plus one targeted wave on what each fix round touched. Waves 1 to 11 ran before this
  limit was set; the stop rule of the old skill was not met at wave 11.

## 1. Scope

The default scope is conventions section 7, and the goal and its limit are at the top of the conventions.

Format-specific exceptions (from the pilot, each answered by the user):

- None beyond the default scope. VirtualBox (a read-only VHDX backend) is not a writer; VHD Set files and anything inside the
  payload are other formats.
- Disk2vhd (Sysinternals) is a common writer (user, 2026-12-08, after the Fable review): it writes two byte-identical headers with
  equal SequenceNumber (qemu:block/vhdx.c:494-497), a case the reader accepts; equal SequenceNumber with different headers stays an
  invariant.

## 2. Writers

Record-format section 9. The entries are `writers` in `catalog/vhdx/sources.json`.

- Reference writer: `Windows virtual disk stack`, reached through its front ends, which are options of it and not writers: New-VHD,
  Set-VHD, Resize-VHD, Optimize-VHD, Convert-VHD, Merge-VHD, Mount-VHD, diskpart, the virtdisk API, the WMI image management
  service. Its era is Windows 8 (format version 1.00); an option row only where a form needs a later one (SectorSizeInBytes=4096,
  DataAlignment).
- Common writers: `qemu-img` (QEMU 1.7; options `subformat`, `block_state_zero`, `block_size`, `log_size`) and `Disk2vhd`. Foreign
  creators: none.
- Reference reader: `Windows virtual disk stack`. An open secondary reader (qemu `block/vhdx.c`, libyal) is a pointer, never the
  authority.
- Debugging tools: none. A binary editor (a byte write at an offset) is a build method like a field edit, never a writer (user,
  2026-12-08; this replaces the earlier line that counted a debugging tool's structure-building commands as writers).

## 3. Checker and verdict mapping

Record-format sections 7 and 10.

- Checker: `Test-VHD` (Hyper-V PowerShell module), with the virtdisk
  `Msvm_ImageManagementService.ValidateVirtualHardDisk` as the API form of the same check. **Neither can repair:** the check run is
  the run Phase 2 observes (`Test-VHD -Path <file>`, which returns True or False), so a `fixed` verdict does not exist and the
  words `fix-no-loss` and `fix-discards-data` are never used in this catalog. The manifest comparison of section 7 of the record
  format is empty for this format: a check run changes nothing.
- Verdicts:

| Verdict | `Test-VHD` / `ValidateVirtualHardDisk` result | Checker word |
|---|---|---|
| clean | `Test-VHD` returns True; the validation call succeeds | `no-change` |
| fixed | not possible | none |
| problem left | `Test-VHD` returns False or the validation call returns an error | `report-only` |
| aborted | the cmdlet or call fails before a verdict (access denied, file locked, a missing parent that stops the run) | `abort` |

- Edges: `not-detected` (invariants only) and `unobserved` as in the record format. Whether a missing parent counts as a verdict of
  False or aborts the run is not documented: `unobserved` (see `traces/windows-api-outcomes.md`).
- The log: the reader replays a dirty log on a read-write open; a read-only open does not write (the choice is a
  `reader_parameters` entry). What `Test-VHD` does with a dirty log is `unobserved`. A replay that leaves a clean verdict is
  `no-change`, the replay named in `logical_effect` (record-format section 7, A1).
- The reader's open step and read: the open step is `attach` (`Mount-VHD`, or AttachVirtualDisk) and `open` (OpenVirtualDisk, for a
  file that is not attached); the read is a range read of the subject's virtual sectors or the attached disk. A word of the record
  format's reader table is used for each; the entry point goes in `path`.

## 4. Key mapping and build host

Record-format sections 4 and 6.

- Option keys: `<tool>:<option>` for `New-VHD`, `Convert-VHD`, `Resize-VHD`, `Set-VHD`, `Merge-VHD`, `Optimize-VHD`, `Mount-VHD`,
  `Checkpoint-VM` (the option spelled with its leading `-`), and `qemu-img` (the `-o` name, without `-o`). The virtdisk API
  `CreateVirtualDisk:<member>` for a member of CREATE_VIRTUAL_DISK_PARAMETERS, and `CreateVirtualDisk:Flags` with the flag name as
  the value (a key spelled in capitals reads as an environment variable). Rows of `catalog/vhdx/keys.tsv`, made from the recipe lists.
- Environment keys and configuration keys: none; no VHDX writer reads either.
- Settings that look like actions, and the reverse: a later call on the disk (SetVirtualDiskInformation, Resize-VHD, Merge-VHD,
  Optimize-VHD after creation) is an action and goes in `build.how`, not in `requires`. A disk type is chosen by the switches
  `-Dynamic` / `-Fixed` / `-Differencing`, not by one key with values, so a variant over the disk type is `prose`.
- Standard build host: a Windows host with the Hyper-V PowerShell module and the virtdisk API (Windows Server or Windows 11 with
  Hyper-V), and qemu-img as the open secondary reader and writer. Its versions are pinned by a person when Phase 2 starts and named
  in `sources.json` `environment`; they are not yet pinned. Setup by a person, once: membership of Hyper-V Administrators (or an
  elevated service account) so that the unit's account can run attach and `Test-VHD` without prompts (SI-052).
- Closed-writer base dumps: a script unit builds each default base of the Windows stack (a fresh `New-VHD` dynamic and fixed disk)
  in the standard build host and writes `traces/base-windows-virtual-disk-stack.md`, marked observed (SI-051). Not yet done:
  until then a field edit on a Windows base locates its target by a reference kind of section 5, never by a literal offset.

## 5. Reference kinds

Record-format section 5. The closed list of references a field edit may use to locate a structure the writer places:

- `fixed offset`: a structure at a file offset the format fixes (File Type Identifier 0; Header 1 at 64 KB, Header 2 at 128 KB;
  Region Table 1 at 192 KB, Region Table 2 at 256 KB).
- `region by GUID`: the region named by the region table entry with that GUID (BAT, metadata): its `FileOffset`; the structures
  inside it by their index (BAT entry n, metadata table entry n).
- `metadata item`: the metadata region start plus the `Offset` of the metadata table entry with the item's ItemID.
- `log offset`: `LogOffset` of the active header, plus the position of the entry (the head entry, entry n of the sequence), then the
  descriptor or data sector inside it.
- `BAT entry`: the block named by the `FileOffset` (1 MB units) of BAT entry n (a payload block or a sector bitmap block).
- `file in chain`: the file of a differencing chain by name (parent.vhdx, mid.vhdx, child.vhdx); the structure inside it follows.

Locators: `catalog/vhdx/locators.tsv` (84 structures, with the kind). **An edit's `offset` is counted from the start of the structure
named by `structure`**, never from the start of the file (the earlier catalog used both; the records that used a file offset keep it
in `how` until the fix pass rewrites them).

Edit values: an integer is a JSON number, written little-endian in `size` bytes; a byte string is the text `bytes` followed by hex
byte pairs in file order, separated by spaces (`bytes 6C 6F 67 65` is the ASCII signature `loge`); a fill is `fill 0xNN` over `size`
bytes; a GUID is its text form, stored in the [MS-DTYP] GUID byte order. No edit value starts with `0x`; an operation on the stored
value (`stored byte 4 XOR 0x01`) is text. Expressions of named fields of the base are allowed only for a value that the built base
alone can give (an allocated block's offset), stated in `how`. Structures with no checksum (BAT, metadata items, parent locator,
sector bitmap, file identifier) take `checksum: none` and say so in `how`.

## 6. Objects and granularity

Record-format section 11.

- Objects: file identifier and headers (File Type Identifier, headers), region table, log, BAT, metadata (table and items), parent
  locator and chain, sector bitmap. The member structs of each are the `members` rows of `variation.tsv`.
- Granularity (delegated by the user to the orchestrator at pre-flight, limited to what one case is; the user may change it): a case
  is one class of one dimension of one object in `variation.tsv`: the same structure read the same way. Two stubs that differ only by
  a value inside one class are one case (the other value goes into `variants` when every value must appear in some image, else into
  `build.how` or `notes`). Each side of each documented boundary (a stated minimum or maximum, a threshold where the representation
  or the reader's branch changes, for example 126 or 127 descriptors) is its own class and case, also when a broader record only
  mentions it in prose. A case that combines two classes exists only where one changes the other's limit or reading. An invariant is
  one rule: one spec sentence or documented constraint about stored bytes, however many fields or bad values can break it; further
  bad values of the same rule go into `notes` or further `break` elements. Reserved fields: one record per structure's reserved
  group. The same bytes met under different reader choices (a read-only open of a dirty log) are one case: the choices go in
  `reader_parameters` and `notes`.
- Independent fields are a sum, not a product: two fields the reader reads independently (logical and physical sector size) get
  classes per field; their combinations are `variants` of one case unless the specification or a reader names a combination that
  changes a limit or a branch (4096 logical sectors change the chunk ratio: a class).
- One ID in several dimensions is allowed when the record is a class of each; within one dimension a record or rule is listed once.

## 7. Format-specific rulings

- **Reading the specification.** [MS-VHDX] states some rules in lower case ("must", "cannot", "is invalid") and in footnotes;
  `spec-rules.tsv` lists only the capitalised keywords. A lower-case or footnote statement about stored bytes is read as a rule the
  same way. Where two passages contradict each other (2.6.2.6.3 on `parent_linkage2` against its footnote), keep the record with
  `confidence: hypothesis` and note both readings (user, 2026-12-08).
- **Order of evidence for a reader's behaviour** (user, 2026-12-08, worded after Fable's review): a documented observation of the
  reference reader, then the specification's reader rule, then the specification's general wording. An open secondary reader's own
  behaviour (qemu-img) does not overrule the specification; it is a pointer. VHDX-INV-BAT-062 (a non-zero FileOffsetMB with no
  stored block) stays an invariant because a documented observation (qemu writes 0 and records that Hyper-V fails to read such a
  disk, qemu:block/vhdx.c:1323) outranks the general wording; Phase 2 observes it on Windows, and if Windows accepts it, it becomes a
  case.
- **A closed reader's reader rule** (user, 2026-12-11): a MUST or SHALL of [MS-VHDX] about what a reader does with the image fills
  `expected` with `confidence: sourced`; here `sourced` means documented, not observed. A MUST on what a writer stores is not a
  reader outcome and fills nothing. A SHOULD, a MAY or silence is `unobserved`, the rule quoted in `notes`.
- **Reserved field groups** (user, 2026-12-08): [MS-VHDX] v1.00 says Reserved fields are set to 0, not validated and preserved, so
  every Reserved group is tolerated and is a case (the reader accepts non-zero bytes), even where 8.0 says only "MUST be set to 0":
  the BAT entry, metadata table header and entry, File Parameters, parent locator and log reserved groups. A read rule in any
  revision from the cut-off on counts unless a later revision says to reject. A form that can only fail below VHDX (an offset past
  the end of the file) is an invariant.
- **Placement for the checker and the reader** (user, 2026-12-11, tied to the verdict words after Fable's review): a form no writer
  produces and the text forbids is placed by what the reference reader or checker does. For the checker "refuses or repairs" is a
  verdict other than clean, so `report-only` and `abort` count; for the reader it is any word other than `reads-as-valid` and
  `warn-continue` (record-format section 8). The rule goes in `notes`.
- **Undocumented variants** (SI-085): a form no source documents (no writer produces it, the specification neither permits nor
  forbids it) is an invariant with basis `none: treated as corruption`; a missing MUST sentence is not a reason to drop it.
- **Truncation.** A file cut short is an invariant; its `break` is a file-length edit that states the new length exactly.
- **Kind and ID.** A record whose kind changes between case and invariant is renumbered into the other series while it is a stub;
  afterwards it is retired with `moved_to`.
- **Bases.** Every base form needs an exact build route; a writer capture may be a second route, not the only one.
