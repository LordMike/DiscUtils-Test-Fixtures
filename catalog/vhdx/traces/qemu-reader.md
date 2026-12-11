# Reader trace: qemu VHDX driver (qemu-img, qemu-io, qemu)
Sources: qemu@v11.1.4 (block/vhdx.c, block/vhdx.h, block/vhdx-endian.c; block/vhdx-log.c only for the call `vhdx_open` makes).  Kind: code

Conventions of this file. "open" is `vhdx_open` (qemu:block/vhdx.c:1013 vhdx_open). Every refusal returns a negative errno from `vhdx_open`
(after `vhdx_close` at 1126-1128); only some set an `Error` message, the others reach the caller as a bare errno (the message a tool prints for a
bare errno is made in the generic block layer, which is not in the pinned tree: `unobserved`). A "silent acceptance" is a field the code reads or skips
and never tests. Offsets in bytes. The qemu block layer (block/io.c, block.c, qemu-img.c, qemu-io.c) is not in the extracted sources: what a read past the end of the
protocol file returns, how `qemu-img` chooses read-only or read-write, and the text printed for a bare errno are `unobserved` below.

Order of `vhdx_open` [qemu:block/vhdx.c:1013-1129 vhdx_open]: (1) file identifier signature; (2) generate session GUID; (3) `vhdx_parse_header`; (4) `vhdx_parse_log`;
(5) `vhdx_open_region_tables`; (6) `vhdx_parse_metadata`; (7) total sectors and BAT size; (8) BAT read; (9) `vhdx_check_bat_entries` unless `BDRV_O_CHECK`;
(10) migration blocker. The log is parsed BEFORE the region table, so a log refusal hides every region, metadata and BAT defect.

## Probe and format selection
- Entry: `vhdx_probe` [qemu:block/vhdx.c:296-302 vhdx_probe], called by the block layer when no format is given.
- Branches:
  - `buf_size >= 8 && first 8 bytes == "vhdxfile"` -> score 100; anything else -> score 0 (the file is then not VHDX; with no `-f` it falls to raw) [qemu:block/vhdx.c:298-301 vhdx_probe].
  - With the format forced (`-f vhdx`) the probe is not used and `vhdx_open` does its own signature test (next section).
- Not checked: nothing past byte 8 (Creator, the header, any checksum) is probed [qemu:block/vhdx.c:298].
- Records whose `expected` this section decides: none name qemu. Derived: VHDX-IDENT-* and VHDX-INV-LAYOUT-001 (see "Outcomes for records that do not name qemu").

## File type identifier
- Entry: `vhdx_open` [qemu:block/vhdx.c:1037-1045 vhdx_open], every open mode (read-only and read-write alike).
- Branches:
  - `bdrv_pread(bs->file, 0, 8)` fails -> that errno [qemu:block/vhdx.c:1038-1041 vhdx_open].
  - first 8 bytes != `vhdxfile` -> -EINVAL, no message [qemu:block/vhdx.c:1042-1045 vhdx_open].
  - equal -> continue; a fresh `session_guid` is generated in memory (used as FileWriteGuid for the first header update) [qemu:block/vhdx.c:1050 vhdx_guid_generate].
- Not checked: the Creator field (bytes 8-519) and the reserved space of the 64 KB item are never read; only 8 bytes are read from offset 0 [qemu:block/vhdx.c:1038 vhdx_open]. A file shorter than 8 bytes: read result unobserved (block layer).
- Records whose `expected` this section decides: none name qemu.

## Header choice (`vhdx_parse_header`)
- Entry: `vhdx_parse_header` [qemu:block/vhdx.c:421-518 vhdx_parse_header], called once from `vhdx_open` [qemu:block/vhdx.c:1052 vhdx_open], every open mode.
- Branches, in code order:
  - Header 1: read 4096 bytes at 65536 (the checksum covers 4 KiB, the struct is 80 bytes); read error -> `goto fail` [qemu:block/vhdx.c:444-448 vhdx_parse_header].
  - Header 1 is valid only if ALL hold: CRC-32C over the 4096 bytes with the 4-byte field at offset 4 zeroed equals the stored value [qemu:block/vhdx.c:452, 200-214 vhdx_checksum_is_valid], `signature == "head"`, and `version == 1` [qemu:block/vhdx.c:454-455]; then its sequence number is kept. Otherwise header 1 is invalid with no error of its own.
  - Header 2: same read at 131072 and the same three tests [qemu:block/vhdx.c:461-476 vhdx_parse_header].
  - Only header 1 valid -> current = 0 (header at 64 KB), sequence numbers not compared [qemu:block/vhdx.c:480-481].
  - Only header 2 valid -> current = 1 [qemu:block/vhdx.c:482-483]. A lone valid header with SequenceNumber 0 is accepted the same way (no test on the value) [qemu:block/vhdx.c:480-483].
  - Neither valid -> `goto fail`: message "No valid VHDX header found" (errno text from `ret`, which is 0 here), `vhdx_open` then returns -EINVAL [qemu:block/vhdx.c:484-485, 510-511; 1053-1057 vhdx_open].
  - Both valid, `h1_seq > h2_seq` -> current = 0 [qemu:block/vhdx.c:490-491]; `h2_seq > h1_seq` -> current = 1 [qemu:block/vhdx.c:492-493]. Plain unsigned 64-bit compare: no 32-bit or signed variant, no wrap logic (h1_seq, h2_seq are `uint64_t` [qemu:block/vhdx.c:428-429]).
  - Both valid, equal sequence: `memcmp(header1, header2, 80 bytes) == 0` (the Disk2vhd form; the comparison includes the checksum field) -> current = 0, accepted [qemu:block/vhdx.c:495-500]; bytes differ -> `goto fail`, "No valid VHDX header found", -EINVAL [qemu:block/vhdx.c:501-503].
  - After a choice: the chosen header's (LogOffset, LogLength) are registered as an occupied region for later overlap tests, even when LogGuid is zero or LogLength is 0 [qemu:block/vhdx.c:506-507 vhdx_region_register].
