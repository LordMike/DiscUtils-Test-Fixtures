# Reader trace: Windows virtual disk stack (the specification's reader rules)
Sources: ms-vhdx@8.0 (cited as `ms-vhdx:ms-vhdx.txt:<line>`), ms-vhdx@v1.00 (`ms-vhdx:vhdx-format-spec-v1.00.txt:<line>@v1.00`), sdk-api@656e965, learn-snapshots@2026-12-06.  Kind: documented (closed reader: every claim is `documented` or `unobserved`)

How to read this file. The reference reader is closed. Its trace is the set of sentences in [MS-VHDX] 8.0 that say what a reader or
implementation MUST, SHOULD, MAY or must not do, plus the Appendix A footnotes (the "Windows behavior" notes, lines 603-614). Appendix A
line 602 says: a SHOULD / SHOULD NOT in the specification implies product behaviour as prescribed; a MAY implies the product does not
follow it [ms-vhdx:ms-vhdx.txt:602]. Every branch below is `documented` unless marked `unobserved`. The specification names no error
code for any refusal: where a branch says "fails to open", the error code, message and the surface (open, attach, Test-VHD) are
`unobserved`. Branch labels (H1, L4 ...) are used by the record lists at the end of each section.

Rule from `catalog/vhdx/rules.md` section 3 used here: a Reserved group the 8.0 text says only "MUST be set to 0" is read as tolerated,
because [MS-VHDX] v1.00 defines Reserved as "must not be interpreted or validated to be zero ... must preserve"
[ms-vhdx:vhdx-format-spec-v1.00.txt:127@v1.00] (user decision 2026-12-08). Where 8.0 says "MUST be set to 0 and ignored" (lines 203, 227)
the 8.0 text itself gives the read rule.

## Open and read-only open (entry)
- Entry: any open of a VHDX by the Windows stack (OpenVirtualDisk, Mount-VHD, Test-VHD, the Hyper-V image management service). The
  specification states the reader's duties from "the header section ... is the structure that is examined first when opening a VHDX
  file" [ms-vhdx:ms-vhdx.txt:147]. Modes: read-write and read-only (file opened read-only, or the storage media is read-only).
- Branches (order the specification implies: identifier, headers, log, regions, metadata, BAT):
  - O1 file opened -> first the File Type Identifier Signature is validated, then the headers are read; nothing else is read before the log
    is dealt with [ms-vhdx:ms-vhdx.txt:165, 195, 345]
  - O2 read-only open of a file whose log is non-empty -> the reader cannot allow reads from the virtual disk without replaying the log in
    memory (no write to the file) [ms-vhdx:ms-vhdx.txt:607]
  - O3 read-only open: FileWriteGuid MAY be left unchanged ("can skip updating this field if ... read-only") [ms-vhdx:ms-vhdx.txt:196]
  - O4 read-write open -> the headers MUST be updated (new FileWriteGuid, SequenceNumber + 1) before any other part of the file is modified,
    including log replay [ms-vhdx:ms-vhdx.txt:196, 206-207]. Writer-side; no on-disk form to read.
  - O5 OpenVirtualDisk flags: OPEN_VIRTUAL_DISK_FLAG_NO_PARENTS opens the file without opening any differencing-chain parent, "used to
    correct broken parent links"; CUSTOM_DIFF_CHAIN opens without parents and the chain is built by AddVirtualDiskParent
    [sdk-api:sdk-api-src/content/virtdisk/ne-virtdisk-open_virtual_disk_flag.md:64-67] [sdk-api:sdk-api-src/content/virtdisk/ne-virtdisk-open_virtual_disk_flag.md:91-95]
  - O6 RWDepth: stores of the chain below the first RWDepth are opened read-only; 0 "should be used for read-only operations"
    [sdk-api:sdk-api-src/content/virtdisk/ns-virtdisk-open_virtual_disk_parameters.md:103-121]
  - O7 error codes the SDK documents for OpenVirtualDisk: ERROR_UNSUPPORTED_COMPRESSION (618) host volume compressed, ERROR_FILE_ENCRYPTED
    (6002) host volume EFS encrypted, ERROR_FILE_SYSTEM_LIMITATION (665) loopback network share; ERROR_FILE_CORRUPT (1392) is documented
    only for ISO files [sdk-api:sdk-api-src/content/virtdisk/nf-virtdisk-openvirtualdisk.md:120-130]. No documented code for a corrupt VHDX: `unobserved`
  - O8 Test-VHD: "tests a virtual hard disk for any problems that would make it unusable"; it takes a path and tests the whole chain
    [learn-snapshots:powershell__module__hyper-v__test-vhd.txt:37] [learn-snapshots:powershell__module__hyper-v__test-vhd.txt:41]. Which problems, and the result codes: `unobserved`
  - O9 Mount-VHD -ReadOnly mounts read-only [learn-snapshots:powershell__module__hyper-v__mount-vhd.txt:161-162]; attach read-only flag
    [sdk-api:sdk-api-src/content/virtdisk/ne-virtdisk-attach_virtual_disk_flag.md:69]
- Not checked: nothing the specification says is skipped on open other than the Creator field (see File type identifier).
- Records: none directly; the sections below decide the records.

## File type identifier (2.2.1)
- Entry: first structure read, offset 0, 64 KB item, both open modes [ms-vhdx:ms-vhdx.txt:156, 165].
- Branches:
  - I1 Signature (bytes 0-7) is not 0x7668647866696C65 ("vhdxfile") -> the implementation MUST validate the Signature when loading; the file
    is not a VHDX and does not load (error code `unobserved`) [ms-vhdx:ms-vhdx.txt:163, 165]
  - I2 Creator field (bytes 8-519): optional, UTF-16 possibly null terminated; "MUST NOT use this field as a mechanism to influence
    implementation behavior; it exists for diagnostic purposes only" -> any content (zero, full 256 units without NUL, invalid UTF-16) does
    not change what the reader does [ms-vhdx:ms-vhdx.txt:164]
  - I3 bytes 520-65535 of the 64 KB item are "reserved" with no read rule in 8.0 -> tolerated by the v1.00 Reserved definition
    [ms-vhdx:ms-vhdx.txt:166] [ms-vhdx:vhdx-format-spec-v1.00.txt:127@v1.00]
  - I4 the reader never overwrites the first 64 KB after creation [ms-vhdx:ms-vhdx.txt:165] (writer duty, no read branch)
- Not checked: Creator content (I2), reserved space (I3).
- Records whose `expected` this section decides:
  - VHDX-INV-LAYOUT-001 -> I1 (signature wrong: fails to load; code `unobserved`)
  - VHDX-IDENT-001, VHDX-IDENT-002, VHDX-IDENT-003, VHDX-IDENT-004, VHDX-IDENT-005 -> I2 (Creator never influences behaviour; opens as valid)
  - VHDX-IDENT-006 -> I3 (reserved space tolerated; catalog says reads-as-valid: agrees, through v1.00 only)

## Header section layout and file-level layout (2.1, 2.2)
- Entry: the 1 MB header section: identifier at 0, headers at 64 KB and 128 KB, region tables at 192 KB and 256 KB; each item is 64 KB
  [ms-vhdx:ms-vhdx.txt:147, 169, 216].
- Branches:
  - Y1 header section is 1 MB, five 64 KB items -> fixed locations, no field locates them [ms-vhdx:ms-vhdx.txt:147, 169, 216]
  - Y2 after the header section, objects are non-overlapping and 1-MB aligned, in no particular order, with free space between [ms-vhdx:ms-vhdx.txt:143-144]
  - Y3 the space between a 4 KB header and its 64 KB boundary, and between the last region table entry and the table's 64 KB boundary, is
    reserved; "Implementations MAY set this to zero" (writer option; per line 602 the product does not follow a MAY) -> the reader does not
    read it [ms-vhdx:ms-vhdx.txt:204, 244]
  - Y4 a file shorter than 1 MB (does not hold the header section) -> no sentence states the outcome; below VHDX it fails to read (invariant by
    rules.md section 3) `unobserved`
  - Y5 file longer than the last structure -> no structure refers to the tail; no sentence forbids or checks it `unobserved` (the log and
    LastFileOffset rules only grow the file, 2.3.3)
- Records whose `expected` this section decides:
  - VHDX-LAYOUT-001 -> Y1; VHDX-LAYOUT-002, VHDX-LAYOUT-003, VHDX-LAYOUT-004, VHDX-LAYOUT-005 -> Y2 (no rule fixes order; every offset comes from a table or header)
  - VHDX-LAYOUT-006 -> Y3 (reserved space between items not read; catalog reads-as-valid: agrees through v1.00 Reserved)
  - VHDX-LAYOUT-008 -> Y5 `unobserved`
  - VHDX-INV-LAYOUT-025 -> Y4 `unobserved`

