#!/usr/bin/env python3
"""Anchor list `virtdisk-api` for the vhdx corpus.

Extracts, from virtdisk.h of the NuGet package Microsoft.Windows.SDK.CPP (sources.json entry
`windows-sdk-virtdisk`), every enum member, every #define, every struct/union field and every function
declaration, and writes .corpus-work/vhdx/lists/recipe/virtdisk-api.tsv.  Also writes virtdisk-api-docs.tsv: the
virtdisk doc pages of the `sdk-api` source (functions, enums, structs) against the header.

Needs:   Python 3.9+, the `libclang` pip package (tools/corpus/requirements.txt), the source cache.
Run:     PYTHONUTF8=1 python tools/corpus/vhdx/anchors/virtdisk_api.py [--src DIR] [--repo DIR] [--version VER] [--out-dir DIR]
         --src         source root, default $CORPUS_SRC or ~/.cache/corpus-src
         --repo        repository root, default: the checkout this script is in
         --version     (aliases --at-version, --at-tag) NuGet package version of the header, default: the `windows-sdk-virtdisk` version in sources.json
         --out-dir     where the two TSV files go, default <repo>/.corpus-work/vhdx/lists/recipe
Columns: item, group, value, key, ref, how, notes (key = item|group|value; ref = windows-sdk-virtdisk:virtdisk.h:<line>, or
         sdk-api:<page>:1 for a doc page the header does not declare).
         virtdisk-api.tsv:      item = name, group = <kind> <container>, value = value or type
         virtdisk-api-docs.tsv: item = name, group = doc kind, value = header_declares (yes/no); notes = doc page
         Both are recipe lists (build vocabulary), never mapped.
Exit:    0 only when the self-check passes; 2 for a missing input or tool; 3 for a parse problem; 4 when a self-check
         count disagrees.  Nothing is written on failure.

How rows are found
  enum-member   libclang (ENUM_CONSTANT_DECL) -> how=parsed; a member that only appears in a branch libclang does not
                compile (the `__midl` branch) is read by a text parser -> how=text-only.
  define        libclang's macro records (detailed preprocessing record) -> parsed; macros in skipped branches and the
                DEFINE_GUID constants (macro invocations, not #defines) -> text-only.
  struct-field  libclang (FIELD_DECL), recursing into nested struct/union arms.  Container is the typedef name, then
                `.<union>` for the anonymous union and `.<arm>` for a named arm, e.g.
                CREATE_VIRTUAL_DISK_PARAMETERS.(union).Version2.
  function      libclang (FUNCTION_DECL).
Stub typedefs for the Windows types and empty SAL annotations are supplied in memory; the real header is parsed
unchanged (line numbers are the file's own).  NTDDI_VERSION is set to the newest value the header tests, WINVER above
Win7, and VIRTDISK_DEFINE_FLAGS is left undefined, so every conditional block of the header is compiled except `__midl`.
"""
import argparse
import csv
import json
import os
import re
import sys
from pathlib import Path

try:
    import clang.cindex as ci
except ImportError:
    print("error: python package `libclang` is required (pip install libclang)", file=sys.stderr)
    sys.exit(2)

SRC_NAME = "windows-sdk-virtdisk"
DOC_NAME = "sdk-api"
HDR = "virtdisk.h"
OUT_COLS = ["item", "group", "value", "key", "ref", "how", "notes"]

STUB_WINAPIFAMILY = r"""
#define WINAPI_FAMILY_PARTITION(x) 1
#define WINAPI_PARTITION_DESKTOP 1
#define WINAPI_PARTITION_PKG_VHD 1
"""