- Not checked here: LogVersion, LogGuid, LogLength, LogOffset, FileWriteGuid, DataWriteGuid; header bytes 80-4095 (only covered by the CRC); the header that did not win (its values are never compared with the winner) [qemu:block/vhdx.c:452-476]. LogVersion, LogOffset and LogLength are tested in the log step, not here.
- Not checked: whether the file is at least 192 KB long; a short file reads back as whatever the block layer returns (`unobserved`, see the preamble).
- Records whose `expected` this section decides:
  - VHDX-HEADER-017 (both valid, byte-identical, equal sequence): equal-sequence branch with `memcmp == 0` -> current = 0, header at 64 KB, file opens [qemu:block/vhdx.c:498-500].
  - VHDX-HEADER-022 (one header valid, SequenceNumber 0): the "only one valid" branch -> current = that header, file opens [qemu:block/vhdx.c:480-483].
  - VHDX-INV-LAYOUT-100 and -103 do not decide here (region table).

## Log step as called from open (log internals are another unit's)
- Entry: `vhdx_parse_log(bs, s, &s->log_replayed_on_open, errp)` from `vhdx_open`, after the header and before the region table; arguments: the block state, the driver state, the address of `log_replayed_on_open`, `errp`. Called on every open, read-only or read-write [qemu:block/vhdx.c:1059-1062 vhdx_open; qemu:block/vhdx-log.c:758-837 vhdx_parse_log]. A negative return -> `goto fail` with that errno.
- Branches (the guards that run before any log byte is read):
  - `log_offset < 1 MiB || log_offset % 1 MiB != 0` -> -EINVAL, tested even when LogGuid is zero [qemu:block/vhdx-log.c:777-781 vhdx_parse_log].
  - `log_version != 0` -> -EINVAL, tested even when LogGuid is zero [qemu:block/vhdx-log.c:784-787 vhdx_parse_log].
  - LogGuid all zero -> no log, return 0 [qemu:block/vhdx-log.c:791-793]; LogLength == 0 -> no log, return 0 [qemu:block/vhdx-log.c:795-797]; LogLength not a multiple of 1 MiB -> -EINVAL (only reached when LogGuid is non-zero and LogLength non-zero) [qemu:block/vhdx-log.c:799-802].
  - Otherwise `vhdx_log_search` looks for an active sequence [qemu:block/vhdx-log.c:808 vhdx_log_search]; a failure there -> that errno (the search itself is the log unit's).
  - Active sequence found (`logs.valid`) and `bdrv_is_read_only(bs)` -> -EPERM, message "VHDX image file '<name>' opened read-only, but contains a log that needs to be replayed", hint "qemu-img check -r all"; nothing is written [qemu:block/vhdx-log.c:813-825 vhdx_parse_log].
  - Active sequence found and the node is writable -> `vhdx_log_flush` (replay) then `*flushed = true` [qemu:block/vhdx-log.c:826-831]. Replay writes the log's data, truncates the file if the log's LastFileOffset is larger, flushes, and resets the log (LogGuid zero) through `vhdx_update_headers` [qemu:block/vhdx-log.c:495-589 vhdx_log_flush, 111-118 vhdx_log_reset; first it calls `vhdx_user_visible_write`, line 510]. Outcomes of the replay are the log unit's.
  - No valid sequence found (LogGuid non-zero but nothing replayable) -> returns 0, the image opens and nothing is written [qemu:block/vhdx-log.c:813].
- Not checked: no check of the log region against the file length here; the log region is only used for the later overlap tests.
- Records whose `expected` this section decides (call-site branches only):
  - VHDX-LOG-003 (read-only parameter set): valid active sequence + read-only open -> refusal -EPERM with the message above, file unchanged [qemu:block/vhdx-log.c:813-825]. The replay itself is the log unit's.
  - VHDX-LOG-087 (LogLength zero, LogGuid zero): LogGuid-zero branch -> no log, returns 0 [qemu:block/vhdx-log.c:791-793] PROVIDED LogOffset is a non-zero multiple of 1 MiB and LogVersion is 0 (see Disagreements).
  - VHDX-LOG-088: replay of a full ring is the log unit's; not traced here.

## Region tables (`vhdx_open_region_tables`)
- Entry: `vhdx_open_region_tables` [qemu:block/vhdx.c:522-629 vhdx_open_region_tables], called from `vhdx_open` [qemu:block/vhdx.c:1064 vhdx_open], every open mode.
- Branches, in code order:
  - Read 64 KiB at 196608 (region table 1); read error -> that errno [qemu:block/vhdx.c:536-540]. Table 2 (262144) is never read, compared or used on open: `VHDX_REGION_TABLE2_OFFSET` is used only by the creator [qemu:block/vhdx.c:1897 blk_co_pwrite; qemu:block/vhdx.h:43 VHDX_REGION_TABLE2_OFFSET].
  - CRC-32C over the 64 KiB with the field at offset 4 zeroed != stored -> -EINVAL [qemu:block/vhdx.c:544-547].
  - `signature != "regi"` -> -EINVAL (tested after the checksum, so a wrong signature with a valid checksum reaches this test) [qemu:block/vhdx.c:551-554].
  - `entry_count > 2047` -> -EINVAL [qemu:block/vhdx.c:558-561]. 2047 is read; the entries end at 16 + 2047*32 = 65520, inside the 64 KiB.
  - Per entry, i = 0 .. entry_count-1, in this order [qemu:block/vhdx.c:563-617]:
    1. `file_offset` not a multiple of 1 MiB, or `length` not a multiple of 1 MiB, or `file_offset == 0` -> -EINVAL [qemu:block/vhdx.c:573-577]. `length == 0` passes (0 is a multiple); `file_offset` of 4 GiB or more passes (64-bit field).
    2. `vhdx_region_check(file_offset, length)`: against every registered region (the log, then each earlier entry, all entries, known or not): overlap when `!(start >= r->end || end <= r->start)` with `end = start + length` formed in 64 bits; overlap -> message "VHDX region A-B overlaps with region C-D" and -EINVAL [qemu:block/vhdx.c:581-584; 231-250 vhdx_region_check, end at 237]. Adjacent regions (end == start) do not overlap. A zero-length entry overlaps only when its offset lies strictly inside another region (`start < r->end` and `start > r->start`).
    3. The entry is registered [qemu:block/vhdx.c:586], so a later duplicate, or an unknown entry, is still tested for overlap with it.
    4. GUID == BAT GUID: already found -> -EINVAL; else remember the entry as the BAT region, `continue` [qemu:block/vhdx.c:589-598]. The Required field of the BAT entry is not inspected.
    5. GUID == metadata GUID: already found -> -EINVAL; else remember as metadata region, `continue` [qemu:block/vhdx.c:600-609]. Required not inspected.
    6. Unknown GUID: `data_bits & 1` set -> -ENOTSUP (no message); not set -> accepted and ignored, but already registered for overlap [qemu:block/vhdx.c:611-616]. Only bit 0 is tested: Required 0x2 is accepted, 0x3, 0x80000001, 0xFFFFFFFF refused.
  - After the loop: BAT entry not found, or metadata entry not found -> -EINVAL [qemu:block/vhdx.c:619-622]. An EntryCount of 0 lands here.
- Order effects: an unknown Required region that also overlaps another region is refused with -EINVAL (overlap, step 2) not -ENOTSUP (step 6) [qemu:block/vhdx.c:581-584 before 611-616]; a duplicate BAT entry that overlaps the first is refused by the overlap test first.
- Not checked: the Reserved field of the table header (offset 12) and of each entry; slots past EntryCount (never read); the entry's FileOffset+Length against the file length (a region may lie wholly or partly past the end of the file) [qemu:block/vhdx.c:563-617]; the order of the entries; the region table copy 2; any relation between table 1 and table 2.
- Records whose `expected` this section decides:
  - VHDX-REGION-003 (unknown region, Required 0): step 6 not-required -> accepted, ignored, registered for overlap [qemu:block/vhdx.c:611-616, 586].
  - VHDX-REGION-004 (EntryCount 2047): `entry_count > 2047` false -> read [qemu:block/vhdx.c:558].
  - VHDX-REGION-007 (FileOffset at or above 4 GiB): step 1 passes (aligned, non-zero), no limit on the value [qemu:block/vhdx.c:573-577]; the metadata table is then read at that 64-bit offset [qemu:block/vhdx.c:660-661].
  - VHDX-REGION-008 (Required bits other than bit 0): step 6 tests `& 1` -> 0x2 accepted, 0x3 / 0x80000001 / 0xFFFFFFFF refused -ENOTSUP [qemu:block/vhdx.c:611]. If the entry is a known GUID the field is not read at all.
  - VHDX-REGION-011 (BAT or metadata Length larger than needed): step 1-5 pass; the BAT is read for its full Length [qemu:block/vhdx.c:1091-1097]; the metadata region Length is never used [qemu:block/vhdx.c:660]. Opens.
  - VHDX-REGION-012 (Length 0xFFF00000): step 1 passes; `end` is a 64-bit sum [qemu:block/vhdx.c:237], so no wrap. For the metadata entry Length is unused. For the BAT entry qemu allocates `bat_rt.length` bytes (about 4095 MiB; -ENOMEM possible) and reads them [qemu:block/vhdx.c:1091-1100]; whether a read past the end of the file succeeds is the block layer's (`unobserved`).
  - VHDX-REGION-013 (zero-length entry): step 1 passes, step 2 passes unless the offset is strictly inside another region (then -EINVAL) [qemu:block/vhdx.c:239]. As the metadata entry the 64 KiB table is read without looking at Length [qemu:block/vhdx.c:660-661]; as the BAT entry, `bat_entries > 0 / 8` -> -EINVAL unless the BAT needs no entries [qemu:block/vhdx.c:1084].
  - VHDX-REGION-014 (Required 0 on the BAT entry): step 4 does not read `data_bits` -> accepted [qemu:block/vhdx.c:589-598].
  - VHDX-REGION-015 (two valid but different copies): only copy 1 is read [qemu:block/vhdx.c:536]; the file opens with copy 1's regions.
  - VHDX-REGION-017 (copy 1 zeroed, copy 2 valid): checksum of copy 1 fails -> -EINVAL, no fallback [qemu:block/vhdx.c:544-547].
  - VHDX-REGION-020 (last region ends at the end of the file): no region-vs-file-length test, tables and BAT/metadata read inside the file -> opens [qemu:block/vhdx.c:563-617].
  - VHDX-REGION-021 (copy 1 wrong signature with valid checksum): checksum passes, signature test -> -EINVAL, no fallback [qemu:block/vhdx.c:544-554].
  - VHDX-INV-LAYOUT-100 (a known required region missing): `!bat_rt_found || !metadata_rt_found` -> -EINVAL [qemu:block/vhdx.c:619-622].
  - VHDX-INV-LAYOUT-103 (known GUID in text byte order): the entry is read with `leguid_to_cpus` (fields 1-3 byte-swapped to host) and compared with `memcmp` to host-order constants [qemu:block/vhdx.c:567, 589; qemu:block/vhdx.h:83-84, 422-427], so a big-endian-written GUID matches neither known GUID; it is then an unknown entry: Required set -> -ENOTSUP (step 6), Required clear -> ignored and the open ends -EINVAL at the missing-region test [qemu:block/vhdx.c:611-622].

## Metadata table (`vhdx_parse_metadata`, table part)
- Entry: `vhdx_parse_metadata` [qemu:block/vhdx.c:650-884 vhdx_parse_metadata], called from `vhdx_open` [qemu:block/vhdx.c:1069], every open mode.
- Branches, in code order:
  - Read `VHDX_METADATA_TABLE_MAX_SIZE` = 65536 bytes at `metadata_rt.file_offset` (the region Length is not consulted) [qemu:block/vhdx.c:658-661; qemu:block/vhdx.h:246-249]; read error -> that errno.
  - `signature != "metadata"` -> -EINVAL [qemu:block/vhdx.c:670-673].
  - `entry_count * 32 > 65536 - 32` (the header is 32 bytes) -> -EINVAL; 2047 accepted, 2048 refused [qemu:block/vhdx.c:677-681].
  - Per entry, in table order (any order of Offset is fine) [qemu:block/vhdx.c:683-756]:
    - ItemID == File Parameters (CAA16737-...): seen before -> -EINVAL, else record it, `continue` [qemu:block/vhdx.c:689-697].
    - Virtual Disk Size (2FA54224-...) [qemu:block/vhdx.c:699-707], Page 83 (BECA12AB-...) [709-717], Logical Sector Size (8141BF1D-...) [719-728], Physical Sector Size (CDA348C7-...) [730-738], Parent Locator (A8D35F2D-...) [740-748]: each the same way, duplicate -> -EINVAL. The duplicate test is on ItemID alone: IsUser is not part of the key, so a user item with a known system ItemID is a duplicate -> -EINVAL (and a user item alone with that ItemID is taken as the system item).
    - Unknown ItemID: `data_bits & 0x04` (IsRequired) set -> -ENOTSUP, no message; clear -> ignored whatever IsUser and IsVirtualDisk say [qemu:block/vhdx.c:750-755].
  - After the loop `present != META_ALL_PRESENT` -> -ENOTSUP [qemu:block/vhdx.c:758-761]. META_ALL_PRESENT is the five bits 0x1F: File Parameters, Virtual Disk Size, Page 83, Logical Sector Size, Physical Sector Size, and NOT the Parent Locator bit (0x20) [qemu:block/vhdx.c:127-130]. The test is equality, so a Parent Locator entry present makes `present` 0x3F and ALSO yields -ENOTSUP here, whatever HasParent says.
- Not checked: ItemID flags of known items (IsUser, IsVirtualDisk, IsRequired are never tested on a known item); each entry's `offset` (the 64 KiB minimum, 4 KB alignment, containment in the region, overlap with other items, the Offset=0 when Length=0 rule), `length` (the 1 MB maximum, equality with the item's fixed size) and the entry Reserved word; the table header Reserved and Reserved2; the 1,024 user-entry limit; uniqueness of (ItemID, IsUser) beyond the ItemID-only duplicate test above; free space after the items [qemu:block/vhdx.c:683-756]. The Page 83 item's content is never read (only its table entry is recorded) [qemu:block/vhdx.c:709-717].
- Records whose `expected` this section decides: none names qemu here. Derived outcomes are in the last section.

