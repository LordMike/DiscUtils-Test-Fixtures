# Trace: qemu-img (qemu's VHDX driver: create, open, log replay, data writes)
Sources: qemu@v11.1.4 (block/vhdx.c, block/vhdx.h, block/vhdx-log.c, block/vhdx-endian.c, qapi/block-core.json, docs/system/qemu-block-drivers.rst.inc, docs/tools/qemu-img.rst).  Kind: code

Writer name: `qemu-img`. All line numbers are those of the tag above. `qemu-img.c`, `block.c`, `file-posix.c`, `file-win32.c`
and `include/qemu/units.h` are not in the sources: the command-line front end (option parsing up to `vhdx_co_create_opts`, the
exact error text qemu-img prints, protocol-layer `has_zero_init`, the value of `MiB`) is `unobserved` (named in the summary).
Rules file question not answered by `rules.md`: none that blocks; points for the orchestrator are marked "NOTE for catalog".

## Overview of the creation path (shared by every create section)

- Path: `qemu-img create -f vhdx [-o ...] file size` -> [front end: unobserved] -> `bdrv_vhdx.bdrv_co_create_opts` =
  `vhdx_co_create_opts` [qemu:block/vhdx.c:2090 vhdx_co_create_opts; 2274-2275 bdrv_vhdx table] ->
  `qemu_opts_to_qdict_filtered` + key renames `log_size`->`log-size`, `block_size`->`block-size`, `block_state_zero`->`block-state-zero`
  [vhdx.c:2099-2112] -> `bdrv_co_create_file` creates the empty protocol file [vhdx.c:2115] -> opens it [vhdx.c:2120] -> QAPI
  visit to `BlockdevCreateOptionsVhdx` [vhdx.c:2131-2142; qemu:qapi/block-core.json:5489 BlockdevCreateOptionsVhdx] -> silent
  rounding [vhdx.c:2144-2167] -> `vhdx_co_create` [vhdx.c:1928] which validates [1950-2019] and then writes, in this order:
  (A) file identifier [2035-2055], (B)(C) both headers via `vhdx_create_new_headers` [2059; 1533], (D)(E)(G) region tables, BAT
  via `vhdx_create_new_region_table` -> `vhdx_create_bat` [2066; 1811; 1883; 1719], (H) metadata via `vhdx_create_new_metadata`
  [2074; 1599]. The log region (F) is never written [vhdx.c:2065 comment "(F) created as by-product"].
- Layout comment of the writer: A File ID 0, B Header 1 64 KiB, C Header 2 128 KiB, D Region Table 1 192 KiB, E Region Table 2 256 KiB,
  F log at 1 MiB, G BAT, H metadata, then data [qemu:block/vhdx.c:1910-1926 vhdx_co_create layout comment].
- The first 1 MiB is the header section [qemu:block/vhdx.h:45 VHDX_HEADER_SECTION_END]; each of the five header blocks is 64 KiB
  [vhdx.h:37-43].
- There is no differencing creation, no logical-sector-size option and no physical-sector-size option: see the sections below.

## `size` (virtual disk size argument)

- Path: positional size / `-o size=` is `BLOCK_OPT_SIZE`, type `QEMU_OPT_SIZE` [vhdx.c:2229-2233 vhdx_create_opts] -> qdict key `size` ->
  `create_options->u.vhdx.size` [vhdx.c:2150] -> `image_size` [vhdx.c:1950] -> used in metadata, BAT calculation, fixed-file length.
- Guards:
  - Rounded UP to a multiple of 512 silently: `ROUND_UP(size, BDRV_SECTOR_SIZE)` [vhdx.c:2150-2151]. So `size=1` gives 512; `size=0` stays 0.
  - `image_size > VHDX_MAX_IMAGE_SIZE` (64 TiB, `(uint64_t)64 * TiB`) -> error "Image size too large; max of 64TB", -EINVAL, nothing
    written beyond the empty file [vhdx.c:1951-1954; vhdx.h:289]. Exactly 64 TiB is accepted (the test is `>`).
  - The size is NOT rounded to the block size: a size that is not a multiple of the block size gives a partial last payload block
    (BAT entry count uses DIV_ROUND_UP) [vhdx.c:894-895 vhdx_calc_bat_entries].
  - Size 0: `vhdx_calc_bat_entries` computes `data_blocks_cnt = 0`, then `(data_blocks_cnt - 1) >> chunk_ratio_bits` on a `uint32_t`, i.e.
    `0xFFFFFFFF >> chunk_ratio_bits` extra entries [vhdx.c:892-901]. For an 8 MiB block (ratio bits 9) that is 8,388,607 entries =
    a 64 MiB BAT region [vhdx.c:1860 rt_bat->length ROUND_UP]. Derived from the code only: whether the front end lets size 0 through
    is `unobserved`; whether the result opens (see `vhdx_open`: `bat_entries > bat_rt.length/8` passes by construction) is `unobserved`.
- Defaults: none (size is required by the front end: unobserved).
- Writes: `VirtualDiskSize` item = `cpu_to_le64(image_size)` [vhdx.c:1637]; BAT entry count and BAT region length [vhdx.c:1843, 1860];
  fixed file length [vhdx.c:1750].
- Parameter rules: the size also picks the default block size (see `block_size`).
- Unobserved: the front end's own maximum / parse limits and error text.

## `block_size`

- Path: option `block_size`, `QEMU_OPT_SIZE`, `.def_value_str = stringify(0)` ("0 means auto-calculate based on image size")
  [vhdx.c:2240-2246] -> renamed `block-size` -> `create_options->u.vhdx.block_size` / `has_block_size` -> `vhdx_co_create` -> passed to
  `vhdx_create_new_region_table` and `vhdx_create_new_metadata` [vhdx.c:2066, 2074] -> `FileParameters.BlockSize` [vhdx.c:1629].
- Guards, in `vhdx_co_create_opts` (applied only when the key is present; the default 0 is present) [vhdx.c:2157-2167]:
  1. `block_size = ROUND_UP(block_size, MiB)` (up to a multiple of 1 MiB, NOT up to a power of two): `block_size=512K` -> 1 MiB;
     `block_size=1` -> 1 MiB; `block_size=3M` stays 3 MiB; `block_size=2500K` -> 3 MiB.
  2. if the rounded value is 0 -> `has_block_size = false` (auto) [vhdx.c:2161-2163].
  3. if > 256 MiB -> clamped to `VHDX_BLOCK_SIZE_MAX` = 256 MiB [vhdx.c:2164-2166; vhdx.h:281]. So `block_size=512M` yields 256 MiB, no error.
- Guards, in `vhdx_co_create` [vhdx.c:2007-2019] (the only checks `blockdev-create` gets, since it skips the rounding above):
  - `block_size < MiB || block_size % MiB != 0` -> "Block size must be a multiple of 1 MB", -EINVAL [2007-2010].
  - `!is_power_of_2(block_size)` -> "Block size must be a power of two", -EINVAL [2011-2014]. Reached by `qemu-img create -o block_size=3M`
    (3 MiB is not a power of two): the create FAILS, the empty protocol file already exists at that point [vhdx.c:2115 before 2170].
  - `block_size > VHDX_BLOCK_SIZE_MAX` -> "Block size must not exceed ..." [2015-2019] (unreachable from qemu-img after the clamp).
- Defaults (`has_block_size` false: no option, `block_size=0`): chosen from `image_size` [vhdx.c:1993-2005]:
  - `image_size > 32 TiB` -> 64 MiB
  - `image_size > 100 GiB` -> 32 MiB
  - `image_size > 1 GiB` -> 16 MiB
  - otherwise (so `1G` itself, and everything smaller) -> 8 MiB.
  The boundaries are strict `>`: 1 GiB exactly -> 8 MiB, 1 GiB + 512 B -> 16 MiB; 100 GiB exactly -> 16 MiB; 32 TiB exactly -> 32 MiB.
  The comment says these are "pretty arbitrary, and mainly designed to keep the BAT size reasonable to load into RAM" [vhdx.c:1991-1992].
- Writes: `FileParameters.BlockSize` (u32 LE) at metadata region +65536 [vhdx.c:1629, 1650-1656]; derived values for the same call:
  `chunk_ratio = 2^23 * 512 / block_size` [vhdx.c:1833-1834], `sectors_per_block = block_size/512` [1836], `bat_entries` [1843].
  Chunk ratio by block size: 1 MiB 4096; 2 MiB 2048; 4 MiB 1024; 8 MiB 512; 16 MiB 256; 32 MiB 128; 64 MiB 64; 128 MiB 32; 256 MiB 16.
- Parameter rules: independent of `subformat`; the same block size applies to fixed images (BAT entries stride by `block_size`).
  A block size larger than the virtual size is accepted (one partial block).
- Unobserved: how qemu-img's own parser treats suffixes and a non-numeric value.

## `log_size`

- Path: option `log_size`, `QEMU_OPT_SIZE`, `.def_value_str = stringify(DEFAULT_LOG_SIZE)` = "1048576", help "Log size; min 1MB."
  [vhdx.c:2234-2239; vhdx.h:22 DEFAULT_LOG_SIZE] -> renamed `log-size` -> `has_log_size` is always true from qemu-img (the default is
  injected) -> `vhdx_co_create` -> `vhdx_create_new_headers` (LogLength, LogOffset) and `vhdx_create_new_region_table` (BAT offset)
  [vhdx.c:2059, 2066].
- Guards:
  - In `vhdx_co_create_opts`: `log_size = ROUND_UP(log_size, MiB)` when present [vhdx.c:2153-2156]. So `log_size=1` -> 1 MiB, `log_size=1500K` -> 2 MiB.
  - In `vhdx_co_create` [vhdx.c:1956-1968]: if present and `log_size > UINT32_MAX` -> "Log size must be smaller than 4 GB", -EINVAL;
    then `log_size < MiB || log_size % MiB != 0` -> "Log size must be a multiple of 1 MB", -EINVAL. Without the option (`blockdev-create`)
    the default is `DEFAULT_LOG_SIZE` 1 MiB [vhdx.c:1956-1958].
  - `log_size=0` (explicit): rounds to 0, then fails the `< MiB` test -> error.
- `-o log_size=2M`: 2,097,152 is a multiple of 1 MiB, passes; `LogLength = 2097152`, `LogOffset = 1048576`; the BAT moves to
  `ROUND_UP(1 MiB + 2 MiB, MiB)` = 3 MiB, the metadata region to 4 MiB, the file (dynamic, 1G) is 9 MiB long. Full table below.
- `-o log_size=4293918720` (= 0xFFF00000 = 4095 MiB): not > UINT32_MAX (4294967295), multiple of 1 MiB -> ACCEPTED. `LogLength = 0xFFF00000`
  (fits the 32-bit header field [vhdx.h:128 log_length]), `LogOffset = 1 MiB`, so the log region ends at 4096 MiB = 4 GiB exactly;
  BAT region at 4 GiB (4294967296), metadata at 4 GiB + 1 MiB (for a 1M disk), file extended (sparse) to 4301258752 bytes. Arithmetic:
  `rt_bat->file_offset = ROUND_UP(VHDX_HEADER_SECTION_END + log_size, MiB)` [vhdx.c:1861]; this is a 64-bit expression only if `MiB` is a
  64-bit constant (`include/qemu/units.h` not in the sources: `unobserved`). The next value up, `4294967296` (4 GiB) or any value that
  `ROUND_UP`s to it (e.g. `4293918721`) -> refused "Log size must be smaller than 4 GB" [vhdx.c:1959-1962]. A region FileOffset at or
  above 4 GiB is therefore a qemu-img-writable form (BAT and metadata offsets > 2^32).
- Defaults: 1 MiB (`DEFAULT_LOG_SIZE`) [vhdx.h:22].
- Writes: header fields `log_length = log_size`, `log_offset = VHDX_HEADER_SECTION_END` (1 MiB) in BOTH headers [vhdx.c:1549-1550]. The log
  bytes themselves are not written: the region reads as zeros (sparse) [vhdx.c:2065; no write call touches 1 MiB..BAT offset].
  LogGuid stays zero (`g_new0`) [vhdx.c:1543], so there is no log to replay.
- Parameter rules: independent of subformat and block size. It moves BAT/metadata/payload offsets by `log_size - 1 MiB`.
- Unobserved: front-end error text for a malformed number.

## `subformat` (dynamic, fixed)

- Path: option `subformat` (`BLOCK_OPT_SUBFMT`, string) [vhdx.c:2247-2252]; QAPI enum `dynamic`|`fixed` [qapi/block-core.json:5462
  BlockdevVhdxSubformat] -> `vhdx_co_create` -> `image_type` [vhdx.c:1976-1989] -> `vhdx_create_new_region_table` ->
  `vhdx_create_bat` [vhdx.c:1741-1759] and `vhdx_create_new_metadata` [vhdx.c:1630-1633].
