#!/usr/bin/env python3
"""Compare the source-check results with the classes in the invariants (corpus-invariants step 4).

    python tools/corpus/ext4/invariants/compare_check.py [--invariants catalog/ext4/invariants.jsonl]
                                                         [--check-dir catalog/ext4/work/invariants/check]
                                                         [--merge-log catalog/ext4/work/invariants/merge.log.md]

Reads <check-dir>/<AREA>.jsonl (one line per invariant: id, kernel_action, kernel_path, e2fsck_action, class_by_table, ...),
joins it by id with the invariants, and writes <check-dir>/compare.jsonl:
    {"id", "class", "class_by_table", "agree", "kernel_action", "kernel_path", "e2fsck_action", "not_at_cited_site"}
and <check-dir>/compare.summary.md: per area the number of invariants, checked, disagreements (class != class_by_table) and
not-at-cited-site, then the disagreeing IDs, then the invariants that section 7 of merge.log.md marks "not settled", each with
its class, class_by_table and whether the two agree. Invariants without a check line are listed as missing. Exit 1 if any id in a
check file is unknown or duplicated; 0 otherwise (disagreements are results, not errors).
"""
import argparse
import json
import re
import sys
from collections import OrderedDict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
ID_RE = re.compile(r"\b([A-Z]+)-(\d{3})\b")


def load_jsonl(p):
    return [json.loads(l) for l in Path(p).read_text(encoding="utf-8").splitlines() if l.strip()]


def not_settled(merge_log):
    """IDs listed in section 7 of the merge log: the text of each bullet before its first colon names the invariants
    (a bare `AREA-NNN`, or a list of them); later text of the bullet is the note and is not parsed."""
    text = Path(merge_log).read_text(encoding="utf-8")
    m = re.search(r"^## 7\. Class not settled.*?$(.*?)(?=^## |\Z)", text, re.S | re.M)
    if not m:
        return None
    ids = []
    for line in m.group(1).splitlines():
        if not line.startswith("- "):
            continue
        head = line[2:].split(":", 1)[0]
        ids += [f"EXT4-INV-{a}-{n}" for a, n in ID_RE.findall(head)]
    return list(OrderedDict.fromkeys(ids))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--invariants", default=str(ROOT / "catalog/ext4/invariants.jsonl"))
    ap.add_argument("--check-dir", default=str(ROOT / "catalog/ext4/work/invariants/check"))
    ap.add_argument("--merge-log", default=str(ROOT / "catalog/ext4/work/invariants/merge.log.md"))
    a = ap.parse_args()
    inv = OrderedDict((x["id"], x) for x in load_jsonl(a.invariants))
    cdir = Path(a.check_dir)
    # invariants folded into another record by the settle step (apply_settle.py): their check lines are listed, not compared
    dec_path = ROOT / "catalog/ext4/work/invariants/merge-decisions.json"
    folded = json.loads(dec_path.read_text(encoding="utf-8")).get("settle_folded", {}) if dec_path.is_file() else {}
    problems, rows = [], []
    seen = set()
    folded_seen = []
    for f in sorted(cdir.glob("*.jsonl")):
        if f.name == "compare.jsonl":
            continue
        for c in load_jsonl(f):
            i = c["id"]
            if i in folded and i not in inv:
                folded_seen.append(i)
                continue
            if i not in inv:
                problems.append(f"{f.name}: unknown id {i}")
                continue
            if i in seen:
                problems.append(f"{f.name}: duplicate id {i}")
                continue
            seen.add(i)
            cls = inv[i]["class"]
            cbt = c.get("class_by_table")
            rows.append({"id": i, "class": cls, "class_by_table": cbt, "agree": cls == cbt,
                         "kernel_action": c.get("kernel_action"), "kernel_path": c.get("kernel_path"),
                         "e2fsck_action": c.get("e2fsck_action"),
                         "not_at_cited_site": c.get("kernel_action") == "not-at-cited-site"})
    rows.sort(key=lambda r: r["id"])
    with open(cdir / "compare.jsonl", "w", encoding="utf-8", newline="\n") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")

    by = {}
    for i in inv:
        by.setdefault(i.split("-")[2], {"n": 0, "checked": 0, "dis": [], "nacs": []})["n"] += 1
    for r in rows:
        d = by[r["id"].split("-")[2]]
        d["checked"] += 1
        if not r["agree"]:
            d["dis"].append(r["id"])
        if r["not_at_cited_site"]:
            d["nacs"].append(r["id"])
    out = ["# Check compare summary", "", "| area | invariants | checked | disagree | not at cited site |", "|---|---|---|---|---|"]
    tot = [0, 0, 0, 0]
    for area, d in sorted(by.items()):
        out.append(f"| {area} | {d['n']} | {d['checked']} | {len(d['dis'])} | {len(d['nacs'])} |")
        for k, v in enumerate((d["n"], d["checked"], len(d["dis"]), len(d["nacs"]))):
            tot[k] += v
    out.append(f"| total | {tot[0]} | {tot[1]} | {tot[2]} | {tot[3]} |")
    out += ["", "## Disagreements (class in invariants.jsonl, class_by_table from the check)", ""]
    rm = {r["id"]: r for r in rows}
    for r in rows:
        if not r["agree"]:
            out.append(f"- {r['id']}: class {r['class']}, by table {r['class_by_table']} "
                       f"(kernel {r['kernel_action']}/{r['kernel_path']}, e2fsck {r['e2fsck_action']})")
    out += ["", "## Not at cited site", ""]
    out += [f"- {r['id']}" for r in rows if r["not_at_cited_site"]]
    out += ["", "## Not settled (merge.log.md section 7), listed separately", ""]
    ns = not_settled(a.merge_log) if Path(a.merge_log).is_file() else None
    if ns is None:
        out.append("section 7 not found")
    else:
        for i in ns:
            if i in folded and i not in inv:
                out.append(f"- {i}: folded into {', '.join(folded[i]['into'])} (settle); not compared")
            elif i not in inv:
                problems.append(f"merge.log.md section 7: unknown id {i}")
            elif i not in rm:
                out.append(f"- {i}: class {inv[i]['class']}; no check line")
            else:
                r = rm[i]
                out.append(f"- {i}: class {r['class']}, by table {r['class_by_table']}, {'agree' if r['agree'] else 'DISAGREE'} "
                           f"(kernel {r['kernel_action']}/{r['kernel_path']}, e2fsck {r['e2fsck_action']})")
        out.append(f"\n{len(ns)} invariants listed")
    if folded_seen:
        out += ["", "## Check lines of invariants folded by the settle step (not compared)", ""]
        out += [f"- {i}: folded into {', '.join(folded[i]['into'])}" for i in folded_seen]
    missing = [i for i in inv if i not in seen]
    out += ["", f"## Invariants without a check line: {len(missing)}", ""]
    if missing and len(missing) < len(inv):
        out += [f"- {i}" for i in missing]
    if problems:
        out += ["", "## Problems", ""] + [f"- {p}" for p in problems]
    (cdir / "compare.summary.md").write_text("\n".join(out) + "\n", encoding="utf-8")
    print("\n".join(out[:out.index("") if False else 3 + len(by) + 2]))
    for p in problems:
        print("PROBLEM:", p, file=sys.stderr)
    sys.exit(1 if problems else 0)


if __name__ == "__main__":
    main()
