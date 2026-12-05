# Settle log: group CRYPT (areas: crypt = EXT4-CASEFOLD-* and EXT4-CRYPT-*)

Inputs: `work/check/crypt.jsonl` (349 citation lines, 0 `found: false`), `work/check/packets/crypt.jsonl` (58 cases), dispatch-queue and
wave2-notes lines for these IDs. Sources: linux v7.3 and e2fsprogs v1.47.4 cache (full history; `git show <tag>:<path>`, `git log -S`,
`git describe --contains`). Output: `CRYPT.patch.jsonl` (59 ops: 58 `set`, 1 `new`). Self-check: patch applied to a scratch copy, then
`lint-catalog.py`: 0 problems (whole file, so 0 for these IDs).

No check line was `found: false`; the disagreements were citations that are found but show nothing about the claim, version claims with
no version-naming citation, and wording.

## Per case

agree = check lines support the record, no change.

- CASEFOLD-001 fixed: notes said `s_encoding` 1 is the only value any release accepts; v1.45.0 wrote 0 (`ascii`) and 1 as `EXT4_ENC_UTF8_11_0` (018, 030). Reworded. Duplicate citation 14 (same RelNotes section as 7) dropped.
- CASEFOLD-002 fixed: since e2fsprogs v1.45.1 -> v1.45.0. `encoding_flags[] = {strict}` and `fname_encoding_flags` are in the v1.45.0 tree (read); bit 0 is written from that release. Citations added; notes name the kernel/tool difference.
- CASEFOLD-003 fixed: `ext4_find_entry` is the wrapper, the code is `__ext4_find_entry` (ref, effect). Notes link the v6.12-rc3 / v6.13-rc3 change (new past form).
- CASEFOLD-004 agree.
- CASEFOLD-005 fixed: citation 2 (0e090f1e05a5) is an ext2 commit, citation 3 repeats b886ee3e778e through its hash.c hunk; both dropped (4, 5 and the v7.3 citations carry the claim). Notes claim "e2fsck since 1.45.4" now cited (16eca7ce, v1.45.4~14, read); other file types (symlink, device, fifo) lose the flag through `EXT4_OTHER_FLMASK`, cited.
- CASEFOLD-006 fixed: written_by.from e2fsprogs 1.45.1 had no version-naming citation; added v1.45.1 `e2fsck/rehash.c` `fill_dir_block` (casefold hash flags with `fs->encoding`).
- CASEFOLD-007 fixed: notes had a hedge-like "could hash differently"; replaced by the cited Unicode 12.1.0 statement and the v6.12-rc3..v6.13-rc2 difference.
- CASEFOLD-008 fixed: citation 8 is the 2.6.12 import (no content), and the only version-naming one was missing for since v5.2; replaced by b886ee3e778e.
- CASEFOLD-011 agree. 
- CASEFOLD-012 fixed: `ext4_find_entry` wrapper vs `__ext4_find_entry`.
- CASEFOLD-015 fixed (doc/code conflict): see version-dependent 3.
- CASEFOLD-016, -017 agree (017: doc says 271, macro arithmetic 272, already in notes).
- CASEFOLD-018 fixed: the v1.45.0 `ext4_encoding_map` claims in notes had no citation at v1.45.0; added (checked: `ascii`/0, `utf8`/`EXT4_ENC_UTF8_11_0`/1, flags 0x12).
- CASEFOLD-019 fixed (doc/code conflict): see version-dependent 3.
- CASEFOLD-020 agree (the T-before-V comment at utf8-norm.c lines 240-241 against the L, V, T emission at 278-284 was re-read).
- CASEFOLD-021, -022 agree.
- CASEFOLD-023 new past form: NEW-SETTLE-CRYPT-001; 023 `supersedes` it, notes mention it.
- CASEFOLD-024, -025 agree.
- CASEFOLD-026, -027 fixed: effect named retired CASEFOLD-009; now names 008 (non-strict) and 002 (strict refusal).
- CASEFOLD-030 fixed (settle item): logical_effect named retired CASEFOLD-014; rewritten from the v1.47.4 table and the kernel `ext4_sb_encoding_map`.
- CASEFOLD-028, -029: not in the check packet, not touched.
- CRYPT-001 fixed: since v4.1 -> e2fsprogs v1.43 (no kernel release writes the feature bit or `s_encrypt_algos`); written_by.from "1.43.0" -> "v1.43" (no v1.43.0 tag; mke2fs bbb85949 and tune2fs 654531df are both contained in v1.43, read). Notes add `crypto_mode.c` names modes 0 to 3 only. See version-dependent 1.
- CRYPT-002 agree.
- CRYPT-004 fixed: citation 5 (`fscrypt_hkdf_expand`) shows nothing the case claims, dropped; notes add the 0x800 bit reuse (`EXT4_ECOMPR_FL` before `EXT4_ENCRYPT_FL`).
- CRYPT-005 agree; see "for the user" 1.
- CRYPT-006 fixed: citation 6 (v5.4 v2-policy commit) does not show `log2_data_unit_size`; dropped, since v6.7 stands on citation 7.
- CRYPT-007 fixed: added uapi header citation for the flag values 0 to 3.
- CRYPT-008 fixed: notes name the v5.6-rc1 no-key presentation (edc440e3d27f); on-disk names do not depend on it.
- CRYPT-009 fixed: the 8094c3ceb21a citation did not show the flag; commit message names the new policy flag (read), uapi header shows 0x04 and mode 9.
- CRYPT-010, -011 fixed: uapi flag values; for -011 the `s_blocksize != PAGE_SIZE` refusal is in `supported_iv_ino_lblk_policy` (read at v7.3), citation added (the check line had omitted it, the case notes were right).
- CRYPT-012 fixed: since v5.5 -> e2fsprogs v1.46.0 (no kernel sets the bit; e2fsprogs 2d2d00c6 is v1.46.0~104, RelNotes v1.46.0). Doc/code conflict (super.rst has no 0x800 row, ext4.h defines it) written into notes.
- CRYPT-013 to -016 fixed: uapi citation for the mode numbers the names give (5 and 6; 9; 1 and 10; 7 and 8).
- CRYPT-017 fixed: citation 5 (887e2c452255) adds only the xattr index; replaced by b30ab0e03407 (v4.1-rc1, contents path).
- CRYPT-018 fixed: citations 1 (zeroout) and 2 (collapse/insert range) show nothing about holes, citation 3 adds only the xattr index; replaced by b30ab0e03407 and the read path (`ext4_mpage_readpages` zero-fills unmapped blocks from the first hole).
- CRYPT-019 fixed (settle item): `extents-test.c` citation dropped (no encryption content).
- CRYPT-020 fixed: `ext4_readdir` citation shows only the casefold hash arguments; dropped. (The 0e090f1e05a5 / 1da177e4c3f4 items named in the notes do not occur in this case.)
- CRYPT-021 fixed: citation 3 is the 2.6.12 import and carried the only version for since v4.1; replaced by v4.1 `ext4_fname_usr_to_hash` (encrypts, then `ext4fs_dirhash` over the ciphertext, read) and `dx_probe`.
- CRYPT-022 agree; notes add the v4.1 form (version-dependent 4).
- CRYPT-023 agree. CRYPT-025 agree.
- CRYPT-024 fixed: citation 5 was the 2.6.12 import; replaced by f348c252320b (v4.1-rc1, symlink encryption).
- CRYPT-026 fixed: citation 2 (887e2c452255) adds only the xattr index; replaced by v4.1 `__ext4_new_inode` (read: ENCRYPT flag only for dir, regular, symlink).
- CRYPT-027 agree.
- CRYPT-032 fixed: citation 2 (policy and salt ioctls) does not show the IV; replaced by b30ab0e03407 and v4.1 `ext4_page_crypto` (tweak = index bytes, rest zero, read).
- CRYPT-033 agree (8094c3ceb21a does introduce `fscrypt_generate_iv`: `+void fscrypt_generate_iv` in its crypto.c diff, read).
- CRYPT-034, -035, -036, -038, -039 fixed: since had no version-naming citation (only v7.3 code); added b103fb7653ff (v5.5-rc1), e3b1078bedd3 (v5.8-rc1), 5b1188847180 (v6.7-rc1), 5dae460c2292 (v5.4-rc1) x2.
- CRYPT-037 fixed: citation 2 did not show the derivation; added v4.1 `ext4_derive_key_aes` (AES-128-ECB, read).
- CRYPT-040 fixed: `requires` used `mkfs.ext4:-O`, which is not in `anchors/tool-options.tsv`; now `mke2fs:-O` (3 records in cases.jsonl use the other key; the other two are outside this group).
- CRYPT-003, -028..-031 retired earlier; no stale reference to them remains in this group's active cases.

