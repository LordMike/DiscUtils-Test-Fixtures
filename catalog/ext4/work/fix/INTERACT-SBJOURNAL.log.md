# INTERACT-SBJOURNAL log

Resource: superblock fields shared by several features, and the journal.
Sources read: linux v7.3 fs/ext4/super.c (set_journal_csum_feature_set, ext4_load_and_init_journal, ext4_load_journal, ext4_get_journal_blkdev, ext4_encoding_init, ext4_calculate_overhead, ext4_setup_super, hash-flag setup), fs/ext4/hash.c, fs/ext4/namei.c (dx_probe, make_indexed_dir), fs/ext4/ioctl.c (setuuid), fs/ext4/crypto.c (pwsalt), fs/ext4/orphan.c, fs/ext4/ext4_jbd2.c, fs/ext4/fast_commit.c, fs/jbd2/journal.c, include/linux/jbd2.h; e2fsprogs v1.47.4 lib/ext2fs/mkjournal.c, misc/tune2fs.c, misc/mke2fs.c, e2fsck/journal.c, e2fsck/super.c, e2fsck/unix.c, debugfs/do_journal.c. Git history (git log -S, git describe --contains) in both caches. Libclang not used. Scratch: scratchpad/INTERACT-SBJOURNAL/ (gen.py builds the patch; patched.jsonl is the scratch copy used for the lint, 0 problems).

Output: INTERACT-SBJOURNAL.patch.jsonl (4 new records, 15 interacts_with appends, 2 variants sets), INTERACT-SBJOURNAL.invariant-leads.jsonl (1 lead). New IDs follow the brief (`NEW-INTERACT-SBJOURNAL-NNN`); the NEWREF pattern in tools/corpus/ext4/apply_patches.py (`NEW-[A-Z0-9]+-\d{3}`) does not match that spelling, so the merge script needs the pattern widened (or the IDs renamed) before it can map them.

## Pair table

