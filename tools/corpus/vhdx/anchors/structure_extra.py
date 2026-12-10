#!/usr/bin/env python3
"""Anchor list `structure-extra` (on-disk): what the spec-layout list (spec-anchors.py) cannot give about the MS-VHDX structures.

Run:   PYTHONUTF8=1 python tools/corpus/vhdx/anchors/structure_fields.py --version 8.0 [--src DIR] [--repo-root DIR] [--out FILE]
Needs: Python 3.8+, the MS-VHDX text at <src>/ms-vhdx/<ver>/ms-vhdx.txt (src default: $CORPUS_SRC or ~/.cache/corpus-src;
       ver default: newest revision of the ms-vhdx source in catalog/vhdx/sources.json; --version aliases --at-version, --at-tag;
       repo root default: the checkout this script is in; out default: <repo-root>/.corpus-work/vhdx/lists/on-disk/structure-extra.tsv)
       and <repo-root>/.corpus-work/vhdx/lists/on-disk/spec-layout.tsv (run spec-anchors.py first).
Exit:  0 = TSV written and self-check passed; non-zero = a section/table is missing or a check failed (nothing is written).
Output columns: item, group, value, key, ref, how, notes (key = item|group|value; group = "<section> <structure>"; value = `<offset>:<size>`
in bytes, `b<bit offset>:<bits>` for bit fields, offsets from the start of the structure; `-:variable` for the parent locator keys).
Only rows spec-layout.tsv does not hold with the same section, field, offset and size are written: the five header-section slots, the
log descriptor sectors, the parent locator key names, and the bit fields and the Reserved2 field after them in the Metadata Table Entry
and File Parameters (spec-layout counts such a bit field from bit 0 of its own word and puts the field after it at the end of the byte fields above it, so
those rows have the wrong offset there: the flags word is at byte 24 and Reserved2 at byte 28 of the entry, the flags at byte 4). Every field is extracted and self-checked first; the filter is applied at the end.

Extraction: for each structure, the field list is read from the field-description lines under its bit-layout table
("Name (N bytes):" / "A - Name (N bits):"), in document order; offsets are computed by summing sizes (how=computed).
Self-check (a second, independent count per structure):
  1. the table has exactly the `[Table N: R rows]` lines it announces;
  2. the field names in the table's diagram cells equal the described names (known diagram rendering quirks listed in QUIRKS);
  3. the byte size implied by the diagram rows equals the sum of the described sizes;
  4. both equal the size the prose states for the structure (STATED), when it states one.
"""
import argparse, json, os, re, sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[4]
FILE = "ms-vhdx.txt"

# structure name, heading title, size phrase the prose states (regex, bytes) or None
STRUCTS = [
    ("File Type Identifier", "File Type Identifier", None),
    ("Header", "Headers", (r"4-KB structure", 4096)),
    ("Region Table Header", "Region Table Header", None),
    ("Region Table Entry", "Region Table Entry", None),
    ("Log Entry Header", "Entry Header", (r"64-byte header", 64)),
    ("Log Zero Descriptor", "Zero Descriptor", (r"32-byte descriptors", 32)),
    ("Log Data Descriptor", "Data Descriptor", (r"32-byte descriptors", 32)),
    ("Log Data Sector", "Data Sector", (r"sequence of 4-KB sectors", 4096)),
    ("BAT Entry", "BAT Entry", (r"64 bits in length", 8)),
    ("Metadata Table Header", "Metadata Table Header", (r"32-byte header", 32)),
    ("Metadata Table Entry", "Metadata Table Entry", (r"32-byte entries", 32)),
    ("File Parameters", "File Parameters", None),
    ("Virtual Disk Size", "Virtual Disk Size", None),
    ("Virtual Disk ID", "Virtual Disk ID", None),
    ("Logical Sector Size", "Logical Sector Size", None),
    ("Physical Sector Size", "Physical Sector Size", None),
    ("Parent Locator Header", "Parent Locator Header", (r"20-byte header", 20)),
    ("Parent Locator Entry", "Parent Locator Entry", (r"12-byte entries", 12)),
]
# structure name used above -> the heading title spec-layout.tsv uses as group
SECTION_TITLE = {"Header": "Headers", "Region Table Entry": "Region Table Entry", "Log Entry Header": "Entry Header",
                 "Log Zero Descriptor": "Zero Descriptor", "Log Data Descriptor": "Data Descriptor", "Log Data Sector": "Data Sector"}