## Metadata items: file parameters, sizes (`vhdx_parse_metadata`, item part)
- Entry: same function, after the table loop [qemu:block/vhdx.c:763-884 vhdx_parse_metadata].
- Branches, in code order:
  - Read 8 bytes (BlockSize, flags) at `file_parameters_entry.offset + metadata_rt.file_offset`; read error -> errno. There is no bounds test of `offset` against the table or the region [qemu:block/vhdx.c:763-772].
  - `data_bits & HasParent (0x02)`: Parent Locator entry present -> -ENOTSUP "temp, until differencing files are supported", but that line is reached only if the earlier equality test did not already refuse, which it always does when a locator is present; so in practice it is dead code [qemu:block/vhdx.c:783-788, 758-761]. HasParent set and no locator -> -EINVAL [qemu:block/vhdx.c:789-793]. Both before any size test.
  - LeaveBlockAllocated (0x01) and the other `data_bits` bits are not tested; fixed and dynamic images are opened identically [qemu:block/vhdx.c:774-775; the flag is used only by the creator, 1631].
  - Read VirtualDiskSize (8 bytes), LogicalSectorSize (4), PhysicalSectorSize (4) at `entry.offset + metadata_rt.file_offset`, each with its own read-error exit [qemu:block/vhdx.c:799-825].
  - `virtual_disk_size > 64 TiB` -> -EFBIG; exactly 64 TiB accepted [qemu:block/vhdx.c:827-831; qemu:block/vhdx.h:289].
  - `block_size < 1 MiB || block_size > 256 MiB` -> -EINVAL [qemu:block/vhdx.c:836-840; qemu:block/vhdx.h:280-281].
  - `logical_sector_size != 512` -> -ENOTSUP; this includes 4096 (valid in the spec), and any other value [qemu:block/vhdx.c:842-846].
  - Derived: `sectors_per_block = block_size / 512`; `chunk_ratio = 2^23 * 512 / block_size` [qemu:block/vhdx.c:850-853].
  - Power-of-two tests, each -> -EINVAL: logical sector size (always 512 here, cannot fail) [859-862], sectors per block [863-866] (this is the one a non-power-of-two BlockSize such as 3 MiB fails), chunk ratio [867-870], block size [872-875].
  - `vhdx_set_shift_bits` computes the shifts; success [qemu:block/vhdx.c:877-879, 277-283].
