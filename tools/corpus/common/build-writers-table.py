#!/usr/bin/env python3
"""Writers table: each writer program, option or command of a format -> its first release, by git (SI-059, coarse per SI-083).

Usage, from the repository root (CORPUS_SRC as for the other tools):
    python tools/corpus/common/build-writers-table.py build --fs ext4 [--out catalog/ext4/writers.tsv]
    python tools/corpus/common/build-writers-table.py era   --fs ext4 [--table catalog/ext4/writers.tsv] [--records catalog/ext4/cases.jsonl]

build  writes `writer<TAB>first_release<TAB>commit<TAB>how_found`, one row per (row, tree, kind, arg) of the plug-in's WRITER_SPECS
       plus the plug-in's extra_rows(g). Kinds:
         add     first release of the commit that added any of the paths (`git log --diff-filter=A`)
         S       first release of the earliest whole-token pickaxe hit (`git log -S<token> --pickaxe-regex -- <paths>`)
         commit  first release of named commit(s)
         pred    a predicate (csource.py) asked of the source at every release tag from the cut-off on: the first tag where it holds
                 is the date; the commit is the first commit in (previous release, release] where it holds
       A row before the cut-off is written `<= <prefix><cut-off>`. A row no release reaches is `NOT FOUND` with the reason.
       Git is batched (SI-057): one cat-file --batch per checkout for every file version, one `git log -p` per tree for all pickaxe
       questions, one `git log --diff-filter=A` per tree, one name-rev per tree for first releases (verified per release range), one
       `git log --no-walk` for commit subjects.
era    the coarse writer era of every written_by entry (SI-083: "needs an old writer" and which, not an exact release per claim):
       `id<TAB>entry<TAB>writer | option<TAB>rows<TAB>era`, per tree: the earliest first release over the program rows the entry
       names (they are alternatives; library rows, plug-in LIBRARY_ROW, count only when no program row is named), raised to the latest
       raw-edit field row (every named field must exist). Rows come from the plug-in's map_writer and raw_field_rows. Entries naming no row print `UNMAPPED`.
       Read only; it changes no record. Exit 1 when any entry is unmapped.

Plug-in names used: TREES, WRITER_SPECS, extra_rows (optional), map_writer and raw_field_rows (era; optional raw_field_rows).
Python 3.9 or later and git; sources as fetched by tools/corpus/<fs>/fetch-sources.sh.
"""
import argparse
import json
import re
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import gitrel as G  # noqa: E402
from csource import wordpat  # noqa: E402


