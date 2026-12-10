#!/usr/bin/env python3
"""Anchor lists for VHDX: documented error codes and documented checker outcomes.

Run:   PYTHONUTF8=1 python tools/corpus/vhdx/invariants/error_codes.py SRC_ROOT REPO_ROOT
Needs: Python 3.8+. SRC_ROOT holds the fetched trees named in catalog/vhdx/sources.json, each at
       SRC_ROOT/<name>/<tag-or-version>/ (sdk-api, win32, windowsserverdocs, learn-snapshots,
       windows-sdk-virtdisk). The tag is read from REPO_ROOT/catalog/vhdx/sources.json.
Writes REPO_ROOT/.corpus-work/vhdx/lists/invariant/error-codes.tsv      (item group value key ref how notes)
       REPO_ROOT/.corpus-work/vhdx/lists/invariant/checker-outcomes.tsv (item group value key ref how notes)
  error-codes:      item = error name, group = the documentation page (file stem), value = the code as the page gives it
  checker-outcomes: item = outcome, group = tool, value = empty
  key = item|group|value; ref = <source>:<path>:<line>; how = text; notes = meaning; quote; commit or version read
Each row is located by a verbatim quote that must occur on exactly one line of the named file; the
line number is computed, not typed. Exits non-zero (2) if a file is missing, a quote is absent or
ambiguous, or the self-check disagrees. Self-check (a second way): (1) the Msvm return-value
entries of ValidateVirtualHardDisk are counted by regex and must equal the rows written for it;
(2) every ERROR_* token in every fetched tree is collected by a scan and must be either a row
name or on the explicit IGNORED list below, each with a reason; (3) every row is re-read from the
written TSV and its quote re-found at its ref.
"""
import json, os, re, sys

def die(msg):
    print("error_codes.py: ERROR: " + msg, file=sys.stderr)
    sys.exit(2)

if len(sys.argv) != 3:
    die("usage: error_codes.py SRC_ROOT REPO_ROOT")
SRC, REPO = sys.argv[1], sys.argv[2]

sj = json.load(open(os.path.join(REPO, "catalog", "vhdx", "sources.json"), encoding="utf-8"))
SRCS = {s["name"]: s for s in sj["sources"]}
def tree(name):
    s = SRCS[name]
    at = s.get("tag") or s.get("version")
    d = os.path.join(SRC, name, at)
    if not os.path.isdir(d):
        die("missing tree " + d)
    return d, at

SDK = "sdk-api-src/content/virtdisk/"
HV = "desktop-src/HyperV_v2/"
VAL = HV + "validatevirtualharddisk-msvm-imagemanagementservice.md"
GENERIC = {"Completed with No Error": "0", "Method Parameters Checked - Job Started": "4096"}

