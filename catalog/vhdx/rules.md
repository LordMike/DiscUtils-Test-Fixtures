
# Rules for `vhdx` records

**Version:** 3, frozen 2026-12-11 (version 1 after the pilot: log; metadata with the BAT). **Changes:**
- 3, 2026-12-11 (user, after the step 4b pilots): a build route may carry its own `requires` / `excludes`; a form the text
  forbids, with no writer, is placed by what the reader does; a closed reference reader's MUST or SHALL fills `expected`.
  Migration: the routes whose preconditions contradict the case's `requires` get their own; re-place forbidden forms by the table.
- 2, 2026-12-08: Addendum 1 folded in as part of the frozen rules; placement when programs disagree (user answers to the ext4
  open questions, conventions section 3, "How to read the table when the programs disagree"). Migration: re-place every record the
  new reading moves; reserved field groups split into case or invariant per group by the spec's read rule.
- 2, round F (2026-12-08): edit-value notation of section 4 made unambiguous (JSON integers, `bytes ..` in file order, `fill 0xNN`);
  every live record converted. No placement rule changed.

A rule marked (user, date) is a user decision and is not reopened by a worker, reviewer or settler.

## 0. Run facts

- Sources: `catalog/vhdx/sources.json`, under `${CORPUS_SRC:-$HOME/.cache/corpus-src}/<name>/<version>`. Authority: `ms-vhdx`
  ([MS-VHDX]), class `specification`, read at revision `8.0` (the last revision entry, `errata-2023-04-28`, is errata only; older
  revisions are cited with `@<revision>`). The official driver is closed: what the documents do not say about the reader is
  `unobserved`.
- Cut-off: [MS-VHDX] v1.00 (2012-08-25), Windows 8 / Windows Server 2012, the first release that writes VHDX (attempt-1
  `checkpoints.json`). Only coarse era matters in records: `build.era` is `latest` unless the latest writer no longer writes the form.
- Writers and roles: `catalog/vhdx/writers.tsv`. The reference writer and reference reader are `Windows virtual disk stack` (its
  front ends - New-VHD, Set-VHD, Resize-VHD, Optimize-VHD, Convert-VHD, Merge-VHD, diskpart, the virtdisk API, the WMI image
  management service - are options of it, not writers).
- Areas, each owning the objects of section 10: `header` (file identifier, headers, overall layout, file length), `region`
  (region table), `log`, `bat` (BAT, payload block states, disk type fixed/dynamic), `sbm` (sector bitmap), `metadata` (metadata
  table and items, user metadata), `chain` (differencing disks, parent locator, chain resolution). A topic touching two areas is
  owned by the area of the structure whose bytes carry the form.
- Features per area (IDs `<FEATURE>-<NNN>`): header: VHDX-IDENT, VHDX-HEADER, VHDX-LAYOUT; region: VHDX-REGION; log: VHDX-LOG;
  bat: VHDX-BAT (entries, disk type), VHDX-BLOCK (payload block states); sbm: VHDX-SBM; metadata: VHDX-META (table),
  VHDX-PARAM (file parameters, sector sizes), VHDX-SIZE (virtual disk size), VHDX-USERMETA (user items); chain: VHDX-DIFF
  (differencing disk, chain resolution), VHDX-PLOC (parent locator). Invariants: `VHDX-INV-<AREA>-<NNN>` with AREA one of
  LAYOUT (header and region), LOG, BAT (bat and sbm), META, DIFF (chain).
- Recipes: `writer-recipes.jsonl` (`VHDX-R-<NNN>`) holds operations (resize, compact, convert, merge, mirror, set-parent) and
  writer behaviour not visible on disk; the forms they leave are cases.

## 1. Scope

The default scope is conventions section 7, and the goal and its limit are at the top of the conventions.

Format-specific exceptions (from the pilot, each answered by the user):

- None. The pilot (log; metadata and BAT) raised no scope question beyond the default scope: qemu-img is a common writer by
  role (settled for every format); VirtualBox (read-only VHDX backend) is not a writer. Disk2vhd (Sysinternals) is a writer of VHDX
  (user, 2026-12-08, after the Fable review): it writes two byte-identical headers with equal SequenceNumber
  (qemu:block/vhdx.c:494-497), a case the reader accepts; equal SequenceNumber with different headers stays an invariant; VHD Set files and
  anything inside the payload are other formats.

## 2. What a record is for

- A record is a scenario a reader can meet, with enough structure for Phase 2 to build it. When in doubt, record it with
  `confidence: hypothesis` and say in `notes` what it is inferred from.
- Cases come from on-disk meaning (conventions section 3, "Where cases come from"). A volume-wide setting whose every value a reader
  must handle is one case with `variants`.
