#!/usr/bin/env python3
"""Apply the invariant settle patches to catalog/ext4/invariants.jsonl (corpus-invariants, after the check step).

    python tools/corpus/ext4/invariants/apply_settle.py            dry run: report what would change
    python tools/corpus/ext4/invariants/apply_settle.py --apply    write the files

Run it from anywhere; paths come from the repository root. Inputs: catalog/ext4/work/invariants/settle/S*.patch.jsonl, applied
in file-name order, line order. Ops:
    {"op": "set",  "id", "field", "value", "why"}   replace one field of one invariant
    {"op": "fold", "id", "into", "why"}             fold a duplicate into the kept record: applies_to_cases, class_evidence,
                                                    checker, examples and source are unioned, the duplicate is removed, its
                                                    rows in catalog/ext4/invariants/map.tsv are rewritten to the kept ID, and
                                                    an alias entry is added to work/invariants/merge-decisions.json
    {"op": "new",  "record": {...}, "why"}            add an invariant (all record keys; the ID must not exist; a rerun with an equal
                                                    record is skipped; a different record under the same ID is refused unless a later
                                                    patch file has a `set` op on that ID, in which case the file-order replay restores it)
    {"op": "map",  "list", "item", "add": [ids], "why"}   add invariant IDs to the map row of one list item
Refused: an op on an ID that is not an invariant, a field outside the record's keys, `id` as a field, a `class` other than
strict/lenient, an `expected` that is not {strict, lenient} of error/tolerate, a fold into a missing ID. Two `set` ops on one
(id, field) in one patch file with different values are listed (and refused); a later file may set the field again.
Idempotent: set ops give the same record again; ops on an ID already folded (an alias in merge-decisions.json "settle_folded"
or "aliases") are skipped and counted; a fold already done is skipped.
Writes (with --apply): invariants.jsonl, invariants/map.tsv, merge-decisions.json. Line endings of each file are kept.
"""
import argparse
import glob
import json
import re
import sys
from collections import Counter, OrderedDict
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
sys.path.insert(0, str(HERE))
import check_map  # noqa: E402

INV = ROOT / "catalog/ext4/invariants.jsonl"
MAP = ROOT / "catalog/ext4/invariants/map.tsv"
DEC = ROOT / "catalog/ext4/work/invariants/merge-decisions.json"
PATCHES = ROOT / "catalog/ext4/work/invariants/settle"
KEYS = ["id", "rule", "class", "class_evidence", "checker", "applies_to_cases", "break", "expected", "examples", "since", "source"]
UNION = ["applies_to_cases", "class_evidence", "checker", "examples", "source"]
AREAS = ["SUPER", "GROUPS", "INODE", "EXTENTS", "DIR", "HTREE", "INLINE", "XATTR", "JOURNAL", "FASTCOMMIT", "ORPHAN", "QUOTA", "CRYPT", "VERITY"]
ID_RE = re.compile(r"EXT4-INV-[A-Z]+-\d{3}")


class Refused(Exception):
    pass


def read(path):
    raw = path.read_bytes().decode("utf8")
    eol = "\r\n" if "\r\n" in raw else "\n"
    return raw.replace("\r\n", "\n"), eol


def write(path, text, eol):
    path.write_bytes(text.replace("\n", eol).encode("utf8"))


def id_key(i):
    m = re.match(r"EXT4-INV-([A-Z]+)-(\d+)$", i)
    return (AREAS.index(m.group(1)), int(m.group(2)))


def dedupe(items):
    seen, out = set(), []
    for it in items:
        key = (it.get("kind"), it.get("ref")) if isinstance(it, dict) else it
        if key not in seen:
            seen.add(key)
            out.append(it)
    return out


