# ext4 Phase 1: common brief

Every ext4 worker brief includes this text. You are a worker (conventions section 0): do your one unit, write the files your brief
names, and return a summary of a few lines (what you wrote, counts, what you could not resolve). Do not return file content.

## Repository and rules

- Repository: `N:\Personal\DiscUtils-Test-Fixtures`. Do not commit. Do not look at any parser's code (DiscUtils or other).
- Read `.claude/skills/_shared/conventions.md` sections 2, 3 and 5. Section 3 is the case record; section 5 the rules.
- Records state facts. "Probably becomes an htree directory" is a guess; "Becomes an htree directory when the entries no longer fit
  one block (`ext4_add_entry`, namei.c)" is a statement. A question you cannot settle from the source goes in your summary and log,
  not into a record; leave the field `null`. Write identifiers in backticks (`EXT4_FT_UNKNOWN`). Say "optional" for a check a reader
  may but need not make.
- Version claims: fill `since` and `written_by` only from a citation that names the version. A remembered claim goes to the unit's
  ledger-candidates output with `"confidence": "unverified"`, and the field stays empty.
- `since` is required on every case, with a citation that names the version (conventions section 3). Past forms: where today's code
  says "in the past we did X" (compatibility branch, legacy flag, fallback), X and the current form are two cases linked by
  `supersedes` / `superseded_by`; the past form has `written_by.to` set to the last version that wrote it.
- Phase 1 ends with cases in `hypothesis`. Do not forecast whether the driver can produce a case ("may be could-not-trigger");
  proving is Phase 2's job. State what the source says, or leave the field null.
- Every claim must come from a source you actually read in this unit. Nothing from memory.
- Variants: when a case is about a volume-wide setting whose every value a reader must handle (hash signedness, checksum type, block
  size), list the values in `variants`.

## Pinned sources (catalog/ext4/sources.json)

- Linux v7.3 (commit c03c1a14507d), e2fsprogs v1.47.4 (commit 7ee1d505ef3b), kernel Documentation at v7.3.
- Source cache: `${CORPUS_SRC:-$HOME/.cache/corpus-src}/<name>/<tag>`, filled by `tools/corpus/ext4/fetch-sources.sh`.
  On this machine: `C:\Users\MichaelBisbjerg\.cache\corpus-src\linux\v7.3` and `...\e2fsprogs\v1.47.4`
  (from WSL: `/mnt/c/Users/MichaelBisbjerg/.cache/corpus-src/...`).
- Cite as `{"kind": "kernel"|"doc"|"e2fsprogs", "ref": "<path>: <symbol or section>", "at": "v7.3"|"v1.47.4"}`.

## Catalog files

- `catalog/ext4/cases.jsonl`: the merged catalog (847 cases: 762 not retired (760 hypothesis, 2 not-relevant), 85 retired), one record per line, sorted by ID.
- `catalog/ext4/anchors/*.tsv`, `catalog/ext4/anchor-map.tsv`: anchor lists and their mapping.
- `catalog/ext4/ledger-candidates.jsonl` (was version-notes.jsonl): version observations, each `verified` or `unverified`.
- The cache's linux and e2fsprogs checkouts are full clones with all history and tags (`git log`, `git describe --contains` work).
- Workers never edit `cases.jsonl` directly. They write their unit's output under `catalog/ext4/work/`; merge scripts apply it.
- Work files: `catalog/ext4/work/<step>/<unit>.jsonl` and `<unit>.log.md` (your notes: what you tried, what you could not resolve).

## Done

Your output files parse (one JSON object per line), contain only what your brief asks for, and your log says what is unresolved.

- TSV files: fields may contain double quotes. Read them with `csv.reader(f, delimiter="	", quoting=csv.QUOTE_NONE)` (or split on tabs), never default CSV quoting.
- libclang over the Windows mount (/mnt/c) is I/O bound and slow. A WSL-native copy of the pinned trees exists at `~/csrc` in WSL (made from the same cache); use it for libclang scans and say so in your log.
- Scratch files: the scratchpad is shared by all workers. Put every scratch file in your own subfolder named after your unit (e.g. `<scratchpad>/inv-CRYPT/`), never at the scratchpad root, and never run a script you did not write in this unit.
