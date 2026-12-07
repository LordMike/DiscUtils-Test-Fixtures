# Corpus tools

Scripts used by the `corpus-*` skills (`.claude/skills/`). Only the scripts a later run needs are kept here: the queue driver, the
recall and coverage checks, the writers table and the catalog checks. Working scripts of a single run stay in the git-ignored
`.corpus-work/` folder.

Every tool is in `common/` and works for any format; what differs per format is in a plug-in, `<fs>/plugin.py` (a Python file:
the writer mapping and the writers-table predicates are code). Each script's header says how to run it, what it reads and which
plug-in names it uses, with the default when one is missing.

| Tool | Purpose |
|---|---|
| `common/lint-catalog.py` | Records are well-formed and definite (schema and vocabulary) |
| `common/check-citations.py` | Every citation's file and line exist at its tag, and recorded negative searches still find nothing |
| `common/coverage.py` | Every file under the `paths` of `sources.json` is cited, read or set aside; `--presort` counts anchor and block-I/O hits of the uncovered files |
| `common/triage-uncovered.py` | Flags uncovered files that name on-disk structures or fields of the anchor lists (or call the format library, run a writer, or are on-disk samples), so only flagged files go to a reading worker (SI-081) |
| `common/unmapped-anchors.py` | Every on-disk anchor item maps to a case or a not-relevant reason; recipe lists (tool options, mount options, ioctls) are optional (SI-084) |
| `common/follow-includes.py` | Project headers the sources `#include` (one level) that `sources.json` does not fetch yet (SI-041) |
| `common/spec-anchors.py` | Anchor lists from specification text: layout rows (`Name (N bytes): ...`, with offsets) and MUST/SHOULD/MAY sentences, as a recall aid (SI-067) |
| `common/build-writers-table.py` | `build`: the writers table `catalog/<fs>/writers.tsv`, each program, option or command to its first release, by git; `era`: the coarse writer era each `written_by` entry needs (SI-059, SI-083) |
| `common/find-dups.py` | Duplicate-case candidates: similar names, or overlapping cited lines (SI-066) |
| `common/check-fix-scope.py` | A fix unit changed only the records or claims on its fix list; writes the changed claims for the one re-review (SI-056) |
| `common/driver.py` | The run's queue: units, folder locks, the fixed produce-gate-review-settle-gate-re-review pipeline, budgets per step, cross-area xref units, fix units, leftover processes, questions, a concurrency suggestion from tool latency (SI-068, SI-069, SI-082, SI-044) |
| `common/gitrel.py`, `common/csource.py` | Libraries, not run on their own: plug-in loading, batched git (one `cat-file --batch`, `name-rev`, `log -p` per checkout, SI-057), and the C-source predicates writers-table rows are built from |
| `common/tests/d/run_test.py` | Simulated run of `driver.py` (pipeline, locks, budgets, xref gating, fix scope, reap, latency) |
| `ext4/plugin.py` | ext4 plug-in: trees and release tags, writers-table rows, writer mapping, block-I/O and writer-command patterns, anchor list kinds, include roots |

## Setting up a fresh machine

1. **Python 3.9 or later**, and the packages in `requirements.txt`:

   ```sh
   python3 -m venv ~/.venvs/corpus
   ~/.venvs/corpus/bin/pip install -r tools/corpus/requirements.txt
   ```

2. **git**, and for the Linux filesystems' extractors **Linux or WSL** with **gcc** (the preprocessor) and **libclang** (the
   `libclang` package in `requirements.txt` ships it; a system libclang also works). Each script's header names what it needs.

3. **The source cache.** Sources are never stored in the repository. Set `CORPUS_SRC` (default `~/.cache/corpus-src`) and fetch
   the sources named in `catalog/<fs>/sources.json` (the run's fetch step).

   Trees land in `$CORPUS_SRC/<repo>/<tag>`, for example `linux/v7.3` and `e2fsprogs/v1.47.4`. The version survey's older releases
   are fetched the same way, with `--tag`.

## Checking a catalog

From the repository root, with nothing else set but `CORPUS_SRC`:

```sh
python3 tools/corpus/common/lint-catalog.py catalog/ext4/cases.jsonl --done
python3 tools/corpus/common/lint-catalog.py catalog/ext4/invariants.jsonl --done
python3 tools/corpus/common/check-citations.py catalog/ext4/cases.jsonl catalog/ext4/sources.json
python3 tools/corpus/common/unmapped-anchors.py --fs ext4
python3 tools/corpus/common/coverage.py --fs ext4
```

Every check exits non-zero when it finds a problem or cannot do its job (the listing tools `find-dups.py` and
`triage-uncovered.py` exit 0 with their candidates and non-zero only when they cannot run); none of them prints a default or an empty result in place
of an error.

## Rules for scripts kept here

- Batch git (SI-057): never one git process per record; one long-running `cat-file --batch` per checkout, bulk `name-rev`, one
  `log -p` for many pickaxe needles (`gitrel.py`).
- Format-specific rules go in the plug-in, not in a common tool.
- No machine paths. Source trees come from `CORPUS_SRC`, repository paths are relative to the repository root, and both are
  arguments with those defaults.
- The header says how to run the script and what it needs.
- New Python packages go in `requirements.txt`.
- Fail loudly: a missing file, a structure that cannot be parsed, a count that disagrees with the self-check, or a timeout is a
  non-zero exit, never a silent skip or an `ABSENT` row.