- Guards: no option -> `BLOCKDEV_VHDX_SUBFORMAT_DYNAMIC` [vhdx.c:1976-1978]. Any other string is rejected by the QAPI visitor (front end:
  unobserved text). `VHDX_TYPE_DIFFERENCING` exists in the enum "Currently unsupported" [vhdx.c:42-46]; `vhdx_create_bat` would fail with
  "Unsupported image type" -ENOTSUP for it [vhdx.c:1755-1758] but no option reaches it.
- Writes, dynamic: `FileParameters.Flags` = 0 (no LeaveBlocksAllocated, no HasParent) [vhdx.c:1629-1633: data_bits left 0 from `g_malloc0`];
  file truncated to `data_file_offset` = BAT FileOffset + BAT Length + 5 MiB [vhdx.c:1738, 1744] ("All zeroes, so we can just extend the
  file"). BAT entries: see `block_state_zero`.
- Writes, fixed: `FileParameters.Flags` |= `VHDX_PARAMS_LEAVE_BLOCKS_ALLOCED` (0x01) [vhdx.c:1630-1632; vhdx.h:275] (HasParent clear);
  file truncated to `data_file_offset + image_size` [vhdx.c:1750-1751]; BAT written with one entry per payload block [vhdx.c:1765-1794].
  The payload is NOT written: the extension is sparse/zero (blocks read zero).
- NOTE for catalog: with the default `block_state_zero` (on) a fixed image's BAT entries are PAYLOAD_BLOCK_ZERO (State 2, offset 0),
  not FULLY_PRESENT, because `block_state = use_zero_blocks ? PAYLOAD_BLOCK_ZERO : block_state` overrides the fixed default
  [vhdx.c:1775-1777; 1319-1323 offset forced to 0]. FULLY_PRESENT entries (State 6, offset `data_file_offset + k*block_size`) need
  `-o subformat=fixed,block_state_zero=off`. Block k offset: `sinfo.file_offset = ROUND_UP(data_file_offset + (sector_num << 9), MiB)` with
  `sector_num = k * sectors_per_block` [vhdx.c:1781-1783]. The file-length claim of every fixed image is `data_file_offset + image_size`
  whether the entries are ZERO or FULLY_PRESENT.
- Parameter rules: both subformats accept all other options; `block_state_zero` interacts (below). There is no fixed + parent form.
- Unobserved: nothing in the writer; (reader side: see `vhdx_open`).

## `block_state_zero`

- Path: option `block_state_zero`, `QEMU_OPT_BOOL`, no default string, help "Force use of payload blocks of type 'ZERO'. Non-standard, but
  default. Do not set to 'off' when using 'qemu-img convert' with subformat=dynamic." [vhdx.c:2253-2259] -> key `block-state-zero` -> `use_zero_blocks`
  [vhdx.c:1970-1974] -> `vhdx_create_bat(... use_zero_blocks ...)` [vhdx.c:1883].
- Defaults: option absent -> `use_zero_blocks = true` [vhdx.c:1970-1971]. The documentation says the same: default `on`; `off` makes new blocks
  `PAYLOAD_BLOCK_NOT_PRESENT` [qemu:docs/system/qemu-block-drivers.rst.inc:356-362].
- Guards in `vhdx_create_bat` [vhdx.c:1765-1794]: the BAT is built and written only if `type == FIXED || use_zero_blocks || has_zero_init == 0`
  where `has_zero_init = bdrv_has_zero_init(blk_bs(blk))` is the PROTOCOL node's value [vhdx.c:1761-1763] (`file-posix` / `file-win32`: not in
  the sources, `unobserved`). Otherwise (dynamic, `block_state_zero=off`, protocol zero-initialised) the BAT region is never written and is
  all zero bytes: the same bytes as an explicit NOT_PRESENT BAT. So on dynamic images `off` gives a zero BAT either way.
- Writes, table of payload-entry values (bitmap entries are never written: they stay 0, State 0):

  | subformat | block_state_zero | payload BAT entry k |
  |---|---|---|
  | dynamic | on (default) | 2 (ZERO, offset 0) [vhdx.c:1777, 1319-1323] |
  | dynamic | off | 0 (NOT_PRESENT) (written or left zero) [vhdx.c:1776, 1766] |
  | fixed | on (default) | 2 (ZERO, offset 0) [vhdx.c:1777] |
  | fixed | off | `((data_file_offset + k*block_size) \| 6)` FULLY_PRESENT [vhdx.c:1775, 1329, 1332] |

- Parameter rules: no refusal combination. The "do not set off with convert + dynamic" warning is documentation only.
- Unobserved: protocol-layer `has_zero_init` (matters only for whether the zero BAT bytes were written or left sparse; bytes are equal).

## Differencing (parent) file creation

- Path: none. `vhdx_create_opts` has no `backing_file`/parent option [vhdx.c:2225-2262]; `BlockdevCreateOptionsVhdx` has none
  [qapi/block-core.json:5489-5495]. `VHDX_TYPE_DIFFERENCING` is "Currently unsupported" [vhdx.c:45]; `vhdx_create_new_metadata` has no code path
  that writes `HAS_PARENT` or a Parent Locator item and never lists the six-item form (`entry_count = 5`) [vhdx.c:1645].
  `vhdx_create_bat` rejects any type but dynamic/fixed [vhdx.c:1755-1758].
- Whether `qemu-img create -b parent` is refused by the front end for vhdx and with what message: `unobserved` (qemu-img.c / block.c not in sources).
- Reader side: a file with HasParent is refused on open (see `vhdx_open`).
- Result: qemu-img cannot create a differencing VHDX; no form with HasParent=1 or a Parent Locator can be built with it.

## Structures written by creation (file identifier, headers, region tables, metadata)

### (A) File identifier
- Path: `vhdx_co_create` [vhdx.c:2035-2055].
- Writes: 8 bytes `vhdxfile` at 0 (`cpu_to_le64(VHDX_FILE_SIGNATURE)`) [vhdx.c:2041-2042; vhdx.h:63]; then the UTF-16 creator string
  `"QEMU v" QEMU_VERSION` at offset 8, `creator_items * sizeof(gunichar2)` bytes, NO terminating NUL and not converted to little endian
  (`g_utf8_to_utf16` returns native `gunichar2` units) [vhdx.c:2039-2050]. The rest of the 64 KiB block is not written (zero).
- Guards: if `g_utf8_to_utf16` fails (NULL) the creator is skipped silently [vhdx.c:2048]. Write failure -> "Failed to write file signature" /
  "Failed to write creator field".
- Unobserved: the value of `QEMU_VERSION` (build-generated; for tag v11.1.4 expected "11.1.4"; `config-host.h` not in the sources); byte
  order of the creator string on a big-endian host (code writes native units, would be big-endian there: not LE as [MS-VHDX] 2.2.1 needs).

### (B)(C) Headers
- Path: `vhdx_create_new_headers` [vhdx.c:1533-1573] (called at 2059) -> `vhdx_write_header(child, hdr, offset, false)` [vhdx.c:311-348].
- Values (one `VHDXHeader`, g_new0 so every unset field is 0) [vhdx.c:1543-1552]:
  - Signature `head` 0x64616568 [1545; vhdx.h:94].
  - SequenceNumber: `g_random_int()` (a random 32-bit value, may in principle be any value including 0) for Header 1; the struct is then
    incremented and written again, so Header 2 = Header 1 + 1 [1546, 1560-1565]. The active (higher) header is Header 2 (offset 131072).
  - FileWriteGuid and DataWriteGuid: two freshly generated random GUIDs (`qemu_uuid_generate`, version 4 style) [1551-1552; vhdx.c:221-228]; the
    same pair is written to both headers (the struct is reused).
  - LogGuid: all zero (never set) [1543] -> no log.
  - LogVersion 0 [1547]; Version 1 [1548]; LogLength = `log_size` [1549]; LogOffset = 1 MiB (`VHDX_HEADER_SECTION_END`) [1550].
- Checksum: `vhdx_write_header` zero-fills a 4 KiB buffer (`read == false`), copies the header, runs `vhdx_update_checksum` over the whole
  `VHDX_HEADER_SIZE` 4096 bytes (CRC-32C, seed 0xFFFFFFFF, no final XOR in `crc32c(0xffffffff, ...)` use as written) with the checksum
  field zeroed [vhdx.c:326-343, 152-165], then writes ONLY `sizeof(VHDXHeader)` = 80 bytes (`bdrv_pwrite_sync(..., sizeof(VHDXHeader), header_le)`)
  [vhdx.c:343]. The 4016 bytes after the 80-byte struct, and the rest of each 64 KiB header block, are never written: zeros (sparse).
  The stored checksum therefore equals CRC-32C of (80 header bytes + 4016 zero bytes). Header bytes are random, so the checksum value is `unobserved`.
- 80-byte layout: signature 0, checksum 4, sequence 8, FileWriteGuid 16, DataWriteGuid 32, LogGuid 48, LogVersion 64, Version 66, LogLength 68,
  LogOffset 72 [vhdx.h:95-132]. Reserved area (from 80 to 4096) zero.
- Order of writes: Header 1 (offset 65536) first, then Header 2 (131072) [vhdx.c:1560, 1565].

### (D)(E) Region tables
- Path: `vhdx_create_new_region_table` [vhdx.c:1811-1908].
- Values: one 64 KiB buffer (g_malloc0), header then two 32-byte entries [1849-1855]:
  - Header: signature `regi` 0x69676572, entry_count 2 [1856-1857]; reserved 0; checksum = CRC-32C over the whole 64 KiB buffer
    [1877-1878 `vhdx_update_checksum(buffer, VHDX_HEADER_BLOCK_SIZE, offsetof(..., checksum))`].
  - Entry 0 = BAT: GUID 2DC27766-F623-4200-9D64-115E9BFD4A08, FileOffset `ROUND_UP(1 MiB + log_size, MiB)`, Length
    `ROUND_UP(bat_entries * 8, MiB)` [1859-1862]. Entry 1 = metadata: GUID 8B7CA206-4790-4B9A-B8FE-575F050F886E, FileOffset
    `ROUND_UP(BATOffset + BATLength, MiB)`, Length 1 MiB ("min size, and more than enough") [1864-1868].
  - `data_bits` (the Required flag) is NEVER SET: both entries carry `Required = 0` (the field is left from `g_malloc0`) [vhdx.c:1859-1868;
    flag defined at vhdx.h:149 VHDX_REGION_ENTRY_REQUIRED, used only on read at vhdx.c:611]. NOTE for catalog: a qemu-img image has Required=0 on
    both known regions; [MS-VHDX] 2.2.3.2 says known regions are required. Any case that assumes the base has Required=1 must not build from qemu-img.
- BAT first, metadata second (the order of the entries in the table) [1852-1854].
- Both tables are written with identical bytes (same buffer, same checksum): Table 1 at 196608, Table 2 at 262144 [1890, 1897; vhdx.h:42-43].
- Reserved area 320 KiB .. 1 MiB: never written (zero).

### (G) BAT (see `block_state_zero` and `subformat` for values)
- Path: `vhdx_create_bat` [vhdx.c:1719-1801] called from the region-table function BEFORE the region tables are written [vhdx.c:1883].
- Layout: BAT region at `BATOffset`; `bat_entries = data_blocks + ((data_blocks - 1) >> chunk_ratio_bits)` for non-differencing
  [vhdx.c:900-901], with `data_blocks = DIV_ROUND_UP(size, block_size)` [894]; entry for payload block b sits at index `b + (b >> chunk_ratio_bits)`
  [vhdx.c:1147, 1154] so sector-bitmap entries (indices ratio, 2*ratio+1, ...) are interleaved and stay 0 (NOT_PRESENT). Region Length is rounded up to
  1 MiB even for one entry; the entire Length is written when the BAT is written (`blk_co_pwrite(blk, file_offset, length, s->bat)`) [vhdx.c:1789].
- BAT region Length > 1 MiB when `bat_entries > 131072`; e.g. 64 TiB with 1 MiB blocks: 67,108,864 + 16,383 = 67,125,247 entries = 537,001,976
  bytes -> 513 MiB (derived).
- File length set here: `data_file_offset = BATOffset + BATLength + 5 MiB` [1738]; "well past any metadata entries (with a 4 MB buffer for
  future expansion)" [1735-1737]. Dynamic: `blk_co_truncate(data_file_offset)` [1744]; fixed: `data_file_offset + image_size` [1750].