## Header choice (2.2.2)
- Entry: both 4 KB headers are read; the choice is made before the log is looked at [ms-vhdx:ms-vhdx.txt:168-169, 195].
- Branches:
  - H1 a header is valid iff its Signature (0x68656164 "head") and Checksum (CRC-32C over the 4 KB with the Checksum field as zero) both
    validate [ms-vhdx:ms-vhdx.txt:193-195]
  - H2 exactly one header valid -> it is current, whatever its SequenceNumber (including 0) [ms-vhdx:ms-vhdx.txt:195]
  - H3 both valid, SequenceNumbers differ -> the header whose 64-bit unsigned SequenceNumber is greater is current [ms-vhdx:ms-vhdx.txt:195]
    (the spec says "64-bit unsigned integer"; a signed or 32-bit comparison is not the rule)
  - H4 both valid, SequenceNumbers equal -> neither is "greater"; by the definition neither is current; "If there is no current header, then
    the VHDX file is corrupt" [ms-vhdx:ms-vhdx.txt:195]. The text does not carve out byte-identical headers: `unobserved` for Windows
    (the Disk2vhd form, see Disagreements)
  - H5 neither header valid -> no current header; the file is corrupt, fails to open (code `unobserved`) [ms-vhdx:ms-vhdx.txt:195]
  - H6 the implementation MUST only use data from the current header; every field (LogGuid, LogOffset, LogLength, GUIDs) comes from it and
    nothing from the noncurrent one [ms-vhdx:ms-vhdx.txt:195]
  - H7 Reserved (bytes 80-4095) "MUST be set to 0 and ignored" -> non-zero reserved bytes under a valid checksum are tolerated
    [ms-vhdx:ms-vhdx.txt:203]
  - H8 FileWriteGuid / DataWriteGuid: the reader does not validate them; writers MUST change them on first modify (read-write open) and the
    DataWriteGuid is the identity used for parent linkage [ms-vhdx:ms-vhdx.txt:196-197, 604]. Value constraints (non-zero, unique): `unobserved`
  - H9 update after open (writer): the non-current header is overwritten with SequenceNumber + 1; SHOULD be done twice so both headers
    agree [ms-vhdx:ms-vhdx.txt:210-214] (per line 602 the product does it). After that both headers carry the same content except
    SequenceNumber.
  - H10 header placement: "isolated updates to the headers can be performed on storage systems with up to a 64-KB sector size"; resilience
    breaks if the host sector size is above 64 KB [ms-vhdx:ms-vhdx.txt:603] (footnote 1; no read branch)
