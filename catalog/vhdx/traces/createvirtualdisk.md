# Trace: Virtual Disk API (virtdisk) as used by the vhdx catalog builds
Sources: sdk-api@656e9656 (sdk-api-src/content/virtdisk), windows-sdk-virtdisk@10.0.26100.9457 (virtdisk.h), ms-vhdx@8.0 (ms-vhdx.txt).
Kind: documented (closed writer `Windows virtual disk stack`: every claim is `documented` with a pointer, or `unobserved`).

Pointer shorthand used below (all in the form check-citations.py accepts):
- `CVD` = `sdk-api:sdk-api-src/content/virtdisk/nf-virtdisk-createvirtualdisk.md`
- `CVDP` = `sdk-api:sdk-api-src/content/virtdisk/ns-virtdisk-create_virtual_disk_parameters.md`
- `CVDF` = `sdk-api:sdk-api-src/content/virtdisk/ne-virtdisk-create_virtual_disk_flag.md`
- `CVDV` = `sdk-api:sdk-api-src/content/virtdisk/ne-virtdisk-create_virtual_disk_version.md`
- `H` = `windows-sdk-virtdisk:virtdisk.h`
- `SPEC` = `ms-vhdx:ms-vhdx.txt` (revision 8.0)
(The shorthand is for reading only; each claim line below spells the full pointer out in the form `<source>:<path>:<line>`.)

Summary of findings that change a build (details in the sections):
1. `CreateVirtualDisk` with a `ParentPath` requires `MaximumSize` 0 (the size comes from the parent). A differencing build that gives a
   size is refused or at least outside the documented rule. `sdk-api:sdk-api-src/content/virtdisk/ns-virtdisk-create_virtual_disk_parameters.md:217`
2. The documents do not say that `SetVirtualDiskMetadata` writes `IsUser` = 1 items, nor which `IsVirtualDisk`/`IsRequired` it writes,
   nor whether a system item GUID (VHDX-USERMETA-007) is refused: `unobserved`. The API pages never mention `IsUser`.
3. The documents give no default metadata region size, so the 1 MB item of VHDX-USERMETA-006 and the 1,024 items of VHDX-USERMETA-004
   cannot be shown to fit in a fresh file: `unobserved`; bounds from MS-VHDX are in the base layouts.
4. Documentation and header disagree on `CREATE_VIRTUAL_DISK_PARAMETERS_DEFAULT_SECTOR_SIZE` (page: 0x200, header: 0), on the versions and
   flags `CreateVirtualDisk`/`OpenVirtualDisk`/`AttachVirtualDisk` accept (pages: 1 and 2 only, flags up to a stated bit; header: versions 3-4
   and many more flags), and the VHDX block-size rule (page: multiple of 1 MB from 1 to 256 MB; MS-VHDX: power of 2 from 1 MB to 256 MB).
5. The default block size the documents state is 2 MB (page and header comment, both from the VHD era); what the stack writes for a VHDX is
   `unobserved`.

---------------------------------------------------------------------------------------------------------------------------------

## CreateVirtualDisk (entry point, all versions)
- Path: `CreateVirtualDisk(VirtualStorageType, Path, VirtualDiskAccessMask, SecurityDescriptor, Flags, ProviderSpecificFlags, Parameters,
  Overlapped, Handle)` creates the file at `Path`, "either using default parameters or using an existing virtual disk or physical disk";
  `VirtualStorageType.DeviceId` selects the format (VHDX = 3, vendor Microsoft EC984AEC-A0F9-47e9-901F-71415A66345B).
  The steps inside the stack (which structure is written first, whether the file is written as a blank file then opened with
  `OPEN_VIRTUAL_DISK_FLAG_BLANK_FILE`, the log used) are `unobserved`.
  - sdk-api:sdk-api-src/content/virtdisk/nf-virtdisk-createvirtualdisk.md:53 CreateVirtualDisk description
  - sdk-api:sdk-api-src/content/virtdisk/nf-virtdisk-createvirtualdisk.md:58 VirtualStorageType
  - sdk-api:sdk-api-src/content/virtdisk/ns-virtdisk-virtual_storage_type.md:107 VIRTUAL_STORAGE_TYPE_DEVICE_VHDX
  - sdk-api:sdk-api-src/content/virtdisk/ns-virtdisk-virtual_storage_type.md:127 VIRTUAL_STORAGE_TYPE_VENDOR_MICROSOFT
  - windows-sdk-virtdisk:virtdisk.h:50 VIRTUAL_STORAGE_TYPE
  - windows-sdk-virtdisk:virtdisk.h:68 VIRTUAL_STORAGE_TYPE_DEVICE_VHDX
  - windows-sdk-virtdisk:virtdisk.h:397 CreateVirtualDisk declaration
  - windows-sdk-virtdisk:virtdisk.h:200 OPEN_VIRTUAL_DISK_FLAG_BLANK_FILE comment (backing store is an empty file; no verification)
- Guards (documented refusals, all `ERROR_INVALID_PARAMETER` per the page; the page says "may be due to any of"):
  - `VirtualStorageType` NULL; `Parameters` NULL. sdk-api:sdk-api-src/content/virtdisk/nf-virtdisk-createvirtualdisk.md:123
  - `Parameters.Version` not `CREATE_VIRTUAL_DISK_VERSION_1` or `_2`. sdk-api:sdk-api-src/content/virtdisk/nf-virtdisk-createvirtualdisk.md:125
    (header defines versions 3 and 4 too: windows-sdk-virtdisk:virtdisk.h:241; the struct page says they are "intended for internal use":
    sdk-api:sdk-api-src/content/virtdisk/ns-virtdisk-create_virtual_disk_parameters.md:314)
  - `Version` = 2 and `VirtualDiskAccessMask` != `VIRTUAL_DISK_ACCESS_NONE` (0). So with Version2 the mask must be 0.
    sdk-api:sdk-api-src/content/virtdisk/nf-virtdisk-createvirtualdisk.md:128
    sdk-api:sdk-api-src/content/virtdisk/nf-virtdisk-createvirtualdisk.md:69
    sdk-api:sdk-api-src/content/virtdisk/ne-virtdisk-virtual_disk_access_mask~r1.md:49
  - `BlockSizeInBytes` not 0, 0x80000 or 0x200000. (This sentence is the Version1 list; the Version2 field text for VHDX differs, see
    the block-size line below.) sdk-api:sdk-api-src/content/virtdisk/nf-virtdisk-createvirtualdisk.md:132
  - `MaximumSize` < 3 MB. sdk-api:sdk-api-src/content/virtdisk/nf-virtdisk-createvirtualdisk.md:135
  - `MaximumSize` not aligned with `SectorSizeInBytes`. sdk-api:sdk-api-src/content/virtdisk/nf-virtdisk-createvirtualdisk.md:137
  - `VirtualDiskAccessMask & ~VIRTUAL_DISK_ACCESS_ALL`. sdk-api:sdk-api-src/content/virtdisk/nf-virtdisk-createvirtualdisk.md:139
  - `Flags` larger than `CREATE_VIRTUAL_DISK_FLAG_FULL_PHYSICAL_ALLOCATION` (0x1). This contradicts the flag enumeration, which documents
    0x2 and 0x4 (and the header 0x8 to 0x400); the page is stale for flags above 0x1.
    sdk-api:sdk-api-src/content/virtdisk/nf-virtdisk-createvirtualdisk.md:141
    sdk-api:sdk-api-src/content/virtdisk/ne-virtdisk-create_virtual_disk_flag.md:68
  - The host volume "cannot be compressed or EFS encrypted". sdk-api:sdk-api-src/content/virtdisk/nf-virtdisk-createvirtualdisk.md:144
    (later flag `CREATE_VIRTUAL_DISK_FLAG_SUPPORT_COMPRESSED_VOLUMES` 0x200: windows-sdk-virtdisk:virtdisk.h:379)
  - Other guards (path exists, path on a network share, required privileges): `unobserved` for CreateVirtualDisk. (OpenVirtualDisk page lists
    local-network-share refusal: sdk-api:sdk-api-src/content/virtdisk/nf-virtdisk-openvirtualdisk.md:125)
- Defaults:
  - `SecurityDescriptor` NULL: the parent directory's descriptor is used. sdk-api:sdk-api-src/content/virtdisk/nf-virtdisk-createvirtualdisk.md:77
  - `UniqueId` 0: "a unique identifier is created by the system". sdk-api:sdk-api-src/content/virtdisk/ns-virtdisk-create_virtual_disk_parameters.md:208
    Which VHDX field carries `UniqueId` (Virtual Disk ID item, a header GUID, both): `unobserved`.
  - Block size 0 and sector size 0: see the per-field lines below.
- Writes: "creates a virtual hard disk (VHD) image file". Which structures at which offsets: `unobserved` (see Base layouts for the bounds).
  The glossary example says a dynamic disk's file is "initially, around 2 MB" for a 2-GB disk. ms-vhdx:ms-vhdx.txt:112 Dynamic Virtual Hard Disk
- Parameter rules: next sections.
- Unobserved: every byte the stack writes; error codes for refusals not listed above; whether the call fails when `Path` exists.

