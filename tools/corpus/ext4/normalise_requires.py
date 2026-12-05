#!/usr/bin/env python3
"""normalise_requires.py: rewrite the free-text `requires` / `excludes` entries of catalog/ext4/cases.jsonl.

Applies catalog/ext4/work/global/requires-map.json (made by build_requires_map.py): every string entry is replaced by its
normalised entries (section 3 forms); condition text that is not an option is appended to the case's `trigger` as
"Setup condition: ...".  Existing dict entries keep their form, except that the tool name `mkfs.ext4` becomes `mke2fs` (the
name used in anchors/tool-options.tsv).  Duplicate entries within a field are dropped.  Idempotent: a second run finds no string.
Dry run by default; --apply writes cases.jsonl.
"""
import argparse, json, os, sys
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
CAT = os.path.join(ROOT, "catalog", "ext4")
CASES = os.path.join(CAT, "cases.jsonl")
MAP = os.path.join(CAT, "work", "global", "requires-map.json")


def fix_entry(e):
    if isinstance(e, dict) and "option" in e and e["option"].startswith("mkfs.ext4:"):
        e = dict(e, option="mke2fs:" + e["option"][len("mkfs.ext4:"):])
    return e


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--apply", action="store_true")
    a = ap.parse_args()
    m = json.load(open(MAP, encoding="utf8"))
    lines = [json.loads(l) for l in open(CASES, encoding="utf8")]
    changed = moved = strings = 0
    for c in lines:
        texts = []
        touched = False
        for k in ("requires", "excludes"):
            old = c.get(k) or []
            new = []
            for e in old:
                if isinstance(e, str):
                    strings += 1
                    r = m[e]
                    new += r["entries"]
                    if r["trigger"] and r["trigger"] not in texts:
                        texts.append(r["trigger"])
                else:
                    new.append(fix_entry(e))
            seen, ded = set(), []
            for e in new:
                key = json.dumps(e, sort_keys=True)
                if key not in seen:
                    seen.add(key)
                    ded.append(e)
            if ded != old:
                c[k] = ded
                touched = True
        if texts:
            add = "Setup condition: " + "; ".join(texts) + "."
            t = c.get("trigger")
            if not t or add not in t:
                c["trigger"] = (t + " " if t else "") + add
                moved += len(texts)
        changed += touched
    print("string entries %d, cases changed %d, conditions moved to trigger %d" % (strings, changed, moved))
    if a.apply:
        with open(CASES, "w", encoding="utf8", newline="\n") as f:
            for c in lines:
                f.write(json.dumps(c, ensure_ascii=False) + "\n")
        print("wrote", CASES)


if __name__ == "__main__":
    sys.exit(main())
