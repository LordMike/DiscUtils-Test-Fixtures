#!/usr/bin/env python3
"""Anchor list `tool-options` for the vhdx corpus: the documented options of every program that
creates or changes a VHDX, extracted from the fetched documentation (never retyped).

Run (from any shell; needs Python 3.8+, no packages):
    PYTHONUTF8=1 python tools/corpus/vhdx/anchors/tool_options.py [--src DIR] [--repo DIR] [--version V] [--out FILE]

  --src         source cache root (default: $CORPUS_SRC or ~/.cache/corpus-src). Needs the folders
                learn-snapshots/<version>, win32/<commit>, windowsserverdocs/<commit>, as named in
                catalog/vhdx/sources.json.
  --repo        repository root (default: two levels above tools/corpus/vhdx/anchors... found by
                walking up from this script until catalog/vhdx/sources.json exists).
  --version     (aliases --at-version, --at-tag) version of the learn-snapshots document set (default: the version in sources.json).
                The documents here are pinned once (git commits and one dated snapshot set); they do
                not follow the MS-VHDX revisions, so any other value exits non-zero (4).
  --out         TSV to write (default: <repo>/.corpus-work/vhdx/lists/recipe/tool-options.tsv).

Output: a TSV with a header row; one row per option. Columns: item, group, value, key, ref, how, notes
  item         the option
  group        `<tool> <command_or_method>`
  value        value_type_or_values
  key          item|group|value
  how          `parsed` (from a syntax block, parameter table or MOF member) or `text-only` (regex on prose)
  ref          <source>:<file>:<line>; source is learn-snapshots, win32 or windowsserverdocs (from sources.json)
  notes        default, source version, parameter sets and the page's own words, as `name: text` parts
This is a recipe list (lists/recipe/): build vocabulary, never mapped.
No quoting is used; tabs and newlines inside cells are replaced by spaces.

Exit codes: 0 ok; 2 self-check failed; 3 an expected file/section/table is missing or unparsable;
4 --at-version not applicable. Nothing is printed in place of an error.
"""
import argparse
import json
import os
import re
import sys

COLS = ["tool", "command_or_method", "option", "value_type_or_values", "default_if_stated",
        "ref", "how", "source_kind", "parameter_sets", "doc_text"]


OUT_COLS = ["item", "group", "value", "key", "ref", "how", "notes"]


class Fail(Exception):
    def __init__(self, code, msg):
        super().__init__(msg)
        self.code = code


def missing(msg):
    raise Fail(3, msg)


def clean(s):
    return re.sub(r"[\t\r\n]+", " ", str(s)).strip()


def read_lines(path):
    if not os.path.isfile(path):
        missing("missing file: " + path)
    with open(path, encoding="utf-8", newline="") as f:
        return f.read().replace("\r\n", "\n").replace("\r", "\n").split("\n")


class Src:
    """One document tree with a way to name its files in `ref` and `source_kind`."""

    def __init__(self, root, name, commit_or_version, kind):
        self.root = os.path.join(root, name, commit_or_version)
        self.name = name
        self.at = commit_or_version
        self.kind = kind
        if not os.path.isdir(self.root):
            missing("missing source folder: " + self.root)

    def lines(self, rel):
        return read_lines(os.path.join(self.root, rel))

    @property
    def source_kind(self):
        if self.kind == "snapshot":
            return "learn-snapshot@" + self.at
        return "git:%s@%s" % (self.name, self.at[:12])


ROWS = []


def add(tool, command, option, value, default, src, relfile, line, how, sets="", doc=""):
    ROWS.append({
        "tool": tool, "command_or_method": command, "option": option,
        "value_type_or_values": value, "default_if_stated": default,
        "ref": "%s:%d" % (relfile, line), "how": how, "source_kind": src.source_kind,
        "parameter_sets": sets, "doc_text": doc[:400]})


def default_sentences(text):
    """Sentences of `text` that contain the word 'default' (the page's own words)."""
    flat = re.sub(r"\s+", " ", text)
    parts = re.split(r"(?<=[.!?])\s+", flat)
    return [p for p in parts if re.search(r"\bdefault\b", p, re.I)]


def prose_default(text, fallback):
    s = default_sentences(text)
    return ("prose: " + " ".join(s)) if s else fallback


# ---------------------------------------------------------------- PowerShell cmdlet pages

SET_RE = re.compile(r"\s*\(.*\)\s*$")


