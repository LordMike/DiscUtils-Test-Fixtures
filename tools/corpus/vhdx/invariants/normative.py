#!/usr/bin/env python3
"""Anchor list ../invariants/normative-statements for VHDX (MS-VHDX sections 2 and 5).

Run:   python tools/corpus/vhdx/invariants/normative.py [--src DIR] [--at-version V] [--out FILE]
Needs: Python 3.8+, the document text at <src>/ms-vhdx/<version>/ms-vhdx.txt (default src:
       $CORPUS_SRC or ~/.cache/corpus-src; default version: the newest ms-vhdx revision in
       catalog/vhdx/sources.json; default out: catalog/vhdx/invariants/normative-statements.tsv).
Writes one row per sentence in section 2 (Structures) and section 5 (Appendix A) that contains a
normative keyword, plus one row per product-behavior note <n>.  Columns:
  section, keyword, sentence, structure_or_field, ref, how
  section: the section the sentence is in (notes: 5, the section they annotate is in structure_or_field).
  keyword: the keyword text as written (MUST NOT, must, cannot, ...); several in one sentence are
           joined with '+'; 'note <n>' for a product-behavior note.
  how:     'parsed' when the structure_or_field comes from a "Name (N bytes):" field entry, a
           table cell or a note's "Section x.y" tag; 'text-only' for prose (field = heading title).
Exits non-zero when a section, a table or a note is missing, or the self-check fails.
"""
import argparse, json, os, re, sys

KW = re.compile(r"\b(MUST NOT|MUST|SHOULD NOT|SHOULD|MAY|must not|must|should not|should|cannot|can only|is required|are required)\b", re.I)
# lowercase 'may' is not normative; MAY only in capitals.  Mixed case such as 'MUST not' is kept.
def keywords(text):
    out = []
    for m in KW.finditer(text):
        t = m.group(1)
        if t.lower() == "may" and t != "MAY":
            continue
        out.append(t)
    return out

HEAD = re.compile(r"^(\d+(?:\.\d+)*) ([A-Z][^|]*)$")
NOTE = re.compile(r"^<(\d+)> Section (\d+(?:\.\d+)*): (.*)$")
TABLE = re.compile(r"^\[Table (\d+): (\d+) rows?\]$")
FIELD = re.compile(r"^([A-Za-z][A-Za-z0-9 /]*?) \((?:\d+(?:\.\d+)? (?:bytes|bits|byte|bit)|[^)]*)\): ")
ABBR = re.compile(r"\b(e\.g|i\.e|etc|vs|No)\.$")

def die(msg):
    print("normative.py: ERROR: " + msg, file=sys.stderr)
    sys.exit(2)

def split_sentences(line):
    parts, cur = [], 0
    for m in re.finditer(r"[.!?;]\s+(?=[A-Z(\[<\"0-9])|:\s*$", line):
        end = m.end()
        pre = line[cur:m.start() + 1]
        if ABBR.search(pre) or m.group(0).startswith(";"):
            continue
        if re.match(r"^\d+\.$", pre.strip()):  # list marker "1."
            continue
        parts.append(line[cur:m.start() + 1].strip())
        cur = end
    rest = line[cur:].strip()
    if rest:
        parts.append(rest)
    return parts

def load(src, ver):
    path = os.path.join(src, "ms-vhdx", ver, "ms-vhdx.txt")
    if not os.path.isfile(path):
        die("missing document text: " + path)
    with open(path, encoding="utf-8") as f:
        return path, f.read().split("\n")

def sections(lines):
    """Return {top-level number: (first line idx, last line idx exclusive)} for 2..6 and heading list."""
    heads = []
    for i, l in enumerate(lines):
        if " | " in l or l.endswith("."):
            continue
        m = HEAD.match(l)
        if m and not re.match(r"^(MB|KB|GB|bytes?)\b", m.group(2)):
            heads.append((i, m.group(1), m.group(2)))
    top = {}
    for i, n, t in heads:
        if "." not in n and n not in top:
            top[n] = i
    for n in ("2", "3", "5", "6"):
        if n not in top:
            die("expected top-level section %s not found" % n)
    if not (top["2"] < top["3"] <= top["5"] < top["6"]):
        die("sections 2/3/5/6 out of order")
    return heads, top

def extract(lines):
    heads, top = sections(lines)
    hmap = {i: (n, t) for i, n, t in heads}
    rows, tables, table_checks = [], [], []
    ranges = [(top["2"], top["3"]), (top["5"], top["6"])]
    notes_seen = []
    for lo, hi in ranges:
        sec, title = None, None
        i = lo
        intable = 0
        while i < hi:
            l = lines[i]
            ln = i + 1
            if i in hmap:
                sec, title = hmap[i]
                i += 1
                continue
            tm = TABLE.match(l)
            if tm:
                tables.append((int(tm.group(1)), int(tm.group(2)), ln))
                intable = int(tm.group(2))
                i += 1
                continue
            if intable:
                intable -= 1
                if " | " in l:
                    cells = [c.strip() for c in l.split(" | ")]
                else:
                    cells = [l.strip()]
                for ci, c in enumerate(cells):
                    kws = keywords(c)
                    if kws:
                        rows.append((sec, "+".join(kws), c, "%s (table cell)" % title, ln, "parsed"))
                i += 1
                continue
            nm = NOTE.match(l)
            if nm:
                n, tsec, body = nm.groups()
                notes_seen.append(int(n))
                rows.append(("5", "note <%s>" % n, l, "Section " + tsec, ln, "parsed"))
                i += 1
                continue
            if sec == "5" or (sec and sec.startswith("5.")):
                pass
            fm = FIELD.match(l)
            field = None
            how = "text-only"
            if fm:
                field = "%s.%s" % (title, fm.group(1).strip())
                how = "parsed"
            else:
                field = title
            # an inline picture marker (with its transcription) is not part of the sentence
            for s in split_sentences(re.sub(r"\[picture: [^\]]*\]\s*", "", l)):
                kws = keywords(s)
                if kws:
                    rows.append((sec, "+".join(kws), s, field, ln, how))
            i += 1
    return rows, tables, notes_seen, ranges

