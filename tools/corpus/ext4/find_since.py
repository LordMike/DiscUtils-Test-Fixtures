#!/usr/bin/env python3
"""find_since.py: find the first release containing each ext4 case's defining symbol.

Method.  For every case in catalog/ext4/cases.jsonl the defining symbol is chosen from the case's source refs
(since_symbols.py: macro > field > struct > function; kernel before e2fsprogs; a candidate seen in more than
COMMON_LIMIT commits is skipped as too common).  The first commit that adds the symbol is found with ONE pass of
`git log --reverse -p -U0` over the relevant paths, looking at added lines.  This yields the same first commit as
`git log -S<symbol> --reverse` (the first commit that changes the symbol's occurrence count, which for a symbol that
did not exist before is the first commit adding it) but searches all symbols at once instead of one slow
pickaxe run per symbol.  Where a definition line (#define, struct X {, field declaration, function head) exists, the
first definition is used; otherwise the first added occurrence.  Kernel symbols named EXT4_/ext4_ are also searched
under the ext3/ext2 spelling (ext4 was copied from ext3 in 2.6.19) and the earliest release wins.  The first release
is the earliest mainline release tag containing the commit (`git tag --contains`).  `--verify N` re-checks N random
results with a real `git log -S`.

Usage: python find_since.py [--verify N] [--rescan]
"""
import argparse
import collections
import concurrent.futures as cf
import json
import os
import random
import re
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import since_symbols as S  # noqa: E402

ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
CASES = os.path.join(ROOT, "catalog", "ext4", "cases.jsonl")
OUT = os.path.join(ROOT, "catalog", "ext4", "work", "since")
CACHE_SRC = os.environ.get("CORPUS_SRC", os.path.join(os.path.expanduser("~"), ".cache", "corpus-src"))
REPOS = {"linux": os.path.join(CACHE_SRC, "linux", "v7.3"), "e2fsprogs": os.path.join(CACHE_SRC, "e2fsprogs", "v1.47.4")}
LINUX_PATHS = [
    "fs/ext4", "fs/ext3", "fs/ext2", "fs/jbd", "fs/jbd2", "fs/crypto", "fs/verity", "fs/unicode", "fs/quota",
    "fs/mbcache.c", "fs/xattr.c", "fs/posix_acl.c", "fs/nls",
    "include/linux/ext*", "include/linux/jbd*", "include/linux/fscrypt*", "include/linux/fsverity*",
    "include/linux/quota*", "include/linux/unicode.h", "include/linux/mbcache.h", "include/linux/posix_acl*",
    "include/linux/fs.h", "include/uapi/linux/fs.h", "include/uapi/linux/fscrypt.h", "include/uapi/linux/fsverity.h",
    "include/uapi/linux/ext*", "include/uapi/linux/quota.h", "include/uapi/linux/dqblk_xfs.h", "include/linux/dqblk*",
    "include/linux/xattr.h", "include/uapi/linux/xattr.h", "include/linux/casefold.h",
    "Documentation/filesystems/ext*", "Documentation/filesystems/fscrypt*", "Documentation/filesystems/fsverity*",
    "Documentation/filesystems/quota*", "Documentation/filesystems/jbd*",
]
COMMON_LIMIT = 150
TOK = re.compile(r"[A-Za-z_][A-Za-z0-9_]*")


def git(repo, *args, check=True):
    r = subprocess.run(["git", "-C", REPOS[repo]] + list(args), capture_output=True)
    if check and r.returncode:
        raise RuntimeError("git %s failed: %s" % (args, r.stderr.decode("utf8", "replace")))
    return r.stdout.decode("utf8", "replace")


def spellings(sym, repo):
    """The symbol plus its older ext3/ext2 spellings (kernel only)."""
    out = [sym]
    if repo == "linux":
        for a, bs in (("EXT4_", ("EXT3_", "EXT2_")), ("ext4_", ("ext3_", "ext2_")), ("ext4", ("ext3", "ext2"))):
            m = re.search(r"\b" + a, sym)
            if m and (a != "ext4" or sym.startswith("ext4")):
                for b in bs:
                    out.append(sym.replace(a, b, 1))
                break
    return out