PRELUDE = r"""
#define WINVER 0x0A00
#define _WIN32_WINNT_WIN7 0x0601
#define NTDDI_WIN8 0x06020000
#define NTDDI_WINTHRESHOLD 0x0A000000
#define NTDDI_WIN10_RS5 0x0A000006
#define NTDDI_VERSION 0x0A00000C
#define WINAPI
#define _In_
#define _In_opt_
#define _Out_
#define _Out_opt_
#define _Inout_
#define _Inout_opt_
#define _Success_(x)
#define _Out_writes_bytes_(x)
#define _Out_writes_(x)
#define _In_reads_bytes_(x)
#define _Inout_updates_bytes_to_(x, y)
#define _Out_writes_to_(x, y)
#define _Field_size_bytes_full_(x)
typedef unsigned long ULONG, DWORD, BOOL, *PULONG;
typedef unsigned long long ULONGLONG, ULONG64, *PULONG64;
typedef unsigned char UCHAR;
typedef unsigned short WCHAR;
typedef const WCHAR *PCWSTR;
typedef WCHAR *PWSTR;
typedef void *PVOID, *HANDLE, *PHANDLE_T, *LPOVERLAPPED, *PSECURITY_DESCRIPTOR;
typedef HANDLE *PHANDLE;
typedef struct _GUID { unsigned long Data1; unsigned short Data2; unsigned short Data3; unsigned char Data4[8]; } GUID;
"""


class Fail(Exception):
    def __init__(self, code, msg):
        super().__init__(msg)
        self.code = code


def die(code, msg):
    raise Fail(code, msg)


# ---------------------------------------------------------------- inputs
def default_src():
    return os.environ.get("CORPUS_SRC") or str(Path.home() / ".cache" / "corpus-src")


def load_sources(repo):
    p = repo / "catalog" / "vhdx" / "sources.json"
    if not p.is_file():
        die(2, f"missing {p}")
    return json.loads(p.read_text(encoding="utf-8"))["sources"]


def source_entry(sources, name):
    hits = [s for s in sources if s["name"] == name]
    if not hits:
        die(2, f"sources.json has no entry {name}")
    return hits


# ---------------------------------------------------------------- libclang pass
def parse_header(hdr_path):
    hp = hdr_path.resolve().as_posix()
    wrapper = PRELUDE + f'\n#include "{hp}"\n'
    args = ["-x", "c", "--target=x86_64-pc-windows-msvc", "-fms-extensions", "-fms-compatibility",
            "-fsyntax-only", "-I/__stub__"]
    unsaved = [("/__stub__/wrapper.c", wrapper), ("/__stub__/winapifamily.h", STUB_WINAPIFAMILY)]
    idx = ci.Index.create()
    tu = idx.parse("/__stub__/wrapper.c", args=args, unsaved_files=unsaved,
                   options=ci.TranslationUnit.PARSE_DETAILED_PROCESSING_RECORD)
    bad = [d for d in tu.diagnostics if d.severity >= ci.Diagnostic.Error]
    if bad:
        die(3, "libclang errors: " + "; ".join(f"{d.location.line}: {d.spelling}" for d in bad[:5]))
    return tu, hp


def in_header(cur, hp):
    f = cur.location.file
    return f is not None and Path(f.name).resolve().as_posix() == hp


def strip_us(name):
    return name[1:] if name.startswith("_") else name