def check_value(op):
    f, v = op["field"], op["value"]
    if f == "class" and v not in ("strict", "lenient"):
        raise Refused(f"{op['id']}: class {v!r}")
    if f == "expected" and (not isinstance(v, dict) or set(v) != {"strict", "lenient"} or not set(v.values()) <= {"error", "tolerate"}):
        raise Refused(f"{op['id']}: expected {v!r}")
    if f == "break" and (not isinstance(v, dict) or not v.get("how")):
        raise Refused(f"{op['id']}: break needs a how")
    if f in ("class_evidence", "source") and not v:
        raise Refused(f"{op['id']}: empty {f}")


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--apply", action="store_true")
    args = ap.parse_args()

    text, inv_eol = read(INV)
    recs = OrderedDict((r["id"], r) for r in map(json.loads, (l for l in text.split("\n") if l.strip())))
    dtext, dec_eol = read(DEC)
    dec = json.loads(dtext)
    folded = set(dec.get("aliases", {})) | set(dec.get("settle_folded", {}))

    ops = []
    for p in sorted(glob.glob(str(PATCHES / "S*.patch.jsonl"))):
        for n, line in enumerate(Path(p).read_bytes().decode("utf8").splitlines(), 1):
            if line.strip():
                op = json.loads(line)
                op["_src"] = f"{Path(p).name}:{n}"
                ops.append(op)

    # validation pass
    seen = {}
    conflicts = []
    new_ids = {}
    for op in ops:
        kind, i = op.get("op"), op.get("id")
        if kind not in ("set", "fold", "new", "map"):
            raise Refused(f"{op['_src']}: unknown op {kind!r}")
        if kind == "new":
            rec = op["record"]
            i = rec.get("id", "")
            if list(rec) != KEYS:
                raise Refused(f"{op['_src']}: new record keys must be exactly {KEYS}")
            m = re.fullmatch(r"EXT4-INV-([A-Z]+)-(\d{3})", i)
            if not m or m.group(1) not in AREAS:
                raise Refused(f"{op['_src']}: bad invariant id {i!r}")
            if i in folded:
                raise Refused(f"{op['_src']}: {i} is a folded alias")
            if i in recs and recs[i] != rec and not any(o.get("op") == "set" and o.get("id") == i and o["_src"] > op["_src"] for o in ops):
                raise Refused(f"{op['_src']}: {i} exists with a different record")
            if i in new_ids and new_ids[i] != rec:
                raise Refused(f"{op['_src']}: {i} added twice with different records")
            new_ids[i] = rec
            check_value({"id": i, "field": "class", "value": rec["class"]})
            check_value({"id": i, "field": "expected", "value": rec["expected"]})
            check_value({"id": i, "field": "break", "value": rec["break"]})
            check_value({"id": i, "field": "class_evidence", "value": rec["class_evidence"]})
            check_value({"id": i, "field": "source", "value": rec["source"]})
            if not rec["since"] or not rec["rule"]:
                raise Refused(f"{op['_src']}: {i} needs a rule and a since")
            continue
        if kind == "map":
            if not op.get("add") or not all(ID_RE.fullmatch(x) for x in op["add"]):
                raise Refused(f"{op['_src']}: map op needs add: [ids]")
            continue
        if i not in recs and i not in folded and i not in new_ids:
            raise Refused(f"{op['_src']}: unknown invariant {i}")
        if kind == "set":
            if op["field"] not in KEYS or op["field"] == "id":
                raise Refused(f"{op['_src']}: field {op['field']!r} is not a settable field")
            check_value(op)
            k = (i, op["field"], op["_src"].split(":")[0])
            if k in seen and seen[k][0] != op["value"]:
                conflicts.append((k, seen[k][1], op["_src"]))
            seen[k] = (op["value"], op["_src"])
        else:
            if op["into"] not in recs:
                raise Refused(f"{op['_src']}: fold target {op['into']} is not an invariant")
            if op["into"] == i:
                raise Refused(f"{op['_src']}: fold into itself")
    if conflicts:
        for k, a, b in conflicts:
            print(f"CONFLICT {k[0]} {k[1]}: {a} and {b} set different values", file=sys.stderr)
        raise Refused(f"{len(conflicts)} conflicting op pair(s)")

    # apply
    applied = Counter()
    changed_fields = Counter()
    skipped = []
    new_folds = []
    map_adds = []
    for op in ops:
        if op["op"] == "new":
            rec = op["record"]
            if rec["id"] not in recs:
                recs[rec["id"]] = OrderedDict(rec)
                applied["new"] += 1
            elif recs[rec["id"]] != rec:
                # a later patch file sets fields of this record (checked above): replay from the `new` record, the later sets follow
                recs[rec["id"]] = OrderedDict(rec)
            continue
        if op["op"] == "map":
            map_adds.append(op)
            continue
        i = op["id"]
        if op["op"] == "set":
            if i in folded or i not in recs:
                skipped.append(op["_src"])
                continue
            if recs[i][op["field"]] != op["value"]:
                recs[i][op["field"]] = op["value"]
                changed_fields[op["field"]] += 1
            applied["set"] += 1
        else:
            if i not in recs:
                skipped.append(op["_src"])
                continue
            kept, dup = recs[op["into"]], recs.pop(i)
            for f in UNION:
                kept[f] = dedupe(list(kept[f]) + list(dup[f]))
            kept["applies_to_cases"] = sorted(set(kept["applies_to_cases"]))
            new_folds.append((i, op["into"], op["why"]))
            applied["fold"] += 1
            folded.add(i)

    # map rewrite
    mtext, map_eol = read(MAP)
    rows = [l.split("\t") for l in mtext.split("\n") if l]
    map_changes = 0
    for row in rows[1:]:
        for i, into, _ in new_folds:
            if i in row[2]:
                ids = [into if x == i else x for x in ID_RE.findall(row[2])]
                rest = ID_RE.sub("", row[2]).strip(", ")
                assert not rest, row
                row[2] = ",".join(sorted(set(ids), key=id_key))
                map_changes += 1
    for op in map_adds:
        hits = [r for r in rows[1:] if r[0] == op["list"] and r[1] == op["item"]]
        if len(hits) != 1:
            raise Refused(f"{op['_src']}: map row {op['list']} {op['item']} not found exactly once")
        row = hits[0]
        if row[2].startswith("set-aside:"):
            raise Refused(f"{op['_src']}: map row {op['item']} is a set-aside")
        ids = set(ID_RE.findall(row[2])) | set(op["add"])
        if ids != set(ID_RE.findall(row[2])):
            map_changes += 1
        row[2] = ",".join(sorted(ids, key=id_key))
    new_map = "\n".join("\t".join(r) for r in rows) + "\n"

    # decisions
    if new_folds:
        sf = dec.setdefault("settle_folded", {})
        for i, into, why in new_folds:
            sf[i] = {"into": [into], "reason": why}

    # checks
    ordered = [OrderedDict((k, r[k]) for k in KEYS) for r in sorted(recs.values(), key=lambda r: id_key(r["id"]))]
    new_inv = "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in ordered)
    ids = {r["id"] for r in ordered}
    problems = check_map.check([(r[0], r[1], r[2]) for r in rows[1:]], check_map.load_lists(), ids)
    _, bad = check_map.report(problems, check_map.load_lists(), [(r[0], r[1], r[2]) for r in rows[1:]], ids)
    for kind, items in problems.items():
        if kind != "list item twice":
            for t in items[:10]:
                print(f"  map problem, {kind}: {t}")
    print(f"ops read {len(ops)}: set {applied['set']}, fold {applied['fold']}, new {applied['new']}, map {len(map_adds)}, skipped (already folded) {len(skipped)}")
    print("fields changed: " + ", ".join(f"{k} {v}" for k, v in sorted(changed_fields.items())))
    print(f"map rows rewritten: {map_changes}; invariants: {len(ordered)}; map problems: {bad}")
    for i, into, _ in new_folds:
        print(f"  folded {i} into {into}")
    new_dec = json.dumps(dec, indent=1, ensure_ascii=True) + "\n"
    outs = [(INV, new_inv, inv_eol, text), (MAP, new_map, map_eol, mtext), (DEC, new_dec, dec_eol, dtext)]
    for path, new, eol, old in outs:
        print(f"  {path.relative_to(ROOT)}: {'unchanged' if new == old else 'changed'}")
        if args.apply and new != old:
            write(path, new, eol)
    if not args.apply:
        print("dry run: nothing written (use --apply)")
    return 1 if bad else 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Refused as exc:
        print("refused:", exc, file=sys.stderr)
        sys.exit(2)
