
# Rules for `ext4` records

**Version:** 5, frozen 2026-12-12. **Record format:** version 2. **Changes:**
- 5, 2026-12-12 (user: "Apply proposed and fables edits" and "Apply all of it"): the record format moved to
  `.claude/skills/_shared/record-format.md` version 2 and this file keeps only what is specific to ext4 (the general
  rulings of versions 2 to 4, the record, placement, the variation dimensions and the reviewer and settler text are there now).
  Filled in the parts the record format leaves to a format: checker verdict mapping (section 3), key mapping and edit-value
  notation (sections 4 and 5), reference kinds (section 5), `keys.tsv` and `locators.tsv`, quotacheck as a `foreign-creator`
  (section 2). Wording fixes from Fable's review of past decisions (section 7). Migration: `migrate-reader-words.py`,
  `migrate-checksum.py`, `migrate-requires.py`, `migrate-variants.py`, `migrate-structures.py` and the fix units on the 99
  `open` entries; report `.corpus-work/ext4/migration-v2-report.md`.
- 4, 2026-12-11 (user, after the step 4b pilots): a build route may carry its own `requires` / `excludes`; a form the text
  forbids, with no writer, is placed by what the reader does. These are in record-format sections 4, 6 and 8 now.
- 3, 2026-12-08: debugfs is never a writer (record-format section 9).
- 2, 2026-12-08: placement when programs disagree (record-format section 8).
- 1: fixed by the pilot (directory and journal areas); it fixed the granularity rule of section 6.

A rule marked (user, date) is a user decision and is not reopened by a worker, reviewer or settler.

## 0. Run facts

- Sources: `linux` `v7.3` and `e2fsprogs` `v1.47.4` under `${CORPUS_SRC:-$HOME/.cache/corpus-src}/<name>/<tag>` (older tags of
  the same trees for past forms, `@tag` in the pointer). Authority: `linux`, class `reference-implementation`.
- Cut-off: linux v2.6.28 (first ext4 release) and e2fsprogs v1.41.0 (user, 2026-12-05). The ext3 driver (until v4.3) is a
  predecessor reference writer: its forms are in, from the eras it shares with ext4.
- Areas (the `area` field) and the features they own:
  superblock (SB, GEOM, BG, MMP, STATE, RESIZE, BIGALLOC, SPECIAL); inode (INODE, TIME, OWNER, HURD, FILESIZE, SPECIALFILE);
  mapping (EXTENTS, BLOCKMAP, SPARSE, INLINE); directory (DIR, HTREE, NAME, CASEFOLD, LINK, SYMLINK); xattr (XATTR, ACL);
  journal (JOURNAL, FC, ORPHAN); alloc (ALLOC); csum (CSUM); crypt (CRYPT); verity (VERITY); quota (QUOTA); convert (CONVERT).
- Cross-area owners: a checksum field belongs to the area of its structure (csum owns only the checksum seeds, algorithm choice and
  the metadata_csum/gdt_csum feature forms); inline data in a directory belongs to directory, in a file to mapping; an encrypted or
  casefolded name to directory (NAME, CASEFOLD), the encryption context xattr to crypt; the journal inode and its placement to
  journal; the orphan list in the superblock and inodes to journal (ORPHAN); a migrated or converted volume's resulting forms to
  the area of the structure, the past form to the same area, the operation to `writer-recipes.jsonl`.
- Audit wave limit: whole-catalog waves as decided at the run's pre-flight (the audit's README State holds the count), plus one
  targeted wave on what each fix round touched.

## 1. Scope

The default scope is conventions section 7, and the goal and its limit are at the top of the conventions.

Format-specific exceptions (from the pilot, each answered by the user):

- Cut-off linux v2.6.28 / e2fsprogs v1.41.0 (user, 2026-12-05).
- Container formats (e2image files, qcow2 images from e2image -Q, Android sparse images from e2fsdroid or img2simg) are out:
  default scope item 3 (user, 2026-12-08: "answered by the default scope"). Their raw payload (an ext4 image) is in.
- Reserved and unused fields (s_reserved, i_osd2 padding, l_i_reserved, bg_reserved, ...): one record per field group, not
  per field: default scope item 6 (user, 2026-12-08). The record is a case where the driver and e2fsck both ignore non-zero
  bytes, an invariant where either refuses or repairs them (user, 2026-12-08, EXT4-HTREE-969).
- The Hurd's defined osd2 fields (h_i_mode_high and the like) are fields, not reserved bytes: cases (user, 2026-12-08,
  EXT4-HURD-006).

## 2. Writers

Record-format section 9. The entries are `writers` in `catalog/ext4/sources.json`.

- Reference writers: the ext4 driver and the ext3 driver (until v4.3, a predecessor), and e2fsprogs' mke2fs (the tool key
  `mkfs.ext4`), tune2fs, e2fsck, resize2fs, e2fsdroid, fuse2fs, e4defrag and e2undo.