## New past form

- NEW-SETTLE-CRYPT-001 (kernel v6.12-rc3 to v6.13-rc2): Default_Ignorable_Code_Point characters fold to themselves, so the dx hash and comparison key of such names differ from every other release. Commit 5c26d2f1d3f5 is first contained in v6.12-rc3 (checked with `merge-base --is-ancestor`: in v6.12, v6.13-rc2; not in v6.12-rc2), revert 231825b2e1ff first in v6.13-rc3. The revert message says why: filesystems already held on-disk hashes of the old behaviour. `superseded_by` EXT4-CASEFOLD-023, which `supersedes` it. The linear fallback of 9e28059d5664 (v6.15-rc1, CASEFOLD-003) exists because of this change.

## Version-dependent

1. Tool writes, kernel only recognises: `encrypt` feature and `s_encrypt_algos` (CRYPT-001: kernel accepts from v4.1-rc1, e2fsprogs writes from v1.43) and `stable_inodes` (CRYPT-012: kernel v5.5-rc1 checks it, e2fsprogs v1.46.0 writes it). `since` follows the rule "earliest release that writes the form"; both changed. Previous values: v4.1 (001), v5.5 (012).
2. `s_encoding_flags` strict bit: written by e2fsprogs from v1.45.0 (option spelled `fname_encoding_flags`), acted on by the kernel from v5.2 (CASEFOLD-002).
3. Encrypted + casefolded directories (CASEFOLD-015, -019): the e2fsprogs v1.45.7 release note says kernel v5.5; kernel v5.12 still refuses to mount the combination and 471fbbea7ff7 lifts it in v5.13-rc1. The cases follow the code (v5.13). Written into notes of 015 and 019.
4. CRYPT-022: at v4.1 `__ext4_new_inode` cleared MAY_INLINE_DATA for every inode of a filesystem with the superblock encryption modes set; from v4.2 (f5aed2c2a825) only encrypted inodes. Recorded in notes (no separate case: the v4.1 form is the absence of inline files).
5. CRYPT-008: no-key name layout is the v5.6-rc1 form (edc440e3d27f); older kernels present other names for the same on-disk bytes.
6. CRYPT-004: i_flags bit 0x800 was `EXT4_ECOMPR_FL` (never written) before `EXT4_ENCRYPT_FL`; bit reuse, no map row.
7. CRYPT-006 / ledger: e2fsck v1.47.4 models `log2_data_unit_size` plus `__reserved[3]` as `__reserved[4]`; kernel v7.3 names both; the field is from v6.7-rc1. Already in notes and ledger.
8. CASEFOLD-028 / -029 (not in this packet): kernel and e2fsprogs write different interior-node limits for encrypted + casefolded directories; stays as recorded.
9. CASEFOLD-001 / -018 / -030: e2fsprogs v1.45.0 forms (`ascii`, NFKD) versus v1.45.1 onward; the feature bit 0x20000 did not change at the rename (28887533, v1.45.1-rc1~8, same value), which settles the open R02-003 item.

## For the user

1. CRYPT-004 / CRYPT-005: `supersedes` / `superseded_by` link the v2 context (004) over the v1 context (005), but v7.3 still writes v1 contexts, so 005 has `written_by.to` null although the convention says a past form carries `to`. Evidence: `fscrypt_supported_v1_policy` and `fscrypt_valid_enc_modes_v1` at v7.3 still accept v1; fscrypt.rst calls v1 deprecated. Not changed; decide whether the link stays or 005 becomes a plain case with `interacts_with`.
2. The `since` changes for CRYPT-001, CRYPT-012 and CASEFOLD-002 (version-dependent 1, 2) follow the written rule but move the value from the kernel release to an e2fsprogs release (later for 001 and 012; for 002 the earlier e2fsprogs v1.45.0 replaces v1.45.1). Previous values: v4.1, v5.5, e2fsprogs v1.45.1. Listed so the choice can be reversed.
3. Class readings in the dispatch queue (CRYPT-003..013 strict by file-open path; -009/-013 PAGE_SIZE config) belong to the invariants step; not touched.