def parse_cmdlet(src, relfile, tool, checks):
    L = src.lines(relfile)
    title = L[0]
    m = re.match(r"Title:\s*([A-Za-z]+-[A-Za-z]+)\b", title)
    if not m:
        missing("%s: no cmdlet title on line 1" % relfile)
    cmd = m.group(1)

    def find(exact, start=0):
        for i in range(start, len(L)):
            if L[i] == exact:
                return i
        missing("%s: no line '%s' after line %d" % (relfile, exact, start + 1))

    sep = find("----")
    syn = find("Syntax", sep)
    desc = find("Description", syn)
    # syntax block: parameter set headings, the cmdlet name, indented parameter lines
    sets = {}       # set -> list of option names
    syn_opts = {}   # option -> type seen in syntax
    cur = None
    for i in range(syn + 1, desc):
        ln = L[i]
        if not ln.strip():
            continue
        if ln.startswith(" "):
            pm = re.match(r"^\s+\[*-([A-Za-z]+)\]?\s*(?:<([^>]+)>)?", ln)
            if pm:
                if cur is None:
                    missing("%s:%d: parameter before a parameter set heading" % (relfile, i + 1))
                sets[cur].append(pm.group(1))
                syn_opts.setdefault(pm.group(1), pm.group(2) or "SwitchParameter")
            elif "<CommonParameters>" not in ln:
                missing("%s:%d: unparsable syntax line %r" % (relfile, i + 1, ln))
        elif ln.strip() == cmd:
            continue
        else:
            cur = SET_RE.sub("", ln.strip())
            sets[cur] = []
    if not sets:
        missing("%s: empty syntax block" % relfile)
    # parameters section
    ps = find("Parameters", desc)
    pe = find("CommonParameters", ps)
    heads = [i for i in range(ps + 1, pe) if re.match(r"^-[A-Za-z]+$", L[i])]
    if not heads:
        missing("%s: no parameter headings" % relfile)
    n_prop_tables = sum(1 for i in range(ps + 1, pe) if L[i] == "Parameter properties")
    heads.append(pe)
    doc_opts = {}
    n_rows = 0
    for k in range(len(heads) - 1):
        a, b = heads[k], heads[k + 1]
        name = L[a][1:]
        try:
            pp = next(i for i in range(a, b) if L[i] == "Parameter properties")
            pset = next(i for i in range(pp, b) if L[i] == "Parameter sets")
        except StopIteration:
            missing("%s:%d: -%s lacks 'Parameter properties' or 'Parameter sets'" % (relfile, a + 1, name))
        desc_text = " ".join(x for x in L[a + 1:pp] if x.strip())
        kv = {}
        for i in range(pp + 1, pset):
            if L[i].startswith("[Table"):
                continue
            km = re.match(r"^([A-Za-z ]+):\s*\|\s*(.*)$", L[i])
            if not km:
                missing("%s:%d: unparsable property line %r" % (relfile, i + 1, L[i]))
            kv[km.group(1)] = km.group(2).strip()
        if "Type" not in kv or "Default value" not in kv:
            missing("%s:%d: -%s lacks Type or Default value" % (relfile, a + 1, name))
        psets = []   # (set, mandatory)
        i = pset + 1
        curset = None
        while i < b:
            ln = L[i]
            if ln.startswith("[Table"):
                pass
            elif re.match(r"^(Position|Value from[a-z ]*|Mandatory|Supports wildcards|DontShow|Aliases):", ln):
                if ln.startswith("Mandatory:"):
                    psets[-1] = (psets[-1][0], ln.split("|", 1)[1].strip() == "True")
            elif ln.strip():
                psets.append((SET_RE.sub("", ln.strip()) if ln.strip() != "(All)" else "(All)", False))
            i += 1
        doc_opts[name] = {"line": a + 1, "kv": kv, "desc": desc_text, "psets": psets}
        n_rows += 1
    # ---- second count: syntax names vs parameter headings, tables, and set membership
    syn_names = set(syn_opts)
    doc_names = set(doc_opts)
    if syn_names != doc_names:
        checks.append("%s: syntax-only %s; parameters-only %s" % (
            relfile, sorted(syn_names - doc_names), sorted(doc_names - syn_names)))
    if n_prop_tables != len(doc_opts):
        checks.append("%s: %d 'Parameter properties' tables vs %d headings" % (relfile, n_prop_tables, len(doc_opts)))
    incons = []
    for name, d in doc_opts.items():
        in_sets = sorted(s for s, opts in sets.items() if name in opts)
        tbl = [s for s, _ in d["psets"]]
        exp = sorted(sets) if tbl == ["(All)"] else sorted(tbl)
        if in_sets != exp:
            incons.append((cmd, name, tuple(in_sets), tuple(exp)))
    # rows: one per option; sets from the syntax block, mandatory flags from the tables
    for name in sorted(doc_opts, key=lambda n: doc_opts[n]["line"]):
        d = doc_opts[name]
        kv = d["kv"]
        val = kv["Type"]
        if "Accepted values" in kv:
            val += " {" + "|".join(x.strip() for x in kv["Accepted values"].split(",")) + "}"
        dflt = kv["Default value"]
        dflt = dflt if dflt != "None" else prose_default(d["desc"], "None")
        if kv["Default value"] != "None":
            ps_ = default_sentences(d["desc"])
            if ps_:
                dflt += "; prose: " + " ".join(ps_)
        mand = {s for s, m in d["psets"] if m}
        in_sets = [s for s, opts in sets.items() if name in opts]
        sets_txt = ";".join(s + ("[mandatory]" if (s in mand or (d["psets"] == [("(All)", True)])) else "")
                            for s in in_sets)
        first = d["desc"].split(". ")[0] if d["desc"] else ""
        add(tool, cmd, "-" + name, val, dflt, src, relfile, d["line"], "parsed", sets_txt, first)
    return cmd, len(doc_opts), incons


# Documented inconsistencies between a page's syntax block and its own parameter tables, found by
# the first run and read in the page text; the self-check fails when the set of them changes.
KNOWN_SET_INCONSISTENCIES = {
    ("New-VHD", "SizeBytes"),   # syntax lists it in Differencing; its table lists only Dynamic/Fixed sets
    ("New-VHD", "Dynamic"),     # syntax lists it in DynamicWithSource; its table lists only DynamicWithoutSource
}