- Common writers: none.
- Foreign creators: `quotacheck` of quota-tools (user, 2026-12-12, C2): it creates the visible `aquota.user` and `aquota.group`
  files that the kernel then maintains (QUOTA-010 to QUOTA-013, past forms of the quota files). Its cases are `reader-only` for
  their creation, built from a starting file made by quotacheck or by a field edit. The quota-tools source is not pinned in
  `sources.json` yet, so the writer's entry points at the kernel reader of the file it makes and its writes are not traced: a
  source-pinning and trace unit is open (migration report).
- Reference reader: the ext4 driver (`reader` entry).
- Debugging tools (never writers; build methods): debugfs (every command: write, mkdir, link, journal_write, set_*), zap_block
  and any binary editor (a byte write at an offset). A form only they make is "no writer produces it" and is placed by
  record-format section 8 (user, 2026-12-08).

## 3. Checker and verdict mapping

Record-format sections 7 and 10.

- Checker: e2fsck. Repair run Phase 2 observes: `e2fsck -f -y <image>` (the check run of a checker that cannot repair is not needed;
  e2fsck repairs).
- Verdicts (`e2fsck/unix.c` exit values, `FSCK_*` in `e2fsck/e2fsck.h:84-87`):

| Verdict | e2fsck result |
|---|---|
| clean | exit 0 |
| fixed | exit 1 (errors corrected), exit 2 (corrected, reboot advised) |
| problem left | exit 4 |
| aborted | exit 8 and above (8 operational error, 16 usage, 32 cancelled, 128 library) |

- Edges: e2fsck exits 1 whenever `EXT2_VALID_FS` was clear in `s_state` and the filesystem is valid after the run
  (`unix.c:2082-2083`), so two `s_state` variants of one state can take different words: a case that builds a state with the
  flag clear expects `fix-no-loss` where the same state with the flag set expects `no-change` (user, 2026-12-12; Fable's
  record-format review, change 18(c)).
- The log: jbd2. A replay by the reader (the mount of a read-write volume with a dirty journal) and by the checker (the repair
  run replays before it checks) is not a fix: a run that replays and ends with exit 0 is `no-change`, the replay named in
  `logical_effect` (record-format section 7, A1).
- The reader's open step and read (record-format section 7): the ext4 driver's mount (read-write unless the case says
  otherwise) of the image through a loop device on the standard build host, then `stat`, `readdir`, file reads and `getxattr` of
  the subject; the kernel log is read for `warn-continue`.
