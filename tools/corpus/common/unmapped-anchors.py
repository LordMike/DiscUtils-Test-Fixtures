#!/usr/bin/env python3
"""Report on-disk anchor items that no record covers, and map rows that name a record that does not exist.

Usage, from the repository root (Python 3.9 or later; no plug-in, no git):
    python tools/corpus/common/unmapped-anchors.py --fs <fs> [--repo-root .]
        [--lists-dir catalog/<fs>/anchors/on-disk] [--map catalog/<fs>/anchor-map.tsv]
    python tools/corpus/common/unmapped-anchors.py --fs <fs> --lists-dir catalog/<fs>/invariants --map catalog/<fs>/invariant-map.tsv

Reads every *.tsv list in --lists-dir (the list is the file stem; header with item, group, value and key, where key is the full
`item|group|value`), the map (header `list<TAB>key<TAB>cases<TAB>not_relevant_reason`; `cases` is comma-separated record IDs, or
`not-relevant` with a reason) and the IDs of catalog/<fs>/cases.jsonl and invariants.jsonl (whichever exist; at least one must).
Only on-disk lists are checked; the recipe lists in anchors/recipe/ (tool options, config keys, environment, mount options, ioctls)
are build vocabulary and are never mapped. For invariant lists the IDs are invariant IDs.
Prints `UNMAPPED <list> <key>` for each list row with no map row, `UNKNOWN-ID <list> <key> <id>` for each mapped ID in no record
file (or of the wrong kind for an invariant map), `BAD-ROW` for a row with no cases, `not-relevant` without a reason, a `ref:`
placeholder left in the map (an open xref unit of driver.py), a second row for one key, or a key no list has. Rows that agree in
item, group and value share one key (warned on stderr). Exit 1 when anything is printed or an input is missing.
"""
import argparse
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import gitrel  # noqa: E402

INV_ID = re.compile(r"^[A-Z][A-Z0-9]*-INV-")


def ids_of(path):
    ids = set()
    for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        if line.strip():
            try:
                ids.add(json.loads(line)["id"])
            except (json.JSONDecodeError, KeyError, TypeError):
                raise gitrel.Fail(f"{path}:{number}: not a record with an id")
    return ids


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--repo-root", default=".")
    ap.add_argument("--fs", required=True)
    ap.add_argument("--lists-dir")
    ap.add_argument("--map")
    args = ap.parse_args()
    catalog = Path(args.repo_root) / "catalog" / args.fs
    lists_dir = Path(args.lists_dir) if args.lists_dir else catalog / "anchors" / "on-disk"
    map_file = Path(args.map) if args.map else catalog / "anchor-map.tsv"
    files = sorted(lists_dir.glob("*.tsv"))
    if not files:
        raise gitrel.Fail(f"{lists_dir}: no lists")
    anchors = {}
    for file in files:
        _, rows = gitrel.read_list(file)
        keys = [r["key"] for _, r in rows]
        if not keys:
            raise gitrel.Fail(f"{file}: no rows")
        if len(set(keys)) < len(keys):
            print(f"warning: {file.name}: {len(keys) - len(set(keys))} row(s) share a key with another row", file=sys.stderr)
        anchors[file.stem] = set(keys)
    if not map_file.is_file():
        raise gitrel.Fail(f"{map_file}: file not found")
    lines = map_file.read_text(encoding="utf-8-sig").splitlines()
    if not lines or lines[0].split("\t") != ["list", "key", "cases", "not_relevant_reason"]:
        raise gitrel.Fail(f"{map_file}: header must be list<TAB>key<TAB>cases<TAB>not_relevant_reason")
    record_files = [catalog / n for n in ("cases.jsonl", "invariants.jsonl") if (catalog / n).is_file()]
    if not record_files:
        raise gitrel.Fail(f"{catalog}: neither cases.jsonl nor invariants.jsonl")
    known = set().union(*(ids_of(f) for f in record_files))
    invariant_map = lists_dir.name == "invariants"

    out, mapped = [], set()
    for number, line in enumerate(lines[1:], 2):
        if not line.strip():
            continue
        lst, key, cases, reason = (c.strip() for c in (line.split("\t") + ["", "", "", ""])[:4])
        where = f"{map_file.name}:{number}"
        if (lst, key) in mapped:
            out.append(f"BAD-ROW {where}: second row for {lst} {key}")
            continue
        if not lst or not key or not cases:
            out.append(f"BAD-ROW {where}: list, key and cases must be filled")
            continue
        if key not in anchors.get(lst, ()):
            out.append(f"BAD-ROW {where}: no row {key} in list {lst}")
            continue
        mapped.add((lst, key))
        parts = [p.strip() for p in cases.split(",") if p.strip()]
        if any(p.startswith("ref:") for p in parts):
            out.append(f"BAD-ROW {where}: {lst} {key}: routing placeholder left in the map: {cases}")
        elif parts == ["not-relevant"]:
            if not reason:
                out.append(f"BAD-ROW {where}: {lst} {key}: not-relevant without a reason")
        else:
            out += [f"UNKNOWN-ID {lst} {key} {p}" for p in parts if p not in known or (invariant_map and not INV_ID.match(p))]
    for lst in sorted(anchors):
        out += [f"UNMAPPED {lst} {key}" for key in sorted(anchors[lst]) if (lst, key) not in mapped]
    for line in out:
        print(line)
    print(f"{sum(len(v) for v in anchors.values())} key(s) in {len(anchors)} list(s), {len(mapped)} mapped, {len(out)} problem(s)",
          file=sys.stderr)
    return 1 if out else 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except gitrel.Fail as error:
        print(f"error: {error}", file=sys.stderr)
        sys.exit(1)
