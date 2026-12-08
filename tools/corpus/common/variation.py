#!/usr/bin/env python3
"""Assemble catalog/<fs>/variation.tsv from the variation units' row files, then check it.

Usage, from the repository root:
    python tools/corpus/common/variation.py --fs <fs> [--work .corpus-work/<fs>] [--repo-root .] [--done]

Reads every <work>/variation/<object>/rows.tsv (header `object<TAB>dimension<TAB>class<TAB>kind<TAB>basis<TAB>ids`, the columns of
rules-template section 10). Identical rows are kept once; a row whose object, dimension and class repeat with other content stops the
assembly. Writes catalog/<fs>/variation.tsv sorted by object, dimension (members first, then the slugs in their fixed order) and class,
then runs lint-catalog.py on it, which reports objects missing a dimension row, `n/a` rows without a reason, classes without IDs or
with IDs that do not resolve, and dimensions without exactly one `typical:` class; with --done also the on-disk structs that are not a
member of exactly one object. Exit: the lint's exit code; 2 on bad input. Python 3.9+, stdlib only.
"""
import argparse
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
HEADER = ["object", "dimension", "class", "kind", "basis", "ids"]
ORDER = ["members", "length-count", "encoding-case", "representation", "nesting-depth", "ordering", "holes-sparse",
         "version-feature", "redundancy", "damage-interrupted"]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--fs", required=True)
    ap.add_argument("--work")
    ap.add_argument("--repo-root", default=".")
    ap.add_argument("--done", action="store_true")
    a = ap.parse_args()
    work = Path(a.work or Path(a.repo_root) / ".corpus-work" / a.fs)
    files = sorted((work / "variation").glob("*/rows.tsv"))
    if not files:
        print(f"error: no {work / 'variation'}/<object>/rows.tsv", file=sys.stderr)
        return 2
    rows = {}
    for f in files:
        lines = f.read_text(encoding="utf-8").splitlines()
        if not lines or lines[0].split("\t") != HEADER:
            print(f"error: {f}: header must be {' '.join(HEADER)}", file=sys.stderr)
            return 2
        for n, line in enumerate(lines[1:], 2):
            cells = [c.strip() for c in line.split("\t")]
            if not line.strip():
                continue
            if len(cells) != len(HEADER):
                print(f"error: {f}:{n}: {len(cells)} column(s), expected {len(HEADER)}", file=sys.stderr)
                return 2
            key = tuple(cells[:3])
            if key in rows and rows[key] != cells:
                print(f"error: {f}:{n}: {' / '.join(key)} given twice with different content", file=sys.stderr)
                return 2
            rows[key] = cells
    rank = lambda c: (c[0], ORDER.index(c[1]) if c[1] in ORDER else len(ORDER), c[1], c[2])
    out = Path(a.repo_root) / "catalog" / a.fs / "variation.tsv"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("\t".join(HEADER) + "\n" + "".join("\t".join(c) + "\n" for c in sorted(rows.values(), key=rank)),
                   encoding="utf-8", newline="\n")
    print(f"{len(rows)} row(s) of {len({k[0] for k in rows})} object(s) from {len(files)} file(s) -> {out}", file=sys.stderr)
    return subprocess.run([sys.executable, str(HERE / "lint-catalog.py"), str(out)] + (["--done"] if a.done else [])).returncode


if __name__ == "__main__":
    sys.exit(main())
