# Change points and checkpoints (change_points.py)

Run: `python tools/corpus/common/change_points.py --catalog catalog/ext4`. Source cache: C:\Users\MichaelBisbjerg\.cache\corpus-src\linux\v7.3 and C:\Users\MichaelBisbjerg\.cache\corpus-src\e2fsprogs\v1.47.4.
Cut-off: v2.6.28 (kernel); e2fsprogs cut-off release v1.41.3 = newest release dated at or before v2.6.28.

Rule (SKILL.md steps 2-3, SI-023): change points are past-form cases (`superseded_by` set), ledger rows of kind default-change/format-change, each with the range of releases that wrote the older form. A plain `since` is not one. Not detected by script: a `since` that adds a value to an existing field or flag set (NOT DETECTED: records carry no link from a value to its parent field or flag set, and no ledger kind marks it, so it needs a field or a worker).
Kernel long-term releases preferred (constant KERNEL_LTS in the script, a selection preference, not a catalog claim); e2fsprogs has none.

Change points: 105

- e2fsprogs / ledger: 20
- e2fsprogs / past-form: 11
- linux / ledger: 46
- linux / past-form: 28

Not counted: 337 cases with a plain since; 107 ledger rows of other kinds (tool-only, new-only, refused-by-newer); 11 old-only rows that name no case with a last writer (1 old-only rows counted); 14 pinned-version mentions; 45 change points whose older form ended before the cut-off; 3 change points at the release where their past-form case starts (no older form); 2 change-kind ledger rows with no version text.

Checkpoints: 11 for 105 change points (linux 6, e2fsprogs 5, each including its cut-off release)

