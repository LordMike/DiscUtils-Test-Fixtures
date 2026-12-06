#!/usr/bin/env python3
"""Diff consecutive [MS-VHDX] revisions section by section (vhdx corpus, step "version", unit revision-diff).

Run:   python3 -I tools/corpus/vhdx/version/revision_diff.py <source-root> <repo-root>
         <source-root>  folder that holds ms-vhdx/<revision>/ (for example ~/.cache/corpus-src)
         <repo-root>    repository root; output goes to <repo-root>/.corpus-work/vhdx/version/revision-diff/diffs/
Needs: Python 3.9+, standard library only.

What it does
  - reads the revisions in the order of REVISIONS below (the order of their dates);
  - splits each converted text into sections at numbered heading lines ("2.2.2 Headers"); the front matter before the first heading
    is the section "front matter";
  - aligns two consecutive revisions by section number and title, then (for sections whose number changed, as between v1.00 and 1.0)
    by title alone, taking duplicate titles in document order; whatever is left over is added or removed;
  - writes every changed, added or removed section as a unified diff to diffs/<from>__<to>.diff (each section header gives the
    file line of the section's heading in both revisions), and a counts table to diffs/counts.tsv;
  - self-check: the body headings of each revision must equal its table of contents lines ("TOC <number> <title> <page>") as a
    multiset of (number, title). A revision with no table of contents and no headings (the errata page) is diffed as one
    whole-document section.
Exit status: 0 on success; non-zero (message on stderr) on a missing file, a self-check mismatch or anything it cannot parse.
"""
import difflib
import os
import re
import sys

REVISIONS = [  # (folder, text file), in date order
    ("v1.00", "vhdx-format-spec-v1.00.txt"),
    ("1.0", "ms-vhdx.txt"),
    ("2.0", "ms-vhdx.txt"),
    ("3.0", "ms-vhdx.txt"),
    ("3.0-171201", "ms-vhdx.txt"),
    ("4.0", "ms-vhdx.txt"),
    ("5.0", "ms-vhdx.txt"),
    ("6.0", "ms-vhdx.txt"),
    ("6.0-220429", "ms-vhdx.txt"),
    ("7.0", "ms-vhdx.txt"),
    ("8.0", "ms-vhdx.txt"),
    ("errata-2023-04-28", "ms-winerrata-vhdx.txt"),
]
HEAD = re.compile(r"^(\d+(?:\.\d+)*) (\S.*)$")
TOC = re.compile(r"^TOC (\d+(?:\.\d+)*) (.+?)(?: \d+)?$")


def fail(msg):
    sys.stderr.write("revision_diff.py: %s\n" % msg)
    sys.exit(2)


def load(src, folder, name):
    p = os.path.join(src, "ms-vhdx", folder, name)
    if not os.path.isfile(p):
        fail("missing source file %s" % p)
    with open(p, encoding="utf-8") as f:
        lines = f.read().split("\n")
    if "----" not in lines:
        fail("%s: no '----' line ending the metadata header" % p)
    return lines, lines.index("----") + 1


def parse(lines, start, folder):
    toc = []
    last_toc = start - 1
    for i, l in enumerate(lines):
        if l.startswith("TOC "):
            last_toc = i
            m = TOC.match(l)
            if m:
                toc.append((m.group(1), m.group(2)))
            # unnumbered TOC lines (list of structures, tables) are not sections; they are skipped
    toc_set = set(toc)
    max_depth = max((n.count(".") + 1 for n, _ in toc), default=0)
    seen = set(n for n, _ in toc)  # numbers known to exist
    child = {}  # parent number -> last accepted child index
    sections = [dict(num="", title="front", first=start + 1, lines=[])]
    for i in range(start, len(lines)):
        l = lines[i]
        if l.startswith("TOC "):
            continue
        m = HEAD.match(l)
        ok = False
        if m and i > last_toc:
            num = m.group(1)
            if (num, m.group(2)) in toc_set:
                ok = True
            elif num.count(".") + 1 > max_depth > 0 and "." in num:
                # a revision whose table of contents stops at a depth (v1.00): a deeper heading counts when its parent is a
                # heading and it is the next child of that parent in sequence
                parent, _, last = num.rpartition(".")
                ok = parent in seen and last.isdigit() and int(last) == child.get(parent, 0) + 1
        if ok:
            parent, _, last = m.group(1).rpartition(".")
            child[parent] = int(last)
            seen.add(m.group(1))
            sections.append(dict(num=m.group(1), title=m.group(2), first=i + 1, lines=[l]))
        else:
            sections[-1]["lines"].append(l)
    heads = [(s["num"], s["title"]) for s in sections[1:]]
    return sections, toc, heads, max_depth