def defpatterns(tok):
    t = re.escape(tok)
    return [
        re.compile(r"^\s*#\s*define\s+" + t + r"\b"),
        re.compile(r"\bstruct\s+" + t + r"\s*\{?\s*$"),
        re.compile(r"^\s*(?:enum\s+)?" + t + r"\s*(=|,|$)"),
        re.compile(r"^\s*(?:__[lb]e\d+|u\d+|s\d+|__u\d+|[a-z_]+\s+)\s*\**" + t + r"\s*(\[[^\]]*\])?\s*;"),
        re.compile(r"^[A-Za-z_][\w\s\*]*\b" + t + r"\s*\([^;]*$"),
        re.compile(r"^\S.*\b" + t + r"\s*\([^;]*\)\s*$"),
    ]


def scan(repo, wanted, paths):
    """One pass over history: for each wanted token, first added commit, first definition commit, commit count."""
    res = {t: {"first_any": None, "first_def": None, "n": 0} for t in wanted}
    args = ["log", "--reverse", "--date-order", "-p", "-U0", "--no-color", "--no-renames",
            "--format=@@C %H %s"]
    if repo == "linux":
        args += ["--"] + paths  # e2fsprogs: whole tree
    p = subprocess.Popen(["git", "-C", REPOS[repo]] + args, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
    commit = subj = None
    seen_in_commit = set()
    defpats = {}
    idx = 0
    f = p.stdout
    for raw in f:
        line = raw.decode("utf8", "replace")
        if line.startswith("@@C "):
            parts = line[4:].rstrip("\n").split(" ", 1)
            commit, subj = parts[0], (parts[1] if len(parts) > 1 else "")
            seen_in_commit = set()
            idx += 1
            continue
        if not line.startswith("+") or line.startswith("+++"):
            continue
        body = line[1:]
        toks = set(TOK.findall(body)) & wanted
        for t in toks:
            r = res[t]
            if t not in seen_in_commit:
                pass
            if (t, commit) not in seen_in_commit:
                seen_in_commit.add((t, commit))
                r["n"] += 1
                if r["first_any"] is None:
                    r["first_any"] = [commit, subj, idx]
            if r["first_def"] is None:
                dp = defpats.get(t)
                if dp is None:
                    dp = defpats[t] = defpatterns(t)
                if any(d.search(body.rstrip("\n")) for d in dp):
                    r["first_def"] = [commit, subj, idx]
    p.wait()
    return res


def release_table(repo):
    out = git(repo, "for-each-ref", "--format=%(refname:short) %(creatordate:unix)", "refs/tags")
    rel = []
    for l in out.splitlines():
        name, ts = l.rsplit(" ", 1)
        if not ts.isdigit():
            if name != "v2.6.12":  # v2.6.12 is an annotated tag without a date field; it was released 2005-06-17
                continue
            ts = "1119000000"
        if repo == "linux":
            m = re.fullmatch(r"v([2-9])\.(\d+)(?:\.(\d+))?", name)
            if not m:
                continue
            if m.group(1) == "2" and not (m.group(2) == "6" and m.group(3) and int(m.group(3)) >= 12):
                continue
            if m.group(1) != "2" and m.group(3):
                continue
            rel.append((int(ts), name, name))
        else:
            m = re.fullmatch(r"v1\.(\d\d)(\.\d+)?", name)
            if m:
                rel.append((int(ts), name, name))
                continue
            m = re.fullmatch(r"E2FSPROGS-(\d)[_.](\d+[a-zA-Z]?)", name)
            if m:
                rel.append((int(ts), name, "v%s.%s" % (m.group(1), m.group(2).lower() if m.group(2)[-1].isalpha() else m.group(2))))
    rel.sort()
    return rel  # (time, tag, display)


def first_release(repo, commit, rel, contains_cache):
    if commit in contains_cache:
        return contains_cache[commit]
    pats = [t for _, t, _ in rel]
    out = git(repo, "tag", "--contains", commit, check=False).split()
    have = set(out)
    ans = None
    for _, tag, disp in rel:
        if tag in have:
            ans = (tag, disp)
            break
    contains_cache[commit] = ans
    return ans


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--verify", type=int, default=0)
    ap.add_argument("--rescan", action="store_true")
    a = ap.parse_args()
    t0 = time.time()
    os.makedirs(OUT, exist_ok=True)
    cases = [json.loads(l) for l in open(CASES, encoding="utf8")]
    cases.sort(key=lambda c: c["id"])
    cand = {c["id"]: S.ordered(c) for c in cases}
    wanted = {"linux": set(), "e2fsprogs": set()}
    for cid, cs in cand.items():
        for c in cs[:10]:
            sym = c["symbol"].replace("struct ", "")
            for sp in spellings(sym, c["repo"]):
                wanted[c["repo"]].add(sp)
    cache_path = os.path.join(OUT, "symbol-cache.json")
    cache = {}
    if os.path.exists(cache_path) and not a.rescan:
        cache = json.load(open(cache_path))
    for repo in ("linux", "e2fsprogs"):
        have = cache.get(repo, {})
        need = wanted[repo] - set(have)
        if need:
            ts = time.time()
            print("scanning %s for %d symbols" % (repo, len(need)), flush=True)
            r = scan(repo, need, LINUX_PATHS)
            have.update(r)
            cache[repo] = have
            json.dump(cache, open(cache_path, "w"))
            print("  %s scan %.0fs" % (repo, time.time() - ts), flush=True)
    rels = {r: release_table(r) for r in REPOS}
    rank = {r: {tag: i for i, (_, tag, _) in enumerate(rels[r])} for r in REPOS}
    contains_cache = {}

    def best_hit(repo, sym):
        """Best (earliest release) hit among the spellings of sym, or (None, reason)."""
        hits = []
        common = False
        for sp in spellings(sym, repo):
            r = cache[repo].get(sp)
            if not r or not r["first_any"]:
                continue
            if r["n"] > COMMON_LIMIT:
                common = True
                continue
            h = r["first_def"] or r["first_any"]
            hits.append((sp, h, "def" if r["first_def"] else "any", r["n"]))
        if not hits:
            return None, ("too common (more than %d commits add it)" % COMMON_LIMIT) if common else "not found in history"
        return hits, None

    # release lookups for every candidate commit, in parallel
    commits = {}
    for repo in REPOS:
        cs = set()
        for sym, r in cache.get(repo, {}).items():
            for k in ("first_def", "first_any"):
                if r[k]:
                    cs.add(r[k][0])
        commits[repo] = cs
    todo = [(repo, c) for repo in REPOS for c in commits[repo]]
    with cf.ThreadPoolExecutor(16) as ex:
        list(ex.map(lambda rc: first_release(rc[0], rc[1], rels[rc[0]], contains_cache) if False else _fr(rc, rels, contains_cache), todo))

    since, unresolved = [], []
    kindq = collections.Counter()
    for c in cases:
        cid = c["id"]
        cs = cand[cid]
        if not cs:
            unresolved.append({"id": cid, "reason": "no symbol in the source refs (refs name tests, release notes or prose only)", "tried": []})
            continue
        tried, chosen = [], None
        for cd in cs[:10]:
            sym = cd["symbol"].replace("struct ", "")
            hits, why = best_hit(cd["repo"], sym)
            if not hits:
                tried.append({"symbol": cd["symbol"], "repo": cd["repo"], "why": why})
                continue
            scored = []
            for sp, h, how, n in hits:
                fr = contains_cache.get(h[0]) or contains_cache.get(h[0])
                rk = fr and rank[cd["repo"]].get(fr[0])
                scored.append((rk if rk is not None else 10 ** 6, h[2], sp, h, how, n, fr))
            scored.sort(key=lambda x: (x[0], x[1]))
            rk, _, sp, h, how, n, fr = scored[0]
            if fr is None:
                tried.append({"symbol": cd["symbol"], "repo": cd["repo"], "why": "first commit %s is in no release up to the pinned version" % h[0][:12]})
                continue
            chosen = (cd, sp, h, how, n, fr)
            break
        if not chosen:
            unresolved.append({"id": cid, "reason": "no candidate symbol resolved", "tried": tried[:8]})
            continue
        cd, sp, h, how, n, fr = chosen
        repo = cd["repo"]
        rel_disp = fr[1]
        first_tag = rels[repo][0][1]
        # history starts at the first release tag's era: a hit in the root import is an upper bound only
        root_commits = ROOT_COMMITS.get(repo)
        release = rel_disp
        if root_commits is None:
            ROOT_COMMITS[repo] = root_commits = set(git(repo, "rev-list", "--max-parents=0", "HEAD").split())
        is_root = h[0] in root_commits or (repo == "linux" and h[1].startswith("Linux-2.6.12-rc2")) or (repo == "e2fsprogs" and h[0] in E2_EARLY(repo))
        if is_root:
            release = "<= " + rel_disp
        since.append({
            "id": cid, "symbol": cd["symbol"] if sp == cd["symbol"].replace("struct ", "") else sp,
            "repo": repo, "commit": h[0], "release": release,
            "citation": {"kind": "kernel-history" if repo == "linux" else "e2fsprogs-history", "ref": "%s %s" % (h[0][:12], h[1]), "at": release},
            "method": "log-S", "symbol_kind": cd["kind"], "defined_by": "definition line" if how == "def" else "first added occurrence",
            "alternates": [x["symbol"] for x in cs if x["symbol"] != cd["symbol"]][:4],
        })
        kindq[cd["kind"]] += 1
    write(os.path.join(OUT, "since.jsonl"), since)
    write(os.path.join(OUT, "unresolved.jsonl"), unresolved)
    dt = time.time() - t0
    byrel = collections.Counter(s["release"] for s in since)
    with open(os.path.join(OUT, "since.log.md"), "w", encoding="utf8") as f:
        f.write("# find_since log\n\n")
        f.write("- cases: %d, resolved: %d, unresolved: %d\n" % (len(cases), len(since), len(unresolved)))
        f.write("- resolved by symbol kind: %s\n" % dict(kindq))
        f.write("- runtime of the final run: %.0fs (symbol scans are cached in symbol-cache.json; scan times are printed by the script)\n" % dt)
        f.write("- unresolved reasons: %s\n" % dict(collections.Counter(u["reason"] for u in unresolved)))
        f.write("- releases: %s\n" % dict(sorted(byrel.items(), key=lambda x: -x[1])[:40]))
    print("resolved %d unresolved %d in %.0fs" % (len(since), len(unresolved), dt))
    if a.verify:
        verify(since, a.verify)


ROOT_COMMITS = {}
_E2 = {}


def E2_EARLY(repo):
    if "v" not in _E2:
        out = git(repo, "log", "--reverse", "--format=%H", "--max-count=0")
        _E2["v"] = set(git(repo, "log", "--format=%H", "--before=1997-05-01").split())
    return _E2["v"]


def _fr(rc, rels, cache):
    repo, c = rc
    r = first_release(repo, c, rels[repo], cache)
    return r


def write(path, rows):
    with open(path, "w", encoding="utf8", newline="\n") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")


def verify(since, n):
    random.seed(7)
    sample = random.sample(since, min(n, len(since)))
    bad = 0

    def one(s):
        repo = s["repo"]
        sym = s["symbol"].replace("struct ", "")
        paths = LINUX_PATHS if repo == "linux" else []
        out = git(repo, "log", "-S" + sym, "--reverse", "--format=%H", "--", *paths).split()
        return s, out[:1]
    with cf.ThreadPoolExecutor(8) as ex:
        for s, first in ex.map(one, sample):
            ok = first and first[0] == s["commit"]
            print("verify", s["id"], s["symbol"], "OK" if ok else "DIFF (-S first %s, scan %s)" % (first[:1], s["commit"][:12]), flush=True)
            bad += 0 if ok else 1
    print("verify differences: %d of %d" % (bad, len(sample)))


if __name__ == "__main__":
    main()