- Not checked: PhysicalSectorSize (read, stored, never tested: any value, including 0 and 1024, is accepted) [qemu:block/vhdx.c:817-834]; VirtualDiskSize being a multiple of the logical sector size (the total is floor-divided: `total_sectors = size >> 9`) [qemu:block/vhdx.c:1078]; reserved bits 2-31 of the File Parameters flags; Page 83 content; the item Length of each known item.
- Records whose `expected` this section decides: none names qemu. Derived outcomes in the last section.

## BAT size and read (`vhdx_open`, after metadata)
- Entry: `vhdx_open` [qemu:block/vhdx.c:1074-1112 vhdx_open], every open mode.
- Branches:
  - `total_sectors = virtual_disk_size >> 9` [qemu:block/vhdx.c:1078].
  - `vhdx_calc_bat_entries`: `data_blocks = ceil(size / block_size)`, `bitmap_blocks = ceil(data_blocks / chunk_ratio)` (computed, not used on the non-differencing path), `bat_entries = data_blocks + ((data_blocks - 1) >> chunk_ratio_bits)` in 32-bit unsigned arithmetic; the differencing formula (`bitmap_blocks * (chunk_ratio + 1)`) is taken only when `parent_entries` is set, which never happens on open [qemu:block/vhdx.c:890-904 vhdx_calc_bat_entries; qemu:block/vhdx.h:393]. With data_blocks == 0 (VirtualDiskSize 0) `data_blocks - 1` wraps to 0xFFFFFFFF and `bat_entries` becomes 0xFFFFFFFF >> chunk_ratio_bits (1,048,575 at block size 1 MiB, 268,435,455 at 256 MiB) [qemu:block/vhdx.c:894-901].
  - `bat_entries > bat_rt.length / 8` -> -EINVAL (BAT region too short) [qemu:block/vhdx.c:1084-1088]. A longer BAT region is accepted; entries past `bat_entries` are never read or checked.
  - Allocate `bat_rt.length` bytes; allocation failure -> -ENOMEM [qemu:block/vhdx.c:1091-1095]; read the whole region; read error -> errno [qemu:block/vhdx.c:1097-1100].
  - Convert the first `bat_entries` entries from little-endian [qemu:block/vhdx.c:1103-1105].
  - Unless `flags & BDRV_O_CHECK`: `vhdx_check_bat_entries(bs, NULL)`; a negative return -> open fails with it [qemu:block/vhdx.c:1107-1112]. With `BDRV_O_CHECK` (how qemu-img check opens the image, `unobserved` in qemu-img.c) the test is skipped at open and runs from `vhdx_co_check`.
  - Last: migration blocker added (no on-disk effect) [qemu:block/vhdx.c:1115-1121]. Differencing files: "TODO" [qemu:block/vhdx.c:1123].
