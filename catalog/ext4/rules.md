
# Rules for `ext4` records

**Version:** 4, frozen 2026-12-11. **Changes:**
- 4, 2026-12-11 (user, after the step 4b pilots): a build route may carry its own `requires` / `excludes`; a form the text
  forbids, with no writer, is placed by what the reader does; a closed reference reader's MUST or SHALL fills `expected`.
  Migration: the routes whose preconditions contradict the case's `requires` get their own; re-place forbidden forms by the table.
- 3, 2026-12-08: debugfs is never a writer (user, after the Fable review: debugfs-made corruption sat beside invariants for the
  same state). Migration: re-place every case whose only writer is debugfs by the conventions table.
- 2, 2026-12-08: placement when programs disagree (user answers to the six open questions; conventions section 3, "How to read
  the table when the programs disagree"). Migration: re-place every record the new reading moves; reserved field groups split into
  case or invariant per group.

Version 1 was fixed by the pilot (directory and journal areas: enumeration pass 2, union, elaboration, variation tables for the
directory, file-name, journal, fast-commit and orphan objects, one review, settle and re-review each). The pilot raised no new scope
question; it fixed the granularity rule of section 10. Pilot records were written under the draft and settled under version 1.

A rule marked (user, date) is a user decision and is not reopened by a worker, reviewer or settler.

## 0. Run facts

- Sources: `linux` `v7.3` and `e2fsprogs` `v1.47.4` under `${CORPUS_SRC:-$HOME/.cache/corpus-src}/<name>/<tag>` (older tags of
  the same trees for past forms, `@tag` in the pointer). Authority: `linux`, class `reference-implementation`.
- Cut-off: linux v2.6.28 (first ext4 release) and e2fsprogs v1.41.0 (user, 2026-12-05). The ext3 driver (until v4.3) is a
  predecessor reference writer: its forms are in, from the eras it shares with ext4.
- Writers and roles: `writers` in `catalog/ext4/sources.json`.
- Areas (the `area` field) and the features they own:
  superblock (SB, GEOM, BG, MMP, STATE, RESIZE, BIGALLOC, SPECIAL); inode (INODE, TIME, OWNER, HURD, FILESIZE, SPECIALFILE);
  mapping (EXTENTS, BLOCKMAP, SPARSE, INLINE); directory (DIR, HTREE, NAME, CASEFOLD, LINK, SYMLINK); xattr (XATTR, ACL);
  journal (JOURNAL, FC, ORPHAN); alloc (ALLOC); csum (CSUM); crypt (CRYPT); verity (VERITY); quota (QUOTA); convert (CONVERT).
- Cross-area owners: a checksum field belongs to the area of its structure (csum owns only the checksum seeds, algorithm choice and
  the metadata_csum/gdt_csum feature forms); inline data in a directory belongs to directory, in a file to mapping; an encrypted or
  casefolded name to directory (NAME, CASEFOLD), the encryption context xattr to crypt; the journal inode and its placement to
  journal; the orphan list in the superblock and inodes to journal (ORPHAN); a migrated or converted volume's resulting forms to
  the area of the structure, the past form to the same area, the operation to `writer-recipes.jsonl`.

## 1. Scope

The default scope is conventions section 7, and the goal and its limit are at the top of the conventions.

Format-specific exceptions (from the pilot, each answered by the user):

- Cut-off linux v2.6.28 / e2fsprogs v1.41.0 (user, 2026-12-05).
- Container formats (e2image files, qcow2 images from e2image -Q, Android sparse images from e2fsdroid or img2simg) are out:
  default scope item 3 (user, 2026-12-08: "answered by the default scope"). Their raw payload (an ext4 image) is in.
- Reserved and unused fields (s_reserved, i_osd2 padding, l_i_reserved, bg_reserved, ...): one record per field group, not
  per field: default scope item 6 (user, 2026-12-08). Version 2: the record is a case where the driver and e2fsck both ignore
  non-zero bytes, an invariant where either refuses or repairs them (user, 2026-12-08, EXT4-HTREE-969).
- The Hurd's defined osd2 fields (h_i_mode_high and the like) are fields, not reserved bytes: cases (user, 2026-12-08,
  EXT4-HURD-006).

