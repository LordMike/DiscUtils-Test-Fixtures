# LOOSE worker (loose ends after the wave-2 merge)

## 1. CSUM ledger rows -> work/fix/CSUM.ledger.jsonl (3 rows, all verified, none dropped)
- tune2fs uninit_bg while mounted: commit 3f21d823 in e2fsprogs, `git describe --contains` v1.45.5~33, `git tag --contains` first release v1.45.5; doc/RelNotes/v1.45.5.txt names it; misc/tune2fs.c refuses at lines 1495-1530.
- metadata_csum in Linux 3.5: e93376c20b70 (adds METADATA_CSUM to RO_COMPAT_SUPP and jbd2 supported features), `git describe --contains` v3.5-rc1~16^2~19, release v3.5. Row had no source; one added (ext4.h EXT4_FEATURE_RO_COMPAT_SUPP at v7.3). Text extended with "(accepted by ext4 and jbd2 in v3.5-rc1)".
- metadata_csum_seed: 8c81bd8f586c adds INCOMPAT_CSUM_SEED to INCOMPAT_SUPP, v4.4-rc1~83^2~13, release v4.4; doc/RelNotes/v1.47.0.txt states "first supported in the 4.4 kernel and e2fsprogs 1.43"; v1.45.5 notes repeat 4.4. Refusal by older kernels: fs/ext4/super.c ext4_has_unknown_ext4_incompat_features. The e2fsprogs 1.43 claim rests on the v1.47.0 release note only (no commit looked up).
- Each row has a `match` on the old `what` (rows 1 and 3 keep their text, row 2 text was extended, so the match uses the old text).

## 2. fs/readdir.c
- Added `fs/readdir.c` to `paths` of the linux kernel source in sources.json.
- Windows cache linux/v7.3: sparse list is non-cone and already contains `/fs/` and `/include/`; the file was present. I added `/fs/readdir.c` explicitly with `git sparse-checkout set --no-cone --stdin` (an earlier `add` under Git Bash path conversion wrote a bogus `C:/Program Files/Git/fs/readdir.c` entry; removed, list re-set and checked: 34 entries, none bogus).
- WSL `~/csrc/linux` is a plain file copy (not a git checkout, no sparse list); copied fs/readdir.c from the Windows cache into `~/csrc/linux/fs/readdir.c` (cmp identical, 578 lines).
- Read the whole file (578 lines). Format-relevant content: `verify_dirent_name` (EIO when name length <= 0 or >= PATH_MAX, or the name contains '/'; NUL not checked, the comment says so). No case cites readdir.c; the content is carried by invariant records EXT4-INV-DIR-013 and EXT4-INV-DIR-014 (DIR-013 case was retired as a failure case). Rest is getdents/old_readdir/compat syscall packing, `iterate_dir`, `wrap_directory_iterator`: no ext4 on-disk content.
- coverage.py reported exactly one unaccounted file; I set it aside in catalog/ext4/sources-skipped.tsv with the reason above (cannot add a case: not my output). Rerun: exit 0 (649 uncited rows, 649 set aside, 0 neither).
- Uncited content to consider for a case: the verify_dirent_name reader rule (name with '/' or length 0 makes getdents fail with EIO on the whole directory; NUL byte accepted).

## 3. Single-valued links -> work/fix/LINKS.patch.jsonl (4 `set notes` ops)
- Conventions section 3 defines `supersedes` / `superseded_by` as one ID each; no list form. So the missing links are in `notes`.
- JOURNAL-034 (also supersedes 053), JOURNAL-053 (reverse link), SUPER-021 (also superseded by 020), SUPER-020 (also supersedes 021). Existing notes kept, text appended.
- Open question for the orchestrator: JOURNAL-035 `supersedes` EXT4-JOURNAL-052 and SUPER-019 `supersedes` SUPER-021 were not touched; nothing else was found missing in my three groups.