# (code, name, meaning, tree, file, quote)
CODES = [
 ("87", "ERROR_INVALID_PARAMETER", "OpenVirtualDisk rejects its arguments (NULL type or path, access mask or flags outside the defined set, Version not 1 or 2). An argument error, not a damaged-disk outcome.",
  "sdk-api", SDK + "nf-virtdisk-openvirtualdisk.md", "code value of <b>ERROR_INVALID_PARAMETER</b> (87), the cause may be due to any of the following"),
 ("ERROR_INVALID_PARAMETER", "ERROR_INVALID_PARAMETER", "CreateVirtualDisk rejects its arguments, including a BlockSizeInBytes other than 0, 512 KB or 2 MB. A numeric value is not stated on the page.",
  "sdk-api", SDK + "nf-virtdisk-createvirtualdisk.md", "error code value of <b>ERROR_INVALID_PARAMETER</b>, the cause may be due to any of the"),
 ("ERROR_INVALID_PARAMETER", "ERROR_INVALID_PARAMETER", "AttachVirtualDisk rejects its arguments (handle not from OpenVirtualDisk, Flags above 0x020, Version not ATTACH_VIRTUAL_DISK_VERSION_1). A numeric value is not stated on the page.",
  "sdk-api", SDK + "nf-virtdisk-attachvirtualdisk.md", "error code value of <b>ERROR_INVALID_PARAMETER</b>, the cause may be due to any of the"),
 ("ERROR_INVALID_PARAMETER", "ERROR_INVALID_PARAMETER", "DetachVirtualDisk rejects its arguments (handle not from OpenVirtualDisk, Flags other than DETACH_VIRTUAL_DISK_FLAG_NONE). A numeric value is not stated on the page.",
  "sdk-api", SDK + "nf-virtdisk-detachvirtualdisk.md", "error code value of <b>ERROR_INVALID_PARAMETER</b>, the cause may be due to any of the"),
 ("618", "ERROR_UNSUPPORTED_COMPRESSION", "OpenVirtualDisk fails when the host volume of the image file has been compressed.",
  "sdk-api", SDK + "nf-virtdisk-openvirtualdisk.md", "will fail with error <b>ERROR_UNSUPPORTED_COMPRESSION</b> (618)"),
 ("6002", "ERROR_FILE_ENCRYPTED", "OpenVirtualDisk fails when the host volume of the image file has been EFS encrypted after the virtual disk was created.",
  "sdk-api", SDK + "nf-virtdisk-openvirtualdisk.md", "compressed or with error <b>ERROR_FILE_ENCRYPTED</b> (6002)"),
 ("665", "ERROR_FILE_SYSTEM_LIMITATION", "OpenVirtualDisk fails when the path is on a local network share (a share reached through loopback).",
  "sdk-api", SDK + "nf-virtdisk-openvirtualdisk.md", "<b>ERROR_FILE_SYSTEM_LIMITATION</b> (665) if the path is on a local network share"),
 ("1392", "ERROR_FILE_CORRUPT", "OpenVirtualDisk, for an ISO virtual disk only (not VHDX): file size not an even multiple of 2 KB, at least 34 KB, or no known CDFS or UDFS volume identifier in the volume structure descriptor. No fetched page documents ERROR_FILE_CORRUPT for a VHDX.",
  "sdk-api", SDK + "nf-virtdisk-openvirtualdisk.md", "<b>ERROR_FILE_CORRUPT</b> (1392) if an ISO virtual disk is being"),
 ("(error code, value not named)", "(none)", "AttachVirtualDisk fails when the VHD or ISO image file is not valid (also: no provider, already attached, caller lacks SE_MANAGE_VOLUME_PRIVILEGE). The page names no error code for the invalid-file case and refers to the System Error Codes list.",
  "sdk-api", SDK + "nf-virtdisk-attachvirtualdisk.md", "This function will fail if a provider cannot be found, if the VHD or ISO image file is not valid"),
 ("32773", "Invalid parameter", "ResizeVirtualHardDisk (WMI) returns Invalid parameter when MaxInternalSize is below DiskSize + 512 - (DiskSize mod 512).",
  "win32", HV + "resizevirtualharddisk-msvm-imagemanagementservice.md", "The InvalidParameter error (32773) is returned if the *MaxInternalSize* value specified is less than the minimum value."),
]
# ValidateVirtualHardDisk return values: read from the page, each is a row.
VAL_MEANING = {
 "Vhd differencing chain cycle detected": "ValidateVirtualHardDisk found a cycle in the differencing chain (the only return value specific to disk content; the page gives the name only).",
}
CODES_VAL = [
 "Completed with No Error", "Method Parameters Checked - Job Started", "Failed", "Access Denied", "Not Supported",
 "Status is unknown", "Timeout", "Invalid parameter", "System is in use", "Invalid state for this operation",
 "Incorrect data type", "System is not available", "Out of memory", "File not found",
 "Vhd differencing chain cycle detected"]

