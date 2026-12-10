#!/usr/bin/env python3
"""Anchor list `qemu-img` (recipe list) for the vhdx corpus: the qemu options a VHDX writer recipe can name,
parsed from the pinned qemu source (qemu/v11.1.4 in catalog/vhdx/sources.json), never retyped.

Run (from the repository root):
    PYTHONUTF8=1 python tools/corpus/vhdx/anchors/qemu_img_opts.py --src-root DIR --repo-root DIR [--out FILE]

  --src-root   source cache root (folder holding qemu/<tag>/); default $CORPUS_SRC or ~/.cache/corpus-src.
  --repo-root  repository root (needs catalog/vhdx/sources.json).
  --out        TSV to write (default <repo-root>/.corpus-work/vhdx/lists/recipe/qemu-img.tsv).

Columns: item, group, value, key, ref, how, notes.  key = item|group|value; ref = qemu:path:line; how = parsed.
Groups: `qemu vhdx create option` (QemuOptsList vhdx_create_opts, block/vhdx.c), `qemu vhdx create option (qapi)`
(BlockdevCreateOptionsVhdx fields, qapi/block-core.json), `qemu-img <subcommand>` (option lines of docs/tools/qemu-img.rst
for create, convert, resize, check, amend, measure, info), `qemu vhdx driver` (BlockDriver bdrv_vhdx callbacks: present or absent).
Exit codes: 0 ok; 3 a source file/section is missing or nothing parsed.
"""
import argparse
import json
import os
import re
import sys

OUT_COLS = ["item", "group", "value", "key", "ref", "how", "notes"]
SUBCMDS = ["create", "convert", "resize", "check", "amend", "measure", "info"]
WANT_CB = [".bdrv_co_create", ".bdrv_co_create_opts", ".bdrv_co_check", ".bdrv_co_truncate", ".bdrv_co_amend",
           ".bdrv_amend_options", ".bdrv_co_get_info", ".bdrv_reopen_prepare", ".bdrv_has_zero_init", ".create_opts"]


class Fail(Exception):
    pass


def clean(s):
    return re.sub(r"[\t\r\n]+", " ", str(s)).strip()


def lines(root, rel):
    p = os.path.join(root, rel)
    if not os.path.isfile(p):
        raise Fail("missing file: " + p)
    with open(p, encoding="utf-8", newline="") as f:
        return f.read().replace("\r\n", "\n").split("\n")