def clang_items(tu, hp):
    """Returns (enum_members, defines, structs, functions) from libclang."""
    typedef_of = {}  # decl hash -> typedef name
    for c in tu.cursor.get_children():
        if c.kind == ci.CursorKind.TYPEDEF_DECL and in_header(c, hp):
            d = c.underlying_typedef_type.get_declaration()
            if d.kind in (ci.CursorKind.ENUM_DECL, ci.CursorKind.STRUCT_DECL, ci.CursorKind.UNION_DECL):
                typedef_of.setdefault(d.hash, c.spelling)
    enums, defines, structs, funcs = [], [], [], []
    for c in tu.cursor.get_children():
        if not in_header(c, hp):
            continue
        k = c.kind
        if k == ci.CursorKind.ENUM_DECL:
            name = typedef_of.get(c.hash)
            if name is None:
                die(3, f"enum without typedef at line {c.location.line}")
            for m in c.get_children():
                if m.kind == ci.CursorKind.ENUM_CONSTANT_DECL:
                    enums.append((name, m.spelling, m.enum_value, m.location.line))
        elif k == ci.CursorKind.MACRO_DEFINITION:
            defines.append((c.spelling, c.location.line))
        elif k == ci.CursorKind.STRUCT_DECL and c.is_definition():
            name = typedef_of.get(c.hash)
            if name is None:
                die(3, f"struct without typedef at line {c.location.line}")
            rows = []
            walk_fields(c, name, rows, hp)
            structs.append((name, c.location.line, rows))
        elif k == ci.CursorKind.FUNCTION_DECL:
            params = ", ".join(f"{p.type.spelling} {p.spelling}" for p in c.get_arguments())
            funcs.append((c.spelling, c.location.line, f"{c.result_type.spelling}({params})"))
    # macro records come from the preprocessing record, which is a child list of the TU as well
    return enums, defines, structs, funcs


def walk_fields(rec, container, rows, hp):
    """Emit the FIELD_DECLs of a struct/union cursor.  A record declared inline (a named arm such as Version1, or the
    anonymous union) is walked with the container extended by the arm name, or `(union)`/`(struct)` when it has none."""
    kids = list(rec.get_children())
    handled = set()
    for ch in kids:
        if ch.kind != ci.CursorKind.FIELD_DECL:
            continue
        if ch.spelling:
            tsp = ch.type.spelling
            if "(unnamed" in tsp or "(anonymous" in tsp:  # libclang prints a machine path for inline records
                tsp = tsp.split(" (")[0] + " {...}"
            rows.append((container, ch.spelling, tsp, ch.location.line))
        d = ch.type.get_declaration()
        if d.kind in (ci.CursorKind.STRUCT_DECL, ci.CursorKind.UNION_DECL) and d.semantic_parent == rec                 and d.is_definition():
            handled.add(d.hash)
            walk_fields(d, f"{container}.{ch.spelling or ('(union)' if d.kind == ci.CursorKind.UNION_DECL else '(struct)')}",
                        rows, hp)
    for ch in kids:
        if ch.kind in (ci.CursorKind.STRUCT_DECL, ci.CursorKind.UNION_DECL) and ch.is_definition()                 and ch.hash not in handled:
            walk_fields(ch, f"{container}.{'(union)' if ch.kind == ci.CursorKind.UNION_DECL else '(struct)'}", rows, hp)


# ---------------------------------------------------------------- text passes
def read_lines(path):
    return path.read_text(encoding="utf-8", errors="strict").splitlines()


def strip_comments(lines):
    """Return lines with // and /* */ comments blanked, same line count."""
    out, inblock = [], False
    for ln in lines:
        res, i = "", 0
        while i < len(ln):
            if inblock:
                j = ln.find("*/", i)
                if j < 0:
                    i = len(ln)
                else:
                    inblock, i = False, j + 2
            else:
                if ln.startswith("//", i):
                    break
                if ln.startswith("/*", i):
                    inblock, i = True, i + 2
                else:
                    res += ln[i]
                    i += 1
        out.append(res)
    if inblock:
        die(3, "unterminated /* comment")
    return out


def text_enums(lines):
    """Regex enum extractor over the comment-free text with preprocessor lines removed.
    Returns {(enum, member): (value_text, line)}."""
    clean = strip_comments(lines)
    keep = ["" if re.match(r"\s*#", l) else l for l in clean]
    text = "\n".join(keep)
    starts = [0]
    for l in keep:
        starts.append(starts[-1] + len(l) + 1)

    def line_of(off):
        lo, hi = 0, len(starts) - 1
        while lo < hi:
            mid = (lo + hi + 1) // 2
            if starts[mid] <= off:
                lo = mid
            else:
                hi = mid - 1
        return lo + 1

    out = {}
    for m in re.finditer(r"enum\s+_?\w+\s*\{([^{}]*)\}\s*(\w+)", text):
        ename = m.group(2)
        body, boff = m.group(1), m.start(1)
        for mm in re.finditer(r"([A-Za-z_]\w*)\s*=\s*([^,\s][^,]*?)\s*(?:,|$)", body):
            out[(ename, mm.group(1))] = (mm.group(2).strip(), line_of(boff + mm.start(1)))
    return out