# (tool, outcome, meaning, tree, file, quote)
CHECK = [
 ("Test-VHD", "tests for problems that make the disk unusable", "The cmdlet tests a virtual hard disk for any problems that would make it unusable. The page documents no message text and no repair.",
  "learn-snapshots", "powershell__module__hyper-v__test-vhd.txt", "The Test-VHD cmdlet tests a virtual hard disk for any problems that would make it unusable."),
 ("Test-VHD", "chain test (example 1)", "Test-VHD -Path Diff2.vhdx tests whether the chain starting at that differencing disk is in a usable state.",
  "learn-snapshots", "powershell__module__hyper-v__test-vhd.txt", "Tests whether the virtual hard disk chain is in a usable state that starts with the virtual hard disk associated with Diff2.vhdx."),
 ("Test-VHD", "Boolean output", "The only documented output type; the page does not say which value means usable.",
  "learn-snapshots", "powershell__module__hyper-v__test-vhd.txt", "=Boolean"),
 ("Test-VHD", "-SupportPersistentReservations", "Tests for SCSI persistent reservation support semantics, that is, whether the disk or path supports shared virtual disks.",
  "learn-snapshots", "powershell__module__hyper-v__test-vhd.txt", "Indicates that the cmdlet tests for SCSI persistent reservation support semantics."),
 ("Msvm_ImageManagementService.ValidateVirtualHardDisk", "valid or not valid", "WMI method that determines whether a virtual hard disk file is valid.",
  "win32", VAL, "description: Determines whether a virtual hard disk file is valid."),
 ("Msvm_ImageManagementService.ValidateVirtualHardDisk", "broken link in a differencing chain", "For a differencing disk the whole chain is opened; a broken link returns a job with the error set and the child and parent properties set to where the link is broken.",
  "win32", VAL, "If the link is broken in the disk chain, a job object is returned with the appropriate error initialized"),
 ("Msvm_ImageManagementService.ValidateVirtualHardDisk", "sample prints \"is a valid virtual hard disk\"", "The page's C# sample prints this text when the validate job completes (sample program text, not a product message).",
  "win32", VAL, "is a valid virtual hard disk."),
 ("Msvm_ImageManagementService.ValidateVirtualHardDisk", "sample prints \"Unable to validate\"", "The page's C# sample prints this text when the validate job does not complete (sample program text, not a product message).",
  "win32", VAL, "Unable to validate {0}"),
]
# a second pass over CODES_VAL adds the return-value rows to CODES at load time

# ERROR_* tokens present in the fetched trees that are not rows, with the reason.
IGNORED = {
 "ERROR_SUCCESS": "success value, not a failure",
 "ERROR_IO_PENDING": "asynchronous operation still running, not a failure",
 "ERROR_INSUFFICIENT_BUFFER": "buffer-size protocol of Get/EnumerateVirtualDiskMetadata, not a rule of the file",
 "ERROR_FILE_NOT_FOUND": "AttachVirtualDisk on SD media in native mode, a host limitation, not a rule of the file",
}

def lines_of(path):
    with open(path, encoding="utf-8", errors="strict") as f:
        return f.read().split("\n")

def locate(treename, rel, quote):
    d, at = tree(treename)
    p = os.path.join(d, rel)
    if not os.path.isfile(p):
        die("missing file " + p)
    if quote.startswith("="):   # whole-line match
        hits = [i + 1 for i, l in enumerate(lines_of(p)) if l.strip() == quote[1:]]
    else:
        hits = [i + 1 for i, l in enumerate(lines_of(p)) if quote in l]
    if len(hits) != 1:
        die("quote found on %d lines (need exactly 1) in %s: %r" % (len(hits), rel, quote))
    return treename + "/" + rel + ":" + str(hits[0]), at, hits[0]

def clean(s):
    return re.sub(r"\s+", " ", s).strip()

# --- return values of ValidateVirtualHardDisk, parsed from the page
d, at = tree("win32")
val_lines = lines_of(os.path.join(d, VAL))
entries = []
for i, l in enumerate(val_lines):
    m = re.search(r"\*\*(.+?)\*\* \((\d+)\)", l)
    if m:
        entries.append((m.group(1), m.group(2), i + 1))
if [e[0] for e in entries] != CODES_VAL:
    die("return values on the page differ from the expected list: %r" % [e[0] for e in entries])
rows = []
for code, name, meaning, t, f, q in CODES:
    ref, at, ln = locate(t, f, q)
    rows.append((code, name, clean(meaning), ref, at, q))
for name, code, ln in entries:
    meaning = VAL_MEANING.get(name, "Return value of Msvm_ImageManagementService.ValidateVirtualHardDisk; the page gives the name only.")
    q = "**%s** (%s)" % (name, code)
    ref, at, ln2 = locate("win32", VAL, q)
    rows.append((code, name, meaning, ref, at, q))

