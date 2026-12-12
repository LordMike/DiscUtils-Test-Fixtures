#!/usr/bin/env python3
"""Record-format version 2 migration for VHDX: an edit's `structure` starts with a structure of locators.tsv (section 5).

Usage: python tools/corpus/vhdx/migrate_v2_locators.py catalog/vhdx [--apply]

A structure that begins with a locator's name directly followed by a comma ("parent.vhdx, Header 1 (...)") loses the comma, so
the name is followed by a space as the lint expects. Anything else stays and is listed in locators-unresolved.tsv for a fix unit.
"""
import csv
import json
import sys
from pathlib import Path


def main():
    folder = Path(sys.argv[1])
    apply = "--apply" in sys.argv
    names = [r["structure"] for r in csv.DictReader(open(folder / "locators.tsv", encoding="utf-8", newline=""), delimiter="\t")]
    names.sort(key=len, reverse=True)
    fixed = 0
    left = []
    for fname in ("cases.jsonl", "invariants.jsonl"):
        out = []
        for line in (folder / fname).read_text(encoding="utf-8").splitlines():
            rec = json.loads(line)
            b = rec.get("break") if "rule" in rec else rec.get("build")
            for rt in (b if isinstance(b, list) else [b] if b else []):
                for e in rt.get("edits", []) if isinstance(rt, dict) else []:
                    s = e.get("structure", "")
                    if any(s == n or s.startswith(n + " ") for n in names):
                        continue
                    for n in names:
                        if s.startswith(n + ","):
                            e["structure"] = n + s[len(n) + 1:]
                            fixed += 1
                            break
                    else:
                        left.append(f"{rec['id']}\t{s[:90]}")
            out.append(json.dumps(rec, ensure_ascii=False))
        if apply:
            (folder / fname).write_text("\n".join(out) + "\n", encoding="utf-8", newline="\n")
    (folder.parent.parent / ".corpus-work" / "vhdx" / "v2" / "locators-unresolved.tsv").write_text("\n".join(left) + "\n", encoding="utf-8")
    print(f"locators: {fixed} structures fixed, {len(left)} left (locators-unresolved.tsv){'' if apply else ' [dry run]'}")


if __name__ == "__main__":
    main()