def selfcheck(folder, toc, heads, max_depth):
    heads = [h for h in heads if h[0].count(".") + 1 <= max_depth]  # headings deeper than the TOC are not in the TOC
    if sorted(toc) != sorted(heads):
        a, b = set(toc), set(heads)
        fail("%s self-check: %d TOC entries, %d body headings; only in TOC: %s; only in body: %s"
             % (folder, len(toc), len(heads), sorted(a - b)[:5], sorted(b - a)[:5]))


def align(sa, sb):
    ka = {(s["num"], s["title"]): i for i, s in enumerate(sa)}
    used, pairs = set(), []
    for j, s in enumerate(sb):
        i = ka.get((s["num"], s["title"]))
        if i is not None and i not in used:
            used.add(i)
        else:
            i = None
        pairs.append([i, j])
    for p in pairs:
        if p[0] is None:
            cand = [i for i in range(len(sa)) if i not in used and sa[i]["title"] == sb[p[1]]["title"]]
            if cand:  # duplicate titles (v1.00 has an overview and a detailed "Header Section"): take the longest
                i = max(cand, key=lambda k: len(sa[k]["lines"]))
                used.add(i)
                p[0] = i
    out = [(None if i is None else sa[i], sb[j]) for i, j in pairs]
    return out + [(sa[i], None) for i in range(len(sa)) if i not in used]


def label(s):
    return "front matter" if not s["num"] else "%s %s" % (s["num"], s["title"])


def main():
    if len(sys.argv) != 3:
        fail("usage: revision_diff.py <source-root> <repo-root>")
    src, repo = sys.argv[1], sys.argv[2]
    outdir = os.path.join(repo, ".corpus-work", "vhdx", "version", "revision-diff", "diffs")
    os.makedirs(outdir, exist_ok=True)
    docs = []
    for folder, name in REVISIONS:
        lines, start = load(src, folder, name)
        secs, toc, heads, md = parse(lines, start, folder)
        selfcheck(folder, toc, heads, md)
        whole = not heads
        if whole:
            secs = [dict(num="", title="whole document", first=start + 1, lines=lines[start:])]
        docs.append((folder, name, secs, whole))
        print("%s: %d body headings (%d at TOC depth) = %d TOC entries%s" % (folder, len(heads), len([h for h in heads if h[0].count(".") + 1 <= md]), len(toc), " (diffed as one whole document)" if whole else ""))
    rows = []
    for (fa, na, sa, wa), (fb, nb, sb, wb) in zip(docs, docs[1:]):
        if wa != wb:  # one side has no sections: compare the whole texts
            sa = [dict(num="", title="whole document", first=1, lines=[l for s in sa for l in s["lines"]])]
            sb = [dict(num="", title="whole document", first=1, lines=[l for s in sb for l in s["lines"]])]
            pairs = [(sa[0], sb[0])]
        else:
            pairs = align(sa, sb)
        same = changed = added = removed = 0
        with open(os.path.join(outdir, "%s__%s.diff" % (fa, fb)), "w", encoding="utf-8", newline="\n") as out:
            out.write("# %s (%s) -> %s (%s)\n" % (fa, na, fb, nb))
            for a, b in pairs:
                if a is not None and b is not None and a["lines"] == b["lines"]:
                    same += 1
                    continue
                if a is None:
                    added += 1
                elif b is None:
                    removed += 1
                else:
                    changed += 1
                ha = "%s:%d" % (fa, a["first"]) if a else "absent in %s" % fa
                hb = "%s:%d" % (fb, b["first"]) if b else "absent in %s" % fb
                out.write("\n=== SECTION %s  |  heading at %s  ->  %s\n" % (label(b or a), ha, hb))
                out.writelines(l + "\n" for l in difflib.unified_diff(
                    a["lines"] if a else [], b["lines"] if b else [],
                    "%s/%s" % (fa, label(a or b)), "%s/%s" % (fb, label(b or a)), lineterm="", n=1))
        rows.append((fa, fb, same, changed, added, removed))
    with open(os.path.join(outdir, "counts.tsv"), "w", encoding="utf-8", newline="\n") as f:
        f.write("from\tto\tunchanged\tchanged\tadded\tremoved\n")
        for r in rows:
            f.write("\t".join(map(str, r)) + "\n")
    for r in rows:
        print("%s -> %s: unchanged %d, changed %d, added %d, removed %d" % r)


if __name__ == "__main__":
    main()