## CreateVirtualDisk: CREATE_VIRTUAL_DISK_PARAMETERS versions 1 to 4
- Path: `Parameters.Version` selects the union member. sdk-api:sdk-api-src/content/virtdisk/ns-virtdisk-create_virtual_disk_parameters.md:63
- Fields per version (header layout, in order):
  - Version1: `UniqueId`, `MaximumSize`, `BlockSizeInBytes`, `SectorSizeInBytes`, `ParentPath`, `SourcePath`.
    windows-sdk-virtdisk:virtdisk.h:252 Version1
  - Version2: Version1's fields with `PhysicalSectorSizeInBytes` after `SectorSizeInBytes`, then after `SourcePath`: `OpenFlags`
    (OPEN_VIRTUAL_DISK_FLAG), `ParentVirtualStorageType`, `SourceVirtualStorageType`, `ResiliencyGuid`.
    windows-sdk-virtdisk:virtdisk.h:262 Version2
    sdk-api:sdk-api-src/content/virtdisk/ns-virtdisk-create_virtual_disk_parameters.md:331 Version2 syntax
  - Version3: Version2 plus `SourceLimitPath` (PCWSTR), `BackingStorageType`. windows-sdk-virtdisk:virtdisk.h:277 Version3
  - Version4: Version3 plus `PmemAddressAbstractionType` (GUID), `DataAlignment` (ULONGLONG). windows-sdk-virtdisk:virtdisk.h:294 Version4
  - Documentation covers versions 1 and 2 only; 3 and 4 are "intended for internal use".
    sdk-api:sdk-api-src/content/virtdisk/ns-virtdisk-create_virtual_disk_parameters.md:314
- Windows version: Version 1 Windows 7 / Server 2008 R2 (page header); Version 2 "not supported until Windows 8 and Windows Server 2012".
  sdk-api:sdk-api-src/content/virtdisk/ns-virtdisk-create_virtual_disk_parameters.md:206
  sdk-api:sdk-api-src/content/virtdisk/ne-virtdisk-create_virtual_disk_version.md:74
  Versions 3 and 4: the Windows version is `unobserved` (header gives no `#if` around them: the whole API block is guarded only by
  `WINVER >= _WIN32_WINNT_WIN7`, windows-sdk-virtdisk:virtdisk.h:31).
- Guards: `CREATE_VIRTUAL_DISK_VERSION_UNSPECIFIED` (0) "Not supported". sdk-api:sdk-api-src/content/virtdisk/ne-virtdisk-create_virtual_disk_version.md:62
  Version != 1 or 2 refused (above).
- Unobserved: whether Version1 may be used with `VIRTUAL_STORAGE_TYPE_DEVICE_VHDX` (the pages state no refusal and no restriction; Version1 text
  limits `SectorSizeInBytes` to 512 and blocks to 0/512 KB/2 MB, which would make a Version1 VHDX 512-sector with a 512 KB or 2 MB block).
  Whether Version3/4 with VHDX are accepted or what they add on disk.
- A version field "not allowed with a VirtualStorageType": the only version-related refusal the documents state is Version 2 with a nonzero
  access mask (above). Nothing in the documents states that a Version/DeviceId combination is refused.

## CreateVirtualDisk: MaximumSize
- Guards: Version1 and Version2 text: "Must be a multiple of 512"; "If a `ParentPath` is specified, this value must be zero"; with a
  `SourcePath`, zero means "the size of the source virtual disk", otherwise "greater than or equal to the size of the source disk";
  less than 3 MB refused; not aligned with `SectorSizeInBytes` refused (so for a 4096 sector size a multiple of 4096).
  sdk-api:sdk-api-src/content/virtdisk/ns-virtdisk-create_virtual_disk_parameters.md:107 Version1.MaximumSize
  sdk-api:sdk-api-src/content/virtdisk/ns-virtdisk-create_virtual_disk_parameters.md:213 Version2.MaximumSize
  sdk-api:sdk-api-src/content/virtdisk/nf-virtdisk-createvirtualdisk.md:135 less than 3 MB
  sdk-api:sdk-api-src/content/virtdisk/nf-virtdisk-createvirtualdisk.md:137 alignment with SectorSizeInBytes
- Defaults: with `ParentPath`, size taken from the parent (implied by "must be zero"; the pages do not say "size of the parent" in words).
  With `SourcePath`, from the source (documented).
- Writes: the Virtual Disk Size item (VirtualDiskSize, 8 bytes) = the size. MS-VHDX: "multiple of the LogicalSectorSize ... at most 64 TB".
  The item receiving it, and the BAT sized to it, are `unobserved` for the writer.
  ms-vhdx:ms-vhdx.txt:520 VirtualDiskSize
  ms-vhdx:ms-vhdx.txt:370 BAT region large enough for the size
- Parameter rules: ParentPath => MaximumSize 0 (hard rule, stated "must"). Upper limit 64 TB (spec); the API's own upper limit: `unobserved`.
  Catalog impact: any differencing build that sets a size (for example `New-VHD -Differencing -SizeBytes`, outside this unit) is a
  different parameter path; with `CreateVirtualDisk` it is outside the documented rule.
- Unobserved: behaviour for a size not a multiple of the block size (the spec does not require a multiple; payload block count is
  Ceil(size/BlockSize), ms-vhdx:ms-vhdx.txt:372).

## CreateVirtualDisk: BlockSizeInBytes
- Guards (the two pages disagree for VHDX):
  - Version1 text and the invalid-parameter list: only 0, 524288 (0x80000), 2097152 (0x200000).
    sdk-api:sdk-api-src/content/virtdisk/ns-virtdisk-create_virtual_disk_parameters.md:117 Version1.BlockSizeInBytes
    sdk-api:sdk-api-src/content/virtdisk/nf-virtdisk-createvirtualdisk.md:132
  - Version2 text: "For VHDX this must be a multiple of 1 MB between 1 and 256 MB. For VHD 1 this must be set to one of" 0, 0x80000, 0x200000;
    0 = default 2 MB and "the only supported value for fixed VHD 1 virtual disks"; 0x80000 and 0x200000 "not supported on fixed VHD 1".
    sdk-api:sdk-api-src/content/virtdisk/ns-virtdisk-create_virtual_disk_parameters.md:223 Version2.BlockSizeInBytes
  - The VHDX file's own rule: at least 1 MB, at most 256 MB, "MUST be a power of 2". So a multiple of 1 MB that is not a power of two
    (3 MB, 6 MB) is allowed by the API page and forbidden by the file format: the stack's behaviour for it is `unobserved`.
    ms-vhdx:ms-vhdx.txt:511 BlockSize
  - Block size 0x80000 (512 KB) is below the VHDX minimum of 1 MB: with a VHDX target it is refused by the Version2 text ("multiple of 1 MB")
    but allowed by the invalid-parameter list: `unobserved`.
- Defaults: 0 means "implementation defaults": header: "Fixed VHDs: 0 is the only valid value since block size is N/A. Dynamic VHDs: The
  default block size will be used (2 MB, subject to change). Differencing VHDs: 0 causes the parent VHD's block size to be used."
  windows-sdk-virtdisk:virtdisk.h:224 default block size comment
  windows-sdk-virtdisk:virtdisk.h:230 CREATE_VIRTUAL_DISK_PARAMETERS_DEFAULT_BLOCK_SIZE
  The pages call the default 2 MB. Whether a VHDX dynamic file gets 2 MB or another value: `unobserved` (the documents' "2 MB" is the VHD
  default; the header says "subject to change").
- Parameter rules: a nonzero block size with `ParentPath`: the page states no refusal; header says 0 means parent's block size;
  MS-VHDX does not require parent and child block sizes to be equal. A differencing file with another block size than its parent:
  `unobserved` (documented neither allowed nor refused). (New-VHD's differencing parameter set lists -BlockSizeBytes, so some path allows it:
  learn-snapshots:powershell__module__hyper-v__new-vhd.txt:41 New-VHD differencing syntax)
- Writes: File Parameters item BlockSize (4 bytes). ms-vhdx:ms-vhdx.txt:509 BlockSize

## CreateVirtualDisk: SectorSizeInBytes (logical) and PhysicalSectorSizeInBytes
- Guards: Version1 "Must be set to 512". Version2: "For VHDX must be set to 512 (0x200) or 4096 (0x1000). For VHD 1 must be set to 512."
  sdk-api:sdk-api-src/content/virtdisk/ns-virtdisk-create_virtual_disk_parameters.md:162 Version1.SectorSizeInBytes
  sdk-api:sdk-api-src/content/virtdisk/ns-virtdisk-create_virtual_disk_parameters.md:270 Version2.SectorSizeInBytes
  `MaximumSize` must be aligned with it (above). A value other than 512 and 4096 for VHDX: refused per the Version2 text (error code
  `unobserved`).
- Defaults: the page says `CREATE_VIRTUAL_DISK_PARAMETERS_DEFAULT_SECTOR_SIZE` is 0x200 and "the default and only allowable size" (Version1
  table); the header defines the constant as 0 and comments "Default logical sector size is 512B". So 0 is documented as meaning 512 (header)
  and the page's 0x200 is a value, not 0. Either way 0 and 512 give a 512 logical sector size.
  sdk-api:sdk-api-src/content/virtdisk/ns-virtdisk-create_virtual_disk_parameters.md:172 DEFAULT_SECTOR_SIZE (0x200)
  windows-sdk-virtdisk:virtdisk.h:232 default logical sector size is 512B
  windows-sdk-virtdisk:virtdisk.h:233 CREATE_VIRTUAL_DISK_PARAMETERS_DEFAULT_SECTOR_SIZE 0
- `PhysicalSectorSizeInBytes` (Version2 and up): the field has no description in the page. Allowed values per the file format: 512 or 4,096.
  Default when 0: `unobserved` (the pages do not say; plausibly equal to the logical size or 4096). Whether a physical size smaller than the
  logical size (512 physical with 4096 logical) is refused by the API: `unobserved`; the spec does not forbid it.
  sdk-api:sdk-api-src/content/virtdisk/ns-virtdisk-create_virtual_disk_parameters.md:275 Version2.PhysicalSectorSizeInBytes (empty)
  ms-vhdx:ms-vhdx.txt:538 PhysicalSectorSize
- Differencing: the spec requires parent and child to have the same logical sector size. Header: sector size 0 = 512, so a 4096 parent with
  `SectorSizeInBytes` 0: result `unobserved` (refused, or taken from the parent). ms-vhdx:ms-vhdx.txt:533 LogicalSectorSize
- Writes: Logical Sector Size item (4 bytes) and Physical Sector Size item (4 bytes), both `IsVirtualDisk` = True per the known-items table
  (so a fork copies them). ms-vhdx:ms-vhdx.txt:503 known items; ms-vhdx:ms-vhdx.txt:492 IsVirtualDisk