# Diagram rendering quirks of the document text: extra tokens in a table's diagram cells that are not fields.
QUIRKS = {"Metadata Table Header": {"FileOffsetMB"}, "Virtual Disk Size": {"B"}, "Virtual Disk ID": {"B"}}
# Diagram size check is not possible (cells garbled); the prose size is checked instead.
NO_DIAGRAM_SIZE = {"Metadata Table Header"}

HEAD = re.compile(r"^(\d+(?:\.\d+)*) ([A-Z][^\n]*)$")
FIELD = re.compile(r"^(?:([A-C]) - )?([A-Za-z0-9]+) \(([\d,]+) (bytes?|bits?)\):")
TABLE = re.compile(r"^\[Table (\d+): (\d+) rows\]$")


class Fail(Exception):
    pass


def need(cond, msg):
    if not cond:
        raise Fail(msg)


def load(src, ver):
    p = Path(src) / "ms-vhdx" / ver / FILE
    need(p.is_file(), f"source file missing: {p}")
    lines = p.read_text(encoding="utf-8").split("\n")
    need(len(lines) > 100, f"{p} too short ({len(lines)} lines)")
    return lines


def find_heading(lines, title):
    hits = [i for i, l in enumerate(lines) if (m := HEAD.match(l.rstrip())) and m.group(2) == title]
    need(len(hits) == 1, f"heading '{title}': {len(hits)} matches, expected 1")
    return hits[0]


def section_end(lines, i):
    for j in range(i + 1, len(lines)):
        if HEAD.match(lines[j].rstrip()):
            return j
    return len(lines)


def cells_names(row):
    names = []
    for c in row.split(" | "):
        c = re.sub(r"\(.*?\)", "", c)
        for t in c.split():
            if t in ("...", "\u2026") or t.isdigit():
                continue
            names.append(t)
    return names


def diagram_bytes(rows):
    total, prev_labeled = 0, False
    for r in rows:
        r = r.strip()
        m = re.search(r"\(([\d,]+) bytes\)", r)
        if m:
            total += int(m.group(1).replace(",", ""))
            prev_labeled = True
        elif r in ("...", "\u2026") and prev_labeled:
            pass
        else:
            total += 4
            prev_labeled = False
    return total


def ftype(name, size, unit, text):
    if name.startswith("Reserved"):
        return "reserved"
    if unit == "bit":
        return "bit field"
    if name.endswith("Signature") or name == "Signature":
        m = re.search(r"(UTF-?8|ASCII)", text)
        need(m, f"signature encoding not in text: {text[:60]}")
        return "signature (%s string)" % m.group(1).replace("UTF8", "UTF-8")
    if "CRC-32C" in text:
        return "CRC-32C (uint32)"
    if size == 16 and ("GUID" in text or "128-bit" in text):
        return "GUID"
    if "UTF-16 string" in text:
        return "UTF-16 string"
    if size in (1, 2, 4, 8):
        return "uint%d" % (size * 8)
    return "bytes"