# ---------------------------------------------------------------- diskpart (markdown pages)

def parse_md_params(src, relfile):
    """Return (syntax_lines[(line, text)], rows[(line, name_cell, desc)]) from a diskpart page."""
    L = src.lines(relfile)
    try:
        s = next(i for i, x in enumerate(L) if x.strip() == "## Syntax")
    except StopIteration:
        missing("%s: no '## Syntax'" % relfile)
    fence = [i for i in range(s, len(L)) if L[i].strip().startswith("```")]
    if len(fence) < 2:
        missing("%s: no syntax code block" % relfile)
    syn = [(i + 1, L[i].strip()) for i in range(fence[0] + 1, fence[1]) if L[i].strip()]
    rows = []
    hdr = next((i for i in range(fence[1], len(L)) if re.match(r"^\s*\|\s*Parameter\s*\|", L[i])), None)
    if hdr is not None:
        j = hdr + 2
        while j < len(L) and L[j].strip().startswith("|"):
            cells = [c.strip() for c in re.split(r"(?<!\\)\|", L[j].strip().strip("|"), maxsplit=1)]
            if len(cells) != 2:
                missing("%s:%d: unparsable table row" % (relfile, j + 1))
            rows.append((j + 1, cells[0], cells[1]))
            j += 1
    return syn, rows


def diskpart_tokens(syntax_line, command_words):
    """Option tokens of a diskpart syntax line, after the command words."""
    rest = syntax_line
    for w in command_words:
        rest = re.sub(r"^\s*" + re.escape(w) + r"\b", "", rest, count=1)
    toks = re.findall(r"[A-Za-z][A-Za-z]*(?:=<[^>]+>)?", rest)
    return toks


def do_diskpart(wsd, checks):
    base = "WindowsServerDocs/administration/windows-commands/"
    pages = [("attach-vdisk.md", ["attach", "vdisk"]), ("compact-vdisk.md", ["compact", "vdisk"]),
             ("detach-vdisk.md", ["detach", "vdisk"]), ("expand-vdisk.md", ["expand", "vdisk"]),
             ("merge-vdisk.md", ["merge", "vdisk"]), ("select-vdisk.md", ["select", "vdisk"]),
             ("detail-vdisk.md", ["detail", "vdisk"]), ("list.md", ["list"])]
    for fname, words in pages:
        rel = base + fname
        syn, rows = parse_md_params(wsd, rel)
        cmd = " ".join(words)
        if len(syn) != 1:
            missing("%s: expected one syntax line, found %d" % (rel, len(syn)))
        sline, stext = syn[0]
        toks = diskpart_tokens(stext, words)
        names = []
        rowinfo = {}
        for ln, cell, desc in rows:
            c = cell.replace("`", "")
            nm = re.match(r"^([A-Za-z]+)(?:=(.*))?$", c)
            if not nm:
                missing("%s:%d: unparsable parameter cell %r" % (rel, ln, cell))
            names.append(nm.group(1))
            rowinfo[nm.group(1)] = (ln, nm.group(2), desc)
        # second count: syntax-line tokens against parameter-table rows
        tnames = [t.split("=")[0] for t in toks]
        if sorted(tnames) != sorted(names):
            checks.append("%s: syntax tokens %s vs table rows %s" % (rel, sorted(tnames), sorted(names)))
        if not toks and not rows:
            add("diskpart", cmd, "(no options)", "(none)", "not stated", wsd, rel, sline, "parsed", "",
                "syntax line: " + stext)
            continue
        for t in toks:
            nm, _, v = t.partition("=")
            ln, val, desc = rowinfo.get(nm, (sline, None, ""))
            value = val if val else ("<" + v.strip("<>") + ">" if v else "(keyword)")
            if list_like(words):
                value = "(keyword, one of: " + "|".join(tnames) + ")"
            ds = default_sentences(desc)
            dflt = ("prose: " + " ".join(ds)) if ds else "not stated"
            add("diskpart", cmd, nm, value, dflt, wsd, rel, ln, "parsed", "",
                re.sub(r"<[^>]+>", " ", desc).replace("`", "").strip().split(". ")[0] if desc else "syntax line: " + stext)
    # create: the documented syntax has no vdisk form
    rel = base + "create.md"
    syn, rows = parse_md_params(wsd, rel)
    if any("vdisk" in t.lower() for _, t in syn) or any("vdisk" in c.lower() for _, c, _ in rows):
        checks.append("create.md now documents vdisk; extend the script")
    # diskpart.md: the vdisk commands in the interpreter's command table
    rel = base + "diskpart.md"
    L = wsd.lines(rel)
    sel = []
    for i, ln in enumerate(L):
        if ln.startswith("| [") and re.search(r"vdisk|virtual hard disk|\bVHD\b", ln, re.I):
            m = re.match(r"^\|\s*\[([^\]]+)\]\(([^)]+)\)\s*\|\s*(.*?)\s*\|\s*$", ln)
            if not m:
                missing("%s:%d: unparsable command row" % (rel, i + 1))
            sel.append((i + 1, m.group(1), m.group(3)))
    n_raw = sum(1 for ln in L if ln.startswith("| [") and re.search(r"vdisk|virtual hard disk|\bVHD\b", ln, re.I))
    if len(sel) != n_raw or not sel:
        checks.append("diskpart.md: %d selected rows vs %d raw matching lines" % (len(sel), n_raw))
    for ln, name, desc in sel:
        add("diskpart", "diskpart", name, "diskpart interpreter command", "not stated", wsd, rel, ln, "parsed", "", desc)
    # diskpart start-up parameter
    for i, ln in enumerate(L):
        if ln.strip() == "diskpart <parameter>":
            add("diskpart", "diskpart", "<parameter>", "a diskpart command (see the commands table)", "not stated",
                wsd, rel, i + 1, "parsed", "", "start-up syntax; the page lists no other start-up option")
            break
    else:
        missing("diskpart.md: syntax line 'diskpart <parameter>' not found")
    return base


