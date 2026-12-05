#!/usr/bin/env python3
"""apply_since.py: write `since` (and its citation) into catalog/ext4/cases.jsonl from the find_since results.

For every case with no `since` (or one that says "since unknown"): take the row of work/since/review.jsonl when the review
replaced or settled it, else the row of work/since/since.jsonl.  A release at or before the cut-off (kernel v2.6.28,
e2fsprogs v1.41.3; see release_util.py) is written as "<= v2.6.28" with the found release kept in the citation's `at`; a
later kernel release is written as "vX.Y"; an e2fsprogs release as "e2fsprogs vX.Y.Z".  The citation is appended to `source`.
Cases with no row stay without `since` and are listed.  Idempotent.  Dry run by default; --apply writes cases.jsonl.
"""
import argparse, collections, json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from release_util import clamped  # noqa: E402
CAT = os.path.join(HERE, "..", "..", "..", "catalog", "ext4")
W = os.path.join(CAT, "work", "since")
CUT = "<= v2.6.28"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--apply", action="store_true")
    a = ap.parse_args()
    cases = [json.loads(l) for l in open(os.path.join(CAT, "cases.jsonl"), encoding="utf8")]
    rows = {r["id"]: r for r in map(json.loads, open(os.path.join(W, "since.jsonl"), encoding="utf8"))}
    rev = {}
    p = os.path.join(W, "review.jsonl")
    if os.path.exists(p):
        for r in map(json.loads, open(p, encoding="utf8")):
            if r.get("row"):
                rows[r["id"]] = r["row"]
    n = collections.Counter()
    left = []
    for c in cases:
        s = c.get("since")
        if s and "unknown" not in s:
            continue
        if c["status"] in ("retired", "not-relevant") and not s:
            n["skipped (retired / not-relevant)"] += 1
            continue
        r = rows.get(c["id"])
        if not r:
            left.append(c["id"]); continue
        cl = clamped(r["release"], r["repo"])
        c["since"] = CUT if cl else (r["release"] if r["repo"] == "linux" else "e2fsprogs " + r["release"])
        cit = dict(r["citation"])
        if cit not in c["source"]:
            c["source"].append(cit)
        n["clamped to " + CUT if cl else "kept (after the cut-off)"] += 1
    print(dict(n), "no row:", left)
    if a.apply:
        with open(os.path.join(CAT, "cases.jsonl"), "w", encoding="utf8", newline="\n") as f:
            for c in cases:
                f.write(json.dumps(c, ensure_ascii=False) + "\n")
        print("wrote cases.jsonl")


if __name__ == "__main__":
    main()
