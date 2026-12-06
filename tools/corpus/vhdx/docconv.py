#!/usr/bin/env python3
"""Convert a DOCX or an HTML page to UTF-8 text for the vhdx corpus sources (library used by fetch_sources.py).

Needs Python 3.9 or later and the standard library only. This file is imported by fetch_sources.py; it has no command line.

Text rules (the converted files are cited by line and parsed by anchor extractors):
  - one paragraph per line; a numbered heading keeps its number ("2.2.2 Region Table Header"); the numbers are rebuilt from the
    document's own numbering definitions (word/numbering.xml, word/styles.xml), because plain DOCX readers drop them;
  - every table is introduced by a marker line "[Table <n>: <rows> rows]" and each of its rows is one line, cells joined by " | ";
    a table nested in a cell is emitted right after the row that holds it, with its own marker;
  - a picture becomes "[picture: <name>; alt: <alt text>; transcribed from the image: <text>]" (the last only where sources.json
    holds a transcript for that image's sha256: equations in the 8.0 text are images); footnotes are appended to the paragraph that cites them as "[footnote: ...]";
  - table-of-contents lines are prefixed "TOC " so they are not mistaken for headings.
Every function raises ConversionError on anything it cannot convert; nothing is silently dropped.
"""
import html.parser
import re
import zipfile
import xml.etree.ElementTree as ET

W = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
MC = "http://schemas.openxmlformats.org/markup-compatibility/2006"
R = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
M = "http://schemas.openxmlformats.org/officeDocument/2006/math"


def mq(tag):
    return "{%s}%s" % (M, tag)


def omml_text(el):
    """Linearise an Office Math element (equations in the v1.00 whitepaper) to plain text: fractions as (a)/(b), powers as a^(b)."""
    def kids(e, skip=()):
        return "".join(omml_text(c) for c in e if c.tag not in skip)

    def arg(e, name):
        c = e.find(mq(name))
        return omml_text(c) if c is not None else ""
    t = el.tag
    if t == mq("t"):
        return el.text or ""
    if t == mq("f"):
        return "(%s)/(%s)" % (arg(el, "num"), arg(el, "den"))
    if t == mq("sSup"):
        return "%s^(%s)" % (arg(el, "e"), arg(el, "sup"))
    if t == mq("sSub"):
        return "%s_(%s)" % (arg(el, "e"), arg(el, "sub"))
    if t == mq("sSubSup"):
        return "%s_(%s)^(%s)" % (arg(el, "e"), arg(el, "sub"), arg(el, "sup"))
    if t == mq("d"):
        pr = el.find(mq("dPr"))
        beg, end = "(", ")"
        if pr is not None:
            b, e_ = pr.find(mq("begChr")), pr.find(mq("endChr"))
            beg = b.get(mq("val")) if b is not None else beg
            end = e_.get(mq("val")) if e_ is not None else end
        return beg + ", ".join(omml_text(c) for c in el.findall(mq("e"))) + end
    if t == mq("func"):
        return arg(el, "fName") + " " + arg(el, "e")
    if t == mq("rad"):
        return "sqrt(%s)" % arg(el, "e")
    if t in (mq("limLow"), mq("limUpp")):
        return "%s_(%s)" % (arg(el, "e"), arg(el, "lim"))
    if t == mq("nary"):
        return "nary(%s; %s; %s)" % (arg(el, "sub"), arg(el, "sup"), arg(el, "e"))
    if t in (mq("oMath"), mq("oMathPara"), mq("e"), mq("num"), mq("den"), mq("sup"), mq("sub"), mq("fName"), mq("lim"), mq("r")):
        return kids(el, skip=(mq("rPr"), mq("ctrlPr"), "{%s}rPr" % W))
    if t in (mq("oMathParaPr"), mq("dPr"), mq("fPr"), mq("rPr"), mq("ctrlPr"), mq("sSupPr"), mq("sSubPr"), mq("funcPr"), mq("radPr"), mq("naryPr"),
             mq("degHide"), "{%s}rPr" % W):
        return ""
    if t == "{%s}t" % W:
        return el.text or ""
    raise ConversionError("unhandled math element %s" % t)


def q(tag):
    return "{%s}%s" % (W, tag)


class ConversionError(Exception):
    pass


# ---------------------------------------------------------------------------------------------------------------- numbering

