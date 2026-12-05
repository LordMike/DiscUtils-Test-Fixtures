# Settle log, group JOURNAL (areas: journal), corpus-discover step 6

Inputs: work/check/journal.jsonl (413 citations, 11 found false), packets/journal.jsonl (74 cases), work/check/journal.log.md, dispatch-queue.md and wave2-notes.md lines naming these IDs.
Sources read in this unit: linux v7.3 and history (fs/jbd2/recovery.c, journal.c, commit.c, fs/ext4/super.c, fast_commit.c, `git show`/`git log -S`/`git describe --contains` on e029c5f27987, 9bd23c31f392, a1e5e465b31d, 8016e29f4362, da0c5d269526, 0f0672ffb61a, 64b4a25c3de8, fc750a3b44bd, df4763bea5b0, f32aaf2d2b99, eb40a09c679d, b517bea1c74e, v5.10 and v3.16 trees), e2fsprogs v1.47.4 (e2fsck/journal.c, debugfs/do_journal.c; 7a8f4973, tags). Patch: work/settle/JOURNAL.patch.jsonl.
Self-check: patch applied to a scratch copy of cases.jsonl, lint-catalog.py over the whole copy: 0 problems (so 0 for these IDs).

## Summary
- 70 ops: {'set': 46, 'append': 23, 'new': 1}; cases changed: 28 of 74 plus 1 new past-form case (NEW-SETTLE-JOURNAL-001).
- found-false citations: 11 flagged by the check; all 11 handled (dropped or replaced): FASTCOMMIT-003 #5, -004 #2, -011 #1, -019 #1, -018 #0, -024 #2, -025 #2 and #3, JOURNAL-008 #3, -011 #3, -040 #5.
- Citation-text mismatches from the check log: JOURNAL-032 #2 ref fixed, JOURNAL-033 #8 dropped, JOURNAL-029 #7 replaced, JOURNAL-027 #0 notes wording fixed, JOURNAL-050 #5 dropped.
- No item in the queue for these IDs is marked 'for the user'.