### (H) Metadata region
- Path: `vhdx_create_new_metadata` [vhdx.c:1599-1708] writes two chunks: the 64 KiB table block at `metadata_offset` [1692], then 40 bytes of items at
  `metadata_offset + 64 KiB` [1697]. The remaining ~960 KiB of the 1 MiB region is never written (zero).
- Table header: signature `metadata` 0x617461646174656D, entry_count 5, reserved 0 [1644-1646; vhdx.h:250-256]; 32 bytes, entries from table offset 32.
- Entries (item_id, offset, length, flags) [vhdx.c:1654-1690]; offsets are relative to the region start, packed back to back from 64 KiB:

  | # | item | ItemID | Offset | Length | flags (data_bits) |
  |---|---|---|---|---|---|
  | 0 | File Parameters | CAA16737-FA36-4D43-B3B6-33F0AA44E76B | 65536 | 8 | 0x04 IsRequired only (IsUser 0, IsVirtualDisk 0) [1657] |
  | 1 | Virtual Disk Size | 2FA54224-CD1B-4876-B211-5DBED83BF4B8 | 65544 | 8 | 0x06 IsVirtualDisk + IsRequired [1664-1665] |
  | 2 | Page 83 Data (Virtual Disk ID) | BECA12AB-B2E6-4523-93EF-C309E000C746 | 65552 | 16 | 0x06 [1672-1673] |
  | 3 | Logical Sector Size | 8141BF1D-A96F-4709-BA47-F233A8FAAB5F | 65568 | 4 | 0x06 [1680-1681] |
  | 4 | Physical Sector Size | CDA348C7-445D-4471-9CC9-E9885251C556 | 65572 | 4 | 0x06 [1688-1689] |

  IsUser is never set; entry reserved words 0. Items end at 65576 (the first 40 bytes after 64 KiB).
- Item values: BlockSize = `block_size`; Flags = 0x01 for fixed else 0 [1629-1633]; VirtualDiskSize = `image_size` [1637]; Page 83 data = a random GUID
  [1635-1636]; LogicalSectorSize = 512 and PhysicalSectorSize = 512 (both from the constant `512` the caller passes) [1638-1639; vhdx.c:2066, 2074].
  Neither sector size can be set by an option: 4096 sector VHDX cannot be created with qemu-img. No Parent Locator item.
- Checksum: none (metadata has no checksum).

## `vhdx_open` (opening an existing file, read or read-write)

- Path: `vhdx_open` [vhdx.c:1013-1129] -> file child [1024] -> signature [1038-1045] -> `vhdx_parse_header` [1052; 421-518] ->
  `vhdx_parse_log` [1059; vhdx-log.c:758] -> `vhdx_open_region_tables` [1064; 522-629] -> `vhdx_parse_metadata` [1069; 650-884] -> BAT sizing and read
  [1080-1105] -> `vhdx_check_bat_entries` [1107-1112; 907-994] -> migration blocker [1115]. Any failure -> `vhdx_close` and return the code [1126-1128].
  Probe: `vhdxfile` in the first 8 bytes = score 100 [vhdx.c:296-302].
- Guards, file identifier: first 8 bytes must be `vhdxfile`, else -EINVAL [1038-1045]. The creator field is never read.
- Guards, headers (`vhdx_parse_header`) [421-518]:
  - Each header: 4 KiB read, `vhdx_checksum_is_valid(buffer, 4096, offset 4)` (CRC-32C over the 4 KiB, checksum field zeroed) AND signature `head` AND
    `version == 1` [452-459, 469-476]; otherwise that header is invalid (no error by itself). LogVersion, LogLength, LogOffset, GUIDs are not part of
    validity here.
  - One valid header: use it regardless of sequence number [480-483]. None valid: error "No valid VHDX header found" -> -EINVAL [484-485, 510-511].
  - Both valid: higher SequenceNumber wins [490-493]. Equal numbers: if the two 80-byte structs are byte-identical (Disk2vhd style) -> header 0 is
    used, else fail "No valid VHDX header found" [494-503]. The sequence numbers are compared as plain integers (no wrap logic).
  - The active header's log region (LogOffset, LogLength) is registered as a region for the overlap check [506-507], even when the log is not in use.
- Guards, log (`vhdx_parse_log`, vhdx-log.c:758-837), in this order:
  1. `log_offset < 1 MiB || log_offset % 1 MiB` -> -EINVAL [777-781]. This runs even when LogGuid is zero.
  2. `log_version != 0` -> -EINVAL [784-787]. Also even when LogGuid is zero.
  3. LogGuid all zero -> no log, return 0 [791-793].
  4. `log_length == 0` -> no log, return 0 [795-797].
  5. `log_length % 1 MiB` -> -EINVAL [799-802].
  6. else search the log for an active sequence (below).
- Guards, region table (`vhdx_open_region_tables`) [522-629]: ONLY Region Table 1 (offset 196608) is read; Table 2 is never read or compared.
  64 KiB checksum invalid -> -EINVAL [544-547]; signature != `regi` -> -EINVAL [551-554]; entry_count > 2047 -> -EINVAL [558-561]; per entry:
  `file_offset` or `length` not a multiple of 1 MiB, or `file_offset == 0` -> -EINVAL [573-577]; overlap with the log region or an earlier region ->
  error report + -EINVAL [581-584; 231-250 vhdx_region_check, end == start is not an overlap: test `start >= r->end || end <= r->start`]; duplicate BAT GUID or
  duplicate metadata GUID -> -EINVAL [591-594, 602-605]; unknown GUID with Required bit (`data_bits & 1`) -> -ENOTSUP "cannot read" [611-616]; unknown GUID without Required: accepted
  and ignored (but registered for overlap) [586, 611]. After the loop BAT or metadata missing -> -EINVAL [619-622]. The Required bit on the KNOWN regions is not
  inspected. Reserved fields are ignored.
- Guards, metadata (`vhdx_parse_metadata`) [650-884]: reads 64 KiB at the metadata region [660-661]; signature `metadata` else -EINVAL [670-673];
  `entry_count * 32 > 64 KiB - 32` -> -EINVAL (so 2047 is accepted, 2048 refused) [677-681]. Per entry (any order): a known GUID seen twice -> -EINVAL [690-748]
  (File Parameters, Virtual Disk Size, Page 83, Logical Sector Size, Physical Sector Size, Parent Locator); an unknown item with IsRequired (bit 2,
  `data_bits & 0x04`) -> -ENOTSUP [750-755]; an unknown item without IsRequired (user or not, IsUser is not tested) is ignored [750]. Known-item flags
  (IsUser, IsVirtualDisk, IsRequired), entry offsets and lengths, and entry reserved words are NOT validated. After the loop: the five known items (all but
  Parent Locator) must all be present, else -ENOTSUP [758-761] (a missing Page 83 item also refuses). The test is equality with META_ALL_PRESENT (0x1F, locator bit 0x20 excluded, vhdx.c:125-130), so a Parent Locator entry (bit 0x20 set, present 0x3F) also gives -ENOTSUP here, whatever HasParent says: qemu opens no file that carries a locator entry. Then reads File Parameters at `entry.offset` [763-768].
  - File Parameters HasParent (bit 1), reached only without a locator entry: absent locator -> -EINVAL [783-794]; with a locator entry the branch at 784-787 returns -ENOTSUP "temp, until differencing files are supported" but is dead code, the open having failed at 758-760. This
    runs BEFORE the size and block-size checks. LeaveBlocksAllocated is read but not acted on (no fixed/dynamic distinction on open).
  - Reads VirtualDiskSize (8), LogicalSectorSize (4), PhysicalSectorSize (4) [799-825]. `virtual_disk_size > 64 TiB` -> -EFBIG [828-831]. `block_size`
    < 1 MiB or > 256 MiB -> -EINVAL [836-840]. `logical_sector_size != 512` -> -ENOTSUP (4096 not supported) [843-846]. Then power-of-two checks
    on logical sector size, sectors per block, chunk ratio, block size -> -EINVAL [859-875]. PhysicalSectorSize, Page 83 content, and
    VirtualDiskSize being a multiple of 512 are not validated; reserved bits of File Parameters are ignored.
- Guards, BAT [1074-1112]: `total_sectors = size >> 9` [1078]; `bat_entries` by `vhdx_calc_bat_entries` [1080; 890-904]; `bat_entries > bat_rt.length / 8` ->
  -EINVAL [1084-1088]; BAT read in full (`bat_rt.length` bytes; a BAT outside the file fails with the read error) [1091-1100]; then unless the open
  flag `BDRV_O_CHECK` is set, `vhdx_check_bat_entries` [1107-1112]:
  - only entries whose State == 6 (FULLY_PRESENT) are examined (this includes any sector-bitmap index holding a 6) [921-923];
  - offset overflow (`offset > INT64_MAX - block_size`) -> -EINVAL [934-941];
  - `offset >= file length` -> -EINVAL "points after end of file" [946-955];
  - `offset + block_length > file length` -> -EINVAL where `block_length = MIN(block_size, total_sectors*512 - i*block_size)`: a last block that is only
    partially in the file is tolerated when the file reaches the end of the virtual disk ("QEMU created images with partial last blocks in the past")
    [929-931, 956-966];
  - payload entries (counted by `payblocks` against chunk ratio) whose block overlaps any registered region (log, region-table entries, hence BAT/metadata) ->
    -EINVAL [972-982];
  - states other than 6 are never checked: a ZERO / NOT_PRESENT / UNMAPPED entry with a non-zero offset passes on open (offset ignored).
- What qemu does with each form (reader behaviour):
  - HasParent / differencing file: refused on open (above). Even if it were opened, `vhdx_co_readv` and `vhdx_co_writev` return -ENOTSUP for HasParent
    [vhdx.c:1214-1217, 1381-1384].
  - Unknown region: Required -> -ENOTSUP; not Required -> ignored [vhdx.c:611-616].
  - Unknown metadata item: IsRequired -> -ENOTSUP; otherwise ignored [vhdx.c:750-755]. User metadata (IsUser=1) is neither parsed nor preserved specially: ignored
    like any unknown item unless IsRequired.
  - Read of payload states: NOT_PRESENT(0), UNDEFINED(1), ZERO(2), UNMAPPED(3), 5 return zeros; FULLY_PRESENT(6) reads the block; PARTIALLY_PRESENT(7) and states 4
    and above 7 return -EIO [vhdx.c:1225-1250].
  - A file with LogGuid non-zero but no valid active log sequence opens (log not replayed); a later BAT-updating write then fails with -ENOTSUP
    ([vhdx-log.c:899-907] `vhdx_log_write` refuses when LogGuid is already non-zero).
- Does `vhdx_open` write anything? No header update, no file change on open itself, except log replay (below) when a log is found and the file is writable.
  `vhdx_close` writes nothing [vhdx.c:996-1011]. The session FileWriteGuid is generated in memory at open [vhdx.c:1047-1050].
- Unobserved: error text printed by qemu-img for each errno; what the Windows reader does.

## Log: `vhdx_parse_log` / replay (`vhdx_log_search`, `vhdx_log_flush`)

- When the log is considered: LogGuid non-zero AND LogLength non-zero (see the guard order above) [vhdx-log.c:791-797]. The search finds the active sequence
  [vhdx-log.c:808; 674-751].
- Refusal: valid sequence found and `bdrv_is_read_only(bs)` -> -EPERM, "VHDX image file '%s' opened read-only, but contains a log that needs to be replayed"
  plus the hint `qemu-img check -r all` [vhdx-log.c:813-825]. So a plain `qemu-img info` (read-only open) of a dirty-log file fails; a read-write open replays
  it inside `vhdx_open` [vhdx-log.c:826-831; vhdx.c:2179-2185 comment]. No "unsupported features" test exists anywhere in qemu (no feature or compat flags): the log version check is
  the only version gate [vhdx-log.c:784].
- Search (`vhdx_log_search`) [674-751]: treats the log as full and scans sector by sector from offset 0 [684-690]; at each position
  `vhdx_validate_log_entry` [595-669]; a valid entry starts a candidate sequence, which continues while the next entry has sequence number exactly previous + 1
  [713-726]; the candidate with the highest sequence number wins [729-734]; scanning ends when the read index wraps below the last tail [736-738]. The entry's `Tail` field is never read.
  `s->log.sequence` becomes winner + 1 [743-746].
- Entry header validity (`vhdx_log_hdr_is_valid`) [218-257]: signature `loge`; `entry_length <= log length`; `entry_length % 4096 == 0`; `sequence_number != 0`;
  `log_guid` equals the active header's LogGuid; `descriptor_count <= entry_length / 32`. Failure = this sector is skipped (read index advances by 4096) [662-663].
  A sector peek beyond the log wraps to 0 [vhdx-log.c:78-80].
