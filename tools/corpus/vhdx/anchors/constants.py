#!/usr/bin/env python3
"""Extract the anchor list `constants` (every named constant value in MS-VHDX section 2) from the document text.

Usage:
    PYTHONUTF8=1 python tools/corpus/vhdx/anchors/constants.py --version 8.0 [--src DIR] [--repo-root DIR] [--out FILE]
        --src         source cache (default: $CORPUS_SRC, else $HOME/.cache/corpus-src); reads <src>/ms-vhdx/<ver>/ms-vhdx.txt
        --version     MS-VHDX revision directory (aliases --at-version, --at-tag; default: the newest revision of the ms-vhdx
                      source in catalog/vhdx/sources.json)
        --repo-root   repository root holding catalog/vhdx/sources.json (default: the git checkout this script is in)
        --out         TSV to write (default: <repo-root>/.corpus-work/vhdx/lists/on-disk/constants.tsv)
        --survey      for other revisions: a bit-layout mismatch or a failed self-check is reported on stderr, the TSV is
                      still written, and the exit status is 3 (never 0) so the deviation is visible. Without it any such
                      problem is exit 1 and nothing is written. Missing sections, tables or patterns are exit 1 in both modes.
Needs Python 3.9+, standard library only. Reads no file other than the document text and sources.json.

Output TSV columns: item, group, value, key, ref, how, notes   (key = item|group|value)
    item = the constant's name, group = <kind>/<structure_or_context>, value = the value, notes = section <n>
    Rows of kinds field-size, type-width, flag and bitfield are not written: spec-layout.tsv (spec-anchors.py) lists every field
    with its offset and size, and the same meaning must not sit in two on-disk lists.
    how = parsed    the item comes from a table cell or from a structured field-definition line ("Name (N bytes): ...")
    how = text-only the item is read out of running prose by a regular expression
    ref = ms-vhdx:ms-vhdx.txt:<line>@<version> (the revision read; the pinned version of sources.json is the errata)
Rows come from the text: nothing is typed in here except the patterns that find them. A pattern that finds nothing is an error.

Exit status: 0 on success; 3 only with --survey and deviations; 1 on any missing section/table/pattern or any failed self-check (the TSV is then not written).
Self-check (a second, independent count over the whole of section 2):
  - the parsed tables have the row counts of their [Table N: R rows] lines
  - every GUID-shaped string, every 0x value, every quoted signature-like word and every "N unit" quantity in section 2 appears in a row
  - every "(N bytes|bits):" field definition has a field-size row
  - each signature's hex value spells its quoted ASCII name (in one byte order or the other)
"""
import argparse
import json
import os
import re
import subprocess
import sys

GUID_RE = re.compile(r"\{?[0-9A-Fa-f]{8}-[0-9A-Fa-f]{4}-[0-9A-Fa-f]{4}-[0-9A-Fa-f]{4}-[0-9A-Fa-f]{12}\}?")
HEX_RE = re.compile(r"\b0x[0-9A-Fa-f]+\b")
QUOTED_SIG_RE = re.compile(r'"([a-z]{4,8})"')
QTY_RE = re.compile(r"(?<![\w.^])(\d[\d,]*)[- ]?(KB|MB|TB|bytes?|bits?)\b")
HEADING_RE = re.compile(r"^(\d+(?:\.\d+)*) ([A-Z][^|]*)$")
FIELD_BYTES_RE = re.compile(r"^(?:[A-D] - )?(\w+) \((\d[\d,]*) (bytes?|bits?)\): ")
COUNT_FIELD_RE = re.compile(r"\((\d[\d,]*) (?:bytes?|bits?)\):")
TABLE_RE = re.compile(r"^\[Table (\d+): (\d+) rows\]$")

EXPECTED_SECTIONS = ["2", "2.1", "2.2", "2.2.1", "2.2.2", "2.2.3", "2.2.3.1", "2.2.3.2", "2.3", "2.3.1", "2.3.1.1", "2.3.1.2",
                     "2.3.1.3", "2.3.1.4", "2.4", "2.5", "2.5.1", "2.5.1.1", "2.5.1.2", "2.6", "2.6.1", "2.6.1.1", "2.6.1.2",
                     "2.6.2", "2.6.2.1", "2.6.2.2", "2.6.2.3", "2.6.2.4", "2.6.2.5", "2.6.2.6", "2.6.2.6.1", "2.6.2.6.2",
                     "2.6.2.6.3"]

