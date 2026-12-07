#!/usr/bin/env python3
"""Extract the ext4 inode-flag anchor list (corpus-discover step 2, list: inode-flags).

Run (Git Bash on Windows; libclang from the corpus venv):
    ~/.venvs/corpus/Scripts/python -I tools/corpus/ext4/anchors/inode_flags.py \
        [--src-root DIR] [--linux-tag v7.3] [--e2fsprogs-tag v1.47.4] \
        --out catalog/ext4/anchors/inode-flags.tsv

Needs: Python 3 with the `clang` package (libclang bindings). Nothing else.
Sources: <src-root>/linux/<tag> and <src-root>/e2fsprogs/<tag> (default src-root: $CORPUS_SRC or
~/.cache/corpus-src). If the tree <src-root>/<name>/<tag> does not exist, files are read with
`git show <tag>:<path>` from any git checkout found directly under <src-root>/<name>/.

Method: narrow by text (the six known files), strip `#include` lines (line numbers kept), parse
each file alone with libclang (detailed preprocessing record) in a child process with a 60 s
limit (600 s in total) and take #define macros and enum members from the AST. The e2fsprogs
flag-name table in lib/e2p/pf.c is read by text (`how` = text-only).
Self-check: a plain-text count of the matching #define lines, an enum member count by a second
text pass, and a table row count by a second text pass must equal the parsed counts.
Exit status is non-zero on any missing file/enum/table, parse failure, timeout, unresolved
value, or self-check mismatch. Nothing is printed as a default or ABSENT in place of an error.
"""
import argparse
import multiprocessing
import os
import re
import subprocess
import sys
import time

PER_FILE_LIMIT = 60
TOTAL_LIMIT = 600


class Fail(Exception):
    pass


# ---------------------------------------------------------------- source access
def read_source(root, name, tag, rel):
    tree = os.path.join(root, name, tag)
    if os.path.isdir(tree):
        p = os.path.join(tree, rel)
        if not os.path.isfile(p):
            raise Fail("missing file %s:%s at %s" % (name, rel, tag))
        with open(p, "rb") as f:
            return f.read().decode("utf-8", "replace")
    base = os.path.join(root, name)
    if os.path.isdir(base):
        for d in sorted(os.listdir(base)):
            g = os.path.join(base, d)
            if os.path.exists(os.path.join(g, ".git")):
                r = subprocess.run(["git", "-C", g, "show", "%s:%s" % (tag, rel)],
                                   capture_output=True)
                if r.returncode != 0:
                    raise Fail("git show %s:%s failed in %s: %s" %
                               (tag, rel, g, r.stderr.decode("utf-8", "replace").strip()))
                return r.stdout.decode("utf-8", "replace")
    raise Fail("no tree %s and no git checkout under %s" % (tree, base))


# ---------------------------------------------------------------- libclang worker
def _parse_worker(text, fname, anchor, q, defines=()):
    try:
        import clang.cindex as ci
        stripped = "\n".join("" if re.match(r"\s*#\s*include\b", l) else l
                             for l in text.split("\n"))
        idx = ci.Index.create()
        tu = idx.parse(fname, args=["-x", "c", "-ferror-limit=0"] + list(defines),
                       unsaved_files=[(fname, stripped)],
                       options=ci.TranslationUnit.PARSE_DETAILED_PROCESSING_RECORD)
        for d in tu.diagnostics:
            if d.severity >= ci.Diagnostic.Fatal:
                raise RuntimeError("fatal diagnostic: %s" % d.spelling)
        macros, enums = [], []
        for c in tu.cursor.get_children():
            if c.location.file is None or c.location.file.name != fname:
                continue
            if c.kind == ci.CursorKind.MACRO_DEFINITION:
                toks = [t.spelling for t in c.get_tokens() if t.kind != ci.TokenKind.COMMENT]
                macros.append((c.spelling, c.location.line, toks[1:]))
        if anchor:
            # The enum is parsed on its own: a whole-file AST loses declarations after
            # constructs that need kernel headers, but a standalone enum needs none.
            m = next((m for m in re.finditer(r"enum\s*\w*\s*\{.*?\};", text, flags=re.S)
                      if re.search(chr(92) + "b" + anchor + chr(92) + "b", m.group(0))), None)
            # No such enum is not an error here: before the enum form the caller finds #define macros (see extract).
            if m is not None:
                line = text.count(chr(10), 0, m.start())
                snip = chr(10) * line + m.group(0)
                tu2 = idx.parse(fname, args=["-x", "c"], unsaved_files=[(fname, snip)])
                for d in tu2.diagnostics:
                    if d.severity >= ci.Diagnostic.Error:
                        raise RuntimeError("enum parse error: %s" % d.spelling)
                for c in tu2.cursor.get_children():
                    if c.kind == ci.CursorKind.ENUM_DECL:
                        enums.append([(k.spelling, k.enum_value, k.location.line)
                                      for k in c.get_children()
                                      if k.kind == ci.CursorKind.ENUM_CONSTANT_DECL])
        q.put(("ok", macros, enums))
    except BaseException as e:  # report, never swallow
        q.put(("err", "%s: %s" % (type(e).__name__, e)))