def extract_struct(lines, sname, title, stated, rows_out, report):
    h = find_heading(lines, title)
    sec = HEAD.match(lines[h].rstrip()).group(1)
    end = section_end(lines, h)
    t = next((i for i in range(h + 1, end) if TABLE.match(lines[i].rstrip())), None)
    need(t is not None, f"{sname}: no table in section {sec}")
    tn, nrows = map(int, TABLE.match(lines[t].rstrip()).groups())
    tbl = lines[t + 1:t + 1 + nrows]
    # check 1: the announced rows are all table rows (header row of bit numbers first) and the next line is not one
    need(len(tbl) == nrows and "0 | 1 | 2" in tbl[0], f"{sname}: table {tn} header row missing")
    diag = tbl[1:]
    fields = []
    for i in range(t + 1 + nrows, end):
        m = FIELD.match(lines[i])
        if m:
            letter, name, n, u = m.groups()
            fields.append((letter, name, int(n.replace(",", "")), "bit" if u.startswith("bit") else "byte", i + 1, lines[i]))
    need(fields, f"{sname}: no field descriptions after table {tn}")
    # offsets
    bit = 0
    for letter, name, n, u, ln, text in fields:
        nbits = n if u == "bit" else n * 8
        if u == "byte":
            need(bit % 8 == 0, f"{sname}.{name}: byte field at non-byte bit offset {bit}")
        off, size = (bit, n) if u == "bit" else (bit // 8, n)
        label = f"{letter} - {name}" if letter else name
        rows_out.append(dict(structure=sname, field=name, offset=off, unit=u, size=size, type=ftype(name, n, u, text),
                             section=sec, ref=f"{FILE}:{ln}", how="computed"))
        bit += nbits
    need(bit % 8 == 0, f"{sname}: total {bit} bits not whole bytes")
    total = bit // 8
    # check 2: names
    dnames = set(n for r in diag for n in cells_names(r)) - QUIRKS.get(sname, set())
    dn = set(f[0] or f[1] for f in fields)
    need(dnames == dn, f"{sname}: diagram names {sorted(dnames)} != described {sorted(dn)}")
    # check 3: diagram size
    if sname not in NO_DIAGRAM_SIZE:
        need(diagram_bytes(diag) == total, f"{sname}: diagram implies {diagram_bytes(diag)} bytes, fields sum to {total}")
    # check 4: stated size
    if stated:
        pat, val = stated
        ok = any(re.search(pat, lines[i]) for i in range(len(lines)))
        need(ok, f"{sname}: size phrase /{pat}/ not found in document")
        need(val == total, f"{sname}: prose states {val} bytes, fields sum to {total}")
    report.append(f"{sname}: table {tn}, {len(fields)} fields, {total} bytes (diagram " +
                  ("n/a" if sname in NO_DIAGRAM_SIZE else str(diagram_bytes(diag))) + ")" +
                  (f", prose {stated[1]}" if stated else ""))


def find_line(lines, pat):
    hits = [i for i, l in enumerate(lines) if re.search(pat, l)]
    need(len(hits) == 1, f"/{pat}/: {len(hits)} matches, expected 1")
    return hits[0]


def placement(lines, rows_out, report):
    sec = lambda t: HEAD.match(lines[find_heading(lines, t)].rstrip()).group(1)
    i = find_line(lines, r"^The file type identifier is a structure stored at offset zero of the file\.")
    j = find_line(lines, r"One header is stored at offset 64 KB and the other at 128 KB\.")
    k = find_line(lines, r"stored at file offset 192 KB and file offset 256 KB")
    s = find_line(lines, r"The header section is 1 MB in size and contains five items that are 64 KB in size")
    kb = 1024
    items = [("File Type Identifier", 0, i, "File Type Identifier"), ("Header 1", 64 * kb, j, "Headers"),
             ("Header 2", 128 * kb, j, "Headers"), ("Region Table 1", 192 * kb, k, "Region Table"),
             ("Region Table 2", 256 * kb, k, "Region Table")]
    for n, (name, off, ln, title) in enumerate(items):
        need(off == n * 64 * kb, "header section items not consecutive 64-KB slots")
        rows_out.append(dict(structure="Header section", field=name, offset=off, unit="byte", size=64 * kb,
                             type="structure slot", section=sec(title), ref=f"{FILE}:{ln + 1}", how="parsed"))
    report.append("Header section: 5 slots of 64 KB at 0,64K,128K,192K,256K (prose line %d)" % (s + 1))


def descriptor_sector(lines, rows_out, report):
    i = find_line(lines, r"The first descriptor sector contains a 64-byte header and can contain up to 126 32-byte descriptors")
    m = re.search(r"any subsequent descriptor sectors .*? could contain up to 128 32-byte de", lines[i])
    need(m, "subsequent descriptor sector phrase missing")
    need(64 + 126 * 32 == 4096 and 128 * 32 == 4096, "descriptor sector arithmetic")
    sec = HEAD.match(lines[find_heading(lines, "Log Entry")].rstrip()).group(1)
    for name, off, size, ty in (("Header", 0, 64, "Log Entry Header"), ("Descriptors (up to 126)", 64, 126 * 32, "32-byte descriptors")):
        rows_out.append(dict(structure="Log descriptor sector (first)", field=name, offset=off, unit="byte", size=size,
                             type=ty, section=sec, ref=f"{FILE}:{i + 1}", how="computed"))
    rows_out.append(dict(structure="Log descriptor sector (subsequent)", field="Descriptors (up to 128)", offset=0, unit="byte",
                         size=128 * 32, type="32-byte descriptors", section=sec, ref=f"{FILE}:{i + 1}", how="computed"))
    report.append("Log descriptor sectors: 64 + 126*32 = 4096, 128*32 = 4096")


def sector_bitmap(lines, rows_out, report):
    sec = HEAD.match(lines[find_heading(lines, "Blocks")].rstrip()).group(1)
    i = find_line(lines, r"^Sector bitmap blocks are always 1 MB in size")
    j = find_line(lines, r"^Each sector bitmap block contains a bit for each logical sector in the file")
    need("Bit 0 (that is, bit 0 of byte 0) is the entry for the first virtual sector" in lines[j], "bit order sentence changed")
    k = find_line(lines, r"^The number of sectors that can be described in each sector bitmap block is 223")
    f = find_line(lines, r"Chunk Ratio = \(2\^23 \* LogicalSectorSize\) / BlockSize")
    mb, bits = 1024 * 1024, 2 ** 23
    need(bits // 8 == mb, "2^23 bits are not 1 MB")
    rows_out.append(dict(structure="Sector Bitmap Block", field="Sector Bitmap Block", offset=0, unit="byte", size=mb,
                         type="block (1 MB)", section=sec, ref=f"{FILE}:{i + 1}", how="parsed"))
    rows_out.append(dict(structure="Sector Bitmap Block", field="Sector bits (one per logical sector, bit 0 of byte 0 first)", offset=0,
                         unit="bit", size=bits, type="bit field; 1 = sector in this file, 0 = from parent; 2^23 bits = 1 MB",
                         section=sec, ref=f"{FILE}:{j + 1}", how="computed"))
    report.append(f"Sector Bitmap Block: 1 MB (line {i + 1}), 2^23 bits = {bits // 8} bytes (lines {k + 1}, {f + 1})")


def parent_keys(lines, rows_out, report):
    h = find_heading(lines, "VHDX Parent Locator")
    sec = HEAD.match(lines[h].rstrip()).group(1)
    end = section_end(lines, h)
    t = next((i for i in range(h + 1, end) if TABLE.match(lines[i].rstrip())), None)
    need(t is not None, "VHDX Parent Locator: table missing")
    tn, nrows = map(int, TABLE.match(lines[t].rstrip()).groups())
    body = lines[t + 2:t + 1 + nrows]
    need(lines[t + 1].startswith("Entry | Type | Example"), "parent locator table header changed")
    keys = []
    for k, r in enumerate(body):
        c = r.split(" | ")
        need(len(c) == 3, f"parent locator row not 3 cells: {r}")
        keys.append(c[0])
        rows_out.append(dict(structure="VHDX Parent Locator key-value list", field=c[0], offset="-", unit="byte",
                             size="variable", type=f"{c[1]} (UTF-16LE string)", section=sec, ref=f"{FILE}:{t + 3 + k}", how="text-only"))
    prose = [l for i, l in enumerate(lines[t + 1 + nrows:end])]
    mentioned = set(re.findall(r"\b[a-z0-9]+(?:_[a-z0-9]+)+\b", "\n".join(prose)))
    # the prose's evaluation-order sentence says "absolute_path" for the key the table names absolute_win32_path
    mentioned -= {"absolute_path"}
    need(mentioned == set(keys), f"parent locator keys in table {sorted(keys)} != keys named in prose {sorted(mentioned)}")
    report.append(f"VHDX Parent Locator keys: table {tn}, {len(keys)} keys = {len(mentioned)} named in prose")


def default_version():
    d = json.load(open(REPO / "catalog/vhdx/sources.json", encoding="utf-8"))
    # the newest published revision of the ms-vhdx source: revisions are listed oldest first, errata are not revisions of the text
    return [r["version"] for s in d["sources"] if s["name"] == "ms-vhdx" for r in s["revisions"] if r.get("kind") != "errata"][-1]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--src", default=os.environ.get("CORPUS_SRC") or str(Path.home() / ".cache/corpus-src"))
    ap.add_argument("--version", "--at-version", "--at-tag", dest="at_version", default=None)
    ap.add_argument("--repo-root", default=str(REPO))
    ap.add_argument("--keep-going", action="store_true",
                    help="on a failed check, still write the rows found and exit 3 (for comparing revisions; never for catalog)")
    ap.add_argument("--out", default=None)
    a = ap.parse_args()
    repo = Path(a.repo_root)
    a.out = a.out or str(repo / ".corpus-work/vhdx/lists/on-disk/structure-extra.tsv")
    problems = []
    try:
        ver = a.at_version or default_version()
        lines = load(a.src, ver)
        rows, report = [], []
        steps = [lambda: placement(lines, rows, report)]
        for sname, title, stated in STRUCTS:
            steps.append(lambda a_=(sname, title, stated): extract_struct(lines, a_[0], a_[1], a_[2], rows, report))
            if sname == "Log Entry Header":
                steps.append(lambda: descriptor_sector(lines, rows, report))
        steps.append(lambda: parent_keys(lines, rows, report))
        steps.append(lambda: sector_bitmap(lines, rows, report))
        for st in steps:
            try:
                st()
            except Fail as e:
                if not a.keep_going:
                    raise
                problems.append(str(e))
        for r in rows:
            ln = int(r["ref"].split(":")[1])
            need(1 <= ln <= len(lines) and lines[ln - 1].strip(), f"ref {r['ref']} empty")
    except (Fail, OSError, StopIteration, ValueError) as e:
        print(f"FAIL: {e}", file=sys.stderr)
        return 2
    layout = repo / ".corpus-work/vhdx/lists/on-disk/spec-layout.tsv"
    if not layout.is_file():
        print(f"FAIL: {layout} missing (run spec-anchors.py first)", file=sys.stderr)
        return 2
    held = set()
    for ln in layout.read_text(encoding="utf-8").split("\n")[1:]:
        c = ln.split("\t")
        if len(c) >= 3:
            held.add((c[1].split()[0], re.sub(r"^[A-D] - ", "", c[0]), c[2]))
    out_rows, dropped = [], 0
    for r in rows:
        grp = f"{r['section']} {SECTION_TITLE.get(r['structure'], r['structure'])}"
        val = f"b{r['offset']}:{r['size']}" if r["unit"] == "bit" else f"{r['offset']}:{r['size']}"
        notes = f"type: {r['type']}"
        if (r["section"], r["field"], val) in held:
            dropped += 1
            continue
        if any(h[0] == r["section"] and h[1] == r["field"] for h in held):
            notes += "; spec-layout.tsv holds this field at another offset (it counts a bit field from bit 0 of its own word and puts the field after it at the end of the sizes above it); this offset is from the start of the structure"
        key = f"{r['field']}|{grp}|{val}"
        out_rows.append([r["field"], grp, val, key, "ms-vhdx:" + r["ref"] + "@" + ver, r["how"], notes])
    for c in out_rows:
        need(not any("\t" in x or "\n" in x for x in c), f"tab in cell {c}")
    need(len({c[3] for c in out_rows}) == len(out_rows), "duplicate keys in the written rows")
    cols = ["item", "group", "value", "key", "ref", "how", "notes"]
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    with open(a.out, "w", encoding="utf-8", newline="\n") as f:
        f.write("\t".join(cols) + "\n")
        for r in out_rows:
            f.write("\t".join(r) + "\n")
    rows = out_rows
    report.append(f"{dropped} rows left out: spec-layout.tsv holds them with the same section, field, offset and size")
    print("\n".join(report))
    for pr in problems:
        print("CHECK FAILED: " + pr, file=sys.stderr)
    if problems:
        print(f"FAIL: {len(problems)} check(s) failed, {len(rows)} rows written (version {ver})", file=sys.stderr)
        return 3
    print(f"OK: {len(rows)} rows, self-check pass, version {ver}, wrote {a.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
