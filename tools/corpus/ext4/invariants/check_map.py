#!/usr/bin/env python3
"""Map check for the ext4 invariants (corpus-invariants, step 3).

Every row of every list in catalog/ext4/invariants/*.tsv (problem-codes, kernel-checks, kernel-validators, checksums, tests)
must appear in catalog/ext4/invariants/map.tsv, exactly once, with invariant IDs that exist in catalog/ext4/invariants.jsonl
or a `set-aside: <reason>` text.

Usage (from the repository root):
    python tools/corpus/ext4/invariants/check_map.py [--map PATH] [--invariants PATH]

Reports unmapped items, items in the map that are in no list, items mapped twice, rows with neither IDs nor a reason, and
dangling invariant IDs. Exits 1 when anything is reported.
"""
import argparse
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
INV_DIR = ROOT / "catalog/ext4/invariants"
LISTS = ["problem-codes", "kernel-checks", "kernel-validators", "checksums", "tests"]
ID_RE = re.compile(r"EXT4-INV-[A-Z]+-\d{3}")


def read_all(path):
    """All rows of a TSV file, header included, as lists. Fields are split on tabs and rows on line feeds only: quoting is
    off, and one row of tests.tsv (f_expand) carries decompressed binary output with carriage returns and NUL bytes."""
    text = Path(path).read_bytes().decode("utf8", errors="replace")
    lines = text.split("\n")
    if lines and lines[-1] == "":
        lines.pop()
    return [line.split("\t") for line in lines]


def read_tsv(path):
    """Rows of a TSV file without the header."""
    return read_all(path)[1:]


def load_lists(inv_dir=INV_DIR):
    """{list name: [item, ...]} in file order; the item is the first column of each list file."""
    lists = {}
    for name in LISTS:
        lists[name] = [row[0] for row in read_tsv(inv_dir / f"{name}.tsv") if row]
    return lists


def load_map(path):
    return [tuple(row[:3]) + ("",) * (3 - len(row)) for row in read_tsv(path) if row]


def load_invariant_ids(path):
    ids = set()
    with open(path, encoding="utf8") as f:
        for line in f:
            if line.strip():
                ids.add(json.loads(line)["id"])
    return ids


def check(map_rows, lists, inv_ids):
    """Return {problem kind: [text]} for map_rows (list, item, value) against the lists and invariant IDs."""
    problems = {"unmapped": [], "not in any list": [], "mapped twice": [], "empty value": [], "dangling id": [], "list item twice": []}
    seen = {}
    for name, item, value in map_rows:
        key = (name, item)
        if key in seen:
            problems["mapped twice"].append(f"{name}\t{item}")
        seen[key] = value
        if not value.strip():
            problems["empty value"].append(f"{name}\t{item}")
        elif not value.startswith("set-aside:"):
            ids = ID_RE.findall(value)
            if not ids:
                problems["empty value"].append(f"{name}\t{item}\t{value[:60]} (no invariant id and no set-aside reason)")
            for i in ids:
                if i not in inv_ids:
                    problems["dangling id"].append(f"{name}\t{item}\t{i}")
        elif len(value) <= len("set-aside:") + 1:
            problems["empty value"].append(f"{name}\t{item}\t(set-aside without a reason)")
    expected = set()
    for name, items in lists.items():
        counts = {}
        for item in items:
            counts[item] = counts.get(item, 0) + 1
            expected.add((name, item))
            if (name, item) not in seen:
                problems["unmapped"].append(f"{name}\t{item}")
        for item, n in counts.items():
            if n > 1:
                problems["list item twice"].append(f"{name}\t{item} ({n} rows in the list; one map row covers them)")
    for key in seen:
        if key not in expected:
            problems["not in any list"].append("\t".join(key))
    return problems


def report(problems, lists, map_rows, inv_ids):
    total = sum(len(v) for v in lists.values())
    lines = [f"lists: " + ", ".join(f"{k} {len(v)}" for k, v in lists.items()) + f" (total {total})",
             f"map rows: {len(map_rows)}; invariants: {len(inv_ids)}"]
    bad = 0
    for kind, items in problems.items():
        if kind == "list item twice":
            if items:
                lines.append(f"note, {kind}: {len(items)}")
                lines.extend("  " + t for t in items)
            continue
        lines.append(f"{kind}: {len(items)}")
        lines.extend("  " + t for t in items[:50])
        if len(items) > 50:
            lines.append(f"  ... {len(items) - 50} more")
        bad += len(items)
    lines.append("RESULT: " + ("clean" if not bad else f"{bad} problem(s)"))
    return lines, bad


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--map", default=str(INV_DIR / "map.tsv"))
    ap.add_argument("--invariants", default=str(ROOT / "catalog/ext4/invariants.jsonl"))
    args = ap.parse_args()
    lists = load_lists()
    map_rows = load_map(args.map)
    inv_ids = load_invariant_ids(args.invariants)
    problems = check(map_rows, lists, inv_ids)
    lines, bad = report(problems, lists, map_rows, inv_ids)
    print("\n".join(lines))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