def list_like(words):
    return words == ["list"]


# ---------------------------------------------------------------- DISM / BCDBoot (snapshot tables)


def parse_pipe_table(L, ti, header, relfile, checks):
    """Rows of a `[Table N: R rows]` block starting at line index ti. A line without ' | ' continues the
    previous row's description. Returns [(line_no, cell, desc)]; records a check failure when the
    parsed row count differs from R-1."""
    m = re.match(r"\[Table \d+: (\d+) rows\]", L[ti])
    if not m:
        missing("%s:%d: not a table header line" % (relfile, ti + 1))
    nr = int(m.group(1))
    if not L[ti + 1].startswith(header):
        missing("%s:%d: table header is not %r" % (relfile, ti + 2, header))
    rows = []
    j = ti + 2
    while j < len(L) and len(rows) < nr - 1:
        if " | " in L[j]:
            cell, _, desc = L[j].partition(" | ")
            rows.append([j + 1, cell, desc])
        elif rows and L[j].strip():
            rows[-1][2] += " " + L[j].strip()
        j += 1
    if len(rows) != nr - 1:
        checks.append("%s:%d: %d rows parsed, table header says %d" % (relfile, ti + 1, len(rows), nr - 1))
    return [tuple(r) for r in rows]

DISM_CMD_RE = re.compile(r"^/[A-Za-z][A-Za-z-]*$")
TOKEN_RE = re.compile(r"(/[A-Za-z][A-Za-z-]*)(?::?(<[^>]+>|\{[^}]+\}))?")


def norm_opt(cell):
    c = cell.strip().lstrip("[")
    m = re.match(r"^(/[A-Za-z][A-Za-z-]*)", c)
    if m:
        return m.group(1), c[len(m.group(1)):].strip()
    return c, ""


def do_dism(snap, checks):
    rel = "windows-hardware__manufacture__desktop__dism-image-management-command-line-options-s14.txt"
    L = snap.lines(rel)
    starts = [i for i, x in enumerate(L) if DISM_CMD_RE.match(x)]
    # command headings only: after the intro line "...These options are not case sensitive."
    intro = next((i for i, x in enumerate(L) if x.startswith("The following commands can be used to mount")), None)
    if intro is None:
        missing("DISM page: intro line not found")
    starts = [i for i in starts if i > intro]
    rel_i = next((i for i, x in enumerate(L) if x == "Related topics"), len(L))
    ends = starts[1:] + [rel_i]
    included = []
    excluded = []
    for a, b in zip(starts, ends):
        sec = L[a:b]
        text = "\n".join(sec)
        if not re.search(r"\.vhdx?\b|virtual hard disk", text, re.I):
            continue
        if re.search(r"does not apply to virtual hard disk|support capturing a virtual hard disk", text, re.I):
            excluded.append(L[a])
            continue
        included.append((a, b))
    for a, b in included:
        cmd = L[a]
        sec = L[a:b]
        # syntax lines
        syn_lines = []
        for i in range(a, b):
            if L[i].startswith("Syntax") or L[i].startswith("Arguments for WIM"):
                for j in range(i + 1, b):
                    if re.match(r"^(DISM|Dism)(\.exe)?\s+/", L[j]) or L[j].startswith("/Apply-Ffu"):
                        syn_lines.append(j)
                        if j + 1 < b and L[j + 1].startswith("[/"):   # wrapped continuation
                            syn_lines.append(j + 1)
                        break
        toks = {}
        for j in syn_lines:
            for t, v in TOKEN_RE.findall(L[j]):
                if t.lower() == cmd.lower():
                    continue
                toks.setdefault(t, (v, j + 1))
        # table
        rows = {}
        tab = [i for i in range(a, b) if L[i].startswith("[Table ")]
        for ti in tab:
            for rl_, cell, desc in parse_pipe_table(L, ti, "Parameter | Description", rel, checks):
                o, vtxt = norm_opt(cell)
                rows[o] = (rl_, vtxt, desc)
        names = list(dict.fromkeys(list(toks) + list(rows)))
        # second count: every table row must be a name the syntax line or the table itself states; the
        # number of options equals syntax tokens plus table-only rows
        if len(names) != len(set(toks) | set(rows)):
            checks.append("%s: option count mismatch for %s" % (rel, cmd))
        if not names:
            add("DISM", cmd, "(no options)", "(none)", "not stated", snap, rel, a + 1, "parsed", "",
                "section has no syntax line and no parameter table")
            continue
        for o in sorted(names, key=lambda n: (rows[n][0] if n in rows else toks[n][1])):
            tv = toks.get(o, ("", 0))[0]
            rl, vtxt, desc = rows.get(o, (toks.get(o, ("", 0))[1], "", ""))
            value = tv or vtxt or "(no value)"
            mv = re.search(r"[Vv]alid values include ([^.]*)\.", desc)
            if mv:
                value += " {" + mv.group(1) + "}"
            ds = default_sentences(desc)
            dflt = ("prose: " + " ".join(ds)) if ds else "not stated"
            how = "parsed"
            add("DISM", cmd, o, value, dflt, snap, rel, rl, how, "",
                desc if desc else "syntax line only (no table row)")
    return rel, [L[a] for a, _ in included], excluded


