#!/usr/bin/env python3
"""Export the live vhdx catalog records of some areas as pass-1 stubs (for union.py).

Usage (from the repository root):
    PYTHONUTF8=1 python tools/corpus/vhdx/export_pass1.py --area log --area metadata --area bat --repo-root . --out p1.jsonl

One stub per record of catalog/vhdx/cases.jsonl and invariants.jsonl whose `area` is one of the --area values and whose status is
not `retired`: {id P1-<n>, catalog_id, feature (invariants: VHDX-INV-<AREA>), area, kind case|invariant, scenario (scenario or rule),
anchors (keys of catalog/vhdx/anchor-map.tsv rows whose `cases` column names the ID), pointers}. Exit 1 on any problem.
"""
import argparse
import csv
import json
import sys
from pathlib import Path

AREA_CODE = {"log": "LOG", "metadata": "META", "bat": "BAT", "header": "LAYOUT", "region": "LAYOUT", "sbm": "BAT", "chain": "DIFF"}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--area", action="append", required=True)
    ap.add_argument("--repo-root", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    cat = Path(a.repo_root) / "catalog" / "vhdx"
    try:
        for ar in a.area:
            if ar not in AREA_CODE:
                raise ValueError(f"no invariant feature code known for area {ar!r}")
        amap = {}
        with open(cat / "anchor-map.tsv", encoding="utf-8", newline="") as f:
            for row in csv.DictReader(f, delimiter="\t"):
                for cid in (row.get("cases") or "").split(","):
                    if cid.strip():
                        amap.setdefault(cid.strip(), []).append(row["key"])
        stubs = []
        for fname, kind in (("cases.jsonl", "case"), ("invariants.jsonl", "invariant")):
            for line in (cat / fname).read_text(encoding="utf-8").splitlines():
                if not line.strip():
                    continue
                r = json.loads(line)
                if r.get("status") == "retired" or r.get("area") not in a.area:
                    continue
                text = r.get("scenario") if kind == "case" else r.get("rule")
                feature = r["feature"] if kind == "case" else "VHDX-INV-" + AREA_CODE[r["area"]]
                if not text or not feature:
                    raise ValueError(f"{r['id']}: no scenario/rule or feature")
                stubs.append({"id": f"P1-{len(stubs) + 1}", "catalog_id": r["id"], "feature": feature, "area": r["area"],
                              "kind": kind, "scenario": text, "anchors": amap.get(r["id"], []),
                              "pointers": r.get("pointers") or []})
        if not stubs:
            raise ValueError("no records selected")
        Path(a.out).write_text("".join(json.dumps(s, ensure_ascii=False) + "\n" for s in stubs), encoding="utf-8", newline="\n")
    except (OSError, ValueError, KeyError, json.JSONDecodeError) as e:
        print(f"error: {e}", file=sys.stderr)
        return 1
    print(f"{len(stubs)} stub(s) -> {a.out}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
