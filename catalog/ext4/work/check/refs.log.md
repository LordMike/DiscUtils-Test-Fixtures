# check_refs.py on the merged catalog (784 records, 748 non-retired)

Result: FAIL (exit 1), 38 failures, no dangling IDs, no live case referencing a retired case.

check_refs.py was changed in this unit: it crashed on `requires`/`excludes` entries that are now structured objects
(`{"mount": "acl"}`); these are serialised and counted as options (1062 uses, 213 distinct values). A `retired-referenced`
check was added (a non-retired case naming a retired one); it finds none.

## Failures

- asymmetric-interaction: 38. In every one the case holding the reference is retired or its target is (retired cases kept
  their outgoing `interacts_with` when live cases had their references to them removed). Per pair:
- asymmetric-interaction: EXT4-BITMAPS-012 (retired) lists EXT4-BITMAPS-002 (hypothesis); EXT4-BITMAPS-002 does not list EXT4-BITMAPS-012
- asymmetric-interaction: EXT4-BITMAPS-012 (retired) lists EXT4-BITMAPS-004 (hypothesis); EXT4-BITMAPS-004 does not list EXT4-BITMAPS-012
- asymmetric-interaction: EXT4-CASEFOLD-009 (retired) lists EXT4-CASEFOLD-002 (hypothesis); EXT4-CASEFOLD-002 does not list EXT4-CASEFOLD-009
- asymmetric-interaction: EXT4-CASEFOLD-009 (retired) lists EXT4-CASEFOLD-026 (hypothesis); EXT4-CASEFOLD-026 does not list EXT4-CASEFOLD-009
- asymmetric-interaction: EXT4-CASEFOLD-009 (retired) lists EXT4-CASEFOLD-027 (hypothesis); EXT4-CASEFOLD-027 does not list EXT4-CASEFOLD-009
- asymmetric-interaction: EXT4-CASEFOLD-009 (retired) lists EXT4-NAMES-004 (hypothesis); EXT4-NAMES-004 does not list EXT4-CASEFOLD-009
- asymmetric-interaction: EXT4-CASEFOLD-010 (retired) lists EXT4-NAMES-006 (hypothesis); EXT4-NAMES-006 does not list EXT4-CASEFOLD-010
- asymmetric-interaction: EXT4-CRYPT-028 (retired) lists EXT4-CRYPT-004 (hypothesis); EXT4-CRYPT-004 does not list EXT4-CRYPT-028
- asymmetric-interaction: EXT4-CRYPT-030 (retired) lists EXT4-CRYPT-004 (hypothesis); EXT4-CRYPT-004 does not list EXT4-CRYPT-030
- asymmetric-interaction: EXT4-CRYPT-031 (retired) lists EXT4-JOURNAL-001 (hypothesis); EXT4-JOURNAL-001 does not list EXT4-CRYPT-031
- asymmetric-interaction: EXT4-DIR-012 (retired) lists EXT4-HTREE-023 (hypothesis); EXT4-HTREE-023 does not list EXT4-DIR-012
- asymmetric-interaction: EXT4-DIR-012 (retired) lists EXT4-SPARSE-002 (hypothesis); EXT4-SPARSE-002 does not list EXT4-DIR-012
- asymmetric-interaction: EXT4-DIR-012 (retired) lists EXT4-SPARSE-003 (hypothesis); EXT4-SPARSE-003 does not list EXT4-DIR-012
- asymmetric-interaction: EXT4-DIR-020 (retired) lists EXT4-DIR-019 (hypothesis); EXT4-DIR-019 does not list EXT4-DIR-020
- asymmetric-interaction: EXT4-DIR-020 (retired) lists EXT4-DIR-003 (hypothesis); EXT4-DIR-003 does not list EXT4-DIR-020
- asymmetric-interaction: EXT4-DIR-020 (retired) lists EXT4-SPECIAL-009 (hypothesis); EXT4-SPECIAL-009 does not list EXT4-DIR-020
- asymmetric-interaction: EXT4-HTREE-025 (retired) lists EXT4-HTREE-002 (hypothesis); EXT4-HTREE-002 does not list EXT4-HTREE-025
- asymmetric-interaction: EXT4-HTREE-025 (retired) lists EXT4-HTREE-017 (hypothesis); EXT4-HTREE-017 does not list EXT4-HTREE-025
- asymmetric-interaction: EXT4-HTREE-029 (retired) lists EXT4-HTREE-002 (hypothesis); EXT4-HTREE-002 does not list EXT4-HTREE-029
- asymmetric-interaction: EXT4-HTREE-029 (retired) lists EXT4-HTREE-003 (hypothesis); EXT4-HTREE-003 does not list EXT4-HTREE-029
- asymmetric-interaction: EXT4-INLINE-034 (retired) lists EXT4-EXTENTS-001 (hypothesis); EXT4-EXTENTS-001 does not list EXT4-INLINE-034
- asymmetric-interaction: EXT4-MMP-012 (retired) lists EXT4-CSUM-018 (hypothesis); EXT4-CSUM-018 does not list EXT4-MMP-012
- asymmetric-interaction: EXT4-ORPHAN-007 (retired) lists EXT4-STATE-012 (hypothesis); EXT4-STATE-012 does not list EXT4-ORPHAN-007
- asymmetric-interaction: EXT4-ORPHAN-020 (retired) lists EXT4-ORPHAN-012 (hypothesis); EXT4-ORPHAN-012 does not list EXT4-ORPHAN-020
- asymmetric-interaction: EXT4-QUOTA-018 (retired) lists EXT4-STATE-003 (hypothesis); EXT4-STATE-003 does not list EXT4-QUOTA-018
- asymmetric-interaction: EXT4-SPECIALINO-026 (retired) lists EXT4-SPECIALINO-002 (hypothesis); EXT4-SPECIALINO-002 does not list EXT4-SPECIALINO-026
- asymmetric-interaction: EXT4-STATE-024 (retired) lists EXT4-DIR-001 (hypothesis); EXT4-DIR-001 does not list EXT4-STATE-024
- asymmetric-interaction: EXT4-STATE-024 (retired) lists EXT4-INODE-033 (hypothesis); EXT4-INODE-033 does not list EXT4-STATE-024
- asymmetric-interaction: EXT4-SUPER-026 (retired) lists EXT4-CASEFOLD-016 (hypothesis); EXT4-CASEFOLD-016 does not list EXT4-SUPER-026
- asymmetric-interaction: EXT4-SUPER-058 (retired) lists EXT4-GROUPS-020 (hypothesis); EXT4-GROUPS-020 does not list EXT4-SUPER-058
- asymmetric-interaction: EXT4-SUPER-058 (retired) lists EXT4-GROUPS-021 (hypothesis); EXT4-GROUPS-021 does not list EXT4-SUPER-058
- asymmetric-interaction: EXT4-SYMLINK-011 (retired) lists EXT4-EXTENTS-001 (hypothesis); EXT4-EXTENTS-001 does not list EXT4-SYMLINK-011
- asymmetric-interaction: EXT4-SYMLINK-011 (retired) lists EXT4-SYMLINK-001 (hypothesis); EXT4-SYMLINK-001 does not list EXT4-SYMLINK-011
- asymmetric-interaction: EXT4-VERITY-016 (retired) lists EXT4-BLOCKMAP-001 (hypothesis); EXT4-BLOCKMAP-001 does not list EXT4-VERITY-016
- asymmetric-interaction: EXT4-VERITY-018 (retired) lists EXT4-VERITY-002 (hypothesis); EXT4-VERITY-002 does not list EXT4-VERITY-018
- asymmetric-interaction: EXT4-XATTR-028 (retired) lists EXT4-XATTR-001 (hypothesis); EXT4-XATTR-001 does not list EXT4-XATTR-028
- asymmetric-interaction: EXT4-XATTR-028 (retired) lists EXT4-XATTR-002 (hypothesis); EXT4-XATTR-002 does not list EXT4-XATTR-028
- asymmetric-interaction: EXT4-XATTR-028 (retired) lists EXT4-XATTR-011 (hypothesis); EXT4-XATTR-011 does not list EXT4-XATTR-028

- supersede-not-reciprocal: 1 at first (`EXT4-JOURNAL-053.superseded_by` = 034, while 034.supersedes = 033). It is a true link;
  `supersedes` is single-valued. check_refs.py now accepts a non-reciprocal `superseded_by` when the target's `supersedes`
  names another case and the target's `notes` name this one (034's notes name 053). No longer a failure.

## Fixes

`work/fix/REFS.patch.jsonl` (23 ops, each with `why`): one `set` per case holding unreciprocated `interacts_with`
entries whose pair involves a retired case. A copy of
cases.jsonl with the patch applied passes check_refs.py (RESULT: OK).

## Unresolved

- None.