# Tables parsed by the text of their header row (table numbers differ between revisions). (header prefix, key)
TABLES = {
    "regions": "Known Regions | GUID",
    "payload": "Payload BAT Entry State | Fixed",
    "sbitmap": "Sector Bitmap BAT Entry State | Fixed",
    "items": "Known Items | GUID",
    "plkeys": "Entry | Type | Example",
}

# Prose items: (kind, name, section prefix, regex, group numbers joined by " / "). First matching line within the section wins.
PROSE = [
    ("alignment", "Structure alignment in the file", "2.1", r"all objects have (\d+-MB) alignment within the file", [1]),
    ("size", "Header section size", "2.2", r"The header section is (\d+ MB) in size", [1]),
    ("size", "Header section item size", "2.2", r"contains five items that are (\d+ KB) in size", [1]),
    ("count", "Header section item count", "2.2", r"contains (five) items that are", [1]),
    ("offset", "File Type Identifier offset", "2.2.1", r"stored at offset (zero) of the file", [1]),
    ("size", "File Type Identifier protected region", "2.2.1", r"first (\d+ KB) of the file", [1]),
    ("size", "Header structure size", "2.2.2", r"Each of the two headers is a (\d+-KB) structure", [1]),
    ("alignment", "Header alignment", "2.2.2", r"structure that is aligned to a (\d+-KB) boundary", [1]),
    ("offset", "First header offset", "2.2.2", r"One header is stored at offset (\d+ KB)", [1]),
    ("offset", "Second header offset", "2.2.2", r"and the other at (\d+ KB)", [1]),
    ("size", "Header checksum coverage", "2.2.2", r"CRC-32C hash over the entire (\d+-KB) structure", [1]),
    ("offset", "First region table offset", "2.2.3", r"stored at file offset (\d+ KB) and file offset", [1]),
    ("offset", "Second region table offset", "2.2.3", r"file offset \d+ KB and file offset (\d+ KB)", [1]),
    ("size", "Region table checksum coverage", "2.2.3.1", r"CRC-32C hash over the entire (\d+-KB) table", [1]),
    ("crc-polynomial", "CRC-32C Castagnoli polynomial", "2", r"Castagnoli polynomial, code (0x[0-9A-Fa-f]+)", [1]),
    ("alignment", "Log entry minimum alignment", "2.3", r"Each log entry has at least a (\d+-KB) alignment", [1]),
    ("size", "Log entry sector size", "2.3.1", r"A log entry is a sequence of (\d+-KB) sectors", [1]),
    ("size", "First descriptor sector header size", "2.3.1", r"first descriptor sector contains a (\d+-byte) header", [1]),
    ("limit", "Descriptors in first descriptor sector (max)", "2.3.1", r"can contain up to (\d+) \d+-byte descriptors; any subsequent", [1]),
    ("size", "Descriptor size", "2.3.1", r"can contain up to \d+ (\d+-byte) descriptors; any subsequent", [1]),
    ("limit", "Descriptors in each later descriptor sector (max)", "2.3.1", r"could contain up to (\d+) \d+-byte descriptors", [1]),
    ("size", "Log entry CRC width", "2.3.1", r"a (32-bit) CRC is computed over the entire log entry", [1]),
    ("size", "Data descriptor update size", "2.3.1", r"Each of the data descriptors describes a (\d+-KB) sector write", [1]),
    ("range", "Data sector payload bytes", "2.3.1.4", r"Data \(4084 bytes\).*?bytes (\d+ through [\d,]+), inclusive", [1]),
    ("range", "Data sector bytes held in descriptor (leading)", "2.3.1.4", r"inclusive\. Bytes (\d+ through \d+) and", [1]),
    ("range", "Data sector bytes held in descriptor (trailing)", "2.3.1.4", r"inclusive\. Bytes \d+ through \d+ and (\d[\d,]* through \d[\d,]*) are stored", [1]),
    ("size", "Sector bitmap block size", "2.4", r"Sector bitmap blocks are always (\d+ MB) in size", [1]),
    ("size", "BAT entry size", "2.5.1", r"A BAT entry is (\d+ bits) in length", [1]),
    ("reserved-values", "Payload BAT entry state reserved values", "2.5.1.1", r"Values (\d+ and \d+) are reserved", [1]),
    ("reserved-values", "Sector bitmap BAT entry state reserved values", "2.5.1.2", r"\(values ([\d\-]+ and \d+) are reserved\)", [1]),
    ("size", "Metadata table size", "2.6", r"fixed-size, (\d+-KB), unsorted metadata table", [1]),
    ("size", "Metadata table header size", "2.6.1", r"contains a (\d+-byte) header followed immediately", [1]),
    ("size", "Metadata table entry size", "2.6.1", r"followed immediately by a variable number of valid (\d+-byte) entries", [1]),
    ("limit", "Metadata entries with IsUser set (max)", "2.6.1.2", r"No more than ([\d,]+) entries can have this bit set", [1]),
    ("size", "Parent locator header size", "2.6.2.6", r"made up of a (\d+-byte) header", [1]),
    ("size", "Parent locator entry size", "2.6.2.6", r"table of (\d+-byte) entries", [1]),
    ("encoding", "Parent locator key and value encoding", "2.6.2.6.2", r"UNICODE strings with (UTF-16 little-endian) encoding", [1]),
    ("order", "Parent path evaluation order", "2.6.2.6.3", r"evaluate the paths in a specific order to locate the parent: ([^.]+)\.", [1]),
    ("presence", "parent_linkage and parent_linkage2 presence", "2.6.2.6.3", r"The parent_linkage entry (MUST be present), and parent_linkage2 (can't be present)", [1, 2]),
    ("presence", "Parent path keys, at least one", "2.6.2.6.3", r"At least one entry with key value of ([a-z_, ]+ or [a-z_0-9]+) (MUST be present)", [1, 2]),
    ("rule", "Zero-length metadata item: Offset", "2.6.1.2", r"If Length is zero, then Offset MUST also be (zero)", [1]),
    ("prefix", "absolute_win32_path required prefix", "2.6.2.6.3", r'This path MUST begin with "(\\\\\?\\)"', [1]),
]