- Not checked: that the BAT region lies inside the file; that the BAT length is a multiple of 8; that sector bitmap entries sit at the positions the chunk ratio gives; reserved bits 3-19 of any entry; uniqueness of FileOffsetMB.
- Records whose `expected` this section decides: none names qemu directly (BAT-010, BAT-043, BAT-042 derived below).

## BAT entry check (`vhdx_check_bat_entries`)
- Entry: `vhdx_check_bat_entries(bs, errcnt)` [qemu:block/vhdx.c:906-994 vhdx_check_bat_entries]. Called from open with `errcnt == NULL` (stop at the first error, return -EINVAL) [qemu:block/vhdx.c:1108] and from `vhdx_co_check` with `&result->corruptions` (count every error, keep going) [qemu:block/vhdx.c:2196].
- Branches, for each BAT index i < bat_entries:
  - Only entries whose State (`& 0x07`) is exactly 6 are examined: PAYLOAD_BLOCK_FULLY_PRESENT and, at a sector bitmap position, SB_BLOCK_PRESENT (same value) alike [qemu:block/vhdx.c:921-923; qemu:block/vhdx.h:229, 233]. Every other state is skipped without any test, whatever its FileOffsetMB.
  - `offset = entry & 0xFFFFFFFFFFF00000` (bytes). `block_length = MIN(block_size, total_sectors*512 - i*block_size)` where i is the BAT index (counting sector bitmap slots) and the subtraction is unsigned 64-bit, so it wraps to a huge value when `i*block_size` exceeds the disk size, giving `block_size`; the result is 0 when it equals the disk size [qemu:block/vhdx.c:923-930].
  - `offset > INT64_MAX - block_size` -> message "VHDX BAT entry I offset overflow", -EINVAL [qemu:block/vhdx.c:934-941].
  - `offset >= file_length` -> message "VHDX BAT entry I start offset O points after end of file (L). Image has probably been truncated.", -EINVAL [qemu:block/vhdx.c:946-955]. `file_length` is `bdrv_getlength` of the protocol file (an error -> message "Could not determinate VHDX image file size." and that errno, 915-918).
  - else `offset + block_length > file_length` -> message "... end offset ... points after end of file ...", -EINVAL [qemu:block/vhdx.c:956-966]. This is the partial-last-block tolerance: the file may stop before the end of the block when the block extends past the virtual disk size (single-chunk images; see Disagreements).
  - Overlap test of the payload block with registered regions (log region, region table entries, hence BAT and metadata; NOT other payload blocks and not the header section): `if (payblocks--)` is true for the first `chunk_ratio` examined entries, then the next examined entry is taken to be a sector bitmap entry, `payblocks` is reset to `chunk_ratio`, and that entry gets NO overlap test [qemu:block/vhdx.c:972-989]. The counter runs over entries in state 6, not over BAT indexes, so with sparse allocation the "bitmap" entry that is skipped is not the one at the bitmap position. Overlap -> -EINVAL (the region_check message printed) [qemu:block/vhdx.c:975-982; 231-250].
  - Offset 0 in state 6 passes the file-length tests (0 < file length) [qemu:block/vhdx.c:946]. The overlap test covers the whole block [offset, offset + BlockSize), here [0, BlockSize), against every registered region (log, BAT, metadata) [qemu:block/vhdx.c:975, 231-250]; every registered region starts at or above 1 MiB [qemu:block/vhdx.c:573-577], so with BlockSize 1 MiB the open succeeds and with a larger BlockSize it fails with -EINVAL ("VHDX region ... overlaps") if any region starts below BlockSize.
- In check mode every failing entry adds 1 to `corruptions`; the function's return value is ignored by `vhdx_co_check`, which always returns 0 [qemu:block/vhdx.c:937-940, 2196-2198].
- Not checked: duplicate FileOffsetMB across entries; a payload block overlapping another payload block or a sector bitmap block; payload entries at bitmap positions and vice versa; states 4, 5 and 7 (any state but 6); FileOffsetMB of states 0-3 and 5; reserved bits 3-19.
- Records whose `expected` this section decides:
  - VHDX-BAT-035 (last block FULLY_PRESENT, file ends inside it, past the end of the virtual disk): `offset + block_length > file_length` is false when the file reaches the end of the virtual disk and block_length is the remainder -> accepted [qemu:block/vhdx.c:929-931, 956]; with a chunk boundary before it, see Disagreements.

## Payload block states on read (`vhdx_co_readv`, `vhdx_block_translate`)
- Entry: `vhdx_co_readv(bs, sector_num, nb_sectors, qiov)` [qemu:block/vhdx.c:1197-1262 vhdx_co_readv]; every guest read of a VHDX node goes through it. Same in read-only and read-write.
- Branches, per loop pass (one pass per payload block touched):
  - `params.data_bits & HasParent` -> -ENOTSUP (unreachable after a successful open: HasParent is refused in open) [qemu:block/vhdx.c:1214-1217].
  - `vhdx_block_translate`: `bat_idx = sector >> sectors_per_block_bits`, then `bat_idx += bat_idx >> chunk_ratio_bits` (skips the sector bitmap slot after each `chunk_ratio` payload entries: payload block p is at BAT index `p + p / chunk_ratio`) [qemu:block/vhdx.c:1147, 1154]. `file_offset = entry & 0xFFFFFFFFFFF00000` [qemu:block/vhdx.c:1168]. If `file_offset == 0` the function returns early, so the in-block offset is NOT added [qemu:block/vhdx.c:1173-1175]; otherwise `file_offset += block_offset` [qemu:block/vhdx.c:1182]. `assert(bat_idx < bat_entries)` holds for any sector below `total_sectors` [qemu:block/vhdx.c:1167].
  - State `& 0x07` == 0 (NOT_PRESENT), 1 (UNDEFINED), 2 (ZERO), 3 (UNMAPPED), 5 (UNMAPPED_v095) -> the buffer is filled with zeroes; FileOffsetMB is ignored [qemu:block/vhdx.c:1226-1233; qemu:block/vhdx.h:224-228].
  - State 6 (FULLY_PRESENT) -> read `sectors_avail * 512` bytes from the protocol file at `file_offset` [qemu:block/vhdx.c:1234-1243]. With FileOffsetMB 0 this reads from file offset 0 (the file identifier and headers) and ignores the position inside the block [qemu:block/vhdx.c:1173-1175, 1236].
  - State 7 (PARTIALLY_PRESENT) -> -EIO, no message; state 4 and any other value -> -EIO (the `default`) [qemu:block/vhdx.c:1244-1250].
  - The sector bitmap entry of a chunk is never consulted by a read [qemu:block/vhdx.c:1154, 1225].
