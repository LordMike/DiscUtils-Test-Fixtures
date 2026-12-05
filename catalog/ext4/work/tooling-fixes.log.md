# Tooling fixes (unit tooling-fixes)

Scratch: scratchpad `TOOLING/` (baseline and pin regenerations, exported old trees, scratch catalog copy). Nothing committed;
no catalog data file written (the dry run's `merge-state.json` change was restored, md5 identical).

## 1. Anchor extractors at older tags (`--at-tag`)

`enum-values.py`, `mount-options.py`, `inode-flags.py`, `tool-options.py` take `--at-tag`. With it, an item, file or table the tag
does not have is printed as `ABSENT: ...` and skipped, a self-check mismatch is printed as `NOTE: ...` instead of exiting, and
the rows found are written; exit 0. Without it behaviour is unchanged (non-zero on any failure).

- `enum-values`: absent files / patterns -> `ABSENT`; other self-check failures -> `NOTE`.
- `mount-options`: no `ext4_param_specs` (kernels before `fs_parser`, which keep a `tokens[]` table in super.c; that form is not read)
  or no `mntopt_list` -> `ABSENT`, the other half is still written.
- `inode-flags`: missing header, no macros for a prefix, no `EXT4_INODE_*` enum -> `ABSENT`.
- `tool-options`: missing source or man page, missing handler function, no single getopt string -> `ABSENT`. Only with `--at-tag`
  the tune2fs `-Q` handler is also looked up as `parse_quota_opts` (name before `option_handle_function`) and the file is
  parsed with `-DCONFIG_QUOTA`; the earlier readers' scratch copies did the same.

Byte-identical at the pin: regenerated all four with the changed scripts on `linux/v7.3`, `e2fsprogs/v1.47.4` (WSL, libclang venv)
and `cmp` against `catalog/ext4/anchors/{enum-values,inode-flags,mount-options,tool-options}.tsv`: IDENTICAL for all four.
(`tool-options.py` has no `--linux` option; it reads only e2fsprogs.)

At-tag check: exported `v1.41.3` (e2fsprogs) and `v2.6.28` (fs/ext4, fs/jbd2, include/linux) and ran each with `--at-tag`: rc 0,
rows enum-values 87, inode-flags 43, mount-options 8 (only `mntopt_list`; `ext4_param_specs` ABSENT), tool-options 62 (matches the
v1.41.3 reader's count). `enum-values` without `--at-tag` on the same trees still exits 1.

The extractors read the v7.3 layout (paths such as `lib/support/`, `fs/crypto/`, `include/uapi/linux/ext4.h`, `fs_parser.h`), so an
older tree must be an exported copy of the tag: `git -c core.protectNTFS=false archive <tag> | tar -x -C <dir>` (Windows) and the
script pointed at it with `--linux` / `--e2fsprogs`. Paths that moved at a tag (quota in `lib/quota/` before `lib/support/`) come
out as ABSENT, not as the moved item; a reader must look for those by hand, as before.

## 2. `apply_patches.py` NEWREF

`NEWREF` is now `NEW-(?!R\d\d-)[A-Za-z0-9]+(?:[-.][A-Za-z0-9]+)*?-\d{3}(?!\d)`: accepts `NEW-INTERACT-DIRENT-001`, `NEW-Vv2.6.28-001`,
`NEW-V1450-001`, `NEW-V316-001`; still excludes `NEW-Rnn-nnn` (wave-2 note references that occur in prose in `why` fields); a
trailing `.` of prose is not part of the id. The old pattern failed on `NEW-INTERACT-DIRENT-001` and `NEW-Vv2.6.28-001`.

Test: `python tools/corpus/ext4/test_newref.py` (new file). It checks fixed must-match / must-not-match strings, then reads all
34 pending `work/fix/*.patch.jsonl` and `work/version/*.patch.jsonl`: every `new` record id and every whole-string `NEW-*`
reference matches (61 distinct), and every `NEW-*` token in free text is either matched or a `NEW-Rnn-nnn` note reference (4).
Result: OK.

Dry run (`python tools/corpus/ext4/apply_patches.py`, state file restored afterwards): rc 0; lists 7 pending files (INTERACT-DIRENT,
-GROUPS, -IBLOCK, -IEXTRA, -SBJOURNAL, -XBLOCK, REFS), 28 new ids all resolved (`NEW-INTERACT-DIRENT-001 -> EXT4-CASEFOLD-028` etc.),
no refusal and no "has no definition" / "is not NEW-*" error. Note: the script reads only `work/fix/*.patch.jsonl`; the
`work/version/*.patch.jsonl` files are covered by the test but are not seen by a dry run until they are copied into `work/fix/`
(the orchestrator's merge step), so the version-survey ids (`NEW-Vv2.6.28-*`, `NEW-V1450-*`, `NEW-V316-*`, `NEW-V1413-*`) were
tested by the pattern test only.

## 3. `change_points.py` older-form range

Cause: ledger change points were added with no start for the older-form range, so every range began at the cut-off release.
Ledger row 193 (`1.45.0 old form; 1.45.1 final`, cases `EXT4-CASEFOLD-001` and the past form `EXT4-CASEFOLD-018`, from e2fsprogs
1.45.0) produced two points, v1.45.0 and v1.45.1, with ranges `v1.41.3..v1.44.6` and `v1.41.3..v1.45.0`, although casefold does
not exist before 1.45.0. (Not a missing `since` in the case: `EXT4-CASEFOLD-018` has `since` and `written_by.from` v1.45.0.)

Fix: `older_form_start()` (new): for a ledger row, the start of the range is the earliest `written_by.from`, else `since`, of the
named past-form cases (`superseded_by` set) in the same repo; none -> the cut-off as before. Only past forms narrow the range:
a first attempt that used every named case dropped 16 legitimate default-change points whose named cases are the new form
(rejected). The past-form path (a) also falls back to the past form's `since` when `written_by.from` is empty. A point at or
before the release where the past form starts is that form's own start, not a change from it; it is counted ("change points at the
release where their past-form case starts", new line in the "Not counted" summary) and not put in `unparsed`.

Self-test: `python tools/corpus/common/change_points.py --self-test` (no catalog read or written): unit tests of the start
derivation, then a temporary catalog shaped like casefold (past form from 1.45.0, successor 1.45.1, two ledger rows at v1.45.0 and
v1.45.1) run through `main()` against the source cache: the v1.45.0 point is absent, v1.45.1 ranges are `v1.45.0..v1.45.0`,
unparsed is empty. Passes.

Not rerun on the catalog (as instructed). For information, a run on a scratch copy of the current catalog (scratchpad
`TOOLING/cpcat`, `--allow-unparsed`) gives 77 change points instead of 78 (CASEFOLD v1.45.0 point gone; v1.45.1 ledger range now
`v1.45.0..v1.45.0`; v1.42.0 QUOTA and v4.13 EAINODE past-form points gone because the past form starts at that release; several
ranges now start at the past form's `since`, for example FASTCOMMIT-009/027 `v5.10..v6.0`), 8 checkpoints instead of 7. The
stored change-points files also differ because the catalog changed since they were written. The orchestrator reruns after the
next merge.

## 4. Leftover worktrees

`git worktree list` in `...\corpus-src\linux\v7.3` and `...\corpus-src\e2fsprogs\v1.47.4`: each lists only its own checkout
(detached at c03c1a14507d and 7ee1d505 respectively). No extra worktrees. Nothing removed.

## Unresolved

- `tokens[]`-style mount option tables of pre-`fs_parser` kernels are not extracted (reported ABSENT).
- Tags where a path moved (quota files, `option_handle_function` renames other than `parse_quota_opts`) still need a hand look.