- Entry validity [595-669]: after the header test, if not the first entry of the candidate `sequence_number == previous + 1`; `vhdx_log_read_desc` reads the descriptor
  sectors (count = `(descriptor_count + 2) / 128` rounded up, i.e. the 64-byte header counts as two descriptor slots) and validates each descriptor: descriptor sequence ==
  header sequence, `file_offset % 4096 == 0`, signature `zero` (and `zero_length % 4096 == 0`) or `desc` [vhdx-log.c:275-299, 320-331, 385-395]. Then the CRC-32C
  over the descriptor sectors (checksum field zeroed) and the following data sectors up to `entry_length` must equal the header checksum [636-654].
  NOTE: a descriptor-validation failure returns an ERROR from the search (not "skip this entry"): `vhdx_validate_log_entry` returns `ret < 0` unchanged and
  `vhdx_log_search` jumps to exit [vhdx-log.c:631-634, 698-702], so open fails with -EINVAL; a bad header (signature, guid, length, sequence) or bad checksum only skips the sector.
- Replay (`vhdx_log_flush`) [494-592]: `vhdx_user_visible_write` first (updates the headers: data write guid regenerated, see Header update sequence) [510];
  per entry: `FlushedFileOffset > file length` -> -EINVAL (file truncated) [527-533]; descriptors read and validated again [535]; each descriptor applied with
  `bdrv_pwrite_sync`: a data descriptor builds the 4096-byte sector from `leading_bytes` (8) + data[4084] + `trailing_bytes` (4); the sector's `data` signature is NOT checked
  (the comment at vhdx-log.c:267 says it is, the code at 441-450 compares only the sequence number high/low); a zero descriptor writes `zero_length/4096` zero sectors [421-488];
  after the entry, if `file length < LastFileOffset` and `LastFileOffset` is not a multiple of 1 MiB the file is truncated (extended) up to the next 1 MiB [560-575]; a `LastFileOffset`
  that is a multiple of 1 MiB and larger than the file does not extend it (quirk) [562]. Finally `bdrv_flush` and `vhdx_log_reset`: LogGuid set to ZERO in both headers via
  `vhdx_update_headers(..., false, &guid)` and read/write pointers cleared [vhdx-log.c:580-586, 111-118]. The log bytes are NOT erased.
- Read-only open of a clean (LogGuid zero) file is fine. `qemu-img check` opens with `BDRV_O_CHECK` and reports `corruptions_fixed++` if a log was replayed on open [vhdx.c:2186-2199].
- Unobserved: how `qemu-img check -r all` chooses read-write; behaviour with a log where LogLength is smaller than the entries (loop terminates by wrap logic: derived only).

## Writing data through qemu (`qemu-io write`, `qemu-img convert` into a VHDX target)

- Path: `vhdx_co_writev` [vhdx.c:1352-1522]. Convert/`qemu-io` front ends: `unobserved`; both end in `vhdx_co_writev` for this driver (`.bdrv_co_writev` [vhdx.c:2273]).
- Guards: HasParent -> -ENOTSUP [1381-1384]; payload block in state PARTIALLY_PRESENT or unknown -> -EIO [1479-1485]; computed file offset < 1 MiB -> -EFAULT [1460-1463];
  `vhdx_allocate_block` fails if the file length overflows [1290-1292]. Read-only open: the node is not writable (front end).
- First visible write (`vhdx_user_visible_write`, run at the top of every `writev` and in log write/flush) [1341-1349, 1373]: `s->first_visible_write` true -> `vhdx_update_headers(bs, s, true, NULL)`
  once per open session.
- Header update sequence (`vhdx_update_headers`) [vhdx.c:407-417] calls `vhdx_update_header` twice [356-401], each time on the NON-active header slot:
  `inactive.SequenceNumber = active.SequenceNumber + 1`, `inactive.FileWriteGuid = session_guid` (the GUID generated at open, the same in every call of the session), a NEW random
  `DataWriteGuid` if `generate_data_write_guid`, `inactive.LogGuid = *log_guid` if a pointer was passed, then `vhdx_write_header(..., read = true)` which re-reads the 4 KiB, overwrites the first 80 bytes,
  recomputes the checksum and writes those 80 bytes [393, 311-348]; the roles swap. Net effect of one `vhdx_update_headers` call: the same slot stays active, both headers' sequence numbers
  advance (active = old + 2, other = old + 1), both carry `FileWriteGuid = session guid`. With `generate_data_write_guid` the two calls generate two different DataWriteGuids: the final active header holds the second,
  the other header the first (the two headers DIFFER in DataWriteGuid after a user-visible write). LogVersion, LogLength, LogOffset are copied unchanged.
- Allocation (zero or non-present block, i.e. the first write into a block): `vhdx_allocate_block` [1276-1307]: new offset = `ROUND_UP(file length, 1 MiB)`; the file is truncated (extended)
  to `new_offset + block_size` (with a zero-write request when the old state was ZERO) [1289-1306]. The data write goes to the block, THEN the BAT entry is updated through the log [1471-1473, 1488-1497].
  In a ZERO-state fixed image (the qemu-img default `subformat=fixed`) the "allocated" block is appended at the end of the file, not at the pre-reserved `data_file_offset + k*block_size` (the reserved space is never used).
- BAT entry written: `(block offset) | 6` for the new state FULLY_PRESENT; the other states write offset 0 (comment: non-zero FileOffsetMB in ZERO state makes Hyper-V fail to read the disk) [vhdx.c:1312-1337].
- Log write (`vhdx_log_write_and_flush` -> `vhdx_log_write`) [vhdx-log.c:1049-1086, 864-1045]:
  1. `bdrv_co_flush` (data stable before the log entry) [1060].
  2. If `length > LogLength` -> -EINVAL (no log created) [893-897]. If the header LogGuid is zero: a NEW random LogGuid is generated and written to both headers (`vhdx_update_headers(false, &guid)`, sequence +2) [899-902]; if LogGuid
     is already non-zero -> -ENOTSUP [903-906] ("we require that the log be flushed after every write").
  3. `s->log.sequence` becomes 1 if 0 [911-913]; first entry after open has sequence 1, later ones 2, 3, ... within the session.
  4. Entry for one 8-byte BAT entry (`length = 8`): the BAT entry offset is `BATOffset + idx*8`; the unaligned head (`offset % 4096 != 0`) or tail sets one partial sector; result: ONE descriptor ("desc") and ONE data
     sector [915-934]; the descriptor's `file_offset` is the 4096-aligned-down BAT sector address [916, 979]; `leading_bytes` = bytes 0-7 and `trailing_bytes` = bytes 4092-4095 of the sector (the sector is merged with the current file contents
     read at that address) [846-852, 981-1000]; the data sector holds `data` signature, sequence high/low, 4084 bytes [855-857].
  5. Entry header: signature `loge`; `Tail = s->log.tail` (0 for the first entry; afterwards the write pointer after the previous entry); `SequenceNumber = s->log.sequence`; `DescriptorCount = number of data sectors` (1);
     `Reserved` 0; `LogGuid = header LogGuid` (the new one); `FlushedFileOffset = LastFileOffset = the file length at the time of the write` (after the block was appended) [945-954].
     `EntryLength = (desc_sectors + data sectors) * 4096` = 8192 for one data sector (`desc_sectors` is 1 when descriptor_count <= 126) [957-960]. Checksum: CRC-32C over the whole entry (8192 bytes) [1021-1022].
  6. Written at `LogOffset + s->log.write` (0 at the start of a session), advancing; the ring wraps with one sector left open [174-214, 100-107]. `vhdx_user_visible_write` is also called here [185].
  7. `bdrv_co_flush` [1072]; then `vhdx_log_flush` applies the entry (desc written to the BAT) [1077; vhdx-log.c:494-592] and clears the log: LogGuid = ZERO in both headers (+2 sequence) [586, 111-118].
- Does it leave the log dirty? After a successful write the LogGuid is ZERO again: no. Within the interval between step 2 and step 7 the headers hold a non-zero LogGuid and an entry sits in the log: a crash there leaves a dirty log with a valid single-entry sequence. The stale entry stays
  in the log region after the flush; later entries append after it (the read/write indexes are left at the end of the entry: `s->log = logs.log`) [vhdx-log.c:1082, 111-118 reset overwritten by 1082], and a following entry is checked against the NEW LogGuid so the old stale entry is no longer valid.
- Headers after one data write into a fresh image (net): data write guid changed once (+2), LogGuid set (+2), LogGuid cleared (+2): header sequence numbers advance by 6 (active) / 5 (other); the first header write
  slot alternates as described above, active slot unchanged; FileWriteGuid = the session guid; DataWriteGuid differs between the two headers; LogGuid zero in both; the log region holds one stale entry of 8192 bytes.
- Unobserved: `qemu-img convert` option handling (e.g. whether it opens with `block_state_zero` implications), `has_zero_init` use by convert, whether a metadata update (resize) is ever written by this driver (no write path in these sources: `bdrv_co_truncate` is not provided by `bdrv_vhdx`, no resize).

## Base layouts

Notation: M = 1048576. All offsets bytes decimal; MiB values in brackets. "zero" = never written, reads zero (sparse). Random values (SequenceNumber, GUIDs, checksums, creator version string) are `unobserved`
(random or build-generated), their size and place are given. BAT sizes: `bat_entries = blocks + ((blocks-1) >> chunk_ratio_bits)`; region Length `ROUND_UP(bat_entries*8, M)`.
Common prefix of every base (offsets do not depend on options):

| structure | offset | size | value / checksum | pointer or `unobserved` |
|---|---|---|---|---|
| File identifier | 0 | 65536 (written: 8 + 2 * len("QEMU v" + version)) | `vhdxfile` + UTF-16 "QEMU v<version>" (no NUL), rest zero | qemu:block/vhdx.c:2035 vhdx_co_create; version string `unobserved` |
| Header 1 | 65536 | 65536 (written 80, checksummed 4096) | Seq r (random u32), Version 1, LogVersion 0, LogLength = log_size, LogOffset 1048576, LogGuid 0, FileWriteGuid=Fa, DataWriteGuid=Da (random, same in both headers); CRC-32C `unobserved` (random content) | qemu:block/vhdx.c:1543 vhdx_create_new_headers |
| Header 2 | 131072 | 65536 (written 80) | same as Header 1 with Seq r+1 (the ACTIVE header) | qemu:block/vhdx.c:1564 |
| Region Table 1 | 196608 | 65536 | `regi`, EntryCount 2; entry 0 BAT; entry 1 metadata; Required=0 on both; CRC-32C over 64 KiB (deterministic given the offsets, not computed here) | qemu:block/vhdx.c:1890 |
| Region Table 2 | 262144 | 65536 | byte-identical to Region Table 1 | qemu:block/vhdx.c:1897 |
| Reserved | 327680 | 720896 | zero | not written |
| Log | 1048576 | log_size | zero, LogGuid 0 | qemu:block/vhdx.c:1550 |

### fresh image: `qemu-img create -f vhdx x.vhdx 1G` (defaults: dynamic, block 8 MiB, log 1 MiB, block_state_zero on)
Derived: size 1073741824; not > 1 GiB so block_size 8 MiB [vhdx.c:1998-2004]; 128 payload blocks; chunk ratio 512; bat_entries 128 + (127>>9 = 0) = 128; BAT Length 1048576.

| structure | offset | size | value / checksum | pointer or `unobserved` |
|---|---|---|---|---|
| File identifier .. Header 2 | 0 .. 131072 | as common prefix | LogLength 1048576, LogOffset 1048576 | qemu:block/vhdx.c:1549 |
| Region Tables 1, 2 | 196608, 262144 | 65536 each | BAT entry: FileOffset 2097152, Length 1048576; metadata entry: FileOffset 3145728, Length 1048576 | qemu:block/vhdx.c:1859 vhdx_create_new_region_table |
| Log | 1048576 | 1048576 | zero | vhdx.c:1550 |
| BAT | 2097152 [2 MiB] | 1048576 | entries 0..127 = 0x0000000000000002 (ZERO, FileOffsetMB 0); entries 128.. = 0 | vhdx.c:1777, 1789 |
| Metadata table | 3145728 [3 MiB] | 65536 (192 bytes used) | header `metadata`, EntryCount 5; items at region offsets 65536, 65544, 65552, 65568, 65572 | vhdx.c:1692 |
| Metadata items | 3211264 [3 MiB + 64 KiB] | 40 bytes used | BlockSize 8388608, Flags 0; VirtualDiskSize 1073741824; Page83 random GUID; LSS 512; PSS 512 | vhdx.c:1697 |
| Rest of metadata region | 3211304 | 983000 | zero | not written |
| Slack | 4194304 [4 MiB] | 4194304 | zero (the "4 MB buffer for future expansion") | vhdx.c:1735, 1738 |
| End of file / first payload block goes here | 8388608 [8 MiB] | | | vhdx.c:1289 |