def do_bcdboot(snap, checks):
    rel = "windows-hardware__manufacture__desktop__bcdboot-command-line-options-techref-di.txt"
    L = snap.lines(rel)
    try:
        sl = next(i for i, x in enumerate(L) if x.startswith("BCDBOOT <source>"))
    except StopIteration:
        missing("BCDBoot syntax line not found")
    if not L[sl + 1].startswith("[Table "):
        missing("BCDBoot: no table after the syntax line")
    rows = {}
    for rl_, cell, desc in parse_pipe_table(L, sl + 1, "Option | Description", rel, checks):
        o, vtxt = norm_opt(cell)
        if o.startswith("<"):
            o = "<source>"
        rows[o] = (rl_, cell.strip(), desc)
    syn_toks = set(t for t, _ in TOKEN_RE.findall(L[sl])) - {"/or"}
    syn_toks = {t for t in syn_toks if t in rows}
    stray = {t for t, _ in TOKEN_RE.findall(L[sl]) if t not in rows and t != "/or"}
    if stray:
        checks.append("BCDBoot: syntax tokens without table row: %s" % sorted(stray))
    for o, (ln, cell, desc) in sorted(rows.items(), key=lambda kv: kv[1][0]):
        m = re.match(r"^/?[A-Za-z<>]+\s*(.*)$", cell)
        value = m.group(1).strip() if m and m.group(1).strip() else ("(positional argument)" if o == "<source>" else "(no value)")
        mv = re.search(r"[Vv]alid values include ([^.]*)\.", desc)
        if mv:
            value += " {" + mv.group(1) + "}"
        ds = default_sentences(desc)
        dflt = ("prose: " + " ".join(ds)) if ds else "not stated"
        add("BCDBoot", "bcdboot", o, value, dflt, snap, rel, ln, "parsed", "",
            re.sub(r"^(Required|Optional)\.\s*", "", desc))
    return rel


# ---------------------------------------------------------------- Hyper-V WMI (win32 markdown)

def md_block(L, fence_start_re, relfile):
    s = next((i for i, x in enumerate(L) if re.match(fence_start_re, x.strip())), None)
    if s is None:
        missing("%s: code block %s not found" % (relfile, fence_start_re))
    e = next((i for i in range(s + 1, len(L)) if L[i].strip() == "```"), None)
    if e is None:
        missing("%s: unterminated code block" % relfile)
    return s, e