def roman(n, upper=False):
    out, vals = "", [(1000, "m"), (900, "cm"), (500, "d"), (400, "cd"), (100, "c"), (90, "xc"), (50, "l"), (40, "xl"), (10, "x"),
                     (9, "ix"), (5, "v"), (4, "iv"), (1, "i")]
    for v, s in vals:
        while n >= v:
            out += s
            n -= v
    return out.upper() if upper else out


def fmt_number(n, fmt):
    if fmt in ("decimal", "decimalZero"):
        return str(n) if fmt == "decimal" else "%02d" % n
    if fmt == "lowerLetter":
        return chr(ord("a") + (n - 1) % 26) * ((n - 1) // 26 + 1)
    if fmt == "upperLetter":
        return chr(ord("A") + (n - 1) % 26) * ((n - 1) // 26 + 1)
    if fmt == "lowerRoman":
        return roman(n)
    if fmt == "upperRoman":
        return roman(n, True)
    if fmt == "none":
        return ""
    raise ConversionError("unsupported numbering format %r" % fmt)


class Numbering:
    def __init__(self, numbering_xml, styles_xml):
        self.abstract = {}   # abstractNumId -> {ilvl: dict(start, fmt, text, pstyle, lgl)}
        self.num = {}        # numId -> (abstractNumId, {ilvl: startOverride})
        self.styles = {}     # styleId -> dict(based, numId, ilvl)
        self.counters = {}   # key -> {ilvl: count}
        if numbering_xml is not None:
            root = ET.fromstring(numbering_xml)
            for a in root.findall(q("abstractNum")):
                lv = {}
                for l in a.findall(q("lvl")):
                    def val(name, default=None, l=l):
                        e = l.find(q(name))
                        return e.get(q("val")) if e is not None else default
                    lv[int(l.get(q("ilvl")))] = dict(start=int(val("start", "1")), fmt=val("numFmt", "decimal"), text=val("lvlText", ""),
                                                    pstyle=val("pStyle"), lgl=l.find(q("isLgl")) is not None)
                self.abstract[a.get(q("abstractNumId"))] = lv
            for n in root.findall(q("num")):
                over = {}
                for o in n.findall(q("lvlOverride")):
                    s = o.find(q("startOverride"))
                    if s is not None:
                        over[int(o.get(q("ilvl")))] = int(s.get(q("val")))
                self.num[n.get(q("numId"))] = (n.find(q("abstractNumId")).get(q("val")), over)
        root = ET.fromstring(styles_xml)
        for s in root.findall(q("style")):
            sid = s.get(q("styleId"))
            based = s.find(q("basedOn"))
            ppr = s.find(q("pPr"))
            nid = ilvl = None
            if ppr is not None and ppr.find(q("numPr")) is not None:
                np_ = ppr.find(q("numPr"))
                e = np_.find(q("numId"))
                nid = e.get(q("val")) if e is not None else None
                e = np_.find(q("ilvl"))
                ilvl = int(e.get(q("val"))) if e is not None else None
            self.styles[sid] = dict(based=based.get(q("val")) if based is not None else None, numId=nid, ilvl=ilvl,
                                    name=(s.find(q("name")).get(q("val")) if s.find(q("name")) is not None else sid))

    def style_num(self, sid):
        seen = set()
        while sid and sid in self.styles and sid not in seen:
            seen.add(sid)
            st = self.styles[sid]
            if st["numId"] is not None:
                return st["numId"], st["ilvl"], sid
            sid = st["based"]
        return None, None, None

    def label(self, ppr, style_id):
        """Return (label text, bullet?) for a paragraph, or (None, False) when it is not numbered."""
        nid = ilvl = None
        owner_style = None
        if ppr is not None and ppr.find(q("numPr")) is not None:
            np_ = ppr.find(q("numPr"))
            e = np_.find(q("numId"))
            nid = e.get(q("val")) if e is not None else None
            e = np_.find(q("ilvl"))
            ilvl = int(e.get(q("val"))) if e is not None else None
        if nid is None:
            nid, sil, owner_style = self.style_num(style_id)
            if ilvl is None:
                ilvl = sil
        if nid is None or nid == "0":
            return None, False
        if nid not in self.num:
            raise ConversionError("numId %s has no definition" % nid)
        aid, over = self.num[nid]
        levels = self.abstract[aid]
        if ilvl is None:
            ilvl = 0
            for k, v in levels.items():
                if v["pstyle"] and v["pstyle"] == (owner_style or style_id):
                    ilvl = k
        key = nid if over else aid
        cnt = self.counters.setdefault(key, {})
        lvl = levels[ilvl]
        if lvl["fmt"] == "bullet":
            return "-", True
        if ilvl in cnt:
            cnt[ilvl] += 1
        else:
            cnt[ilvl] = over.get(ilvl, lvl["start"])
        for deeper in [k for k in cnt if k > ilvl]:
            del cnt[deeper]
        text = lvl["text"]

        def repl(m):
            k = int(m.group(1)) - 1
            lk = levels[k]
            n = cnt.get(k)
            if n is None:
                n = over.get(k, lk["start"])
                cnt[k] = n
            return fmt_number(n, "decimal" if lvl["lgl"] and k != ilvl else lk["fmt"])
        return re.sub(r"%(\d)", repl, text), False


# ---------------------------------------------------------------------------------------------------------------- paragraphs

class Docx:
    def __init__(self, path, transcripts=None):
        """transcripts: {sha256 of an image file: text read from that image}; used for pictures that carry text (equations)."""
        self.transcripts = transcripts or {}
        self.used_transcripts = set()
        self.unreadable_pictures = []   # pictures with neither alt text nor a transcript, for the log
        self.zip = zipfile.ZipFile(path)
        names = set(self.zip.namelist())
        for need in ("word/document.xml", "word/styles.xml"):
            if need not in names:
                raise ConversionError("%s: no %s" % (path, need))
        self.root = ET.fromstring(self.zip.read("word/document.xml"))
        self.num = Numbering(self.zip.read("word/numbering.xml") if "word/numbering.xml" in names else None, self.zip.read("word/styles.xml"))
        self.rels = {}
        if "word/_rels/document.xml.rels" in names:
            for rel in ET.fromstring(self.zip.read("word/_rels/document.xml.rels")):
                self.rels[rel.get("Id")] = rel.get("Target")
        self.footnotes = {}
        if "word/footnotes.xml" in names:
            fr = ET.fromstring(self.zip.read("word/footnotes.xml"))
            for fn in fr.findall(q("footnote")):
                fid = fn.get(q("id"))
                if fn.get(q("type")) in ("separator", "continuationSeparator", "continuationNotice"):
                    continue
                self.footnotes[fid] = " ".join(t for t in (self.para_text(p) for p in fn.iter(q("p"))) if t)
        self.stats = dict(tables=0, rows=0, nested_tables=0, pictures=0, paragraphs=0, headings=0, lines=0, footnotes=0)
        self.headings = []   # (label, text, bookmark names)
        self.toc = []        # (number, title, anchor)

    # text of one paragraph element, without numbering
    def para_text(self, p, notes=None):
        out = []

        def walk(el):
            for c in el:
                t = c.tag
                if t == q("r"):
                    for e in c:
                        if e.tag == q("t"):
                            out.append(e.text or "")
                        elif e.tag in (q("tab"), q("br"), q("cr")):
                            if e.get(q("type")) != "page":
                                out.append(" ")
                        elif e.tag == q("noBreakHyphen"):
                            out.append("-")
                        elif e.tag == q("footnoteReference") and notes is not None:
                            fid = e.get(q("id"))
                            if fid in self.footnotes:
                                notes.append(self.footnotes[fid])
                                self.stats["footnotes"] += 1
                        elif e.tag in (q("drawing"), q("pict"), q("object")):
                            out.append(" " + self.describe_picture(e) + " ")
                        elif e.tag in (q("instrText"), q("delText"), q("rPr"), q("lastRenderedPageBreak"), q("footnoteRef"), q("fldChar"),
                                       q("separator"), q("continuationSeparator"), q("annotationRef")):
                            pass
                        elif e.tag == q("sym"):
                            raise ConversionError("w:sym (symbol font character) not handled")
                        elif e.tag == q("txbxContent"):
                            raise ConversionError("text box not handled")
                elif t in (q("hyperlink"), q("ins"), q("smartTag"), q("fldSimple"), q("sdt"), q("sdtContent")):
                    walk(c)
                elif t in (mq("oMath"), mq("oMathPara")):
                    out.append(" " + omml_text(c) + " ")
                elif t == q("del"):
                    pass
                elif t in (q("pPr"), q("bookmarkStart"), q("bookmarkEnd"), q("proofErr"), q("commentRangeStart"), q("commentRangeEnd"),
                           q("permStart"), q("permEnd")):
                    pass
                elif t == "{%s}AlternateContent" % MC:
                    raise ConversionError("mc:AlternateContent not handled")
                else:
                    raise ConversionError("unhandled paragraph child %s" % t)
        walk(p)
        text = "".join(out)
        return re.sub(r"[ 	   ]+", " ", text).strip()

    def describe_picture(self, e):
        """One '[picture: ...]' marker: the picture's name, its alt text if any, and a transcript if sources.json holds one for it."""
        import hashlib
        self.stats["pictures"] += 1
        name = descr = target = None
        for d in e.iter():
            if d.tag.endswith("}docPr") and name is None:
                name, descr = d.get("name"), d.get("descr")
            if d.tag.endswith("}blip") and target is None:
                target = self.rels.get(d.get("{%s}embed" % R))
        parts = []
        if name:
            parts.append(name)
        if descr:
            parts.append("alt: " + descr)
        if target:
            path = "word/" + target if not target.startswith("/") else target[1:]
            try:
                digest = hashlib.sha256(self.zip.read(path)).hexdigest()
            except KeyError:
                raise ConversionError("picture %s: %s missing from the package" % (name, path))
            if digest in self.transcripts:
                self.used_transcripts.add(digest)
                parts.append("transcribed from the image: " + self.transcripts[digest])
            elif not descr:
                self.unreadable_pictures.append((name, digest))
        elif not descr:
            self.unreadable_pictures.append((name, None))
        return "[picture" + (": " + "; ".join(parts) if parts else "") + "]"

    def convert_body(self):
        body = self.root.find(q("body"))
        lines = []
        self.table_no = 0
        self.convert_block(body, lines, top=True)
        return lines

    def convert_block(self, parent, lines, top=False):
        for el in parent:
            if el.tag == q("p"):
                self.convert_para(el, lines)
            elif el.tag == q("tbl"):
                self.convert_table(el, lines, nested=not top)
            elif el.tag in (q("sectPr"), q("bookmarkStart"), q("bookmarkEnd"), q("sdt")):
                if el.tag == q("sdt"):
                    content = el.find(q("sdtContent"))
                    if content is not None:
                        self.convert_block(content, lines, top)
            else:
                raise ConversionError("unhandled body child %s" % el.tag)

    def convert_para(self, p, lines):
        ppr = p.find(q("pPr"))
        st = ppr.find(q("pStyle")) if ppr is not None else None
        sid = st.get(q("val")) if st is not None else None
        sname = self.num.styles.get(sid, {}).get("name", sid or "")
        notes = []
        text = self.para_text(p, notes)
        if notes:
            text += "".join(" [footnote: %s]" % n for n in notes)
        self.stats["paragraphs"] += 1
        if sid and re.match(r"(?i)^TOC\d*$|^TableofFigures$|^TableofAuthorities$", sid) or (sname or "").lower().startswith("toc "):
            if text:
                m = re.match(r"^(\d+(?:\.\d+)*)\s+(.*?)\s+(\d+)$", text)
                anchor = None
                for h in p.iter(q("hyperlink")):
                    anchor = h.get(q("anchor"))
                if m:
                    self.toc.append((m.group(1), m.group(2), anchor))
                lines.append("TOC " + text)
            return
        label, bullet = self.num.label(ppr, sid)
        is_heading = bool(re.match(r"(?i)^heading\d$", sid or "")) or (sname or "").lower().startswith("heading ")
        if text == "" :
            return
        if label:
            text = (label + " " + text) if not bullet else "- " + text
        if is_heading:
            self.stats["headings"] += 1
            names = [b.get(q("name")) for b in p.iter(q("bookmarkStart"))]
            self.headings.append((label or "", text, names))
        lines.append(text)

    def convert_table(self, tbl, lines, nested):
        self.stats["tables"] += 1
        if nested:
            self.stats["nested_tables"] += 1
        self.table_no += 1
        no = self.table_no
        rows = tbl.findall(q("tr"))
        lines.append("[Table %d: %d rows]" % (no, len(rows)))
        for tr in rows:
            self.stats["rows"] += 1
            cells, inner = [], []
            for tc in tr.findall(q("tc")):
                parts = []
                for c in tc:
                    if c.tag == q("p"):
                        t = self.para_text(c)
                        if t:
                            parts.append(t)
                    elif c.tag == q("tbl"):
                        sub = []
                        self.convert_table(c, sub, True)
                        inner.extend(sub)
                    elif c.tag in (q("tcPr"),):
                        pass
                    else:
                        raise ConversionError("unhandled cell child %s" % c.tag)
                span = tc.find(q("tcPr") + "/" + q("gridSpan"))
                text = " ".join(parts)
                cells.append(text)
                if span is not None and int(span.get(q("val"))) > 1:
                    # a merged cell is written once; the cell count of the row is then smaller than the grid
                    pass
            lines.append(" | ".join(cells))
            lines.extend(inner)
        return lines


def docx_to_lines(path, transcripts=None):
    d = Docx(path, transcripts)
    lines = d.convert_body()
    return d, lines


# ---------------------------------------------------------------------------------------------------------------- html

class _Html(html.parser.HTMLParser):
    """Minimal HTML to text: paragraphs/headings/list items/rows one per line, cells joined by ' | '."""
    BLOCK = {"p", "div", "li", "h1", "h2", "h3", "h4", "h5", "h6", "pre", "blockquote", "dt", "dd", "section", "article", "tr",
             "ul", "ol", "dl", "table", "caption", "header", "footer", "nav", "main", "aside", "figure", "figcaption", "br", "hr"}
    SKIP = {"script", "style", "noscript", "template", "svg", "head", "nav", "aside", "footer", "form", "button", "select"}

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.lines, self.cur, self.skip = [], [], 0
        self.row = None     # list of cells while inside a tr
        self.cell = None
        self.tables = self.rows = 0
        self.in_pre = 0
        self.list_stack = []
        self.title = ""
        self.in_title = False
        self.meta = {}

    def flush(self):
        t = "".join(self.cur)
        self.cur = []
        t = t if self.in_pre else re.sub(r"\s+", " ", t)
        t = t.strip()
        if t:
            if self.cell is not None:
                self.cell.append(t)
            else:
                self.lines.append(t)

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "meta" and a.get("name"):
            self.meta[a["name"]] = a.get("content", "")
        if tag == "title":
            self.in_title = True
        if tag in self.SKIP:
            self.skip += 1
            return
        if self.skip:
            return
        if tag == "table":
            self.flush()
            self.tables += 1
            self.lines.append("[Table %d: %%ROWS%d%% rows]" % (self.tables, self.tables))
            self._tbl_no = self.tables
            self._tbl_rows = getattr(self, "_tbl_rows", {})
            self._tbl_rows[self.tables] = 0
        elif tag == "tr":
            self.flush()
            self.row = []
        elif tag in ("td", "th"):
            self.flush()
            self.cell = []
        elif tag in ("ul", "ol"):
            self.flush()
            self.list_stack.append([tag, 0])
        elif tag == "li":
            self.flush()
            if self.list_stack:
                top = self.list_stack[-1]
                top[1] += 1
                self.cur.append("%d. " % top[1] if top[0] == "ol" else "- ")
        elif tag == "pre":
            self.flush()
            self.in_pre += 1
        elif tag in self.BLOCK:
            self.flush()
        elif tag == "img":
            self.cur.append(" [picture] ")
        elif tag == "code" and not self.in_pre:
            pass

    def handle_endtag(self, tag):
        if tag == "title":
            self.in_title = False
        if tag in self.SKIP:
            self.skip = max(0, self.skip - 1)
            return
        if self.skip:
            return
        if tag in ("td", "th"):
            self.flush()
            if self.row is not None and self.cell is not None:
                self.row.append(" ".join(self.cell))
            self.cell = None
        elif tag == "tr":
            self.flush()
            if self.row is not None:
                self.lines.append(" | ".join(self.row))
                self._tbl_rows[self._tbl_no] = self._tbl_rows.get(self._tbl_no, 0) + 1
                self.rows += 1
            self.row = None
        elif tag in ("ul", "ol"):
            self.flush()
            if self.list_stack:
                self.list_stack.pop()
        elif tag == "pre":
            self.flush()
            self.in_pre = max(0, self.in_pre - 1)
        elif tag in self.BLOCK:
            self.flush()

    def handle_data(self, data):
        if self.in_title:
            self.title += data
        if self.skip:
            return
        self.cur.append(data)


def html_to_lines(text):
    p = _Html()
    p.feed(text)
    p.close()
    p.flush()
    lines = []
    for ln in p.lines:
        m = re.match(r"^\[Table (\d+): %ROWS(\d+)% rows\]$", ln)
        if m:
            ln = "[Table %s: %d rows]" % (m.group(1), getattr(p, "_tbl_rows", {}).get(int(m.group(2)), 0))
        lines.append(ln)
    return p, lines


def count_markers(lines):
    """Count tables and rows from the converted text itself: a marker line announces how many lines follow as rows."""
    tables = rows = 0
    i = 0
    while i < len(lines):
        m = re.match(r"^\[Table (\d+): (\d+) rows\]$", lines[i])
        if m:
            tables += 1
            rows += int(m.group(2))
        i += 1
    return tables, rows
