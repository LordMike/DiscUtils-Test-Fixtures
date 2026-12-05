# Unit: anchor list `<LIST>` (one worker per list)

Include `_common.md`. Skill: `.claude/skills/corpus-discover/SKILL.md` step 2.

The current extractor `tools/corpus/ext4/anchors/extract.py` is regex-based and has no independent self-check. Replace the part for
your one list with `tools/corpus/ext4/anchors/<LIST>.py`:

- Takes the source roots as arguments (`--linux`, `--e2fsprogs`; default from `$CORPUS_SRC`), no absolute paths inside.
- Parses with real tools, not regex over C text:
  - macros: the real preprocessor (`gcc -dM -E` or `clang -dM -E` on the header, run in WSL: `wsl -d Ubuntu -- ...`; source cache
    is at `/mnt/c/Users/MichaelBisbjerg/.cache/corpus-src/...`), then filter by prefix;
  - structs and enums: a real C parser (libclang), including nested unions and
    anonymous typedefs. The clang binary is NOT installed and you cannot sudo. Use libclang from the ready venv
    `~/.venvs/corpus` in WSL (`wsl -d Ubuntu -- ~/.venvs/corpus/bin/python ...`; `clang.cindex` and `pycparser` are installed;
    `cursor.type.get_size()` / `get_offset()` give layout). `gcc -dM -E` is available for macros. Do not install anything else
    system-wide; you may `pip install` into that venv if needed.
- Exits non-zero when any requested struct, prefix or file is not found.
- Self-check by an independent method, printed and recorded: e.g. for structs, the last field's offset + size (padding aside) must
  equal the struct's `get_size()`, and the field count must match a second method (pycparser on `gcc -E` output, or a count of
  `;`-terminated members); for macro lists, the count from
  `-dM -E` vs a count of `#define <PREFIX>` lines in the files. A mismatch fails the script.
- Writes `catalog/ext4/anchors/<LIST>.tsv` with the same `item` key format as today (so `anchor-map.tsv` stays valid), plus any
  columns you need.

Then diff old vs new TSV: write `catalog/ext4/work/anchors/<LIST>.diff.tsv` with `item\tchange` (`added`, `removed`, `renamed:<old>`).
Do not edit anchor-map.tsv; the map step handles new items.

Done: script runs clean, self-check passes, `catalog/ext4/work/anchors/<LIST>.log.md` records the self-check output and the diff
counts.