- Parameter rules: logical size changes the chunk ratio: Chunk Ratio = (2^23 * LogicalSectorSize) / BlockSize. ms-vhdx:ms-vhdx.txt:364

## CreateVirtualDisk: ParentPath, SourcePath, ParentVirtualStorageType, SourceVirtualStorageType
- Guards: `ParentPath` "Optional fully qualified path to a parent virtual disk object"; if not NULL, `SourcePath` must be NULL, and the reverse
  (same sentence in both fields). `MaximumSize` must be 0 with `ParentPath`. Recommended combinations: differencing = FULL_PHYSICAL_ALLOCATION
  not set, `ParentPath` specified, `SourcePath` not; dynamic = flag not set, `ParentPath` not; fixed = flag set, `ParentPath` not.
  sdk-api:sdk-api-src/content/virtdisk/ns-virtdisk-create_virtual_disk_parameters.md:184 Version1.ParentPath
  sdk-api:sdk-api-src/content/virtdisk/ns-virtdisk-create_virtual_disk_parameters.md:277 Version2.ParentPath
  sdk-api:sdk-api-src/content/virtdisk/ns-virtdisk-create_virtual_disk_parameters.md:285 Version2.SourcePath
  sdk-api:sdk-api-src/content/virtdisk/nf-virtdisk-createvirtualdisk.md:146 recommended combinations
- "Fully qualified": a relative `ParentPath` is outside the documented rule; the stack's reaction is `unobserved`.
  sdk-api:sdk-api-src/content/virtdisk/ns-virtdisk-create_virtual_disk_parameters.md:186
- Path: the parent is opened as part of the create (a VHDX parent must exist and be valid; whether the parent is opened read-only: `unobserved`).
  `ParentVirtualStorageType` "describing the parent virtual disk specified in `ParentPath`" (Version2). When left zero (DeviceId 0 = UNKNOWN):
  `unobserved` (probably detected from the file). sdk-api:sdk-api-src/content/virtdisk/ns-virtdisk-create_virtual_disk_parameters.md:300
  A VHD parent for a VHDX child (a different parent type): the parameter exists to allow it; the VHDX parent-locator type then is not the
  VHDX locator type (ms-vhdx:ms-vhdx.txt:542 other types by other implementations): `unobserved`.