DUPLICATED_KINDS = ("field-size", "type-width", "flag", "bitfield")  # in spec-layout.tsv

# Generic patterns applied to each field-definition line ("Name (N bytes): text" / "A - Name (N bit): text").
GENERIC = [
    ("required-value", r"\bMUST (?:be|contain) (?:set to )?(0|1|zero)\b(?!x)", "required value"),
    ("allowed-values", r"\bMUST be set to (\d[\d,]* or \d[\d,]*)", "allowed values"),
    ("minimum", r"\bat least (\d[\d,]*[- ]?[KMT]B)\b", "minimum"),
    ("maximum", r"(?:less than or equal to|at most|not greater than) (\d[\d,]*(?:[- ]?[KMT]B)?)", "maximum"),
    ("multiple-of", r"\bmultiple of (\d[\d,]* ?[KMT]B)\b", "multiple of"),
    ("power-of", r"\bpower of (\d+)\b", "power of"),
    ("greater-than", r"(?<!not )(?:greater|larger) than (zero)\b", "greater than"),
    ("trigger-value", r"(?:value is|is set to) (1)\b", "trigger value"),
    ("type-width", r"\b(\d+-bit)\b", "type width"),
]


def die(msg):
    sys.stderr.write("constants.py: ERROR: " + msg + "\n")
    sys.exit(1)


def norm_qty(s):
    """'4-KB' / '1MB' / '4,084 bytes' -> '4 KB' / '1 MB' / '4084 byte' style key for comparison; returns display form with a space."""
    s = s.strip()
    s = re.sub(r"^(\d[\d,]*)[- ]?(KB|MB|TB|bytes?|bits?)$", r"\1 \2", s)
    return s


def qty_key(num, unit):
    u = unit.lower()
    u = {"bytes": "byte", "bits": "bit"}.get(u, u)
    if u in ("kb", "mb", "tb"):
        u = u.upper()
    return num.replace(",", "") + " " + u