File length: 8388608 (8 MiB) = BATOffset + BATLength + 5 MiB [vhdx.c:1738, 1744]. Notes: base of the cases built from "qemu-img create -f vhdx x.vhdx 1G" (VHDX-BLOCK-010, VHDX-META-036, VHDX-LAYOUT-008, VHDX-LOG-039, VHDX-LOG-101, VHDX-PARAM-026 variants).

### fresh image: `qemu-img create -f vhdx -o log_size=2M x.vhdx 1G`
Derived: block 8 MiB, 128 blocks, BAT Length 1 MiB, log 2 MiB.

| structure | offset | size | value / checksum | pointer or `unobserved` |
|---|---|---|---|---|
| File identifier, Header 1, Header 2, Region Tables, Reserved | 0 .. 1048576 | as common prefix | LogLength 2097152, LogOffset 1048576 | vhdx.c:1549-1550 |
| Log | 1048576 | 2097152 | zero | vhdx.c:1550 |
| BAT | 3145728 [3 MiB] | 1048576 | entries 0..127 = 2 | vhdx.c:1861, 1777 |
| Metadata table | 4194304 [4 MiB] | 65536 | as above | vhdx.c:1865 |
| Metadata items | 4259840 | 40 | as above | vhdx.c:1697 |
| Slack | 5242880 [5 MiB] | 4194304 | zero | vhdx.c:1738 |

File length: 9437184 (9 MiB) = 3 + 1 + 5 MiB. Notes: base of VHDX-LOG-032 (its text says 10G: with 10G the block is 16 MiB, BAT still 1 MiB, same offsets).

### fresh image: `qemu-img create -f vhdx -o subformat=fixed x.vhdx 1G`
Derived: block 8 MiB; File Parameters Flags 0x01; block_state_zero default on => payload entries ZERO.

| structure | offset | size | value / checksum | pointer or `unobserved` |
|---|---|---|---|---|
| File identifier .. Reserved, Log | as 1G default | | | |
| BAT | 2097152 | 1048576 | entries 0..127 = 2 (ZERO, offset 0); NOT FULLY_PRESENT | vhdx.c:1777, 1319-1323 |
| Metadata table | 3145728 | 65536 | as default | |
| Metadata items | 3211264 | 40 | BlockSize 8388608, Flags 0x00000001 (LeaveBlocksAllocated), VirtualDiskSize 1073741824, ... | vhdx.c:1631 |
| Slack, then reserved payload area | 4194304 | | zero; the data area `data_file_offset` = 8388608 .. 1082130432 is sparse zero, not referenced by any BAT entry | vhdx.c:1750 |

File length: 1082130432 = 8 MiB + 1 GiB [vhdx.c:1738, 1750-1751]. With `-o subformat=fixed,block_state_zero=off` the BAT entries 0..127 are `((8388608 + 8388608*k) | 6)` (entry 0 = 0x800006, entry 1 = 0x1000006, ..., entry 127 = 0x40000006, i.e. offset 8 MiB + k*8 MiB, State 6) and the rest equals this table; file length unchanged.

### fresh image: `qemu-img create -f vhdx -o block_size=1M x.vhdx 1G`
Derived: block 1 MiB (VHDX_BLOCK_SIZE_MIN); 1024 blocks; chunk ratio 4096; bat_entries 1024 + (1023>>12 = 0) = 1024; BAT bytes used 8192, region Length 1048576.

| structure | offset | size | value / checksum | pointer or `unobserved` |
|---|---|---|---|---|
| File identifier .. Reserved, Log | as default | | | |
| BAT | 2097152 | 1048576 | entries 0..1023 = 2; bytes 8192.. zero | vhdx.c:1777 |
| Metadata table | 3145728 | 65536 | as default | |
| Metadata items | 3211264 | 40 | BlockSize 1048576, Flags 0, VirtualDiskSize 1073741824 | vhdx.c:1629 |
| Slack | 4194304 | 4194304 | zero | |

File length: 8388608 (8 MiB). The block size does not change the offsets of the structures; it changes only the entry count (a larger BAT crosses 1 MiB at 131072 entries).

### fresh image: small size `qemu-img create -f vhdx x.vhdx 4M`
Derived: block 8 MiB (default); 1 payload block (a partial one: 4 MiB of an 8 MiB block); chunk ratio 512; bat_entries 1 + (0>>9) = 1; BAT Length 1048576 (rounded up).

| structure | offset | size | value / checksum | pointer or `unobserved` |
|---|---|---|---|---|
| File identifier .. Reserved, Log | as default | | | |
| BAT | 2097152 | 1048576 | entry 0 = 2 (ZERO); entries 1.. = 0 | vhdx.c:1777 |
| Metadata table / items | 3145728 / 3211264 | 65536 / 40 | BlockSize 8388608; VirtualDiskSize 4194304 | vhdx.c:1629, 1637 |
| Slack | 4194304 | 4194304 | zero | |

File length: 8388608 (8 MiB). Fixed variant (`-o subformat=fixed`): file length 8 MiB + 4 MiB = 12582912; with `block_state_zero=off` entry 0 = 0x800006 pointing at 8388608 and the file ends 4 MiB into an 8 MiB block (the partial last block tolerated by `vhdx_check_bat_entries`) [vhdx.c:929-931, 956-966].

### VHDX-REGION-009 (base of VHDX-META-007 and VHDX-META-008): `qemu-img create -f vhdx x.vhdx 10G`
Record `build.how` says `qemu-img create -f vhdx x.vhdx 10G` (defaults). Derived: 10 GiB = 10737418240 > 1 GiB and <= 100 GiB so block size 16 MiB [vhdx.c:2000-2001]; 640 payload blocks; chunk ratio 256; bat_entries = 640 + (639 >> 8 = 2) = 642 (bitmap entries at indices 256 and 513); BAT bytes used 5136; Length 1048576.

| structure | offset | size | value / checksum | pointer or `unobserved` |
|---|---|---|---|---|
| File identifier .. Reserved, Log | as default | | LogLength 1048576, LogOffset 1048576 | |
| BAT | 2097152 [2 MiB] | 1048576 | indices 0..255 = 2, 256 = 0 (bitmap), 257..512 = 2, 513 = 0 (bitmap), 514..641 = 2; rest zero | vhdx.c:1147-1154, 1777 |
| Metadata table | 3145728 [3 MiB] | 65536 | the offset the META-007/008 records use (file offset 3145728) is correct | vhdx.c:1865-1868 |
| Metadata items | 3211264 | 40 | BlockSize 16777216, VirtualDiskSize 10737418240 | |
| Slack | 4194304 | 4194304 | zero | |

File length: 8388608 (8 MiB). Notes: the metadata table is exactly 64 KiB at 3145728 whose first 32 + 5*32 = 192 bytes are set, so entry 5 begins at table offset 192 (matches the META-007/008 edits); the table
has room for 2047 entries (65536 - 32 = 65504 / 32 = 2047) and qemu accepts EntryCount 2047 [vhdx.c:677-681]. The Required bit of Region Table 1's entries is 0 in this base (see Region tables).
The region is adjacent: BAT end 3145728 == metadata start 3145728 (BAT Length 1 MiB at 2 MiB) [vhdx.c:1865].

### Further qemu-img bases other records use (shorter)
- `-o log_size=4293918720`, 1M disk (VHDX-LOG-042): block 8 MiB, 1 block, BAT Length 1 MiB. LogLength 4293918720 (0xFFF00000), LogOffset 1048576, Log 1048576 .. 4294967296 (zero); BAT 4294967296 [4096 MiB] size 1048576 (entry 0 = 2);
  metadata table 4296015872 (4097 MiB); items 4296081408; end of the 1 MiB metadata region 4297064448; file length 4301258752 (= BATOffset + 1 MiB + 5 MiB) [vhdx.c:1861, 1865, 1738]. Sparse: the log and slack read zero.
- `-o subformat=fixed,block_state_zero=off,block_size=32M x.vhdx 100M` (VHDX-BAT-035): 4 blocks (last 4 MiB of disk), chunk ratio 128, bat_entries 4, BAT Length 1 MiB at 2097152; metadata at 3145728; `data_file_offset` 8388608;
  entries 0..3 = (8388608 + k*33554432) | 6 = 0x800006, 0x2800006, 0x4800006, 0x6800006; file length 8 MiB + 100 MiB = 113246208, so block 3 (starting 109051904 = 104 MiB) has 4 MiB in the file and 28 MiB past the end [vhdx.c:1750, 1781-1783].
- 64 TiB, 1 MiB blocks (VHDX-BAT-042): bat_entries 67125247, BAT Length 513 MiB; qemu-img accepts the size (exactly 64 TiB passes the `>` test) [vhdx.c:1951]; file length (dynamic) = 2 MiB + 513 MiB + 5 MiB = 520 MiB.

## Header-field and structure summary for a fresh qemu-img image

| field | value | pointer |
|---|---|---|
| SequenceNumber | Header 1 = random u32 r, Header 2 = r + 1 | vhdx.c:1546, 1564 |
| FileWriteGuid / DataWriteGuid | random, equal in both headers, unequal to each other | vhdx.c:1551-1552 |
| LogGuid | zero | vhdx.c:1543 |
| LogVersion / Version | 0 / 1 | vhdx.c:1547-1548 |
| LogLength / LogOffset | log_size (default 1048576) / 1048576 | vhdx.c:1549-1550 |
| Region table entries | BAT then metadata, Required 0 on both | vhdx.c:1859-1868 |
| Metadata entries | 5, IsRequired on all, IsVirtualDisk on all but File Parameters, IsUser on none | vhdx.c:1657-1689 |
| Parent Locator / HasParent | never | vhdx.c:1645 |
| Logical / physical sector size | 512 / 512 | vhdx.c:2066, 2074 |
| Log region | not written | vhdx.c:2065 |
| Sector bitmap blocks | none allocated (bitmap BAT entries 0) | vhdx.c:1779-1788 |

## Counts
Options and operations traced: 6 creation options/aspects (size, block_size, log_size, subformat, block_state_zero, differencing) + 4 writer structure groups (file id, headers, region tables, metadata, BAT) + open + log replay + data write = 13 sections.
Bases laid out: 6 full (1G default, log_size=2M, fixed, block_size=1M, 4M, REGION-009/META-007/META-008) + 3 short.
Claims marked `unobserved`: QEMU_VERSION, front-end option parsing and `-b`, protocol `has_zero_init`, `MiB` constant width, random values/checksums, big-endian creator string, size 0 behaviour, error texts.

# Round 2 additions (appended; sections above are unchanged)

Sources added this round: qemu@v11.1.4 `block/vhdx.c`, `block/vhdx.h`, `block/vhdx-log.c`, `qapi/block-core.json`, `docs/tools/qemu-img.rst`,
`docs/system/qemu-block-drivers.rst.inc`. `qemu-img.c`, `qemu-io-cmds.c`, `block.c`, `block/io.c` and `block/file-posix.c` are still not in the
sources: every front-end claim below (what `convert`, `resize`, `-b`, `qemu-io write -z`, `discard` do before the driver is called) is `unobserved`
and the driver-side claim is what is given. Records matched: the 15 records of `builds-nonpilot.jsonl` that name qemu-img (VHDX-BAT-033, BAT-035,
BAT-042, BAT-043, BAT-070, BLOCK-010, BLOCK-020, HEADER-017, LAYOUT-008, PARAM-020, PARAM-026, PARAM-027, SIZE-005, SIZE-008, USERMETA-006) plus the
non-pilot records whose base is a qemu-built case (VHDX-HEADER-010 on LOG-001; INV-LAYOUT-013, 014, 015, 016, 018, 019, 020, 023, 024, 100, 101,
102, 103 on REGION-001, REGION-003, REGION-004). No non-pilot build uses qemu-io, `convert`, `resize`, `discard` or `write -z`; the data-write and
other-operation sections below serve the pilot record VHDX-LOG-002 (whose build is `qemu-img create` + `qemu-io write`, in `w1-cases-4.jsonl`) and
say what the driver can and cannot do, so Phase 2 does not plan a build qemu cannot produce.

## BAT entry layout as qemu computes it (every create section)

- Path: `vhdx_create_new_region_table` fills a scratch `BDRVVHDXState` (`chunk_ratio`, `sectors_per_block`, `virtual_disk_size`, `block_size`,
  shift bits) [qemu:block/vhdx.c:1831-1841 vhdx_create_new_region_table] -> `vhdx_calc_bat_entries` [vhdx.c:890-904] -> BAT region Length
  [vhdx.c:1860] -> `vhdx_create_bat` fills payload entries only through `vhdx_block_translate` [vhdx.c:1779-1788; 1142-1183 vhdx_block_translate].