| # | Pair or set | Site | Result |
|---|---|---|---|
| 1 | s_flags hash signedness x dir_index htree | fs/ext4/super.c (s_hash_unsigned from s_flags), namei.c dx_probe | existing EXT4-SUPER-019/020/021/022 |
| 2 | s_flags signedness x casefold | hash.c ext4fs_dirhash folds, then __ext4fs_dirhash applies signedness to the folded bytes | existing EXT4-CASEFOLD-006 (has the variants); link fix and variants for EXT4-CASEFOLD-007 (non-ASCII names) |
| 3 | s_flags signedness x encrypt (no casefold) | dx_probe adds s_hash_unsigned to hash_version <= TEA regardless of encryption; the hashed name is the ciphertext | link fix and variants for EXT4-CRYPT-021 |
| 4 | s_flags signedness x encrypt + casefold | hash_version SIPHASH (6) is above DX_HASH_TEA, so s_hash_unsigned is never added; hash from fscrypt_fname_siphash | no signedness effect; existing EXT4-CASEFOLD-016, INV-HTREE-006 |
| 5 | s_def_hash_version x SIPHASH | super.c rejects SIPHASH as default | existing INV-SUPER-035 |
| 6 | s_encoding / s_encoding_flags x casefold | ext4_encoding_init reads them only when casefold is set | no second feature; existing EXT4-CASEFOLD-001/002/003, INV-HTREE-026 |
| 7 | s_encoding x encrypt | encrypted + casefolded directories | existing EXT4-CASEFOLD-015/016/017/019 |
| 8 | s_encrypt_pw_salt x journal / metadata_csum | crypto.c ext4_ioctl_get_encryption_pwsalt writes the salt in a journaled superblock update with ext4_superblock_csum_set | no on-disk effect beyond EXT4-JOURNAL-027 (superblock block in a transaction) and EXT4-CSUM-004; existing EXT4-CRYPT-002 |
| 9 | s_encrypt_algos / s_encryption_level x other features | super.c refuses a nonzero s_encryption_level with encrypt | no pair; refusal is a single-field rule |
| 10 | s_checksum_seed x journal checksum | jbd2 seed is crc32c(~0, journal sb s_uuid), not the filesystem seed; tune2fs -U leaves an internal journal sb alone | NEW-INTERACT-SBJOURNAL-001 |
| 11 | journal device UUID x journal checksum (external) | mkjournal.c, tune2fs fs_update_journal_user, super.c ext4_get_journal_blkdev | NEW-INTERACT-SBJOURNAL-002 |
| 12 | s_checksum_seed x orphan file block checksum | orphan.c ext4_init_orphan_info (of_csum_seed = orphan inode i_csum_seed, derived from s_csum_seed) | existing EXT4-ORPHAN-012 (describes the seed chain); link fix to EXT4-CSUM-018/019 |
| 13 | s_checksum_seed x MMP, EA inode hash, inode/dir/extent checksums | i_csum_seed users in extents.c, inode.c, namei.c | existing EXT4-CSUM-018/019, MMP-011, EAINODE-006 |
| 14 | quota inode numbers x special inodes 3 and 4 | super.c ext4_check_quota_inum (usr = 3, grp = 4, prj >= 11) | existing EXT4-QUOTA-001/019, PROJECT-002, INV-QUOTA-001/002; link fix EXT4-QUOTA-001 <-> EXT4-SPECIALINO-009 |
| 15 | quota inode numbers x orphan file inode number | ext4.h is_special_ino lists both sets of fields | no on-disk effect (two independent ordinary-range inodes) |
| 16 | quota files x journal | super.c ext4_quota_write goes through ext4_journal_get_write_access and ext4_handle_dirty_metadata | no on-disk effect beyond quota blocks appearing as ordinary metadata blocks in a transaction |
| 17 | quota x orphan cleanup | orphan.c ext4_orphan_cleanup enables quotas for the duration of the cleanup | runtime only, no on-disk form |
| 18 | s_overhead_clusters x internal / external journal, fast commit area, bigalloc | mke2fs.c main, super.c ext4_calculate_overhead | NEW-INTERACT-SBJOURNAL-003; existing EXT4-SUPER-054/055 |
| 19 | s_last_orphan x orphan file | orphan.c ext4_orphan_add (file first, list on -ENOSPC), ext4_orphan_cleanup (list first, then file); e2fsck release_orphan_inodes same order | existing EXT4-ORPHAN-018, STATE-010/011/012 |
| 20 | orphan list / orphan file x journal replay | __ext4_fill_super runs ext4_orphan_cleanup after journal recovery; ext4_setup_super sets needs_recovery and orphan_present together on a journaled orphan_file filesystem; ext4_orphan_add returns early without a journal | existing EXT4-STATE-010, ORPHAN-001/014/017, JOURNAL-027 |
| 21 | orphan file x journal absent | e2fsck PR_6_ORPHAN_FILE_WITHOUT_JOURNAL; mke2fs.c clears orphan_file without a journal | existing invariants (INV-ORPHAN-*) |
| 22 | orphan_present clear with entries in the file | kernel processes the file, e2fsck release_orphan_inodes skips it | invariant lead written (INTERACT-SBJOURNAL.invariant-leads.jsonl) |
| 23 | journal internal vs external x metadata_csum | ext4_get_journal_blkdev checks the ext4 superblock checksum of the journal device | existing EXT4-JOURNAL-011 |
| 24 | journal internal vs external x fast commit | FC area sits at the end of s_maxlen on either | existing EXT4-FASTCOMMIT-024 |
| 25 | journal inode and journal device both set | ext4_load_journal returns -EINVAL | existing invariant (INV-JOURNAL-*) |
| 26 | jbd2 checksum version x metadata_csum | set_journal_csum_feature_set: metadata_csum gives V3, otherwise V1; debugfs update_journal_csum the same | existing EXT4-JOURNAL-032/033/034; link fixes to EXT4-CSUM-004 / CSUM-001 |
| 27 | jbd2 64BIT x checksum version (tag size) | journal_tag_bytes, journal_revoke_records_per_block | existing EXT4-JOURNAL-016/017/033/034/035/052/053; link fixes 034 <-> 035, 034 <-> 017, 035 <-> 016 |
| 28 | journal 64BIT / CSUM_V3 / FAST_COMMIT features set at mount | ext4_load_and_init_journal sets them in the journal superblock; mke2fs writes none of them (mkjournal.c) | no new form: EXT4-JOURNAL-016/017, FASTCOMMIT-001 notes cover it |
| 29 | fast commit area x journal checksum, 64BIT, csum_seed | FC crc starts at 0 (ext4_fc_perform_commit `u32 crc = 0`), tail crc is plain crc32c, independent of jbd2 features and of metadata_csum | no on-disk effect |
| 30 | fast commit area x bigalloc | fast_commit.c has no cluster-specific code | no on-disk effect |
| 31 | journal on bigalloc | mkjournal.c and fs/jbd2 contain no cluster-specific code; bigalloc requires extents, so the journal is extent-mapped | no on-disk effect beyond generic bigalloc file allocation (EXT4-BIGALLOC-001); only the overhead term in NEW-...-003 |
| 32 | encrypted regular files x data=journal | ext4_inode_journal_mode: encrypted regular file is ordered, every non-regular inode is journaled | NEW-INTERACT-SBJOURNAL-004 |
| 33 | encrypted / casefolded directory blocks x journal replay | journal blocks are copied raw | no on-disk effect |
| 34 | journal inode x encrypt flag | ext4_get_journal_inode rejects IS_ENCRYPTED | existing invariant lead (JOURNAL.invariant-leads) |