def do_wmi(win, checks):
    base = "desktop-src/HyperV_v2/"
    tool = "Hyper-V WMI (root\\virtualization\\v2)"
    # ---- Msvm_VirtualHardDiskSettingData properties
    rel = base + "msvm-virtualharddisksettingdata.md"
    L = win.lines(rel)
    s, e = md_block(L, r"```\s*syntax", rel)
    mof = {}
    for i in range(s + 1, e):
        m = re.match(r"^\s{2}(\w+)\s+(\w+)(?:\[\])?\s*(?:=\s*(.+?))?;\s*$", L[i])
        if m:
            mof[m.group(2)] = (m.group(1), m.group(3), i + 1)
    ps = next((i for i, x in enumerate(L) if x.strip() == "### Properties"), None)
    pe = next((i for i, x in enumerate(L) if x.strip() == "## Requirements"), None)
    if ps is None or pe is None:
        missing(rel + ": Properties or Requirements heading not found")
    heads = [i for i in range(ps, pe) if re.match(r"^\*\*(\w+)\*\*$", L[i].strip())]
    members = {}
    hh = heads + [pe]
    for k in range(len(heads)):
        a, b = hh[k], hh[k + 1]
        name = L[a].strip().strip("*")
        dt = acc = None
        enums = []
        prose = ""
        for i in range(a, b):
            ln = L[i].strip()
            m = re.match(r"^Data type: \*\*(\w+)\*\*", ln)
            if m:
                dt = m.group(1)
            m = re.match(r"^Access type: (.+)$", ln)
            if m:
                acc = m.group(1).strip()
            m = re.search(r"\*\*(\w+)\*\* \((\d+)\)\s*$", ln)
            if m:
                enums.append("%s(%s)" % (m.group(1), m.group(2)))
            if not prose and ln and not ln.startswith(("<", "Data type", "Access type", "Qualifiers", ">", "*", "-", "|")) \
                    and i > a and "<span" not in ln and not re.match(r"^\*\*", ln):
                prose = ln
        if dt is None or acc is None:
            missing("%s:%d: property %s lacks data type or access" % (rel, a + 1, name))
        members[name] = (a + 1, dt, acc, enums, prose)
    if set(members) != set(mof):
        checks.append("%s: MOF members %s vs property headings %s" % (
            rel, sorted(set(mof) - set(members)), sorted(set(members) - set(mof))))
    for name, (ln, dt, acc, enums, prose) in sorted(members.items(), key=lambda kv: kv[1][0]):
        mt, dflt, _ = mof.get(name, (None, None, 0))
        if mt and mt.lower() != dt.lower():
            checks.append("%s: %s type %s in MOF vs %s in members" % (rel, name, mt, dt))
        val = "%s (%s)" % (dt, acc.lower())
        if enums:
            val += " {" + "|".join(enums) + "}"
        d = dflt if dflt else "not stated"
        add(tool, "Msvm_VirtualHardDiskSettingData property", name, val, d, win, rel, ln, "parsed", "", prose)
    # ---- Msvm_ImageManagementService methods
    rel = base + "msvm-imagemanagementservice.md"
    L = win.lines(rel)
    ms = next((i for i, x in enumerate(L) if x.strip() == "### Methods"), None)
    me = next((i for i, x in enumerate(L) if x.strip() == "### Properties"), None)
    if ms is None or me is None:
        missing(rel + ": Methods/Properties headings not found")
    methods = []
    for i in range(ms, me):
        m = re.match(r"^\|\s*\[\*\*(\w+)\*\*\]\(([^)]+)\)\s*\|\s*(.*?)\s*\|", L[i])
        if m:
            methods.append((i + 1, m.group(1), m.group(2), re.sub(r"<br/>|\s+", " ", m.group(3)).strip()))
    n_raw = sum(1 for i in range(ms, me) if "](" in L[i] and L[i].startswith("| [**"))
    if len(methods) != n_raw or not methods:
        checks.append("%s: %d method rows parsed vs %d link rows" % (rel, len(methods), n_raw))
    paths = win.paths
    fetched = {}
    for ln, name, link, desc in methods:
        target = base + link
        if target in paths:
            fetched[name] = target
    unfetched = []
    for ln, name, link, desc in methods:
        cmd = "Msvm_ImageManagementService.%s" % name
        if name not in fetched:
            unfetched.append(base + link)
            add(tool, cmd, "(parameters not parsed)", "incomplete: page %s is not in the sources" % (base + link),
                "incomplete", win, rel, ln, "parsed", "", desc)
            continue
        mrel = fetched[name]
        ML = win.lines(mrel)
        s, e = md_block(ML, r"```\s*mof", mrel)
        sig = []
        for i in range(s + 1, e):
            m = re.match(r"^\s*\[([a-z, ]+)\]\s+(.+?)\s+(\w+)(\[\])?\s*[,)]?\s*$", ML[i])
            if m:
                sig.append((m.group(3), m.group(2) + ("[]" if m.group(4) else ""), m.group(1).replace(" ", ""), i + 1))
        dre = re.compile(r"^\*(\w+)\* \\\[([a-z, ]+)\\\]")
        dn = [(i, dre.match(ML[i]).group(1)) for i in range(len(ML)) if dre.match(ML[i])]
        noparam = any(x.strip() == "This method has no parameters." for x in ML)
        if sorted(n for n, *_ in sig) != sorted(n for _, n in dn):
            checks.append("%s: MOF params %s vs documented params %s" % (mrel, [n for n, *_ in sig], [n for _, n in dn]))
        if noparam != (not sig):
            checks.append("%s: 'no parameters' sentence=%s but %d MOF parameters" % (mrel, noparam, len(sig)))
        if not sig:
            if not noparam:
                missing(mrel + ": no parameters in the MOF block and no 'This method has no parameters.' sentence")
            ln0 = next(i for i, x in enumerate(ML) if x.strip() == "This method has no parameters.") + 1
            add(tool, cmd, "(none)", "(no parameters)", "not stated", win, mrel, ln0, "parsed", "", desc)
            continue
        dmap = dict((n, i) for i, n in dn)
        dend = sorted(i for i, _ in dn) + [next((i for i in range(len(ML)) if ML[i].startswith("## Return")), len(ML))]
        for nm, ty, dirn, mline in sig:
            i0 = dmap.get(nm)
            prose = ""
            enums = []
            if i0 is not None:
                nxt = min(x for x in dend if x > i0)
                chunk = []
                for j in range(i0 + 1, nxt):
                    t = ML[j].strip()
                    me = re.search(r"\*\*([^*]+)\*\* \((\d+)\)\s*$", t)
                    if me:
                        enums.append("%s(%s)" % (me.group(1), me.group(2)))
                    elif t and not t.startswith(("</", "<dd>", "<dt>", "<span", "Type:", "<dl>")) and not chunk:
                        chunk.append(t)
                prose = " ".join(chunk)
            ds = default_sentences(prose)
            dflt = ("prose: " + " ".join(ds)) if ds else "not stated"
            val = "%s [%s]" % (ty, dirn) + (" {" + "|".join(enums) + "}" if enums else "")
            add(tool, cmd, nm, val, dflt, win, mrel, mline, "parsed", "",
                re.sub(r"\*\*|\|\[|\]\([^)]*\)", "", prose))
    return len(methods), len(fetched), unfetched


