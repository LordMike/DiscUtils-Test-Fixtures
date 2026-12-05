#!/usr/bin/env python3
"""since_lookup.py: first release containing an explicitly chosen symbol, for the since review.

Usage: python since_lookup.py <decisions.json> [--out rows.jsonl]
decisions.json: {"<CASE-ID>": {"repo": "linux"|"e2fsprogs", "symbol": "<NAME>", "why": "<reason>"}, ...}
Uses find_since's scan (one history pass for all new symbols; results are added to symbol-cache.json) and its release
table, and writes rows in the same format as since.jsonl, so apply_since.py can take them in place of the first-pass row.
"""
import argparse, json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import find_since as F  # noqa: E402

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("decisions")
    ap.add_argument("--out", default=os.path.join(F.OUT, "review-rows.jsonl"))
    a = ap.parse_args()
    dec = json.load(open(a.decisions, encoding="utf8"))
    cache_path = os.path.join(F.OUT, "symbol-cache.json")
    cache = json.load(open(cache_path))
    for repo in ("linux", "e2fsprogs"):
        want = set()
        for d in dec.values():
            if d["repo"] == repo and d.get("symbol") and not d.get("commit"):
                want.update(F.spellings(d["symbol"], repo))
        need = want - set(cache.get(repo, {}))
        if need:
            print("scanning %s for %d symbols" % (repo, len(need)), flush=True)
            cache.setdefault(repo, {}).update(F.scan(repo, need, F.LINUX_PATHS))
            json.dump(cache, open(cache_path, "w"))
    rels = {r: F.release_table(r) for r in F.REPOS}
    rank = {r: {tag: i for i, (_, tag, _) in enumerate(rels[r])} for r in F.REPOS}
    cc = {}
    rows = []
    for cid, d in sorted(dec.items()):
        if not d.get("symbol"):
            continue
        repo, sym = d["repo"], d["symbol"]
        best = None
        if d.get("commit"):  # a commit chosen by reading history by hand (no symbol)
            full = F.git(repo, "rev-parse", d["commit"]).strip()
            subj = F.git(repo, "log", "-1", "--format=%s", full).strip()
            fr = F.first_release(repo, full, rels[repo], cc)
            rows.append({"id": cid, "symbol": sym, "repo": repo, "commit": full, "release": fr[1],
                         "citation": {"kind": "kernel-history" if repo == "linux" else "e2fsprogs-history", "ref": "%s %s" % (full[:12], subj), "at": fr[1]},
                         "method": "by-hand", "symbol_kind": "reviewed", "defined_by": "commit named in the decision", "alternates": [], "why": d.get("why", "")})
            print("%-22s %-40s %-10s %s %s" % (cid, sym, fr[1], full[:12], subj[:70]))
            continue
        for sp in F.spellings(sym, repo):
            r = cache[repo].get(sp)
            if not r or not r["first_any"]:
                continue
            h = r["first_def"] or r["first_any"]
            fr = F.first_release(repo, h[0], rels[repo], cc)
            if not fr:
                continue
            k = rank[repo][fr[0]]
            if best is None or k < best[0]:
                best = (k, sp, h, fr, "def" if r["first_def"] else "any", r["n"])
        if not best:
            print(cid, sym, "NOT FOUND"); continue
        k, sp, h, fr, how, n = best
        root = F.ROOT_COMMITS.get(repo)
        if root is None:
            F.ROOT_COMMITS[repo] = root = set(F.git(repo, "rev-list", "--max-parents=0", "HEAD").split())
        is_root = h[0] in root or (repo == "linux" and h[1].startswith("Linux-2.6.12-rc2")) or (repo == "e2fsprogs" and h[0] in F.E2_EARLY(repo))
        rel = ("<= " if is_root else "") + fr[1]
        rows.append({"id": cid, "symbol": sym if sp == sym else sp, "repo": repo, "commit": h[0], "release": rel,
                     "citation": {"kind": "kernel-history" if repo == "linux" else "e2fsprogs-history", "ref": "%s %s" % (h[0][:12], h[1]), "at": rel},
                     "method": "log-S", "symbol_kind": "reviewed", "defined_by": "definition line" if how == "def" else "first added occurrence",
                     "alternates": [], "why": d.get("why", ""), "n_commits": n})
        print("%-22s %-40s %-10s %s %s" % (cid, sym if sp == sym else sp, rel, h[0][:12], h[1][:70]))
    F.write(a.out, rows)

if __name__ == "__main__":
    main()