def selfcheck(lines, rows, tables, notes_seen, ranges, ver):
    errs = []
    # 1. keyword occurrences by a plain regex over the same line ranges (independent of sentence
    #    splitting) against the keyword occurrences in the rows.  Note rows count their own text.
    plain = re.compile(r"MUST NOT|MUST|SHOULD NOT|SHOULD|MAY|must not|must|should not|should|cannot|can only|is required|are required", re.I)
    total_plain = 0
    line_has = set()
    for lo, hi in ranges:
        for i in range(lo, hi):
            for m in plain.finditer(lines[i]):
                if m.group(0).lower() == "may" and m.group(0) != "MAY":
                    continue
                total_plain += 1
                line_has.add(i + 1)
    total_rows = 0
    note_kw = 0
    for sec, kw, sent, fld, ref, how in rows:
        n = len([m for m in plain.finditer(sent) if not (m.group(0).lower() == "may" and m.group(0) != "MAY")])
        total_rows += n
    # a note line with keywords is one row; a note line's keywords are counted once in both totals
    if total_plain != total_rows:
        errs.append("keyword occurrences: plain regex %d, in rows %d" % (total_plain, total_rows))
    row_lines = {r[4] for r in rows}
    missing = sorted(line_has - row_lines)
    if missing:
        errs.append("lines with keywords but no row: %s" % missing)
    # 2. tables: each [Table N: R rows] header is followed by R lines before the next heading/table
    for n, r, ln in tables:
        block = lines[ln:ln + r]
        if len(block) != r or any(TABLE.match(b) or (HEAD.match(b) and " | " not in b and not b.endswith(".") and len(b) < 60 and b[0].isdigit() and "." in b.split(" ")[0]) for b in block):
            errs.append("table %d at line %d does not have %d row lines" % (n, ln, r))
    # 3. notes: every <n> marker cited in section 2 text has a note, notes are numbered 1..N without gaps
    cited = set()
    lo, hi = ranges[0]
    for i in range(lo, hi):
        cited.update(int(x) for x in re.findall(r"<(\d+)>", lines[i]))
    if sorted(set(notes_seen)) != list(range(1, len(notes_seen) + 1)) or len(set(notes_seen)) != len(notes_seen):
        errs.append("notes not numbered 1..N: %s" % notes_seen)
    if cited - set(notes_seen):
        errs.append("markers without a note: %s" % sorted(cited - set(notes_seen)))
    if set(notes_seen) - cited:
        errs.append("notes never cited in section 2: %s" % sorted(set(notes_seen) - cited))
    nrows = len([r for r in rows if r[1].startswith("note <")])
    if nrows != len(notes_seen):
        errs.append("note rows %d != notes %d" % (nrows, len(notes_seen)))
    return errs, total_plain

def default_version(repo):
    with open(os.path.join(repo, "catalog", "vhdx", "sources.json"), encoding="utf-8") as f:
        d = json.load(f)
    for s in d["sources"]:
        if s["name"] == "ms-vhdx":
            # the newest published revision: revisions are listed oldest first, errata are not revisions of the text
            revs = [r["version"] for r in s["revisions"] if r.get("kind") != "errata"]
            if not revs:
                die("ms-vhdx in sources.json has no revisions")
            return revs[-1]
    die("no ms-vhdx in sources.json")

def main():
    repo = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..", ".."))
    ap = argparse.ArgumentParser()
    ap.add_argument("--src", default=os.path.join(os.environ.get("CORPUS_SRC") or os.path.join(os.path.expanduser("~"), ".cache", "corpus-src")))
    ap.add_argument("--at-version", default=None)
    ap.add_argument("--out", default=os.path.join(repo, "catalog", "vhdx", "invariants", "normative-statements.tsv"))
    a = ap.parse_args()
    ver = a.at_version or default_version(repo)
    path, lines = load(a.src, ver)
    rows, tables, notes_seen, ranges = extract(lines)
    errs, total = selfcheck(lines, rows, tables, notes_seen, ranges, ver)
    if not rows:
        errs.append("no rows extracted")
    if errs:
        for e in errs:
            print("normative.py: SELF-CHECK FAILED: " + e, file=sys.stderr)
        sys.exit(1)
    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    with open(a.out, "w", encoding="utf-8", newline="\n") as f:
        f.write("section\tkeyword\tsentence\tstructure_or_field\tref\thow\n")
        for sec, kw, sent, fld, ln, how in rows:
            f.write("\t".join([sec, kw, sent.replace("\t", " "), fld, "ms-vhdx.txt:%d" % ln, how]) + "\n")
    print("ms-vhdx %s: %d rows (%d keyword occurrences, %d notes, %d tables) -> %s" % (ver, len(rows), total, len(notes_seen), len(tables), a.out))

if __name__ == "__main__":
    main()