- An out-of-range offset: `vhdx_co_readv` itself tests nothing against `total_sectors`; requests beyond the end of the virtual disk are rejected before the driver by the generic block layer (`unobserved`: block/io.c is not in the pinned tree). A read touching a FULLY_PRESENT block whose data lies past the end of the protocol file is possible only when the open-time BAT check was skipped (`BDRV_O_CHECK`) or for the tolerated partial last block; the bytes returned past the end of the file are the block layer's (`unobserved`).
- Not checked: reserved bits 3-19 of the entry (masked away); that FileOffsetMB is 0 in the zero-content states; that a FULLY_PRESENT block starts at or after 1 MiB (the write path tests `< 1 MiB` -> -EFAULT [qemu:block/vhdx.c:1460-1463], the read path does not).
- Records whose `expected` this section decides: none names qemu (BLOCK-004, -010, -012 .. -020, INV-BAT-005, -007, -062 derived below).

## Check (`qemu-img check`)
- Entry: `vhdx_co_check` [qemu:block/vhdx.c:2186-2199 vhdx_co_check], registered as `.bdrv_co_check` [qemu:block/vhdx.c:2277].
- Branches:
  - `log_replayed_on_open` -> `result->corruptions_fixed++` [qemu:block/vhdx.c:2192-2194].
  - `vhdx_check_bat_entries(bs, &result->corruptions)`: every failing entry increments `corruptions`; the return value is discarded [qemu:block/vhdx.c:2196].
  - Returns 0 whatever was counted; the `fix` mode argument is not used (the comment says log replay already happened in open for a writable image) [qemu:block/vhdx.c:2179-2185, 2198].
- What it does not check: headers, region tables and metadata (those can only fail the open itself); sector bitmaps; whether payload blocks overlap each other; unreferenced blocks or leaked space. The log is replayed by the open, not by the check.
- Records whose `expected` this section decides: none names the qemu checker; derived: VHDX-INV-BAT-015, -060, VHDX-BAT-035.

## What a read-write open changes on disk
- Entry: `vhdx_open` itself writes nothing: no header update, no GUID change, no log reset, unless the log is replayed [qemu:block/vhdx.c:1013-1129; `vhdx_close` frees memory only, 996-1011].
- With a replayable log on a writable node: the replay's writes, then the headers are updated with LogGuid zero (log reset) and, because replay calls `vhdx_user_visible_write`, a new DataWriteGuid [qemu:block/vhdx-log.c:510, 586, 111-118]. Detail is the log unit's.
- First guest write (not an open): `vhdx_user_visible_write` -> `vhdx_update_headers(generate_data_write_guid = true, log_guid NULL)` once per open [qemu:block/vhdx.c:1341-1349, 1373]. `vhdx_update_headers` runs `vhdx_update_header` twice [qemu:block/vhdx.c:407-417]. Each pass: picks the non-current header, sets its SequenceNumber to current + 1, FileWriteGuid = the session GUID, DataWriteGuid = a newly generated GUID (a fresh one in each pass, so the two copies end with different DataWriteGuids), then writes only the 80-byte struct with the checksum recomputed over the 4 KiB it read back; the written header becomes current [qemu:block/vhdx.c:356-401 vhdx_update_header, 311-348 vhdx_write_header]. Net: both headers rewritten, current SequenceNumber + 2, LogGuid kept, LogVersion/LogOffset/LogLength kept.
- A BAT-changing write also writes through the log and sets LogGuid (log unit).
- Not on open: the region tables, metadata, file identifier are never rewritten by the reader.

## Other driver entry points that affect what a reader sees
- `vhdx_has_zero_init`: `bat_entries == 0` -> 1; first entry state 6 -> the protocol file's answer (fixed); else 1 [qemu:block/vhdx.c:2201-2223]. Reads only `bat[0]`.
- `vhdx_co_get_info`: cluster size = block size [qemu:block/vhdx.c:1186-1194].
- `vhdx_reopen_prepare`: no checks [qemu:block/vhdx.c:1131-1135].

## Outcomes for records that do not name qemu (derived from the branches above; not a decision of those records)
This table is for the reviewer; the brief asks only for records that name qemu. Each row is the qemu outcome of the form the record describes.

