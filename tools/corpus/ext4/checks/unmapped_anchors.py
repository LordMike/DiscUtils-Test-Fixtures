#!/usr/bin/env python3
"""Report anchor items that no case covers, and anchor-map rows that name a case that does not exist.

Usage, from anywhere (Git Bash on Windows: ~/.venvs/corpus/Scripts/python):
    python tools/corpus/ext4/checks/unmapped_anchors.py --repo-root . [--src-root "${CORPUS_SRC:-$HOME/.cache/corpus-src}"]

Needs only Python 3.9 or later. --src-root is accepted for symmetry with the other checks and not used.

Reads, under <repo-root>/catalog/ext4/:
  anchors/*.tsv     header `item<TAB>group<TAB>...`; the list is the file stem. The key of a row (function `anchor_keys`):
                    `<item>` when the item is unique in its file; `<item>|<group>` when it repeats only across groups;
                    `<item>|<group>|<value>` when it repeats inside one group (the rule is applied per item and group: a
                    row whose item repeats, but not inside its own group, gets `<item>|<group>`). Rows that agree in item, group and
                    value share one key (warned about on stderr).
  anchor-map.tsv    header `list<TAB>item<TAB>cases<TAB>not_relevant_reason`; `cases` is comma-separated case IDs, or `not-relevant`
                    with a reason.
  cases.jsonl       IDs, live or retired (and invariants.jsonl when it exists: an anchor item may map to an invariant).
Prints `UNMAPPED <list> <key>` for each anchor item with no map row, `UNKNOWN-CASE <list> <key> <id>` for each mapped ID in no
file, `BAD-ROW` for a row with no cases, `not-relevant` without a reason, a `ref:` placeholder left in the map, or a second row
for one key. Rows naming no anchor item are warned about on stderr. Exit 1 when anything is printed, or when an input is missing.
"""
import argparse
import json
import sys
from pathlib import Path


class Fail(Exception):
    pass


def read_tsv(path):
    if not path.is_file():
        raise Fail(f"{path}: file not found")
    lines = path.read_text(encoding="utf-8").splitlines()
    if not lines:
        raise Fail(f"{path}: empty")
    return lines[0].split("\t"), [(n, l.split("\t")) for n, l in enumerate(lines[1:], 2) if l.strip()]


def ids_of(path):
    ids = set()
    with open(path, encoding="utf-8") as handle:
        for number, line in enumerate(handle, 1):
            if line.strip():
                try:
                    ids.add(json.loads(line)["id"])
                except (json.JSONDecodeError, KeyError, TypeError):
                    raise Fail(f"{path}:{number}: not a record with an id")
    return ids


def keyed_rows(file, rows):
    """List of (key, item, group, value) of one anchor list; see the module header for the rule."""
    recs = [(r[0], r[1] if len(r) > 1 else "", r[2] if len(r) > 2 else "") for _, r in rows if r and r[0]]
    if not recs:
        raise Fail(f"{file}: no items")
    n_item, n_group = {}, {}
    for item, group, _ in recs:
        n_item[item] = n_item.get(item, 0) + 1
        n_group[(item, group)] = n_group.get((item, group), 0) + 1
    out = []
    for item, group, value in recs:
        if n_item[item] == 1:
            key = item
        elif n_group[(item, group)] == 1:
            key = f"{item}|{group}"
        else:
            key = f"{item}|{group}|{value}"
        out.append((key, item, group, value))
    return out


def anchor_keys(file, rows):
    """Set of keys of the rows of one anchor list."""
    keyed = keyed_rows(file, rows)
    counts = {}
    for k, *_ in keyed:
        counts[k] = counts.get(k, 0) + 1
    dup = sorted(k for k, n in counts.items() if n > 1)
    if dup:
        print(f"warning: {file}: {len(dup)} key(s) shared by rows that agree in item, group and value, e.g. {dup[:2]}",
              file=sys.stderr)
    return set(counts)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--repo-root", required=True)
    ap.add_argument("--src-root")
    ap.add_argument("--fs", default="ext4")
    args = ap.parse_args()
    catalog = Path(args.repo_root) / "catalog" / args.fs

    anchors = {}   # list -> set of keys
    files = sorted((catalog / "anchors").glob("*.tsv"))
    if not files:
        raise Fail(f"{catalog / 'anchors'}: no anchor lists")
    for file in files:
        header, rows = read_tsv(file)
        if header[:2] != ["item", "group"]:
            raise Fail(f"{file}: header must start with item<TAB>group")
        keys = anchor_keys(file, rows)
        anchors[file.stem] = keys

    header, rows = read_tsv(catalog / "anchor-map.tsv")
    if header != ["list", "item", "cases", "not_relevant_reason"]:
        raise Fail(f"{catalog / 'anchor-map.tsv'}: header must be list<TAB>item<TAB>cases<TAB>not_relevant_reason")
    known = ids_of(catalog / "cases.jsonl")
    if (catalog / "invariants.jsonl").is_file():
        known |= ids_of(catalog / "invariants.jsonl")

    out, mapped, seen = [], set(), set()
    for number, cols in rows:
        cols = (cols + ["", "", "", ""])[:4]
        lst, item, cases, reason = (c.strip() for c in cols)
        where = f"anchor-map.tsv:{number}"
        if (lst, item) in seen:
            out.append(f"BAD-ROW {where}: second row for {lst} {item}")
        seen.add((lst, item))
        if not lst or not item or not cases:
            out.append(f"BAD-ROW {where}: list, item and cases must be filled")
            continue
        if lst not in anchors or item not in anchors[lst]:
            print(f"warning: {where}: no anchor item {lst} {item}", file=sys.stderr)
        parts = [p.strip() for p in cases.split(",") if p.strip()]
        if any(p.startswith("ref:") for p in parts):
            out.append(f"BAD-ROW {where}: {lst} {item}: routing placeholder left in the map: {cases}")
            continue
        if parts == ["not-relevant"]:
            if not reason:
                out.append(f"BAD-ROW {where}: {lst} {item}: not-relevant without a reason")
                continue
        else:
            for p in parts:
                if p not in known:
                    out.append(f"UNKNOWN-CASE {lst} {item} {p}")
        mapped.add((lst, item))
    for lst in sorted(anchors):
        for key in sorted(anchors[lst]):
            if (lst, key) not in mapped:
                out.append(f"UNMAPPED {lst} {key}")
    for line in out:
        print(line)
    total = sum(len(v) for v in anchors.values())
    print(f"{total} anchor item(s) in {len(anchors)} list(s), {len(rows)} map row(s), {len(out)} problem(s)", file=sys.stderr)
    sys.exit(1 if out else 0)


if __name__ == "__main__":
    try:
        main()
    except Fail as error:
        print(f"error: {error}", file=sys.stderr)
        sys.exit(1)
