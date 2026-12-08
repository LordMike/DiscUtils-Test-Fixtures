#!/usr/bin/env python3
"""Duplicate candidates (SI-066): pairs of records that may describe one scenario, for a settler to merge or keep apart.

Usage:
    python tools/corpus/common/find-dups.py catalog/<fs>/cases.jsonl [more.jsonl ...] [--text-ratio 0.80] [--pointer-overlap 0.5]
           [--all-areas] [--include-retired] [--decisions catalog/<fs>/dups-decided.tsv] [--done]

The text of a record is its `scenario` (cases) or `rule` (invariants); a record with no text gets no text signal. Two signals,
either one makes a candidate:
  text      the texts are similar: difflib ratio of the lower-cased texts >= --text-ratio, or the word sets (words of 3+ characters)
            share at least 70% of the smaller one (2 words or more)
  pointers  the `pointers` overlap: a file pointer (`[source:]path:line[-line][@tag]`) into the same path within 3 lines, or the
            same commit (a commit pointed to by 5 or more records does not count), shared at least twice and by at least
            --pointer-overlap of the record with fewer pointers
By default only pairs from different areas (`feature`, else `area`, else the ID without its number) are listed; --all-areas lists
pairs inside an area too. Retired records are left out unless --include-retired.
--decisions FILE (header `a<TAB>b<TAB>decision`, decision free text such as `keep-apart` or `merged into <ID>`): decided pairs, in
either order, are left out of the output. --done exits 1 while any candidate is undecided.
Output, tab separated with a header: id_a, id_b, signals, text_ratio, shared_pointers, text_a, text_b; strongest first. Summary on
stderr. Exit 0 (a candidate is a question, not an error) unless --done finds an undecided pair; 2 on bad input. Python 3.9+, stdlib.
"""
import argparse
import difflib
import json
import re
import sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from gitrel import parse_pointer  # noqa: E402


def text_of(rec):
    return str(rec.get("scenario") or rec.get("rule") or "").strip()


def pointer_keys(rec):
    lines, commits = set(), set()
    for p in rec.get("pointers") or []:
        ptr = parse_pointer(p if isinstance(p, str) else "")
        if ptr["kind"] == "commit":
            commits.add(ptr["sha"][:12])
        elif ptr["kind"] == "file":
            lines.add((ptr["path"], ptr["first"]))
    return lines, commits


def area(rec):
    return rec.get("feature") or rec.get("area") or re.sub(r"-\d+$", "", rec.get("id", ""))


def words(text):
    return {w for w in re.findall(r"[a-z0-9_]+", text.lower()) if len(w) >= 3}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("files", nargs="+")
    ap.add_argument("--text-ratio", type=float, default=0.80)
    ap.add_argument("--pointer-overlap", type=float, default=0.5)
    ap.add_argument("--all-areas", action="store_true")
    ap.add_argument("--include-retired", action="store_true")
    ap.add_argument("--decisions")
    ap.add_argument("--done", action="store_true")
    a = ap.parse_args()
    recs = []
    for f in a.files:
        try:
            recs += [json.loads(l) for l in open(f, encoding="utf-8") if l.strip()]
        except (OSError, json.JSONDecodeError) as e:
            print(f"error: {f}: {e}", file=sys.stderr)
            return 2
    decided = set()
    if a.decisions:
        try:
            lines = Path(a.decisions).read_text(encoding="utf-8").splitlines()
        except OSError as e:
            print(f"error: {e}", file=sys.stderr)
            return 2
        if not lines or lines[0].split("\t")[:3] != ["a", "b", "decision"]:
            print(f"error: {a.decisions}: header must be a<TAB>b<TAB>decision", file=sys.stderr)
            return 2
        for n, line in enumerate(lines[1:], 2):
            c = line.split("\t")
            if line.strip() and (len(c) < 3 or not c[2].strip()):
                print(f"error: {a.decisions}:{n}: needs a, b and a decision", file=sys.stderr)
                return 2
            if line.strip():
                decided.add(tuple(sorted((c[0].strip(), c[1].strip()))))
    recs = [r for r in recs if isinstance(r, dict) and r.get("id") and (a.include_retired or r.get("status") != "retired")]
    info = {r["id"]: (r, text_of(r).lower(), words(text_of(r)), *pointer_keys(r)) for r in recs}
    commit_use = defaultdict(int)
    for *_, cs in info.values():
        for c in cs:
            commit_use[c] += 1
    by_path, by_commit = defaultdict(list), defaultdict(list)
    for rid, (_r, _t, _w, ls, cs) in info.items():
        for p, n in ls:
            by_path[p].append((n, rid))
        for c in cs:
            if commit_use[c] < 5:
                by_commit[c].append(rid)
    shared = defaultdict(set)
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
        nx, ny = len(info[x][3]) + len(info[x][4]), len(info[y][3]) + len(info[y][4])
        if len(keys) >= 2 and len(keys) >= a.pointer_overlap * max(1, min(nx, ny)):
            rows[(x, y)] = {"pointers"}
    ids = sorted(i for i in info if info[i][1])
    sm = difflib.SequenceMatcher(autojunk=False)
    for i, x in enumerate(ids):
        sm.set_seq2(info[x][1])
        for y in ids[i + 1:]:
            wx, wy = info[x][2], info[y][2]
            ok = bool(wx and wy) and min(len(wx), len(wy)) >= 2 and len(wx & wy) / min(len(wx), len(wy)) >= 0.7
            if not ok:
                sm.set_seq1(info[y][1])
                ok = sm.real_quick_ratio() >= a.text_ratio and sm.quick_ratio() >= a.text_ratio and sm.ratio() >= a.text_ratio
            if ok:
                rows.setdefault((x, y), set()).add("text")
    out = []
    for (x, y), sig in rows.items():
        if (x, y) in decided or (not a.all_areas and area(info[x][0]) == area(info[y][0])):
            continue
        ratio = difflib.SequenceMatcher(None, info[x][1], info[y][1]).ratio()
        out.append((len(sig), len(shared.get((x, y), ())), ratio, x, y, "+".join(sorted(sig)), text_of(info[x][0]), text_of(info[y][0])))
    out.sort(key=lambda r: (-r[0], -r[1], -r[2], r[3], r[4]))
    print("id_a\tid_b\tsignals\ttext_ratio\tshared_pointers\ttext_a\ttext_b")
    for _k, n, ratio, x, y, sig, ta, tb in out:
        print(f"{x}\t{y}\t{sig}\t{ratio:.2f}\t{n}\t{ta[:100]}\t{tb[:100]}")
    print(f"{len(info)} record(s), {len(out)} undecided candidate pair(s) ({sum(1 for r in out if r[0] == 2)} on both signals), "
          f"{len(decided)} decided", file=sys.stderr)
    return 1 if a.done and out else 0


if __name__ == "__main__":
    sys.exit(main())