| record(s) | form | qemu outcome | pointer |
|---|---|---|---|
| VHDX-IDENT-001..006, INV-LAYOUT-001 | file identifier | opens when the first 8 bytes are `vhdxfile`, whatever Creator and the reserved space hold; bad signature -> -EINVAL | qemu:block/vhdx.c:1042-1045 |
| VHDX-HEADER-001..005, -014, -015 | normal header pairs, one-valid-header forms | as in "Header choice" | qemu:block/vhdx.c:480-504 |
| VHDX-HEADER-006, -007, -018 | SequenceNumber at or above 2^32, 2^63, all ones | unsigned 64-bit compare: the larger number wins | qemu:block/vhdx.c:490-493 |
| VHDX-HEADER-010, INV-LAYOUT-008 | LogVersion non-zero, LogGuid zero | -EINVAL (the LogVersion test runs before the LogGuid test) | qemu:block/vhdx-log.c:784-787 |
| VHDX-HEADER-009 | LogGuid non-zero | log search runs (log unit) | qemu:block/vhdx-log.c:808 |
| VHDX-HEADER-011, -005, VHDX-LAYOUT-006 | header reserved bytes non-zero, valid CRC | accepted (bytes are covered by the CRC, never inspected) | qemu:block/vhdx.c:452 |
| INV-LAYOUT-002, -003, -009 | no valid header (bad signature, CRC, Version != 1) | -EINVAL "No valid VHDX header found" if neither header is valid | qemu:block/vhdx.c:484-485, 510-511 |
| INV-LAYOUT-004 | equal sequence, headers differ | -EINVAL "No valid VHDX header found" | qemu:block/vhdx.c:501-503 |
| INV-LAYOUT-013..015 | region table signature, CRC, EntryCount > 2047 | -EINVAL, checksum tested first | qemu:block/vhdx.c:544-561 |
| INV-LAYOUT-016 | duplicate known GUID | -EINVAL | qemu:block/vhdx.c:591-594, 602-605 |
| INV-LAYOUT-017, -018, -023 | offset or length not 1 MiB aligned, offset below 1 MiB | -EINVAL | qemu:block/vhdx.c:573-577 |
| INV-LAYOUT-019 | unknown Required region | -ENOTSUP (-EINVAL first if it also overlaps) | qemu:block/vhdx.c:611-616 |
| INV-LAYOUT-020, -024, -101 | regions overlapping each other or the log | -EINVAL (message "VHDX region ... overlaps"); overlap with the header section is caught only as offset 0 or below 1 MiB at step 1 | qemu:block/vhdx.c:581-584 |
| INV-LAYOUT-102 | region reaches past the end of the file | not tested; the BAT or metadata read then depends on the block layer (`unobserved`) | qemu:block/vhdx.c:563-617 |
| INV-META-001, -003 | metadata signature, EntryCount > 2047 | -EINVAL | qemu:block/vhdx.c:670-681 |
| INV-META-004 | duplicate known ItemID | -EINVAL (IsUser ignored) | qemu:block/vhdx.c:689-748 |
| INV-META-005..010, -059 | entry Offset, Length, containment, overlap, user-entry count, item size | not validated | qemu:block/vhdx.c:683-756 |
| INV-META-045, VHDX-META-008 | unknown item: Required set / clear | -ENOTSUP / ignored | qemu:block/vhdx.c:750-755 |
| INV-META-048 | a required known item missing | -ENOTSUP | qemu:block/vhdx.c:758-761 |
| VHDX-META-001, -002, -027, PARAM-003, -004, DIFF-*, PLOC-* | a Parent Locator entry present (with or without HasParent) | -ENOTSUP at the item-presence test | qemu:block/vhdx.c:758-761 |
| INV-META-016 | HasParent set, no Parent Locator entry | -EINVAL | qemu:block/vhdx.c:789-793 |
| VHDX-META-024, -036 etc. | known item with odd flags or touching items | accepted (flags and offsets not validated) | qemu:block/vhdx.c:689-748 |
| INV-META-013, -024, -014, VHDX-PARAM-005 | BlockSize < 1 MiB, > 256 MiB, not a power of two | -EINVAL (power-of-two failure is caught at the sectors-per-block test) | qemu:block/vhdx.c:836-840, 863-866 |
| VHDX-PARAM-026, -027 | BlockSize exactly 1 MiB, 256 MiB | accepted | qemu:block/vhdx.c:836-840 |
| INV-META-019, VHDX-PARAM-010, -025, SBM-015, DIFF-025, REGION-019 | logical sector size 4096 (or any value other than 512) | -ENOTSUP | qemu:block/vhdx.c:843-846 |
| INV-META-020, VHDX-PARAM-011 | PhysicalSectorSize 4096, or any other value | accepted | qemu:block/vhdx.c:817-834 |
| INV-META-017 | VirtualDiskSize not a multiple of the sector size | accepted, `total_sectors` floors | qemu:block/vhdx.c:1078 |
| INV-META-018 | VirtualDiskSize above 64 TiB | -EFBIG (exactly 64 TiB: accepted) | qemu:block/vhdx.c:828-831; VHDX-SIZE-002 |
| VHDX-SIZE-005 | VirtualDiskSize 0 | `bat_entries` wraps to 0xFFFFFFFF >> chunk_ratio_bits; -EINVAL unless the BAT region holds that many entries | qemu:block/vhdx.c:894-901, 1084 |
| VHDX-PARAM-001, -002, -020 | dynamic, fixed, fixed with sparse BAT | opened identically; LeaveBlockAllocated ignored | qemu:block/vhdx.c:774-775 |
| VHDX-PARAM-029, META-038, -039 | reserved bits of File Parameters, table header, entry | ignored | qemu:block/vhdx.c:774-775 |
| INV-BAT-010 | BAT region too short for the entries | -EINVAL | qemu:block/vhdx.c:1084-1088 |
| VHDX-BAT-010, -043 | BAT longer than its entries; exact length | accepted | qemu:block/vhdx.c:1084 |
| VHDX-BAT-070, -033, -012, INV-BAT-015, -060 | FULLY_PRESENT block ending exactly at EOF / at 1 MiB / above 4 GiB / starting past EOF or ending past it | the first three accepted; the last two -EINVAL at open ("points after end of file"), counted (not fatal) in check | qemu:block/vhdx.c:946-966, 2196 |
| INV-BAT-003 | FULLY_PRESENT with FileOffsetMB 0 | open overlap-tests [0, BlockSize) against log, BAT and metadata: accepted with BlockSize 1 MiB, -EINVAL if a region starts below BlockSize; if opened, a read of it returns file offset 0 bytes (header section) | qemu:block/vhdx.c:946, 1173-1175, 1236 |
| INV-BAT-002, VHDX-BLOCK-002, -003 | duplicate offsets, unaligned to block size, any order | not tested; accepted | qemu:block/vhdx.c:972-982 |
| INV-BAT-004 | payload block overlapping log, BAT or metadata region | -EINVAL at open (no test against other blocks, and the skipped "bitmap" entry of each run of `chunk_ratio` is not tested) | qemu:block/vhdx.c:972-989 |
| INV-BAT-005, -007 | states 4, 5 / 7 in a payload entry | open accepts; read: 5 -> zeroes, 4 and 7 -> -EIO | qemu:block/vhdx.c:1226-1250 |
| INV-BAT-006, -008, -009, SBM-* | sector bitmap entries of any state | never consulted by reads; state 6 examined at open like a payload entry (file-length test only for the entries not skipped by `payblocks`) | qemu:block/vhdx.c:921-989 |
| VHDX-BLOCK-004, -010, -012, -015, -018, -020 | NOT_PRESENT, ZERO, UNDEFINED, UNMAPPED with offset 0 | read as zeroes | qemu:block/vhdx.c:1226-1233 |
| VHDX-BLOCK-013, -016, INV-BAT-062 | UNDEFINED, UNMAPPED, NOT_PRESENT, ZERO with FileOffsetMB non-zero | read as zeroes, offset ignored, open does not test it | qemu:block/vhdx.c:921-923, 1226-1233 |
| INV-BAT-001, -071 | reserved bits 3-19 non-zero | masked away; no effect | qemu:block/vhdx.c:1225, 1168 |