def build(g, plugin):
    specs = list(plugin.WRITER_SPECS)
    rows = {}
    trees = sorted({sp[1] for sp in specs})
    for tree in trees:
        mine = [sp for sp in specs if sp[1] == tree]
        # candidates per non-predicate row
        cands, how = {}, {}
        adds = {sp[0]: sp[3] for sp in mine if sp[2] == "add"}
        if adds:
            got = g.added_files(tree, adds)
            for k, v in got.items():
                cands[k] = v[:12]
                how[k] = "git log --diff-filter=A -- %s" % " ".join(adds[k])
        picks = {}
        for sp in mine:
            if sp[2] == "S":
                pat, paths = sp[3]
                pats = pat if isinstance(pat, list) else [pat]
                picks[sp[0]] = ([wordpat(p) for p in pats], paths)
                how[sp[0]] = "git log -S'%s' --pickaxe-regex (whole token) -- %s" % ("' -S'".join(wordpat(p) for p in pats), " ".join(paths))
        preds = [sp for sp in mine if sp[2] == "pred"]
        tags = [t for t in g.releases(tree) if G.vkey(t) >= G.vkey(g.cutoff(tree))]
        truth = {}
        for sp in preds:
            pr = sp[3]
            truth[sp[0]] = [bool(pr.fn(lambda path, t=t: g.show(tree, t, path))) for t in tags]
        # predicate rows that hold at the cut-off tag look for their commit by pickaxe as well
        for sp in preds:
            tv = truth[sp[0]]
            if tv and tv[0]:
                pr = sp[3]
                picks[sp[0]] = ([wordpat(p) for p, _ in pr.pick], sorted({x for _, ps in pr.pick for x in ps}))
        needles, paths_of = {}, {}
        for k, (pats, paths) in picks.items():
            for p in pats:
                key = (p, tuple(paths))
                needles.setdefault(key, []).append(k)
        if needles:
            # one needle per (pattern, paths)
            names = dict(enumerate(needles))
            res = g.pickaxe(tree, {i: key[0] for i, key in names.items()}, sorted({x for key in needles for x in key[1]}),
                            paths_of={i: list(key[1]) for i, key in names.items()})
            per_key = {key: res[n] for n, key in names.items()}
            for k, (pats, paths) in picks.items():
                seen = []
                for p in pats:
                    for s in per_key[(p, tuple(paths))]:
                        if s not in seen:
                            seen.append(s)
                cands.setdefault(k, seen)
                if k in cands and k in [sp[0] for sp in preds]:
                    cands[k] = seen
        for sp in mine:
            if sp[2] == "commit":
                cands[sp[0]] = [g.resolve(tree, s) for s in sp[3]]
                how[sp[0]] = "named commit"
        # predicate rows that first hold after the cut-off: commits in (previous release, release] touching their files
        later = {}
        allrel = g.releases(tree)
        for sp in preds:
            tv = truth[sp[0]]
            if any(tv) and not tv[0]:
                t = tags[tv.index(True)]
                later[sp[0]] = t
        if later:
            files = sorted({f for sp in preds if sp[0] in later for f in sp[3].files})
            rc, out = g.git(tree, "log", "--topo-order", "--reverse", "--name-only", "--format=%x01%H", "--", *files)
            touched, cur = [], None
            for line in out.splitlines():
                if line.startswith("\x01"):
                    cur = [line[1:].strip(), set()]
                    touched.append(cur)
                elif line.strip() and cur:
                    cur[1].add(line.strip())
            for sp in preds:
                if sp[0] in later:
                    t = later[sp[0]]
                    rng = g._range(tree, t)
                    fs = set(sp[3].files)
                    cands[sp[0]] = [h for h, f in touched if h in rng and f & fs]
        allsha = sorted({s for v in cands.values() for s in v if s})
        first = g.first_releases(tree, allsha)
        # predicate picks: the first candidate where the predicate holds (asked of that commit's own source)
        result = {}
        for sp in mine:
            name, kind = sp[0], sp[2]
            if kind != "pred":
                shas = [s for s in cands.get(name, []) if s]
                best = None
                for s in shas:
                    t = first[s][0]
                    if t and (best is None or G.vkey(t) < G.vkey(best[0])):
                        best = (t, s)
                result[name] = ("plain", best, len(shas))
                continue
            pr, tv = sp[3], truth[name]
            if not any(tv):
                result[name] = ("never", None, 0)
                continue
            i = tv.index(True)
            t = tags[i]
            cs = cands.get(name, [])
            if i == 0:
                cs = [s for s in cs[:40] if first[s][0] and G.vkey(first[s][0]) <= G.vkey(t)]
            pick = next((s for s in cs if pr.fn(lambda path, s=s: g.show(tree, s, path))), None)
            result[name] = ("pred", (t, pick, i, tv), len(cs))
        info = g.log_info(tree, [r[1][1] for r in result.values() if r[1] and r[1][1]])
        extra = {}
        if any(r[0] == "pred" and r[1][1] for r in result.values()):
            extra = g.first_releases(tree, [r[1][1] for r in result.values() if r[0] == "pred" and r[1][1]])
        for sp in mine:
            name, kind = sp[0], sp[2]
            r = result[name]
            if r[0] == "plain":
                best, n = r[1], r[2]
                if not best:
                    rows[name] = (name, "NOT FOUND", "", how.get(name, kind) + ": no commit in a release (%d candidates)" % n)
                    continue
                t, s = best
                rows[name] = (name, g.fmt_release(tree, t), s[:12],
                              "%s; %d candidate commit(s), earliest release %s by %s; merge-base --is-ancestor %s %s true"
                              % (how.get(name, kind), n, t, info.get(s, "")[:90], s[:12], t))
            elif r[0] == "never":
                rows[name] = (name, "NOT FOUND", "", "%s: false at every release tag from %s to %s" % (sp[3].desc, tags[0], tags[-1]))
            else:
                t, pick, i, tv = r[1]
                note = ""
                if not all(tv[i:]):
                    gone = [tags[j] for j in range(i, len(tags)) if not tv[j]]
                    note = "; NOT monotonic: false again at %s" % ", ".join(gone[:6])
                    print("WARNING %s: true at %s but false again at %s" % (name, t, ", ".join(gone[:6])), file=sys.stderr)
                prev = allrel[allrel.index(t) - 1] if allrel.index(t) else None
                where = ('holds at %s (earliest release kept, older ones collapse to "<= %s")' % (t, t)) if i == 0 \
                    else "false at %s, true at %s" % (prev, t)
                if pick is None:
                    rows[name] = (name, g.fmt_release(tree, t), "", "%s; %s%s; no commit found where the predicate first holds (%d candidates)"
                                  % (sp[3].desc, where, note, r[2]))
                    continue
                ft = extra[pick][0]
                if ft != t:
                    note += "; commit first released in %s, not %s (release order differs from history order)" % (ft, t)
                rows[name] = (name, g.fmt_release(tree, t), pick[:12],
                              "%s; %s; first commit where it holds: %s; merge-base --is-ancestor %s %s true%s"
                              % (sp[3].desc, where, info.get(pick, "")[:90], pick[:12], t, note))
    out = [rows[sp[0]] for sp in specs]
    if hasattr(plugin, "extra_rows"):
        out += plugin.extra_rows(g)
    return out