## 2. What a record is for

- A record is a scenario a reader can meet, with enough structure for Phase 2 to build it. When in doubt, record it with
  `confidence: hypothesis` and say in `notes` what it is inferred from.
- Cases come from on-disk meaning (conventions section 3, "Where cases come from"). A volume-wide setting whose every value a reader
  must handle is one case with `variants`.
- A case names an on-disk form. An operation (resize, compact, convert) or an observation of a program goes to
  `writer-recipes.jsonl`, and the forms it leaves on disk are cases.
- Prose belongs in `notes`: rationale, history, introducing release, what a reader gets wrong.

## 3. Writers and placement

- Writers are the entries of `writers` in `sources.json`, spelled as there, with their roles (conventions section 3, "Writers"). A component a page
  merely mentions (a library, a parser) is not a writer.
- Version 3 (user, 2026-12-08): debugfs is never a writer, whichever command is used (write, mkdir, link, journal_write, set_*);
  it is a build method, like a field edit. A form only debugfs makes counts as "no writer produces it" and is placed by the
  conventions table: an invariant if e2fsck refuses or repairs it, a reader-only case if the driver and e2fsck both tolerate it.
  A binary editor (a byte write at an offset) is never a writer, only a build method.
- Placement follows conventions section 3, "Where a form goes". Never retire a form for lack of a writer; retire only when no reader
  could meet it, and name what absorbed it in `moved_to`.
- A form the text forbids, with no writer: see the version 4 line below (placed by what the reader does).
- Version 2 (user, 2026-12-08), conventions section 3 "How to read the table when the programs disagree":
  - an e2fsck abort or refusal on a form no writer produces makes it an invariant, even when the driver mounts it
    (EXT4-INV-SUPERBLOCK-010, EXT4-INV-LAYOUT-5000);
  - a form that can only fail below ext4 (a journal target past the end of the device) is an invariant by transitivity
    (EXT4-JOURNAL-6155);
  - a form the driver and e2fsck both tolerate is a case, and the reader must tolerate it (EXT4-HTREE-969, EXT4-HURD-006);
  - the getxattr 64 KiB call limit is not a driver refusal: an EA-inode value up to EXT4_XATTR_SIZE_MAX is a case and the reader
    returns it whole (EXT4-XATTR-3850).

- Version 4 (user, 2026-12-11): a form the text forbids (a MUST or MUST NOT), with no writer, is placed by what the reference
  reader or checker does: an invariant if either refuses or repairs it, a `reader-only` case if it reads as valid; the rule goes in
  `notes`.

## 4. The build recipe

