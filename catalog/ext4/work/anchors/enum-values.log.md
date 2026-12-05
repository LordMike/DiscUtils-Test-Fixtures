# enum-values anchor list (redo)

Script: tools/corpus/ext4/anchors/enum-values.py (run in WSL: `~/.venvs/corpus/bin/python`, needs gcc + libclang).
Method: `#define` values from `gcc -E -dD` (header with `#include` lines blanked, line numbers kept; `-D__KERNEL__ -DIS_ENABLED(x)=0`);
enum members from libclang `enum_value`. Same 52 (file, pattern, field) entries as the old extractor, EXT4_FC_REASON_* included.

## Self-check output
items: 242; defines: 229; enum members: 14; scan names checked: 229; enum asserts: 88
self-check passed: preprocessor names == line-scan names; clang enum values confirmed by gcc _Static_assert
- defines: names from the preprocessor equal names from an independent line scan of `#define NAME` (object-like) for every pattern.
- enums: gcc `_Static_assert(NAME == value)` for all 88 members libclang read from the 5 headers that contain enums; none failed.
- every pattern yields at least one item, every file exists, the source line contains the name.

## Diff vs old (old 236 items, new 242)
6 added, 0 removed, 0 value/field/comment changes: EXT4_BG_INODE_BITMAP_CSUM_HI_END, EXT4_BG_BLOCK_BITMAP_CSUM_HI_END,
HKDF_CONTEXT_KEY_IDENTIFIER_FOR_HW_WRAPPED_KEY, EXT4_IOC_CHECKPOINT_FLAG_VALID, V2_INITQMAGICS, V2_INITQVERSIONS
(old regex extractor dropped them; presumably multi-line or parenthesised definitions).

## Unresolved
- Old entry `fs/ext4/ext4.h EXT4_DIRENT_\w+` ('dirent') matched nothing as an object-like macro (only function-like
  `EXT4_DIRENT_HASHES(entry)` exists); dropped, since the script fails on a pattern with no item.
- Static asserts only check enum members, not #define values (no independent value evaluation for defines).