## For other resources

- EA inode x journal: ext4_inode_journal_mode returns the journal data mode for EA inodes (commit 321238fbfb49, v5.5-rc1~120^2~11^2~18, whose message says EA inodes only do journaled modifications to their data); no new on-disk form, EAINODE worker may cite it.
- Fast commit ineligible reasons (fast_commit.c fc_ineligible_reasons: XATTR, ENCRYPTED_FILENAME, INODE_JOURNAL_DATA, VERITY, RESIZE, ...) pair FASTCOMMIT with XATTR, CRYPT, IFLAGS-012, VERITY, RESIZE; EXT4-FASTCOMMIT-023 is the existing record.
- kernel-written descriptor tags: jbd2_journal_commit_transaction copies `journal->j_uuid` after the first tag, and nothing in v7.3 fs/jbd2 or fs/ext4 assigns `j_uuid`, so the 16 bytes the kernel writes after the first tag are zero (for the JOURNAL worker to weigh against EXT4-JOURNAL-024, which does not state their content).

## Unresolved

- Whether FC INODE-tag replay verifies the checksum of the embedded raw inode (ext4_fc_replay_inode copies the tag content over the on-disk inode and calls ext4_iget before ext4_inode_csum_set): not settled from the source read here, so no case on the FC INODE tag x metadata_csum pair. Belongs to the FASTCOMMIT/CSUM workers.
- `since` of the kernel writing s_overhead_clusters (ext4_update_overhead, ioctl.c) was not looked up; NEW-INTERACT-SBJOURNAL-003 carries the e2fsprogs v1.46.0 since only.
- NEW-INTERACT-SBJOURNAL-001/002 use `since` v3.5 (first j_csum_seed commit 4fd5ea43bc11). Whether a v3.5 kernel released the v2 checksum writer end to end is not checked here; the commit is the earliest the seed rule exists.
- JOURNAL-032 requires `^metadata_csum` but JOURNAL-033/034 (and STATE-003) do not list `metadata_csum` for v2/v3, although debugfs update_journal_csum and the kernel pick v2/v3 only with metadata_csum; the requires lists are outside this unit's patch format and were not changed.