def find_repo(arg):
    return os.path.abspath(arg)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--src-root", default=os.environ.get("CORPUS_SRC") or os.path.join(os.path.expanduser("~"), ".cache", "corpus-src"))
    ap.add_argument("--repo-root", required=True)
    ap.add_argument("--out")
    a = ap.parse_args()
    repo = find_repo(a.repo_root)
    out = a.out or os.path.join(repo, ".corpus-work", "vhdx", "lists", "recipe", "qemu-img.tsv")
    try:
        with open(os.path.join(repo, "catalog", "vhdx", "sources.json"), encoding="utf-8") as f:
            srcs = json.load(f)
        q = [s for s in srcs["sources"] if s.get("name") == "qemu"] if isinstance(srcs, dict) else [s for s in srcs if s.get("name") == "qemu"]
        if not q:
            raise Fail("no qemu source in sources.json")
        tag = q[0]["tag"]
        root = os.path.join(a.src_root, "qemu", tag)
        rows = []

        def add(item, group, value, ref, notes):
            rows.append([clean(item), group, clean(value), "%s|%s|%s" % (clean(item), group, clean(value)), "qemu:" + ref, "parsed", clean(notes)])

        # --- vhdx.c: defines, create opts, driver callbacks
        vc = lines(root, "block/vhdx.c")
        defs = {}
        for i, l in enumerate(vc):
            m = re.match(r'#define\s+(VHDX_BLOCK_OPT_\w+)\s+"([^"]+)"', l)
            if m:
                defs[m.group(1)] = m.group(2)
        vh = lines(root, "block/vhdx.h")
        dls = None
        for l in vh:
            m = re.match(r"#define\s+DEFAULT_LOG_SIZE\s+(\d+)", l)
            if m:
                dls = m.group(1)
        generic = {"BLOCK_OPT_SIZE": "size", "BLOCK_OPT_SUBFMT": "subformat"}
        start = next((i for i, l in enumerate(vc) if "QemuOptsList vhdx_create_opts = {" in l), None)
        if start is None:
            raise Fail("vhdx_create_opts not found")
        i = start + 2
        while i < len(vc) and "{ NULL }" not in vc[i]:
            if re.match(r"\s*\.name\s*=", vc[i]):
                ln = i + 1
                nm = re.search(r"=\s*(\w+)", vc[i]).group(1)
                name = defs.get(nm) or generic.get(nm)
                if name is None:
                    raise Fail("unknown option macro " + nm)
                j = i
                blk = []
                while j < len(vc) and not re.match(r"\s*\}", vc[j]):
                    blk.append(vc[j])
                    j += 1
                text = " ".join(blk)
                ty = re.search(r"\.type\s*=\s*QEMU_OPT_(\w+)", text).group(1).lower()
                dv = re.search(r"\.def_value_str\s*=\s*stringify\((\w+)\)", text)
                dflt = "none"
                if dv:
                    dflt = dls if dv.group(1) == "DEFAULT_LOG_SIZE" else dv.group(1)
                hm = re.search(r"\.help\s*=\s*((?:\s*\"[^\"]*\"\s*)+)", text)
                help_ = "".join(re.findall(r'"([^"]*)"', hm.group(1))) if hm else ""
                add(name, "qemu vhdx create option", ty, "block/vhdx.c:%d" % ln,
                    "qemu-img -o %s=...; macro %s; default: %s; help: %s" % (name, nm, dflt, help_))
            i += 1
        # driver callbacks
        bd = next((i for i, l in enumerate(vc) if "static BlockDriver bdrv_vhdx" in l), None)
        if bd is None:
            raise Fail("bdrv_vhdx not found")
        end = next(i for i in range(bd, len(vc)) if vc[i].startswith("};"))
        found = {}
        for i in range(bd, end):
            m = re.match(r"\s*(\.\w+)\s*=\s*(\S+?),?\s*$", vc[i])
            if m:
                found[m.group(1)] = (i + 1, m.group(2))
        for cb in WANT_CB:
            if cb in found:
                add(cb, "qemu vhdx driver", "present", "block/vhdx.c:%d" % found[cb][0], "BlockDriver bdrv_vhdx member = %s" % found[cb][1])
            else:
                add(cb, "qemu vhdx driver", "absent", "block/vhdx.c:%d" % (bd + 1), "not a member of bdrv_vhdx: the driver does not implement it (so the qemu-img subcommand relying on it cannot act on vhdx)")
        # --- QAPI
        bj = lines(root, "qapi/block-core.json")
        s = next((i for i, l in enumerate(bj) if "{ 'struct': 'BlockdevCreateOptionsVhdx'" in l), None)
        if s is None:
            raise Fail("BlockdevCreateOptionsVhdx not found")
        # doc comment above
        d = s - 1
        while d > 0 and not bj[d - 1].startswith("##"):
            d -= 1
        doc = {}
        cur = None
        for l in bj[d:s]:
            m = re.match(r"#\s+@([\w-]+):\s*(.*)", l)
            if m:
                cur = m.group(1)
                doc[cur] = m.group(2)
            elif cur and re.match(r"#\s{2,}\S", l):
                doc[cur] += " " + l[1:].strip()
            elif re.match(r"#\s*$", l):
                cur = None
        k = s + 1
        while k < len(bj):
            for m in re.finditer(r"'(\*?)([\w-]+)':\s*'([\w\[\]]+)'", bj[k]):
                opt, nm, ty = m.group(1), m.group(2), m.group(3)
                add(nm, "qemu vhdx create option (qapi)", ty, "qapi/block-core.json:%d" % (k + 1),
                    "BlockdevCreateOptionsVhdx; %s; doc: %s" % ("optional" if opt else "required", doc.get(nm, "")))
            if "}" in bj[k] and k > s and bj[k].rstrip().endswith("} }"):
                break
            k += 1
        es = next((i for i, l in enumerate(bj) if "{ 'enum': 'BlockdevVhdxSubformat'" in l), None)
        if es is None:
            raise Fail("BlockdevVhdxSubformat not found")
        vals = re.search(r"\[(.*?)\]", bj[es + 1]).group(1).replace("'", "").replace(",", "|").replace(" ", "")
        add("subformat", "qemu vhdx create option (qapi)", "enum " + vals, "qapi/block-core.json:%d" % (es + 1), "BlockdevVhdxSubformat values")
        # --- qemu-img.rst
        rl = lines(root, "docs/tools/qemu-img.rst")
        for i, l in enumerate(rl):
            m = re.match(r"\.\. option:: (\w+)(\s.*)?$", l)
            if not m or m.group(1) not in SUBCMDS:
                continue
            sub, sig = m.group(1), m.group(2) or ""
            body = []
            for l2 in rl[i + 1:]:
                if l2.startswith(".. "):
                    break
                body.append(l2.strip())
            first = " ".join(x for x in body if x)[:200]
            grp = "qemu-img " + sub
            add(sub, grp, "subcommand", "docs/tools/qemu-img.rst:%d" % (i + 1), "syntax: %s%s; doc: %s" % (sub, sig, first))
            rest = sig
            for om in re.finditer(r"(?<![\w-])(--?[A-Za-z][\w-]*)(=[A-Z_]+|\s+\[[^\]]*\]|\s+[A-Z_]+\b)?", sig):
                opt, val = om.group(1), (om.group(2) or "").strip()
                val = val.lstrip("=")
                if val.startswith("["):
                    val = re.sub(r"\s*\|\s*", "|", val.strip("[]"))
                    if val.isupper():
                        pass
                add(opt, grp, val or "flag", "docs/tools/qemu-img.rst:%d" % (i + 1), "from the %s syntax line" % sub)
                rest = rest.replace(om.group(0), " ", 1)
            for pm in re.finditer(r"(?<![\w-])([A-Z][A-Z_0-9]{2,})\b", rest):
                add(pm.group(1), grp, "positional", "docs/tools/qemu-img.rst:%d" % (i + 1), "positional operand on the %s syntax line" % sub)
        for i, l in enumerate(rl):
            if "``vhdx``" in l and "support consistency checks" in " ".join(rl[i:i + 2]):
                add("check supports vhdx", "qemu-img check", "doc statement", "docs/tools/qemu-img.rst:%d" % (i + 1), l.strip())
        if not any(r[1].startswith("qemu-img ") for r in rows) or not any(r[1] == "qemu vhdx create option" for r in rows):
            raise Fail("nothing parsed")
        seen = set()
        uniq = []
        for r in rows:
            if r[3] in seen:
                continue
            seen.add(r[3])
            uniq.append(r)
    except Fail as e:
        print("error: %s" % e, file=sys.stderr)
        return 3
    os.makedirs(os.path.dirname(out), exist_ok=True)
    with open(out, "w", encoding="utf-8", newline="\n") as f:
        f.write("\t".join(OUT_COLS) + "\n")
        for r in uniq:
            f.write("\t".join(r) + "\n")
    counts = {}
    for r in uniq:
        counts[r[1]] = counts.get(r[1], 0) + 1
    for g in sorted(counts):
        print("%5d  %s" % (counts[g], g))
    print("%5d  total -> %s" % (len(uniq), out))
    return 0


if __name__ == "__main__":
    sys.exit(main())