- Writes (documents): for a new differencing VHDX: File Parameters HasParent = 1; one parent locator item with the VHDX locator type
  B04AEFB7-D19E-4A81-B789-25B8E9445913; `parent_linkage` = the parent's header DataWriteGuid ("MUST populate", lowercase string with braces);
  at least one of `relative_path`, `volume_path`, `absolute_win32_path`. Which of the three the Windows stack writes for a local parent:
  `unobserved`. `parent_linkage2` is "can't be present" (the spec's text for creation; the two-reading problem is in its footnote 12).
  ms-vhdx:ms-vhdx.txt:513 HasParent
  ms-vhdx:ms-vhdx.txt:541 parent locator required when HasParent
  ms-vhdx:ms-vhdx.txt:567 VHDX locator type GUID
  ms-vhdx:ms-vhdx.txt:576 parent_linkage populated from parent DataWriteGuid
  ms-vhdx:ms-vhdx.txt:577 path keys
  ms-vhdx:ms-vhdx.txt:614 footnote 12
- `SourcePath`: block data copied from a virtual disk or a physical disk; this is the documented "conversion" mechanism between disk types.
  sdk-api:sdk-api-src/content/virtdisk/nf-virtdisk-createvirtualdisk.md:167 conversion via SourcePath
  The catalog's builds do not use it (Convert-VHD is the front end; not traced here).
- Parent state: spec says the parent's `DataWriteGuid` must be changed on every open before the first modification of user-visible data
  (including metadata, block data or disk size), and the child's `parent_linkage` takes the parent's value at creation. So after the child is
  created, any change to the parent's user-visible data (a read-write attach and a write, a metadata set, a resize) changes the parent's
  DataWriteGuid and breaks the linkage. A build for a child that must stay linked must leave the parent unmodified. Merge into the parent
  stores a new GUID in `parent_linkage` first (footnote 12).
  ms-vhdx:ms-vhdx.txt:197 DataWriteGuid
  ms-vhdx:ms-vhdx.txt:614 footnote 12
- Unobserved: which paths are written; whether creating the child opens the parent for write or touches its header; the child's DataWriteGuid
  and FileWriteGuid values; `parent_linkage` when the parent is fixed vs dynamic (same field, `unobserved` whether any difference).

## CreateVirtualDisk: flags (CREATE_VIRTUAL_DISK_FLAG)
| flag | value | documented effect | pointer |
|---|---|---|---|
| NONE | 0x0 | "system defaults are used" | sdk-api:sdk-api-src/content/virtdisk/ne-virtdisk-create_virtual_disk_flag.md:60 |
| FULL_PHYSICAL_ALLOCATION | 0x1 | "Pre-allocate all physical space necessary for the size of the virtual disk"; "used for the creation of a fixed VHD" | sdk-api:sdk-api-src/content/virtdisk/ne-virtdisk-create_virtual_disk_flag.md:64 ; sdk-api:sdk-api-src/content/virtdisk/ne-virtdisk-create_virtual_disk_flag.md:102 |
| PREVENT_WRITES_TO_SOURCE_DISK | 0x2 | applies to create from a source physical disk; "No effect for create from source VHD; no effect for create without SourcePath"; needs the source offline or read-only | sdk-api:sdk-api-src/content/virtdisk/ne-virtdisk-create_virtual_disk_flag.md:68 |
| DO_NOT_COPY_METADATA_FROM_PARENT | 0x4 | "Do not copy initial virtual disk metadata or block states from the parent VHD; useful if the parent is a stand-in file and the real parent will be explicitly set later" | sdk-api:sdk-api-src/content/virtdisk/ne-virtdisk-create_virtual_disk_flag.md:80 ; windows-sdk-virtdisk:virtdisk.h:339 |
| CREATE_BACKING_STORAGE | 0x8 | header comment only; page has no text | windows-sdk-virtdisk:virtdisk.h:342 |
| USE_CHANGE_TRACKING_SOURCE_LIMIT (alias USE_RCT_SOURCE_LIMIT) | 0x10 | `SourceLimitPath` is a change tracking ID | windows-sdk-virtdisk:virtdisk.h:349 ; windows-sdk-virtdisk:virtdisk.h:390 |
| PRESERVE_PARENT_CHANGE_TRACKING_STATE | 0x20 | child keeps the parent's change tracking when the parent has it | windows-sdk-virtdisk:virtdisk.h:356 |
| VHD_SET_USE_ORIGINAL_BACKING_STORAGE | 0x40 | VHD Set only | windows-sdk-virtdisk:virtdisk.h:363 |
| SPARSE_FILE | 0x80 | fixed disk on an underlying sparse file; "Only supported on file systems that support sparse VDLs" | windows-sdk-virtdisk:virtdisk.h:369 |
| PMEM_COMPATIBLE | 0x100 | backing store for a virtual persistent memory device | windows-sdk-virtdisk:virtdisk.h:374 |
| SUPPORT_COMPRESSED_VOLUMES | 0x200 | allow create on a compressed volume | windows-sdk-virtdisk:virtdisk.h:379 |
| SUPPORT_SPARSE_FILES_ANY_FS | 0x400 | companion to SPARSE_FILE | windows-sdk-virtdisk:virtdisk.h:386 |

- Combinations: FULL_PHYSICAL_ALLOCATION with `ParentPath` is outside the recommended combinations (differencing: flag "should not be specified"):
  refused or ignored: `unobserved`. DO_NOT_COPY_METADATA_FROM_PARENT needs a `ParentPath` to mean anything (stated as about the parent VHD);
  alone: `unobserved`. PREVENT_WRITES_TO_SOURCE_DISK without `SourcePath`: documented no effect.
  sdk-api:sdk-api-src/content/virtdisk/nf-virtdisk-createvirtualdisk.md:150 combinations
- Windows version: flags 0x1 to 0x4 are documented from Windows 7 (page header: Windows 7); 0x2 and 0x4 "not supported for opening ISO virtual
  disks until Windows 8" (ISO text, not VHDX). The later flags: `unobserved` (the pages list no versions; header has no `#if`).
  sdk-api:sdk-api-src/content/virtdisk/ne-virtdisk-create_virtual_disk_flag.md:77
- Fixed VHDX from the API: FULL_PHYSICAL_ALLOCATION. On disk a fixed VHDX has all BAT entries FULLY_PRESENT (6) ("default state for all blocks in a
  fixed VHDX type") and File Parameters LeaveBlockAllocated "intended to be used to create a fixed VHDX file that is fully provisioned". Whether the
  stack sets LeaveBlockAllocated = 1 for the flag: `unobserved`.
  ms-vhdx:ms-vhdx.txt:430 PAYLOAD_BLOCK_FULLY_PRESENT default for fixed
  ms-vhdx:ms-vhdx.txt:512 LeaveBlockAllocated
- Metadata copied from the parent without the flag: spec says that when forking, "all metadata items with [IsVirtualDisk] set in the existing VHDX
  file" are copied to the new file and items with the field clear are left (File Parameters, Parent Locator are IsVirtualDisk False; Virtual Disk
  Size, Virtual Disk ID, Logical and Physical Sector Size are True; user items copy only if their own IsVirtualDisk bit is set). So the child's
  size and sector sizes are the parent's by that rule; whether the child's Virtual Disk ID is the parent's or a new one: `unobserved`.
  ms-vhdx:ms-vhdx.txt:492 IsVirtualDisk fork and merge behaviour
  ms-vhdx:ms-vhdx.txt:499 known items table (IsVirtualDisk column)

## OpenVirtualDisk (as used by builds)
- Path: `OpenVirtualDisk(VirtualStorageType, Path, VirtualDiskAccessMask, Flags, Parameters, Handle)`; the handle feeds Attach, Set/Get/Delete/
  Enumerate metadata, Resize, Compact, Merge, SetVirtualDiskInformation. windows-sdk-virtdisk:virtdisk.h:208 OpenVirtualDisk
- Guards (ERROR_INVALID_PARAMETER): `VirtualStorageType` or `Path` NULL; access mask outside `VIRTUAL_DISK_ACCESS_ALL`; `Flags` other than
  NO_PARENTS (0x1) and BLANK_FILE (0x2) (stale: the header and flags page list up to 0x800); `Parameters.Version` not 1 or 2 (header has 3).
  sdk-api:sdk-api-src/content/virtdisk/nf-virtdisk-openvirtualdisk.md:111 invalid parameter list
  sdk-api:sdk-api-src/content/virtdisk/nf-virtdisk-openvirtualdisk.md:115 Flags mask
  sdk-api:sdk-api-src/content/virtdisk/ne-virtdisk-open_virtual_disk_flag.md:64 flags
  windows-sdk-virtdisk:virtdisk.h:152 OPEN_VIRTUAL_DISK_FLAG
  Failures: compressed host volume ERROR_UNSUPPORTED_COMPRESSION (618), EFS ERROR_FILE_ENCRYPTED (6002), local network share
  ERROR_FILE_SYSTEM_LIMITATION (665). sdk-api:sdk-api-src/content/virtdisk/nf-virtdisk-openvirtualdisk.md:120
- Defaults: `OPEN_VIRTUAL_DISK_PARAMETERS` Version1 `RWDepth`: 0 = no read/write at any depth; 1 (OPEN_VIRTUAL_DISK_RW_DEPTH_DEFAULT) = default; "number
  of merge levels plus one" for a merge. Version2: `GetInfoOnly`, `ReadOnly`, `ResiliencyGuid`.
  sdk-api:sdk-api-src/content/virtdisk/ns-virtdisk-open_virtual_disk_parameters.md:103 RWDepth
  sdk-api:sdk-api-src/content/virtdisk/ns-virtdisk-open_virtual_disk_parameters.md:157 GetInfoOnly and ReadOnly
  windows-sdk-virtdisk:virtdisk.h:74 OPEN_VIRTUAL_DISK_RW_DEPTH_DEFAULT
- Access mask values (header): NONE 0, ATTACH_RO 0x10000, ATTACH_RW 0x20000, DETACH 0x40000, GET_INFO 0x80000, CREATE 0x100000, METAOPS 0x200000,
  ALL 0x3f0000. METAOPS "perform offline meta-operations; caller must have READ|WRITE access to the image file, up to RWDepth if a differencing
  chain; the backing store is opened RW exclusive". windows-sdk-virtdisk:virtdisk.h:128 VIRTUAL_DISK_ACCESS_MASK
  sdk-api:sdk-api-src/content/virtdisk/ne-virtdisk-virtual_disk_access_mask~r1.md:104 METAOPS
- Windows version: Windows 7 (page header); Version2 parameters Windows 8; `CACHED_IO` and `CUSTOM_DIFF_CHAIN` flags Windows 8.
  sdk-api:sdk-api-src/content/virtdisk/ne-virtdisk-open_virtual_disk_flag.md:83
- Writes: opening alone: nothing documented. Spec: on every open that allows writes the headers MUST be updated before any other change
  (new FileWriteGuid at the first header update), and a read-only open or read-only media may skip the FileWriteGuid update.
  ms-vhdx:ms-vhdx.txt:206 on every open that allows writing
  ms-vhdx:ms-vhdx.txt:196 FileWriteGuid
- Unobserved: whether a METAOPS open (the access mask) alters the file before any operation; log replay at open (spec: MUST replay a valid log
  before use; read-only open must replay in memory: ms-vhdx:ms-vhdx.txt:607 footnote 5).

## AttachVirtualDisk, read-write and read-only
- Path: handle from OpenVirtualDisk; `AttachVirtualDisk(handle, SecurityDescriptor, Flags, ProviderSpecificFlags, Parameters, Overlapped)` "locating an
  appropriate VHD provider"; the disk then appears as a volume device. windows-sdk-virtdisk:virtdisk.h:499 AttachVirtualDisk
  sdk-api:sdk-api-src/content/virtdisk/nf-virtdisk-attachvirtualdisk.md:53 description
- Guards:
  - read-write attach requires a handle opened with `VIRTUAL_DISK_ACCESS_ATTACH_RW` (0x20000), caller READ|WRITE access to the file; read-only attach
    uses `VIRTUAL_DISK_ACCESS_ATTACH_RO` (0x10000). sdk-api:sdk-api-src/content/virtdisk/nf-virtdisk-attachvirtualdisk.md:131
    sdk-api:sdk-api-src/content/virtdisk/ne-virtdisk-virtual_disk_access_mask~r1.md:54
    sdk-api:sdk-api-src/content/virtdisk/ne-virtdisk-virtual_disk_access_mask~r1.md:67
  - the other handles on an already open disk must be limited to DETACH or GET_INFO access. sdk-api:sdk-api-src/content/virtdisk/ne-virtdisk-virtual_disk_access_mask~r1.md:72
  - ERROR_INVALID_PARAMETER: handle not from OpenVirtualDisk; `Flags` larger than 0x020 (stale: header lists up to 0x400); `Parameters.Version` not
    ATTACH_VIRTUAL_DISK_VERSION_1 (header has Version2 with RestrictedOffset and RestrictedLength). sdk-api:sdk-api-src/content/virtdisk/nf-virtdisk-attachvirtualdisk.md:112
    windows-sdk-virtdisk:virtdisk.h:418 ATTACH_VIRTUAL_DISK_VERSION
  - fails if no provider, the image file is not valid, the image is already attached, or the caller lacks `SE_MANAGE_VOLUME_PRIVILEGE`
    (needs elevation; this unit does not run it). sdk-api:sdk-api-src/content/virtdisk/nf-virtdisk-attachvirtualdisk.md:126
  - host volume must not be compressed or EFS encrypted. sdk-api:sdk-api-src/content/virtdisk/nf-virtdisk-attachvirtualdisk.md:124
- Defaults: flags `ATTACH_VIRTUAL_DISK_FLAG_NONE` = system defaults = read-write when the handle allows it; `READ_ONLY` 0x1 attaches read-only;
  `NO_DRIVE_LETTER` 0x2; `PERMANENT_LIFETIME` 0x4 keeps the disk attached after handles close until `DetachVirtualDisk`.
  sdk-api:sdk-api-src/content/virtdisk/ne-virtdisk-attach_virtual_disk_flag.md:60
  sdk-api:sdk-api-src/content/virtdisk/ne-virtdisk-attach_virtual_disk_flag.md:67
  sdk-api:sdk-api-src/content/virtdisk/ne-virtdisk-attach_virtual_disk_flag.md:81
  windows-sdk-virtdisk:virtdisk.h:449 ATTACH_VIRTUAL_DISK_FLAG
- Writes: the API pages say nothing about what is written to the file by an attach or by writes through the attached disk: `unobserved`.
  What MS-VHDX requires of any implementation that writes: (1) on the first modification after open, a new FileWriteGuid in the header
  (headers updated before any other change); (2) a new DataWriteGuid before the first change of user-visible data (block data, disk size,
  metadata); (3) the block states move per section 2.5.1.1 (new blocks of a dynamic file start NOT_PRESENT; a write allocates a payload block
  and sets FULLY_PRESENT; in a differencing file PARTIALLY_PRESENT with the sector bitmap block allocated and valid); (4) metadata and BAT
  updates go through the log, the headers do not. Read-only attach: spec allows skipping the FileWriteGuid update.
  ms-vhdx:ms-vhdx.txt:206 headers updated on write open
  ms-vhdx:ms-vhdx.txt:196 FileWriteGuid
  ms-vhdx:ms-vhdx.txt:197 DataWriteGuid
  ms-vhdx:ms-vhdx.txt:216 region table updates through the log
  ms-vhdx:ms-vhdx.txt:398 NOT_PRESENT default state for dynamic and differencing
  ms-vhdx:ms-vhdx.txt:436 PARTIALLY_PRESENT needs the sector bitmap block allocated and valid
  Which payload offsets an allocating write chooses, whether the stack extends the file by whole blocks, the log entries written and whether the
  log is left clean at detach: `unobserved`.
- Unobserved: whether attach writes anything when the file is read-only attached; whether the stack rewrites the header GUIDs at attach.

## SetVirtualDiskMetadata / GetVirtualDiskMetadata / DeleteVirtualDiskMetadata / EnumerateVirtualDiskMetadata
- Path: `SetVirtualDiskMetadata(handle, const GUID *Item, ULONG MetaDataSize, const void *MetaData)` "Sets a metadata item for a virtual disk";
  Get: `(handle, Item, PULONG MetaDataSize in/out, MetaData out)`; Delete: `(handle, Item)`; Enumerate: `(handle, PULONG NumberOfItems in/out,
  GUID* Items out)`. Which table entry or item bytes it writes, and whether the item sits after the table or in free space: `unobserved`.
  windows-sdk-virtdisk:virtdisk.h:892 EnumerateVirtualDiskMetadata
  windows-sdk-virtdisk:virtdisk.h:901 GetVirtualDiskMetadata
  windows-sdk-virtdisk:virtdisk.h:911 SetVirtualDiskMetadata
  windows-sdk-virtdisk:virtdisk.h:921 DeleteVirtualDiskMetadata
  sdk-api:sdk-api-src/content/virtdisk/nf-virtdisk-setvirtualdiskmetadata.md:53 Sets a metadata item
- Windows version: all four are Windows 8 / Server 2012 (page headers) and header-guarded `NTDDI_VERSION >= NTDDI_WIN8`.
  sdk-api:sdk-api-src/content/virtdisk/nf-virtdisk-setvirtualdiskmetadata.md:14 req.target-min-winverclnt Windows 8
  windows-sdk-virtdisk:virtdisk.h:890 NTDDI_WIN8 guard
- Guards (Set):
  - `Item` "cannot be the NULL GUID (a GUID of all zeroes)". sdk-api:sdk-api-src/content/virtdisk/nf-virtdisk-setvirtualdiskmetadata.md:63
  - "Specific VHD file types have a maximum size per metadata element. Specific VHD files also have a maximum number of total metadata entries and
    total metadata size." The numbers are not in the page. For VHDX the file format gives: item Length at most 1 MB; at most 1,024 entries with
    IsUser set; at most 2,047 table entries; the table is 64 KB; each item at table-relative offset at least 64 KB and entirely inside the region.
    The failure code at a limit, and whether the item size limit applies to a user item the same: `unobserved`.
    sdk-api:sdk-api-src/content/virtdisk/nf-virtdisk-setvirtualdiskmetadata.md:69 MetaDataSize limits
    ms-vhdx:ms-vhdx.txt:489 Offset at least 64 KB, inside the region
    ms-vhdx:ms-vhdx.txt:490 Length at most 1 MB; zero Length implies Offset 0
    ms-vhdx:ms-vhdx.txt:491 at most 1,024 IsUser entries
    ms-vhdx:ms-vhdx.txt:475 EntryCount at most 2,047
  - Access mask required on the handle (ATTACH_RW? GET_INFO? METAOPS?): not stated on any of the four pages: `unobserved`. (SetVirtualDiskInformation,
    Compact and Merge pages do state METAOPS; the metadata pages do not.)
  - A system item GUID (File Parameters CAA16737-..., Virtual Disk Size 2FA54224-..., etc.): the pages state no refusal and no special handling:
    `unobserved`. The spec permits an entry with a known ItemID and IsUser set (uniqueness is on the pair). ms-vhdx:ms-vhdx.txt:488 (ItemId, IsUser) unique
  - A `MetaDataSize` of 0: no statement in the page; the spec allows Length 0, Offset 0 as "present but empty": `unobserved` whether the API accepts it.
  - Overwriting an existing user item (same GUID): behaviour (in place, relocate) `unobserved`.
  - Table or region full: `unobserved` (no error code named; the spec says the free space in the region "may contain data that can be disregarded").
    ms-vhdx:ms-vhdx.txt:475 free space in the metadata region
- Guards (Get): buffer too small -> `ERROR_INSUFFICIENT_BUFFER` with the required size in `MetaDataSize` and the start of the data in the buffer.
  sdk-api:sdk-api-src/content/virtdisk/nf-virtdisk-getvirtualdiskmetadata.md:65 MetaDataSize in/out
  Whether Get returns system items (IsUser False): `unobserved`; the spec says an implementation SHOULD NOT allow users to query IsUser False items.
  ms-vhdx:ms-vhdx.txt:491 IsUser rule
- Guards (Enumerate): buffer too small -> `ERROR_INSUFFICIENT_BUFFER`, count in `NumberOfItems`; whether system items are listed: `unobserved`.
  sdk-api:sdk-api-src/content/virtdisk/nf-virtdisk-enumeratevirtualdiskmetadata.md:61 NumberOfItems
- Guards (Delete): the page states none; deleting a system item or a missing item: `unobserved`.
  sdk-api:sdk-api-src/content/virtdisk/nf-virtdisk-deletevirtualdiskmetadata.md:61 Item
- Defaults: none stated.
- Writes: not stated by any API page. What MS-VHDX says about the structures an implementation writes: an entry in the table (32 bytes: ItemID 16, Offset 4,
  Length 4, flags 4, Reserved2 4), EntryCount in the table header increased, the item bytes at an unaligned offset of at least 64 KB in the region, the
  flags IsUser / IsVirtualDisk / IsRequired chosen by the implementation. A change of user metadata is user-visible, so DataWriteGuid must be changed
  ("system and user metadata"). Table updates go through the log (all metadata updates: the log "MUST be rewritten when reopened after failure").
  ms-vhdx:ms-vhdx.txt:477 table entry layout
  ms-vhdx:ms-vhdx.txt:486 flags and reserved fields
  ms-vhdx:ms-vhdx.txt:197 DataWriteGuid changes with system and user metadata
  Whether Set creates an entry with IsUser = 1, with IsVirtualDisk = 0 or 1, IsRequired = 0 or 1: `unobserved`. (The spec's text that IsUser items are the
  ones "users" may query implies the API's items are IsUser = 1, but no page says it.)
- Parameter rules: the item GUID chosen by the caller is the table ItemID. No documented relation between Set and the open version or flags.
- Unobserved: all of the above marked.

## ResizeVirtualDisk
- Path: `ResizeVirtualDisk(handle, Flags, Parameters, Overlapped)`; `RESIZE_VIRTUAL_DISK_PARAMETERS` Version1 `NewSize` (ULONGLONG).
  sdk-api:sdk-api-src/content/virtdisk/nf-virtdisk-resizevirtualdisk.md:53 Resizes a virtual disk
  sdk-api:sdk-api-src/content/virtdisk/ns-virtdisk-resize_virtual_disk_parameters.md:73 NewSize
  windows-sdk-virtdisk:virtdisk.h:1166 ResizeVirtualDisk
  Windows 8 / Server 2012 (page header; header guard `NTDDI_VERSION >= NTDDI_WIN8`). windows-sdk-virtdisk:virtdisk.h:1162 guard
- Guards: flag 0x1 `ALLOW_UNSAFE_VIRTUAL_SIZE` skips the partition-table truncation check ("can cause unrecoverable data loss"); flag 0x2
  `RESIZE_TO_SMALLEST_SAFE_VIRTUAL_SIZE` requires `NewSize` = 0 and resizes to the smallest size that does not truncate past a partition.
  sdk-api:sdk-api-src/content/virtdisk/ne-virtdisk-resize_virtual_disk_flag.md:64
  sdk-api:sdk-api-src/content/virtdisk/ne-virtdisk-resize_virtual_disk_flag.md:69
  windows-sdk-virtdisk:virtdisk.h:1146 flags comments
  Not stated: the required access mask; whether the disk must be detached; the alignment of `NewSize`; whether it may shrink a differencing disk or
  grow past the parent's size; the maximum (spec: 64 TB; sector-size multiple): `unobserved`.
  ms-vhdx:ms-vhdx.txt:520 VirtualDiskSize multiple of sector size, at most 64 TB
- Writes: documents do not state. By the spec: the Virtual Disk Size item changes; the BAT region must remain large enough for the new count of payload
  and bitmap entries (so the BAT may grow or move); DataWriteGuid changes ("disk size"). A grown dynamic file has the new blocks NOT_PRESENT.
  ms-vhdx:ms-vhdx.txt:197 disk size change updates DataWriteGuid
  ms-vhdx:ms-vhdx.txt:370 BAT must be large enough
  ms-vhdx:ms-vhdx.txt:398 new blocks NOT_PRESENT
- Related: `ExpandVirtualDisk` (`EXPAND_VIRTUAL_DISK_VERSION_1`, `NewSize`, flag NOTIFY_CHANGE) is the Windows 7 grow-only function: windows-sdk-virtdisk:virtdisk.h:1103
  ExpandVirtualDisk. Its page was not read for this trace.
- Unobserved: everything on disk.

## CompactVirtualDisk
- Path: `CompactVirtualDisk(handle, Flags, Parameters, Overlapped)`; Windows 7. windows-sdk-virtdisk:virtdisk.h:993 CompactVirtualDisk
  sdk-api:sdk-api-src/content/virtdisk/nf-virtdisk-compactvirtualdisk.md:53 Reduces the size of a VHD backing store file
- Guards: handle opened with `VIRTUAL_DISK_ACCESS_METAOPS`; `Flags` must be `COMPACT_VIRTUAL_DISK_FLAG_NONE` (0) (the header lists NO_ZERO_SCAN 0x1 and
  NO_BLOCK_MOVES 0x2 which the page's rule predates); "Compaction can be run only on a virtual disk that is dynamically expandable or differencing" (a fixed VHDX is refused).
  sdk-api:sdk-api-src/content/virtdisk/nf-virtdisk-compactvirtualdisk.md:59 METAOPS handle
  sdk-api:sdk-api-src/content/virtdisk/nf-virtdisk-compactvirtualdisk.md:67 Flags must be NONE
  sdk-api:sdk-api-src/content/virtdisk/nf-virtdisk-compactvirtualdisk.md:93 dynamic or differencing only
  windows-sdk-virtdisk:virtdisk.h:981 COMPACT_VIRTUAL_DISK_FLAG
- Defaults: two kinds: file-system-aware (opened with METAOPS | ATTACH_RO, attached read-only, compact while attached; uses NTFS free space) and
  file-system-agnostic (METAOPS only; finds payload blocks that are entirely zero).
  sdk-api:sdk-api-src/content/virtdisk/nf-virtdisk-compactvirtualdisk.md:97 two kinds
- Writes: reduces the size of the backing file; what it changes (BAT entries of dropped blocks to NOT_PRESENT/UNMAPPED/ZERO, freed space at the end,
  file truncated) is `unobserved` for the writer. Spec constraints: with LeaveBlockAllocated = 1 the implementation SHOULD NOT change blocks to NOT_PRESENT and
  MUST NOT reduce the file below the size to allocate every block; a changed disk file may leave zero-state blocks in `ZERO`, `UNMAPPED` or `NOT_PRESENT`.
  Interruption: "can be safely interrupted and re-run"; reopening an interrupted file may reduce the file size.
  ms-vhdx:ms-vhdx.txt:512 LeaveBlockAllocated
  sdk-api:sdk-api-src/content/virtdisk/nf-virtdisk-compactvirtualdisk.md:118 interruption
- Unobserved: the resulting block states, offsets and file length; whether the log is used.

## MergeVirtualDisk
- Path: `MergeVirtualDisk(handle, Flags, Parameters, Overlapped)`; Windows 7. windows-sdk-virtdisk:virtdisk.h:1052 MergeVirtualDisk
  sdk-api:sdk-api-src/content/virtdisk/nf-virtdisk-mergevirtualdisk.md:53 Merges a child VHD with one or more parents
- Guards: handle opened with `VIRTUAL_DISK_ACCESS_METAOPS`; `Flags` must be `MERGE_VIRTUAL_DISK_FLAG_NONE`; "the affected disks be detached"; caller READ|WRITE on
  all affected disks' backing store; the open `RWDepth` must be greater than the merge depth (`MergeDepth` in Version1, default 1; Version2 (Windows 8) takes
  `MergeSourceDepth` and `MergeTargetDepth`, leaf = depth 1).
  sdk-api:sdk-api-src/content/virtdisk/nf-virtdisk-mergevirtualdisk.md:59 METAOPS
  sdk-api:sdk-api-src/content/virtdisk/nf-virtdisk-mergevirtualdisk.md:87 disks detached
  sdk-api:sdk-api-src/content/virtdisk/nf-virtdisk-mergevirtualdisk.md:91 RWDepth greater than merge depth
  sdk-api:sdk-api-src/content/virtdisk/ns-virtdisk-merge_virtual_disk_parameters.md:74 MergeDepth
  sdk-api:sdk-api-src/content/virtdisk/ns-virtdisk-merge_virtual_disk_parameters.md:91 Version2 depths
  windows-sdk-virtdisk:virtdisk.h:1020 MERGE_VIRTUAL_DISK_DEFAULT_MERGE_DEPTH
- Writes (documented): the parent's data blocks are updated with the child's blocks ("essentially a copy operation"; pre-existing parent data overwritten); the parent
  then represents the child's data; other differencing disks dependent on that parent are no longer valid; after success the merged child disks "are no longer
  considered valid" and the call deletes nothing and reconnects nothing; a non-leaf merge leaves the grandchild's parent information to the caller; an interrupted
  merge leaves the child usable and can be rerun. Spec: on merge, IsVirtualDisk metadata of the parent is destroyed and the child's is copied to the parent;
  the parent's `parent_linkage` gets the new GUID before its DataWriteGuid changes.
  sdk-api:sdk-api-src/content/virtdisk/nf-virtdisk-mergevirtualdisk.md:85 copy operation
  sdk-api:sdk-api-src/content/virtdisk/nf-virtdisk-mergevirtualdisk.md:93 dependents invalid
  sdk-api:sdk-api-src/content/virtdisk/nf-virtdisk-mergevirtualdisk.md:103 merged children no longer valid
  sdk-api:sdk-api-src/content/virtdisk/nf-virtdisk-mergevirtualdisk.md:99 interruption
  ms-vhdx:ms-vhdx.txt:492 merge: destroy parent IsVirtualDisk items, copy child's
  ms-vhdx:ms-vhdx.txt:614 footnote 12
- Unobserved: block states and offsets after a merge; whether the parent's File Parameters change; the interrupted-merge file state (partially merged,
  parent DataWriteGuid vs linkage).

## MirrorVirtualDisk (and SetVirtualDiskInformation, in brief)
- Mirror: Windows 8; handle from `OpenVirtualDisk`; flags NONE (create the mirror file) or EXISTING_FILE; `Overlapped` required; the operation does not complete until
  cancelled or `BreakMirrorVirtualDisk`. No page states what the mirror file holds on disk: `unobserved`.
  sdk-api:sdk-api-src/content/virtdisk/nf-virtdisk-mirrorvirtualdisk.md:53 description
  sdk-api:sdk-api-src/content/virtdisk/nf-virtdisk-mirrorvirtualdisk.md:109 Overlapped required
  windows-sdk-virtdisk:virtdisk.h:1204 MIRROR_VIRTUAL_DISK_FLAG
- SetVirtualDiskInformation: handle opened with METAOPS; the disk cannot be attached during the operation; caller READ|WRITE on the backing store; fails when the
  `ParentFilePath` cannot be resolved; "Setting the parent information will also cause the child's parent GUID and Timestamp fields to be updated".
  Versions: 1 PARENT_PATH, 2 IDENTIFIER (breaks existing differencing chains if the id changes), 3 PARENT_PATH_WITH_DEPTH (Windows 8), 4 PHYSICAL_SECTOR_SIZE
  (Windows 8; `VhdPhysicalSectorSize`, ULONG; allowed values not stated in the API pages), 5 VIRTUAL_DISK_ID (Windows 8.1), 6 CHANGE_TRACKING_STATE (Windows 10),
  7 PARENT_LOCATOR (Windows 10; `LinkageId` GUID plus `ParentFilePath`).
  sdk-api:sdk-api-src/content/virtdisk/nf-virtdisk-setvirtualdiskinformation.md:59 METAOPS handle
  sdk-api:sdk-api-src/content/virtdisk/nf-virtdisk-setvirtualdiskinformation.md:80 ParentFilePath must resolve
  sdk-api:sdk-api-src/content/virtdisk/nf-virtdisk-setvirtualdiskinformation.md:83 parent GUID and Timestamp updated
  sdk-api:sdk-api-src/content/virtdisk/nf-virtdisk-setvirtualdiskinformation.md:86 not attached
  sdk-api:sdk-api-src/content/virtdisk/ne-virtdisk-set_virtual_disk_info_version.md:66 versions
  sdk-api:sdk-api-src/content/virtdisk/ne-virtdisk-set_virtual_disk_info_version.md:85 PHYSICAL_SECTOR_SIZE Windows 8
  sdk-api:sdk-api-src/content/virtdisk/ne-virtdisk-set_virtual_disk_info_version.md:103 PARENT_LOCATOR Windows 10
  windows-sdk-virtdisk:virtdisk.h:835 SET_VIRTUAL_DISK_INFO_VERSION
  windows-sdk-virtdisk:virtdisk.h:850 SET_VIRTUAL_DISK_INFO
  A `SET_VIRTUAL_DISK_INFO_PARENT_LOCATOR` call writes a caller-chosen `LinkageId` into a differencing file's locator: a documented route to a parent_linkage that does
  not match the parent's DataWriteGuid (a broken-chain image) without a hex edit; which key the path lands in is `unobserved`.
- Unobserved: the file bytes for all of these.

---------------------------------------------------------------------------------------------------------------------------------

## Base layouts

What the documents fix for any VHDX file (valid for every base below):
| structure | offset | size | value / checksum | pointer or `unobserved` |
|---|---|---|---|---|
| File Type Identifier | 0 | 64 KB item (Signature 8 + Creator 512 used) | Signature `vhdxfile` (bytes 76 68 64 78 66 69 6C 65); Creator UTF-16 optional, value `unobserved` for the Windows stack | ms-vhdx:ms-vhdx.txt:163 Signature; ms-vhdx:ms-vhdx.txt:164 Creator |
| Header 1 | 65536 (0x10000) | 4 KB structure in a 64 KB slot | Signature `head`; Checksum CRC-32C over 4 KB with the field zero; Version 1; LogVersion 0; LogLength and LogOffset multiples of 1 MB; SequenceNumber, FileWriteGuid, DataWriteGuid, LogGuid values `unobserved` | ms-vhdx:ms-vhdx.txt:169; ms-vhdx:ms-vhdx.txt:193; ms-vhdx:ms-vhdx.txt:199; ms-vhdx:ms-vhdx.txt:201 |
| Header 2 | 131072 (0x20000) | 4 KB structure in a 64 KB slot | as Header 1; which header is current after creation: `unobserved` (spec: current = valid with the greater SequenceNumber) | ms-vhdx:ms-vhdx.txt:195 |
| Region table 1 | 196608 (0x30000) | 64 KB | Signature `regi`; Checksum CRC-32C over 64 KB; EntryCount <= 2,047; entries: BAT 2DC27766-F623-4200-9D64-115E9BFD4A08 required, metadata 8B7CA206-4790-4B9A-B8FE-575F050F886E required; FileOffset and Length multiples of 1 MB, FileOffset >= 1 MB | ms-vhdx:ms-vhdx.txt:216; ms-vhdx:ms-vhdx.txt:224; ms-vhdx:ms-vhdx.txt:240; ms-vhdx:ms-vhdx.txt:248 |
| Region table 2 | 262144 (0x40000) | 64 KB | copy of table 1 | ms-vhdx:ms-vhdx.txt:216 |
| Header section total | 0 | 1 MB | file offsets 0 to 1,048,575 | ms-vhdx:ms-vhdx.txt:147 |
| Log | `unobserved` (header LogOffset) | `unobserved` (header LogLength) | multiple of 1 MB each; not overlapping other structures; LogGuid zero means an empty log | ms-vhdx:ms-vhdx.txt:201; ms-vhdx:ms-vhdx.txt:202; ms-vhdx:ms-vhdx.txt:198 |
| BAT region | `unobserved` (region table) | `unobserved` | multiple of 1 MB; at least entries for the file's block count (formulas below) | ms-vhdx:ms-vhdx.txt:370 |
| Metadata region | `unobserved` (region table) | `unobserved`, a multiple of 1 MB, at least 1 MB (64 KB table + items) | table 64 KB at region start; header Signature `metadata` (8), EntryCount; items offset >= 64 KB | ms-vhdx:ms-vhdx.txt:457; ms-vhdx:ms-vhdx.txt:473; ms-vhdx:ms-vhdx.txt:489 |
Order of log, BAT, metadata and payload after the header section: free ("non-overlapping structures and free space are intermixed freely in no particular order").
ms-vhdx:ms-vhdx.txt:143 Layout. The 1 MB alignment of all objects: ms-vhdx:ms-vhdx.txt:143.

BAT entry count (formulas, spec 2.5; Chunk Ratio = 2^23 * LogicalSectorSize / BlockSize; payload blocks = Ceil(size/BlockSize)):
- dynamic and fixed: payload blocks + Fl((payload blocks - 1) / Chunk Ratio); the last entry locates the last payload block. ms-vhdx:ms-vhdx.txt:374
- differencing: sector bitmap blocks * (Chunk Ratio + 1), sector bitmap blocks = Ceil(payload blocks / Chunk Ratio). ms-vhdx:ms-vhdx.txt:375
- worked values from the formulas, 1 GiB virtual size, 512 B logical: block 2 MiB -> payload 512, chunk ratio 2048, dynamic entries 512, differencing entries 1 * 2049 = 2049;
  block 32 MiB -> payload 32, chunk ratio 128, dynamic 32, differencing 1 * 129 = 129. 4096 B logical: block 2 MiB -> chunk ratio 16384; block 32 MiB -> chunk ratio 1024.
  (The block size the stack writes by default is `unobserved`; 2 MiB is the documented value, sdk-api:sdk-api-src/content/virtdisk/ns-virtdisk-create_virtual_disk_parameters.md:241.)
- BAT entry: 64 bits: State 3 bits, Reserved 17 (0), FileOffsetMB 44; unique FileOffsetMB across non-zero entries; sector bitmap entries exist in dynamic files, in state NOT_PRESENT.
  ms-vhdx:ms-vhdx.txt:376; ms-vhdx:ms-vhdx.txt:384; ms-vhdx:ms-vhdx.txt:369; ms-vhdx:ms-vhdx.txt:449

### fresh image: CreateVirtualDisk VHDX dynamic
Options: `VirtualStorageType` {DeviceId 3, Microsoft vendor}; Version2; `VirtualDiskAccessMask` 0; `Flags` 0; `MaximumSize` a multiple of the sector size and at least 3 MB;
`BlockSizeInBytes` 0 or a multiple of 1 MB (power of two for the file format) up to 256 MB; `SectorSizeInBytes` 0/512/4096; `ParentPath` NULL; `SourcePath` NULL.
| structure | offset | size | value / checksum | pointer or `unobserved` |
|---|---|---|---|---|
| header section (identifier, headers, region tables) | 0 | 1,048,576 | see table above | ms-vhdx:ms-vhdx.txt:147 |
| File Parameters item | `unobserved` (metadata region offset + item offset >= 64 KB) | 8 | BlockSize = the block size (documented default 2 MB, `unobserved` for VHDX); flags bits LeaveBlockAllocated = 0 (spec only says the bit is for fully provisioned fixed files), HasParent = 0 | ms-vhdx:ms-vhdx.txt:509; ms-vhdx:ms-vhdx.txt:512 |
| Virtual Disk Size item | `unobserved` | 8 | VirtualDiskSize = `MaximumSize`; IsVirtualDisk True, IsRequired True | ms-vhdx:ms-vhdx.txt:520; ms-vhdx:ms-vhdx.txt:501 |
| Virtual Disk ID item | `unobserved` | 16 | `UniqueId` when nonzero, else system-generated GUID (the mapping of `UniqueId` to this item is `unobserved`) | sdk-api:sdk-api-src/content/virtdisk/ns-virtdisk-create_virtual_disk_parameters.md:208; ms-vhdx:ms-vhdx.txt:528 |
| Logical Sector Size item | `unobserved` | 4 | 512 or 4096 as given; 0 gives 512 | windows-sdk-virtdisk:virtdisk.h:232 |
| Physical Sector Size item | `unobserved` | 4 | 512 or 4096; default when 0 `unobserved` | ms-vhdx:ms-vhdx.txt:538 |
| Parent Locator item | not present | n/a | absent (HasParent 0) | ms-vhdx:ms-vhdx.txt:541 |
| metadata table entries | at metadata region offset | 32 + 32 per entry | 5 known items (File Parameters, Virtual Disk Size, Virtual Disk ID, Logical, Physical) with IsUser 0; EntryCount 5; item order and offsets `unobserved` | ms-vhdx:ms-vhdx.txt:499 |
| BAT entries | BAT region | 8 bytes each | all payload entries NOT_PRESENT (0) ("default state for all new blocks in dynamic and differencing"), sector bitmap entries NOT_PRESENT; count from the formula | ms-vhdx:ms-vhdx.txt:398; ms-vhdx:ms-vhdx.txt:449 |
| payload blocks | none | 0 | no payload block exists until a write | ms-vhdx:ms-vhdx.txt:398 |
| log | `unobserved` | `unobserved` (multiple of 1 MB) | `unobserved` whether LogGuid is zero (empty log) | ms-vhdx:ms-vhdx.txt:198 |
File length: `unobserved`. Bounds: at least 1 MB header section + log (>= 1 MB if present) + BAT region (>= 1 MB) + metadata region (>= 1 MB) = at least 3 MB (4 MB with a log); a multiple of 1 MB
(every object is MB-aligned; the spec states no rule for the file length itself). The glossary's "initially around 2 MB" for a 2 GB disk is a VHDX-era example, not a stated value.
ms-vhdx:ms-vhdx.txt:112 initial size around 2 MB
Notes: base of VHDX-DIFF-001 and VHDX-DIFF-002 (parent), VHDX-PARAM-010 (per sector size, 512 and 4096), VHDX-PARAM-011 (physical sector size), VHDX-USERMETA-004/-006/-007 and the
catalog's other bases named "CreateVirtualDisk VHDX dynamic". Fixed variant: add `Flags` = FULL_PHYSICAL_ALLOCATION; BAT entries FULLY_PRESENT (6) with all payload blocks present
in the file (file length at least the virtual size plus structures, `unobserved` exactly).

### fresh image: CreateVirtualDisk VHDX with ParentPath
Options: Version2; mask 0; `Flags` 0; `MaximumSize` 0; `BlockSizeInBytes` 0 (parent's block size per the header comment) or a value; `SectorSizeInBytes` 0 (see rule: must equal the parent's);
`ParentPath` a fully qualified path to an existing VHDX; `SourcePath` NULL; `ParentVirtualStorageType` {3, Microsoft} (or zero, `unobserved`).
| structure | offset | size | value / checksum | pointer or `unobserved` |
|---|---|---|---|---|
| header section | 0 | 1,048,576 | as above | ms-vhdx:ms-vhdx.txt:147 |
| File Parameters item | `unobserved` | 8 | BlockSize = the parent's when the call gave 0 (header comment), HasParent = 1, LeaveBlockAllocated ignored | windows-sdk-virtdisk:virtdisk.h:228; ms-vhdx:ms-vhdx.txt:513 |
| Virtual Disk Size, Logical Sector Size, Physical Sector Size items | `unobserved` | 8, 4, 4 | the parent's values (size from the parent: `MaximumSize` must be 0; sector sizes must equal the parent's) | sdk-api:sdk-api-src/content/virtdisk/ns-virtdisk-create_virtual_disk_parameters.md:217; ms-vhdx:ms-vhdx.txt:533 |
| Virtual Disk ID item | `unobserved` | 16 | `UniqueId` / new / copied from the parent: `unobserved` | ms-vhdx:ms-vhdx.txt:492 |
| Parent Locator item | `unobserved` | 20 + 12 * KeyValueCount + strings | LocatorType B04AEFB7-D19E-4A81-B789-25B8E9445913; Reserved 0; KeyValueCount >= 2 (parent_linkage plus at least one path key; the keys the stack writes `unobserved`); parent_linkage = the parent's DataWriteGuid as `{lowercase-guid}` UTF-16LE; entries 12 bytes (KeyOffset 4, ValueOffset 4, KeyLength 2, ValueLength 2), offsets relative to the item start and > 0; strings without NUL | ms-vhdx:ms-vhdx.txt:543; ms-vhdx:ms-vhdx.txt:551; ms-vhdx:ms-vhdx.txt:561; ms-vhdx:ms-vhdx.txt:576 |
| BAT entries | BAT region | 8 each | count = sector bitmap blocks * (chunk ratio + 1); all payload entries NOT_PRESENT (0), sector bitmap entries SB_BLOCK_NOT_PRESENT (0) | ms-vhdx:ms-vhdx.txt:375; ms-vhdx:ms-vhdx.txt:398; ms-vhdx:ms-vhdx.txt:444 |
| sector bitmap blocks / payload blocks | none | 0 | none allocated until a write (sector bitmap block must exist before any block becomes PARTIALLY_PRESENT) | ms-vhdx:ms-vhdx.txt:455 |
File length: `unobserved`; bounds as the dynamic base (>= 3 MB, MB multiple).
Notes: base of VHDX-DIFF-001, VHDX-DIFF-002 (mid and leaf), VHDX-PLOC-001, VHDX-PLOC-005. Without a metadata copy (flag DO_NOT_COPY_METADATA_FROM_PARENT) the size and sector size
items are `unobserved`.