- A case names an on-disk form. An operation (resize, compact, convert) or an observation of a program goes to
  `writer-recipes.jsonl`, and the forms it leaves on disk are cases.
- Prose belongs in `notes`: rationale, history, introducing release, what a reader gets wrong.
- **Granularity (orchestrator, delegated by the user, fixed at pre-flight).** A case is one class of one dimension of one object
  in `variation.tsv` (section 10): the same structure read the same way. Two stubs that differ only by a value inside one class
  are one case (the other value goes into `variants` when every value must appear in some image, else into `build.how` or
  `notes`). Each side of each documented boundary (a stated minimum or maximum, a threshold where the representation or the
  reader's branch changes, e.g. 126/127 descriptors) is its own class and case. A case that combines two classes exists only
  where one changes the other's limit or reading (section 10). An invariant is one rule: one spec sentence or documented
  constraint about stored bytes, however many fields or bad values can break it; further bad values of the same rule go into its
  `notes`, not new invariants. Reserved fields: one invariant per structure's reserved group. The same bytes met under
  different reader choices (a read-only open of a dirty log) are one case: the choices go in `reader_parameters` and `notes`, not a
  second case. A boundary side that a broader record only mentions in prose still gets its own case (a stated minimum, maximum,
  count of 1, the largest table), so the variation table can name it.
- **Independent fields are a sum, not a product** (from the pilot). Two fields the reader reads independently (logical and
  physical sector size) get classes per field; their combinations are `variants` of one case unless the spec or a reader names a
  combination that changes a limit or a branch (4096 logical sectors change the chunk ratio: a class).
- **One ID in several dimensions is allowed** when the record is a class of each; within one dimension a record or rule is listed
  once, in the class that describes it. A break that needs several writes
  (e.g. adding a table entry) is still one invariant with several edits.
- **Reading the spec.** [MS-VHDX] states some rules in lower case ("must", "cannot", "is invalid") and in footnotes;
  `spec-rules.tsv` lists only the capitalised keywords. A lower-case or footnote statement about stored bytes is read as a rule
  the same way. Where two passages of the spec contradict each other, record both readings in `notes`; Phase 2 observes.

## 3. Writers and placement

- Writers are the rows of `writers.tsv`, spelled as there, with their roles (conventions section 3, "Writers"). A component a page
  merely mentions (a library, a parser) is not a writer.
- A debugging tool's commands that build structures are writers; its commands that set named fields or bytes are field edits. A
  binary editor (a byte write at an offset) is never a writer, only a build method.
- Placement follows conventions section 3, "Where a form goes". Never retire a form for lack of a writer; retire only when no reader
  could meet it, and name what absorbed it in `moved_to`.
- A form the text forbids, with no writer: see the version 3 line below (placed by what the reader does).
- Version 2 (user, 2026-12-08), conventions section 3 "How to read the table when the programs disagree". The official driver is
  closed, so [MS-VHDX] stands in for reader and checker: a field the spec says a reader ignores is tolerated, and a form with
  non-zero or unknown values there is a case (the reader accepts it); a "must be" with no read rule and no writer producing anything
  else is an invariant. qemu-img as a reader does not overrule the spec. Reserved groups: one record per structure's group, case or
  invariant by that test. A form that can only fail below VHDX (an offset past the end of the file) is an invariant.
- A read rule in any revision from the cut-off on counts, unless a later revision says to reject: [MS-VHDX] v1.00 says Reserved
  fields are set to 0, not validated and preserved, so every Reserved group is tolerated and is a case (the reader accepts
  non-zero bytes), even where 8.0 says only "MUST be set to 0" (user, 2026-12-08: the BAT entry, metadata table header and entry,
  File Parameters, parent locator and log reserved groups).
- Evidence of what the reference reader does outranks the spec's general wording, as on ext4 ("follow the kernel"): FileOffsetMB
  non-zero in a BAT entry with no stored block (VHDX-INV-BAT-062) stays an invariant, because qemu writes 0 and records that
  Hyper-V fails to read such a disk (qemu:block/vhdx.c:1323). Marked for Phase 2 to observe on Windows; if Windows accepts it, it
  becomes a case (user, 2026-12-08: "Let's do what we usually do").

- Version 3 (user, 2026-12-11): a form the text forbids (a MUST or MUST NOT), with no writer, is placed by what the reference
  reader or checker does: an invariant if either refuses or repairs it, a `reader-only` case if it reads as valid; the rule goes in
  `notes`.

## 4. The build recipe

- Version 3 (user, 2026-12-11): a build route that reaches the form another way than the default (a feature set later by a tune
  tool, so off at creation) carries its own `requires` / `excludes`, which replace the case's for that route. The case's lists
  describe the default route, which Phase 2 packs by.

- `build.by: writer`: the writer and its options as Phase 2 will run them, and `era` (`latest`, or `older:<writer> <release or era>`
  when the latest no longer writes the form). The era is coarse: enough to choose a build environment.
- `build.by: field-edit`: the base form (a case ID, or a fresh image with named options), and each edit as structure, field, offset,
  size and value, with a pointer to the layout table or struct that gives the offset. These must be exact. When the structure has a
  checksum, `checksum` says `recompute` or `leave-stale`. A multi-byte value a byte-fill tool cannot write in one call needs one edit
  per byte, or a named-field edit.
- `requires` lists only options without which the form cannot arise; such an option stays even when it is the tool's default (the
  builder passes it explicitly). (user, ext4 run) A probe value or a size that only makes the form fit a small image goes in
  `build.how`, labelled as a choice.