crow = []
for tool, outcome, meaning, t, f, q in CHECK:
    ref, at, ln = locate(t, f, q)
    crow.append((tool, outcome, clean(meaning), ref, at, q.lstrip("=") if q.startswith("=") else q))

def write(path, header, data):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write("\t".join(header) + "\n")
        for r in data:
            for c in r:
                if "\t" in c or "\n" in c:
                    die("tab or newline in a field: %r" % c)
            f.write("\t".join(r) + "\n")

def newrow(item, group, value, ref, meaning, quote, at):
    tn, rest = ref.split("/", 1)
    return (item, group, value, "%s|%s|%s" % (item, group, value), tn + ":" + rest, "text",
            "%s; quote: %s; at %s" % (meaning, quote, at))

def stem(ref):
    return ref.rsplit(":", 1)[0].rsplit("/", 1)[-1].rsplit(".", 1)[0]

OUT = os.path.join(REPO, ".corpus-work", "vhdx", "lists", "invariant")
COLS = ["item", "group", "value", "key", "ref", "how", "notes"]
out_rows = [newrow(r[1], stem(r[3]), r[0], r[3], r[2], r[5], r[4]) for r in rows]
out_crow = [newrow(r[1], r[0], "", r[3], r[2], r[5], r[4]) for r in crow]
for lst in (out_rows, out_crow):
    if len({r[3] for r in lst}) != len(lst):
        die("duplicate keys in a list")
write(os.path.join(OUT, "error-codes.tsv"), COLS, out_rows)
write(os.path.join(OUT, "checker-outcomes.tsv"), COLS, out_crow)

# --- self-check
# (1) count by regex over the raw page text
raw = "\n".join(val_lines)
n_page = len(re.findall(r"\*\*[^*\n]+\*\* \(\d+\)", raw))
n_rows = sum(1 for r in rows if r[3].startswith("win32/" + VAL + ":") and r[3] != "" and re.match(r"^\*\*.*\*\* \(\d+\)$", r[5]))
if n_page != n_rows:
    die("self-check: page has %d return values, %d rows" % (n_page, n_rows))
# (2) every ERROR_* token in every tree is a row or ignored
seen = {}
for tn in ("sdk-api", "win32", "windowsserverdocs", "learn-snapshots", "windows-sdk-virtdisk"):
    td, _ = tree(tn)
    for root, dirs, files in os.walk(td):
        dirs[:] = [x for x in dirs if x != ".git"]
        for fn in files:
            if not fn.endswith((".md", ".txt", ".h")):
                continue
            try:
                txt = open(os.path.join(root, fn), encoding="utf-8").read()
            except UnicodeDecodeError:
                die("cannot decode " + os.path.join(root, fn))
            for tok in re.findall(r"\bERROR_[A-Z_0-9]+\b", txt):
                seen.setdefault(tok, os.path.join(root, fn))
names = {r[1] for r in rows}
bad = [t for t in seen if t not in names and t not in IGNORED]
if bad:
    die("self-check: ERROR_* tokens neither a row nor ignored: %s" % ", ".join(sorted(bad)))
# (3) re-read the TSVs and re-find each quote at its ref
for fn in ("error-codes.tsv", "checker-outcomes.tsv"):
    tl = open(os.path.join(OUT, fn), encoding="utf-8").read().split("\n")
    assert tl[-1] == ""
    for l in tl[1:-1]:
        c = l.split("\t")
        if len(c) != 7 or not (c[0] and c[1] and c[3] and c[4] and c[5] and c[6]):
            die("self-check: bad row in %s: %r" % (fn, l))
        tn, rest = c[4].split(":", 1)
        rel, ln = rest.rsplit(":", 1)
        q = c[6].split("; quote: ", 1)[1].rsplit("; at ", 1)[0]
        if q not in lines_of(os.path.join(tree(tn)[0], rel))[int(ln) - 1]:
            die("self-check: quote not at ref in %s: %r" % (fn, c[4]))
print("error-codes.tsv: %d rows; checker-outcomes.tsv: %d rows; ERROR_* tokens seen: %d (ignored with reason: %d)"
      % (len(rows), len(crow), len(seen), len([t for t in seen if t in IGNORED])))