## Disagreements with the catalog
- VHDX-LOG-087: record says the file is expected to open with the log region empty and "qemu skips the log when LogGuid or LogLength is zero"; source says the LogOffset test (`< 1 MiB` or not a multiple of 1 MiB) and the LogVersion test run first, even with LogGuid zero, so a build that leaves LogOffset 0 or LogVersion non-zero is refused with -EINVAL [qemu:block/vhdx-log.c:777-787]. Agrees if LogOffset is a non-zero multiple of 1 MiB and LogVersion is 0.
- VHDX-BAT-035: record says qemu accepts a last FULLY_PRESENT block that the file contains only partially when the missing part lies past the end of the virtual disk; source says this holds for an image without sector bitmap slots before the block. `block_length` uses the BAT index i (which counts bitmap slots) rather than the payload index, so for a block that follows one or more bitmap slots `total*512 - i*block_size` is smaller, zero or wrapped: a partial last block in an image of more than one chunk is refused (wrap gives a full `block_size` requirement), and when the disk size is an exact multiple of the block size and exactly one bitmap slot precedes the last block (`i` = payload index + 1) its `block_length` is 0 and only the start offset is tested [qemu:block/vhdx.c:929-931, 956-966].
- VHDX-REGION-013: record says a zero-length entry "cannot overlap"; source says a zero-length entry whose offset lies strictly inside another region (or the log region) is refused as an overlap; at or outside the boundaries it passes [qemu:block/vhdx.c:239].
- VHDX-REGION-012: record leaves open whether the sum FileOffset + Length is formed in 64 bits; source: it is [qemu:block/vhdx.c:237]. Not a disagreement, an answer. As BAT the 4 GiB allocation and read follow [qemu:block/vhdx.c:1091-1100].
- VHDX-LOG-003: the record's read-only parameter set lists three possible outcomes; qemu's is the refusal (-EPERM) [qemu:block/vhdx-log.c:813-825]. Not a disagreement; the outcome is now known.
- Pilot trace `catalog/vhdx/traces/qemu-img.md:269-270`: "the five known items (all but Parent Locator) must all be present"; source: the test is equality with 0x1F, so a present Parent Locator entry also refuses the open with -ENOTSUP, with or without HasParent [qemu:block/vhdx.c:127-130, 758-761]. The line at 271 (Parent Locator present -> -ENOTSUP at the HasParent test) is therefore reached only in name; the same errno is returned earlier. HasParent set with no locator is the only way to reach the -EINVAL at 791.

## Forms no record covers
- Region entry that is a zero-length region strictly inside another region (or the log region): -EINVAL [qemu:block/vhdx.c:239]. Nearest: VHDX-REGION-013, VHDX-INV-LAYOUT-020.
- Unknown Required region that also overlaps another region: -EINVAL (overlap) rather than -ENOTSUP [qemu:block/vhdx.c:581-584, 611-616]. Nearest: VHDX-INV-LAYOUT-019, -020.
- Metadata table whose entries carry known ItemIDs twice with different IsUser (a user item with a system ItemID): -EINVAL as a duplicate [qemu:block/vhdx.c:689-748]. Nearest: VHDX-USERMETA-007, VHDX-INV-META-004.
- A Parent Locator entry on a file with HasParent clear: -ENOTSUP (not accepted as an orphan item) [qemu:block/vhdx.c:758-761]. Nearest: VHDX-META-027. (Covered by the record's form, but its outcome differs from a tolerant reader.)
- `bat_entries` wrap for a zero-sized disk, and BAT length versus it [qemu:block/vhdx.c:894-901, 1084]. Nearest: VHDX-SIZE-005.
- BAT entry FULLY_PRESENT with FileOffsetMB 0: open succeeds only if no registered region starts below BlockSize (the block [0, BlockSize) is overlap-tested); if it opens, a read returns bytes from file offset 0 without the in-block offset [qemu:block/vhdx.c:946, 1173-1175, 1236]. Nearest: VHDX-INV-BAT-003.
- Run of `chunk_ratio` fully present entries followed by one more fully present entry: the extra entry is treated as a sector bitmap entry and gets no region-overlap test, wherever it sits in the BAT [qemu:block/vhdx.c:972-989]. Nearest: VHDX-BAT-003, VHDX-INV-BAT-004.
- Last block of a disk whose size is an exact multiple of the block size, with exactly one bitmap slot before it (more than one chunk, at most two): `block_length` 0, so a FULLY_PRESENT entry for it passes the end-of-file test with only its start offset inside the file [qemu:block/vhdx.c:929-930, 956]. Nearest: VHDX-BAT-004, VHDX-BAT-070.
- LogOffset below 1 MiB or not a multiple of 1 MiB with LogGuid zero: -EINVAL; LogLength not a multiple of 1 MiB with LogGuid non-zero: -EINVAL [qemu:block/vhdx-log.c:777-781, 799-802]. Nearest: VHDX-HEADER-009, VHDX-LOG-087 (log unit).
- Header with Version != 1 but a valid checksum and signature is treated as an invalid header, not refused by itself; if the other header is valid it is used [qemu:block/vhdx.c:454-455, 480-483]. Nearest: VHDX-INV-LAYOUT-009 (an invariant; the "other header good" form is HEADER-003/-004 with another cause).
- `qemu-img check` on an image with a bad BAT entry: counted corruption, exit 0 from the driver, file not changed [qemu:block/vhdx.c:2186-2199]. Nearest: VHDX-INV-BAT-015, -060 (no record states the checker outcome).
- Metadata region of Length shorter than 64 KiB (the table is still read as 64 KiB) [qemu:block/vhdx.c:660-661]. Nearest: VHDX-REGION-010, -013.
- Known item whose `offset` or `length` points outside the metadata region or past the end of the file: read at `offset + region offset` with no bounds test [qemu:block/vhdx.c:763-768, 799-825]. Nearest: VHDX-INV-META-006, -059.

## Unobserved (outside the pinned tree)
- What a read past the end of the protocol file returns (zero-fill or error) for the header, region table, metadata table, BAT and payload reads [block layer, not in the extracted tree].
- The message text a tool prints for a bare errno (-EINVAL, -ENOTSUP, -EFBIG without an `Error`), and which messages reach the user.
- Whether `qemu-img check` opens read-only or read-write without `-r`, and whether it sets `BDRV_O_CHECK` (qemu-img.c is not in the extracted tree); what `qemu-io` and `qemu-img info` do by default.
- The rejection of reads beyond the virtual disk size (block layer).