- Where the checker's and the reader's leniency matters: an invariant records the reader's leniency as
  `expected.reader: not-detected` (175 entries when this version was written) and as a fact in `notes`; Phase 2 observes it on
  the same image (Fable's review of past decisions, section 4).

## 4. Key mapping and build host

Record-format sections 4 and 6.

- Option keys: `<tool>:<option>` for `mkfs.ext4` (the mke2fs program, whatever its name on the host), `tune2fs`, `e2fsck`,
  `resize2fs`, `e2fsdroid`, `fuse2fs`, `e4defrag`, `e2undo`: the getopt letter or long option as passed (`mkfs.ext4:-O`,
  `tune2fs:-E`), the argument split into one entry per token (`^name` to clear). Rows of `catalog/ext4/keys.tsv`, made by
  `tools/corpus/ext4/make-keys.py` from `.corpus-work/ext4/lists/recipe/`.
- Environment keys: `<tool>:env` with the value `NAME=value` for `mkfs.ext4`, `tune2fs`, `e2fsck`, `resize2fs`, `e2undo`,
  `debugfs`, `fuse2fs` and `libext2fs` (variables the library reads, such as `E2FSPROGS_FAKE_TIME`, belong to `libext2fs`).
  Configuration keys: `<file>:<key>` for `mke2fs.conf` and `e2fsck.conf` (`mke2fs.conf:default_mntopts`, `e2fsck.conf:options/...`).
  Mount options: `{"mount": "<option>"}`; the key `mount` stands for every mount option.
- Settings that look like actions, and actions that look like settings: the e2fsck run flags (`-f`, `-y`, `-D`, `-E`) are the
  checker's repair run, an action, and are named in `how`, not `requires`, except where a case needs the flag to reach the form;
  an ioctl, a mount during a tool run, `e2label`'s new label and a debugfs command are actions (record-format section 4, C3).
- Standard build host: not decided. A person names it (OS, kernel version, e2fsprogs build, modules) in `sources.json`
  `environment`, and sets up once the account that runs the reader and checker (record-format section 12, item 6); until then
  `Host:` conditions are judged against "Linux with ext4 and loop devices, e2fsprogs v1.47.4". Direction (user, 2026-12-12; the
  practicalities are settled in Phase 2): WSL with the kernel run in user space through LKL, with custom ext4 builds as needed;
  crash and timing routes are produced by breaking in a debugger at the traced cut point or by a build patched to abort there
  (SI-102).
- Closed-writer base dumps: none (every ext4 writer is open).

## 5. Reference kinds

Record-format section 5. The closed list of references a field edit may use to locate an allocator-placed structure
(`catalog/ext4/locators.tsv` names each structure and its kind):

- `fixed`: a position the geometry gives (the primary superblock at byte 1024, group descriptor g, a block number b).
- `field-block`: the block named by a field of an inode or descriptor of the built base (`bg_inode_table` of group g, `i_file_acl`
  of inode n, `ei_leaf_lo` of the extent index of inode n, `s_mmp_block`).
- `file-offset`: the block mapping file offset `<n>` of inode `<n>` (a directory block, a journal block, a quota file block, an
  orphan file block, a fast-commit block).
- `in-inode`: bytes inside the inode record (the in-inode xattr area after `128 + i_extra_isize`, `i_block`).

Edit values: integers in decimal or `0x` hexadecimal, stored little-endian as the field is on disk (the Hurd's fields included);
byte strings as `0x` followed by the bytes in disk order; fills as "`<n>` bytes of `0x<nn>`". A value may be an expression of
named fields of the base (`block size + 4`, `low 32 bits of <block number>`, `s_blocks_count / 2`) with integer arithmetic only;
Phase 2 resolves it on the built base and records the number in `trigger` (confirmed, user, 2026-12-12).

## 6. Objects and granularity

Record-format section 11.

**ext4 objects** (each struct of `.corpus-work/ext4/lists/on-disk/` goes to exactly one; the variation unit of the object lists its members):
superblock (superblock, group descriptors, backup copies, feature words), mmp, allocation (block and inode bitmaps, flex groups,
bigalloc clusters), inode (the inode record, its size and extra fields, flags, timestamps, ownership, special files), file mapping
(extent tree, block map, inline data of files, holes and unwritten extents), directory (linear, htree, inline directories, dirent
tail), file name (name bytes, encoding, casefold, encrypted names), xattr set (in-inode and block xattrs, EA inodes, ACL values),
encryption (policy contexts, encrypted contents), verity (descriptor and Merkle tree), journal (jbd2 superblock, descriptor, commit,
revoke blocks, block tags), fast commit (fast-commit area and tags), orphan (orphan list and orphan file), quota (quota inodes and
quota file format).

**Granularity (fixed by the pilot).** A case is one class of one dimension of one object.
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
- A reader difference between the kernel and e2fsck on the same bytes is not a class: it is noted in the case and in `expected`.
- A class row has one `kind`: a case and an invariant for the same class are two rows. An ID may appear in rows of several objects
  when the form sits on both; each struct is a member of exactly one object. Name bytes, their encoding, casefolding and encrypted
  names belong to the file-name object; dirent and dx structures, `.`/`..`, link counts and hash-tree shape to directory; the
  journal inode's mapping to file mapping (journal rows point there).

## 7. Format-specific rulings

- Placement examples of record-format section 8 (user, 2026-12-08): an e2fsck abort or refusal on a form no writer produces makes
  it an invariant, even when the driver mounts it (EXT4-INV-SUPERBLOCK-010, EXT4-INV-LAYOUT-5000); a form that can only fail
  below ext4 (a journal target past the end of the device) is an invariant by transitivity (EXT4-JOURNAL-6155); a form the driver
  and e2fsck both tolerate is a case, and the reader must tolerate it (EXT4-HTREE-969, EXT4-HURD-006); the getxattr 64 KiB call
  limit is not a driver refusal: an EA-inode value up to EXT4_XATTR_SIZE_MAX is a case and the reader returns it whole
  (EXT4-XATTR-3850).
- "Refuses or repairs" for e2fsck is the verdict of record-format section 8: a repair run that ends with exit 1, 2, 4 or 8 and above
  refuses or repairs the form, so e2fsck's `fix-no-loss`, `fix-discards-data`, `report-only` and `abort` all count; `no-change`
  does not. For the driver, `refuses` and every word of record-format section 7 other than `reads-as-valid` and `warn-continue`
  counts; `warn-continue` does not (Fable's review of past decisions, section 4; user, 2026-12-12).
- `requires` lists only settings without which the form cannot arise and keeps one even when it is the tool's default (user,
  ext4 run, before 2026-12-08: the exact date was not recorded); a setting that `variants` also varies is never listed there
  (record-format section 6, user, 2026-12-12).
- The one exception an invariant keeps for a writer-made case: EXT4-INV-JOURNAL-013 names mke2fs and EXT4-JOURNAL-011 (user,
  2026-12-12, C4).