def text_defines(lines):
    """Plain `#define NAME value` lines -> list of (name, value, line); fails on continuation lines."""
    out = []
    for i, l in enumerate(lines, 1):
        m = re.match(r"\s*#\s*define\s+(\w+)(\(?)(.*)$", l)
        if not m:
            continue
        if l.rstrip().endswith("\\"):
            die(3, f"line {i}: #define with line continuation is not handled")
        if m.group(2):
            die(3, f"line {i}: function-like macro {m.group(1)} is not handled")
        val = re.sub(r"\s*//.*$", "", m.group(3))
        val = re.sub(r"\s*/\*.*?\*/", "", val).strip()
        out.append((m.group(1), val, i))
    return out


def text_define_guids(lines):
    out = []
    for i, l in enumerate(lines, 1):
        m = re.match(r"DEFINE_GUID\((\w+),\s*(.*)\);\s*$", l)
        if m:
            out.append((m.group(1), m.group(2), i))
    return out


def text_functions(lines):
    """Function names: identifier followed by `(` that comes right after a line with WINAPI (same or previous line)."""
    clean = strip_comments(lines)
    out = {}
    for i, l in enumerate(clean):
        if re.search(r"\bWINAPI\b", l) and not l.lstrip().startswith("#"):
            rest = l.split("WINAPI", 1)[1]
            cand = rest if rest.strip() else (clean[i + 1] if i + 1 < len(clean) else "")
            ln = i + 1 if rest.strip() else i + 2
            m = re.match(r"\s*(\w+)\s*\(", cand)
            if not m:
                die(3, f"line {ln}: WINAPI not followed by a function name")
            out[m.group(1)] = ln
    return out


def count_enum_members_statemachine(lines):
    """Second way: brace-depth line scan.  Count `NAME = value` members inside `enum ... {` blocks, deduped per enum."""
    clean = strip_comments(lines)
    seen = set()
    cur, depth_in = None, False
    pending = None
    for i, l in enumerate(clean):
        s = l.strip()
        if s.startswith("#"):
            continue
        m = re.search(r"\benum\s+_?\w+\s*$|\benum\s+_?\w+\s*\{", s)
        if not depth_in and m:
            pending = True
        if pending and "{" in s:
            depth_in, pending = True, False
            cur = []
            s = s.split("{", 1)[1]
        if depth_in:
            body = s.split("}", 1)[0]
            for mm in re.finditer(r"\b([A-Za-z_]\w*)\s*=", body):
                cur.append(mm.group(1))
            if "}" in s:
                tail = s.split("}", 1)[1]
                tname = re.match(r"\s*(\w+)", tail)
                if not tname:
                    die(3, f"line {i+1}: enum closer without typedef name")
                for n in cur:
                    seen.add((tname.group(1), n))
                depth_in, cur = False, None
    return seen


def count_struct_fields_statemachine(lines):
    """Second way: per `typedef struct` block, count member declarations by brace depth.  Returns {typedef name: count}."""
    clean = strip_comments(lines)
    res = {}
    i = 0
    while i < len(clean):
        s = clean[i].strip()
        if re.match(r"typedef\s+struct\b", s):
            depth, count, j = 0, 0, i
            started = False
            while True:
                t = clean[j].strip()
                # closers first
                if t.startswith("}"):
                    depth -= 1
                    if depth == 0:
                        name = re.match(r"\}\s*(\w+)", t)
                        if not name:
                            die(3, f"line {j+1}: struct closer without name")
                        res[name.group(1)] = count
                        break
                    nm = re.match(r"\}\s*(\w+)\s*;", t)
                    if nm:
                        count += 1  # a named arm: `} Version1;` is a field
                elif t.endswith(";") and depth >= 1:
                    count += 1
                if t.endswith("{") or t == "{":
                    depth += 1
                    started = True
                j += 1
                if j >= len(clean):
                    die(3, f"line {i+1}: unterminated struct")
            i = j
        i += 1
    return res