- Defaults / formulas (non-differencing; `s->parent_entries` is 0 so the second branch of [vhdx.c:897-902] is never taken by qemu-img):
  - `chunk_ratio = 2^23 * 512 / block_size` (logical sector 512 always) [vhdx.c:1833-1834]; `chunk_ratio_bits = log2(chunk_ratio)`
    [vhdx.c:277 vhdx_set_shift_bits; body `unobserved` here, power of two by construction].
  - `blocks = DIV_ROUND_UP(size, block_size)` (a partial last block counts) [vhdx.c:894]; `bat_entries = blocks + ((blocks-1) >> chunk_ratio_bits)`
    [vhdx.c:900-901]. There is NO trailing sector bitmap entry after the last payload block, and none when `blocks <= chunk_ratio`.
  - Index of payload block n: `n + (n >> chunk_ratio_bits)` [vhdx.c:1147, 1154]; file offset of its entry: `BATOffset + 8 * index`.
  - Index of sector bitmap entry of chunk c: `(c+1) * chunk_ratio + c` (the only indices not produced by the payload formula) [derived from vhdx.c:1154];
    there are `(blocks-1) >> chunk_ratio_bits` of them. Entry 0 is always payload block 0; first bitmap entry is at index `chunk_ratio`.
  - BAT region Length = `ROUND_UP(bat_entries * 8, 1 MiB)` [vhdx.c:1860], stored in a `uint32_t` field; offset `ROUND_UP(1 MiB + log_size, 1 MiB)`
    [vhdx.c:1861]; the whole Length is written (not just the used bytes) when the BAT is written [vhdx.c:1789].
  - Entry value for a payload block, written at create: `((file_offset) | state)` as one little-endian u64, `file_offset` forced to 0 for states
    ZERO, UNDEFINED, NOT_PRESENT, UNMAPPED [vhdx.c:1319-1332]; the FileOffsetMB field is bits 20..63 (mask `0xFFFFFFFFFFF00000`), the state bits 0..2
    (mask 0x07) [vhdx.h:240-241]. So the u64 of a FULLY_PRESENT block at byte offset X (a multiple of 1 MiB) is `X | 6`.
- Guards: `assert(sinfo->bat_idx < s->bat_entries)` in the translate [vhdx.c:1167] (holds by construction). `s->bat = g_try_malloc0(length)` fails ->
  "Failed to allocate memory for the BAT", -ENOMEM [vhdx.c:1769-1774]: relevant for the 513 MiB BAT of a 64 TiB / 1 MiB-block image. A BAT write
  failure -> "Failed to write the BAT" [vhdx.c:1789-1793].
- Writes: see the per-base table "BAT layout by base" below. Sector bitmap entries, and every payload entry beyond the last block, stay 0.
- Unobserved: whether `blk_co_pwrite` accepts one request of the BAT Length (537,919,488 bytes for 64 TiB / 1 MiB blocks; below INT_MAX, derived).

### BAT layout by base (qemu computes; all "chunk ratio" values from the formula above)

| base (qemu-img options, size) | block | blocks | ratio | bat_entries | BAT used bytes | BAT Length | bitmap entry indices | block n entry index | cited by |
|---|---|---|---|---|---|---|---|---|---|
| default, 1G | 8 MiB | 128 | 512 | 128 | 1024 | 1048576 | none | n | BLOCK-010, LAYOUT-008, LOG-001 |
| default, 10G | 16 MiB | 640 | 256 | 642 | 5136 | 1048576 | 256, 513 | n (n<256), n+1 (256..511), n+2 (512..639) | REGION-009 |
| `block_size=1M`, 1G | 1 MiB | 1024 | 4096 | 1024 | 8192 | 1048576 | none | n | PARAM-026 |
| `block_size=1M`, 3M | 1 MiB | 3 | 4096 | 3 | 24 | 1048576 | none | n | BAT-033 |
| `block_size=32M`, 100M | 32 MiB | 4 (last 4 MiB) | 128 | 4 | 32 | 1048576 | none | n | BAT-035, BAT-070 |
| `block_size=256M`, 1G | 256 MiB | 4 | 16 | 4 | 32 | 1048576 | none | n | PARAM-027 |
| `block_size=1M`, 131041M | 1 MiB | 131041 | 4096 | 131072 | 1048576 | 1048576 | 4096, 8193, ..., 127006 (31 entries: `(c+1)*4096+c`, c=0..30) | n + (n>>12) | BAT-043 |
| `block_size=1M`, 64T | 1 MiB | 67108864 | 4096 | 67125247 | 537001976 | 537919488 (513 MiB) | 4096, 8193, 12290, ... (16383 entries) | n + (n>>12) | BAT-042 |
| `subformat=fixed,block_state_zero=off,block_size=32M`, 100M | 32 MiB | 4 | 128 | 4 | 32 | 1048576 | none | n | BAT-035 first build |

  Notes: BAT-043: 131041 blocks give `(131040 >> 12) = 31` bitmap entries and exactly 131072 entries = 1048576 bytes: qemu's region Length is exactly 1 MiB with
  no spare entry (the entry count is a multiple of 8 bytes * 131072 = 1 MiB, `ROUND_UP` does nothing) [vhdx.c:1860]; the last payload block 131040 sits at
  index 131071, the last entry of the region. BAT-042: 67,108,864 payload entries all written (state 2, default `block_state_zero`) means 513 MiB of
  non-zero BAT bytes are physically written at create (the zero BAT shortcut applies only to dynamic + `block_state_zero=off`) [vhdx.c:1765-1789];
  the file is 545259520 bytes (520 MiB) long. Phase 2 needs about 513 MiB of RAM and disk for this one build.
- Pointer: qemu:block/vhdx.c:890-904 vhdx_calc_bat_entries; qemu:block/vhdx.c:1860-1861.

## Size not a multiple of the block size, with `subformat=fixed,block_state_zero=off` (VHDX-BAT-035 first build)

- Path: `vhdx_create_bat` fixed branch: `blk_co_truncate(data_file_offset + image_size)` [vhdx.c:1750-1751], then the entry loop `while (sector_num < total_sectors)`
  with `sector_num += sectors_per_block` [vhdx.c:1779-1788].
- Guards: none refuse a partial last block. The last block gets an entry although only `size - (blocks-1)*block_size` bytes of it exist in the file.
- Defaults: `use_zero_blocks` false only when `block_state_zero=off` is given [vhdx.c:1970-1974]; without it (default on) the entries are ZERO and
  the form (FULLY_PRESENT entry whose block ends past the file) does NOT arise (see `block_state_zero` above).
- Writes: entry k = `(data_file_offset + k * block_size) | 6` [vhdx.c:1781-1785] with `data_file_offset = 8388608` for log 1 MiB; for 100M/32M:
  0x800006, 0x2800006, 0x4800006, 0x6800006; file length 8 MiB + 100 MiB = 113246208, block 3 = bytes 109051904..142606335 with only 109051904..113246207
  (4 MiB) in the file.
- Parameter rules: `subformat=fixed` + `block_state_zero=off` + `block_size=32M` all legal together (32 MiB is a power of two multiple of 1 MiB) [vhdx.c:2007-2019].
- Reader side: qemu accepts it: `block_length = MIN(32 MiB, 100 MiB - 3*32 MiB) = 4 MiB` for entry index 3, `offset + 4 MiB = file length` so the end test passes
  [vhdx.c:929-931, 956-966]; the region test uses the full `block_size` against registered regions (log, BAT, metadata: all end below 5 MiB) and passes [vhdx.c:975].
  The tolerance holds only while the entry INDEX i satisfies `i * block_size <= size` (see Corrections: it is computed from the entry index, not the payload index).
- Unobserved: Windows' reaction to a block extending past the end of file.

## Allocating a block in a dynamic image by hand (VHDX-BAT-033, BAT-035 second build, BAT-070): what qemu will say about the result

These builds start from a qemu dynamic image and field-edit one BAT entry to FULLY_PRESENT. The form qemu itself would write is the same, so the edit has to
match what `vhdx_allocate_block` + `vhdx_update_bat_table_entry` produce (below) to be a form qemu could have made. Checked against the open path:

- Base for BAT-035 (second build) and BAT-070: `-o block_size=32M x.vhdx 100M` dynamic, file length L = 8388608 (8 MiB) [BAT layout by base; vhdx.c:1738, 1744].
  Entry 3 is at BAT FileOffset + 24 = 2097176 [vhdx.c:1335 `s->bat_offset + idx*8`]. `N = L/1 MiB = 8`, so the entry is `(8 << 20) | 6` = 0x800006 = 8388614.
  - BAT-035 (second build): append 4 MiB -> file length 12582912 (12 MiB); block 3 = 8388608.. +32 MiB, 4 MiB in the file. Passes `vhdx_check_bat_entries`
    (`block_length` 4 MiB, `offset + 4 MiB == file length`) [vhdx.c:956].
  - BAT-070: append 32 MiB -> file length 41943040 (40 MiB); block 3 ends at 40 MiB, 28 MiB past the virtual disk's end, which is allowed
    (`block_length` is 4 MiB, the block is wholly in the file) [vhdx.c:929-931]. qemu never writes a block of this size for entry 3: its own allocation of block 3 extends
    the file by `block_size` (32 MiB) as well [vhdx.c:1305-1306], so the form is the one qemu's allocator leaves (file ends at `offset + block_size`).
- BAT-033: base `-o block_size=1M x.vhdx 3M` dynamic; 3 blocks, entries 0..2; file length 8388608. Entry 0 = 0x100006 = 1048582 (offset 1 MiB, State 6) with the log moved
  to a 1 MiB-aligned offset (a choice: 8388608 gives a 9 MiB file). qemu checks: LogOffset multiple of 1 MiB and >= 1 MiB [vhdx-log.c:777-781]; the header-section is NOT a registered
  region, so a payload block at 1 MiB passes the region check as long as the (moved) log, BAT and metadata regions do not overlap it: block [1 MiB, 2 MiB) against BAT [2 MiB, 3 MiB)
  (`end <= start`: no overlap) [vhdx.c:239; 975]. qemu would never place a payload block at 1 MiB itself (allocation starts at `ROUND_UP(file length, 1 MiB)` >= 8 MiB) [vhdx.c:1286-1289].
- Pointer: qemu:block/vhdx.c:1286-1307 vhdx_allocate_block; 1312-1337 vhdx_update_bat_table_entry.

## Sector bitmap blocks and bitmap BAT entries: qemu never writes them

- Path: none. `vhdx_update_bat_table_entry` is called only with `sinfo->bat_idx` from `vhdx_block_translate` (a payload index) at create [vhdx.c:1784] and in `vhdx_co_writev`
  [vhdx.c:1414, 1513]; no function allocates a sector bitmap block or writes an entry at a bitmap index. The reader loop leaves a comment "Once differencing files are supported, verify
  sector bitmap blocks here" [vhdx.c:983-988].
- Writes: every bitmap entry is 0 (SB_BLOCK_NOT_PRESENT) in every qemu image; the states qemu ever writes to a BAT are 0 (NOT_PRESENT), 2 (ZERO) and 6 (FULLY_PRESENT) only
  [vhdx.c:1775-1777, 1416; vhdx.h:224-230]. States 1, 3, 5 (defined, read as zero) and 7 (PARTIALLY_PRESENT) cannot come from qemu-img; neither can a non-zero FileOffsetMB with state 0/1/2/3.
- Guards (reader): a state-6 entry at a bitmap index is not recognised as a bitmap entry. The check loop counts state-6 entries only: `payblocks` starts at `chunk_ratio` and decrements per FULLY_PRESENT entry
  examined, not per index [vhdx.c:911, 972-984]; the (ratio+1)-th state-6 entry is the first one treated as "sector bitmap" and skipped by the region check. So qemu region-checks a
  state-6 entry at a bitmap index like a payload block (offset, end-of-file and overlap tests apply) unless `chunk_ratio` state-6 entries precede it [derived].
- Unobserved: what the Windows reader does with sector bitmap state 6 in a non-differencing disk.

## Data writes: block states left by `qemu-io write` / any write through the driver (pilot record VHDX-LOG-002 and the "blocks" forms)

- Path: any write -> `vhdx_co_writev(sector_num, nb_sectors)` [vhdx.c:1352] (the sector-granular callback; front-end conversion `unobserved`) -> `vhdx_user_visible_write` once per open session
  [1373] -> loop per payload block [1378-1504]: `vhdx_block_translate` [1386] -> switch on state [1392].
