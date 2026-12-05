# Corpus tools

Scripts used by the `corpus-*` skills (`.claude/skills/`). Only the scripts a later run needs are kept here: fetching the sources,
extracting the anchor and invariant lists, and checking the catalog. Working scripts of a single run stay in the git-ignored
`.corpus-work/` folder.

| Folder | What |
|---|---|
| `common/` | Filesystem-independent checks: `lint-catalog.py` (records are definite and complete), `check-citations.py` (every citation and recorded search holds against the source trees) |
| `<fs>/fetch-sources.sh` | Fetches the sources named in `catalog/<fs>/sources.json` into the source cache |
| `<fs>/anchors/` | Extract the anchor lists (feature flags, struct fields, options, ...) from the driver source |
| `<fs>/invariants/` | Extract the lists invariants are checked against (checker problem codes, driver check sites, checksums) |
| `<fs>/checks/` | Filesystem-specific checks (source coverage, ledger, cross-references, `since` recheck) |

## Setting up a fresh machine

1. **Python 3.9 or later**, and the packages in `requirements.txt`:

   ```sh
   python3 -m venv ~/.venvs/corpus
   ~/.venvs/corpus/bin/pip install -r tools/corpus/requirements.txt
   ```

2. **git**, and for the Linux filesystems' extractors **Linux or WSL** with **gcc** (the preprocessor) and **libclang** (the
   `libclang` package in `requirements.txt` ships it; a system libclang also works). Each script's header names what it needs.

3. **The source cache.** Sources are never stored in the repository. Set `CORPUS_SRC` (default `~/.cache/corpus-src`) and fetch:

   ```sh
   sh tools/corpus/ext4/fetch-sources.sh
   ```

   Trees land in `$CORPUS_SRC/<repo>/<tag>`, for example `linux/v7.3` and `e2fsprogs/v1.47.4`. The version survey's older releases
   are fetched the same way, with `--tag`.

## Checking a catalog

From the repository root, with nothing else set but `CORPUS_SRC`:

```sh
python3 tools/corpus/common/lint-catalog.py catalog/ext4/cases.jsonl --done
python3 tools/corpus/common/lint-catalog.py catalog/ext4/invariants.jsonl --done
python3 tools/corpus/common/check-citations.py catalog/ext4/cases.jsonl catalog/ext4/sources.json
```

Every script exits non-zero when it finds a problem or cannot do its job; none of them prints a default or an empty result in place
of an error.

## Rules for scripts kept here

- No machine paths. Source trees come from `CORPUS_SRC`, repository paths are relative to the repository root, and both are
  arguments with those defaults.
- The header says how to run the script and what it needs.
- New Python packages go in `requirements.txt`.
- Fail loudly: a missing file, a structure that cannot be parsed, a count that disagrees with the self-check, or a timeout is a
  non-zero exit, never a silent skip or an `ABSENT` row.