- Option keys come from the lists in `anchors/recipe/`. Never free text in `requires` or `excludes`.
- **Edit values** (from the pilot; notation fixed in round F after the review found `0x` values read both ways): an integer is a
  JSON number, written little-endian in `size` bytes (the spec's byte order); a byte string is the text `bytes` followed by hex
  byte pairs in file order, separated by spaces (`bytes 6C 6F 67 65` is the ASCII signature `loge`); a fill is `fill 0xNN` over
  `size` bytes; a GUID is its text form, stored in the [MS-DTYP] GUID byte order. No edit value starts with `0x`; an operation on
  the stored value (`stored byte 4 XOR 0x01`) is text. Write the literal for the named base (compute it from the base's stated layout); a value that only the
  built base can give (an allocated block's offset) may be an expression of named fields of the base, stated in `how`. Structures
  with no checksum (BAT, metadata items, parent locator, sector bitmap, file identifier) leave `checksum` out and say so in `how`.
- A form that needs a feature another tool sets first names that tool in `build.how`.

## 5. Expected result

- `expected.reader` and `expected.checker` use the fixed vocabulary of conventions section 3. Write what the sources say the
  reference reader and checker do, or `unobserved` when they do not say. Phase 2 observes and corrects it.
- `logical_effect` says what a correct reader should expose, in prose. Timestamps are stated raw, as stored.
- When the result depends on a mount option, a volume setting or a reader's choice, say which in prose, or put the choice in
  `reader_parameters`.

- Version 3 (user, 2026-12-11): for a closed reference reader, a reader rule of the specification (MUST or SHALL) fills
  `expected` with `confidence: sourced`; a SHOULD, a MAY or silence is `unobserved`, the rule quoted in `notes`.

## 6. Pointers and confidence

- A pointer follows the grammar of conventions section 3 (`[source:]path:line[-line][@tag] symbol`, `<source> <section-number>`, a
  commit, an anchor key). It must exist; it is a lead, not a proof. Point at the place a builder or reviewer should look first.
- `confidence`: `sourced` when a pointed-to source states the scenario; `hypothesis` when you inferred it (from the structure, from
  what a reader must decide, from analogy, from memory). Never `sourced` from memory. Under a `reverse-engineered` authority,
  `sourced` needs two independent descriptions.
- No hedging in `scenario`: name the form. Uncertainty goes in `confidence` and `notes`.

## 7. Invariants

- One record per rule, not per check site, problem code or test. A rule two areas both state is one record under the area that owns
  the structure.
- `rule` is one sentence a test can break: the structure, the field, the condition. For a specification, rules come from the MUST
  and SHALL sentences of `invariants/spec-rules.tsv`. SHOULD and MAY sentences are leads: one may define a permitted variant, which is
  a class in `variation.tsv` (section 10), not an invariant.
- Not invariants: a rule about a program's behaviour rather than stored bytes, an evaluation order, a state the text permits.
- `break` is one field edit on a named base form, exact as in section 4. List in `also_breaks` the other invariants the edit breaks
  (a stale checksum is the usual one). State what the image must already hold for the edit to make sense (free space, a count
  limit).
- `expected` as in section 5. A checker entry is optional when the format has no checker.

## 8. Reviewers

Review a batch for two things:

1. **Missing scenarios.** For each object in the batch, with its rows of `variation.tsv`: could a real image fall outside every
   class listed here? Go through the dimensions of section 10, and check each boundary has a class on both sides. Each yes is a
   missing case: one line, with the object, the dimension, the class and a pointer or the reasoning. Only classes some source defines
   or a known writer produces count (the limit at the top of the conventions).
2. **Buildable.** Per record: `buildable`; `not-buildable` with what Phase 2 would lack (an offset, an option key, a base form, a
   file); or `not-a-scenario` (an operation, a duplicate, outside scope), with why.

Do not judge whether a pointed-to line states the claim word for word; that is Phase 2's job. One JSON line per answer: `id` (or
`new`), `answer`, `detail`. Do not start agents; do not read worker logs; run no format program. Reply once with the counts, write
your `DONE` file, and stop. In the one re-review, also write `disputes.tsv` (`ID<TAB>question`, one line per disagreement still
standing); it goes to the user (conventions section 0, "Disputes").

## 9. Settlers

- Turn each missing scenario into a stub and add its `variation.tsv` row (or say why it is already covered, by ID). Complete each
  `not-buildable` record. Retire or move each `not-a-scenario` record, or overrule the reviewer and say why.
- Change only the records on your fix list; list other records that need the same fix by ID.
- A question this file does not answer goes to the user, not into a ruling.

## 10. The variation table

`catalog/<fs>/variation.tsv` is the completeness table (corpus-discover step 5), with columns `object dimension class kind basis
ids`.

**Objects.** One section per object a reader resolves, not per struct. ext4: superblock and group descriptors, inode, file mapping,
directory, file name, xattr set, journal, quota, ... VHDX: file identifier and headers, region table, log, BAT, metadata, parent
locator and chain, sector bitmap. An object's first rows name its member structs (dimension `members`, the structs comma-separated
in `class`, kind `n/a`). Every struct of `anchors/on-disk/` belongs to exactly one object; the lint checks it.

**Dimensions.** Every object has rows for each of these slugs: its classes, or one `n/a` row whose basis gives the reason ("not
considered" is not a reason).

| Slug | What varies |
|---|---|
| `length-count` | 0, 1, typical, the stated maximum; where a value spills into another block or representation |
| `encoding-case` | character set, invalid bytes, case and normalisation, code pages (with `lookup` vectors where matching is the point) |
| `representation` | the same data stored another way: linear, hashed or inline; resident or non-resident; device geometry that moves it |
| `nesting-depth` | tree depth 1, 2 and the maximum; chains of parents (a missing or partial middle, a cycle) |
| `ordering` | sorted and unsorted entries, out-of-order log records, a ring that wraps |
| `holes-sparse` | holes at the start, middle and end, all hole, unwritten regions |
| `version-feature` | each layout-changing feature or format version on and off; each pair that shares a field or space |
| `redundancy` | copies that agree, disagree, or one bad copy |
| `damage-interrupted` | damaged fields, failed checksums, interrupted operations, a dirty log |

**Classes.**

- A boundary is where the representation changes, a field width or stated limit is reached, or the reference reader branches. Both
  sides of each boundary get a class; the far side of a maximum is an invariant of kind `out-of-limit`.
- Each dimension with classes has exactly one class starting `typical:`.
- Classes are per dimension (a sum), not a product. A combination gets its own class only where one dimension's representation
  changes another dimension's limit (the maximum entries of an inline, a linear and a hashed directory differ).
- `kind`: `case`, `invariant`, `out-of-limit` or `n/a`. `basis`: the pointer or writer that defines the class, or `none: treated as
  corruption` for a variant no source documents (the limit at the top of the conventions). `ids`: comma-separated; a class with no
  ID yet gets a new stub.

**Worked example: the ext4 directory** (example: check against sources before copying any row; IDs are illustrative).

| object | dimension | class | kind | basis | ids |
|---|---|---|---|---|---|
| directory | members | ext4_dir_entry_2, ext4_dir_entry | n/a | struct anchors | |
| directory | members | dx_root, dx_node, dx_entry, dx_countlimit, dx_tail, ext4_dir_entry_tail | n/a | struct anchors | |
| directory | length-count | empty: `.` and `..` only | case | ext4 driver | EXT4-DIR-001 |
| directory | length-count | typical: entries fit one block | case | ext4 driver | EXT4-DIR-002 |
| directory | length-count | linear, more than one block | case | mke2fs -O ^dir_index | EXT4-DIR-003 |
| directory | length-count | inline, entries fit i_block (60 bytes) | case | fs/ext4/inline.c ext4_try_add_inline_entry | EXT4-DIR-010 |
| directory | length-count | inline, entries spill into the system.data xattr | case | fs/ext4/inline.c | EXT4-DIR-011 |
| directory | length-count | more than 65000 subdirectories (i_links_count 1) | case | fs/ext4/namei.c ext4_inc_count | EXT4-DIR-030 |
| directory | encoding-case | typical: case-sensitive | case | ext4 driver | EXT4-DIR-002 |
| directory | encoding-case | casefolded (EXT4_CASEFOLD_FL): hash and match on folded names | case | fs/ext4/namei.c ext4_match | EXT4-DIR-040 |
| directory | representation | typical: linear blocks | case | ext4 driver | EXT4-DIR-002 |
| directory | representation | hashed: EXT4_INDEX_FL with dx_root | case | ext4 driver | EXT4-DIR-020 |
| directory | representation | inline (inline_data) | case | ext4 driver | EXT4-DIR-010 |
| directory | nesting-depth | typical: no index level | case | ext4 driver | EXT4-DIR-002 |
| directory | nesting-depth | htree, one index level | case | fs/ext4/namei.c dx_probe | EXT4-DIR-020 |
| directory | nesting-depth | htree, two levels (the maximum without largedir) | case | fs/ext4/namei.c dx_probe | EXT4-DIR-021 |
| directory | nesting-depth | htree, three levels (largedir) | case | mke2fs -O largedir | EXT4-DIR-022 |
| directory | nesting-depth | indirect_levels past the maximum for the feature set | out-of-limit | fs/ext4/namei.c dx_probe | EXT4-INV-DIR-011 |
| directory | ordering | typical: creation order, deleted entries absorbed into rec_len | case | ext4 driver | EXT4-DIR-004 |
| directory | ordering | hash collision continued in the next leaf block | case | fs/ext4/namei.c ext4_htree_next_block | EXT4-DIR-023 |
| directory | holes-sparse | typical: every block holds a live entry | case | ext4 driver | EXT4-DIR-002 |
| directory | holes-sparse | a block whose only entry is unused (inode 0, rec_len the block) | case | fs/ext4/namei.c ext4_delete_entry | EXT4-DIR-005 |
| directory | holes-sparse | a hole in the directory's block mapping | invariant | fs/ext4/dir.c ext4_readdir | EXT4-INV-DIR-012 |
| directory | version-feature | typical: filetype on (ext4_dir_entry_2) | case | mke2fs | EXT4-DIR-002 |
| directory | version-feature | filetype off (ext4_dir_entry, 16-bit name_len) | case | mke2fs -O ^filetype | EXT4-DIR-006 |
| directory | version-feature | metadata_csum: dirent tail and dx_tail | case | mke2fs -O metadata_csum | EXT4-DIR-007 |
| directory | version-feature | hash legacy, half_md4 or tea, signed or unsigned (`variants`) | case | fs/ext4/hash.c ext4fs_dirhash | EXT4-DIR-024 |
| directory | version-feature | encrypted and casefolded: hash stored after the name | case | fs/ext4/ext4.h EXT4_DIRENT_HASH | EXT4-DIR-041 |
| directory | redundancy | n/a | n/a | a directory has no second copy | |
| directory | damage-interrupted | typical: undamaged | case | ext4 driver | EXT4-DIR-002 |
| directory | damage-interrupted | rec_len past the block end | invariant | fs/ext4/dir.c __ext4_check_dir_entry | EXT4-INV-DIR-007 |
| directory | damage-interrupted | directory block checksum mismatch | invariant | fs/ext4/namei.c ext4_dirblock_csum_verify | EXT4-INV-CSUM-004 |
| directory | damage-interrupted | unknown hash version in dx_root | invariant | fs/ext4/namei.c dx_probe | EXT4-INV-DIR-013 |
| directory | damage-interrupted | inline and block entries in one directory | invariant | none: treated as corruption | EXT4-INV-DIR-014 |

## Addendum 1 (2026-12-08): rulings since the freeze

These apply from now on; they clarify sections 2 and 7 and do not change the granularity rule.
- **Undocumented variants.** A form no source documents (no writer produces it, the specification neither permits nor forbids it)
  is treated as corruption and recorded as an invariant with basis `none: treated as corruption` (SI-085). Section 7's "rules come
  from MUST and SHALL sentences" names the usual source; a missing MUST sentence is not a reason to drop such a record. Reader
  evidence (e.g. a qemu check) goes in `pointers` and notes.
- **Truncation.** A file cut short is an invariant; its `break` is a file-length edit that states the new length exactly.
- **Kind and ID.** A record whose kind changes between case and invariant is renumbered into the other ID series while it is still a
  stub; after it enters the catalog it is retired with `moved_to`.
- **Self-contradicting specification text** (e.g. ms-vhdx 2.6.2.6.3 on `parent_linkage2` against its footnote 12): keep the record,
  `confidence: hypothesis`, and note both readings.
- **Bases.** Every base form needs an exact build route (section 4); a writer capture may be a second build entry, not the only one.