# ---------------------------------------------------------------- text-only rows (prose, regex)

def do_textonly(wsd, checks):
    """Each spec: tool, command, file, regex locating the option line (group 'opt'), regexes whose
    group 1 values are collected from the whole file (values), optional default regex. The cell
    texts come from the page; a spec whose regex finds nothing is a failure."""
    base = "WindowsServerDocs/"
    dm = base + "storage/disk-management/manage-virtual-hard-disks.md"
    ck = base + "virtualization/hyper-v/checkpoints.md"
    vs = base + "virtualization/hyper-v/manage/Create-VHDSet-file.md"
    specs = [
        ("Disk Management (GUI)", "Create VHD", dm, r"For the \*\*(?P<opt>Location)\*\* field", [r"The (?:location must be [^.]*)"], None),
        ("Disk Management (GUI)", "Create VHD", dm, r"For the \*\*(?P<opt>File name)\*\* field, (?P<v>enter a name for the new VHD)", [], None),
        ("Disk Management (GUI)", "Create VHD", dm, r"\*\*(?P<opt>Save as type)\*\* dropdown list and select \*\*(?P<v>[^*]*\(\*\.vhdx\))\*\*", [], None),
        ("Disk Management (GUI)", "Create VHD", dm, r"For the \*\*(?P<opt>Virtual hard disk size)\*\* field, (?P<v>enter the file size for the new VHD)",
         [r"(minimum size of \d+ megabytes \(MB\))"], None),
        ("Disk Management (GUI)", "Create VHD", dm, r"For the \*\*(?P<opt>Virtual hard disk type)\*\* field, select \*\*(?P<v>Dynamically expanding)\*\* or \*\*(?P<v2>Fixed size)\*\*", [], None),
        ("Hyper-V PowerShell", "Set-VM", ck, r"Set-VM -Name <vmname> (?P<opt>-CheckpointType) (?P<v>\w+)",
         [r"-CheckpointType (\w+)"], None),
        ("Hyper-V PowerShell", "New-VHD", vs, r"New-VHD (?P<opt>-Path) \S+(?P<ext>\.vhds)", [r"with the file type (\.VHDS) in the file path"], None),
        ("Hyper-V Manager (GUI)", "New > Hard Disk wizard, Choose Disk Format", vs, r"On the \*\*(?P<opt>Choose Disk Format)\*\* page, select \*\*(?P<v>VHD Set)\*\*", [], None),
    ]
    for tool, cmd, rel, loc, vals, dflt in specs:
        L = wsd.lines(rel)
        hit = None
        for i, ln in enumerate(L):
            m = re.search(loc, ln)
            if m:
                hit = (i + 1, m, ln)
                break
        if hit is None:
            missing("%s: text-only pattern not found: %s" % (rel, loc))
        ln, m, text = hit
        gd = m.groupdict()
        opt = gd.get("opt")
        if gd.get("ext"):
            opt += " with file name extension " + gd["ext"]
        vparts = [gd[k] for k in ("v", "v2") if gd.get(k)]
        extra = []
        for vr in vals:
            for j, t in enumerate(L):
                for mm in re.finditer(vr, t):
                    extra.append(mm.group(1) if mm.groups() else mm.group(0))
        if cmd == "Set-VM":
            vparts = list(dict.fromkeys(extra))
            extra = []
        val = "|".join(vparts) if vparts else "(see doc_text)"
        if extra and cmd != "Set-VM":
            val = (val + " ; " if vparts else "") + " ; ".join(dict.fromkeys(extra))
        ds = default_sentences(text)
        d = ("prose: " + " ".join(ds)) if ds else "not stated"
        add(tool, cmd, opt, val, d, wsd, rel, ln, "text-only", "", re.sub(r"[`*_]", "", text.strip())[:200])


# ---------------------------------------------------------------- main

HV_PAGES = ["new-vhd", "resize-vhd", "convert-vhd", "optimize-vhd", "merge-vhd", "set-vhd", "mount-vhd",
            "dismount-vhd", "test-vhd", "get-vhd", "checkpoint-vm", "get-vhdset", "optimize-vhdset",
            "remove-vhdsnapshot"]
