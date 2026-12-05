# survey-decide 40-59 (unit DECIDE-40)

Inputs read: `work/version/change-points.jsonl` (indexes 40..59 are lines 41..60; the zero-based index is the one `checkpoints.json` and the `[n]` list of `change-points.log.md` use), `checkpoints.json`, `cases.jsonl` (read only), checkpoint logs `v2.6.28`, `v3.8`, `v3.16`, `v3.16-delta`, the pinned sources and the git history of the cache (`linux/v7.3` has all tags; `e2fsprogs/v1.47.4`). Scratch: `scratchpad/DECIDE-40/` (`gen.py` writes both outputs; `cases.patched.jsonl` is the self-check copy).

Outputs: `decide-40-59.jsonl` (20 records, one per index), `decide-40-59.patch.jsonl` (3 new cases), this log. Self-check: every index 40..59 has exactly one record; the patch was applied to a scratch copy (new ids EXT4-JOURNAL-060, EXT4-INODE-040, EXT4-TIME-032, reverse `interacts_with` links added, every `requires` and `interacts_with` target exists); `lint-catalog.py` reports 0 problems before and after.

Extra keys used in the records beyond the skill's format: `notes` (the reasoning), `new_cases` (NEW-DECIDE ids of the mixed or migrated cases that follow from the change point), `parts` (index 50 only: its three cases have different outcomes; the top-level values are the most demanding).

## Outcomes

| index | change | recorded_as | driver_needed | migration |
|---|---|---|---|---|
| 40, 41, 43 | zero-fill threshold 7 blocks to extent_max_zeroout_kb | older-driver | v3.6 | none |
| 42 | ext4_orphan_add journal test (no-journal) | none | - | - |
| 44 | inline data capacity in the documentation | none | - | - |
| 45 | xattr block charge on bigalloc (EXT4-XATTR-034) | older-driver | v3.8 | none |
| 46 | journal csum v2 tag checksum form before v3.11 (EXT4-JOURNAL-059) | older-driver-both | v3.8 | on-mount (NEW-DECIDE-40-001) |
| 47 | csum v2 10-byte tags (EXT4-JOURNAL-052) | older-driver | v3.16 | on-mount (NEW-DECIDE-40-001) |
| 48 | csum v2 against v3 (EXT4-JOURNAL-033) | older-driver | v3.16 | on-mount (NEW-DECIDE-40-001) |
| 49 | i_flags 0x800 ECOMPR to ENCRYPT | none | - | - |
| 50 | ext3-driver forms: i_extra_isize 4, link limit 32000 | older-driver (INODE-039 part: latest-with-option) | v3.16 (INODE-039: latest) | on-first-write (NEW-DECIDE-40-002) |
| 51, 53 | i_extra_isize 28 against 32 | latest-with-option | latest | on-first-write (NEW-DECIDE-40-002) |
| 52, 54 | pre-1970 times with epoch bits 3 | older-driver | v3.16 | explicit: e2fsck (NEW-DECIDE-40-003) |
| 55 | EXT4_IOC_SHUTDOWN added | none | - | - |
| 56 | large_dir | none | - | - |
| 57 | fast-symlink test | none | - | - |
| 58 | orphan fast symlink i_data | older-driver | v3.16 | on-mount (orphan cleanup, no new case) |
| 59 | -ESHUTDOWN passed to jbd2 | none | - | - |

Counts by recorded outcome: none 7 (42, 44, 49, 55, 56, 57, 59), latest-with-option 2 (51, 53), older-driver 10 (40, 41, 43, 45, 47, 48, 50, 52, 54, 58), older-driver-both 1 (46). Driver releases needed: v3.6, v3.8, v3.16 (and the latest driver with `-o debug_want_extra_isize=28` or `=4`).

## Decisions worth a second look