def parse_file(text, fname, deadline, anchor=None, defines=()):
    left = deadline - time.time()
    if left <= 0:
        raise Fail("total time limit %d s exceeded before parsing %s" % (TOTAL_LIMIT, fname))
    limit = min(PER_FILE_LIMIT, left)
    q = multiprocessing.Queue()
    p = multiprocessing.Process(target=_parse_worker, args=(text, fname, anchor, q, defines))
    p.start()
    try:
        res = q.get(timeout=limit)
    except Exception:
        p.terminate()
        p.join()
        raise Fail("parse of %s timed out after %d s" % (fname, limit))
    p.join()
    if res[0] != "ok":
        raise Fail("parse of %s failed: %s" % (fname, res[1]))
    return res[1], res[2]


# ---------------------------------------------------------------- values
def evaluate(toks, env, what):
    parts = []
    for t in toks:
        if re.fullmatch(r"0[xX][0-9a-fA-F]+[uUlL]*|\d+[uUlL]*", t):
            parts.append(str(int(re.sub(r"[uUlL]+$", "", t), 0)))
        elif re.fullmatch(r"[A-Za-z_]\w*", t):
            if t not in env:
                raise Fail("cannot resolve %s in value of %s" % (t, what))
            parts.append(str(env[t]))
        elif t in ("(", ")", "|", "&", "~", "<<", ">>", "+", "-"):
            parts.append(t)
        else:
            raise Fail("unsupported token %r in value of %s" % (t, what))
    if not parts:
        raise Fail("empty value for %s" % what)
    v = eval("".join(parts), {"__builtins__": {}}, {})  # tokens validated above
    return v & 0xFFFFFFFF


def hexs(v):
    return "0x%08X" % v if v > 9 or v < 0 else str(v)


# ---------------------------------------------------------------- text helpers
def strip_comments(s):
    s = re.sub(r"/\*.*?\*/", " ", s, flags=re.S)
    return re.sub(r"//[^\n]*", " ", s)


def text_defines(text):
    """name -> list of (line, body) for every #define, continuation lines joined."""
    out = []
    lines = text.split("\n")
    i = 0
    while i < len(lines):
        m = re.match(r"\s*#\s*define\s+(\w+)(.*)$", lines[i])
        if m:
            start, body = i + 1, m.group(2)
            while body.rstrip().endswith("\\") and i + 1 < len(lines):
                i += 1
                body = body.rstrip()[:-1] + " " + lines[i]
            out.append((m.group(1), start, strip_comments(body).strip()))
        i += 1
    return out


def text_enum_members(text, anchor):
    """Second pass: members of the first enum that contains `anchor`, by text."""
    for m in re.finditer(r"enum\s*(\w*)\s*\{(.*?)\};", text, flags=re.S):
        body = strip_comments(m.group(2))
        if re.search(r"\b%s\b" % anchor, body):
            return [x.split("=")[0].strip() for x in body.split(",") if x.strip()]
    raise Fail("no enum containing %s found by text" % anchor)


# ---------------------------------------------------------------- rows
class Rows:
    def __init__(self):
        self.rows = []

    def add(self, item, group, value, ref, how, notes=""):
        self.rows.append((item, group, value, ref, how, notes))


def macro_map(macros):
    return {n: (ln, toks) for n, ln, toks in macros}


def build_env(macros_by_file):
    env = {}
    pending = []
    for macros in macros_by_file:
        for n, ln, toks in macros:
            pending.append((n, toks))
    for _ in range(10):  # resolve in passes; values never depend on order of definition
        left = []
        for n, toks in pending:
            try:
                env[n] = evaluate(toks, env, n)
            except Fail:
                left.append((n, toks))
        if len(left) == len(pending):
            break
        pending = left
    return env