def load_table(path):
    rows = {}
    lines = Path(path).read_text(encoding="utf-8").splitlines()
    if not lines or lines[0].split("\t")[0] not in ("writer", "tool"):
        raise G.Fail(f"{path}: header must start with writer<TAB>first_release")
    for line in lines[1:]:
        p = line.split("\t")
        if len(p) >= 2:
            rows[p[0]] = p[1]
    return rows


def rel_key(g, s):
    """(tree, order key) of a release string `[<= ][<prefix>]<tag>`"""
    m = re.match(r"^(<= )?(?:(\S+) )?(\S+)$", s or "")
    if not m:
        return None, ()
    pre = {c.get("prefix", "").strip(): t for t, c in g.trees.items()}
    tree = pre.get(m.group(2) or "")
    return tree, ((0,) if m.group(1) else (1,) + G.vkey(m.group(3)))


def era(g, plugin, table, records):
    out, unmapped = [], 0
    for rec in records:
        for i, w in enumerate(rec.get("written_by") or []):
            writer, option = w.get("writer") or "", w.get("option") or ""
            rows = list(plugin.map_writer(writer, option, table))
            fields = [(cmd, f, row) for cmd, f, row in
                      getattr(plugin, "raw_field_rows", lambda *x: [])("%s %s" % (writer, option), table)]
            live = [r for r in rows if r in table and table[r] != "NOT FOUND"]
            bad = ["UNMAPPED field %s %s" % (c, f) for c, f, r in fields if not r]
            if not live or bad:
                unmapped += 1
                out.append("%s\t%d\t%s | %s\t%s\tUNMAPPED" % (rec.get("id"), i, writer[:60], option[:40], ", ".join(rows + bad) or "-"))
                continue
            lib = re.compile(getattr(plugin, "LIBRARY_ROW", r"(?!x)x"))
            tools = [r for r in live if not lib.search(r)] or live
            per = {}
            for r in tools:          # the rows are alternatives: the earliest program that writes it
                tree, k = rel_key(g, table[r])
                if tree and (tree not in per or k < per[tree][0]):
                    per[tree] = (k, table[r])
            for _c, _f, r in fields:  # every named field must exist: the latest field row
                tree, k = rel_key(g, table[r])
                if tree in per and k > per[tree][0]:
                    per[tree] = (k, table[r])
            out.append("%s\t%d\t%s | %s\t%s\t%s" % (rec.get("id"), i, writer[:60], option[:40], ", ".join(live + [r for *_x, r in fields]),
                                                     "; ".join(v[1] for _, v in sorted(per.items()))))
    return out, unmapped


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("mode", choices=["build", "era"])
    ap.add_argument("--fs", required=True)
    ap.add_argument("--repo-root", default=".")
    ap.add_argument("--src-root")
    ap.add_argument("--out")
    ap.add_argument("--table")
    ap.add_argument("--records", nargs="+")
    a = ap.parse_args()
    catalog = Path(a.repo_root) / "catalog" / a.fs
    plugin = G.load_plugin(a.fs)
    g = G.Git(plugin, catalog, a.src_root)
    t0 = time.time()
    try:
        if a.mode == "build":
            rows = build(g, plugin)
            out = Path(a.out or catalog / "writers.tsv")
            out.write_text("writer\tfirst_release\tcommit\thow_found\n" +
                           "".join("\t".join(x.replace("\t", " ") for x in r) + "\n" for r in rows), encoding="utf-8", newline="\n")
            nf = sum(1 for r in rows if r[1] == "NOT FOUND")
            print("%d rows (%d NOT FOUND) written to %s, %.0fs" % (len(rows), nf, out, time.time() - t0), file=sys.stderr)
            return 0
        table = load_table(a.table or catalog / "writers.tsv")
        recs = []
        for f in a.records or [catalog / "cases.jsonl"]:
            recs += G.read_jsonl(f)
        lines, unmapped = era(g, plugin, table, recs)
        for line in lines:
            print(line)
        print("%d written_by entries, %d unmapped" % (len(lines), unmapped), file=sys.stderr)
        return 1 if unmapped else 0
    finally:
        g.close()


if __name__ == "__main__":
    try:
        sys.exit(main())
    except G.Fail as e:
        print("error: %s" % e, file=sys.stderr)
        sys.exit(1)