- v2.6.28 (linux) [cut-off]: covers 53 change points: v2.6.29-rc1, v2.6.29, v2.6.29, v2.6.30, v2.6.32, v2.6.36-rc1, v2.6.36, v2.6.36, v2.6.37, v3.0-rc1, v3.3, v3.5-rc1, v3.5, v3.6, v3.7-rc1, v3.7, v3.8, v4.0-rc1, v4.3, v4.4-rc1, v4.4, v4.11-rc1, v4.13-rc1, v4.13, v4.13, v4.17-rc1, v4.19-rc1, v4.19, v4.20-rc1, v5.4-rc1, v5.7-rc1, v5.10-rc1, v5.10-rc2, v5.10, v5.11-rc1, v5.12, v5.13-rc1, v5.13, v5.16, v6.1-rc1, v6.1, v6.1, v6.2-rc5, v6.2, v6.3-rc1, v6.7-rc1, v6.8-rc1, v6.15-rc1, v6.17-rc3, v6.19-rc1, v6.19, v7.0-rc1, v7.1
- v3.8 (linux): covers 47 change points: v3.9, v3.11, v3.17, v4.0-rc1, v4.3, v4.4-rc1, v4.4-rc5, v4.4, v4.4, v4.11-rc1, v4.13-rc1, v4.13, v4.13, v4.17-rc1, v4.19-rc1, v4.19-rc1, v4.19, v4.20-rc1, v5.4-rc1, v5.4-rc1, v5.6-rc1, v5.6, v5.7-rc1, v5.7, v5.10-rc1, v5.10-rc2, v5.10, v5.11-rc1, v5.12, v5.13-rc1, v5.13, v5.16, v6.1-rc1, v6.1, v6.1, v6.2-rc5, v6.2, v6.3-rc1, v6.7-rc1, v6.8-rc1, v6.15-rc1, v6.17-rc3, v6.19-rc1, v6.19, v7.0-rc1, v7.0, v7.1
- v3.16 (linux): covers 46 change points: v3.17, v3.17, v4.0-rc1, v4.3, v4.4-rc1, v4.4-rc5, v4.4, v4.4, v4.11-rc1, v4.13-rc1, v4.13, v4.13, v4.17-rc1, v4.19-rc1, v4.19-rc1, v4.19, v4.20-rc1, v5.4-rc1, v5.4-rc1, v5.6-rc1, v5.6, v5.7-rc1, v5.7, v5.10-rc1, v5.10-rc2, v5.10, v5.11-rc1, v5.12, v5.13-rc1, v5.13, v5.16, v6.1-rc1, v6.1, v6.1, v6.2-rc5, v6.2, v6.3-rc1, v6.7-rc1, v6.8-rc1, v6.15-rc1, v6.17-rc3, v6.19-rc1, v6.19, v7.0-rc1, v7.0, v7.1
- v4.19 (linux): covers 33 change points: v4.20-rc1, v5.4-rc1, v5.4-rc1, v5.4, v5.4, v5.6-rc1, v5.6, v5.7-rc1, v5.7, v5.10-rc1, v5.10-rc2, v5.10, v5.11-rc1, v5.12, v5.13-rc1, v5.13, v5.16, v5.19, v6.1-rc1, v6.1, v6.1, v6.2-rc5, v6.2, v6.3-rc1, v6.7-rc1, v6.8-rc1, v6.15-rc1, v6.17-rc3, v6.19-rc1, v6.19, v7.0-rc1, v7.0, v7.1
- v5.10 (linux): covers 26 change points: v5.11-rc1, v5.12, v5.13-rc1, v5.13, v5.13, v5.16, v5.16, v5.19, v6.1-rc1, v6.1, v6.1, v6.1, v6.2-rc5, v6.2, v6.2, v6.2, v6.3-rc1, v6.7-rc1, v6.8-rc1, v6.15-rc1, v6.17-rc3, v6.19-rc1, v6.19, v7.0-rc1, v7.0, v7.1
- v6.12 (linux): covers 8 change points: v6.13, v6.15-rc1, v6.17-rc3, v6.19-rc1, v6.19, v7.0-rc1, v7.0, v7.1
- v1.41.3 (e2fsprogs) [cut-off]: covers 24 change points: v1.41.4, v1.41.7, v1.41.10, v1.41.12, v1.41.13, v1.42.0, v1.42.8, v1.42.10, v1.42.11, v1.42.12, v1.42.12, v1.42.13, v1.43.0, v1.43.2, v1.43.4, v1.43.9, v1.44.0, v1.44.3, v1.46.0, v1.46.0, v1.46.4, v1.46.6, v1.47.0, v1.47.3
- v1.42.4 (e2fsprogs): covers 20 change points: v1.42.5, v1.42.8, v1.42.10, v1.42.11, v1.42.12, v1.42.12, v1.42.13, v1.43.0, v1.43.2, v1.43.4, v1.43.9, v1.44.0, v1.44.3, v1.45.5, v1.46.0, v1.46.0, v1.46.4, v1.46.6, v1.47.0, v1.47.3
- v1.43.9 (e2fsprogs): covers 10 change points: v1.44.0, v1.44.0, v1.44.3, v1.45.5, v1.46.0, v1.46.0, v1.46.4, v1.46.6, v1.47.0, v1.47.3
- v1.45.0 (e2fsprogs): covers 9 change points: v1.45.1, v1.45.1, v1.45.5, v1.46.0, v1.46.0, v1.46.4, v1.46.6, v1.47.0, v1.47.3
- v1.47.3 (e2fsprogs): covers 2 change points: v1.47.4, v1.47.4

Change points (older-form range):

