#!/usr/bin/env python3
"""Migrate `variants` to the machine-readable shape of record-format version 2 (section 6, B4).

Usage:
    python tools/corpus/common/migrate-variants.py catalog/<fs>/cases.jsonl [--keys catalog/<fs>/keys.tsv] [--check]

Each variant is {"setting": <option key or "mount">, "values": [...]} or {"prose": <what varies>, "values": [...]}. A variant whose
`setting` is free text (not `<tool>:<option>`, not `mount`, and not a row of keys.tsv when given) keeps its values and moves its
text under the key `prose`. A `setting` that is already a key stays; a variant already under `prose` stays. Where a prose variant
names no setting the packer can vary, no guess is made: a person or a fix unit may later map it. Prints one line of counts; rewrites
changed lines only. Variants of retired records are migrated too.
"""
import argparse
import json
import re
import sys
from collections import Counter

OPTION_KEY = re.compile(r"^[^:\s]+:\S+$")


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("file")
    ap.add_argument("--keys")
    ap.add_argument("--check", action="store_true")
    args = ap.parse_args()
    keys = None
    if args.keys:
        with open(args.keys, encoding="utf-8") as f:
            keys = {ln.split("\t")[0] for ln in f.read().splitlines()[1:] if ln.strip()}
    counts, out, changed = Counter(), [], 0
    with open(args.file, encoding="utf-8", newline="") as f:
        lines = f.read().split("\n")
    for line in lines:
        if not line.strip():
            out.append(line)
            continue
        r = json.loads(line)
        vs = r.get("variants")
        if isinstance(vs, list) and vs:
            new, ch = [], False
            for v in vs:
                if isinstance(v, dict) and "setting" in v and isinstance(v["setting"], str):
                    s = v["setting"]
                    ok = s == "mount" or (OPTION_KEY.match(s) and (keys is None or s in keys))
                    if ok:
                        counts["setting"] += 1
                    else:
                        v = {"prose": s, "values": v["values"]}
                        counts["to-prose"] += 1
                        ch = True
                new.append(v)
            if ch:
                r["variants"] = new
                changed += 1
                line = json.dumps(r, ensure_ascii=False)
        out.append(line)
    if changed and not args.check:
        with open(args.file, "w", encoding="utf-8", newline="") as f:
            f.write("\n".join(out))
    print(f"records-changed={changed}", " ".join(f"{k}={v}" for k, v in counts.items()))
    return 1 if args.check and changed else 0


if __name__ == "__main__":
    sys.exit(main())