# ---------------------------------------------------------------- docs
def front(page):
    txt = page.read_text(encoding="utf-8")
    m = re.match(r"---\r?\n(.*?)\r?\n---", txt, re.S)
    if not m:
        die(3, f"{page}: no front matter")
    d = {}
    for l in m.group(1).splitlines():
        k, _, v = l.partition(":")
        d[k.strip()] = v.strip()
    return d


# ---------------------------------------------------------------- main
def run(args):
    repo = Path(args.repo).resolve()
    src = Path(args.src).expanduser()
    sources = load_sources(repo)
    sdk = source_entry(sources, SRC_NAME)
    ver = args.at_version or sdk[0]["version"]
    hdr = src / SRC_NAME / ver / HDR
    if not hdr.is_file():
        die(2, f"missing {hdr}")
    docent = source_entry(sources, DOC_NAME)[0]
    commit = docent["commit"]
    docroot = src / DOC_NAME / commit
    index_md = docroot / "sdk-api-src/content/_vstor/index.md"
    if not index_md.is_file():
        die(2, f"missing {index_md}")
    pagepaths = [p for p in docent["paths"] if "/content/virtdisk/" in p]
    for p in pagepaths:
        if not (docroot / p).is_file():
            die(2, f"missing doc page {docroot / p}")

    lines = read_lines(hdr)
    tu, hp = parse_header(hdr)
    c_enums, c_defs, c_structs, c_funcs = clang_items(tu, hp)

    # ---- enum members: clang + text
    t_enums = text_enums(lines)
    rows = []
    clang_keys = set()
    for ename, mem, val, line in c_enums:
        key = (ename, mem)
        if key not in t_enums:
            die(4, f"enum member {key} seen by libclang but not by the text parser")
        vtxt, tline = t_enums[key]
        try:
            tv = int(vtxt, 0)
        except ValueError:
            die(4, f"enum member {key}: value text {vtxt!r} is not a literal")
        if tv != val:
            die(4, f"enum member {key}: text value {tv} != libclang value {val}")
        if tline != line:
            die(4, f"enum member {key}: text line {tline} != libclang line {line}")
        clang_keys.add(key)
        rows.append(("enum-member", ename, mem, vtxt, line, "parsed"))
    text_only_enum = 0
    for key, (vtxt, tline) in t_enums.items():
        if key not in clang_keys:
            rows.append(("enum-member", key[0], key[1], vtxt, tline, "text-only"))
            text_only_enum += 1

    # ---- defines
    tdefs = text_defines(lines)
    cdef_lines = {}
    for n, l in c_defs:
        cdef_lines.setdefault(n, []).append(l)
    for n, v, l in tdefs:
        parsed = l in cdef_lines.get(n, [])
        rows.append(("define", HDR, n, v, l, "parsed" if parsed else "text-only"))
    tdef_keys = {(n, l) for n, _, l in tdefs}
    for n, ls in cdef_lines.items():
        for l in ls:
            if (n, l) not in tdef_keys:
                die(4, f"libclang macro {n} at line {l} not found by the text parser")
    guids = text_define_guids(lines)
    for n, v, l in guids:
        rows.append(("define", "DEFINE_GUID", n, v, l, "text-only"))

    # ---- structs
    nfields = {}
    for name, line, frows in c_structs:
        nfields[name] = 0
        for cont, fname, ftype, fline in frows:
            rows.append(("struct-field", cont, fname, ftype, fline, "parsed"))
            nfields[name] += 1

    # ---- functions
    tfuncs = text_functions(lines)
    for name, line, sig in c_funcs:
        rows.append(("function", HDR, name, sig, line, "parsed"))

    # ---- self-check
    errs = []
    sm_enums = count_enum_members_statemachine(lines)
    got_enums = {(r[1], r[2]) for r in rows if r[0] == "enum-member"}
    n_enum_rows = sum(1 for r in rows if r[0] == "enum-member")
    if sm_enums != got_enums or n_enum_rows != len(sm_enums):
        errs.append(f"enum members: rows {n_enum_rows}, line-scan {len(sm_enums)}; "
                    f"only in rows {sorted(got_enums - sm_enums)[:5]}, only in scan {sorted(sm_enums - got_enums)[:5]}")
    n_def_lines = sum(1 for l in lines if re.match(r"\s*#\s*define\b", l))
    n_def_rows = sum(1 for r in rows if r[0] == "define" and r[1] == HDR)
    if n_def_lines != n_def_rows:
        errs.append(f"defines: #define lines {n_def_lines}, rows {n_def_rows}")
    n_guid_lines = sum(1 for l in lines if l.startswith("DEFINE_GUID("))
    n_guid_rows = sum(1 for r in rows if r[0] == "define" and r[1] == "DEFINE_GUID")
    if n_guid_lines != n_guid_rows:
        errs.append(f"DEFINE_GUID: lines {n_guid_lines}, rows {n_guid_rows}")
    n_td = sum(1 for l in lines if re.match(r"typedef\s+struct\b", l))
    if n_td != len(c_structs):
        errs.append(f"structs: `typedef struct` lines {n_td}, libclang structs {len(c_structs)}")
    sm_fields = count_struct_fields_statemachine(lines)
    if sm_fields != nfields:
        diff = {k: (sm_fields.get(k), nfields.get(k)) for k in set(sm_fields) | set(nfields)
                if sm_fields.get(k) != nfields.get(k)}
        errs.append(f"struct fields (line-scan vs libclang) differ: {diff}")
    if set(tfuncs) != {f[0] for f in c_funcs}:
        errs.append(f"functions: text {sorted(set(tfuncs) ^ {f[0] for f in c_funcs})}")
    for f in c_funcs:
        if tfuncs.get(f[0]) != f[1]:
            errs.append(f"function {f[0]}: text line {tfuncs.get(f[0])} != libclang line {f[1]}")
    if len(set((r[0], r[1], r[2], r[4]) for r in rows)) != len(rows):
        errs.append("duplicate (kind, container, name, line) rows")
    # every ref must open: line exists and (for named items) the name occurs on that line or the next two
    for r in rows:
        ln = r[4]
        if not (1 <= ln <= len(lines)):
            errs.append(f"ref out of range: {r}")
            continue
        window = " ".join(lines[ln - 1: ln + 2])
        nm = r[2]
        if r[0] == "struct-field" and not re.search(r"\b" + re.escape(nm) + r"\b", window):
            errs.append(f"ref does not show the name: {r}")
        elif r[0] != "struct-field" and nm not in window:
            errs.append(f"ref does not show the name: {r}")
    if errs:
        die(4, "self-check failed:\n  " + "\n  ".join(errs))

    # ---- docs list
    idx_txt = index_md.read_text(encoding="utf-8")
    idx_listed = len(re.findall(r"\b(?:NF|NE|NS):virtdisk", idx_txt)) + \
        len(re.findall(r"\]\((?:[^)]*)(?:nf|ne|ns)-virtdisk", idx_txt))
    h_enum = {r[1] for r in rows if r[0] == "enum-member"}
    h_struct = {name for name, _, _ in c_structs}
    h_func = {f[0] for f in c_funcs}
    h_line = {}
    for r in rows:
        if r[0] == "enum-member":
            h_line.setdefault(("enum", r[1]), r[4])
    for name, line, _ in c_structs:
        h_line[("struct", name)] = line
    for f in c_funcs:
        h_line[("function", f[0])] = f[1]
    drows, doc_seen = [], set()
    for p in sorted(pagepaths):
        fm = front(docroot / p)
        uid = fm.get("UID", "")
        m = re.match(r"(NF|NE|NS):virtdisk\.(\w+?)(?:~r\d+)?$", uid)  # ~rN is a page revision suffix
        if not m:
            die(3, f"{p}: UID {uid!r} not of the form NF|NE|NS:virtdisk.<name>")
        kind = {"NF": "function", "NE": "enum", "NS": "struct"}[m.group(1)]
        name = strip_us(m.group(2)) if kind != "function" else m.group(2)
        key = (kind, name)
        if key in doc_seen:
            die(3, f"{p}: duplicate doc entry {key}")
        doc_seen.add(key)
        hl = h_line.get(key)
        drows.append((kind, name, "yes" if hl else "no", f"{HDR}:{hl}" if hl else "", p, "parsed"))
    for key, hl in sorted(h_line.items()):
        if key not in doc_seen:
            drows.append((key[0], key[1], "yes", f"{HDR}:{hl}", "", "parsed"))
    drows.sort(key=lambda r: (r[0], r[1]))

    if args.out_dir:
        outdir = Path(args.out_dir)
    else:
        outdir = repo / ".corpus-work" / "vhdx" / "lists" / "recipe"
    outdir.mkdir(parents=True, exist_ok=True)
    order = {"enum-member": 0, "define": 1, "struct-field": 2, "function": 3}
    rows.sort(key=lambda r: (order[r[0]], r[4], r[1], r[2]))
    with open(outdir / "virtdisk-api.tsv", "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, delimiter="\t", lineterminator="\n")
        w.writerow(OUT_COLS)
        for r in rows:
            item, group, value = r[2], f"{r[0]} {r[1]}", r[3]
            w.writerow([item, group, value, f"{item}|{group}|{value}", f"{SRC_NAME}:{HDR}:{r[4]}", r[5], ""])
    with open(outdir / "virtdisk-api-docs.tsv", "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, delimiter="\t", lineterminator="\n")
        w.writerow(OUT_COLS)
        for r in drows:
            item, group, value = r[1], r[0], r[2]
            ref = f"{SRC_NAME}:{r[3]}" if r[3] else f"{DOC_NAME}:{r[4]}:1"
            w.writerow([item, group, value, f"{item}|{group}|{value}", ref, r[5], f"doc page: {r[4] or 'none'}"])

    hdr_no_doc = [r for r in drows if r[4] == ""]
    doc_no_hdr = [r for r in drows if r[2] == "no"]
    counts = {k: sum(1 for r in rows if r[0] == k) for k in order}
    print(f"ok: {len(rows)} rows {counts}; text-only enum members {text_only_enum}; "
          f"structs {len(c_structs)}; docs rows {len(drows)}; index.md lists {idx_listed} virtdisk items")
    print(f"header items with no doc page ({len(hdr_no_doc)}): " + ", ".join(f"{r[0]}:{r[1]}" for r in hdr_no_doc))
    print(f"doc pages with no header item ({len(doc_no_hdr)}): " + ", ".join(f"{r[0]}:{r[1]}" for r in doc_no_hdr))
    return len(rows)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--src", default=default_src())
    ap.add_argument("--repo", default=str(Path(__file__).resolve().parents[4]))
    ap.add_argument("--version", "--at-version", "--at-tag", dest="at_version", default=None)
    ap.add_argument("--out-dir", default=None)
    a = ap.parse_args()
    try:
        run(a)
    except Fail as e:
        print(f"error: {e}", file=sys.stderr)
        sys.exit(e.code)
    except ci.LibclangError as e:
        print(f"error: libclang not usable: {e}", file=sys.stderr)
        sys.exit(2)


if __name__ == "__main__":
    main()