- Option found for the i_extra_isize forms (51, 53, and the INODE-039 part of 50): v7.3 has the mount option `debug_want_extra_isize=<n>` (n even, at least 4, at most inode size minus 128; `super.c` Opt_debug_want_extra_isize, applied after `ext4_inode_info_init`; `ialloc.c:1308` stores it in new inodes; commit 670e9875eb14, first contained in v4.11-rc1, written to create such filesystems). It is a debug option, not a documented one, and it affects inodes created by the mounted driver only. EXT4-INODE-002/003/039 have no `written_by.option` for it yet.
- Zero-fill threshold (40, 41, 43): the only knob is the sysfs file `extent_max_zeroout_kb`, not a mount option. It reproduces the 7-block partial rule but v7.3 has no whole-extent rule at twice the threshold (v3.6 line 3184), so the exact past rule is recorded as not writable. Kernels v3.7 to v3.9-rc3 never zero-filled because of 4f42f80a8f08 (value used as bytes); that is the split form of the current case, so no third case. The row for index 40 says the older form ended at v3.5, but v3.6 final has the same code; the newest writer is v3.6 (the checkpoint v2.6.28 also writes the 7-block rule but predates the i_size condition of 21ca087a3891). I chose v3.6 over the checkpoint for that reason. The v3.8 checkpoint log says v3.8 zero-fills at the 32 KiB default; because of the bug above that is not so before v3.9-rc4 (not corrected here, not a case).
- Journal checksum v2 (46, 47, 48): no option writes it in v7.3 or e2fsprogs v1.47.4 (only `debugfs journal_open -c -v 2`, which this decision does not count). v7.3 replays CSUM_V2 journals written by v3.11 to v3.16 (the lower 16 bits form); it cannot replay the v3.5 to v3.10 form of EXT4-JOURNAL-059, because both the kernel and e2fsck v1.47.4 compare the tag with `cpu_to_be16(csum32)` and a mismatch returns -EFSBADCRC. Hence index 46 is `older-driver-both` and the others `older-driver`. Mounting read-write with v7.3 converts a recovered or clean CSUM_V2 journal to CSUM_V3 (`set_journal_csum_feature_set` clears V3 and V2 and sets V3): new case NEW-DECIDE-40-001 (since v3.18, where feb8c6d3dd0f is first contained). v3.17 set V3 without clearing V2, which leaves both flags set; v7.3 and e2fsck refuse that. This state is not written as a case here (it belongs to the invariants step); it is named in the notes of 47.
- The change points 46, 47 and 48 each name different case pairs but one conversion; they share NEW-DECIDE-40-001. Likewise 50, 51, 53 share NEW-DECIDE-40-002 and 52, 54 share NEW-DECIDE-40-003.
- NEW-DECIDE-40-002 (i_extra_isize raised on first write): `__ext4_mark_inode_dirty` calls `ext4_try_to_expand_extra_isize` when `i_extra_isize < s_want_extra_isize`; with `since` v4.4 (struct `ext4_inode` gains `i_projid` there, so the default is 32). The expansion code existed earlier; the value 32 is what makes it apply to the 28-byte form. It also raises the ext3-era value 4.
- NEW-DECIDE-40-003 (e2fsck rewrites the epoch-3 encoding): `e2fsck/pass1.c` `check_inode_extra_space` when the current date is before 2242; e2fsprogs v1.43 (082ed5dc, v1.43-WIP-2016-03-15~14). v7.3 reads the old bytes as 2378 without error, so for index 52/54 it is not an oracle for the value; the v4.4 decoder maps them to pre-1970.
- XATTR-034 (45): e2fsck v1.47.4 reports the one-block charge as a generic i_blocks mismatch (PR_1_BAD_I_BLOCKS); I did not treat a generic recount as a migration, in contrast to index 52, where e2fsck has code and a problem code for the old encoding.
- Index 58 (orphan fast symlink): the mount of v7.3 deletes the orphan (orphan cleanup, which applies to every orphan case). The state after the mount is the absence of the inode, so I wrote no migrated case; `migration` is `on-mount`.
- Index 42 (ORPHAN-001 ledger row): v3.6 already wrote no orphan list on a no-journal mount (`ext4_handle_valid` false for the no-journal handles), so v3.7 changed the test only. The row's stated older form ("records an orphan on a no-journal fs") is not what the v3.6 code does; the row text could be corrected by the orchestrator.
- Index 44 (INLINE-005): the row is a documentation discrepancy; v3.7 has no inline.c and v3.8 already uses the key "data".
- Index 49: the ECOMPR bit is already covered by NEW-Vv2.6.28-003; no driver wrote 0x800 as ECOMPR.
- Index 55 and 59: EXT4_IOC_SHUTDOWN is new at v4.11-rc1 (no older form); the v4.17-rc1 change stores s_errno 0 in both forms.

## Unresolved

- Observation on EXT4-LINKS-010 (not changed): `fs/ext3/ext3.h:902` defines `EXT3_DIR_LINK_MAX(dir)` as `!is_dx(dir) && i_nlink >= EXT3_LINK_MAX`, while `ext3_mkdir` (namei.c:1808) tests `dir->i_nlink >= EXT3_LINK_MAX` directly; the case text says a directory holds at most 31998 subdirectories. I did not check which test applies to an indexed directory.
- The e2fsprogs side of the zero-fill, link-limit and i_extra_isize forms was not examined (the e2fsprogs rows are other change points).
- Stable kernels of the 3.5 to 3.10 series that took eee06c567844 (index 46) are not traced; `driver_needed` v3.8 is the checkpoint, written before the fix.
- Whether the sysfs knob counts as an "option" in the sense of step 2 is a judgement: I recorded `no` for the exact past rule and described the partial emulation in the notes.
