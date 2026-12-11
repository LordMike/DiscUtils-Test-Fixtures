# Trace: documented outcomes of the closed Windows reader and checker APIs (VHDX)

Corpus-discover step 4b, second half of the reader trace. The first half is `ms-vhdx-reader.md` (the specification's reader rules). This
file holds every outcome the vendor documents for its closed reader and checker APIs, read page by page. Nothing here is from memory.
What no page states is `unobserved`.

Pointer form: `tree:path:line`, where tree is a `sources.json` name and path is under the cache root
(`C:/Users/MichaelBisbjerg/.cache/corpus-src/<tree>/<pin>/`). Path abbreviations:
- `win32:HyperV_v2/<file>` = `win32/.../desktop-src/HyperV_v2/<file>`
- `sdk-api:virtdisk/<file>` = `sdk-api/.../sdk-api-src/content/virtdisk/<file>`
- `learn:<file>` = `learn-snapshots/2026-12-06/<file>`
- `wsdocs:<file>` = `windowsserverdocs/.../WindowsServerDocs/administration/windows-commands/<file>`
- `virtdisk.h` = `windows-sdk-virtdisk:virtdisk.h` (10.0.26100.9457)

Pages searched and found to hold nothing of this kind: no `Repair-VHD` or `RepairVirtualHardDisk` page exists in any cache (a search of
the whole cache for `Repair-VHD|RepairVirtualHardDisk|VirtualHardDiskState` matches only three `Msvm_ImageManagementService` pages, on the
`VirtualHardDiskState` term, none on Repair);
no `ERROR_VHD_*` / `ERROR_VIRTDISK_*` name occurs on any virtdisk page or in `virtdisk.h` (search `ERROR_VHD|ERROR_VIRTDISK` finds none);
the page `Msvm_VirtualHardDiskState` is not in the cache (only its caller `GetVirtualHardDiskState` is), so what the state object holds
is `unobserved`.

Existing traces cited, not repeated: `ms-vhdx-reader.md` (O5 to O9, C1 to C12, D5 to D7), `createvirtualdisk.md` (OpenVirtualDisk,
AttachVirtualDisk, Merge, SetVirtualDiskInformation sections), `new-vhd.md` (cmdlets of builds).

Common to every API below: the documents state outcomes as error codes and job errors. None of them names a VHDX structure, field,
checksum, log state, BAT state or metadata item as the condition of any outcome. Every "on-disk form" mapping in this file is therefore
either `stated` (the page names a chain or file condition) or `inferred`, with the reason given.

---------------------------------------------------------------------------------------------------------------------------------

## 1. Msvm_ImageManagementService.ValidateVirtualHardDisk (the checker)

### What it says it checks
- "Determines whether a virtual hard disk file is valid." win32:HyperV_v2/validatevirtualharddisk-msvm-imagemanagementservice.md:20
- Class table: "Validates whether a virtual disk image can be opened in read-only mode." win32:HyperV_v2/msvm-imagemanagementservice.md:127
  (the two sentences are the whole definition of "valid": it is "can be opened read-only"; the second sentence is the narrower and more precise one).
- "If the virtual hard disk is a differencing disk, the entire virtual disk chain is opened. If the link is broken in the disk chain, a job
  object is returned with the appropriate error initialized and the child and parent properties are initialized to the location where the
  link is broken." win32:HyperV_v2/validatevirtualharddisk-msvm-imagemanagementservice.md:111
- Input: `Path` only (a fully qualified path), output `Job`; asynchronous return 4096. Lines 26-29, 52.
- Minimum client Windows 8, server Windows Server 2012, namespace Root\Virtualization\V2, vmms.exe. Lines 155-159.
- The C# example treats a job that completes as "is a valid virtual hard disk" and a job that does not complete as "Unable to validate".
  Lines 129-138. (An example, not a rule; it shows the result is carried by job completion.)

### Documented outcomes (return values, lines 60-107)
| code | name | condition tied by the page | pointer | status |
|---|---|---|---|---|
| 0 | Completed with No Error | none stated | validate:64 | documented (name only) |
| 4096 | Method Parameters Checked - Job Started | "If the operation is performed asynchronously, this method will return 4096" (line 52); the validation result then lives in the job | validate:67, 52 | documented |
| 32768 | Failed | none stated | validate:70 | documented (name only) |
| 32769 | Access Denied | none stated | validate:73 | documented (name only) |
| 32770 | Not Supported | none stated | validate:76 | documented (name only) |
| 32771 | Status is unknown | none stated | validate:79 | documented (name only) |
| 32772 | Timeout | none stated | validate:82 | documented (name only) |
| 32773 | Invalid parameter | none stated | validate:85 | documented (name only) |
| 32774 | System is in use | none stated | validate:88 | documented (name only) |
| 32775 | Invalid state for this operation | none stated | validate:91 | documented (name only) |
| 32776 | Incorrect data type | none stated | validate:94 | documented (name only) |
| 32777 | System is not available | none stated | validate:97 | documented (name only) |
| 32778 | Out of memory | none stated | validate:100 | documented (name only) |
| 32779 | File not found | none stated (the file at `Path`; for a chain the page does not say whether a missing parent is reported as 32779 or through the job error of the Remarks sentence) | validate:103 | documented (name only) |
| 32787 | Vhd differencing chain cycle detected | the name states the condition: a cycle in the differencing chain | validate:106 | documented |
| job error | "the appropriate error" with the child and parent properties set to where the link is broken | a broken link in a differencing chain | validate:111 | documented; the error value is `unobserved` |

(validate = `win32:HyperV_v2/validatevirtualharddisk-msvm-imagemanagementservice.md`.) The page lists 32787 only here among all the
`Msvm_ImageManagementService` methods read for this unit (see section 6 table): it is the only chain-specific code in the Hyper-V WMI set.

### Outcome -> on-disk forms
| outcome | on-disk forms it covers | sureness and reason |
|---|---|---|
| job error with child and parent set ("link is broken") | a differencing chain whose parent cannot be found at any locator path (parent file missing, all of relative_path, volume_path, absolute_win32_path failing) | `stated` for "link broken"; that a missing file is a broken link is `inferred` (the page does not say how a link breaks) |
| same | a chain whose parent is found but is not accepted: parent_linkage matching neither parent DataWriteGuid nor the second linkage; a parent that is not a VHDX | `inferred`: "link is broken" could cover them, but no page says an identity mismatch or a non-VHDX parent breaks the link; the spec rule for the mismatch is in `ms-vhdx-reader.md` C6 (parent "not accepted"), so the two sources agree in direction only |
| 32787 | a differencing chain in which a file is its own ancestor (a parent locator path that leads back to a file already in the chain, including a child naming itself) | `stated` (name) for "cycle"; which locator forms make a cycle is `inferred` |
| 32779 File not found | the file at `Path` itself does not exist; possibly a missing chain member | `inferred` for the first; chain member: `unobserved` |
| 0 / job completes | the file and its whole chain can be opened read-only (the class-table sentence) | `stated` as the definition; which on-disk damage still allows a read-only open (for example a log that replays in memory, ms-vhdx-reader.md O2) is `unobserved` |
| 32768 / 32775 / 32773 and the other generic codes | no on-disk form is tied to them | not an image outcome (generic WMI return set) unless a later observation ties a damaged file to one: `unobserved` |

### Not an image outcome
32769 Access Denied; 32774 System is in use; 32777 System is not available; 32778 Out of memory; 32772 Timeout; the UAC filtering remark
(validate:113). Host and permission conditions, no on-disk form named.

### Not documented (`unobserved`)
- That the checker verifies the CRC-32C of the headers, the region table or the log entries; that it replays or rejects a log; which
  header it chooses; BAT entry states and reserved bits; metadata required items; sector bitmap consistency; block overlap; file-size
  against the BAT: no word on any of them. The page checks "valid"/"can be opened read-only" and names no mechanism.
- Whether a damaged but openable VHDX (for example bad Reserved bytes) is "valid".
- The job error value, the text of the job error, and which of child/parent is reported for which failure.
- Whether the check writes to the file (it states read-only open; the read-only open's log replay is in memory per
  `ms-vhdx-reader.md` O2, spec only).
- Whether the V1 method (linked as "ValidateVirtualHardDisk (V1)", validate:167) differs. Not in the cache.

---------------------------------------------------------------------------------------------------------------------------------

## 2. Test-VHD (Hyper-V module, the cmdlet front of the checker)

### What it says
- "Tests a virtual hard disk for any problems that would make it unusable." learn:powershell__module__hyper-v__test-vhd.txt:19, 37
- Example: "Tests whether the virtual hard disk chain is in a usable state that starts with the virtual hard disk associated with Diff2.vhdx."
  learn:powershell__module__hyper-v__test-vhd.txt:41
- Output type: `Boolean`. learn:powershell__module__hyper-v__test-vhd.txt:128
- Parameter set `SharedDisk` with `-SupportPersistentReservations` (alias ShareVirtualDisk): "tests for SCSI persistent reservation support
  semantics ... whether a virtual hard disk or path supports shared virtual disks." learn:powershell__module__hyper-v__test-vhd.txt:29, 109
- `-Path` takes one or more files; "If a filename or relative path is specified, the new virtual hard disk path is calculated relative to the current working directory." line 92.

### Documented outcomes
| outcome | condition | pointer | status |
|---|---|---|---|
| returns `True` / `False` (Boolean) | not stated which value is which; by the sentence "any problems that would make it unusable", `False` is the unusable case | test-vhd:37, 128 | documented (type); polarity `inferred` from the name and sentence |
| any error text or error code | none documented on the page | | `unobserved` |

### Outcome -> on-disk forms
| outcome | forms | sureness |
|---|---|---|
| Boolean not-usable | any problem that would make the file or the chain "unusable"; for a differencing disk the whole chain starting at `Path` is judged (line 41) | `stated` for the whole-chain scope; which problems count: `unobserved` (the page does not define "problem") |
| Boolean usable | file and its chain are in a "usable state" | `stated`; what "usable" requires on disk is `unobserved` |
| SharedDisk set: Boolean | whether the host path (volume) supports persistent reservations, a host condition | not an image outcome (the parameter text names "a virtual hard disk or path") |

### Not documented (`unobserved`)
- The relation to `ValidateVirtualHardDisk` (same checker or not): the pages do not link them. `ms-vhdx-reader.md` O8 already holds the
  quotes; the shared implementation is a presumption, not a statement.
- Anything about checksums, log, headers, BAT, metadata, reserved fields. Which problems; whether warnings are emitted.
- Whether `Test-VHD` on a file with a dirty log replays it, and whether it modifies the file.

---------------------------------------------------------------------------------------------------------------------------------

## 3. OpenVirtualDisk (the reader's entry), and its flags

The existing `createvirtualdisk.md` ("OpenVirtualDisk (as used by builds)", lines 242-269) holds the guards and the three host-volume errors;
`ms-vhdx-reader.md` O5-O7 holds the flags and RWDepth. Only what those omit or what changes is added here, with the full outcome list so
a check unit has one place.

### What it says it does
- "Opens a virtual hard disk (VHD) or CD or DVD image file (ISO) for use." sdk-api:virtdisk/nf-virtdisk-openvirtualdisk.md:53
- Success: `ERROR_SUCCESS` (0) and a valid handle; failure: "an error code" and the handle undefined. Lines 88-93.
- The header comment for BLANK_FILE: "The backing store being opened is an empty file. Do not perform virtual disk verification."
  virtdisk.h:160-162. This is the one sentence in the sources that says an open performs "virtual disk verification" (on every open other than
  BLANK_FILE). The sdk page marks the flag "Reserved" (ne-virtdisk-open_virtual_disk_flag.md:71-73). What the verification checks:
  `unobserved`.

### Documented outcomes
| code | name | condition tied by the page | pointer | status |
|---|---|---|---|---|
| 0 | ERROR_SUCCESS | the file was opened | openvirtualdisk.md:88 | documented |
| 87 | ERROR_INVALID_PARAMETER | NULL type or path; access mask outside ALL; Flags other than NO_PARENTS or BLANK_FILE; Parameters.Version not 1 or 2 | openvirtualdisk.md:107-119 | documented ("may be due to any of") |
| 618 | ERROR_UNSUPPORTED_COMPRESSION | host volume compressed after creation | openvirtualdisk.md:121 | documented |
| 6002 | ERROR_FILE_ENCRYPTED | host volume EFS encrypted after creation | openvirtualdisk.md:122 | documented |
| 665 | ERROR_FILE_SYSTEM_LIMITATION | path on a local network share (loopback) | openvirtualdisk.md:125-127 | documented |
| 1392 | ERROR_FILE_CORRUPT | only for an ISO: size not a multiple of 2 KB, at least 34 KB (34,816 bytes) [sic], or the volume descriptor lacks a known CDFS or UDFS identifier | openvirtualdisk.md:128-130 | documented for ISO only |
| other | an error code, "see System Error Codes" | any other failure | openvirtualdisk.md:91-93 | `unobserved` which codes |

The sdk page and `ms-vhdx-reader.md` O7 agree on this list. In the "stale" list (flags and versions beyond those the page names) the header
adds flags the page does not describe: CACHED_IO, CUSTOM_DIFF_CHAIN, PARENT_CACHED_IO, VHDSET_FILE_ONLY, IGNORE_RELATIVE_PARENT_LOCATOR
(virtdisk.h:183-185, "relative parent locators are not used when determining the path of a parent VHD"), NO_WRITE_HARDENING,
SUPPORT_COMPRESSED_VOLUMES (virtdisk.h:191-192, "Open the backing store even if it is a compressed file"),
SUPPORT_SPARSE_FILES_ANY_FS (virtdisk.h:194-195), SUPPORT_ENCRYPTED_FILES (virtdisk.h:197-198): the last two of these are the header's
statement that the 618 and 6002 refusals are the default and these flags lift them.

### Flag effects on chain conditions
| flag | effect on a damaged chain | pointer | status |
|---|---|---|---|
| NO_PARENTS (0x1) | the file opens without opening any parent; "Used to correct broken parent links"; header: "This allows one to fixup broken parent links." | sdk-api:virtdisk/ne-virtdisk-open_virtual_disk_flag.md:64-67; virtdisk.h:156-158 | documented |
| CUSTOM_DIFF_CHAIN (0x10) | opened without parents; the chain is built by `AddVirtualDiskParent`; header: "fixup broken parent links temporarily without updating the parent locator" | open_virtual_disk_flag.md:91-95; virtdisk.h:171-174 | documented |
| IGNORE_RELATIVE_PARENT_LOCATOR (0x80) | the relative path is not used to find the parent | virtdisk.h:183-185 (sdk page lists the name only, line 103, no text) | documented (header only) |
| BLANK_FILE (0x2) | skip "virtual disk verification" of an empty file | virtdisk.h:160-162 | documented (header); the sdk page says "Reserved" |

Implied outcome of the default: without NO_PARENTS / CUSTOM_DIFF_CHAIN a differencing child's open opens its parents ("without opening any
differencing-chain parents" names what the flag turns off). That the default open fails when the parent is broken is `inferred` from "Used to
correct broken parent links"; no sentence says the open fails or with which code.

### Outcome -> on-disk forms
| outcome | forms | sureness |
|---|---|---|
| 87 ERROR_INVALID_PARAMETER | none (parameter values) | not an image outcome |
| 618, 6002, 665 | none (host volume) | not an image outcome |
| 1392 ERROR_FILE_CORRUPT | an ISO image file; no VHDX form | `stated` that it is for ISO only; for a VHDX no corrupt-file code is documented |
| open fails for a broken chain (code `unobserved`) | a differencing file whose parent is missing / not accepted; the fix is NO_PARENTS or CUSTOM_DIFF_CHAIN | `inferred` from the flag texts |
| open succeeds with NO_PARENTS on the same file | the child file alone must be readable; the parent is not touched | `stated` (flag text) |
| any corrupt-VHDX open failure | headers with no valid CRC, a bad region table, a log that cannot be replayed, and so on | `unobserved`: no code, no sentence on the open path |

### Not documented (`unobserved`)
- Any code for: unrecognised file type identifier, no valid header, bad checksum, unknown required region or metadata item, log
  replay failure, BAT problems, locator type unknown, parent mismatch. (The spec says "MUST fail to open / load" for several; the
  surface and code are `unobserved`: `ms-vhdx-reader.md` "Disagreements" section.)
- What "virtual disk verification" (virtdisk.h:160) covers.
- Whether the open replays the log, alters the headers, or writes at all for GET_INFO or ATTACH_RO access masks: `unobserved`
  (see `createvirtualdisk.md` line 264-269; unchanged).

---------------------------------------------------------------------------------------------------------------------------------

## 4. AttachVirtualDisk, DetachVirtualDisk

`createvirtualdisk.md` lines 271-307 hold the guards. Added or restated for the outcome list:

### What it says
- "This function will fail if a provider cannot be found, if the VHD or ISO image file is not valid, if the VHD image is already attached,
  or if the caller does not have SE_MANAGE_VOLUME_PRIVILEGE access rights."
  sdk-api:virtdisk/nf-virtdisk-attachvirtualdisk.md:126-127
- Detach: "This function will fail if a provider cannot be found, if the image file is not valid, if the image is not attached, or if the
  caller does not have SE_MANAGE_VOLUME_PRIVILEGE ..." sdk-api:virtdisk/nf-virtdisk-detachvirtualdisk.md:109-111

### Documented outcomes
| code | condition | pointer | status |
|---|---|---|---|
| 0 ERROR_SUCCESS | attached | attachvirtualdisk.md:99 | documented |
| 87 ERROR_INVALID_PARAMETER | handle not from OpenVirtualDisk; Flags > 0x020; Parameters.Version != 1 | attachvirtualdisk.md:112-123 | documented |
| 2 ERROR_FILE_NOT_FOUND | VHD or ISO on SD media in an SD controller's native mode (sffdisk.sys, sffp_sd.sys, sdbus.sys); "VHDs and ISOs hosted on SD media connected to a USB reader are supported" | attachvirtualdisk.md:106-110 | documented (the number 2 is not on the page; the page names the constant only) |
| error code (unnamed) | provider not found; "image file is not valid"; already attached; missing SE_MANAGE_VOLUME_PRIVILEGE | attachvirtualdisk.md:126-127 | documented; the codes are `unobserved` |
| (host) | compressed or EFS-encrypted host volume (line 124); no code named | attachvirtualdisk.md:124 | documented, no code |

### Outcome -> on-disk forms
| outcome | forms | sureness |
|---|---|---|
| attach fails "image file is not valid" | the file is not a valid VHDX; which damage makes it "not valid" is not defined | `stated` that invalidity fails the attach; the forms are `unobserved` (the page gives no definition; `ValidateVirtualHardDisk` gives a "can be opened read-only" definition for the checker only, with no page tying the two) |
| attach of an image already attached fails | none on disk (state of the host) | not an image outcome |
| everything else in the table | host, permission, parameters | not an image outcome |

### Other attach surfaces (same sentence class, no new on-disk conditions)
- `Msvm_ImageManagementService.AttachVirtualHardDisk` ("Attaches a virtual hard disk file in loopback mode"): return values 0, 4096, 32768-32779
  with no condition on any value; Remarks only name `DetachVirtualHardDisk`. win32:HyperV_v2/attachvirtualharddisk-msvm-imagemanagementservice.md:20, 74-114, 118.
- `Mount-VHD`: "mounts one or more virtual hard disks"; `-ReadOnly`, `-NoDriveLetter`, `-SnapshotId`; no outcome, no error named.
  learn:powershell__module__hyper-v__mount-vhd.txt:35, 161-162.
- `Mount-DiskImage`: the only documented error is for a file already mounted: "The process cannot access the file because it is being used
  by another process."; VHDs need administrator rights; `-Access` default read-write. learn:powershell__module__storage__mount-diskimage.txt:47-49, 57. Host state: not an image outcome.
- DiskPart `attach vdisk`: "Any write operation returns an error" with `readonly`; `noerr` scripting flag; no image-validity text.
  wsdocs:attach-vdisk.md:28, 31. A VHD "must be chosen and detached" first (line 16).

### Not documented (`unobserved`)
- Which on-disk conditions make an attach fail; the code; whether the failure is at OpenVirtualDisk or Attach; whether an attach of a file
  with a dirty log replays it; checksums, reserved fields, BAT, metadata.

---------------------------------------------------------------------------------------------------------------------------------

## 5. GetVirtualDiskInformation / GET_VIRTUAL_DISK_INFO, and Get-VHD / Msvm_VirtualHardDiskSettingData

These report properties, not a verdict, but three of them are documented results of the reader on a chain.

### What it says
- "Retrieves information about a virtual hard disk (VHD)." Handle needs `VIRTUAL_DISK_ACCESS_GET_INFO`; "The VHD is not required to be an
  attached disk." sdk-api:virtdisk/nf-virtdisk-getvirtualdiskinformation.md:53-63, 93-95
- Failure: "an error code and the VirtualDiskInfo parameter is undefined"; no code named. Lines 87-89.
- `GET_VIRTUAL_DISK_INFO_PARENT_LOCATION`: "The paths to parent virtual disks. Valid only for differencing virtual disks."
  sdk-api:virtdisk/ne-virtdisk-get_virtual_disk_info_version.md:75-77
- `ParentLocation.ParentResolved`: "TRUE if the parent backing store was successfully resolved, FALSE if not." `ParentLocationBuffer`: "If
  ParentResolved is TRUE, contains the path of the parent backing store. If ParentResolved is FALSE, contains all of the parent paths present
  in the search list." sdk-api:virtdisk/ns-virtdisk-get_virtual_disk_info.md:101-112
- `ParentIdentifier`: "Unique identifier of the parent disk backing store." (ns-virtdisk-get_virtual_disk_info.md:114-117); version enum:
  "The unique identifier of the parent virtual disk. Valid only for differencing virtual disks." get_virtual_disk_info_version.md:79-81
- `ParentTimestamp`: "Internal time stamp of the parent disk backing store" (get_virtual_disk_info.md:119-122); enum: "The time stamp of the parent
  when the child virtual disk was created. Valid only for differencing virtual disks." get_virtual_disk_info_version.md:83-85
- `Identifier`: "This identifier is persistently stored in the virtual disk and will not change even if the virtual disk file is copied to another
  file." get_virtual_disk_info_version.md:70-73
- `ProviderSubtype` (`GET_VIRTUAL_DISK_INFO_PROVIDER_SUBTYPE`): "Provider-specific subtype", with the values 2 "Fixed", 3 "Dynamically expandable
  (sparse)" and 4 "Differencing". sdk-api:virtdisk/ns-virtdisk-get_virtual_disk_info.md:130-171
- `IsLoaded`: "currently mounted and in use" (get_virtual_disk_info.md:182-184); `FragmentationPercentage`: "The fragmentation level of the virtual disk"
  (get_virtual_disk_info.md:223-227; the enum has the same wording, get_virtual_disk_info_version.md:120-122); `Is4kAligned`
  (get_virtual_disk_info.md:175-178). Fragmentation is a measure of the virtual disk, not a validity result; how it is computed: `unobserved`.
- `Msvm_VirtualHardDiskSettingData.ParentIdentifier`: "The GUID used to uniquely identify the parent ... If the virtual hard disk does not have
  a parent, then this field is empty." (win32:HyperV_v2/msvm-virtualharddisksettingdata.md:263); `ParentTimestamp` (294); `ParentPath` (281);
  `VirtualDiskId` (415-421): setting it fails "If the VHD is not a VHDX VHD, or if the VHD is attached ... also fails if the passed value is
  malformed, that is, not a GUID or has all 0s ... silently succeeds if the passed value is the same as the current disk ID" (line 419).
- `Msvm_ImageManagementService.GetVirtualHardDiskSettingData` / `GetVirtualHardDiskState`: return values 0, 4096, 32768-32779 with no conditions;
  win32:HyperV_v2/getvirtualharddisksettingdata-msvm-imagemanagementservice.md:62-106;
  win32:HyperV_v2/getvirtualharddiskstate-msvm-imagemanagementservice.md:62-106. No validity or fragmentation result is stated on either page
  (the state object's page is not in the cache).
- `Get-VHD`: "Gets the virtual hard disk object associated with a virtual hard disk"; the note that on shared storage another host gets "an
  error that it is in use". learn:powershell__module__hyper-v__get-vhd.txt:43-45. No validity result.
- DiskPart `detail vdisk`: "Displays the properties of the selected virtual hard disk (VHD)." wsdocs:detail-vdisk.md:14. No validity result.

### Documented outcomes
| outcome | condition | pointer | status |
|---|---|---|---|
| `ParentResolved` = FALSE, buffer = all parent paths of the search list | the parent backing store could not be resolved | get_virtual_disk_info.md:101-112 | documented |
| `ParentResolved` = TRUE, buffer = the parent path | the parent backing store was resolved | same | documented |
| call returns an error | any failure; code unnamed | getvirtualdiskinformation.md:87-89 | documented; code `unobserved` |
| `VirtualDiskId` set refused | not VHDX; attached; malformed or all-zero GUID | msvm-virtualharddisksettingdata.md:419 | documented |

### Outcome -> on-disk forms
| outcome | forms | sureness |
|---|---|---|
| ParentResolved = FALSE | a differencing file whose parent cannot be resolved by the search list: parent missing at every locator path, or no path resolves to an accepted file | `stated` ("resolved" / "search list"); whether a parent found but rejected by the identity check also yields FALSE: `unobserved` (the page says only "successfully resolved") |
| ParentLocationBuffer lists the "search list" | the child's locator entries (relative_path, volume_path, absolute_win32_path), in the Windows resolution order of `ms-vhdx-reader.md` C8 | `inferred`: "parent paths present in the search list" is the locator's paths; the page does not name the keys |
| ParentIdentifier, ParentTimestamp | `parent_linkage` of the locator and the timestamp the child records; a child that is not differencing returns nothing valid | `inferred` for the key (the text says "unique identifier of the parent"); `stated` for "valid only for differencing" |
| Identifier | the VHDX Virtual Disk Id metadata item | `inferred` (persistently stored, survives copy: matches the item that identifies a disk; the page does not name the item) |
| ProviderSubtype 2 Fixed, 3 Dynamically expandable (sparse), 4 Differencing (`GET_VIRTUAL_DISK_INFO_PROVIDER_SUBTYPE`, ns-virtdisk-get_virtual_disk_info.md:130-171) | a fixed file (VHDX-BLOCK-006), a dynamic file (for example VHDX-BLOCK-007), a differencing file (VHDX-DIFF-001) | `stated` for the three values; which on-disk field decides the value (File Parameters HasParent for 4; LeaveBlockAllocated or the BAT states for 2 against 3) is `inferred`, no page names it |
| FragmentationPercentage | a property of file layout; not a corruption outcome | not an image outcome |

Note (wave-8 audit): ProviderSubtype is a documented result of the closed reader that names the type form of a file; VHDX-BLOCK-006 (fixed),
VHDX-BLOCK-007 and the dynamic bases (dynamic) and VHDX-DIFF-001 (differencing) are the forms it distinguishes. No `expected` value
changes: the catalog's vocabulary is accept or refuse, and the call reports a property, not a verdict.

### Not documented (`unobserved`)
- Any validity, damage or repair result; any code for a file whose headers, log, BAT or metadata are bad.
- What happens to GetVirtualDiskInformation on a broken chain (an error, or FALSE ParentResolved with success).
- How FragmentationPercentage is computed; whether the info calls write to the file or replay a log.

---------------------------------------------------------------------------------------------------------------------------------

## 6. The other Windows APIs that state what they do with an existing file

### Msvm_ImageManagementService methods (return-value table, all share the same codes 0, 4096, 32768-32779)
| method | restriction stated about the existing file | pointer |
|---|---|---|
| MergeVirtualHardDisk | "The child virtual hard disk must be offline"; only differencing VHD and differencing VHDX; user without VM-update permission "will fail" | win32:HyperV_v2/mergevirtualharddisk-msvm-imagemanagementservice.md:22, 120-125 |
| SetParentVirtualHardDisk | only differencing VHD / VHDX; `IgnoreIDMismatch`: "Indicates if the parent should be forcibly set when the virtual disk identifiers do not match ... if the new parent ... is not identical to the original parent, data corruption can occur"; `LeafPath` null if offline | win32:HyperV_v2/setparentvirtualharddisk-msvm-imagemanagementservice.md:55-65, 126-129 |
| ResizeVirtualHardDisk | "The virtual hard disk must be offline"; "The InvalidParameter error (32773) is returned if the MaxInternalSize value ... is less than the minimum value" (minimum = DiskSize + 512 - (DiskSize mod 512)); growth types listed | win32:HyperV_v2/resizevirtualharddisk-msvm-imagemanagementservice.md:20, 53, 118-124 |
| CompactVirtualHardDisk | only fixed VHDX, dynamic VHD/VHDX, differencing VHD/VHDX; "not automatically mounted" | win32:HyperV_v2/compactvirtualharddisk-msvm-imagemanagementservice.md:20, 153-159 |
| ConvertVirtualHardDisk | creates a new file; `Format` must match the extension; all six types allowed | win32:HyperV_v2/convertvirtualharddisk-msvm-imagemanagementservice.md:20, 55, 122-129 |
| SetVirtualHardDiskSettingData | only ParentPath, PhysicalSectorSize or VirtualDiskId, one per call | win32:HyperV_v2/setvirtualharddisksettingdata-msvm-imagemanagementservice.md:41 |

Outcome -> forms: the mismatch of "virtual disk identifiers" (SetParentVirtualHardDisk) is the one documented identity check on a chain
member: a replacement parent whose id differs from what the child records is refused unless `IgnoreIDMismatch`. `stated` as an
outcome of a set operation; the code returned is `unobserved` (no condition is tied to any of the 32768-32779 values). Mapping to forms:
a child whose parent_linkage does not match the parent's DataWriteGuid: `inferred` (the page says "virtual disk identifiers", and the
spec's identity check at open is parent_linkage against DataWriteGuid, `ms-vhdx-reader.md` C6; it is not established that the same check
is meant). Set-VHD states the same: `-IgnoreIdMismatch` "Specifies that the check for identifier mismatch between the parent and child
virtual hard disk is to be skipped." (learn:powershell__module__hyper-v__set-vhd.txt:154-155), with the example "even though
parentcopywithnewid.vhd has a different ID than the original parent of child1.vhd ... only when it is certain that the block contents of the
new and old parents are exactly the same. Otherwise data loss can occur." (set-vhd.txt:67-68); "This operation cannot be performed when the
virtual disk chain is attached." (set-vhd.txt:65). Parent of a chained disk, online mode needs LeafPath (set-vhd.txt:171).

### MergeVirtualDisk / merge-vdisk / Merge-VHD (what the pages say of the chain after the call)
- "any other differencing disks dependent on that parent will no longer be valid" and "the merged child disks are no longer considered
  valid": already in `createvirtualdisk.md` lines 416-423 and `ms-vhdx-reader.md` D9.
- Merge-VHD: "Merge is an offline operation; the virtual hard disk chain must not be attached"; after merging Child4 and Child3 into Child2,
  "Child4.vhdx and Child3.vhdx are not deleted, but are no longer valid virtual hard disk files after the operation."
  learn:powershell__module__hyper-v__merge-vhd.txt:36, 40
- DiskPart `merge vdisk`: "This command modifies the parent VHD. As a result, other differencing VHDs that are dependent on the parent will no longer be valid."
  wsdocs:merge-vdisk.md:14; must be chosen and detached (line 17).
- Outcome -> forms: a child whose parent was merged into after the child was created (the child's parent_linkage no longer matches the
  parent's DataWriteGuid); a merged-away child. `stated` that these become "no longer valid"; the form is `inferred` (the pages do not say
  the mechanism; the spec footnote 12, ms-vhdx:ms-vhdx.txt:614, names the linkage-update rule). What the stack then reports on opening such a file: `unobserved`.

### Other
- `AddVirtualDiskParent`: "adds the specified parent virtual hard disk to the head of the differencing chain" of a disk opened with CUSTOM_DIFF_CHAIN;
  failure: "an error code", none named. sdk-api:virtdisk/nf-virtdisk-addvirtualdiskparent.md:53-54, 72-73, 77-79. No page says it checks the parent's
  identity.
- `CompactVirtualDisk`, `ResizeVirtualDisk`, `ExpandVirtualDisk`, `MirrorVirtualDisk`, `SetVirtualDiskInformation`: guards are in `createvirtualdisk.md`
  (lines 361-452, 729-745); none states an outcome for a damaged or unusual existing file, other than SetVirtualDiskInformation's "fails when the
  ParentFilePath cannot be resolved" (createvirtualdisk.md:436-437).
- DiskPart `compact vdisk` ("only compact dynamically expanding VHDs that are detached or attached as read-only", wsdocs:compact-vdisk.md:23-25) and `expand vdisk`
  ("must be selected and detached", wsdocs:expand-vdisk.md:16): host-state conditions, not image outcomes.
- Optimize-VHD ("must not be attached or must be attached in read-only mode", learn:powershell__module__hyper-v__optimize-vhd.txt:35), Resize-VHD
  (IDE chain note, learn:powershell__module__hyper-v__resize-vhd.txt:47), Convert-VHD ("offline operation", learn:powershell__module__hyper-v__convert-vhd.txt:38):
  host-state conditions, not image outcomes.
- Hyper-V checkpoints: ".avhdx files ... You should not delete the .avhdx files directly" (windowsserverdocs:WindowsServerDocs/virtualization/hyper-v/checkpoints.md:163-165): a child file removed outside the product breaks the chain; no outcome stated.

### Not documented (`unobserved`)
- No page of this unit states a repair operation (no `Repair-VHD` page exists in the cache); the only "fix" documented is opening with
  NO_PARENTS / CUSTOM_DIFF_CHAIN and re-pointing the parent with `SetVirtualDiskInformation` / `SetParentVirtualHardDisk` / `Set-VHD -ParentPath`.
- No page states a log replay, header repair, checksum or BAT check performed by any of these APIs.

---------------------------------------------------------------------------------------------------------------------------------

## Master table: outcome -> on-disk forms (all APIs)

| # | outcome (API) | forms | sureness | note |
|---|---|---|---|---|
| T1 | chain-link broken, job error with child and parent properties (ValidateVirtualHardDisk) | differencing file whose parent is not found at any locator path | `stated` link broken; missing-file reading `inferred` | code of the job error `unobserved` |
| T2 | chain-link broken (same) | parent found but not accepted: parent_linkage matches neither linkage field of the parent's DataWriteGuid; parent not a VHDX | `inferred` | page does not define how a link breaks |
| T3 | 32787 Vhd differencing chain cycle detected (ValidateVirtualHardDisk) | parent locator chain that returns to a file already in it | `stated` name; locator forms `inferred` | only chain-specific numeric code in the sources |
| T4 | ParentResolved = FALSE with all search-list paths in the buffer (GetVirtualDiskInformation) | differencing file whose parent cannot be resolved | `stated`; rejected parent case `unobserved` | a result, not an error |
| T5 | open opens the child alone (OpenVirtualDisk NO_PARENTS / CUSTOM_DIFF_CHAIN) | a differencing file with a broken parent link, the child readable alone | `stated` | the repair route |
| T6 | Boolean "unusable" (Test-VHD) | any problem that makes the file or its chain unusable | `stated` scope, problems `unobserved` | polarity `inferred` |
| T7 | attach fails, "image file is not valid" (AttachVirtualDisk, DetachVirtualDisk) | invalid VHDX; undefined | `stated`; forms `unobserved` | code `unobserved` |
| T8 | child "no longer valid" (Merge-VHD, MergeVirtualDisk, merge vdisk) | merged-away child; other children of the merged parent | `stated`; mechanism `inferred` | after a merge only |
| T9 | identifier mismatch refused unless IgnoreIDMismatch (SetParentVirtualHardDisk, Set-VHD) | replacement parent whose id differs from the child's record | `stated` as set operation; link to parent_linkage `inferred` | |
| T10 | 1392 ERROR_FILE_CORRUPT (OpenVirtualDisk) | ISO image only | `stated` | no VHDX form |
| T11 | VirtualDiskId set refused (SetVirtualHardDiskSettingData) | non-VHDX file; attached disk; malformed or all-zero GUID | `stated` | an operation on a file, not a read |

## Not an image outcome (consolidated)
- 87 ERROR_INVALID_PARAMETER (all API parameter lists); 618, 6002, 665 (host volume); 2 ERROR_FILE_NOT_FOUND on SD media; missing
  SE_MANAGE_VOLUME_PRIVILEGE; already attached; provider not found; WMI 32769, 32772, 32774, 32777, 32778; UAC filtering; "in use" on shared
  storage (Get-VHD); Mount-DiskImage "being used by another process"; offline / detached requirements of Merge, Resize, Convert, Optimize,
  Compact, expand vdisk, merge vdisk; Test-VHD SharedDisk persistent-reservation result.

## What no page states, API by API (`unobserved`)
| API | not stated |
|---|---|
| ValidateVirtualHardDisk | any structure checked (checksums, headers, log, regions, metadata, BAT, sector bitmap, reserved fields); the job error value; the code for a missing parent; read-only replay |
| Test-VHD | all of the above; what makes the Boolean False; relation to the WMI method |
| OpenVirtualDisk | codes for any corrupt VHDX; what "virtual disk verification" checks; log replay; whether the default open fails on a broken chain |
| AttachVirtualDisk / DetachVirtualDisk | which invalid-file conditions; the code; log replay; writes on attach |
| GetVirtualDiskInformation, Get-VHD, GetVirtualHardDiskSettingData/State | any validity or damage result; the code on failure; whether a rejected parent gives ParentResolved FALSE |
| Merge / Set-parent / Resize / Compact / Convert / Optimize | outcome for a damaged file; the codes of the 32768-32779 set |
| Repair | no page exists |

## Corrections
Claims in the existing traces that these pages contradict or sharpen:
1. `ms-vhdx-reader.md` line 499, D7: "a cycle in the parent chain -> no sentence `unobserved`" and the record line 514 (`VHDX-INV-DIFF-014 -> D7 unobserved`).
   Contradicted in part: `ValidateVirtualHardDisk` documents the return value "Vhd differencing chain cycle detected" (32787)
   [win32:HyperV_v2/validatevirtualharddisk-msvm-imagemanagementservice.md:106]. A cycle is a documented refusal of the checker (Windows 8 / Server 2012
   and later). The open's own code for a cycle, and whether the reader (not the checker) refuses, stays `unobserved`.
2. `ms-vhdx-reader.md` lines 36-37, O8: "Which problems, and the result codes: `unobserved`" for Test-VHD. Still `unobserved` for the cmdlet; but the checker
   it fronts has a documented result set (this file, section 1): the codes (0, 4096, 32768-32779, 32787) and the broken-link job error with child
   and parent properties. The cmdlet's link to the method is not stated (section 2), so the sharpening applies to the method only.
3. `ms-vhdx-reader.md` line 498, D6: "parent unreachable (no path resolves), parent not a VHDX, middle disk missing or damaged -> the open of the chain fails,
   unless NO_PARENTS or CUSTOM_DIFF_CHAIN is used". Over-states: the pages say a broken link yields a job error from the checker
   [validate:111], that NO_PARENTS is "used to correct broken parent links" [open_virtual_disk_flag.md:66-67], and that the parent is "resolved" or not
   [get_virtual_disk_info.md:103]; none says the open fails or states a code, and none names "not a VHDX" or "damaged" as a link condition. Replace with: a
   broken link is reported by the checker as a job error naming child and parent; the open's failure and its code are `unobserved`; "not a VHDX" and "damaged"
   parents are `unobserved`.
4. `ms-vhdx-reader.md` line 35, O7: "No documented code for a corrupt VHDX: `unobserved`". Confirmed unchanged; the virtdisk pages and header carry no `ERROR_VHD_*` or
   `ERROR_VIRTDISK_*` name at all.
5. `createvirtualdisk.md` lines 245-252 (OpenVirtualDisk guards) does not list ERROR_FILE_CORRUPT (1392) (ISO only) or the header flags
   SUPPORT_COMPRESSED_VOLUMES / SUPPORT_ENCRYPTED_FILES / IGNORE_RELATIVE_PARENT_LOCATOR; completed in section 3. Not a contradiction.

DONE