ST_PAGES = ["mount-diskimage", "dismount-diskimage"]


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--src", default=os.environ.get("CORPUS_SRC") or os.path.join(os.path.expanduser("~"), ".cache", "corpus-src"))
    ap.add_argument("--repo", default=None)
    ap.add_argument("--version", "--at-version", "--at-tag", dest="at_version", default=None)
    ap.add_argument("--out", default=None)
    a = ap.parse_args()
    try:
        repo = a.repo
        if repo is None:
            d = os.path.dirname(os.path.abspath(__file__))
            while d and not os.path.isfile(os.path.join(d, "catalog", "vhdx", "sources.json")):
                nd = os.path.dirname(d)
                if nd == d:
                    missing("cannot find catalog/vhdx/sources.json above the script; pass --repo")
                d = nd
            repo = d
        sj = os.path.join(repo, "catalog", "vhdx", "sources.json")
        if not os.path.isfile(sj):
            missing("missing " + sj)
        with open(sj, encoding="utf-8") as f:
            srcs = json.load(f)["sources"]
        by = {}
        for s in srcs:
            by.setdefault(s["name"], s)
        for n in ("learn-snapshots", "win32", "windowsserverdocs"):
            if n not in by:
                missing("sources.json has no entry " + n)
        pinned = by["learn-snapshots"]["version"]
        at = a.at_version or pinned
        if at != pinned:
            raise Fail(4, "--at-version %s is not applicable: tool-options is built from pinned documents "
                          "(learn-snapshots %s, win32 %s, windowsserverdocs %s); they do not follow MS-VHDX revisions"
                       % (at, pinned, by["win32"]["commit"][:12], by["windowsserverdocs"]["commit"][:12]))
        snap = Src(a.src, "learn-snapshots", at, "snapshot")
        win = Src(a.src, "win32", by["win32"]["commit"], "git")
        win.paths = set(by["win32"]["paths"])
        wsd = Src(a.src, "windowsserverdocs", by["windowsserverdocs"]["commit"], "git")
        # every page the script reads must be listed in sources.json
        for p in by["learn-snapshots"]["paths"]:
            if not os.path.isfile(os.path.join(snap.root, p)):
                missing("learn-snapshots file listed in sources.json is missing: " + p)
        checks = []
        incons = []
        counts = {}
        for p in HV_PAGES:
            rel = "powershell__module__hyper-v__%s.txt" % p
            if rel not in by["learn-snapshots"]["paths"]:
                missing("%s is not listed in sources.json" % rel)
            cmd, n, ic = parse_cmdlet(snap, rel, "Hyper-V PowerShell", checks)
            counts[cmd] = n
            incons += ic
        for p in ST_PAGES:
            rel = "powershell__module__storage__%s.txt" % p
            if rel not in by["learn-snapshots"]["paths"]:
                missing("%s is not listed in sources.json" % rel)
            cmd, n, ic = parse_cmdlet(snap, rel, "Storage PowerShell", checks)
            counts[cmd] = n
            incons += ic
        # excluded cmdlet page: New-VirtualDisk is Storage Spaces, no VHD mention in its text
        nv = "powershell__module__storage__new-virtualdisk.txt"
        if any(re.search(r"vhd", x, re.I) for x in snap.lines(nv)):
            checks.append("%s now mentions VHD; decide whether to include it" % nv)
        got = {(c, o) for c, o, _, _ in incons}
        if got != KNOWN_SET_INCONSISTENCIES:
            checks.append("syntax-vs-table parameter-set inconsistencies changed: found %s, known %s" % (
                sorted(got), sorted(KNOWN_SET_INCONSISTENCIES)))
        do_diskpart(wsd, checks)
        dism_rel, dism_inc, dism_exc = do_dism(snap, checks)
        do_bcdboot(snap, checks)
        n_methods, n_fetched, unfetched = do_wmi(win, checks)
        do_textonly(wsd, checks)
        # ---- row-level self-check
        for r in ROWS:
            for c in COLS:
                if c not in r or r[c] == "" and c not in ("parameter_sets", "doc_text"):
                    checks.append("empty %s in row %s/%s/%s" % (c, r["tool"], r["command_or_method"], r["option"]))
            if re.search(r"\b(unknown|unclear|not found|probably|likely|seems)\b", r["default_if_stated"], re.I) and \
                    not r["default_if_stated"].startswith("prose:"):
                checks.append("hedge word in default for %s" % r["option"])
        seen = set()
        for r in ROWS:
            k = (r["tool"], r["command_or_method"], r["option"])
            if k in seen:
                checks.append("duplicate row %s" % (k,))
            seen.add(k)
        if checks:
            sys.stderr.write("SELF-CHECK FAILED:\n  " + "\n  ".join(checks) + "\n")
            return 2
        out = a.out or os.path.join(repo, ".corpus-work", "vhdx", "lists", "recipe", "tool-options.tsv")
        os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
        with open(out, "w", encoding="utf-8", newline="\n") as f:
            f.write("\t".join(OUT_COLS) + "\n")
            for r in ROWS:
                item, group, value = clean(r["option"]), clean(r["tool"] + " " + r["command_or_method"]), clean(r["value_type_or_values"])
                srcname = r["source_kind"].split(":", 1)[1].split("@")[0] if r["source_kind"].startswith("git:") else "learn-snapshots"
                notes = "; ".join("%s: %s" % (n, clean(r[c])) for n, c in (("default", "default_if_stated"), ("from", "source_kind"),
                                  ("parameter sets", "parameter_sets"), ("doc", "doc_text")) if clean(r[c]))
                f.write("\t".join([item, group, value, "%s|%s|%s" % (item, group, value), "%s:%s" % (srcname, clean(r["ref"])),
                                   clean(r["how"]), notes]) + "\n")
        sys.stdout.write("rows=%d out=%s\n" % (len(ROWS), out))
        sys.stdout.write("cmdlet options: %s\n" % json.dumps(counts, sort_keys=True))
        sys.stdout.write("wmi methods listed=%d parsed=%d unfetched=%s\n" % (n_methods, n_fetched, json.dumps(unfetched)))
        sys.stdout.write("dism included=%s excluded=%s\n" % (dism_inc, dism_exc))
        sys.stdout.write("selfcheck=pass\n")
        return 0
    except Fail as e:
        sys.stderr.write("ERROR: %s\n" % e)
        return e.code


if __name__ == "__main__":
    sys.exit(main())