## Per case
- EXT4-FASTCOMMIT-001: agree.
- EXT4-FASTCOMMIT-002: fixed. since v5.11 -> v5.10. s_num_fc_blks and the 0 -> 256 default are in e029c5f27987 (v5.10-rc2) and in v5.10 journal_load_superblock (JBD2_MIN_FC_BLOCKS); 9bd23c31f392 (v5.11) only adds a helper and renames the constant. Added both citations. Notes: v5.10 leaves j_last unchanged when s_maxlen - 256 < 1024, v7.3 refuses the journal. No past-form case: the pre-field form (fixed 256, no field) exists only in v5.10-rc1, which is not a release.
- EXT4-FASTCOMMIT-003: fixed. #5 found false (1da177e4c3f4 predates fast commit): dropped; other citations carry the claim. Wrap-point version difference (kernel before 2dfba3bb40ad, e2fsck v1.47.4) already in the notes; see version-dependent.
- EXT4-FASTCOMMIT-004: fixed. #2 found false: dropped; added ff780b91efe9 (v5.10-rc1~59^2~6), the commit that adds the clear-on-empty in jbd2_mark_journal_empty.
- EXT4-FASTCOMMIT-005: agree.
- EXT4-FASTCOMMIT-006: agree.
- EXT4-FASTCOMMIT-007: agree.
- EXT4-FASTCOMMIT-008: fixed. journal.rst does not state the atomicity rule (only TAIL contents). Notes reworded to name the fast_commit.c header comment as the source.
- EXT4-FASTCOMMIT-009: fixed. since v5.10 -> v6.2. The form with room for a PAD in every block is written from v6.2 (48a6a66db82b, already cited); the v5.10..v6.1 filling is the past form FASTCOMMIT-027 that this case supersedes. Notes say the PAD tag itself dates from v5.10.
- EXT4-FASTCOMMIT-010: agree.
- EXT4-FASTCOMMIT-011: fixed. #1 found false: dropped; added 8016e29f4362 (v5.10-rc1~59^2~3), which adds ext4_fc_replay_create with ext4_init_new_dir (verified in the diff).
- EXT4-FASTCOMMIT-012: agree.
- EXT4-FASTCOMMIT-013: agree.
- EXT4-FASTCOMMIT-014: agree.
- EXT4-FASTCOMMIT-015: agree.
- EXT4-FASTCOMMIT-016: agree.
- EXT4-FASTCOMMIT-017: agree.
- EXT4-FASTCOMMIT-018: fixed. #0 found false (journal.rst has no INODE row): dropped; doc/code gap written into notes, code is followed. Stale 'new inline-data case' replaced by FASTCOMMIT-026. requires '-I >=256' removed: ext4_fc_value_len_isvalid accepts 128..s_inode_size and the case lists 128 as a variant. Added 64b4a25c3de8 (v6.2), which adds the length validation.
- EXT4-FASTCOMMIT-019: fixed. #1 found false: dropped. Stale 'case that splits from this one' replaced by FASTCOMMIT-028. The 1..255 check (ext4_fc_value_len_isvalid) was added by 64b4a25c3de8 (v6.2); writer citation aa75f4d3daae added. The form (name bytes, tag length) is v5.10, so since stays.
- EXT4-FASTCOMMIT-020: fixed. #3 (5b849b5f96b4) only adds the hook and a stub; the TAIL tid/crc check is in 8016e29f4362 (added). e2fsck check is in e2fsck/journal.c ext4_fc_replay_scan (added). journal.rst states no stop rule; the claim rests on code.
- EXT4-FASTCOMMIT-021: fixed. Citations true. Added e2fsck/journal.c ext4_fc_replay_scan: HEAD tid mismatch returns -EINVAL there, kernel returns STOP; logdump uses less-than. In notes and under version-dependent.
- EXT4-FASTCOMMIT-023: agree.
- EXT4-FASTCOMMIT-024: fixed. #2 found false: aa75f4d3daae has no j_fs_dev flush; replaced by da0c5d269526 (v5.10-rc4~43^2~5, verified in the diff). since stays v5.10 (area written from the commit path).
- EXT4-FASTCOMMIT-025: fixed. #2 (6ba495e9259c, mballoc) and #3 (aa75f4d3daae, no option) found false: dropped; added 0f0672ffb61a (v5.10-rc1~59^2~2), which adds Opt_fc_debug_force (verified).
- EXT4-FASTCOMMIT-026: agree.
- EXT4-FASTCOMMIT-027: agree.
- EXT4-FASTCOMMIT-028: fixed. Only citation named no version: added aa75f4d3daae (writer, v5.10) and 64b4a25c3de8 (replay bound, v6.2); notes say replay rejects longer names since v6.2.
- EXT4-JOURNAL-001: agree.
- EXT4-JOURNAL-002: agree.
- EXT4-JOURNAL-003: agree.
- EXT4-JOURNAL-004: agree.
- EXT4-JOURNAL-005: agree.
- EXT4-JOURNAL-006: agree.
- EXT4-JOURNAL-008: fixed. #3 found false (2.6.12 has no .journal): dropped; the e2fsprogs citations show the form (tune2fs live since 1.20, relocation since 1.26). since '<= v2.6.28' holds as a bound. Notes: NODUMP/IMMUTABLE flags set on /.journal.
- EXT4-JOURNAL-009: agree.
- EXT4-JOURNAL-010: agree.
- EXT4-JOURNAL-011: fixed. #3 found false (a9c473178054 adds the superblock csum only): dropped. since v3.5 -> e2fsprogs v1.43: the kernel verifies the journal-device csum since df4763bea5b0 (v3.18-rc2~25^2~25), mke2fs writes it since 7a8f4973 (first in release 1.43; message 'allow creation of journal device with superblock checksum'). written_by.from set accordingly.
- EXT4-JOURNAL-012: agree.
- EXT4-JOURNAL-013: agree.
- EXT4-JOURNAL-014: agree.
- EXT4-JOURNAL-015: agree.
- EXT4-JOURNAL-016: fixed. Citations true. interacts_with gains the new past form NEW-SETTLE-JOURNAL-001 (another way to get a 32-bit journal).
- EXT4-JOURNAL-017: fixed. Citations true; src10 wording said 'i.e. on a 64bit filesystem' for the v2.6.28 condition (block count > 2^32-1): fixed. New past form NEW-SETTLE-JOURNAL-001 (kernel through v3.4); supersedes set, notes updated, f32aaf2d2b99 (v3.5-rc1~16^2~28) cited.
- EXT4-JOURNAL-018: agree.
- EXT4-JOURNAL-021: agree.
- EXT4-JOURNAL-022: agree.
- EXT4-JOURNAL-023: agree.
- EXT4-JOURNAL-024: fixed. Settle item from dispatch queue: kernel writes 16 bytes from journal->j_uuid after the first tag; nothing in fs/jbd2 or fs/ext4 assigns j_uuid (journal_t is kzalloc'd), so they are zero; debugfs writes the journal superblock s_uuid. Notes rewritten; version-dependent (kernel vs e2fsprogs).
- EXT4-JOURNAL-025: agree.
- EXT4-JOURNAL-026: agree.
- EXT4-JOURNAL-027: fixed. Notes said e2fsck 1.47.4 rechecks features after replay; the release note names fuse2fs. Fixed.
- EXT4-JOURNAL-028: agree.
- EXT4-JOURNAL-029: fixed. #7 (f7f4bccb7298) shows only 4-byte revoke records: dropped, replaced by b517bea1c74e (v2.6.19-rc2~117, adds record_len 8 / be64, verified in the diff). src10 wording fixed as in JOURNAL-017. since 'e2fsprogs v1.42' stays (a 64bit filesystem is first created by e2fsprogs v1.42).
- EXT4-JOURNAL-030: agree.
- EXT4-JOURNAL-031: agree.
- EXT4-JOURNAL-032: fixed. #2 text mismatch: the h_chksum_type code is in journal_submit_commit_record (commit.c), not the commit function body. Citation ref fixed. Claims and since agree.
- EXT4-JOURNAL-033: fixed. #8 (56316a0d28f2, predicate cleanup) does not show the claim: dropped; 8f888ef846d4 (v3.5-rc1~16^2~27) stays as the version citation. Settle item from dispatch queue: requires lacked metadata_csum; v3.16 set_journal_csum_feature_set selects V2 only with metadata_csum, and debugfs update_journal_csum likewise. Added requires metadata_csum; notes say so.
- EXT4-JOURNAL-034: agree.
- EXT4-JOURNAL-035: agree.
- EXT4-JOURNAL-036: agree.
- EXT4-JOURNAL-037: fixed. Citations true. Notes: kernel recovery before 2dfba3bb40ad wrapped at j_fc_last, v7.3 and the writer at j_last, e2fsck v1.47.4 at j_fc_last.
- EXT4-JOURNAL-038: agree.
- EXT4-JOURNAL-039: agree.
- EXT4-JOURNAL-040: fixed. #5 found false (1da177e4c3f4 has no commit checksums): replaced by 818d276ceb83 (v2.6.25-rc1~1166^2~17). logical_effect rewritten from v7.3 do_one_pass and jbd2_journal_load: sync commit gives -EFSCORRUPTED via j_failed_commit after earlier transactions are replayed, -EFSBADCRC only after an earlier descriptor or revoke csum failure with a commit time not lower; commit-time rule cited (fc750a3b44bd, v5.10).
- EXT4-JOURNAL-041: fixed. Citations true. logical_effect said 'commit time must also be monotonic' as a general rule; it applies after a checksum failure and only since fc750a3b44bd (v5.10-rc1~59^2~11). Reworded; citation added; notes give the earlier behaviour.
- EXT4-JOURNAL-042: agree.
- EXT4-JOURNAL-043: agree.
- EXT4-JOURNAL-044: agree.
- EXT4-JOURNAL-046: agree.
- EXT4-JOURNAL-049: agree.
- EXT4-JOURNAL-050: fixed. #5 found false (the v1.42 note is the journal backup zeroing): dropped; lazy_journal_init is cited by RelNotes v1.42.txt and 6c54689fadc3.
- EXT4-JOURNAL-052: fixed. Citations true. requires empty although V2 exists only on a metadata_csum filesystem (v3.16 set_journal_csum_feature_set, debugfs update_journal_csum) and 32-bit tags mean no 64bit: requires metadata_csum, ^64bit; excludes 64bit (mirror of JOURNAL-035).
- EXT4-JOURNAL-053: fixed. Citations true. requires added (metadata_csum, 64bit). superseded_by was null although the notes and the merge record the link to JOURNAL-034: set.
- EXT4-JOURNAL-054: agree.
- NEW-SETTLE-JOURNAL-001: new past form. Kernel through v3.4 set the journal INCOMPAT_64BIT bit only when ext4_blocks_count > 0xffffffff (eb40a09c679d, v2.6.23; v2.6.28 super.c:2289); f32aaf2d2b99 (v3.5-rc1) switched it to the 64bit feature. A 64bit filesystem under 2^32 blocks therefore had a 32-bit journal (8-byte tags, 4-byte revoke records). since 'e2fsprogs v1.42' (first release that creates a 64bit filesystem), written_by v2.6.23..v3.4, superseded_by EXT4-JOURNAL-017.

## Not settled by a patch (no change needed, recorded)
- FASTCOMMIT-001/-005/-006/-007/-010/-012..-017/-023/-026/-027 and JOURNAL-001..-006, -009, -010, -012..-015, -018, -021..-023, -025, -026, -028, -030, -031, -034..-036, -038, -039, -042..-044, -046, -049, -054: all check lines found true and their statements agree with the case wording.
- JOURNAL-002 #2 (journal.rst) says only that the journal is a hidden normal file; it supports that wording, not the mapping claim, which rests on write_journal_inode and ext4_journal_bmap. Left.

## Version-dependent (kernel versus e2fsprogs, or between releases)
- Journal 64BIT bit: kernel through v3.4 only above 2^32-1 blocks, since v3.5 with the 64bit feature (JOURNAL-017, -029, -016, NEW-SETTLE-JOURNAL-001). e2fsprogs mkjournal sets no feature bits at all.
- Wrap point of recovery: kernel before 2dfba3bb40ad (v6.6-rc1) and e2fsck v1.47.4 wrap at j_fc_last for a journal with fast commit blocks; kernel v7.3 and the writer wrap at j_last (FASTCOMMIT-003, JOURNAL-037). Reader-side only.
- HEAD tid mismatch in the fast commit area: kernel STOP, e2fsck -EINVAL, logdump compares with less-than (FASTCOMMIT-021, -006).
- Fast commit record length validation in replay: none before 64b4a25c3de8 (v6.2) (FASTCOMMIT-018, -019, -028).
- s_num_fc_blks 0 means 256: v5.10 (JBD2_MIN_FC_BLOCKS), later JBD2_DEFAULT_FAST_COMMIT_BLOCKS; a too-small journal is ignored silently in v5.10 and refused in v7.3 (FASTCOMMIT-002).
- Padding of fast commit blocks: v5.10..v6.1 one byte short (FASTCOMMIT-027), v6.2 on FASTCOMMIT-009.
- Commit-time stale rule after a checksum failure in the scan pass: since fc750a3b44bd (v5.10); before it the checksum failure alone decided (JOURNAL-040, -041).
- Descriptor tag UUID bytes: kernel writes zeros (j_uuid never assigned), debugfs writes the journal superblock s_uuid (JOURNAL-024). Readers skip the 16 bytes either way.
- CSUM_V2 versus V3: kernel writes V2 for v3.5..v3.16 only, since db9ee220361d (v3.17-rc3) turns a V2 request into V3; debugfs `journal_open -v 2` still writes V2 (JOURNAL-033, -052, -053). journal.rst tag-size list (8/12/24/28) omits the 2 extra bytes of CSUM_V2 (c390087591dc, v3.5): doc/code conflict, notes of JOURNAL-033 name both; the code is followed.
- External journal device superblock checksum: kernel verifies since v3.18, mke2fs writes since 1.43 (JOURNAL-011).
- Sync commit-block checksum failure: v7.3 gives -EFSCORRUPTED through j_failed_commit; e2fsck v1.47.4 prints 'Journal transaction N was corrupt, replay was aborted' and continues with its passes (JOURNAL-040).
- findsuper.c superblock copies in the journal: journalled superblock blocks (JOURNAL-027), no separate case.
- External journal length cap 2^32-1 (e2fsprogs only; kernel s_maxlen is be32): no case, as decided by the earlier JOURNAL fix worker.

## For the user
None of the items for these IDs is marked for the user. Two judgement calls made here that the user may want to look at:
- FASTCOMMIT-009 since moved from v5.10 to v6.2 (the current form is the v6.2 filling; the PAD tag from v5.10 stays in the past-form case FASTCOMMIT-027), following the JOURNAL-033/034 pattern.
- JOURNAL-011 since moved from v3.5 to e2fsprogs v1.43 (earliest release that writes a journal device with the checksum); the kernel only verifies it, since v3.18.
Also: FASTCOMMIT-018 requires lost its '-I >=256' entry (variants list 128 and 256).