def is_literal_expr(body):
    """A define body made only of numeric literals and operators (an old-style literal mask value)."""
    body = re.sub(r"/\*.*?\*/", " ", body)
    return bool(re.search(r"\d", body)) and not re.search(r"[A-Za-z_]", re.sub(r"\b0[xX][0-9a-fA-F]+[uUlL]*\b", "", body))


def is_flag_expr(body, flag_names):
    toks = re.findall(r"[A-Za-z_]\w*|0[xX][0-9a-fA-F]+|\d+", body)
    ids = [t for t in toks if re.match(r"[A-Za-z_]", t)]
    return bool(ids) and all(t in flag_names for t in ids)


def extract(root, ltag, etag, deadline):
    rows = Rows()
    selfcheck = []

    def check(label, parsed, text):
        ok = parsed == text
        selfcheck.append((label, parsed, text, ok))

    # ---- linux fs/ext4/ext4.h
    rel = "fs/ext4/ext4.h"
    txt = read_source(root, "linux", ltag, rel)
    # -D__KERNEL__: older ext4.h keeps the in-memory part (and EXT4_ENC_STRICT_MODE_FL) under #ifdef __KERNEL__
    macros, enums = parse_file(txt, "ext4.h", deadline, "EXT4_STATE_NEW", ("-D__KERNEL__",))
    env = build_env([macros])
    defs = text_defines(txt)
    mm = macro_map(macros)
    flags = [n for n, ln, t in macros if re.fullmatch(r"EXT4_\w+_FL", n)]
    if not flags:
        raise Fail("no EXT4_*_FL macros parsed in %s at %s" % (rel, ltag))
    flagset = set(flags)
    masks = []
    for n, ln, toks in macros:
        if n in flagset:
            continue
        if re.fullmatch(r"EXT4_FL_\w+|EXT4_\w*FLMASK|EXT4_\w+_MUT_EXCL", n):
            masks.append(n)
    for n in flags:
        ln, toks = mm[n]
        rows.add(n, "flag", hexs(env[n]), "linux:%s:%d" % (rel, ln), "parsed")
    for n in masks:
        ln, toks = mm[n]
        expr = " ".join(toks)
        rows.add(n, "mask", hexs(evaluate(toks, env, n)), "linux:%s:%d" % (rel, ln), "parsed",
                 "expression: " + expr)
    fts = [n for n, ln, t in macros if re.fullmatch(r"EXT4_FT_\w+", n)]
    if not fts:
        print("SKIP: no EXT4_FT_* macros in %s at %s: file-type rows not written" % (rel, ltag), file=sys.stderr)
    for n in fts:
        ln, toks = mm[n]
        rows.add(n, "file-type", hexs(env[n]) if env[n] > 9 else str(env[n]),
                 "linux:%s:%d" % (rel, ln), "parsed")
    st = [e for e in enums if any(m[0] == "EXT4_STATE_NEW" for m in e)]
    state_macros = [n for n, ln, t in macros if re.fullmatch(r"EXT4_STATE_\w+", n)]
    if len(st) > 1 or (not st and not state_macros):
        raise Fail("expected one enum containing EXT4_STATE_NEW (or EXT4_STATE_* #define macros) in %s at %s, found %d"
                   % (rel, ltag, len(st)))
    if st:
        for n, v, ln in st[0]:
            rows.add(n, "state", str(v), "linux:%s:%d" % (rel, ln), "parsed", "bit number in i_state_flags")
    else:
        print("NOTE: %s at %s has no EXT4_STATE_* enum; the #define form (i_state masks) is read" % (rel, ltag),
              file=sys.stderr)
        for n in state_macros:
            ln, toks = mm[n]
            rows.add(n, "state", hexs(env[n]), "linux:%s:%d" % (rel, ln), "parsed",
                     "mask in i_state (#define form, before the bit-number enum)")
    # self-check (text)
    t_flags = [n for n, ln, b in defs if re.fullmatch(r"EXT4_\w+_FL", n)]
    check("linux ext4.h #define EXT4_*_FL", len(flags), len(t_flags))
    t_ft = [n for n, ln, b in defs if re.fullmatch(r"EXT4_FT_\w+", n)]
    check("linux ext4.h #define EXT4_FT_*", len(fts), len(t_ft))
    known = set(t_flags)
    t_masks = []
    changed = True
    while changed:
        changed = False
        for n, ln, b in defs:
            if n not in known and re.fullmatch(r"EXT4_\w+", n) and (
                    is_flag_expr(b, known) or (re.fullmatch(r"EXT4_FL_\w+|EXT4_\w*FLMASK|EXT4_\w+_MUT_EXCL", n)
                                               and is_literal_expr(b))):
                known.add(n)
                t_masks.append(n)
                changed = True
    check("linux ext4.h masks (define bodies made only of EXT4_*_FL)", len(masks), len(t_masks))
    if st:
        check("linux ext4.h enum EXT4_STATE_* members", len(st[0]),
              len(text_enum_members(txt, "EXT4_STATE_NEW")))
    else:
        check("linux ext4.h #define EXT4_STATE_*", len(state_macros),
              len([1 for n, ln, b in defs if re.fullmatch(r"EXT4_STATE_\w+", n)]))

    # ---- linux uapi fs.h
    rel = "include/uapi/linux/fs.h"
    try:
        txt = read_source(root, "linux", ltag, rel)
    except Fail:
        print("SKIP: optional input %s is not present at %s; the FS_*_FL macros are read in include/linux/fs.h"
              % (rel, ltag), file=sys.stderr)
        rel = "include/linux/fs.h"
        txt = read_source(root, "linux", ltag, rel)
    macros, enums = parse_file(txt, "fs.h", deadline)
    env_u = build_env([macros])
    mm = macro_map(macros)
    defs = text_defines(txt)
    ufl = [n for n, ln, t in macros if re.fullmatch(r"FS_\w+_FL", n)]
    ufm = [n for n, ln, t in macros if re.fullmatch(r"FS_FL_\w+", n)]
    if not ufl:
        raise Fail("no FS_*_FL macros in %s" % rel)
    for n in ufl:
        ln, toks = mm[n]
        note = "same bit as FS_INDEX_FL" if n == "FS_BTREE_FL" else ""
        rows.add(n, "uapi", hexs(env_u[n]), "linux:%s:%d" % (rel, ln), "parsed", note)
    for n in ufm:
        ln, toks = mm[n]
        rows.add(n, "uapi", hexs(env_u[n]), "linux:%s:%d" % (rel, ln), "parsed", "mask")
    check("linux fs.h #define FS_*_FL", len(ufl),
          len([1 for n, ln, b in defs if re.fullmatch(r"FS_\w+_FL", n)]))
    check("linux fs.h #define FS_FL_*", len(ufm),
          len([1 for n, ln, b in defs if re.fullmatch(r"FS_FL_\w+", n)]))

    # ---- e2fsprogs lib/ext2fs/ext2_fs.h
    rel = "lib/ext2fs/ext2_fs.h"
    txt = read_source(root, "e2fsprogs", etag, rel)
    macros, enums = parse_file(txt, "ext2_fs.h", deadline)
    env_e = build_env([macros])
    mm = macro_map(macros)
    defs = text_defines(txt)
    efl = [n for n, ln, t in macros if re.fullmatch(r"(EXT[234]|FS)_\w+_FL", n)]
    emk = [n for n, ln, t in macros if re.fullmatch(r"EXT2_FL_\w+", n)]
    eft = [n for n, ln, t in macros if re.fullmatch(r"EXT2_FT_\w+", n)]
    if not efl or not eft:
        raise Fail("no EXT[234]_*_FL or EXT2_FT_* macros in %s" % rel)
    for n in efl:
        ln, toks = mm[n]
        note = ""
        if n == "EXT4_ENC_STRICT_MODE_FL":
            note = "not an i_flags bit: s_encoding_flags"
        elif n == "EXT2_BTREE_FL":
            note = "same bit as EXT2_INDEX_FL"
        rows.add(n, "flag", hexs(env_e[n]), "e2fsprogs:%s:%d" % (rel, ln), "parsed", note)
    for n in emk:
        ln, toks = mm[n]
        rows.add(n, "mask", hexs(env_e[n]), "e2fsprogs:%s:%d" % (rel, ln), "parsed", "literal mask value")
    for n in eft:
        ln, toks = mm[n]
        rows.add(n, "file-type", str(env_e[n]), "e2fsprogs:%s:%d" % (rel, ln), "parsed")
    check("e2fsprogs ext2_fs.h #define EXT[234]_*_FL / FS_*_FL", len(efl),
          len([1 for n, ln, b in defs if re.fullmatch(r"(EXT[234]|FS)_\w+_FL", n)]))
    check("e2fsprogs ext2_fs.h #define EXT2_FL_*", len(emk),
          len([1 for n, ln, b in defs if re.fullmatch(r"EXT2_FL_\w+", n)]))
    check("e2fsprogs ext2_fs.h #define EXT2_FT_*", len(eft),
          len([1 for n, ln, b in defs if re.fullmatch(r"EXT2_FT_\w+", n)]))

    # ---- e2fsprogs lib/e2p/pf.c (text-only table)
    rel = "lib/e2p/pf.c"
    txt = read_source(root, "e2fsprogs", etag, rel)
    lines = txt.split("\n")
    # entries under #ifdef ENABLE_COMPRESSION are not compiled in; blank them and any other directive line
    off_blk = False
    for i, l in enumerate(lines):
        if re.match(r"\s*#\s*ifdef\s+ENABLE_COMPRESSION\b", l):
            off_blk = True
            print("NOTE: %s:%d: entries under #ifdef ENABLE_COMPRESSION are not read (not compiled in)" % (rel, i + 1), file=sys.stderr)
            lines[i] = ""
        elif off_blk:
            if re.match(r"\s*#\s*endif\b", l):
                off_blk = False
            lines[i] = ""
        elif re.match(r"\s*#", l):
            lines[i] = ""
    start = next((i for i, l in enumerate(lines) if re.search(r"flags_name\s+flags_array\s*\[\s*\]\s*=\s*\{", l)), None)
    if start is None:
        raise Fail("flags_array table not found in %s at %s" % (rel, etag))
    end = next((i for i in range(start, len(lines)) if re.match(r"\s*\{\s*0\s*,\s*NULL\s*,\s*NULL\s*\}", lines[i])), None)
    if end is None:
        raise Fail("flags_array terminator not found in %s" % rel)
    n_tab = 0
    for i in range(start + 1, end):
        m = re.match(r'\s*\{\s*(\w+)\s*,\s*"([^"]*)"\s*,\s*"([^"]*)"\s*\}\s*,', lines[i])
        if not m:
            if lines[i].strip():
                raise Fail("unparsed line in flags_array at %s:%d: %r" % (rel, i + 1, lines[i]))
            continue
        sym, short, long_ = m.groups()
        if sym not in env_e:
            raise Fail("cannot resolve %s used in %s:%d" % (sym, rel, i + 1))
        rows.add(sym, "e2p-name", hexs(env_e[sym]), "e2fsprogs:%s:%d" % (rel, i + 1), "text-only",
                 "lsattr letter %s; long name %s" % (short, long_))
        n_tab += 1
    second = len(re.findall(r'\{\s*\w+\s*,\s*"[^"]*"\s*,\s*"[^"]*"\s*\}', "\n".join(lines[start:end])))
    check("e2fsprogs pf.c flags_array rows", n_tab, second)

    return rows.rows, selfcheck


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--src-root", default=os.environ.get("CORPUS_SRC") or
                    os.path.join(os.path.expanduser("~"), ".cache", "corpus-src"))
    ap.add_argument("--linux-tag", default="v7.3")
    ap.add_argument("--e2fsprogs-tag", default="v1.47.4")
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    deadline = time.time() + TOTAL_LIMIT
    try:
        rows, sc = extract(a.src_root, a.linux_tag, a.e2fsprogs_tag, deadline)
    except Fail as e:
        print("inode_flags: FAIL: %s" % e, file=sys.stderr)
        return 2
    bad = False
    for label, p, t, ok in sc:
        print("self-check %s: parsed=%d text=%d %s" % (label, p, t, "OK" if ok else "MISMATCH"),
              file=sys.stderr)
        bad = bad or not ok
    if bad:
        print("inode_flags: FAIL: self-check mismatch", file=sys.stderr)
        return 3
    rows.sort(key=lambda r: (r[1], r[0], r[3]))
    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    with open(a.out, "w", encoding="utf-8", newline="\n") as f:
        f.write("item\tgroup\tvalue\tref\thow\tnotes\n")
        for r in rows:
            f.write("\t".join(r) + "\n")
    print("inode_flags: wrote %d rows to %s" % (len(rows), a.out), file=sys.stderr)
    return 0


if __name__ == "__main__":
    multiprocessing.freeze_support()
    sys.exit(main())