- Guards, per block state [vhdx.c:1392-1486]:
  - NOT_PRESENT, UNDEFINED, UNMAPPED, UNMAPPED_v095: allocate (new block at the end of the file), data written, BAT entry -> FULLY_PRESENT through the log.
  - ZERO: the same, plus `use_zero_buffers = true`: the rest of the block must read as zero [1393-1398].
  - FULLY_PRESENT: no allocation, no BAT change, no log entry: the data is written in place at `BAT offset + block_offset` [1457-1478]. If that address is < 1 MiB -> -EFAULT [1460-1463].
  - PARTIALLY_PRESENT or any other value -> -EIO [1479-1485]. HasParent -> -ENOTSUP [1381-1384].
- Defaults / Writes (allocation), `vhdx_allocate_block(need_zero)` [vhdx.c:1275-1307]:
  - New block offset = `ROUND_UP(current file length, 1 MiB)`; new file length = offset + `block_size`, always (the whole block is reserved, also for the last partial block).
    With `need_zero` (old state ZERO) the file is truncated with `BDRV_REQ_ZERO_WRITE`; if the protocol returns anything but -ENOTSUP the new space is zero and no padding is written
    [1294-1302]; if -ENOTSUP, `vhdx_co_writev` writes zero padding itself (front `block_offset` bytes, back `block_size - (bytes_avail + block_offset)` bytes) around the data in one request
    starting at the block start [1426-1454]. Which of the two paths a given protocol layer takes is `unobserved` (file-posix / file-win32 not in the sources); the resulting file bytes are the same.
  - For a NOT_PRESENT block (dynamic, `block_state_zero=off`) there is no zero request: the file is extended without the zero flag [1305-1306] and the untouched part of the block is not written
    (reads zero because the extension is zero; protocol detail `unobserved`).
  - BAT entry written: `new_offset | 6` (block START, not the byte written) [vhdx.c:1329-1332; the offset is `sinfo.file_offset` before `+= block_offset` at 1427].
  - Partial write inside a block (e.g. 4 KiB at byte 4096 of block 0): the block is still allocated whole and becomes FULLY_PRESENT; qemu has no PARTIALLY_PRESENT state for non-differencing images; the bytes
    before and after the written range read zero.
  - A write spanning two blocks loops: each block is allocated in turn at the then-current end of file (block j+1 directly after block j when both are new), each with its own log entry and flush [1488-1497].
  - Allocation order = write order: the k-th block ever allocated is at `ROUND_UP(L0 + (k-1) * block_size, 1 MiB)` with L0 the file length before the first one, regardless of its virtual position.
    On a default 1G dynamic image (L0 = 8 MiB, block 8 MiB) block j allocated first is at 8 MiB; the second at 16 MiB; the entry values are 0x800006, 0x1000006, ... (see "After data writes" below).
  - On a `subformat=fixed` image with default `block_state_zero` (entries ZERO) the first allocated block goes to the END of the file (`data_file_offset + image_size`, ROUND_UP 1 MiB), not into the reserved area: for 1G,
    8 MiB + 1 GiB = 1082130432, entry 0x40800006, file length 1090519040 afterwards [derived from vhdx.c:1286-1306]. On a fixed image with `block_state_zero=off` (entries FULLY_PRESENT) the write is in place:
    no allocation, no BAT entry change, no log entry; only the header update of the first visible write happens.
- Writes (log, headers): per allocation one 8192-byte log entry, as in the "Writing data through qemu" section above. Details not stated there, from [vhdx-log.c:915-1000]:
  the BAT entry at index 0 (sector offset 0) takes the TRAILING branch (aligned_length 8, trailing_length 8: sector read from the file, first 8 bytes replaced); an entry at index >= 1 takes the LEADING branch
  (`sector_offset = 8*idx`, whole sector read, 8 bytes replaced at that offset). Both produce one descriptor and one data sector; the descriptor's `leading_bytes` are bytes 0-7 of the merged 4096-byte BAT sector,
  `trailing_bytes` its bytes 4092-4095, the data sector bytes 8..4091 [vhdx-log.c:846-852]. For a 1G default image the merged sector therefore starts with the new entry 0 (`06 00 80 00 00 00 00 00`),
  then 127 bytes-groups `02 00 00 00 00 00 00 00` (entries 1..127 = ZERO), then zeros.
- Log position over several allocations in ONE session: entry m (m = 1, 2, ...) is at log offset `(m-1) * 8192`, SequenceNumber m, Tail = 0 for the first and `(m-1)*8192` afterwards (`s->log.tail = s->log.write`
  after each write, and `s->log = logs.log` keeps it) [vhdx-log.c:945-948, 1037-1039, 1082]; a new random LogGuid per entry (the LogGuid is zero again before each write) [vhdx-log.c:899-902]. The ring wraps to 0 after
  `LogLength / 4096` sectors (128 entries in a 1 MiB log) [vhdx-log.c:99-107, 196]. Each NEW process (each `qemu-io` or `qemu-img` invocation) starts with `s->log` zero (open does not seed it when LogGuid is zero:
  `vhdx_parse_log` returns at 791-793 after setting only offset and length), so its first entry is again at log offset 0 with SequenceNumber 1 and Tail 0, overwriting the previous process's stale entry.
- Parameter rules: a read-only open cannot write; opening a dirty-log file read-write replays the log first (see Log section above).
- Unobserved: front-end (`qemu-io -c 'write -P 0xa5 0 4k'`), whether `file-posix` truncate honours `BDRV_REQ_ZERO_WRITE`, the request-splitting of the block layer for large writes.

## Zero writes, discard, map (qemu-io `write -z`, `discard`, `qemu-img map`, `qemu-img convert` zero detection)

- Path: none in this driver. `bdrv_vhdx` has `bdrv_co_readv`, `bdrv_co_writev`, `bdrv_co_create`, `bdrv_co_create_opts`, `bdrv_co_get_info`, `bdrv_co_check`, `bdrv_has_zero_init` and nothing else
  [qemu:block/vhdx.c:2264-2282 bdrv_vhdx]: no `bdrv_co_pdiscard`, no `bdrv_co_pwrite_zeroes`, no `bdrv_co_block_status`, no `bdrv_co_truncate`, no `bdrv_co_amend`, no backing-file support.
- Guards: what the generic layer does for a driver without these callbacks (discard ignored, zero write turned into a data write of zeros, `map` reporting everything as data) is in `block/io.c`, not in the
  sources: `unobserved`. If the fallback is a data write, `write -z` on a ZERO or NOT_PRESENT block allocates it FULLY_PRESENT with zero contents (the path above); `discard` leaves the BAT untouched.
- Writes: qemu therefore never produces state UNMAPPED (3), never changes a FULLY_PRESENT block back to ZERO or NOT_PRESENT (the only state restoration is the in-memory error path [vhdx.c:1508-1515]),
  and never reuses a block. A discarded or zero-written block form (ZERO or UNMAPPED over a previously allocated offset, an offset left behind) cannot be built with qemu-img.
- `vhdx_has_zero_init`: returns 1 when `bat_entries == 0`, or when entry 0 is not FULLY_PRESENT (dynamic, and fixed with ZERO entries); otherwise the protocol layer's value [vhdx.c:2201-2223].
  Used by `qemu-img convert` to decide whether it may skip zero source clusters (front end `unobserved`).
- Unobserved: all front-end behaviour.

## `qemu-img convert` into VHDX, `qemu-img resize`, `qemu-img amend`, `qemu-img check`