- [0] e2fsprogs v1.41.4 past-form: v1.41.3..v1.41.3: EXT4-HTREE-028, EXT4-HTREE-026
- [1] e2fsprogs v1.41.7 ledger: v1.41.3..v1.41.6: EXT4-SUPER-072
- [2] e2fsprogs v1.41.10 past-form: v1.41.3..v1.41.9: EXT4-GROUPS-037, EXT4-GROUPS-040
- [3] e2fsprogs v1.41.12 ledger: v1.41.3..v1.41.11: EXT4-GROUPS-015, EXT4-GROUPS-016
- [4] e2fsprogs v1.41.13 ledger: v1.41.3..v1.41.12: EXT4-STATE-005, EXT4-STATE-006, EXT4-SUPER-049
- [5] e2fsprogs v1.42.0 ledger: v1.41.3..v1.41.14: EXT4-BIGALLOC-001, EXT4-BIGALLOC-003, EXT4-QUOTA-001
- [6] e2fsprogs v1.42.5 past-form: v1.42..v1.42.4: EXT4-QUOTA-001, EXT4-QUOTA-019
- [7] e2fsprogs v1.42.8 past-form: v1.41.3..v1.42.7: EXT4-OWNER-008, EXT4-OWNER-012
- [8] e2fsprogs v1.42.10 ledger: v1.41.3..v1.42.9: EXT4-QUOTA-001
- [9] e2fsprogs v1.42.11 ledger: v1.41.3..v1.42.10: EXT4-BITMAPS-008, EXT4-STATE-005, EXT4-STATE-006, EXT4-SUPER-049
- [10] e2fsprogs v1.42.12 ledger: v1.41.3..v1.42.11: EXT4-GROUPS-018, EXT4-GROUPS-037
- [11] e2fsprogs v1.42.12 past-form: v1.41.3..v1.42.11: EXT4-GROUPS-018, EXT4-GROUPS-037
- [12] e2fsprogs v1.42.13 ledger: v1.41.3..v1.42.12: EXT4-BLOCKMAP-019
- [13] e2fsprogs v1.43.0 ledger: v1.41.3..v1.42.13: EXT4-CSUM-004, EXT4-CSUM-005, EXT4-CSUM-018, EXT4-GROUPS-008, EXT4-GROUPS-009, EXT4-SUPER-060, EXT4-DIR-006, EXT4-DIR-014, EXT4-HTREE-019, EXT4-HTREE-020, EXT4-EXTENTS-004, EXT4-EXTENTS-005, EXT4-INODE-002, EXT4-INODE-003
- [14] e2fsprogs v1.43.2 ledger: v1.41.3..v1.43.1: EXT4-JOURNAL-018
- [15] e2fsprogs v1.43.4 ledger: v1.41.3..v1.43.3: EXT4-INLINE-002, EXT4-INLINE-008, EXT4-XATTR-001, EXT4-XATTR-002, EXT4-XATTR-005, EXT4-CSUM-002
- [16] e2fsprogs v1.43.9 ledger: v1.41.3..v1.43.8: EXT4-INODE-024
- [17] e2fsprogs v1.44.0 ledger: v1.41.3..v1.43.9: EXT4-CSUM-004, EXT4-CSUM-005, EXT4-HTREE-005, EXT4-HTREE-023, EXT4-HTREE-024
- [18] e2fsprogs v1.44.0 past-form: v1.43..v1.43.9: EXT4-INLINE-030, EXT4-INLINE-035
- [19] e2fsprogs v1.44.3 past-form: v1.41.3..v1.44.2: EXT4-RESIZE-005, EXT4-RESIZE-006
- [20] e2fsprogs v1.45.1 ledger: v1.45.0..v1.45.0: EXT4-CASEFOLD-001, EXT4-CASEFOLD-018
- [21] e2fsprogs v1.45.1 past-form: v1.45.0..v1.45.0: EXT4-CASEFOLD-001, EXT4-CASEFOLD-018
- [22] e2fsprogs v1.45.5 past-form: v1.42..v1.45.4: EXT4-SPECIALINO-006, EXT4-SPECIALINO-028
- [23] e2fsprogs v1.46.0 ledger: v1.41.3..v1.45.7: EXT4-FASTCOMMIT-001, EXT4-FASTCOMMIT-002, EXT4-JOURNAL-041, EXT4-JOURNAL-050
- [24] e2fsprogs v1.46.0 past-form: v1.41.3..v1.45.7: EXT4-SUPER-055, EXT4-SUPER-054
- [25] e2fsprogs v1.46.4 ledger: v1.41.3..v1.46.3: EXT4-BIGALLOC-001, EXT4-BIGALLOC-003, EXT4-INODE-001, EXT4-INODE-002, EXT4-SUPER-002, EXT4-SUPER-010
- [26] e2fsprogs v1.46.6 ledger: v1.41.3..v1.46.5: EXT4-XATTR-010
- [27] e2fsprogs v1.47.0 ledger: v1.41.3..v1.46.6: EXT4-CSUM-018, EXT4-CSUM-019, EXT4-ORPHAN-001, EXT4-ORPHAN-008
- [28] e2fsprogs v1.47.3 ledger: v1.41.3..v1.47.2: EXT4-SUPER-067, EXT4-XATTR-011
- [29] e2fsprogs v1.47.4 ledger: v1.47.0..v1.47.3: EXT4-ORPHAN-010, EXT4-ORPHAN-021, EXT4-ORPHAN-011
- [30] e2fsprogs v1.47.4 past-form: v1.47.0..v1.47.3: EXT4-ORPHAN-010, EXT4-ORPHAN-021
- [31] linux v2.6.29-rc1 ledger: v2.6.28..v2.6.28: EXT4-SUPER-019, EXT4-SUPER-020, EXT4-NAMES-015
- [32] linux v2.6.29 ledger: v2.6.28..v2.6.28: EXT4-ORPHAN-001
- [33] linux v2.6.29 past-form: v2.6.28..v2.6.28: EXT4-NAMES-015, EXT4-NAMES-018
- [34] linux v2.6.30 past-form: v2.6.28..v2.6.29: EXT4-IFLAGS-018, EXT4-IFLAGS-020
- [35] linux v2.6.32 past-form: v2.6.28..v2.6.31: EXT4-TIME-015, EXT4-TIME-031
- [36] linux v2.6.36-rc1 ledger: v2.6.28..v2.6.35: EXT4-STATE-005, EXT4-STATE-006, EXT4-SUPER-049, EXT4-SUPER-030, EXT4-SUPER-031
- [37] linux v2.6.36 ledger: v2.6.28..v2.6.35: EXT4-STATE-005, EXT4-STATE-006, EXT4-SUPER-049, EXT4-SUPER-030, EXT4-SUPER-031
- [38] linux v2.6.36 past-form: v2.6.28..v2.6.35: EXT4-STATE-005, EXT4-STATE-026
- [39] linux v2.6.37 ledger: v2.6.28..v2.6.36: EXT4-BITMAPS-008
- [40] linux v3.0-rc1 ledger: v2.6.28..v2.6.39: EXT4-EXTENTS-031, EXT4-EXTENTS-032
- [41] linux v3.3 past-form: v2.6.28..v3.2: EXT4-RESIZE-010, EXT4-RESIZE-020
- [42] linux v3.5-rc1 ledger: v2.6.28..v3.4: EXT4-DIR-006, EXT4-DIR-014, EXT4-HTREE-019, EXT4-HTREE-020, EXT4-EXTENTS-004, EXT4-EXTENTS-005
- [43] linux v3.5 past-form: v2.6.28..v3.4: EXT4-JOURNAL-017, EXT4-JOURNAL-058
- [44] linux v3.6 ledger: v2.6.28..v3.5: EXT4-EXTENTS-027, EXT4-EXTENTS-030
- [45] linux v3.7-rc1 ledger: v2.6.28..v3.6: EXT4-EXTENTS-027, EXT4-EXTENTS-030
- [46] linux v3.7 past-form: v2.6.28..v3.6: EXT4-EXTENTS-027, EXT4-EXTENTS-030
- [47] linux v3.8 ledger: v2.6.28..v3.7: EXT4-INLINE-005
- [48] linux v3.9 past-form: v3.2..v3.8: EXT4-XATTR-024, EXT4-XATTR-034
- [49] linux v3.11 past-form: v3.5..v3.10: EXT4-JOURNAL-033, EXT4-JOURNAL-059
- [50] linux v3.17 past-form: v3.5..v3.16: EXT4-JOURNAL-035, EXT4-JOURNAL-052
- [51] linux v3.17 past-form: v3.11..v3.16: EXT4-JOURNAL-034, EXT4-JOURNAL-033
- [52] linux v4.0-rc1 ledger: v2.6.28..v3.19: EXT4-IFLAGS-008, EXT4-IFLAGS-014
- [53] linux v4.3 past-form: v2.6.28..v4.2: EXT4-INODE-003, EXT4-INODE-039, EXT4-LINKS-005, EXT4-LINKS-009, EXT4-LINKS-006, EXT4-LINKS-010
- [54] linux v4.4-rc1 ledger: v2.6.28..v4.3: EXT4-INODE-002, EXT4-INODE-003
- [55] linux v4.4-rc5 ledger: v2.6.32..v4.3: EXT4-TIME-015
- [56] linux v4.4 past-form: v2.6.28..v4.3: EXT4-INODE-002, EXT4-INODE-003
- [57] linux v4.4 past-form: v2.6.32..v4.3: EXT4-TIME-013, EXT4-TIME-015
- [58] linux v4.11-rc1 ledger: v2.6.28..v4.10: EXT4-STATE-014, EXT4-STATE-015
- [59] linux v4.13-rc1 ledger: v2.6.28..v4.12: EXT4-HTREE-005, EXT4-HTREE-023, EXT4-HTREE-024, EXT4-HTREE-030
- [60] linux v4.13 ledger: v2.6.28..v4.12: EXT4-SYMLINK-010, EXT4-XATTR-024
- [61] linux v4.13 past-form: v2.6.28..v4.12: EXT4-ORPHAN-005, EXT4-ORPHAN-022
- [62] linux v4.17-rc1 ledger: v2.6.28..v4.16: EXT4-STATE-014, EXT4-STATE-015
- [63] linux v4.19-rc1 ledger: v2.6.28..v4.18: EXT4-SUPER-045, EXT4-TIME-020
- [64] linux v4.19-rc1 ledger: v2.6.36..v4.18: EXT4-STATE-007, EXT4-STATE-025
- [65] linux v4.19 ledger: v2.6.28..v4.18: EXT4-SUPER-045
- [66] linux v4.20-rc1 ledger: v2.6.28..v4.19: EXT4-CRYPT-041, EXT4-CRYPT-016
- [67] linux v5.4-rc1 ledger: v2.6.28..v5.3: EXT4-VERITY-001, EXT4-VERITY-002
- [68] linux v5.4-rc1 ledger: v2.6.32..v5.3: EXT4-TIME-015
- [69] linux v5.4 past-form: v4.1..v5.3: EXT4-CRYPT-004, EXT4-CRYPT-005
- [70] linux v5.4 past-form: v4.13..v5.3: EXT4-EAINODE-013, EXT4-EAINODE-021
- [71] linux v5.6-rc1 ledger: v2.6.36..v5.5: EXT4-STATE-007, EXT4-STATE-025
- [72] linux v5.6 past-form: v2.6.36..v5.5: EXT4-STATE-007, EXT4-STATE-025
- [73] linux v5.7-rc1 ledger: v2.6.28..v5.6: EXT4-IFLAGS-016
- [74] linux v5.7 ledger: v2.6.34..v5.6: EXT4-IFLAGS-016
- [75] linux v5.10-rc1 ledger: v2.6.28..v5.9: EXT4-FASTCOMMIT-004, EXT4-JOURNAL-041, EXT4-JOURNAL-050
- [76] linux v5.10-rc2 ledger: v2.6.28..v5.9: EXT4-FASTCOMMIT-001, EXT4-FASTCOMMIT-002
- [77] linux v5.10 ledger: v2.6.28..v5.9: EXT4-FASTCOMMIT-003, EXT4-FASTCOMMIT-004
- [78] linux v5.11-rc1 ledger: v2.6.28..v5.10: EXT4-FASTCOMMIT-001, EXT4-FASTCOMMIT-002
- [79] linux v5.12 ledger: v2.6.28..v5.11: EXT4-DIR-007, EXT4-DIR-008, EXT4-DIR-023, EXT4-DIR-024
- [80] linux v5.13-rc1 ledger: v2.6.28..v5.12: EXT4-DIR-007, EXT4-DIR-008, EXT4-DIR-023, EXT4-DIR-024
- [81] linux v5.13 past-form: v2.6.28..v5.12: EXT4-DIR-007, EXT4-DIR-023, EXT4-DIR-008, EXT4-DIR-024
- [82] linux v5.13 past-form: v5.8..v5.12: EXT4-INLINE-036, EXT4-INLINE-039
- [83] linux v5.16 ledger: v2.6.28..v5.15: EXT4-FASTCOMMIT-026
- [84] linux v5.16 past-form: v5.10..v5.15: EXT4-FASTCOMMIT-026, EXT4-FASTCOMMIT-030
- [85] linux v5.19 past-form: v4.1..v5.18: EXT4-CRYPT-001, EXT4-CRYPT-042
- [86] linux v6.1-rc1 ledger: v2.6.28..v6.0: EXT4-INODE-028, EXT4-INODE-029
- [87] linux v6.1 ledger: v2.6.28..v6.0: EXT4-XATTR-010
- [88] linux v6.1 ledger: v5.10..v6.0: EXT4-FASTCOMMIT-009, EXT4-FASTCOMMIT-027
- [89] linux v6.1 past-form: v2.6.28..v6.0: EXT4-INODE-028, EXT4-INODE-038, EXT4-SUPER-073, EXT4-SUPER-079
- [90] linux v6.2-rc5 ledger: v2.6.28..v6.1: EXT4-XATTR-010
- [91] linux v6.2 ledger: v5.10..v6.1: EXT4-FASTCOMMIT-009, EXT4-FASTCOMMIT-027
- [92] linux v6.2 past-form: v2.6.28..v6.1: EXT4-XATTR-008, EXT4-XATTR-010
- [93] linux v6.2 past-form: v5.10..v6.1: EXT4-FASTCOMMIT-009, EXT4-FASTCOMMIT-027
- [94] linux v6.3-rc1 ledger: v2.6.28..v6.2: EXT4-VERITY-010
- [95] linux v6.7-rc1 ledger: v2.6.28..v6.6: EXT4-CRYPT-006, EXT4-CRYPT-036
- [96] linux v6.8-rc1 ledger: v2.6.28..v6.7: EXT4-STATE-014, EXT4-STATE-015
- [97] linux v6.13 past-form: v6.12..v6.12: EXT4-CASEFOLD-023, EXT4-CASEFOLD-031
- [98] linux v6.15-rc1 ledger: v2.6.28..v6.14: EXT4-STATE-014, EXT4-STATE-015
- [99] linux v6.17-rc3 ledger: v2.6.28..v6.16: EXT4-SYMLINK-010, EXT4-XATTR-024
- [100] linux v6.19-rc1 ledger: v2.6.28..v6.18: EXT4-DIR-015
- [101] linux v6.19 past-form: v2.6.28..v6.18: EXT4-STATE-009, EXT4-STATE-027
- [102] linux v7.0-rc1 ledger: v2.6.28..v6.19: EXT4-EXTENTS-031, EXT4-EXTENTS-032
- [103] linux v7.0 past-form: v3.8..v6.19: EXT4-INLINE-012, EXT4-INLINE-038
- [104] linux v7.1 ledger: v2.6.28..v7.0: EXT4-XATTR-025, EXT4-XATTR-030

Unparsed rows: 0 (change-points.unparsed.jsonl)