def default_repo_root():
    here = os.path.dirname(os.path.abspath(__file__))
    try:
        out = subprocess.run(["git", "-C", here, "rev-parse", "--show-toplevel"], capture_output=True, text=True, check=True)
        return out.stdout.strip()
    except Exception:
        return os.path.abspath(os.path.join(here, "..", "..", "..", ".."))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--src", default=os.environ.get("CORPUS_SRC") or os.path.join(os.path.expanduser("~"), ".cache", "corpus-src"))
    ap.add_argument("--version", "--at-version", "--at-tag", dest="at_version", default=None)
    ap.add_argument("--repo-root", default=None)
    ap.add_argument("--out", default=None)
    ap.add_argument("--survey", action="store_true")
    a = ap.parse_args()
    repo = a.repo_root or default_repo_root()
    ver = a.at_version
    if ver is None:
        try:
            with open(os.path.join(repo, "catalog", "vhdx", "sources.json"), encoding="utf-8") as f:
                srcs = json.load(f)["sources"]
            # the newest published revision of the ms-vhdx source: revisions are listed oldest first, errata are not revisions of the text
            ver = [r["version"] for s in srcs if s["name"] == "ms-vhdx" for r in s["revisions"] if r.get("kind") != "errata"][-1]
        except Exception as e:
            die("cannot read the default version from catalog/vhdx/sources.json: %r" % (e,))
    path = os.path.join(a.src, "ms-vhdx", ver, "ms-vhdx.txt")
    if not os.path.isfile(path):
        die("source file missing: " + path)
    with open(path, encoding="utf-8") as f:
        lines = f.read().split("\n")
    n = len(lines)

    # ---- section map -------------------------------------------------------------------------------------------------------
    heading_at = {}   # line number (1-based) -> (number, title)
    for i, ln in enumerate(lines, 1):
        m = HEADING_RE.match(ln)
        if m and not ln.startswith(("0 |", "1 |")):
            heading_at[i] = (m.group(1), m.group(2).strip())
    sec_of = {}
    cur = None
    for i in range(1, n + 1):
        if i in heading_at:
            cur = heading_at[i]
        sec_of[i] = cur
    start = next((i for i, (num, t) in heading_at.items() if num == "2" and t == "Structures"), None)
    end = next((i for i, (num, t) in heading_at.items() if num == "3"), None)
    if start is None or end is None or end <= start:
        die("section 2 (Structures) .. section 3 not found in " + path)
    have = {num for i, (num, t) in heading_at.items() if start <= i < end}
    missing = [s for s in EXPECTED_SECTIONS if s not in have]
    if missing:
        die("expected sections missing from the document: " + ", ".join(missing))
    in2 = range(start, end)

    rows = []
    deviations = []

    def deviate(msg):
        if a.survey:
            deviations.append(msg)
        else:
            die(msg)

    def add(kind, name, value, ctx, ln, how):
        num, title = sec_of[ln]
        rows.append({"kind": kind, "name": name, "value": value, "ctx": ctx, "section": num, "ln": ln, "how": how})

    # ---- tables ------------------------------------------------------------------------------------------------------------
    tbl = {}
    for key, head in TABLES.items():
        hl = [i for i in in2 if lines[i - 1].startswith(head)]
        if len(hl) != 1:
            die("table with header '%s' found %d times in section 2 (expected 1)" % (head, len(hl)))
        h = hl[0]
        tm = TABLE_RE.match(lines[h - 2]) if h >= 2 else None
        if not tm:
            die("no '[Table N: R rows]' line before the table '%s' (line %d)" % (head, h))
        declared = int(tm.group(2))
        rws = []
        j = h + 1
        while j in in2 and "|" in lines[j - 1] and not TABLE_RE.match(lines[j - 1]):
            rws.append((j, [c.strip() for c in lines[j - 1].split(" | ")]))
            j += 1
        if len(rws) != declared - 1:
            die("table '%s': %d data rows parsed, '[Table %s: %d rows]' declares %d with its header" % (head, len(rws), tm.group(1), declared, declared))
        tbl[key] = (h, rws, tm.group(1))

    # Known Regions
    h, rws, tno = tbl["regions"]
    for ln, c in rws:
        if len(c) != 3 or not GUID_RE.fullmatch(c[1]):
            die("regions table line %d: unexpected row %r" % (ln, c))
        add("guid", c[0], c[1], "Region table entry Guid of a known region (binary form)", ln, "parsed")
        add("region-flag", c[0] + " IsRequired", c[2], "Known Regions table, IsRequired column", ln, "parsed")
    # Known metadata items
    h, rws, tno = tbl["items"]
    for ln, c in rws:
        if len(c) != 5 or not GUID_RE.fullmatch(c[1]):
            die("known items table line %d: unexpected row %r" % (ln, c))
        add("guid", c[0], c[1], "Metadata table entry ItemID of a known metadata item", ln, "parsed")
        add("metadata-item-flags", c[0], "IsUser=%s; IsVirtualDisk=%s; IsRequired=%s" % (c[2], c[3], c[4]),
            "Known Items table: flag bits of the item's metadata table entry", ln, "parsed")
    # BAT states
    for key, what in (("payload", "Payload BAT entry state"), ("sbitmap", "Sector bitmap BAT entry state")):
        h, rws, tno = tbl[key]
        hdr = [c.strip() for c in lines[h - 1].split(" | ")]
        for ln, c in rws:
            note = ""
            if re.search(r"_ [A-Z]", c[0]):
                note = "; table cell reads %r, a stray space" % c[0]
                c[0] = c[0].replace("_ ", "_")
            m = re.fullmatch(r"([A-Z][A-Z_]+) (\d+)", c[0])
            vln = ln
            if not m and re.fullmatch(r"[A-Z][A-Z_]+", c[0]):
                # revisions before 7.0 carry the number in a '#define NAME N' line of the same section, not in the table
                dl = [i for i in in2 if re.fullmatch(r"#define %s (\d+)" % re.escape(c[0]), lines[i - 1])
                      and sec_of[i][0] == sec_of[ln][0]]
                if len(dl) != 1:
                    die("%s table line %d: no unique '#define %s N' line in section %s" % (key, ln, c[0], sec_of[ln][0]))
                m = re.fullmatch(r"([A-Z][A-Z_]+) (\d+)", lines[dl[0] - 1][len("#define "):])
                vln = dl[0]
                note += "; number from the '#define' line, validity from the table at line %d" % ln
            if not m or len(c) < 4:
                die("%s table line %d: unexpected row %r" % (key, ln, c))
            add("state", m.group(1), m.group(2), what + "; " + "; ".join("%s=%s" % (hdr[k], c[k]) for k in (1, 2, 3)) + note, vln, "parsed")
    # Parent locator keys
    h, rws, tno = tbl["plkeys"]
    plkey_lines = {}
    for ln, c in rws:
        if len(c) != 3:
            die("parent locator key table line %d: unexpected row %r" % (ln, c))
        plkey_lines[c[0]] = ln
        add("parent-locator-key", c[0], c[0], "VHDX parent locator key; Type=" + c[1] + " (lowercase string, UTF-16)", ln, "parsed")
        add("example-value", c[0] + " example", c[2], "Example column of the VHDX parent locator key table", ln, "parsed")

    # ---- field-definition lines: signatures, sizes, limits, flags ----------------------------------------------------------
    field_lines = []
    for i in in2:
        ln = lines[i - 1]
        m = FIELD_BYTES_RE.match(ln)
        if m:
            field_lines.append((i, m))
    if not field_lines:
        die("no field-definition lines found in section 2")
    bitpos = {}   # section -> next free bit
    bit_total = {}
    for i, m in field_lines:
        text = lines[i - 1]
        name, size, unit = m.group(1), m.group(2), m.group(3)
        num, title = sec_of[i]
        lead = re.match(r"^([A-D]) - ", text)
        ctx = title + " (section " + num + ")"
        if unit.startswith("bit"):
            w = int(size)
            p = bitpos.get(num, 0)
            bitpos[num] = p + w
            bit_total[num] = bit_total.get(num, 0) + w
            if lead:
                add("flag", name, "bit %d" % p if w == 1 else "bits %d-%d" % (p, p + w - 1),
                    ctx + "; flag %s, %d bit; bit number counted from the layout table's first column" % (lead.group(1), w), i, "parsed")
            else:
                add("bitfield", name, "bits %d-%d" % (p, p + w - 1), ctx + "; %d bits; bit number counted from the layout table's first column" % w, i, "parsed")
        if not unit.startswith("bit"):
            add("field-size", name, "%s %s" % (size.replace(",", ""), unit), ctx, i, "parsed")
        sig = re.match(r"^(\w*Signature) \((\d+) bytes\): MUST be (0x[0-9A-Fa-f]+)\b[^\"]*\"([^\"]+)\"", text)
        if sig:
            hexv, ascii_ = sig.group(3), sig.group(4)
            raw = bytes.fromhex(hexv[2:])
            if ascii_.encode("ascii") not in (raw, raw[::-1]):
                die("line %d: signature %s does not spell %r" % (i, hexv, ascii_))
            add("signature", ascii_, hexv, ctx + "; field %s (%s bytes)" % (sig.group(1), sig.group(2)), i, "parsed")
        elif re.search(r"\bSignature\b", name) and "MUST be 0x" in text:
            die("line %d: signature field not parsed: %r" % (i, text[:80]))
        for kind, rx, label in GENERIC:
            for gm in re.finditer(rx, text):
                add(kind, name, norm_qty(gm.group(1)), ctx + "; field " + name + " " + label, i, "parsed")
    # bit layouts must fill their dword/qword
    for num, expect in (("2.5.1", 64), ("2.6.1.2", 32), ("2.6.2.1", 32)):
        if bit_total.get(num) != expect:
            deviate("bit fields of section %s add up to %r bits, expected %d" % (num, bit_total.get(num), expect))
    # the letters A,B,C must be the order of the layout table's row
    for num, rowtext in (("2.6.1.2", "A | B | C | Reserved"), ("2.6.2.1", "A | B | Reserved"), ("2.5.1", "A | Reserved | FileOffsetMB")):
        if not any(lines[i - 1] == rowtext for i in in2 if sec_of[i][0] == num):
            deviate("layout table row '%s' not found in section %s" % (rowtext, num))

    # ---- prose items -------------------------------------------------------------------------------------------------------
    for kind, name, secp, rx, groups in PROSE:
        found = None
        for i in in2:
            num = sec_of[i][0]
            if secp != "2" and num != secp and not num.startswith(secp + "."):
                continue
            m = re.search(rx, lines[i - 1])
            if m:
                found = (i, m)
                break
        if not found:
            die("prose item '%s' not found in section %s (pattern %r)" % (name, secp, rx))
        i, m = found
        val = " / ".join(norm_qty(m.group(g)) for g in groups)
        add(kind, name, val, sec_of[i][1] + " (section " + sec_of[i][0] + ")", i, "text-only")

    # parent locator type GUID
    found = None
    for i in in2:
        m = re.search(r'VHDX locator type with a GUID value of "(' + GUID_RE.pattern + r')"', lines[i - 1])
        if m:
            found = (i, m)
            break
    if not found:
        die("VHDX parent locator type GUID not found in section 2.6.2.6.3")
    add("guid", "VHDX parent locator type (LocatorType)", found[1].group(1), "Parent locator header LocatorType of the only type this specification defines", found[0], "text-only")

    # Sectors per sector bitmap block: the prose prints "223" (superscript lost); the formula transcription gives the exponent
    prose_ln = next((i for i in in2 if re.search(r"sector bitmap block is (\d+), so the number of bytes", lines[i - 1])), None)
    tr_ln = next((i for i in in2 if re.search(r"Chunk Ratio = \(2\^(\d+) \* LogicalSectorSize\)", lines[i - 1])), None)
    if prose_ln is None or tr_ln is None:
        die("sectors-per-sector-bitmap-block statement or its formula transcription not found in section 2.4")
    mm = re.search(r"Chunk Ratio = \(2\^(\d+) \* LogicalSectorSize\)", lines[tr_ln - 1])
    pm = re.search(r"sector bitmap block is (\d+), so the number of bytes", lines[prose_ln - 1])
    if pm.group(1) != "2" + mm.group(1):
        die("prose '%s' is not 2 followed by exponent %s" % (pm.group(1), mm.group(1)))
    add("count", "Sectors described by one sector bitmap block", "2^" + mm.group(1),
        "Sector bitmap block; prose line %d prints '%s' (superscript lost in text rendering), exponent from the formula transcription on this line" % (prose_ln, pm.group(1)),
        tr_ln, "text-only")

    # Example values that are GUID-shaped or hex and sit in prose (not constants of the format; recorded so nothing is skipped)
    covered_guids = {g.strip("{}").upper() for r in rows for g in GUID_RE.findall(r["value"])}
    for i in in2:
        if lines[i - 1].startswith("[picture:"):
            continue
        for gm in GUID_RE.finditer(lines[i - 1]):
            g = gm.group(0).strip("{}").upper()
            if g not in covered_guids:
                add("example-value", "GUID example in prose (line %d)" % i, gm.group(0), "Example in the text of " + sec_of[i][1], i, "text-only")
                covered_guids.add(g)

    # ---- self-check (independent second pass over all of section 2) ------------------------------------------------------
    errs = []
    allvals = "\n".join(r["value"] + "\n" + r["name"] + "\n" + r["ctx"] for r in rows)
    allvals_u = allvals.upper()
    seen_guid = {g.strip("{}").upper() for r in rows for g in GUID_RE.findall(r["value"])}
    guid_tokens = 0
    for i in in2:
        if lines[i - 1].startswith("[picture:"):
            continue
        for gm in GUID_RE.finditer(lines[i - 1]):
            guid_tokens += 1
            if gm.group(0).strip("{}").upper() not in seen_guid:
                errs.append("GUID %s (line %d) is in no row" % (gm.group(0), i))
    hex_tokens = 0
    rowvals_u = [r["value"].upper() for r in rows]
    for i in in2:
        for hm in HEX_RE.finditer(lines[i - 1]):
            hex_tokens += 1
            if not any(hm.group(0).upper() in v for v in rowvals_u):
                errs.append("hex value %s (line %d) is in no row" % (hm.group(0), i))
    quoted_tokens = 0
    sig_names = {r["name"] for r in rows if r["kind"] == "signature"}
    for i in in2:
        for qm in QUOTED_SIG_RE.finditer(lines[i - 1]):
            quoted_tokens += 1
            if qm.group(1) not in sig_names:
                errs.append('quoted word "%s" (line %d) is not a signature row' % (qm.group(1), i))
    row_qty = set()
    for r in rows:
        for s in (r["value"], r["ctx"], r["name"]):
            for qm in QTY_RE.finditer(s):
                row_qty.add(qty_key(qm.group(1), qm.group(2)))
    qty_tokens = 0
    for i in in2:
        ln = lines[i - 1]
        if ln.startswith("[picture:") or re.match(r"^Figure \d+:", ln):
            continue
        for qm in QTY_RE.finditer(ln):
            qty_tokens += 1
            if qty_key(qm.group(1), qm.group(2)) not in row_qty:
                errs.append("quantity '%s' (line %d: %s) is in no row" % (qm.group(0), i, ln[:60]))
    colon_fields = sum(len(COUNT_FIELD_RE.findall(lines[i - 1])) for i in in2)
    if colon_fields != len(field_lines):
        errs.append("field definitions: %d '(N bytes|bits):' tokens vs %d parsed field lines" % (colon_fields, len(field_lines)))
    nsz = sum(1 for r in rows if r["kind"] in ("field-size", "flag", "bitfield"))
    if nsz != len(field_lines):
        errs.append("field rows %d vs field definition lines %d" % (nsz, len(field_lines)))
    if errs and a.survey:
        deviations.extend("self-check: " + e for e in errs)
        errs = []
    if errs:
        sys.stderr.write("constants.py: SELF-CHECK FAILED (%d problems)\n" % len(errs))
        for e in errs[:60]:
            sys.stderr.write("  " + e + "\n")
        sys.exit(1)

    # ---- write -------------------------------------------------------------------------------------------------------------
    out = a.out or os.path.join(repo, ".corpus-work", "vhdx", "lists", "on-disk", "constants.tsv")
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    with open(out, "w", encoding="utf-8", newline="\n") as f:
        f.write("item\tgroup\tvalue\tkey\tref\thow\tnotes\n")
        written = 0
        for r in rows:
            if r["kind"] in DUPLICATED_KINDS:
                continue
            group = r["kind"] + "/" + r["ctx"]
            cells = [r["name"], group, r["value"], "%s|%s|%s" % (r["name"], group, r["value"]), "ms-vhdx:ms-vhdx.txt:%d@%s" % (r["ln"], ver),
                     r["how"], "section " + r["section"]]
            if any(("\t" in c or "\n" in c) for c in cells):
                die("tab or newline inside a cell: %r" % (cells,))
            f.write("\t".join(cells) + "\n")
            written += 1
    sys.stderr.write("constants.py: version %s: %d rows -> %s; self-check pass (guid tokens %d, hex tokens %d, quoted %d, quantities %d, field lines %d)\n"
                     % (ver, written, out, guid_tokens, hex_tokens, quoted_tokens, qty_tokens, len(field_lines)))
    if deviations:
        sys.stderr.write("constants.py: --survey: %d deviations from the 8.0 form:\n" % len(deviations))
        for d in deviations[:60]:
            sys.stderr.write("  " + d + "\n")
        print(written)
        sys.exit(3)
    print(written)


if __name__ == "__main__":
    main()