- convert: the target is created by the create path above (same options `-o subformat=... block_size=...` apply; the size is the source's virtual size, ROUNDed up to 512 [vhdx.c:2150-2151]), then the data is
  written through `vhdx_co_writev`. Result = a create section's base + the allocation rule above (one FULLY_PRESENT block per written block, in write order; zero blocks skipped only if the front end skips them).
  The option help says "Do not set to 'off' when using 'qemu-img convert' with subformat=dynamic" [vhdx.c:2256-2258; docs/system/qemu-block-drivers.rst.inc:356-362]; the reason is not stated in the sources: `unobserved`.
  The code has no refusal for it (NOT_PRESENT blocks take the normal allocation path [vhdx.c:1399-1405]).
- resize: no `bdrv_co_truncate` in the driver table [vhdx.c:2264-2282]; no function rewrites the VirtualDiskSize item, the BAT Length or the region table after create. The front-end message is `unobserved`
  (`block/io.c`); a resize form (VirtualDiskSize changed, BAT region extended) cannot be built with qemu-img.
- amend: no `bdrv_co_amend` -> not supported. snapshot / commit / rebase: no backing support, no snapshot callbacks.
- check: `vhdx_co_check` only (a) counts `corruptions_fixed++` when a log was replayed on open and (b) runs `vhdx_check_bat_entries(bs, &result->corruptions)`, which keeps going and counts every failing entry;
  it returns 0 and never repairs anything (the `fix` argument is unused) [vhdx.c:2186-2199]. The checks are exactly the three tests of `vhdx_check_bat_entries` (offset overflow, start after EOF, end after EOF, region overlap of a
  FULLY_PRESENT block) and nothing else: no header, region table, metadata or log check beyond what `vhdx_open` does. With `BDRV_O_CHECK` set `vhdx_open` skips its own BAT check [vhdx.c:1107-1112].
- Unobserved: process exit codes and message text.

## Creating a differencing file (`qemu-img create -b parent`, a VHDX with HasParent)

- Covered above under "Differencing (parent) file creation"; additions from this round: the `bdrv_vhdx` table has no backing-file member [vhdx.c:2264-2282]; `BlockdevCreateOptionsVhdx` has `file`, `size`, `log-size`,
  `block-size`, `subformat`, `block-state-zero` and nothing else [qemu:qapi/block-core.json:5489-5495 BlockdevCreateOptionsVhdx]; `vhdx_co_create` never sets bit 1 of File Parameters, never writes item
  A8D35F2D-B30B-454D-ABF7-D3D84834AB0C, and `vhdx_create_new_metadata` always writes `entry_count = 5` [vhdx.c:1645]. So an invocation with `-b` either is refused before the driver (front end: `unobserved`) or the driver ignores
  it and creates a plain image; in neither case is any HasParent / Parent Locator / sector-bitmap form produced. No non-pilot build in this unit asks qemu for one (the differencing records use Windows).
- Reader: a HasParent file is refused at open (-ENOTSUP with a locator, -EINVAL without) [vhdx.c:783-794], so qemu cannot be the oracle for any differencing form.

## Metadata region size (VHDX-USERMETA-006, VHDX-SIZE-005, VHDX-SIZE-008 build text "1 MB in files from qemu-img")

- Path: `vhdx_create_new_region_table` sets the metadata region Length to 1 MiB, fixed, for every size and option [vhdx.c:1867]; the written bytes are the 64 KiB table plus 40 bytes of items [vhdx.c:1692, 1697].
- Guards: no option changes it. A 1 MiB region cannot hold the 64 KiB table plus a 1 MiB user item (1,114,112 bytes) [VHDX-USERMETA-006 build text]; qemu-img cannot make a 2 MiB metadata region.
- Writes: on every qemu base the bytes right after the metadata region are free: metadata [3 MiB, 4 MiB), slack [4 MiB, 8 MiB) (file length 8 MiB for 1G default), nothing registered later. So growing the region in place to 2 MiB
  (Length field of entry 1 in both region tables: table offset 48 + 24 = 72, i.e. file offsets 196680 and 262216, 4 bytes, value 2097152; both table checksums recomputed) keeps it inside the file and free of overlaps
  [derived from the layout]. qemu then opens it (Length multiple of 1 MiB, no overlap) and ignores the content of any unknown user item (IsUser not tested, IsRequired -> -ENOTSUP) [vhdx.c:573-577, 750-755].
- Defaults: the logical and physical sector size items are 512 / 512 on every qemu image, so the 4096 variant of VHDX-SIZE-008 cannot come from qemu-img (no option) [vhdx.c:2066, 2074].
- Unobserved: whether the Windows stack accepts a metadata region grown by hand.

## Corrections

- line 284-285: "a last block that is only partially in the file is tolerated when the file reaches the end of the virtual disk" holds only for entry indices i with `i * block_size <= virtual size`: `block_length`
  is `MIN(block_size, total_sectors*512 - i*block_size)` where `i` is the BAT ENTRY index (uint64_t) not the payload index, so when bitmap entries precede the entry (payload index >= chunk_ratio, index shifted by the
  bitmap entry count) and `i*block_size` exceeds the disk size, the unsigned subtraction wraps, MIN returns `block_size`, and a partial last block is refused [qemu:block/vhdx.c:912, 929-930 vhdx_check_bat_entries;
  C unsigned arithmetic: `i` is declared uint64_t at 912]. Not visible for any build in this unit (all have entry index 3 or less when partial); runtime behaviour `unobserved`.
- line 288: no error; read it together with line 295-296: a non-6 state with a bad offset passes the open check but `vhdx_co_readv` returns -EIO for states 4 and 7+ when that block is read [qemu:block/vhdx.c:1244-1250].

## Base layouts (round 2)

Notation as above: M = 1048576. Common prefix (offsets 0 to 1 MiB: file identifier, Header 1 at 65536, Header 2 at 131072 active, Region Tables 196608 and 262144, reserved) as in the table at line 376-384; only Log, BAT,
metadata and tail rows are repeated. Random values are `unobserved` (size and place given).

### Dynamic bases the non-pilot builds start from (all log_size 1 MiB, `block_state_zero` on)

| base | BAT offset / Length | entries written | metadata table / items | file length | pointer |
|---|---|---|---|---|---|
| `-o block_size=1M x.vhdx 3M` (BAT-033) | 2097152 / 1048576 | 0..2 = 2 (ZERO) [24 bytes], rest of Length zero | 3145728 / 3211264 (BlockSize 1048576, VirtualDiskSize 3145728, Flags 0) | 8388608 | vhdx.c:1738, 1777, 1629, 1637 |
| `-o block_size=32M x.vhdx 100M` (BAT-070, BAT-035 second build) | 2097152 / 1048576 | 0..3 = 2 [32 bytes] | 3145728 / 3211264 (BlockSize 33554432, VirtualDiskSize 104857600) | 8388608 | same |
| `-o block_size=256M x.vhdx 1G` (PARAM-027) | 2097152 / 1048576 | 0..3 = 2 | 3145728 / 3211264 (BlockSize 268435456, VirtualDiskSize 1073741824) | 8388608 | same |
| `-o block_size=1M x.vhdx 131041M` (BAT-043) | 2097152 / 1048576 | entries 0..4095, 4097..8192, ... = 2; 31 bitmap indices (4096, 8193, ...) = 0; all 131072 entries inside the Length | 3145728 / 3211264 (BlockSize 1048576, VirtualDiskSize 137406447616) | 8388608 | vhdx.c:1860, 1865 |
| `-o block_size=1M x.vhdx 64T` (BAT-042) | 2097152 / 537919488 | payload indices = 2 (67,108,864 of them), 16383 bitmap indices = 0, last 114,689 entry slots (index 67125247..67239935) zero | 540016640 / 540082176 (BlockSize 1048576, VirtualDiskSize 70368744177664) | 545259520 (520 MiB) | vhdx.c:1738, 1860-1868 |

Tail of each: metadata region [meta, meta + 1 MiB) with only the first 64 KiB table and 40 item bytes written; then 4 MiB of slack to the file end (the "5 MiB" buffer minus the metadata's 1 MiB), all zero. For the 64T base the BAT bytes
are physically written non-zero (see BAT section), the rest of the file reads zero.

### Fixed bases and fixed + `block_state_zero=off` bases

| base | BAT | file length | pointer |
|---|---|---|---|
| `-o subformat=fixed x.vhdx 1G` (BLOCK-020, PARAM-020, LAYOUT-008 variant) | at 2097152 / 1048576, 128 entries = 2 (ZERO, offset 0) | 1082130432 | table at line 417-428 (unchanged); `data_file_offset` 8388608..1082130431 is sparse zero, referenced by no entry |
| `-o subformat=fixed,block_state_zero=off,block_size=32M x.vhdx 100M` (BAT-035 first build) | 2097152 / 1048576, entries 0..3 = 0x800006, 0x2800006, 0x4800006, 0x6800006 | 113246208 | vhdx.c:1750, 1781-1785 |
| `-o subformat=fixed,block_size=256M x.vhdx 1G` (variant of PARAM-027, if built fixed) | entries 0..3 = 2; with `block_state_zero=off` = (8 MiB + k*256 MiB) \| 6 = 0x800006, 0x10800006, 0x20800006, 0x30800006 | 1082130432 | vhdx.c:1750 |

### Bases built by field edit on a qemu image (the qemu-built case IDs)

- VHDX-LOG-001 = fresh `qemu-img create -f vhdx x.vhdx 1G`: layout and file length 8388608 at line 386-401 (unchanged). Used by VHDX-HEADER-010.
- VHDX-REGION-001 = VHDX-REGION-009 (10G base at line 455-468) with Required = 1 on both region entries of both tables, checksums recomputed:

| structure | offset | size | value / checksum | pointer or `unobserved` |
|---|---|---|---|---|
| File identifier, Header 1, Header 2 | 0, 65536, 131072 | 64 KiB each | as the common prefix; LogLength 1048576, LogOffset 1048576 | line 378-380 |
| Region Table 1 | 196608 | 65536 | `regi`, EntryCount 2; entry 0 BAT: FileOffset 2097152, Length 1048576, Required 1; entry 1 metadata: FileOffset 3145728, Length 1048576, Required 1; CRC-32C recomputed (value `unobserved`, deterministic) | line 192-202; edit per VHDX-REGION-001 record |
| Region Table 2 | 262144 | 65536 | byte-identical to Table 1 | vhdx.c:1897 |
| Log | 1048576 | 1048576 | zero | |
| BAT | 2097152 | 1048576 | 642 entries: payload indices 0..255, 257..512, 514..641 = 2; 256 and 513 = 0 | line 461 |
| Metadata table / items | 3145728 / 3211264 | 65536 / 40 | BlockSize 16777216, VirtualDiskSize 10737418240 | line 462-463 |
| Slack | 4194304 | 4194304 | zero | |

  File length 8388608. qemu opens it unchanged: the Required bit on the known regions is not inspected [vhdx.c:611-616].
- VHDX-REGION-003 = REGION-001 + a third region at 4194304 (1 MiB of 0xA5 there) with an unknown GUID, Required 0, in both tables (EntryCount 3, entry 2 at table offset 80):

| structure | offset | size | value | pointer |
|---|---|---|---|---|
| (as REGION-001 up to the metadata) | 0 .. 4194303 | | EntryCount 3 in both tables | |
| Region 3 body | 4194304 | 1048576 | fill 0xA5 | VHDX-REGION-003 record |
| Slack | 5242880 | 3145728 | zero | |

  File length 8388608 (the new region ends at 5242880, inside the file). qemu: unknown GUID, Required 0 -> accepted, registered for the overlap check; region [4194304, 5242880) touches metadata end 4194304: no overlap
  [vhdx.c:239, 586, 611]. A region at 4 MiB would be overwritten by nothing qemu writes (the first payload block is allocated at ROUND_UP(file length) = 8 MiB) [vhdx.c:1286-1289].
- VHDX-REGION-004 = REGION-001 + 2045 more regions: entries 2..2046 at table offsets 80..65519, region k at 4194304 + k*1048576 (k = 0..2044), the last ending at 2148532224 = 2049 MiB:

| structure | offset | size | value | pointer |
|---|---|---|---|---|
| (as REGION-001 up to the metadata) | 0 .. 4194303 | | EntryCount 2047 in both tables; table bytes 65520..65535 zero | |
| Region bodies | 4194304 .. 2148532223 | 2045 x 1048576 | sparse zero | VHDX-REGION-004 record |

  File length 2148532224 (sparse extension). qemu: EntryCount 2047 is the largest it accepts (`> 2047` refused) [vhdx.c:558-561]; 2045 unknown non-required regions, each registered; none overlaps another [vhdx.c:573-584].

### After data writes (pilot record VHDX-LOG-002 and any build that opens a qemu image read-write once)

Base: `-o` defaults 1G dynamic (line 386-401), then one `qemu-io -c 'write -P 0xa5 0 4k'` (4096 bytes at virtual offset 0), one process:

| structure | offset | size | value after the write | pointer or `unobserved` |
|---|---|---|---|---|
| Header 1 | 65536 | 80 used | SequenceNumber r+6, LogGuid zero, FileWriteGuid = session guid, DataWriteGuid g1; checksum recomputed (`unobserved` value) | vhdx.c:356-417 (six `vhdx_update_header` calls); line 366-367 |
| Header 2 (active) | 131072 | 80 used | SequenceNumber r+7, LogGuid zero, FileWriteGuid = session guid, DataWriteGuid g2 (g1 != g2) | same |
| Region tables | 196608, 262144 | | unchanged (byte-identical, Required 0) | not written |
| Log | 1048576 | 1048576 | bytes 0..8191 = the stale entry: header `loge`, EntryLength 8192, Tail 0, SequenceNumber 1, DescriptorCount 1, LogGuid = the (now cleared) session log guid, FlushedFileOffset = LastFileOffset = 16777216; descriptor `desc` at entry offset 64: leading_bytes 0x0000000000800006, trailing_bytes 0, file_offset 2097152, sequence 1; data sector at 4096: `data` signature, sequence 1, 4084 bytes = entries 1..127 (`02 00 ...`) then zeros; rest of the log zero | vhdx-log.c:945-960, 976-1017 |
| BAT | 2097152 | 1048576 | entry 0 = 0x0000000000800006 (FULLY_PRESENT, offset 8 MiB); entries 1..127 = 2 | vhdx.c:1329-1332; vhdx-log.c:494-592 (replay writes the sector) |
| Metadata | 3145728 | | unchanged | |
| Slack | 4194304 | 4194304 | zero | |
| Payload block 0 | 8388608 | 8388608 | bytes 0..4095 = 0xA5, bytes 4096..8388607 zero (either by `BDRV_REQ_ZERO_WRITE` truncation or explicit zero padding) | vhdx.c:1294-1302, 1426-1454 |

File length 16777216 (16 MiB). With a second write into another block in the same process: block 1 at 16777216, new length 25165824, BAT entry 1 = 0x1000006, a second 8192-byte entry at log offset 8192
(SequenceNumber 2, Tail 8192, a new LogGuid), Header sequence numbers up by six more. Two separate processes: the second process's entry overwrites log offset 0 (SequenceNumber 1) and the first block
stays where it is. Random values `r`, g1, g2, session guid, LogGuid and the header checksums are `unobserved` (random); the header-sequence arithmetic assumes the six update calls of the three phases (visible write,
log guid set, log guid clear) [vhdx.c:407-417; vhdx-log.c:899-902, 586].

## Record matching (round 2)

| record | qemu behaviour traced | note |
|---|---|---|
| VHDX-BLOCK-010 | default create, ZERO entries | matches `block_state_zero` section |
| VHDX-BLOCK-020 | fixed + ZERO entries, file length 1082130432 | matches |
| VHDX-PARAM-020 | fixed, LeaveBlocksAllocated | matches (File Parameters Flags 1, HasParent 0) |
| VHDX-PARAM-026 / PARAM-027 | block_size 1M / 256M (1G) | matches; 512M is clamped to 256M, 3M is refused (not a power of two) |
| VHDX-LAYOUT-008 | 4 MiB tail (dynamic), +virtual size (fixed) | matches: file length minus end of metadata region |
| VHDX-BAT-035, BAT-070, BAT-033 | field-edit on a qemu dynamic base; first build of BAT-035 (fixed, off, 32M, 100M) | matches; see allocation section |
| VHDX-BAT-042, BAT-043 | 64T / 1 MiB blocks; 131041M / 1 MiB blocks | matches; BAT-042 needs a 513 MiB BAT written |
| VHDX-INV-LAYOUT-013..024, 100..103, REGION bases | REGION-001/003/004 layouts | qemu opens each (see "Bases built by field edit") |
| VHDX-HEADER-010 | base LOG-001 | matches |
| VHDX-HEADER-017 | Disk2vhd route; field-edit on a Windows base | no qemu build; qemu only documents the form and accepts it [vhdx.c:494-503] |
| VHDX-SIZE-005, SIZE-008, USERMETA-006 | qemu appears only in the "1 MB metadata region" remark | New-VHD bases; qemu cannot give the 4096 sector variant or a 2 MiB metadata region (grow in place: see metadata section) |

## Counts (round 2)
Sections added: BAT entry layout (with a by-base table of 9 bases), size-not-multiple fixed/off, hand-allocated blocks (3 builds), sector bitmap, data writes (states, allocation, partial, spanning, fixed in place, log position,
multi-session), zero/discard/map, convert/resize/amend/check, differencing creation, metadata region size = 10 sections; 1 correction (+1 reading note); 8 new base tables plus 5 field-edit bases and one after-write layout.
Claims marked `unobserved`: front ends (qemu-img.c, qemu-io-cmds.c), block/io.c fallbacks for discard / write -z / truncate, protocol zero-write truncate, request size of a 513 MiB write, Windows reactions, random values.
Records with no qemu build route: none of the 15 qemu-img records is unmatched; three need something qemu-img cannot make (USERMETA-006 metadata region of 2 MiB, SIZE-008 4096-byte sectors, HEADER-017 Disk2vhd capture).