### VHDX-PLOC-005 (parent locator holding all three path keys)
- Build in catalog: writer, `New-VHD -Differencing -ParentPath` or `CreateVirtualDisk` with a `ParentPath`; then "read the child's locator".
- Documents support: the call, the locator type, `parent_linkage`, and the presence of at least one path key. They do not say that the stack writes all three keys, or `volume_path`
  for a local volume, or the key order: `unobserved`. A parent on a local drive is the only way the documents even allow `absolute_win32_path`; `volume_path` needs a mounted volume GUID.
  sdk-api:sdk-api-src/content/virtdisk/ns-virtdisk-get_virtual_disk_info.md:106 ParentLocationBuffer (lists search paths of an unresolved parent)
  ms-vhdx:ms-vhdx.txt:577 at least one path key
- Rules that apply: `ParentPath` fully qualified; `MaximumSize` 0; SourcePath NULL; the parent file must remain unchanged (DataWriteGuid) afterwards.
- The catalog variants (two-key subsets) are not producible by `CreateVirtualDisk` according to the documents; the case notes already build them by a locator rewrite (a field edit).
  Open for the rules: whether a variant that only a field edit gives belongs to this `build` or its own record; see the questions in the summary.

### VHDX-DIFF-001 (differencing VHDX, parent_linkage equals the parent's DataWriteGuid)
- Build in catalog: parent `New-VHD -SizeBytes 1GB` unattached, then child `-Differencing -ParentPath`; the API equivalent is `CreateVirtualDisk` with a `ParentPath` in Version2.
- Documents support: yes. Rules: `MaximumSize` 0 (so the child's size comes from the parent; a `-SizeBytes` on the child is a front-end option, not an API field with a ParentPath);
  `ParentPath` fully qualified; the parent unmodified between its creation and the child's (spec linkage rule); variants fixed/dynamic parent: the parent is created with the fixed flag
  or without. The linkage equals the parent's DataWriteGuid "when a differencing VHDX file is created" (spec); the value read at creation time is the one stored.
  ms-vhdx:ms-vhdx.txt:576 parent_linkage populated
  sdk-api:sdk-api-src/content/virtdisk/ns-virtdisk-create_virtual_disk_parameters.md:217
- Layout: the "with ParentPath" base above. Parent: the dynamic or fixed base.

### VHDX-DIFF-002 (chain of three or more files)
- Build in catalog: mid = child of base, leaf = child of mid.
- Documents support: yes; each creation is a `CreateVirtualDisk` with the previous file as `ParentPath` and `MaximumSize` 0 (the leaf takes mid's size, which took base's).
  ms-vhdx:ms-vhdx.txt:113 differencing disk: the parent can be another differencing disk
- Guard: creating the leaf must not change mid's DataWriteGuid, and mid's creation must not change base's; reading mid for the create is not a user-visible change by the spec text
  (DataWriteGuid changes only with user-visible modification, ms-vhdx:ms-vhdx.txt:197). Whether the stack opens the parent read-write: `unobserved`.
- Layout: three files; base = dynamic base, mid and leaf = with-ParentPath base.

### VHDX-PLOC-001 (parent locator item: locator type, header, entry table)
- Build in catalog: `New-VHD -Differencing -ParentPath` or `CreateVirtualDisk` with a `ParentPath` and VHDX device type.
- Documents support: yes; the item layout (header 20 bytes, entries 12 bytes) and the locator type are from the spec; the locator is "required" when HasParent (IsRequired True in the known-items table).
  ms-vhdx:ms-vhdx.txt:505 Parent Locator row; ms-vhdx:ms-vhdx.txt:543 item layout
- Rule: `VirtualStorageType` DeviceId 3 for the child; a VHD parent would give another locator type (`unobserved`).
- Layout: the "with ParentPath" base; the exact locator bytes (key order, string offsets, KeyValueCount) are `unobserved`. Bounds: 20 + 12 * n header and table, offsets > 0 and inside the item,
  every Length > 0, at most 1 MB for the whole item.

### VHDX-PARAM-010 (logical sector size 512 and 4096)
- Build in catalog: `New-VHD -LogicalSectorSizeBytes` or `CreateVirtualDisk` `Version2.SectorSizeInBytes` 512 or 4096.
- Documents support: yes for Version2 (VHDX "must be set to 512 or 4096"; `MaximumSize` aligned to the sector size; at least 3 MB). Version1 supports 512 only.
  sdk-api:sdk-api-src/content/virtdisk/ns-virtdisk-create_virtual_disk_parameters.md:270
- Rule: not with a `ParentPath` (child must match the parent; the catalog excludes differencing). `BlockSizeInBytes` interacts through the chunk ratio only (formula above). A 4096 file's
  Physical Sector Size default is `unobserved` (not necessarily 4096).
- Layout: the dynamic base with the sector size set; Logical Sector Size item value 512 or 4096; the Virtual Disk Size is a multiple of it; chunk ratio per the formula.

### VHDX-PARAM-011 (physical sector size 512 and 4096)
- Build in catalog: `New-VHD -PhysicalSectorSizeBytes`; `Set-VHD -PhysicalSectorSizeBytes`; `SetVirtualDiskInformation` `SET_VIRTUAL_DISK_INFO_PHYSICAL_SECTOR_SIZE`.
- Documents support: the in-place route: handle opened with METAOPS, disk not attached, caller READ|WRITE, Windows 8; allowed values (512, 4096) from the file format only.
  `CreateVirtualDisk` `PhysicalSectorSizeInBytes` (Version2) is declared but has no page text: any value outside 512 and 4096 is `unobserved`.
  sdk-api:sdk-api-src/content/virtdisk/nf-virtdisk-setvirtualdiskinformation.md:59
  sdk-api:sdk-api-src/content/virtdisk/ne-virtdisk-set_virtual_disk_info_version.md:85
  windows-sdk-virtdisk:virtdisk.h:866 VhdPhysicalSectorSize
- The four logical/physical pairs: nothing in the documents forbids any of them; 512 logical with 4096 physical ("512e") and 4096 logical with 512 physical are both `unobserved` for refusal.
- Layout: the dynamic base; Physical Sector Size item (4 bytes) = the value.

### VHDX-USERMETA-004 (1,024 user entries)
- Build in catalog: `SetVirtualDiskMetadata` called with 1,024 different GUIDs on one VHDX.
- Documents support: the function exists (Windows 8); `Item` not the NULL GUID. They do not say the entries get `IsUser` = 1 (`unobserved`), the access mask on the handle (`unobserved`), nor the error
  code or behaviour at the limit. The limit itself (1,024 IsUser entries) is the spec's.
  sdk-api:sdk-api-src/content/virtdisk/nf-virtdisk-setvirtualdiskmetadata.md:63
  ms-vhdx:ms-vhdx.txt:491
- Capacity bound the builder must keep: the table (64 KB) holds 2,047 entries by arithmetic ((65536 - 32) / 32 = 2047); 1,024 user entries plus the 5 system entries (6 with a parent locator) is
  1,029 to 1,030, inside the table. The items must fit the region: with a region of R bytes, sum of all item lengths <= R - 65536 less the system items. In a 1 MB region (the smallest the spec
  allows): 983,040 bytes in total, so 1,024 items of at most about 900 bytes each (the build's "probe count" works only with small payloads; payload size is a free choice).
  The region size the stack creates by default: `unobserved`.
- Layout: the dynamic base; metadata table EntryCount = 1,024 + system entries; 1,024 entries with IsUser set.

### VHDX-USERMETA-006 (user item of 1 MB)
- Build in catalog: `SetVirtualDiskMetadata` with a 1 MB buffer on a file whose metadata region is at least 2 MB.
- Documents support: partially. Length <= 1 MB is the spec; the API page says only that "specific VHD file types have a maximum size per metadata element" without the number. The region needs
  64 KB (table) + 1,048,576 (item) = 1,114,112 bytes, and the region Length is a multiple of 1 MB (spec region table entry), so at least 2,097,152; plus room for the system items (a few dozen bytes).
  ms-vhdx:ms-vhdx.txt:490 Length at most 1 MB
  ms-vhdx:ms-vhdx.txt:241 region Length multiple of 1 MB
  ms-vhdx:ms-vhdx.txt:489 Offset at least 64 KB and entirely inside the region
- Unobserved: whether the stack grows the metadata region when the item does not fit, or refuses; the default region size (documents silent). The catalog's field-edit route (region Length 2 MB in both
  region tables, checksums recomputed, plus the BAT/log/metadata placement staying non-overlapping) is outside this unit.
- Layout: the dynamic base with a metadata region of at least 2 MB (a choice); Length field 1,048,576.

### VHDX-USERMETA-007 (user item sharing an ItemID with a system item, distinguished by IsUser)
- Build in catalog: `SetVirtualDiskMetadata` with an `Item` equal to a known item GUID (for example 2FA54224-CD1B-4876-B211-5DBED83BF4B8).
- Documents support: not shown. The page's only stated refusal is the NULL GUID. The spec allows an entry pair (ItemID, IsUser = 1) beside the system one (IsUser = 0), so the file form exists, but
  whether `SetVirtualDiskMetadata` may produce it (rather than refusing system IDs, or overwriting the system item) is `unobserved`; the same for what `GetVirtualDiskMetadata` and `DeleteVirtualDiskMetadata`
  do to the GUID. This is the build most likely to fail; the case already lists reader-side observation; a field-edit fallback (add a table entry) is the only documented-form route.
  sdk-api:sdk-api-src/content/virtdisk/nf-virtdisk-setvirtualdiskmetadata.md:63
  ms-vhdx:ms-vhdx.txt:488 (ItemId, IsUser) unique
- Layout: the dynamic base plus one table entry with the same ItemID and IsUser = 1; EntryCount = 6.

---------------------------------------------------------------------------------------------------------------------------------

## Counts and open questions
- Operations traced: CreateVirtualDisk (parameter versions 1 to 4; MaximumSize, BlockSizeInBytes, SectorSizeInBytes/PhysicalSectorSizeInBytes, ParentPath, SourcePath, ParentVirtualStorageType,
  OpenFlags, ResiliencyGuid; 12 flags), OpenVirtualDisk, AttachVirtualDisk (RW and RO), Set/Get/Delete/EnumerateVirtualDiskMetadata, ResizeVirtualDisk, CompactVirtualDisk, MergeVirtualDisk,
  MirrorVirtualDisk, SetVirtualDiskInformation: 12 sections.
- Bases laid out: 2 fresh images + 9 case bases.
- Questions the rules file does not answer (not decided here):
  1. VHDX-PLOC-005 variants (two-key locators) cannot come from `CreateVirtualDisk` by the documents; is a record whose main build is a writer and whose variants need a field edit one record with two build
     entries (conventions allow a list of recipes) or two cases?
  2. VHDX-USERMETA-007: if the API refuses a system GUID, may the build be only the field-edit recipe, with the writer attempt kept as `could-not-trigger` evidence? Rules section 4 does not say.