- Version 4 (user, 2026-12-11): a build route that reaches the form another way than the default (a feature set later by a tune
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
- Option keys come from the lists in `.corpus-work/ext4/lists/recipe/`. Never free text in `requires` or `excludes`. A record's option maps to a
  list key as `{"option": "mkfs.ext4:-O", "value": "bigalloc"}` -> `mkfs.ext4|-O|bigalloc` (`^name` -> the row for `name`; a
  getopt letter without a named value, such as `-I`, -> `mkfs.ext4|-I|` with the value in the record); other tools the same
  (`tune2fs|-O|^has_journal`, `e2fsck|-E|<value>`, `debugfs|command|<name>`); mke2fs.conf keys `mke2fs.conf|<key>|`; environment
  `<tool>|env|<NAME>`; mount options `{"mount": "data=journal"}` -> `mount|data|journal`, or `mount|<name>|<kind>` by prefix.
- A form that needs a feature another tool sets first names that tool in `build.how`.

## 5. Expected result

- `expected.reader` and `expected.checker` use the fixed vocabulary of conventions section 3. Write what the sources say the
  reference reader and checker do, or `unobserved` when they do not say. Phase 2 observes and corrects it.
- `logical_effect` says what a correct reader should expose, in prose. Timestamps are stated raw, as stored.
- When the result depends on a mount option, a volume setting or a reader's choice, say which in prose, or put the choice in
  `reader_parameters`.

- Version 4 (user, 2026-12-11): for a closed reference reader, a reader rule of the specification (MUST or SHALL) fills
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
  and SHALL sentences of `.corpus-work/<fs>/lists/invariant/spec-rules.tsv`. SHOULD and MAY sentences are leads: one may define a permitted variant, which is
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

`catalog/ext4/variation.tsv` is the completeness table (corpus-discover step 5), with columns `object dimension class kind basis
ids`.

**ext4 objects** (each struct of `.corpus-work/ext4/lists/on-disk/` goes to exactly one; the variation unit of the object lists its members):
superblock (superblock, group descriptors, backup copies, feature words), mmp, allocation (block and inode bitmaps, flex groups,
bigalloc clusters), inode (the inode record, its size and extra fields, flags, timestamps, ownership, special files), file mapping
(extent tree, block map, inline data of files, holes and unwritten extents), directory (linear, htree, inline directories, dirent
tail), file name (name bytes, encoding, casefold, encrypted names), xattr set (in-inode and block xattrs, EA inodes, ACL values),
encryption (policy contexts, encrypted contents), verity (descriptor and Merkle tree), journal (jbd2 superblock, descriptor, commit,
revoke blocks, block tags), fast commit (fast-commit area and tags), orphan (orphan list and orphan file), quota (quota inodes and
quota file format).

**Objects.** One section per object a reader resolves, not per struct. ext4: superblock and group descriptors, inode, file mapping,
directory, file name, xattr set, journal, quota, ... VHDX: file identifier and headers, region table, log, BAT, metadata, parent
locator and chain, sector bitmap. An object's first rows name its member structs (dimension `members`, the structs comma-separated
in `class`, kind `n/a`). Every struct of `.corpus-work/ext4/lists/on-disk/` belongs to exactly one object; the lint checks it.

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

**Granularity (ext4, fixed by the pilot).** A case is one class of one dimension of one object.
- Two forms are one class when the reference reader parses them with the same code path and the same field layout. They are
  different classes when the layout, the size, which fields are valid, the algorithm, or a reader branch differs, or when a field
  width or a stated limit is reached there.
- Values inside a class share one representative case; the other values go into that case's `variants` (or `notes`), not into
  cases of their own. Example: the dirent file-type byte is one class (one case, the type values as variants), not one case per
  inode type. Example: writer default sizes (orphan file, journal) are one class with variants; only the stated minimum and maximum
  are classes.
- A volume-wide or per-structure setting that selects a table or an algorithm without changing the layout (hash version and
  signedness, checksum type, filename cipher mode) is one case with `variants` listing every value. A setting that changes the
  layout (journal block-tag size 8/12/16 and the csum v2/v3 tag forms, dirent with or without file type, the hash stored after
  an encrypted casefolded name) is a class per layout.
- An edge (minimum, maximum, one byte short of room) is a class of its own only where a representation changes or a limit is hit;
  the far side of a maximum is an `out-of-limit` invariant. Block-size geometry gives classes only at such an edge.
- A past form is a class apart from its current form; a past-form class names the superseded case, and the current class names a
  live case.
- A crash or interrupted state left on disk is a `damage-interrupted` class when a writer can leave it (power loss, a crash, an
  interrupted tool). A form no writer produces goes by the reference reader (conventions section 3, "Where a form goes"): an
  invariant when it refuses, repairs or ignores-and-reports it; a `reader-only` case when it reads it as valid.
- A reader difference between the kernel and e2fsck on the same bytes is not a class: it is noted in the case and in `expected`.
- A class row has one `kind`: a case and an invariant for the same class are two rows. An ID may appear in rows of several objects
  when the form sits on both; each struct is a member of exactly one object. Name bytes, their encoding, casefolding and encrypted
  names belong to the file-name object; dirent and dx structures, `.`/`..`, link counts and hash-tree shape to directory; the
  journal inode's mapping to file mapping (journal rows point there).
- A case and an invariant may not describe the same on-disk state as valid and invalid: when a writer produces the state, the
  invariant is wrong and is retired or narrowed.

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