- Not checked: nothing in the header is said to be skipped other than Reserved (H7); FileWriteGuid and DataWriteGuid are not validated on read.
- Records whose `expected` this section decides:
  - VHDX-HEADER-001, VHDX-HEADER-002 -> H3 (64 KB or 128 KB header has the greater number)
  - VHDX-HEADER-003, VHDX-HEADER-004, VHDX-HEADER-022 -> H2 (lone valid header is current; opens)
  - VHDX-HEADER-005, VHDX-LOG-037, VHDX-LOG-111, VHDX-LOG-121 -> H6 (only the current header's values are used)
  - VHDX-HEADER-006, VHDX-HEADER-007, VHDX-HEADER-018 -> H3 (unsigned 64-bit comparison)
  - VHDX-HEADER-011 -> H7 (reads-as-valid: agrees)
  - VHDX-HEADER-014 -> H9 (both headers equal in content; either gives the same values)
  - VHDX-HEADER-017 -> H4 (the rule gives "no current header"; catalog title says the reader accepts: see Disagreements)
  - VHDX-INV-LAYOUT-002, VHDX-INV-LAYOUT-003 -> H1, H5 (all headers invalid: file corrupt, fails to open; code `unobserved`)
  - VHDX-INV-LAYOUT-004 -> H4 (equal numbers, different content: no current header, corrupt)
  - VHDX-INV-LAYOUT-034 -> H8 `unobserved`

## Header fields that gate the log and the format: LogGuid, LogVersion, Version (2.2.2)
- Entry: fields of the current header, read before the log [ms-vhdx:ms-vhdx.txt:198-202].
- Branches:
  - V1 Version != 1 -> "an implementation MUST NOT attempt to process the file using the details from this format specification": the file
    does not load (code `unobserved`) [ms-vhdx:ms-vhdx.txt:200]
  - V2 LogVersion != 0 and LogGuid != 0 -> "the implementation MUST NOT continue to process the file": fails to open [ms-vhdx:ms-vhdx.txt:199]
  - V3 LogVersion != 0 and LogGuid == 0 -> processing continues ("unless the LogGuid field is zero, indicating that there is no log to
    replay") [ms-vhdx:ms-vhdx.txt:199]
  - V4 LogGuid == 0 -> "the log is empty or has no valid entries and MUST not be replayed" whatever the log region holds [ms-vhdx:ms-vhdx.txt:198]
  - V5 LogGuid != 0 -> only log entries whose header LogGuid equals it are valid [ms-vhdx:ms-vhdx.txt:198, 295]
  - V6 LogLength and LogOffset multiples of 1 MB; the log MUST NOT overlap any other structure; the log is "MB-aligned and can reside anywhere
    after the header section" -> no read-side outcome stated for a violation `unobserved` [ms-vhdx:ms-vhdx.txt:201-202, 251]
  - V7 open for write: LogGuid MUST be updated to a new non-zero value before overwriting existing space in the log [ms-vhdx:ms-vhdx.txt:198]
    (writer duty)
- Records whose `expected` this section decides:
  - VHDX-HEADER-009 -> V5 (nonzero LogGuid: only matching entries are valid)
  - VHDX-HEADER-010 -> V3 (opens; nothing to replay)
  - VHDX-HEADER-015 -> V1 negative: Version 1 and LogVersion 0 are processed
  - VHDX-INV-LAYOUT-008 -> V2 / V3 (the refusal applies only with a nonzero LogGuid)
  - VHDX-INV-LAYOUT-009 -> V1 (fails to open; code `unobserved`)
  - VHDX-INV-LOG-027, VHDX-INV-LOG-028, VHDX-INV-LOG-029, VHDX-INV-LOG-040 -> V6 `unobserved`
  - VHDX-LOG-001 -> V4; VHDX-LOG-002 -> V4 (zero LogGuid with stale bytes in the region: not replayed); VHDX-LOG-087 -> V4
  - VHDX-LOG-031, VHDX-LOG-032, VHDX-LOG-033, VHDX-LOG-042, VHDX-LOG-100, VHDX-LOG-101 -> V6 (log placed by header fields; the specification
    states no limit beyond multiples of 1 MB and no overlap; outcomes `unobserved`, LOG-032 and LOG-101 catalog reads-as-valid: consistent
    with no refusal rule)

## Region table (2.2.3)
- Entry: two copies at 192 KB and 256 KB, 64 KB each; "Updates to the region table structures must be made through the log"
  [ms-vhdx:ms-vhdx.txt:216]. The specification never defines a "valid" region table, never says which copy a reader uses, and never says
  what a reader does when a copy fails its signature or checksum: all of that is `unobserved`.
- Branches:
  - R1 Signature 0x72656769 ("regi") MUST match; Checksum is CRC-32C over the 64 KB with the field as zero -> the sentence is a MUST on the
    stored bytes; reader outcome on mismatch `unobserved` [ms-vhdx:ms-vhdx.txt:224-225]
  - R2 EntryCount MUST be <= 2,047 -> outcome for a larger count `unobserved` [ms-vhdx:ms-vhdx.txt:226]
  - R3 Reserved (header) "MUST be set to 0 and ignored" -> tolerated [ms-vhdx:ms-vhdx.txt:227]
  - R4 only the first EntryCount entries are valid; the space after the last entry is reserved -> bytes after EntryCount are not read as
    entries [ms-vhdx:ms-vhdx.txt:226, 244]
  - R5 entry Guid MUST be unique within the table; FileOffset MUST be a multiple of 1 MB and at least 1 MB; Length MUST be a multiple of 1 MB;
    objects MUST NOT overlap each other, the log, or the payload and sector bitmap blocks -> outcomes `unobserved`
    [ms-vhdx:ms-vhdx.txt:239-243]
  - R6 entry Required == 1 and the implementation does not recognise the Guid -> "MUST refuse to load the VHDX file" (also stated at 151:
    "MUST fail to open a VHDX file that contains a region that is marked as required but is not understood") [ms-vhdx:ms-vhdx.txt:151, 242]
  - R7 entry Required == 0 and Guid unknown -> not refused; the implementation MUST maintain the structure without corrupting it (writer
    duty) [ms-vhdx:ms-vhdx.txt:151, 242]
  - R8 known regions: BAT 2DC27766-F623-4200-9D64-115E9BFD4A08 and metadata 8B7CA206-4790-4B9A-B8FE-575F050F886E, IsRequired True in Table 7;
    a table with no BAT entry or no metadata entry -> no sentence states the outcome `unobserved` [ms-vhdx:ms-vhdx.txt:246-249]
  - R9 the Required value 1 is tested as the field value 1; other bit patterns (bits above bit 0) -> `unobserved` [ms-vhdx:ms-vhdx.txt:242]
  - R10 Required == 0 on a known region -> the table says IsRequired True for BAT and metadata, so the flag on the entry is not stated to
    matter for a known Guid `unobserved` [ms-vhdx:ms-vhdx.txt:242, 248-249]
  - R11 two copies that differ, one damaged, or the second never written -> `unobserved` (no sentence says which copy is used or whether
    the copies are compared)
  - R12 Length 0 -> a multiple of 1 MB, occupies no bytes; no sentence forbids it `unobserved` [ms-vhdx:ms-vhdx.txt:241]
- Not checked: Reserved (R3), the unused tail of the table (R4).
- Records whose `expected` this section decides:
  - VHDX-REGION-001, VHDX-REGION-002, VHDX-REGION-004, VHDX-REGION-007, VHDX-REGION-009, VHDX-REGION-010, VHDX-REGION-011, VHDX-REGION-012, VHDX-REGION-019, VHDX-REGION-020 -> R4/R5 (regions found by table entries; any order, any size multiple of 1 MB; opens, no refusal rule)
  - VHDX-REGION-003 -> R7 (unknown region, Required 0: opens; preserved)
  - VHDX-REGION-005 -> R4 (bytes past EntryCount are reserved, not entries)
  - VHDX-REGION-006 -> R3 (reads-as-valid: agrees)
  - VHDX-REGION-008 -> R9 `unobserved`
  - VHDX-REGION-013 -> R12 `unobserved`
  - VHDX-REGION-014 -> R10 `unobserved`
  - VHDX-REGION-015, VHDX-REGION-016, VHDX-REGION-017, VHDX-REGION-021 -> R11 / R1 `unobserved`
  - VHDX-INV-LAYOUT-013, VHDX-INV-LAYOUT-014 -> R1 `unobserved`
  - VHDX-INV-LAYOUT-015 -> R2 `unobserved`
  - VHDX-INV-LAYOUT-016, VHDX-INV-LAYOUT-017, VHDX-INV-LAYOUT-018, VHDX-INV-LAYOUT-020, VHDX-INV-LAYOUT-023, VHDX-INV-LAYOUT-024, VHDX-INV-LAYOUT-101 -> R5 `unobserved`
  - VHDX-INV-LAYOUT-019 -> R6 (refuses to load; catalog `refuses-attach`: agrees on the refusal, the attach surface is not stated)
  - VHDX-INV-LAYOUT-100 -> R8 (see Disagreements)
  - VHDX-INV-LAYOUT-102 -> a region past the end of the file: below VHDX, `unobserved`
  - VHDX-INV-LAYOUT-103 -> R6 for an unknown Guid with Required 1; R8 for a known Guid written in the wrong byte order (see Disagreements)

## Log: when to replay and what the reader may do (2.3, 2.3.3, footnotes 3-5)
- Entry: after the header choice, before any I/O other than reading the header and the log [ms-vhdx:ms-vhdx.txt:345].
- Branches:
  - L1 log non-empty at open (LogGuid != 0, V4/V5) -> the implementation MUST replay the log before any other I/O [ms-vhdx:ms-vhdx.txt:345]
  - L2 the implementation lacks the capability to replay -> it MUST NOT attempt to open the file [ms-vhdx:ms-vhdx.txt:345]
  - L3 read-only open or read-only media with a non-empty log -> reads from the virtual disk cannot be allowed without replaying the log in
    memory; so the disk reads as if replayed, the file is not changed [ms-vhdx:ms-vhdx.txt:607]. Whether Windows instead refuses a read-only
    attach of a dirty file: `unobserved`
  - L4 the log is only used for metadata updates (region table, BAT, metadata, sector bitmap) and "MUST NOT be used for updates to the
    payload blocks" -> a data descriptor aimed at a payload block is a form no conforming writer produces; read behaviour `unobserved`
    [ms-vhdx:ms-vhdx.txt:253]
  - L5 footnote 3: entries are at least 4 KB aligned, perhaps more; "All implementations have to be prepared to replay from a log that has 4-KB
    alignment or smaller"; on a large-sector host the implementation may copy and expand the log before replay [ms-vhdx:ms-vhdx.txt:605]
  - L6 header update before replay: the headers are updated (new FileWriteGuid) before replay writes [ms-vhdx:ms-vhdx.txt:196]
- Records whose `expected` this section decides:
  - VHDX-LOG-003, VHDX-LOG-004, VHDX-LOG-010, VHDX-LOG-011, VHDX-LOG-012, VHDX-LOG-025, VHDX-LOG-026, VHDX-LOG-027, VHDX-LOG-028 -> L1 (dirty log with a valid active sequence: replayed before any I/O; the target structure makes no difference)
  - VHDX-LOG-017 -> L5 (alignment above 4 KB: still replayable; entries are multiples of 4 KB)
  - VHDX-LOG-091 -> L4 (data descriptor aimed at a payload block: not a documented writer form; replay of the descriptor as written follows 2.3.3, outcome beyond that `unobserved`)

## Log entry validity (2.3.1; used by 2.3.2 step 3)
- Entry: each candidate entry at a sector start is evaluated "verifying each field in the header and descriptors, including the checksum"
  [ms-vhdx:ms-vhdx.txt:350]. An entry that fails is simply not valid (it does not extend a sequence); the open fails only when no valid
  complete sequence exists (L11).
- Branches (each is a validity test the active-sequence search applies):
  - E1 entry header Signature 0x65676F6C ("loge") [ms-vhdx:ms-vhdx.txt:288]
  - E2 entry Checksum: CRC-32C over the whole entry (EntryLength bytes) with the field as zero [ms-vhdx:ms-vhdx.txt:289]
  - E3 EntryLength a multiple of 4 KB (and not past the log: an entry longer than the log cannot be wholly read) [ms-vhdx:ms-vhdx.txt:290]
  - E4 Tail a multiple of 4 KB; a tail entry may point to itself [ms-vhdx:ms-vhdx.txt:291]
  - E5 SequenceNumber larger than zero [ms-vhdx:ms-vhdx.txt:292]
  - E6 header Reserved "MUST be set to 0" -> not stated as validated; tolerated by v1.00 [ms-vhdx:ms-vhdx.txt:294]
  - E7 entry LogGuid equals the current header's LogGuid, else "this entry MUST NOT be considered valid" [ms-vhdx:ms-vhdx.txt:295, 343]
  - E8 FlushedFileOffset a multiple of 1 MB; LastFileOffset a multiple of 1 MB (MUST); outcome for a violation `unobserved`
    [ms-vhdx:ms-vhdx.txt:296-297]
  - E9 DescriptorCount may be zero; the first descriptor sector holds the 64-byte header and up to 126 descriptors, further sectors up to 128;
    data sectors follow; number of data sectors MUST equal the number of data descriptors [ms-vhdx:ms-vhdx.txt:263, 293]
  - E10 zero descriptor: ZeroSignature 0x6F72657A ("zero"); Reserved MUST be 0 (not stated as validated); ZeroLength and FileOffset MUST be multiples of 4 KB;
    SequenceNumber MUST equal the entry's [ms-vhdx:ms-vhdx.txt:309-313]
  - E11 data descriptor: DataSignature 0x63736564 ("desc"); FileOffset a multiple of 4 KB; SequenceNumber MUST equal the entry's; TrailingBytes and
    LeadingBytes MUST be restored on replay [ms-vhdx:ms-vhdx.txt:325-329]
  - E12 data sector: DataSignature 0x61746164 ("data"); SequenceHigh = high 4 bytes and SequenceLow = low 4 bytes of the entry's SequenceNumber
    [ms-vhdx:ms-vhdx.txt:337-340]. "In the case of a data sector, the sequence number is split between the beginning and end"; a mismatch is
    a torn write [ms-vhdx:ms-vhdx.txt:267]
  - E13 each data descriptor MUST have its data sector [ms-vhdx:ms-vhdx.txt:263]
  - E14 slots after DescriptorCount in the last descriptor sector: no sentence reads or validates them (the count governs) [ms-vhdx:ms-vhdx.txt:263, 293]
- Not checked: Reserved fields (E6, E10) by 8.0 text; unused descriptor slots (E14).
- Records whose `expected` this section decides:
  - VHDX-INV-LOG-001 -> E1; VHDX-INV-LOG-002 -> E2; VHDX-INV-LOG-003 -> E3; VHDX-INV-LOG-004, VHDX-INV-LOG-005 -> E4; VHDX-INV-LOG-006 -> E5
  - VHDX-INV-LOG-008 -> E7; VHDX-INV-LOG-009, VHDX-INV-LOG-010 -> E8; VHDX-INV-LOG-012 -> E10; VHDX-INV-LOG-014, VHDX-INV-LOG-015, VHDX-INV-LOG-016 -> E10
  - VHDX-INV-LOG-017, VHDX-INV-LOG-018, VHDX-INV-LOG-019 -> E11; VHDX-INV-LOG-020, VHDX-INV-LOG-021, VHDX-INV-LOG-030 -> E12; VHDX-INV-LOG-022 -> E13
  - (each of these: an entry failing the test is not valid, so it does not extend a sequence; whether the file then opens depends on L9-L11)
  - VHDX-INV-LOG-044 -> E3 then L11: refuses only if no other valid sequence exists (catalog says so: agrees)
  - VHDX-LOG-006 -> E7 (entries of another LogGuid are not valid)
  - VHDX-LOG-013, VHDX-LOG-014, VHDX-LOG-015, VHDX-LOG-016 -> E9 (descriptor sector counts: 126, 127, 254, 255; spec sizes only)
  - VHDX-LOG-018, VHDX-LOG-122 -> E12 / E5 (64-bit SequenceNumber split across SequenceHigh and SequenceLow)
  - VHDX-LOG-022, VHDX-LOG-061 -> E10 (zero descriptor length; ZeroLength 0 is a multiple of 4 KB, no sentence forbids it)
  - VHDX-LOG-052 -> E5 (the maximum value is larger than zero)
  - VHDX-LOG-084 -> E14 (slack slots beyond DescriptorCount are not descriptors)
  - VHDX-LOG-123 -> E6 and VHDX-LOG-124 -> E10 (Reserved nonzero: catalog reads-as-valid; 8.0 gives no "ignored" for these two, the v1.00 Reserved definition does; consistent only through v1.00)

## Log sequence and active sequence (2.3.2, 2.3.3 steps 1-7)
- Entry: the scan of the whole ring for the newest valid complete sequence [ms-vhdx:ms-vhdx.txt:346-354].
- Branches:
  - L7 a sequence is valid and complete iff each entry in it is valid, each non-tail entry has SequenceNumber exactly one greater than the previous
    one, and each entry's LogGuid equals the header's [ms-vhdx:ms-vhdx.txt:343]; footnote 4: the LogGuid match stops a non-current but fully
    written entry being used where the sequence-number check alone would accept it [ms-vhdx:ms-vhdx.txt:606]
  - L8 scan (steps 1-7): start with the empty candidate; at each tail position extend the current sequence while entries are valid and numbered +1;
    the sequence is valid if the head entry's Tail lies inside it; a valid sequence with a greater head SequenceNumber replaces the candidate;
    advance the tail by 4 KB (wrapping to zero at the log size) when the sequence is empty or invalid, otherwise to the sequence's head;
    stop when the new tail is less than the old tail [ms-vhdx:ms-vhdx.txt:348-354]
  - L9 the active sequence is the newest valid complete sequence; only its entries are replayed, "and no others" [ms-vhdx:ms-vhdx.txt:346, 342]
  - L10 two valid sequences -> the one whose head has the greater SequenceNumber (order is by head sequence number) [ms-vhdx:ms-vhdx.txt:342, 352]
  - L11 candidate active sequence empty -> "no valid log sequences, the file is corrupt, and the implementation MUST fail to open it" (code `unobserved`)
    [ms-vhdx:ms-vhdx.txt:355]
  - L12 file size < FlushedFileOffset of the head entry -> "the file has been truncated, and the implementation MUST fail to open it" [ms-vhdx:ms-vhdx.txt:355]
  - L13 equal SequenceNumbers in two sequences -> step 5 replaces the candidate only when the new one is greater, so the first found stays; no sentence
    on the tie `unobserved` [ms-vhdx:ms-vhdx.txt:352]
  - L14 an entry that straddles the end of the ring, or an entry as long as the whole ring: the text says the log is a ring and the scan wraps the tail position; whether
    a single entry may wrap, or may fill the ring, is not stated `unobserved` [ms-vhdx:ms-vhdx.txt:251, 353]
  - L15 FlushedFileOffset is the file size "at least as large as the size at the time the entry was written"; a longer current file is the normal case
    and does not fail [ms-vhdx:ms-vhdx.txt:296, 355]
- Records whose `expected` this section decides:
  - VHDX-LOG-005 -> L8 (tail wraps to zero; sequence found by wrapped scan)
  - VHDX-LOG-007 -> L10 (newer sequence active)
  - VHDX-LOG-008 -> L8 / E2 (torn entry does not extend the sequence; earlier valid sequence stays the candidate)
  - VHDX-LOG-072, VHDX-LOG-075, VHDX-LOG-120, VHDX-LOG-088 -> L8 (a sequence anywhere in the ring is found by the scan)
  - VHDX-LOG-076 -> L13 `unobserved`
  - VHDX-LOG-081, VHDX-LOG-083 -> L14 `unobserved`
  - VHDX-LOG-085 -> L8 (a gap breaks the sequence: the entry after the gap has Tail outside its own sequence; scan result follows steps 1-7)
  - VHDX-LOG-090 -> L15 (reads-as-valid: agrees)
  - VHDX-LOG-056 -> E8 / L12 `unobserved` (no sentence relates LastFileOffset to FlushedFileOffset)
  - VHDX-INV-LOG-011 -> L12 (fails to open; catalog `refuses-attach`: agrees on refusal)
  - VHDX-INV-LOG-023 -> L7 (a non-consecutive entry does not extend the sequence)
  - VHDX-INV-LOG-024 -> L11 (fails to open; catalog `refuse-mount` on mount and read: agrees; code `unobserved`)

## Log replay (2.3.3, after the active sequence is found)
- Branches:
  - P1 replay "each descriptor within each entry within the sequence, in order, beginning with the tail entry", by writing data or zeroing as the
    descriptors direct; replay is in order, so a later descriptor over the same offset wins [ms-vhdx:ms-vhdx.txt:356]
  - P2 data descriptor: write the 4 KB sector made of LeadingBytes (8), the 4084 data bytes, TrailingBytes (4) [ms-vhdx:ms-vhdx.txt:326-327, 339]
  - P3 zero descriptor: write ZeroLength zero bytes at FileOffset [ms-vhdx:ms-vhdx.txt:309-312]
  - P4 descriptor FileOffset beyond the end of the file -> the implementation MUST extend the file [ms-vhdx:ms-vhdx.txt:356]
  - P5 after all entries: the file size MUST be at least the head entry's LastFileOffset (grow if smaller; never shrink) [ms-vhdx:ms-vhdx.txt:357]
  - P6 only the head entry's FlushedFileOffset and LastFileOffset are used (L12, P5) [ms-vhdx:ms-vhdx.txt:355, 357]
  - P7 before shrinking a file in use, a writer MUST log the target size so replay does not treat the file as truncated; SHOULD write the largest
    possible FlushedFileOffset and the smallest possible LastFileOffset (per line 602 the product does) [ms-vhdx:ms-vhdx.txt:296-297]
  - P8 replay interrupted: no sentence; replay writes the same bytes again at the next open (the log is still non-empty), so it is repeatable by
    construction of P1-P3 `unobserved` for Windows
  - P9 replay in a read-only open is in memory (L3) [ms-vhdx:ms-vhdx.txt:607]
  - P10 after replay the log is empty (LogGuid reset): not stated for the reader `unobserved`
- Records whose `expected` this section decides:
  - VHDX-LOG-023, VHDX-LOG-089 -> P4 (file extended)
  - VHDX-LOG-024 -> P1 (reads-as-valid; later descriptor wins: agrees)
  - VHDX-LOG-029 -> P5 (file grows to LastFileOffset)
  - VHDX-LOG-030 -> P7 (writer rule; the read side is L12/L15)
  - VHDX-LOG-057 -> P6 (reads-as-valid: agrees)
  - VHDX-LOG-078 -> P8 `unobserved`
  - VHDX-LOG-082 -> P1 on a differencing child (replay completes the BAT and sector bitmap update before the BAT is used; follows L1)

## BAT (2.5, 2.5.1) and block layout (2.4)
- Entry: the region with the BAT Guid, read after the log is replayed [ms-vhdx:ms-vhdx.txt:366].
- Branches:
  - B1 entry is 64 bits: State bits 0-2, Reserved bits 3-19 "MUST be set to 0", FileOffsetMB bits 20-63 in 1 MB units [ms-vhdx:ms-vhdx.txt:380-384]
  - B2 Reserved bits nonzero -> no 8.0 read rule; tolerated by the v1.00 Reserved definition [ms-vhdx:ms-vhdx.txt:383] [ms-vhdx:vhdx-format-spec-v1.00.txt:127@v1.00]
  - B3 FileOffsetMB is the full 44 bits: offsets of 4 GiB and more are valid [ms-vhdx:ms-vhdx.txt:384]
  - B4 FileOffsetMB when non-zero MUST be unique across entries, the block MUST reside after the header section and MUST NOT overlap any other structure -> reader
    outcome for a violation `unobserved` [ms-vhdx:ms-vhdx.txt:384]
  - B5 the BAT region MUST hold at least as many entries as the disk needs; entry order is payload entries with one sector bitmap entry after each
    chunk's payload entries [ms-vhdx:ms-vhdx.txt:366, 370]
  - B6 entry counts: fixed and dynamic: payload count + Fl((payload count - 1) / chunk ratio), "the last BAT entry MUST locate the last payload block"; differencing:
    sector bitmap blocks count * (chunk ratio + 1) [ms-vhdx:ms-vhdx.txt:372-375]
  - B7 chunk ratio = (2^23 * LogicalSectorSize) / BlockSize; payload block count = Ceil(VirtualDiskSize / BlockSize); a last block may extend past the end of the disk
    [ms-vhdx:ms-vhdx.txt:364, 372]
  - B8 payload blocks are virtually indexed by BlockSize; where a block sits in the file is only what FileOffsetMB says (any 1 MB multiple, any order)
    [ms-vhdx:ms-vhdx.txt:360, 143]
  - B9 BAT region longer than its entries: the excess bytes are not entries; not stated `unobserved` [ms-vhdx:ms-vhdx.txt:370]
  - B10 a FULLY_PRESENT block that the file does not entirely contain (offset + BlockSize past the end of file): no sentence `unobserved`; below VHDX the read past
    the end fails
  - B11 FileOffsetMB non-zero in states where it is "reserved" (NOT_PRESENT, ZERO, and per the state text UNDEFINED/UNMAPPED may keep an old value) -> reserved fields are not
    interpreted [ms-vhdx:ms-vhdx.txt:405, 418, 409-411]
  - B12 payload state values 4 and 5 reserved; sector bitmap values 1-5 and 7 reserved -> the table gives only Valid / Not Valid for defined values; reader outcome for a reserved
    value `unobserved` [ms-vhdx:ms-vhdx.txt:395, 446]
  - B13 PAYLOAD_BLOCK_PARTIALLY_PRESENT in a fixed or dynamic file: "MUST NOT be present"; reader outcome `unobserved` [ms-vhdx:ms-vhdx.txt:394, 435]
  - B14 BAT entries past the last payload block of a differencing disk (padding) -> not read as blocks; their content is not stated `unobserved` [ms-vhdx:ms-vhdx.txt:375]
- Records whose `expected` this section decides:
  - VHDX-BAT-001 -> B1; VHDX-BAT-071 -> B2 (reads-as-valid; through v1.00 only)
  - VHDX-BAT-002, VHDX-BAT-003, VHDX-BAT-004, VHDX-BAT-006, VHDX-BAT-007, VHDX-BAT-008, VHDX-BAT-041, VHDX-BAT-042, VHDX-BAT-043, VHDX-BAT-044, VHDX-BAT-060 -> B6 (counts from the formulas)
  - VHDX-BAT-009 -> B7 (last block extends past the disk end; VirtualDiskSize only a multiple of the sector size)
  - VHDX-BAT-010 -> B9 `unobserved`; VHDX-BAT-011 -> B7 (chunk ratio per sector size and block size)
  - VHDX-BAT-012 -> B3; VHDX-BAT-033 -> B4 (smallest legal FileOffsetMB 1); VHDX-BAT-070 -> B10 (block ends at the end of file: block wholly inside, no rule against)
  - VHDX-BAT-035 -> B10 `unobserved`
  - VHDX-BLOCK-002, VHDX-BLOCK-003 -> B8 (offset anywhere on a 1 MB boundary, any order)
  - VHDX-INV-BAT-002, VHDX-INV-BAT-003, VHDX-INV-BAT-004 -> B4 `unobserved`
  - VHDX-INV-BAT-005, VHDX-INV-BAT-006 -> B12 `unobserved`; VHDX-INV-BAT-007 -> B13 `unobserved`
  - VHDX-INV-BAT-010 -> B5 `unobserved`; VHDX-INV-BAT-015 -> B10 `unobserved`
  - VHDX-INV-BAT-062 -> B11 (reserved when the state says so; catalog notes Hyper-V fails on a non-zero value: no documented source)
  - VHDX-INV-BAT-063 -> B14 `unobserved`

## Payload block states and what a read returns (2.5.1.1, footnotes 6-11)
- Entry: a read of virtual disk offset o resolves to block o / BlockSize, whose state decides the read [ms-vhdx:ms-vhdx.txt:360, 396].
- Branches (per state, "implement one of" lists give the permitted outcomes; which one Windows implements is `unobserved` unless stated):
  - S1 NOT_PRESENT (0), fixed or dynamic: contents undefined; a read returns arbitrary data, or zeros, or the earlier contents; FileOffsetMB reserved
    [ms-vhdx:ms-vhdx.txt:399-405]. In a fixed file the implementation "can accept" the state but cannot transition blocks to it (footnote 6)
    [ms-vhdx:ms-vhdx.txt:608]
  - S2 NOT_PRESENT, differencing: the block is not in this file and "the parent virtual disk SHOULD be inspected" (per line 602 the product does) [ms-vhdx:ms-vhdx.txt:404]
  - S3 UNDEFINED (1), all types: contents not defined; a read returns arbitrary data, zeros, or the earlier contents; FileOffsetMB may be left, zero, or point to the old contents
    [ms-vhdx:ms-vhdx.txt:407-415]; if sector stability is chosen the same data must be returned while in the state (footnote 7, 10) [ms-vhdx:ms-vhdx.txt:609, 612]
  - S4 ZERO (2): "implementations MUST return zeros" for every read; FileOffsetMB reserved; sector stability note (footnote 8) [ms-vhdx:ms-vhdx.txt:417-419, 610]
  - S5 UNMAPPED (3): a read returns zeros or the earlier contents; returning earlier data may leak private data (footnote 11); FileOffsetMB may be left, zero, or point at the old
    contents [ms-vhdx:ms-vhdx.txt:421-428, 613]; sector stability (footnote 9) [ms-vhdx:ms-vhdx.txt:611]
  - S6 FULLY_PRESENT (6): the contents are at FileOffsetMB; "parsers should return" them (per line 602 the product does); in a differencing file the sector bitmap MUST NOT be
    inspected [ms-vhdx:ms-vhdx.txt:431-433]
  - S7 PARTIALLY_PRESENT (7), differencing only: the contents are at FileOffsetMB after the sector bitmap is inspected for the sector read: bit 1 -> this file, bit 0 -> the parent;
    the associated sector bitmap block "MUST be already allocated and valid" [ms-vhdx:ms-vhdx.txt:436-438, 362]
  - S8 validity per type (Table 13): fixed: 0,1,2,3,6 valid, 7 not valid; dynamic: same; differencing: 0,1,2,3,6,7 valid [ms-vhdx:ms-vhdx.txt:388-395]
  - S9 the fixed-file behaviour of every state equals the dynamic one [ms-vhdx:ms-vhdx.txt:396]
  - S10 a block allocated in the file that no BAT entry references (interrupted allocation) -> never read; the BAT says NOT_PRESENT [ms-vhdx:ms-vhdx.txt:399]
- Records whose `expected` this section decides:
  - VHDX-BLOCK-004 -> S1; VHDX-BLOCK-018 -> S1 + S9 (fixed accepts)
  - VHDX-BLOCK-006, VHDX-BLOCK-007 -> S6
  - VHDX-BLOCK-010, VHDX-BLOCK-011, VHDX-BLOCK-020 -> S4 (zeros: MUST)
  - VHDX-BLOCK-012, VHDX-BLOCK-013, VHDX-BLOCK-014 -> S3
  - VHDX-BLOCK-015, VHDX-BLOCK-016, VHDX-BLOCK-017 -> S5
  - VHDX-BLOCK-035 -> S10 (reads-as-valid: agrees)

## Sector bitmap (2.4, 2.5.1.2)
- Entry: the sector bitmap BAT entry after each chunk's payload entries; a 1 MB block per chunk; one bit per logical sector, 2^23 sectors per block [ms-vhdx:ms-vhdx.txt:361-363, 366].
- Branches:
  - M1 bit 0 is bit 0 of byte 0 and is the first sector; bit = 1 -> read the sector from this file, bit = 0 -> read it from the parent [ms-vhdx:ms-vhdx.txt:362]
  - M2 SB_BLOCK_NOT_PRESENT (0): contents undefined, not allocated; FileOffsetMB reserved; valid for all types [ms-vhdx:ms-vhdx.txt:444, 448-451]
  - M3 SB_BLOCK_PRESENT (6): contents at FileOffsetMB; valid only for differencing [ms-vhdx:ms-vhdx.txt:445, 453-455]
  - M4 fixed or dynamic: every sector bitmap entry MUST be NOT_PRESENT and MUST NOT be PRESENT -> outcome for a violation `unobserved` [ms-vhdx:ms-vhdx.txt:449, 454]
  - M5 differencing: the entry MUST NOT be NOT_PRESENT and MUST be PRESENT if any payload block of its chunk is PARTIALLY_PRESENT -> outcome for a violation `unobserved`
    [ms-vhdx:ms-vhdx.txt:450, 455, 436]
  - M6 the block is consulted only for a PARTIALLY_PRESENT payload block (S6/S7); bits of NOT_PRESENT or FULLY_PRESENT blocks are not inspected [ms-vhdx:ms-vhdx.txt:433, 438]
  - M7 the last chunk may cover fewer than 2^23 sectors; the block is still 1 MB; bits beyond the virtual disk's end: no sentence `unobserved` [ms-vhdx:ms-vhdx.txt:361, 363]
  - M8 chunk size = 2^23 * LogicalSectorSize (4096 sectors: 32 GiB chunk) [ms-vhdx:ms-vhdx.txt:363]
  - M9 PRESENT block with no partially present payload block in its chunk: valid per M3 for differencing; no sentence forbids it [ms-vhdx:ms-vhdx.txt:455]
- Records whose `expected` this section decides:
  - VHDX-SBM-001 -> M2 (fixed and dynamic entries all NOT_PRESENT)
  - VHDX-SBM-002 -> M2 (differencing, no partial block); VHDX-SBM-003 -> M3; VHDX-SBM-004 -> M1
  - VHDX-SBM-005, VHDX-SBM-006 -> M1 (reads-as-valid: bits decide each sector; agrees)
  - VHDX-SBM-007, VHDX-SBM-011, VHDX-SBM-012, VHDX-SBM-013, VHDX-SBM-014, VHDX-SBM-019, VHDX-SBM-020, VHDX-SBM-021, VHDX-SBM-025, VHDX-SBM-027 -> M1/M3 (found through the interleaved BAT; placement free)
  - VHDX-SBM-008, VHDX-SBM-028 -> M7 `unobserved`
  - VHDX-SBM-009 -> M9 (valid, no rule against)
  - VHDX-SBM-010, VHDX-SBM-015, VHDX-SBM-016, VHDX-SBM-018 -> M8 / M1 (chunk geometry and bit order)
  - VHDX-SBM-022, VHDX-SBM-023 -> M6 (bits of a block in another state are not consulted)
  - VHDX-SBM-024 -> unreferenced block, never read (as S10)
  - VHDX-INV-BAT-008 -> M4 `unobserved`; VHDX-INV-BAT-009 -> M5 `unobserved`; VHDX-INV-BAT-060 -> M3/B10 `unobserved`; VHDX-INV-BAT-061 -> M7 `unobserved`

## Metadata table (2.6, 2.6.1)
- Entry: the metadata Guid region; a 64 KB table (32-byte header, 32-byte entries), then unordered unaligned items and free space [ms-vhdx:ms-vhdx.txt:457, 461].
- Branches:
  - T1 Signature 0x617461646174656D ("metadata") MUST; Reserved and Reserved2 MUST be 0 (not stated as validated; v1.00 tolerance) [ms-vhdx:ms-vhdx.txt:473-476]
  - T2 EntryCount MUST be <= 2,047; the free space may hold data "that can be disregarded" [ms-vhdx:ms-vhdx.txt:475]
  - T3 the table is unsorted; items are located only through Offset and Length of their entry [ms-vhdx:ms-vhdx.txt:457, 489]
  - T4 (ItemId, IsUser) pair MUST be unique; Offset MUST be at least 64 KB, relative to the region start; the item MUST fall entirely in the region without overlapping another;
    Length <= 1 MB; Length 0 requires Offset 0 and the item "SHOULD be considered present but empty" (per line 602 the product does); outcomes for violations `unobserved`
    [ms-vhdx:ms-vhdx.txt:488-490]
  - T5 no more than 1,024 entries with IsUser set, "otherwise, the metadata table is invalid" (outcome for open `unobserved`) [ms-vhdx:ms-vhdx.txt:491]
  - T6 IsUser == 0 items: "An implementation SHOULD NOT allow users to query metadata items that have this bit set to False" (the product follows) [ms-vhdx:ms-vhdx.txt:491]
  - T7 IsRequired == 1 and the item is not recognised -> "MUST fail to load the file" (user items too: the sentence is about any metadata item) [ms-vhdx:ms-vhdx.txt:493]
  - T8 unknown item with IsRequired == 0 -> loaded; not interpreted (and preserved on writes) [ms-vhdx:ms-vhdx.txt:493, 151]
  - T9 IsVirtualDisk decides fork and merge behaviour only (copy on fork; destroyed and replaced on merge); it does not gate loading [ms-vhdx:ms-vhdx.txt:492]
  - T10 entry flag bits 3-31 (Reserved) and Reserved2 MUST be 0 (tolerated via v1.00) [ms-vhdx:ms-vhdx.txt:494-495]
  - T11 the five known items must exist: File Parameters, Virtual Disk Size, Virtual Disk ID, Logical Sector Size, Physical Sector Size, all IsRequired True; Parent Locator is required when
    HasParent is set; a table missing a known item: outcome `unobserved` [ms-vhdx:ms-vhdx.txt:498-505, 541]
  - T12 known items' flags in the table differing from Table 17 (IsVirtualDisk clear, IsRequired clear): not stated to matter for loading; the Guid identifies the item `unobserved` [ms-vhdx:ms-vhdx.txt:499-505]
  - T13 known item whose entry Length differs from the item's fixed size: `unobserved` [ms-vhdx:ms-vhdx.txt:509-538]
  - T14 user metadata: items with IsUser set are opaque, any ItemId; a user item and a system item may share an ItemId (pair uniqueness T4); IsVirtualDisk on user items follows T9
    [ms-vhdx:ms-vhdx.txt:457, 488, 492]
- Records whose `expected` this section decides:
  - VHDX-META-001 -> T11 (known items present); VHDX-META-004, VHDX-META-005, VHDX-META-006, VHDX-META-009 -> T3/T4/T2 (found by entry; free space disregarded)
  - VHDX-META-007 -> T2 (2,047 entries valid)
  - VHDX-META-008 -> T8 (unknown, not required: loads)
  - VHDX-META-024 -> T12 `unobserved`
  - VHDX-META-035, VHDX-META-036 -> T4 (reads-as-valid: agrees; touching items are not overlapping)
  - VHDX-META-038, VHDX-META-039 -> T1 / T10 (reads-as-valid; through v1.00 only)
  - VHDX-INV-META-001 -> T1; VHDX-INV-META-003 -> T2; VHDX-INV-META-004, VHDX-INV-META-005, VHDX-INV-META-006, VHDX-INV-META-007, VHDX-INV-META-008, VHDX-INV-META-009 -> T4 `unobserved`
  - VHDX-INV-META-010 -> T5 `unobserved`
  - VHDX-INV-META-045 -> T7 (fails to load; catalog `refuses-attach`: agrees)
  - VHDX-INV-META-048 -> T11 `unobserved`; VHDX-INV-META-059 -> T13 `unobserved`
  - VHDX-USERMETA-001, VHDX-USERMETA-002, VHDX-USERMETA-007, VHDX-USERMETA-008, VHDX-USERMETA-009 -> T14 / T6 (user items listed; query rule SHOULD NOT for IsUser false)
  - VHDX-USERMETA-004 -> T5 (1,024 user entries is at the stated limit: valid); VHDX-USERMETA-005 -> T4 (zero length, Offset 0: present but empty); VHDX-USERMETA-006 -> T4 (Length 1 MB, at the maximum); VHDX-USERMETA-015 -> T4 (Length 1)

## Known metadata items (2.6.2.1-2.6.2.5)
- Branches:
  - K1 File Parameters: BlockSize MUST be at least 1 MB, at most 256 MB, a power of two; reader outcome for a violation `unobserved` [ms-vhdx:ms-vhdx.txt:511]
  - K2 LeaveBlockAllocated = 1 -> the implementation SHOULD NOT change blocks to NOT_PRESENT and MUST NOT shrink the file below what allocating every block needs (writer rule); "Ignored if HasParent is set"
    [ms-vhdx:ms-vhdx.txt:512-513]
  - K3 HasParent = 1 -> the file is differencing; a parent locator MUST exist [ms-vhdx:ms-vhdx.txt:513, 541]
  - K4 File Parameters Reserved (30 bits) MUST be 0 (tolerated via v1.00) [ms-vhdx:ms-vhdx.txt:514]
  - K5 VirtualDiskSize MUST be a multiple of LogicalSectorSize and at most 64 TB; zero is not excluded by any sentence [ms-vhdx:ms-vhdx.txt:520]
  - K6 Virtual Disk ID: a GUID with no stated constraint [ms-vhdx:ms-vhdx.txt:528]
  - K7 LogicalSectorSize MUST be 512 or 4,096; "An implementation MUST expose the virtual disk as having the specified sector size, but it can fail to load files with sector sizes that it does not support"
    (Windows supports both: per line 602 a "can" is optional; which sizes Windows loads `unobserved`) [ms-vhdx:ms-vhdx.txt:533]
  - K8 PhysicalSectorSize MUST be 512 or 4,096; same "MUST expose, can fail to load" [ms-vhdx:ms-vhdx.txt:538]
  - K9 the child's and the parent's LogicalSectorSize MUST be the same [ms-vhdx:ms-vhdx.txt:533]
- Records whose `expected` this section decides:
  - VHDX-PARAM-001 -> K2 (clear); VHDX-PARAM-002 -> K2 (set, fixed); VHDX-PARAM-003 -> K3; VHDX-PARAM-004 -> K2 and K3 (ignored with HasParent); VHDX-PARAM-020 -> K2 `unobserved` (declared fully provisioned over a sparse BAT)
  - VHDX-PARAM-005, VHDX-PARAM-026, VHDX-PARAM-027 -> K1 (bounds valid; PARAM-026 and PARAM-027 catalog reads-as-valid: agrees); VHDX-PARAM-025 -> K1 with K7 (largest chunk ratio)
  - VHDX-PARAM-006 -> K5; VHDX-SIZE-001, VHDX-SIZE-002, VHDX-SIZE-005, VHDX-SIZE-008 -> K5 (3 MB, 64 TB, 0, one sector: all within the stated limits; 0 not excluded)
  - VHDX-PARAM-010 -> K7; VHDX-PARAM-011 -> K8
  - VHDX-PARAM-029 -> K4 (reads-as-valid; through v1.00 only)
  - VHDX-META-029 -> K6 (nil Disk ID not excluded)
  - VHDX-INV-META-013, VHDX-INV-META-014, VHDX-INV-META-024 -> K1 `unobserved`; VHDX-INV-META-016 -> K3 `unobserved`
  - VHDX-INV-META-017, VHDX-INV-META-018 -> K5 `unobserved`; VHDX-INV-META-019 -> K7 `unobserved`; VHDX-INV-META-020 -> K8 `unobserved`; VHDX-INV-META-021 -> K9 `unobserved`

## Parent locator (2.6.2.6) and parent resolution order
- Entry: the Parent Locator item when HasParent is set; 20-byte header plus 12-byte entries [ms-vhdx:ms-vhdx.txt:541-543].
- Branches:
  - C1 LocatorType MUST be validated: "An implementation MUST validate that it understands that type"; unknown type -> the implementation cannot resolve the parent; refusal and code `unobserved`
    [ms-vhdx:ms-vhdx.txt:552]; only VHDX type B04AEFB7-D19E-4A81-B789-25B8E9445913 is defined [ms-vhdx:ms-vhdx.txt:567]
  - C2 header Reserved MUST be 0 (tolerated via v1.00); KeyValueCount: number of entries [ms-vhdx:ms-vhdx.txt:553-554]
  - C3 entry KeyOffset, ValueOffset, KeyLength, ValueLength MUST each be greater than zero, offsets within the metadata item [ms-vhdx:ms-vhdx.txt:561-564]; violation outcome `unobserved`
  - C4 keys and values are UTF-16LE with no internal NUL and the length excludes a trailing NUL; keys are case sensitive (lowercase recommended); all keys unique; entries unordered [ms-vhdx:ms-vhdx.txt:565]
  - C5 parent_linkage MUST be present; "parent_linkage2 can't be present" in the same sentence, yet Table 25 and footnote 12 define two linkage fields (the contradiction is the one rules.md addendum names)
    [ms-vhdx:ms-vhdx.txt:572, 576, 614]; a parent_linkage2 entry: accept or reject `unobserved`
  - C6 value is a braced GUID string, written lowercase; when opening the parent the implementation MUST verify that the parent header's DataWriteGuid matches one of the two linkage fields (comparison case rule not
    stated) [ms-vhdx:ms-vhdx.txt:576]; mismatch -> the parent is not accepted; error `unobserved`
  - C7 at creation the implementation MUST store the parent's DataWriteGuid in the child locator; footnote 12: during a merge the new GUID is stored in the parent identifier first, then the parent's write GUID is updated (writer duty)
    [ms-vhdx:ms-vhdx.txt:576, 614]
  - C8 at least one of relative_path, volume_path, absolute_win32_path MUST be present; resolution order relative_path, then volume_path, then absolute path [ms-vhdx:ms-vhdx.txt:577]
  - C9 after a successful open of the chain the implementation has to update stale path entries to point to its current parent (writer-side effect of a read-write open; read-only: not stated) [ms-vhdx:ms-vhdx.txt:577]
  - C10 path forms: relative_path uses "\" and ".."; volume_path is a `\\?\Volume{GUID}\...` path and MUST NOT contain other forms of Win32 path; absolute_win32_path MUST begin with `\\?\` [ms-vhdx:ms-vhdx.txt:578-580]
  - C11 unknown extra keys, upper-case keys, empty values (ValueLength 0 against C3), very long values, non-BMP characters: no sentence states the outcome `unobserved` [ms-vhdx:ms-vhdx.txt:565]
  - C12 OPEN_VIRTUAL_DISK_FLAG_NO_PARENTS opens the child without resolving this locator [sdk-api:sdk-api-src/content/virtdisk/ne-virtdisk-open_virtual_disk_flag.md:64-67]
- Records whose `expected` this section decides:
  - VHDX-META-002 -> C8 (a locator present with HasParent); VHDX-META-027 -> C1/K3 `unobserved` (an orphan locator on a non-differencing file: the text asks for a locator only when HasParent is set)
  - VHDX-PLOC-001 -> C1; VHDX-PLOC-002 -> C8 (relative_path only); VHDX-PLOC-003 -> C8 (volume_path only); VHDX-PLOC-004 -> C8 (absolute_win32_path only); VHDX-PLOC-005, VHDX-PLOC-034 -> C8 (several keys, order of attempt)
  - VHDX-PLOC-006 -> C5 (catalog reads-as-valid; see Disagreements); VHDX-PLOC-031 -> C6 (match on either field)
  - VHDX-PLOC-007 -> C8 `unobserved` (no path resolves); VHDX-PLOC-008, VHDX-PLOC-009, VHDX-PLOC-014 -> C10
  - VHDX-PLOC-010 -> C6 (lowercase); VHDX-PLOC-011 -> C6 (see Disagreements)
  - VHDX-PLOC-012 -> C4 (unordered entries and strings)
  - VHDX-PLOC-018, VHDX-PLOC-019, VHDX-PLOC-021, VHDX-PLOC-025, VHDX-PLOC-026, VHDX-PLOC-027, VHDX-PLOC-028, VHDX-PLOC-029, VHDX-PLOC-040, VHDX-PLOC-042 -> C11 `unobserved`
  - VHDX-PLOC-023, VHDX-PLOC-033 -> C8 (relative_path stale: the next key in order is tried: volume_path, then absolute path)
  - VHDX-PLOC-024 -> C6 + C8 (the DataWriteGuid mismatch of the file found by relative_path; whether the next path is then tried is `unobserved`)
  - VHDX-PLOC-032 -> C8 (the first path in order that resolves is used)
  - VHDX-PLOC-041 -> C2 (reads-as-valid; through v1.00 only)
  - VHDX-INV-DIFF-002, VHDX-INV-DIFF-003, VHDX-INV-DIFF-015, VHDX-INV-DIFF-016, VHDX-INV-DIFF-018 -> C3 `unobserved`
  - VHDX-INV-DIFF-004, VHDX-INV-DIFF-005 -> C4 `unobserved`; VHDX-INV-DIFF-006 -> C6 (a parent_linkage entry is required) `unobserved`; VHDX-INV-DIFF-007 -> C5 `unobserved`
  - VHDX-INV-DIFF-008 -> C6 `unobserved`; VHDX-INV-DIFF-009 -> C6 (mismatch: parent not accepted; code `unobserved`); VHDX-INV-DIFF-010 -> C8 `unobserved`
  - VHDX-INV-DIFF-011, VHDX-INV-DIFF-012, VHDX-INV-DIFF-019 -> C10 `unobserved`; VHDX-INV-DIFF-013 -> C1 `unobserved`; VHDX-INV-DIFF-017 -> C6 `unobserved`

## Differencing reads and chains (1.3, 2.5.1.1, 2.6.2.4)
- Branches:
  - D1 a read is satisfied from the latest child; if the block (or the sector, for PARTIALLY_PRESENT with bit 0) is not in the child, the walk goes to the parent, and so on to the base [ms-vhdx:ms-vhdx.txt:113, 404, 438]
  - D2 the walk stops at the first ancestor that holds the data: states ZERO (zeros), FULLY_PRESENT (own contents), PARTIALLY_PRESENT with bit 1, and UNDEFINED/UNMAPPED (per S3/S5)
    do not go to the parent; only NOT_PRESENT and a clear bitmap bit go on [ms-vhdx:ms-vhdx.txt:404, 419, 433, 438]
  - D3 chain members may be fixed, dynamic or differencing; the parent "can be any of the mentioned virtual hard disk types" [ms-vhdx:ms-vhdx.txt:113]
  - D4 each file has its own BlockSize, VirtualDiskSize and PhysicalSectorSize; only LogicalSectorSize must match (K9); no sentence ties block sizes or disk sizes of child and parent together `unobserved`
    [ms-vhdx:ms-vhdx.txt:360, 533]
  - D5 opening a child opens its parent: the parent's header DataWriteGuid is checked (C6) and the parent's own log is replayed on its open (L1) [ms-vhdx:ms-vhdx.txt:345, 576]; a parent opened for a read-only child chain
    is opened read-only below RWDepth (O6)
  - D6 parent unreachable (no path resolves), parent not a VHDX, middle disk missing or damaged -> the open of the chain fails, unless NO_PARENTS or CUSTOM_DIFF_CHAIN is used (O5); error code `unobserved`
  - D7 a cycle in the parent chain -> no sentence `unobserved`
  - D8 LeaveBlockAllocated is ignored with HasParent (K2) [ms-vhdx:ms-vhdx.txt:512-513]
  - D9 MergeVirtualDisk changes the parent and invalidates other children: "any other differencing disks dependent on that parent will no longer be valid" [sdk-api:sdk-api-src/content/virtdisk/nf-virtdisk-mergevirtualdisk.md:93]
- Records whose `expected` this section decides:
  - VHDX-DIFF-001 -> C6; VHDX-DIFF-002, VHDX-DIFF-039, VHDX-DIFF-043 -> D1 / D3 (chains of three and four; ends at a base with no NOT_PRESENT blocks)
  - VHDX-DIFF-005 -> D1 (NOT_PRESENT goes to the parent); VHDX-DIFF-006 -> D1 (bitmap per sector); VHDX-DIFF-007 -> S6 (sector bitmap not inspected)
  - VHDX-DIFF-008, VHDX-DIFF-042 -> D2 (ZERO zeros, UNDEFINED/UNMAPPED per S3/S5; the read stops at the middle disk)
  - VHDX-DIFF-019, VHDX-DIFF-023, VHDX-DIFF-024, VHDX-DIFF-033, VHDX-DIFF-034 -> D4 `unobserved`
  - VHDX-DIFF-025, VHDX-DIFF-044 -> M8 / B6 (chunk ratio from 4096-byte sectors; second sector bitmap block found through the interleaved BAT)
  - VHDX-DIFF-028, VHDX-DIFF-029, VHDX-DIFF-036 -> D6 `unobserved`
  - VHDX-DIFF-030, VHDX-DIFF-031 -> D5 (parent log replayed on its open; in a read-only chain replay is in memory, L3); outcome `unobserved`
  - VHDX-DIFF-035 -> D3 `unobserved` (fixed parent)
  - VHDX-DIFF-037 -> D1 (reads-as-valid: nearest ancestor holding the block wins; agrees)
  - VHDX-DIFF-040 -> D8
  - VHDX-DIFF-041 -> D1 / S7 (middle PARTIALLY_PRESENT: bitmap decides, clear bits fall through)
  - VHDX-INV-DIFF-014 -> D7 `unobserved`

## Appendix A footnotes (Windows behaviour notes), each with its branch
- <1> 2.2.2 header placement, 64 KB sector size limit -> branch H10.
- <2> 2.2.2 DataWriteGuid "used in the integrity validation of a differential VHDX chain" -> branches H8, C6.
- <3> 2.3.1 log entry alignment, replay from 4 KB or smaller alignment, copy and expand on a large-sector host -> branch L5.
- <4> 2.3.2 LogGuid match necessary in addition to sequence numbers -> branch L7.
- <5> 2.3.3 read-only open or read-only media: no reads from the disk without replaying the log in memory -> branches L3, P9.
- <6> fixed file: NOT_PRESENT accepted, never transitioned to -> branch S1.
- <7> UNDEFINED sector stability -> branch S3. <8> ZERO sector stability -> branch S4. <9> UNMAPPED sector stability -> branch S5. <10> UNDEFINED read behaviour sector stability -> branch S3.
- <11> UNMAPPED reads: returning earlier data can leak private data -> branch S5.
- <12> parent_linkage and parent_linkage2 exist so links survive a merge; store the new GUID in the parent identifier first, then update the parent's write GUID -> branch C5, C7.
- Section 5 text: SHOULD / SHOULD NOT are product behaviour, MAY is not [ms-vhdx:ms-vhdx.txt:602]. The SHOULD sentences and the product's reading: header update twice (H9, follows); DataWriteGuid not updated until a content-affecting
  operation (line 207, follows); FlushedFileOffset largest and LastFileOffset smallest (P7, follows); parent inspected for NOT_PRESENT in a differencing file (S2, follows); parsers return the block contents for FULLY_PRESENT (S6, follows);
  zero-length metadata item considered present but empty (T4, follows); IsUser false items not queryable (T6, follows); LeaveBlockAllocated blocks not moved to NOT_PRESENT (K2, follows). MAY: the reserved space after the last region table entry set to zero (Y3, the product does not).

## Disagreements with the catalog
- VHDX-HEADER-017: record says the reader accepts a file whose two valid headers are byte-identical with equal SequenceNumber and uses the header at 64 KB ; source says a header is current only if it is the only valid header or its SequenceNumber is greater, and with no current header the file is corrupt, with no exception for identical bytes [ms-vhdx:ms-vhdx.txt:195]. The Disk2vhd form is therefore not accepted by the letter of the text; `rules.md` section 1 (user, 2026-12-08) says the reader accepts it, backed by qemu (qemu:block/vhdx.c:494-497), not by the specification.
- VHDX-INV-LAYOUT-004: record frames equal SequenceNumbers as breaking only when the content differs ; source gives no exception for identical content (same sentence, [ms-vhdx:ms-vhdx.txt:195]): equal numbers leave no current header whatever the bytes.
- VHDX-INV-LAYOUT-100: record says the reader refuses the attach when the region table lacks the metadata region or the BAT ; source says only that Required == 1 for an unrecognised region must refuse [ms-vhdx:ms-vhdx.txt:151, 242]; no sentence states what happens when a known required region is absent from the table (Table 7 gives IsRequired True only [ms-vhdx:ms-vhdx.txt:248-249]). The refusal rests on qemu, not on a rule.
- VHDX-INV-LAYOUT-103: record says refuses-attach for a known GUID written in the wrong byte order ; source: the entry is an unrecognised GUID, so with Required == 1 it must refuse [ms-vhdx:ms-vhdx.txt:242] (agrees), but with Required == 0 it is an unknown region that is simply kept [ms-vhdx:ms-vhdx.txt:151] and the missing known region falls under the unstated case of INV-LAYOUT-100. The "or missing BAT" half is not a rule.
- VHDX-INV-LOG-011, VHDX-INV-LOG-024, VHDX-INV-LOG-044, VHDX-INV-META-045, VHDX-INV-LAYOUT-019: record says `refuses-attach` or `refuse-mount` ; source says "MUST fail to open / load" [ms-vhdx:ms-vhdx.txt:355, 242, 493]. Agrees on the refusal. The surface (open, attach, mount) and the error code are not stated; they stay `unobserved`.
- VHDX-PLOC-006: record says reads-as-valid with parent_linkage2 beside parent_linkage ; source: "parent_linkage2 can't be present" [ms-vhdx:ms-vhdx.txt:576] against Table 25 and footnote 12 that define it [ms-vhdx:ms-vhdx.txt:572, 614]. The text contradicts itself (rules.md addendum 1: both readings in notes); under the first reading the record's `expected` is contradicted.
- VHDX-PLOC-011: record says reads-as-valid for an uppercase braced GUID in parent_linkage ; source says the value "is encoded as a lowercase string" [ms-vhdx:ms-vhdx.txt:576], yet the same sentence's example is uppercase, and no sentence states whether the DataWriteGuid comparison is case sensitive. The accept is not given by a rule.
- Reserved groups read-as-valid (VHDX-BAT-071, VHDX-IDENT-006, VHDX-LAYOUT-006, VHDX-LOG-123, VHDX-LOG-124, VHDX-META-038, VHDX-META-039, VHDX-PARAM-029, VHDX-PLOC-041; the header, region table header and header Reserved groups say "ignored" in 8.0 lines 203 and 227, so VHDX-HEADER-011 and VHDX-REGION-006 are not in this list): 8.0 says only "MUST be set to 0" and gives no read rule [ms-vhdx:ms-vhdx.txt:166, 294, 310, 383, 474, 494, 514, 553]; the accept comes from the v1.00 Reserved definition [ms-vhdx:vhdx-format-spec-v1.00.txt:127@v1.00] and `rules.md` section 3. Not a contradiction, a dependence on the older revision: if a later revision's text were read alone these would be `unobserved`.
- VHDX-LOG-032 and VHDX-LOG-101 (reads-as-valid): consistent with the absence of any refusal rule for the log's size or placement (V6) but no sentence states acceptance; `unobserved` in the strict reading.
- No other record's `expected` contradicts a MUST sentence. All `unobserved` expectations stay `unobserved`.

## Forms no record covers
- Replay after a read-only open leaves the file unchanged (L3, P9): the records' `reader_parameters` mention it in notes only; no record has a read-only open as its own form. Nearest: VHDX-LOG-003, VHDX-DIFF-031.
- Log entry alignment smaller than 4 KB ("alignment or smaller", footnote 3, L5): EntryLength and Tail must be multiples of 4 KB so no smaller form exists; nearest VHDX-LOG-017, VHDX-INV-LOG-003.
- Unknown metadata item with IsUser set and IsRequired set (T7 applies to any item): VHDX-INV-META-045 reasons about system items; nearest VHDX-META-008, VHDX-USERMETA-001.
- Known region table entry for the BAT or metadata with Required 0 AND the other region missing: nearest VHDX-REGION-014, VHDX-INV-LAYOUT-100.
- A chain whose parent is opened read-only below RWDepth (O6) or opened with NO_PARENTS (O5) to repair a broken link: nearest VHDX-DIFF-028, VHDX-DIFF-036 (they cover only the missing-parent form).
- Sector bitmap block PRESENT in a fixed or dynamic file (M4 second half): VHDX-INV-BAT-008 states "all NOT_PRESENT"; the PRESENT form is its break; no case beyond it.
- Differencing disk with HasParent set and a parent locator whose LocatorType is the VHDX type but KeyValueCount is 0 (C3, C8 with no entries): nearest VHDX-INV-DIFF-010, VHDX-INV-DIFF-015.
- Stale parent paths rewritten after a successful chain open (C9): a writer-side effect on a read-write open; nearest VHDX-PLOC-007, VHDX-PLOC-023.

## Corrections (round 2 re-review)
- line 491-492 (D2): "the walk stops at the first ancestor that holds the data ... UNDEFINED/UNMAPPED (per S3/S5) do not go to the parent; only NOT_PRESENT and a clear bitmap bit go on" -> the walk stops at the first ancestor whose entry is ZERO (zeros, MUST), FULLY_PRESENT (own contents, bitmap not inspected) or PARTIALLY_PRESENT with the bitmap bit set; NOT_PRESENT and a clear bit go to the parent; for UNDEFINED and UNMAPPED the result is one of the permitted outcomes of S3 / S5 (arbitrary data, zeros or earlier contents; UNMAPPED zeros or earlier contents) and whether a differencing reader consults the parent is `unobserved` (no sentence says it does or does not) [ms-vhdx:ms-vhdx.txt:404 NOT_PRESENT parent SHOULD be inspected; ms-vhdx:ms-vhdx.txt:406-415 UNDEFINED; ms-vhdx:ms-vhdx.txt:419 ZERO MUST return zeros; ms-vhdx:ms-vhdx.txt:420-428 UNMAPPED; ms-vhdx:ms-vhdx.txt:433 FULLY_PRESENT bitmap not inspected; ms-vhdx:ms-vhdx.txt:438 PARTIALLY_PRESENT parent only for a clear bit]
- line 505: "VHDX-DIFF-008, VHDX-DIFF-042 -> D2 (ZERO zeros, UNDEFINED/UNMAPPED per S3/S5; the read stops at the middle disk)" -> "VHDX-DIFF-008, VHDX-DIFF-042 -> D2 (ZERO zeros, the read stops at the middle disk; UNDEFINED/UNMAPPED per S3/S5, fall-through to the parent `unobserved`)" [ms-vhdx:ms-vhdx.txt:404-428]
