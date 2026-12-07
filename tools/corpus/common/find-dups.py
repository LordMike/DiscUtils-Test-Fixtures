#!/usr/bin/env python3
"""Duplicate-case candidates (SI-066): pairs of records that may describe one scenario, for a reviewer to merge or keep apart.

Usage:
    python tools/corpus/common/find-dups.py catalog/<fs>/cases.jsonl [more.jsonl ...] [--name-ratio 0.80] [--cite-overlap 0.5]
           [--all-areas] [--include-retired]

Two signals, either one makes a candidate:
  name   the names are similar: difflib ratio of the lower-cased names >= --name-ratio (default 0.80), or the word sets share at
         least 70% of the smaller one (words of 3+ characters, so "s_first_ino 11 on a revision 1 volume" meets "s_first_ino 11")
  cites  the cited lines overlap: a citation of the same path within 3 lines, or the same commit (a commit cited by 5 or more records,
         such as a tree's root commit, does not count), shared by at least 2 citations and at least --cite-overlap (default 0.5) of
         the record with fewer citations
By default only pairs from different areas (the `feature`, or the ID without its number) are listed, since one area's worker
already sees its own records; --all-areas lists pairs inside an area too. Retired records are left out unless --include-retired.
Output, tab separated with a header: id_a, id_b, signals, name_ratio, shared_citations, name_a, name_b. Sorted by strength.
Summary on stderr. Exit 0 (a candidate is a question, not an error); 2 on bad input. Python 3.9+, stdlib only.
"""
import argparse
import difflib
import json
import re
import sys
from collections import defaultdict

COMMIT = re.compile(r"^(?:commit\s+)?([0-9a-f]{7,40})(?:\s|$)")
REF = re.compile(r"^\s*([^\s:]+):(\d+)")


def cites(rec):
    out = []

    def walk(v):
        if isinstance(v, dict):
            if "ref" in v and "at" in v:
                out.append(v)
            for k, x in v.items():
                if k != "searched":
                    walk(x)
        elif isinstance(v, list):
            for x in v:
                walk(x)
    walk(rec)
    lines, commits = set(), set()
    for c in out:
        ref = str(c.get("ref", ""))
        m = COMMIT.match(ref)
        if m:
            commits.add(m.group(1)[:12])
            continue
        m = REF.match(ref)
        if m:
            lines.add((m.group(1), int(m.group(2))))
    return lines, commits


def area(rec):
    return rec.get("feature") or re.sub(r"-\d+$", "", rec.get("id", ""))


def words(name):
    return {w for w in re.findall(r"[a-z0-9_]+", name.lower()) if len(w) >= 3}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("files", nargs="+")
    ap.add_argument("--name-ratio", type=float, default=0.80)
    ap.add_argument("--cite-overlap", type=float, default=0.5)
    ap.add_argument("--all-areas", action="store_true")
    ap.add_argument("--include-retired", action="store_true")
    a = ap.parse_args()
    recs = []
    for f in a.files:
        try:
            with open(f, encoding="utf-8") as fh:
                recs += [json.loads(l) for l in fh if l.strip()]
        except (OSError, json.JSONDecodeError) as e:
            print(f"error: {f}: {e}", file=sys.stderr)
            return 2
    recs = [r for r in recs if a.include_retired or r.get("status") != "retired"]
    info = {r["id"]: (r, r.get("name", "").lower(), words(r.get("name", "")), *cites(r)) for r in recs}
    commit_use = defaultdict(int)
    for _r, _n, _w, _l, cs in info.values():
        for c in cs:
            commit_use[c] += 1
    by_path = defaultdict(list)
    by_commit = defaultdict(list)
    for rid, (_r, _n, _w, ls, cs) in info.items():
        for p, n in ls:
            by_path[p].append((n, rid))
        for c in cs:
            if commit_use[c] < 5:
                by_commit[c].append(rid)
    shared = defaultdict(set)    # (a, b) -> set of shared citation keys
    for p, lst in by_path.items():
        lst.sort()
        for i, (n1, r1) in enumerate(lst):
            for n2, r2 in lst[i + 1:]:
                if n2 - n1 > 3:
                    break
                if r1 != r2:
                    shared[tuple(sorted((r1, r2)))].add(f"{p}:{n1}")
    for c, ids in by_commit.items():
        for i, r1 in enumerate(ids):
            for r2 in ids[i + 1:]:
                if r1 != r2:
                    shared[tuple(sorted((r1, r2)))].add(c)
    rows = {}
    for (x, y), keys in shared.items():
        nx = len(info[x][3]) + len(info[x][4])
        ny = len(info[y][3]) + len(info[y][4])
        if len(keys) >= 2 and len(keys) >= a.cite_overlap * max(1, min(nx, ny)):
            rows[(x, y)] = {"cites"}
    ids = sorted(info)
    sm = difflib.SequenceMatcher(autojunk=False)
    for i, x in enumerate(ids):
        sm.set_seq2(info[x][1])
        for y in ids[i + 1:]:
            wx, wy = info[x][2], info[y][2]
            wj = len(wx & wy) / min(len(wx), len(wy)) if wx and wy else 0
            ok = wj >= 0.7 and min(len(wx), len(wy)) >= 2
            if not ok:
                sm.set_seq1(info[y][1])
                if sm.real_quick_ratio() >= a.name_ratio and sm.quick_ratio() >= a.name_ratio and sm.ratio() >= a.name_ratio:
                    ok = True
            if ok:
                rows.setdefault((x, y), set()).add("name")
    out = []
    for (x, y), sig in rows.items():
        if not a.all_areas and area(info[x][0]) == area(info[y][0]):
            continue
        ratio = difflib.SequenceMatcher(None, info[x][1], info[y][1]).ratio()
        n = len(shared.get((x, y), ()))
        out.append((len(sig), n, ratio, x, y, "+".join(sorted(sig)), info[x][0].get("name", ""), info[y][0].get("name", "")))
    out.sort(key=lambda r: (-r[0], -r[1], -r[2], r[3], r[4]))
    print("id_a\tid_b\tsignals\tname_ratio\tshared_citations\tname_a\tname_b")
    for k, n, ratio, x, y, sig, na, nb in out:
        print(f"{x}\t{y}\t{sig}\t{ratio:.2f}\t{n}\t{na[:100]}\t{nb[:100]}")
    both = sum(1 for r in out if r[0] == 2)
    print(f"{len(info)} record(s), {len(out)} candidate pair(s) ({both} on both signals)", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
