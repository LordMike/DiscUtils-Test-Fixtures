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
  Parent Locator) must all be present, else -ENOTSUP [758-761] (a missing Page 83 item also refuses). Then reads File Parameters at `entry.offset` [763-768].
  - File Parameters HasParent (bit 1): Parent Locator present -> -ENOTSUP "temp, until differencing files are supported"; absent -> -EINVAL [783-794]. This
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
