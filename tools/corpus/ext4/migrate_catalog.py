#!/usr/bin/env python3
"""migrate_catalog.py - convert the attempt-2 ext4 catalog (old record shape) to the record shapes of conventions section 3,
corpus-invariants and corpus-version-survey, and apply the decision and patch files other units wrote.

Run (from the repository root, Python 3.9+, stdlib only; git must be on PATH):

    python tools/corpus/ext4/migrate_catalog.py --old DIR --decisions A.tsv [B.tsv ...] --inv-decisions C.tsv [...] \\
        --patches P.jsonl [...] --out DIR [--src-root DIR] [--repo-root DIR] [--anchors DIR]

  --old          folder with the old cases.jsonl, invariants.jsonl, ledger.jsonl, sources.json and anchor-map.tsv, for example
                 the files of `git show ff45e07:catalog/ext4/<file>`. Read only.
  --decisions    case decision files (TSV, header id<TAB>action<TAB>target<TAB>detail; actions keep, recipe, merge, duplicate,
                 wrong, out-of-scope, invariant). Several files may be given; an ID in two files with different rows is an error.
  --inv-decisions  invariant decision files (same header; actions keep, duplicate, wrong, case).
  --patches      patch files (JSON lines {"id", "set": {"<field or dotted path>": value}, "append_notes": "<text>"}), applied in
                 the order given, after the migration, on the new record shape. Unknown ID, unknown top-level field or a path
                 into a missing parent is an error.
  --out          output folder (created): cases.jsonl, invariants.jsonl, ledger.jsonl, writer-recipes.jsonl, sources.json,
                 anchor-map.tsv and migration-report.txt. Every .jsonl is sorted by ID; the output is deterministic.
  --src-root     source trees (default ${CORPUS_SRC:-$HOME/.cache/corpus-src}); needs <name>/<tag> for every git source of the old
                 sources.json (linux v7.3, e2fsprogs v1.47.4): used to decide which pointer paths need a `linux:` or
                 `e2fsprogs:` prefix (one `git cat-file --batch-check` process per tree) and to read debugfs/set_fields.c.
  --repo-root    repository root (default: the current folder); the struct-field anchor lists are read from
                 <repo-root>/.corpus-work/ext4/lists/on-disk/struct-fields-*.tsv unless --anchors names another folder, and the vocabulary
                 of tools/corpus/common/lint-catalog.py is read from <repo-root> to check the mapping tables.

It exits non-zero (and writes nothing) on anything it cannot do: unreadable or malformed input, an unknown feature, a decision
for an unknown ID, a decision target that is not a live record after all decisions, a cycle, an unmapped vocabulary value, a
missing source tree. Records it could not convert cleanly are listed in migration-report.txt (and counted on stderr).
"""
import argparse
import importlib.util
import json
import os
import re
import subprocess
import sys
from collections import Counter, OrderedDict, defaultdict
from pathlib import Path

PREFIX = "EXT4"

# ----------------------------------------------------------------------------------------------------------------------------
# Tables
# ----------------------------------------------------------------------------------------------------------------------------

AREA_OF_FEATURE = {}
for _area, _features in (
        ("superblock", "SB GEOM BG MMP STATE RESIZE BIGALLOC SPECIAL"),
        ("inode", "INODE TIME OWNER HURD FILESIZE SPECIALFILE"),
        ("mapping", "EXTENTS BLOCKMAP SPARSE INLINE"),
        ("directory", "DIR HTREE NAME CASEFOLD LINK SYMLINK"),
        ("xattr", "XATTR ACL"),
        ("journal", "JOURNAL FC ORPHAN"),
        ("alloc", "ALLOC"),
        ("csum", "CSUM"),
        ("crypt", "CRYPT"),
        ("verity", "VERITY"),
        ("quota", "QUOTA"),
        ("convert", "CONVERT")):
    for _f in _features.split():
        AREA_OF_FEATURE[_f] = _area

CANON_WRITERS = ("ext4 driver", "ext3 driver", "mke2fs", "tune2fs", "e2fsck", "resize2fs", "debugfs", "e2fsdroid", "fuse2fs",
                 "e4defrag", "e2undo")
# spellings of a canonical writer
WRITER_ALIASES = {"mkfs.ext4": "mke2fs", "mklost+found": "mke2fs"}
# programs that are no canonical writer: raw name -> nearest canonical writer
NEAREST_WRITER = {"e2label": "tune2fs", "e2image": "debugfs"}
DEFAULT_NEAREST = "debugfs"
PROGRAM_RE = re.compile(r"(?<![\w.+-])(ext4 driver|ext3 driver|mke2fs|mkfs\.ext4|tune2fs|e2fsck|resize2fs|debugfs|e2fsdroid|fuse2fs|"
                        r"e4defrag|e2undo)(?![\w+-]|\.\w)")

# old reader action words -> reader vocabulary of lint-catalog.py (identity: every word the old catalog uses is in the vocabulary)
READER_MAP = {k: k for k in ("reads-as-valid", "refuse-mount", "mount-ro-only", "error-on-access", "remount-ro", "warn-continue",
                             "uses-redundant-copy", "not-detected", "unobserved")}
CHECKER_MAP = {k: k for k in ("no-change", "fix-no-loss", "fix-discards-data", "report-only", "abort", "not-detected", "unobserved")}
PATH_VALUES = ("read", "write", "mount")
# old ledger values -> allowed values (corpus-version-survey, "The ledger schema is fixed")
RECORDED_AS_MAP = {k: k for k in ("none", "latest-tools-option", "latest-driver", "older-driver")}
EXAMPLE_KIND_MAP = {"e2fsprogs-test": "e2fsprogs"}

CASE_ORDER = ("id", "area", "feature", "scenario", "status", "confidence", "build", "requires", "excludes", "expected", "files",
              "device", "reader_parameters", "lookup", "variants", "applies_to", "interacts_with", "supersedes", "superseded_by",
              "pointers", "retired_reason", "moved_to", "notes", "open", "trigger", "proof", "producible_by", "anchors",
              "anchor_keys")
INV_ORDER = ("id", "area", "rule", "status", "confidence", "break", "expected", "applies_to_cases", "examples", "pointers",
             "retired_reason", "moved_to", "notes", "open", "trigger", "proof", "producible_by", "anchors", "anchor_keys")
RECIPE_ORDER = ("id", "what", "writer", "options", "pointers", "forms", "area", "status", "confidence", "retired_reason",
                "moved_to", "notes")
LEDGER_ORDER = ("id", "change_key", "cases", "recorded_as", "driver_needed", "migration", "pointers", "notes")

CASE_ACTIONS = ("keep", "recipe", "merge", "duplicate", "wrong", "out-of-scope", "invariant")
INV_ACTIONS = ("keep", "duplicate", "wrong", "case")

SET_CMDS = {"set_inode_field": "inode", "sif": "inode", "set_super_value": "super", "ssv": "super",
            "set_block_group": "bg", "set_bg": "bg", "set_mmp_value": "mmp", "smmp": "mmp"}
SET_CMD_RE = re.compile(r"(?<![\w-])(set_inode_field|sif|set_super_value|ssv|set_block_group|set_bg|set_mmp_value|smmp)(?![\w-])")
# debugfs table -> (struct variable of set_fields.c, e2fsprogs struct, linux struct)
FIELD_TABLES = {"super": ("super_fields", "set_sb", "ext2_super_block", "ext4_super_block", "s_"),
                "inode": ("inode_fields", "set_inode", "ext2_inode_large", "ext4_inode", "i_"),
                "bg": ("ext4_bg_fields", "set_gd4", "ext4_group_desc", "ext4_group_desc", "bg_"),
                "mmp": ("mmp_fields", "set_mmp", "mmp_struct", "mmp_struct", "bg_")}
C_CONSTANTS = {"EXT2_NDIR_BLOCKS": 12, "EXT2_IND_BLOCK": 12, "EXT2_DIND_BLOCK": 13, "EXT2_TIND_BLOCK": 14}
PROSE_WORDS = {"on", "with", "or", "and", "to", "for", "of", "in", "from", "at", "a", "an", "the", "that", "when", "where", "which",
               "then", "mapping", "mount", "volume", "by", "as", "is", "it", "if"}
UNSPECIFIED = "unspecified"


class Fail(Exception):
    pass


def die(message):
    raise Fail(message)


# ----------------------------------------------------------------------------------------------------------------------------
# Reading and writing
# ----------------------------------------------------------------------------------------------------------------------------

def read_text(path):
    try:
        return Path(path).read_text(encoding="utf-8-sig")
    except OSError as error:
        die(f"cannot read {path}: {error}")
    except UnicodeDecodeError as error:
        die(f"{path}: not UTF-8 ({error})")


def read_jsonl(path):
    out = []
    for number, raw in enumerate(read_text(path).split("\n"), 1):
        if not raw.strip():
            continue
        try:
            rec = json.loads(raw)
        except json.JSONDecodeError as error:
            die(f"{path}:{number}: not JSON ({error})")
        if not isinstance(rec, dict):
            die(f"{path}:{number}: not a JSON object")
        out.append(rec)
    return out


def read_tsv(path):
    rows = [line.rstrip("\r").split("\t") for line in read_text(path).split("\n") if line.strip("\r ")]
    if not rows:
        die(f"{path}: empty")
    return rows[0], rows[1:]


def ordered(rec, order):
    out = OrderedDict()
    for key in order:
        if key in rec:
            out[key] = rec[key]
    for key in sorted(set(rec) - set(order)):
        out[key] = rec[key]
    return out


def dumps(rec):
    return json.dumps(rec, ensure_ascii=False)


def write_lines(path, lines):
    with open(path, "w", encoding="utf-8", newline="\n") as handle:
        for line in lines:
            handle.write(line + "\n")


def dedupe(items):
    seen, out = set(), []
    for item in items:
        key = json.dumps(item, sort_keys=True) if not isinstance(item, str) else item
        if key not in seen:
            seen.add(key)
            out.append(item)
    return out


def sentence(text):
    text = (text or "").strip()
    return text if not text or text[-1] in ".!?:;" else text + "."


def join_notes(*parts):
    return "\n".join(p for p in parts if isinstance(p, str) and p.strip())


# ----------------------------------------------------------------------------------------------------------------------------
# Lint vocabulary check
# ----------------------------------------------------------------------------------------------------------------------------

def check_vocabulary(repo_root):
    path = Path(repo_root) / "tools" / "corpus" / "common" / "lint-catalog.py"
    if not path.is_file():
        die(f"cannot check the vocabulary: {path} not found (pass --repo-root)")
    spec = importlib.util.spec_from_file_location("lint_catalog_vocab", str(path))
    module = importlib.util.module_from_spec(spec)
    saved = sys.dont_write_bytecode
    sys.dont_write_bytecode = True
    try:
        spec.loader.exec_module(module)
    finally:
        sys.dont_write_bytecode = saved
    for name, mapping in (("READER", READER_MAP), ("CHECKER", CHECKER_MAP), ("RECORDED_AS", RECORDED_AS_MAP)):
        allowed = getattr(module, name)
        for old, new in mapping.items():
            if new not in allowed:
                die(f"mapping table {name}: {old!r} -> {new!r} is not in the vocabulary of lint-catalog.py ({', '.join(allowed)})")
    if tuple(PATH_VALUES) != tuple(module.PATHS):
        die(f"reader path vocabulary of lint-catalog.py is {module.PATHS}, the script knows {PATH_VALUES}")
    return module


# ----------------------------------------------------------------------------------------------------------------------------
# Sources and pointers
# ----------------------------------------------------------------------------------------------------------------------------

class Trees:
    """The pinned source trees: which paths exist at the pinned tag of each tree (one batch process per tree)."""

    def __init__(self, src_root, old_sources):
        self.pinned = {}
        self.dirs = {}
        for source in old_sources:
            if source.get("kind") == "git":
                name, tag = source["name"], source["tag"]
                folder = Path(src_root) / name / tag
                if not (folder / ".git").exists():
                    die(f"source tree {folder} not found (set CORPUS_SRC or pass --src-root; fetch with tools/corpus/ext4/fetch-sources.sh)")
                self.pinned[name] = tag
                self.dirs[name] = folder
        for name in ("linux", "e2fsprogs"):
            if name not in self.pinned:
                die(f"the old sources.json has no git source {name!r}")
        self.exists = {}

    def probe(self, paths):
        paths = sorted(set(paths))
        for name in ("linux", "e2fsprogs"):
            if not paths:
                break
            query = "".join(f"refs/tags/{self.pinned[name]}:{p}\n" for p in paths)
            env = dict(os.environ, GIT_NO_LAZY_FETCH="1")
            proc = subprocess.run(["git", "-C", str(self.dirs[name]), "cat-file", "--batch-check=%(objectname)"],
                                  input=query.encode("utf-8"), stdout=subprocess.PIPE, stderr=subprocess.PIPE, env=env)
            if proc.returncode != 0:
                die(f"git cat-file failed in {self.dirs[name]}: {proc.stderr.decode('utf-8', 'replace').strip()}")
            lines = proc.stdout.decode("utf-8").split("\n")
            if lines and lines[-1] == "":
                lines.pop()
            if len(lines) != len(paths):
                die(f"git cat-file in {self.dirs[name]} answered {len(lines)} lines for {len(paths)} paths")
            for path, line in zip(paths, lines):
                self.exists[(name, path)] = not line.endswith(" missing")

    def in_both(self, path):
        return self.exists[("linux", path)] and self.exists[("e2fsprogs", path)]

    def has_file(self, name, path):
        self.probe_one(name, path)
        return self.exists[(name, path)]

    def probe_one(self, name, path):
        if (name, path) not in self.exists:
            self.probe([path])


REF_PATH = re.compile(r"^(?P<path>[^\s:]+):(?P<line>\d+(?:-\d+)?)(?P<rest>\s.*)?$", re.S)
REF_COMMIT = re.compile(r"^(?P<hash>[0-9a-f]{7,40})(?:\s+(?P<subject>.*))?$", re.S)


def source_of_tag(at):
    """(source name, normalised tag) of an `at` value of the old data."""
    if at.startswith("E2FSPROGS-") or at.startswith("PQ_SNAPSHOT"):
        return "e2fsprogs", at
    m = re.match(r"^v?(\d+)\.\d", at)
    if not m:
        die(f"cannot tell which source the tag {at!r} belongs to")
    name = "e2fsprogs" if m.group(1) == "1" else "linux"
    return name, at if at.startswith("v") else "v" + at


class Pointers:
    def __init__(self, trees, refs):
        self.trees = trees
        paths = []
        for ref in refs:
            m = REF_PATH.match(ref)
            if m and not REF_COMMIT.match(ref):
                paths.append(m.group("path"))
        trees.probe(paths)

    def convert(self, ref, at):
        ref = ref.strip()
        commit = REF_COMMIT.match(ref)
        if commit and not re.match(r"^[0-9a-f]+:\d", ref):
            subject = (commit.group("subject") or "").strip()
            return f"commit {commit.group('hash')}" + (f" {subject}" if subject else "")
        m = REF_PATH.match(ref)
        if not m:
            die(f"pointer reference not understood: {ref!r}")
        name, tag = source_of_tag(at)
        path = m.group("path")
        prefix = f"{name}:" if self.trees.in_both(path) else ""
        suffix = f"@{tag}" if tag != self.trees.pinned[name] else ""
        return f"{prefix}{path}:{m.group('line')}{suffix}{m.group('rest') or ''}"

    def convert_all(self, sources):
        return dedupe([self.convert(s["ref"], s["at"]) for s in sources or []])


def collect_refs(records):
    refs = []

    def walk(node):
        if isinstance(node, dict):
            if "ref" in node and "at" in node and isinstance(node["ref"], str):
                refs.append(node["ref"])
            for v in node.values():
                walk(v)
        elif isinstance(node, list):
            for v in node:
                walk(v)
    walk(records)
    return refs


# ----------------------------------------------------------------------------------------------------------------------------
# debugfs field tables and the struct-field anchors
# ----------------------------------------------------------------------------------------------------------------------------

class FieldTables:
    def __init__(self, e2fsprogs_dir, anchors_dir):
        self.tables = {}
        text = read_text(Path(e2fsprogs_dir) / "debugfs" / "set_fields.c")
        text = re.sub(r"/\*.*?\*/", "", text, flags=re.S)
        entry = re.compile(r'\{\s*"(?P<name>[^"]+)"\s*,\s*(?P<ptr>NULL|&[^,]+?)\s*,\s*(?P<ptr2>NULL|&[^,]+?)\s*,\s*'
                           r'(?P<size>[^,]+?)\s*,\s*(?P<func>\w+)\s*(?:,\s*(?P<flags>[\w|]+)\s*(?:,\s*(?P<max>\w+))?)?\s*\}')
        for kind, (table, var, *_rest) in FIELD_TABLES.items():
            m = re.search(r"static struct field_set_info " + table + r"\[\]\s*=\s*\{(.*?)\n\};", text, re.S)
            if not m:
                die(f"debugfs/set_fields.c: table {table} not found")
            rows = {}
            for e in entry.finditer(m.group(1)):
                rows[e.group("name")] = e.groupdict()
            if not rows:
                die(f"debugfs/set_fields.c: table {table} parsed to nothing")
            self.tables[kind] = rows
        self.anchor = defaultdict(list)    # item -> [(group, offset, size)]
        by_group = defaultdict(list)
        files = sorted(Path(anchors_dir).glob("struct-fields-*.tsv"))
        if not files:
            die(f"no struct-fields-*.tsv in {anchors_dir}")
        for f in files:
            header, rows = read_tsv(f)
            if header[:3] != ["item", "group", "value"]:
                die(f"{f}: header must start item group value")
            for cells in rows:
                if len(cells) < 3:
                    continue
                m2 = re.match(r"^(\d+):(\d+)$", cells[2])
                if not m2:
                    continue
                item, group, off, size = cells[0], cells[1], int(m2.group(1)), int(m2.group(2))
                self.anchor[item].append((group, off, size))
                by_group[group].append((item, off, size))
        self.by_group = by_group

    @staticmethod
    def check_suffix(field):
        if len(field) <= 3:
            return 0
        tail = field[-3:]
        return 1 if tail == "_lo" else 2 if tail == "_hi" else 0

    def find(self, kind, raw_field):
        """debugfs's find_field: (table row, array index or None, suffix 0/1/2) or None."""
        prefix = FIELD_TABLES[kind][4]
        field = raw_field[len(prefix):] if raw_field.startswith(prefix) else raw_field
        idx = None
        m = re.match(r"^(.*)\[([^\]]+)\]$", field)
        if m:
            field = m.group(1)
            try:
                idx = int(m.group(2), 0)
            except ValueError:
                field = raw_field[len(prefix):] if raw_field.startswith(prefix) else raw_field
                idx = None
        suffix = self.check_suffix(field)
        base = field[:-3] if suffix else field
        for name, row in self.tables[kind].items():
            if suffix and row["ptr2"] == "NULL":
                continue
            flags = row["flags"] or ""
            if "FLAG_ARRAY" in flags:
                if idx is None or name != base:
                    continue
                mx = row["max"]
                if mx is not None and mx.isdigit() and idx >= int(mx):
                    continue
            elif name != base:
                continue
            return row, idx, suffix
        return None

    def member_anchor(self, kind, ptr):
        """(offset, size, linux struct, linux field name, e2fsprogs struct, member) of a `&set_x.member[idx]` expression."""
        _t, var, estruct, lstruct, _p = FIELD_TABLES[kind]
        m = re.match(r"^&\s*" + var + r"\.([\w.]+?)(?:\[(\w+)\])?$", ptr.strip())
        if not m:
            return None
        member, sub = m.group(1), m.group(2)
        rows = [r for r in self.anchor.get(f"{estruct}.{member}", []) if r[0] == f"e2fsprogs:{estruct}"]
        if len(rows) != 1:
            return None
        _g, off, size = rows[0]
        elem = 0
        if sub is not None:
            elem = int(sub) if sub.isdigit() else C_CONSTANTS.get(sub)
            if elem is None:
                return None
        return off, size, lstruct, estruct, member, elem

    def linux_name(self, lstruct, estruct, member, off, size):
        """The linux struct and field of an e2fsprogs member: the same name at the same place, else the only linux field there."""
        same = [r for r in self.anchor.get(f"{lstruct}.{member}", []) if r[0] == lstruct]
        if len(same) == 1 and same[0][1] == off and same[0][2] == size:
            return lstruct, member
        at = [i for i, o, s in self.by_group.get(lstruct, []) if o == off and s == size]
        if len(at) > 1:
            norm = re.sub(r"_(lo|hi|high|low)$", "", member)
            at = [i for i in at if re.sub(r"_(lo|hi|high|low)$", "", i[len(lstruct) + 1:]) == norm] or at
        if len(at) == 1:
            return lstruct, at[0][len(lstruct) + 1:]
        return estruct, member


def parse_set_commands(text):
    """[{kind, cmd, target, field, value}] of the debugfs set_* commands written in a text."""
    out = []
    for m in SET_CMD_RE.finditer(text or ""):
        kind = SET_CMDS[m.group(1)]
        rest = text[m.end():]
        pos, target = 0, None
        if kind in ("inode", "bg"):
            mt = re.match(r"\s+(<[^>]+>|\d+)(?=[\s,;.)'`]|$)", rest)
            if not mt:
                continue
            target, pos = mt.group(1), mt.end()
        mf = re.match(r"\s+([A-Za-z_][A-Za-z_0-9]*(?:\[[^\]\s]+\])?)(?=[\s,;.)'`]|$)", rest[pos:])
        if not mf:
            continue
        field = mf.group(1)
        if field in SET_CMDS:
            continue
        pos += mf.end()
        mv = re.match(r"\s+((?:[^\s<(),;'`]|<[^>]*>)+)", rest[pos:])
        value = None
        if mv:
            value = mv.group(1).rstrip(".")
            if value.lower() in PROSE_WORDS or not value:
                value = None
        out.append({"kind": kind, "cmd": m.group(1), "target": target, "field": field, "value": value})
    return out


def split_value(token, lo_size, hi_size):
    """Split a numeric literal over a low and a high part; None when the token is not a plain integer."""
    try:
        n = int(token, 0)
    except (TypeError, ValueError):
        return None
    lo = n & ((1 << (8 * lo_size)) - 1)
    hi = n >> (8 * lo_size)
    if hi >= (1 << (8 * hi_size)):
        return None
    fmt = (lambda v: hex(v)) if token.lower().startswith("0x") else (lambda v: str(v))
    return fmt(lo), fmt(hi)


def make_edits(tables, commands, problems, rid):
    """(edits, recompute checksum) for parsed set_* commands. Problems go to the list as (category, id, text)."""
    edits, recompute = [], False
    for c in commands:
        kind, field, value = c["kind"], c["field"], c["value"]
        if field.endswith("checksum") and value == "calc":
            recompute = True
            continue
        shown = value if value is not None else f"<{UNSPECIFIED}>"
        found = tables.find(kind, field)
        estruct = FIELD_TABLES[kind][2]
        if not found:
            edits.append({"structure": estruct, "field": field, "offset": None, "size": None, "value": shown})
            problems.append(("null-offset", rid, f"{c['cmd']} {field}: not a field of the debugfs table at v1.47.4 (older name?)"))
            continue
        row, idx, suffix = found
        info_size = int(row["size"]) if row["size"].isdigit() else None
        func = row["func"]
        parts = []                       # (ptr expression, size override, value)
        ptr, ptr2 = row["ptr"], row["ptr2"]
        lo_size = 4 if info_size in (5, 6) else info_size
        if suffix == 1:
            parts.append((ptr, lo_size, shown))
        elif suffix == 2:
            hi_size = info_size - lo_size if info_size in (5, 6) else info_size
            parts.append((ptr2, hi_size, shown))
        elif ptr2 != "NULL":
            hi_size = info_size - lo_size if info_size in (5, 6) else info_size
            halves = split_value(value, lo_size, hi_size) if func == "parse_uint" and value else None
            if halves:
                parts.append((ptr, lo_size, halves[0]))
                parts.append((ptr2, hi_size, halves[1]))
            elif func == "parse_uint":
                parts.append((ptr, lo_size, f"low {8 * lo_size} bits of {shown}"))
                parts.append((ptr2, hi_size, f"bits above the low {8 * lo_size} of {shown}"))
            else:
                edits.append({"structure": estruct, "field": row["name"], "offset": None, "size": None, "value": shown})
                problems.append(("null-offset", rid, f"{c['cmd']} {field}: debugfs splits the value over {ptr} and {ptr2}; "
                                 "a time value, not split here"))
                continue
        else:
            parts.append((ptr, info_size, shown))
        for p, size, val in parts:
            if p == "NULL":
                edits.append({"structure": estruct, "field": row["name"], "offset": None, "size": None, "value": val})
                problems.append(("null-offset", rid, f"{c['cmd']} {field}: the debugfs field has no storage (computed)"))
                continue
            anchor = tables.member_anchor(kind, p)
            if not anchor:
                edits.append({"structure": estruct, "field": row["name"], "offset": None, "size": None, "value": val})
                problems.append(("null-offset", rid, f"{c['cmd']} {field}: {p} not found once in the struct-field anchors"))
                continue
            off, asize, lstruct, es, member, elem = anchor
            if "FLAG_ARRAY" in (row["flags"] or ""):
                size = info_size
                off = off + (idx or 0) * size
                lname = tables.linux_name(lstruct, es, member, off - (idx or 0) * size, asize)
                name = f"{lname[1]}[{idx}]"
                edits.append({"structure": lname[0], "field": name, "offset": off, "size": size, "value": val})
                continue
            if elem:
                off = off + elem * (info_size or 4)
                lname = tables.linux_name(lstruct, es, member, off - elem * (info_size or 4), asize)
                edits.append({"structure": lname[0], "field": f"{lname[1]}[{elem}]", "offset": off, "size": info_size or 4,
                              "value": val})
                continue
            lname = tables.linux_name(lstruct, es, member, off, asize)
            edits.append({"structure": lname[0], "field": lname[1], "offset": off, "size": asize, "value": val})
    return dedupe(edits), recompute


# ----------------------------------------------------------------------------------------------------------------------------
# Writers and build recipes
# ----------------------------------------------------------------------------------------------------------------------------

ARG = r"(?:<[^>]*>|[^\s;()<-])(?:<[^>]*>|[^\s;()<])*"
FLAG_RE = re.compile(r"(?<![\w-])(-[A-Za-z])(?![\w-])(?:\s+(" + ARG + r"))?")


def flags_of(text):
    out = []
    for m in FLAG_RE.finditer(text or ""):
        arg = (m.group(2) or "").rstrip(",")
        if arg.lower() in PROSE_WORDS:
            arg = ""
        out.append(m.group(1) + (f" {arg}" if arg else ""))
    return out


def merge_flags(*lists):
    out = []
    for lst in lists:
        for item in lst:
            out.append(item)
    out = dedupe(out)
    # drop a bare flag when a longer option with the same flag is there
    return [o for o in out if not any(p != o and p.startswith(o + " ") for p in out)]


def canon_name(raw):
    return WRITER_ALIASES.get(raw, raw)


def normalise_writer(raw):
    """-> {writer, known, flags (from the writer text), cmd, notes}"""
    text = raw.strip()
    info = {"writer": None, "known": True, "flags": [], "cmd": None, "tags": []}
    stripped = re.sub(r"^e2fsprogs\s*:\s*", "", text)
    if stripped == text:
        stripped = re.sub(r"^e2fsprogs\s+(?=\S)", "", text)
    t = stripped
    first = PROGRAM_RE.match(t)
    if first and not t.startswith("libext2fs"):
        info["writer"] = canon_name(first.group(1))
        rem = t[first.end():]
        seg = re.split(r"\s*[,;(]|\s+(?:via|through|on|and|or|with|then)\b", rem, maxsplit=1)[0]
        if info["writer"] == "debugfs":
            m = re.match(r"\s+([a-z][a-z_0-9]*)\b(?!\.)", seg)
            if m and m.group(1) not in PROSE_WORDS:
                info["cmd"] = m.group(1)
                seg = seg[m.end():]
        info["flags"] = flags_of(seg)
        return info
    if t.startswith("libext2fs") or t.startswith("("):
        m = re.search(r"\b(?:via|through|on)\s+(?:the\s+)?" + PROGRAM_RE.pattern, t)
        if m:
            info["writer"] = canon_name(m.group(1))
            return info
        m = PROGRAM_RE.search(t)
        if m:
            info["writer"] = canon_name(m.group(1))
            info["tags"].append("first-mentioned program")
            return info
        info["writer"] = "debugfs"
        info["tags"].append("libext2fs default debugfs")
        return info
    word = re.match(r"^([A-Za-z0-9_.+-]+)", t)
    name = word.group(1) if word else t
    if name in WRITER_ALIASES:
        info["writer"] = WRITER_ALIASES[name]
        return info
    info["writer"] = NEAREST_WRITER.get(name, DEFAULT_NEAREST)
    info["known"] = False
    return info


def era_of(entry, writer):
    to = entry.get("to")
    if to is None:
        return "latest"
    to = re.sub(r"^e2fsprogs\s+", "", str(to)).strip()
    return f"older:{writer} {to}"


def option_strings(option, writer):
    """(option strings, residual text for how or None). A `<tool>:` prefix of the same tool is dropped, another tool's is kept;
    `-R '<command>'` of a debugfs command line and parenthetical remarks are not options."""
    if not isinstance(option, str) or not option.strip():
        return [], None
    original = option.strip()
    text, prefix = original, ""
    m = re.match(r"^([A-Za-z0-9_.+-]+):(?=\S)", text)
    if m:
        tool = m.group(1)
        text = text[m.end():]
        if canon_name(tool) != writer:
            prefix = tool + ":"
    clean = re.sub(r"\([^()]*\)", "", re.sub(r"-R\s+(?:'[^']*'|\"[^\"]*\")", "", text))
    flags = flags_of(clean)
    if flags:
        return [prefix + f for f in flags], (None if " ".join(flags) == text else original)
    stripped = clean.strip()
    if prefix and stripped:
        return [prefix + stripped], (None if stripped == text else original)
    return [], original


def shorten(text, limit=100):
    text = " ".join(str(text).split())
    return text if len(text) <= limit else text[:limit - 3] + "..."


class BuildContext:
    def __init__(self, tables, problems):
        self.tables, self.problems = tables, problems


def convert_build(old, ctx):
    """The build list of an old case."""
    rid = old["id"]
    trigger = (old.get("trigger") or "").strip()
    out = []
    for entry in old.get("written_by") or []:
        raw = entry["writer"]
        info = normalise_writer(raw)
        writer = info["writer"]
        if not info["known"]:
            ctx.problems.append(("unknown-writer", rid, f"writer {raw!r} is no canonical writer; recorded as {writer}, raw text in how"))
        if info["tags"]:
            ctx.problems.append(("writer-guess", rid, f"writer {raw!r} -> {writer} ({info['tags'][0]})"))
        option = entry.get("option")
        opt_strings, opt_text = option_strings(option, writer)
        commands = parse_set_commands(" ; ".join(x for x in (raw, option if isinstance(option, str) else "") if x))
        is_set = writer == "debugfs" and (info["cmd"] in SET_CMDS or commands)
        how = [sentence(trigger)]
        if raw.strip() != writer:
            how.append(f"Writer (attempt 2): {raw.strip().rstrip('.')}.")
        if is_set:
            if not commands:
                commands = parse_set_commands(trigger)
                if commands:
                    how.append("Edits read from the trigger text (attempt 2).")
            edits, recompute = make_edits(ctx.tables, commands, ctx.problems, rid)
            if not edits:
                kind = SET_CMDS.get(info["cmd"], "super")
                edits = [{"structure": FIELD_TABLES[kind][2], "field": UNSPECIFIED, "offset": None, "size": None,
                          "value": UNSPECIFIED}]
                ctx.problems.append(("unparsed-edit", rid, f"{raw!r}: no field and value found in the option or trigger text"))
            if opt_text:
                how.append(f"Option (attempt 2): {opt_text}.")
            recipe = OrderedDict([("by", "field-edit"), ("base", "fresh image"), ("edits", edits), ("checksum", "recompute"),
                                  ("how", " ".join(h for h in how if h) or "see scenario")])
        else:
            options = merge_flags([info["cmd"]] if info["cmd"] else [], info["flags"], opt_strings)
            if opt_text:
                how.append(f"Option (attempt 2): {opt_text}.")
            recipe = OrderedDict([("by", "writer"), ("writer", writer), ("options", options), ("era", era_of(entry, writer)),
                                  ("how", " ".join(h for h in how if h) or "see scenario")])
        out.append(recipe)
    if old.get("status") == "reader-only" and not out:
        commands = parse_set_commands(trigger)
        edits, recompute = make_edits(ctx.tables, commands, ctx.problems, rid) if commands else ([], False)
        if not edits:
            edits = [{"structure": UNSPECIFIED, "field": UNSPECIFIED, "offset": None, "size": None, "value": UNSPECIFIED}]
            ctx.problems.append(("unparsed-edit", rid, "reader-only: the trigger names no debugfs set_* command; edit not structured"))
        out.append(OrderedDict([("by", "field-edit"), ("base", "fresh image"), ("edits", edits), ("checksum", "recompute"),
                                ("how", trigger or "see scenario")]))
    if not out:
        ctx.problems.append(("no-build", rid, "the old record names no writer and is not reader-only"))
    return dedupe(out)


def history_line(old):
    parts = []
    for entry in old.get("written_by") or []:
        text = shorten(entry["writer"])
        if isinstance(entry.get("option"), str) and entry["option"].strip():
            text += f" [{shorten(entry['option'])}]"
        text += f" {entry.get('from')}..{entry.get('to') or 'latest'}"
        parts.append(text)
    return (f"History (attempt 2): since {old.get('since')}; written by " + (", ".join(parts) if parts else "no writer")
            + f"; version signal {old.get('version_signal')}.")


# ----------------------------------------------------------------------------------------------------------------------------
# Cases
# ----------------------------------------------------------------------------------------------------------------------------

def area_of(feature):
    m = re.match(r"^" + PREFIX + r"-([A-Z0-9]+)$", feature)
    if not m or m.group(1) not in AREA_OF_FEATURE:
        die(f"unknown feature {feature!r}")
    return AREA_OF_FEATURE[m.group(1)]


def convert_requires(old, key, problems):
    out = []
    for e in old.get(key) or []:
        if isinstance(e, dict) and set(e) == {"option", "value"} and isinstance(e["option"], str) and ":" in e["option"]:
            value = e["value"]
            if not isinstance(value, str):
                problems.append(("requires", old["id"], f"{key}: value {value!r} of {e['option']} is not a string"))
                value = str(value)
            out.append(OrderedDict([("option", e["option"]), ("value", value)]))
        elif isinstance(e, dict) and set(e) == {"mount"} and isinstance(e["mount"], str):
            out.append(OrderedDict([("mount", e["mount"])]))
        elif isinstance(e, dict) and set(e) == {"case"} and isinstance(e["case"], str):
            out.append(OrderedDict([("case", e["case"])]))
        else:
            problems.append(("requires", old["id"], f"{key}: entry kept as it is, not machine-readable: {dumps(e)[:80]}"))
            out.append(e)
    return out


def convert_case(old, pointers, ctx):
    rid = old["id"]
    notes = [old.get("notes") or ""]
    if old.get("incomplete"):
        inc = old["incomplete"]
        text = "; ".join(i if isinstance(i, str) else dumps(i) for i in inc) if isinstance(inc, list) else str(inc)
        notes.append(f"Incomplete (attempt 2): {text}")
    notes.append(history_line(old))
    ptrs = pointers.convert_all(old.get("source"))
    rec = OrderedDict()
    rec["id"] = rid
    rec["area"] = area_of(old["feature"])
    rec["feature"] = old["feature"]
    rec["scenario"] = old["name"]
    rec["status"] = old["status"]
    rec["confidence"] = "sourced" if old.get("source") else "hypothesis"
    rec["build"] = convert_build(old, ctx)
    rec["requires"] = convert_requires(old, "requires", ctx.problems)
    rec["excludes"] = convert_requires(old, "excludes", ctx.problems)
    rec["expected"] = OrderedDict([("reader", "unobserved"), ("checker", "unobserved"), ("logical_effect", old.get("logical_effect") or "")])
    variants, moved = [], []
    for v in old.get("variants") or []:
        if isinstance(v, dict) and set(v) == {"name", "values"}:
            v = OrderedDict([("setting", v["name"]), ("values", v["values"])])
        if (isinstance(v, dict) and set(v) == {"setting", "values"} and isinstance(v["values"], list) and v["values"]
                and all(isinstance(x, str) for x in v["values"])):
            variants.append(v)
        elif isinstance(v, dict) and set(v) == {"name", "note"}:
            moved.append(f"Variant (attempt 2): {v['name']}: {v['note']}")
            ctx.problems.append(("variants", rid, f"variant {{name, note}} has no values; moved to notes: {v['name']}"))
        else:
            variants.append(v)
            ctx.problems.append(("variants", rid, f"variant not of the shape {{setting, values}}, kept: {dumps(v)[:80]}"))
    rec["variants"] = variants
    if moved:
        notes.extend(moved)
    rec["applies_to"] = old.get("applies_to") or []
    rec["interacts_with"] = list(old.get("interacts_with") or [])
    rec["supersedes"] = old.get("supersedes")
    rec["superseded_by"] = old.get("superseded_by")
    rec["pointers"] = ptrs
    if old.get("retired_reason") is not None:
        rec["retired_reason"] = old["retired_reason"]
    if old.get("moved_to") is not None:
        rec["moved_to"] = old["moved_to"]
    rec["notes"] = join_notes(*notes)
    return rec


# ----------------------------------------------------------------------------------------------------------------------------
# Decisions
# ----------------------------------------------------------------------------------------------------------------------------

def read_decisions(paths, actions, label):
    rows = {}
    for path in paths:
        header, body = read_tsv(path)
        if header[:4] != ["id", "action", "target", "detail"] or len(header) != 4:
            die(f"{path}: header must be id<TAB>action<TAB>target<TAB>detail, got {header}")
        for n, cells in enumerate(body, 2):
            if cells[0].startswith("#"):
                continue
            if len(cells) > 4:
                die(f"{path}:{n}: {len(cells)} columns, expected 4")
            cells = cells + [""] * (4 - len(cells))
            rid, action, target, detail = [c.strip() for c in cells]
            if action not in actions:
                die(f"{path}:{n}: {rid}: unknown {label} action {action!r} (allowed: {', '.join(actions)})")
            row = (action, target, detail)
            if rid in rows and rows[rid][0] != row:
                die(f"{path}:{n}: {rid} has different rows in the decision files: {rows[rid][0]} and {row}")
            rows.setdefault(rid, (row, path))
    return {rid: row for rid, (row, _p) in rows.items()}


class Registry:
    """The case and invariant records and the redirection of links to retired records."""

    def __init__(self, cases, invariants, recipes):
        self.cases, self.invariants, self.recipes = cases, invariants, recipes

    def chain(self, rid):
        out, current = [rid], rid
        for _ in range(1000):
            rec = self.cases.get(current) or self.invariants.get(current)
            if rec is None or rec["status"] != "retired" or not rec.get("moved_to"):
                break
            current = rec["moved_to"]
            out.append(current)
        return " -> ".join(out) + (f" ({(self.cases.get(current) or self.invariants.get(current) or {}).get('retired_reason')})")

    def resolve(self, rid):
        """Follow moved_to chains: ('case', id) | ('invariant', id) | ('recipe', id) | ('gone', None)."""
        seen = []
        current = rid
        while True:
            if current in seen:
                die(f"cycle of moved_to links: {' -> '.join(seen + [current])}")
            seen.append(current)
            if current in self.cases:
                rec = self.cases[current]
            elif current in self.invariants:
                rec = self.invariants[current]
            elif current in self.recipes:
                return ("recipe", current)
            else:
                die(f"link to unknown record {current!r}")
            if rec["status"] != "retired":
                return ("case" if current in self.cases else "invariant", current)
            moved = rec.get("moved_to")
            if not moved:
                return ("gone", None)
            current = moved


def mark_case_decisions(decisions, cases, recipes, problems):
    """Stage 1: validate the rows, mark the retirements and create the writer recipes. Targets are resolved later."""
    for rid, (action, target, detail) in decisions.items():
        if rid not in cases:
            die(f"decision for unknown case {rid}")
        if action != "keep" and cases[rid]["status"] == "retired":
            if action in ("merge", "duplicate") and cases[rid].get("retired_reason") == "duplicate" and cases[rid].get("moved_to") == target:
                continue                  # the old catalog retired it the same way already
            die(f"decision {action} for {rid}, which is retired in the old catalog already")
        if action in ("merge", "duplicate"):
            if not target:
                die(f"{action} of {rid} needs a target")
            if target not in cases:
                die(f"{action} of {rid}: target {target} is not a case")
            if target == rid:
                die(f"{action} of {rid}: target is the case itself")
        if action == "recipe" and not detail:
            die(f"recipe decision for {rid} needs the recipe text in detail")
        if action == "invariant" and not target:
            die(f"invariant decision for {rid} needs an invariant ID as target")
    recipe_by_text = OrderedDict()
    for rid in sorted(decisions):
        action, target, detail = decisions[rid]
        rec = cases[rid]
        if action == "keep" or rec["status"] == "retired":
            continue
        rec["status"] = "retired"
        if action in ("merge", "duplicate"):
            rec["retired_reason"] = "duplicate"
            rec["moved_to"] = target
        elif action == "wrong":
            rec["retired_reason"] = "wrong"
            if detail:
                rec["notes"] = join_notes(rec["notes"], detail)
        elif action == "out-of-scope":
            rec["retired_reason"] = "out-of-scope"
            if detail:
                rec["notes"] = join_notes(rec["notes"], detail)
        elif action == "invariant":
            rec["retired_reason"] = "moved-to-invariant"
            rec["moved_to"] = target
        elif action == "recipe":
            rec["retired_reason"] = "out-of-scope"
            recipe_by_text.setdefault(detail, []).append(rid)
    # recipe IDs in the order of the lowest old case ID of each text
    for n, (text, ids) in enumerate(sorted(recipe_by_text.items(), key=lambda kv: kv[1][0]), 1):
        recipe_id = f"{PREFIX}-R-{n:03d}"
        first = cases[ids[0]]
        wr = next((b for b in first["build"] if b["by"] == "writer"), None)
        if wr is None:
            problems.append(("recipe-writer", ids[0], "no writer recipe in the build of the first case: recipe writer set to debugfs"))
        forms = []
        pointers = []
        for cid in ids:
            forms += [x.strip() for x in decisions[cid][1].split(",") if x.strip()]
            pointers += cases[cid]["pointers"]
        for f in forms:
            if f not in cases:
                die(f"recipe {recipe_id} ({', '.join(ids)}): form {f} is not a case")
        recipes[recipe_id] = OrderedDict([("id", recipe_id), ("what", text), ("writer", wr["writer"] if wr else "debugfs"),
                                          ("options", list(wr["options"]) if wr else []), ("pointers", dedupe(pointers)),
                                          ("forms", dedupe(forms)), ("_cases", ids)])
        for cid in ids:
            cases[cid]["moved_to"] = recipe_id


def mark_inv_decisions(decisions, invs, cases):
    for rid, (action, target, detail) in decisions.items():
        if rid not in invs:
            die(f"inv decision for unknown invariant {rid}")
        if action != "keep" and invs[rid]["status"] == "retired":
            if action in ("duplicate", "case") and invs[rid].get("retired_reason") == "duplicate" and invs[rid].get("moved_to") == target:
                continue                  # the old catalog retired it the same way already
            die(f"inv decision {action} for {rid}, which is retired in the old catalog already")
        if action in ("duplicate", "case") and not target:
            die(f"{action} of {rid} needs a target")
        if action == "duplicate" and (target not in invs or target == rid):
            die(f"duplicate of {rid}: target {target} is not another invariant")
        if action == "case" and target not in cases:
            die(f"case decision for {rid}: target {target} is not a case")
    for rid in sorted(decisions):
        action, target, detail = decisions[rid]
        rec = invs[rid]
        if action == "keep" or rec["status"] == "retired":
            continue
        rec["status"] = "retired"
        if action == "wrong":
            rec["retired_reason"] = "wrong"
            if detail:
                rec["notes"] = join_notes(rec["notes"], detail)
        else:                          # duplicate of another invariant, or a case
            rec["retired_reason"] = "duplicate"
            rec["moved_to"] = target


def finalize_moves(reg, decisions, inv_decisions, problems):
    """Stage 2: every retired record that moved points at the live record its chain ends in (conventions: moved_to is not itself
    retired). A decision's target must end in a live record of the expected kind; an old retired record whose target has since
    gone to a recipe or an invariant follows it, and says so in the report."""
    for table, label, dec in ((reg.cases, "case", decisions), (reg.invariants, "invariant", inv_decisions)):
        for rid in sorted(table):
            rec = table[rid]
            if rec["status"] != "retired" or not rec.get("moved_to"):
                continue
            kind, final = reg.resolve(rid)
            action = dec.get(rid, ("old",))[0]
            expect = {"merge": "case", "duplicate": "case" if label == "case" else None, "invariant": "invariant",
                      "case": "case"}.get(action)
            if label == "invariant" and action == "duplicate":
                expect = "invariant"
            if kind == "gone":
                die(f"{rid}: moved_to chain {reg.chain(rid)} ends in a retired record without a live target")
            if action != "old" and expect and kind != expect:
                if kind in ("case", "invariant") and action == "invariant":
                    problems.append(("moved-kind", rid, f"moved to invariant {rec['moved_to']}, which was itself retired to {kind} {final}"))
                else:
                    die(f"{rid}: {action} target {rec['moved_to']} does not lead to a live {expect} after the decisions (ends in {kind})")
            if action == "old" and kind != reg_kind_of(reg, rec["moved_to"]):
                problems.append(("old-retired-repointed", rid, f"old moved_to {rec['moved_to']} now ends in {kind} {final}"))
            rec["moved_to"] = final
            rec["retired_reason"] = {"case": "duplicate", "invariant": "moved-to-invariant" if label == "case" else "duplicate",
                                     "recipe": "out-of-scope"}[kind]


def reg_kind_of(reg, rid):
    if rid in reg.cases:
        return "case"
    if rid in reg.invariants:
        return "invariant"
    return "recipe"


def apply_merges(decisions, cases, old_retired):
    """Stage 3: the content of a merged or duplicate case goes to the live case it moved to."""
    for rid in sorted(decisions):
        action = decisions[rid][0]
        if action not in ("merge", "duplicate") or rid in old_retired:
            continue
        src = cases[rid]
        dst = cases[src["moved_to"]]
        if action == "merge":
            builds = list(dst["build"])
            for b in src["build"]:
                if b not in builds:
                    builds.append(b)
            dst["build"] = builds
            dst["pointers"] = dedupe(dst["pointers"] + src["pointers"])
            dst["notes"] = join_notes(dst["notes"], f"Also built by: {render_requires(src['requires'])} (merged from {rid}).")
        else:
            dst["pointers"] = dedupe(dst["pointers"] + src["pointers"])
            dst["interacts_with"] = dedupe(dst["interacts_with"] + [x for x in src["interacts_with"] if x != dst["id"]])
            dst["applies_to"] = dedupe(dst["applies_to"] + src["applies_to"])


def render_requires(requires):
    parts = []
    for e in requires:
        if "option" in e:
            parts.append(f"{e['option']} {e['value']}")
        elif "mount" in e:
            parts.append(f"mount option {e['mount']}")
        elif "case" in e:
            parts.append(f"case {e['case']}")
        else:
            parts.append(dumps(e))
    return " and ".join(parts) if parts else "(no option or mount requirement recorded)"


def resolve_cases(ids, reg, own=None):
    """Redirect a list of case links: live ID, or the case it moved to; recipe/invariant moves and wrong/out-of-scope drop out."""
    out, dropped = [], []
    for i in ids:
        kind, final = reg.resolve(i)
        if kind == "case" and final != own:
            out.append(final)
        else:
            dropped.append((i, kind, final))
    return dedupe(out), dropped


def redirect_case_links(cases, reg, problems):
    for rid in sorted(cases):
        rec = cases[rid]
        new, dropped = resolve_cases(rec["interacts_with"], reg, rid)
        rec["interacts_with"] = new
        for key in ("supersedes", "superseded_by"):
            v = rec.get(key)
            if v:
                kind, final = reg.resolve(v)
                if kind == "case" and final != rid:
                    rec[key] = final
                else:
                    if rec["status"] != "retired":
                        problems.append(("link-dropped", rid, f"{key} {v} dropped: it is {kind}" + (f" {final}" if final else "")))
                    rec[key] = None
        for key in ("requires", "excludes"):
            kept = []
            for e in rec[key]:
                if isinstance(e, dict) and set(e) == {"case"}:
                    kind, final = reg.resolve(e["case"])
                    if kind == "case" and final != rid:
                        e = OrderedDict([("case", final)])
                    else:
                        if rec["status"] != "retired":
                            problems.append(("link-dropped", rid, f"{key} case {e['case']} dropped: it is {kind}" + (f" {final}" if final else "")))
                        continue
                kept.append(e)
            rec[key] = dedupe(kept)
        files_build = rec["build"]
        for b in files_build:
            if b["by"] == "field-edit" and b["base"] != "fresh image":
                kind, final = reg.resolve(b["base"])
                b["base"] = final if kind == "case" else "fresh image"


def mirror_links(cases, problems):
    """interacts_with and supersedes/superseded_by must be mirrored (conventions section 3): add the missing side."""
    added_i = added_s = 0
    for rid in sorted(cases):
        rec = cases[rid]
        if rec["status"] == "retired":
            continue
        for other in list(rec["interacts_with"]):
            o = cases.get(other)
            if o is None or o["status"] == "retired" or other == rid:
                continue
            if rid not in o["interacts_with"]:
                o["interacts_with"] = o["interacts_with"] + [rid]
                added_i += 1
        for mine, back in (("supersedes", "superseded_by"), ("superseded_by", "supersedes")):
            other = rec.get(mine)
            if not other or other not in cases:
                continue
            o = cases[other]
            if o.get(back) == rid:
                continue
            if o.get(back) is None:
                o[back] = rid
                added_s += 1
            else:
                problems.append(("link-conflict", rid, f"{mine} {other}, but {other} has {back} {o.get(back)}"))
    return added_i, added_s


def finish_expected(cases):
    for rec in cases.values():
        live = rec["status"] != "retired"
        by_writer = any(b["by"] == "writer" for b in rec["build"])
        rec["expected"]["reader"] = "reads-as-valid" if live and by_writer else "unobserved"


# ----------------------------------------------------------------------------------------------------------------------------
# Invariants
# ----------------------------------------------------------------------------------------------------------------------------

def inv_area(rid):
    m = re.match(r"^" + PREFIX + r"-INV-([A-Z0-9]+(?:-[A-Z0-9]+)*)-\d{3,}$", rid)
    if not m:
        die(f"invariant ID {rid!r} is not {PREFIX}-INV-<AREA>-<NNN>")
    return m.group(1).lower()


def text_of(value):
    return value if isinstance(value, str) else dumps(value)


def searched_line(searched):
    parts = []
    for s in searched or []:
        if isinstance(s, dict):
            paths = ",".join(s.get("paths") or [])
            parts.append(f"{s.get('pattern')} in {s.get('tree')}@{s.get('at')} {paths}: {s.get('result')}")
        else:
            parts.append(text_of(s))
    return "; ".join(parts)


def convert_invariant(old, pointers, ctx):
    rid = old["id"]
    notes = [old.get("notes") or ""]
    srcs = list(old.get("source") or [])
    reader, checker = [], []
    for e in old.get("driver") or []:
        action = e.get("action")
        if action not in READER_MAP:
            die(f"{rid}: reader action {action!r} has no mapping (add it to READER_MAP)")
        if e.get("path") not in PATH_VALUES:
            die(f"{rid}: reader path {e.get('path')!r} is not one of {PATH_VALUES}")
        entry = OrderedDict([("path", e["path"]), ("action", READER_MAP[action])])
        if e.get("depends_on") is not None:
            entry["depends_on"] = text_of(e["depends_on"])
        reader.append(entry)
        srcs += e.get("source") or []
        label = f"Reader {e['path']} (attempt 2)"
        if e.get("since"):
            notes.append(f"{label}: since {e['since']}.")
        for key in ("note", "notes"):
            if e.get(key):
                notes.append(f"{label}: {text_of(e[key])}")
        if e.get("searched"):
            notes.append(f"{label}: searched {searched_line(e['searched'])}")
    for e in old.get("checker") or []:
        action = e.get("action")
        if action not in CHECKER_MAP:
            die(f"{rid}: checker action {action!r} has no mapping (add it to CHECKER_MAP)")
        entry = OrderedDict([("tool", e["tool"]), ("action", CHECKER_MAP[action])])
        if e.get("problem") is not None:
            entry["problem"] = text_of(e["problem"])
        checker.append(entry)
        srcs += e.get("source") or []
        label = f"Checker {e['tool']} {e.get('problem')} (attempt 2)"
        if e.get("fix"):
            notes.append(f"{label}: fix: {text_of(e['fix'])}")
        if e.get("depends_on"):
            notes.append(f"{label}: depends on {text_of(e['depends_on'])}")
        if e.get("since"):
            notes.append(f"{label}: since {e['since']}.")
        for key in ("note", "notes"):
            if e.get(key):
                notes.append(f"{label}: {text_of(e[key])}")
        if e.get("searched"):
            notes.append(f"{label}: searched {searched_line(e['searched'])}")
    brk = old.get("break") or {}
    srcs += brk.get("source") or []
    commands = [c for c in brk.get("commands") or [] if isinstance(c, str)]
    parsed = parse_set_commands("; ".join(commands)) or parse_set_commands(brk.get("how") or "")
    edits, recompute = make_edits(ctx.tables, parsed, ctx.problems, rid) if parsed else ([], False)
    if not edits:
        edits = [OrderedDict([("structure", UNSPECIFIED), ("field", UNSPECIFIED), ("offset", None), ("size", None), ("value", UNSPECIFIED)])]
        ctx.problems.append(("unparsed-break", rid, f"break by {brk.get('tool')}: no debugfs set_* field and value found; edit not structured"))
    how = [sentence(brk.get("how"))]
    if commands:
        how.append("Commands (attempt 2): " + "; ".join(commands) + ".")
    if brk.get("tool") and brk.get("tool") != "debugfs":
        how.append(f"Tool (attempt 2): {brk['tool']}.")
    new_break = OrderedDict([("base", None), ("edits", edits)])
    if recompute:
        new_break["checksum"] = "recompute (the commands include checksum calc)"
    new_break["how"] = " ".join(h for h in how if h) or "see rule"
    if old.get("since"):
        notes.append(f"Since (attempt 2): {old['since']}.")
    if old.get("searched"):
        notes.append(f"Searched (attempt 2): {searched_line(old['searched'])}")
    if old.get("incomplete"):
        inc = old["incomplete"]
        notes.append("Incomplete (attempt 2): " + ("; ".join(text_of(i) for i in inc) if isinstance(inc, list) else str(inc)))
    examples = []
    for ex in old.get("examples") or []:
        if isinstance(ex, dict):
            kind = ex.get("kind")
            if kind not in EXAMPLE_KIND_MAP:
                ctx.problems.append(("example-kind", rid, f"example kind {kind!r} kept as a prefix"))
            examples.append(f"{EXAMPLE_KIND_MAP.get(kind, kind)} {ex.get('ref')}")
        else:
            examples.append(str(ex))
    ptrs = pointers.convert_all(srcs)
    rec = OrderedDict()
    rec["id"] = rid
    rec["area"] = inv_area(rid)
    rec["rule"] = old["rule"]
    rec["status"] = "retired" if old.get("status") == "retired" else "hypothesis"
    rec["confidence"] = "sourced" if srcs else "hypothesis"
    rec["break"] = new_break
    rec["expected"] = OrderedDict([("reader", reader), ("checker", checker)])
    rec["applies_to_cases"] = list(old.get("applies_to_cases") or [])
    rec["examples"] = examples
    rec["pointers"] = ptrs
    if old.get("retired_reason") is not None:
        rec["retired_reason"] = old["retired_reason"]
    if old.get("moved_to") is not None:
        rec["moved_to"] = old["moved_to"]
    rec["notes"] = join_notes(*notes)
    return rec


def finish_invariants(invs, reg, problems):
    for rid in sorted(invs):
        rec = invs[rid]
        new, dropped = resolve_cases(rec["applies_to_cases"], reg)
        rec["applies_to_cases"] = new
        live = [c for c in new if reg.cases[c]["status"] != "retired"]
        rec["break"]["base"] = live[0] if live else "fresh image"
        for e in rec["break"]["edits"]:
            if e["structure"] != UNSPECIFIED and (e["offset"] is None or e["size"] is None):
                problems.append(("null-offset", rid, f"break edit {e['structure']}.{e['field']}: offset or size not known"))
        if not live:
            problems.append(("no-base", rid, "applies_to_cases empty after redirection: break.base set to 'fresh image'"))


# ----------------------------------------------------------------------------------------------------------------------------
# Ledger, sources, anchor map
# ----------------------------------------------------------------------------------------------------------------------------

def convert_ledger(old, pointers, problems):
    rid = old["id"]
    notes = [old.get("notes") or ""]
    if old.get("change"):
        notes.append(f"Change (attempt 2): {old['change']}")
    if old.get("at"):
        at = old["at"]
        notes.append("At (attempt 2): " + (", ".join(str(a) for a in at) if isinstance(at, list) else str(at)) + ".")
    for key in ("past_form_writable_by_latest", "past_form_readable_by_latest"):
        if old.get(key) is not None:
            notes.append(f"{key.replace('_', ' ')} (attempt 2): {old[key]}.")
    if old.get("searched"):
        notes.append(f"Searched (attempt 2): {searched_line(old['searched'])}")
    if old.get("incomplete"):
        inc = old["incomplete"]
        notes.append("Incomplete (attempt 2): " + ("; ".join(text_of(i) for i in inc) if isinstance(inc, list) else str(inc)))
    extra = sorted(set(old) - {"id", "change_key", "change", "at", "cases", "recorded_as", "driver_needed", "migration", "source",
                               "searched", "incomplete", "notes", "past_form_writable_by_latest", "past_form_readable_by_latest"})
    for key in extra:
        notes.append(f"{key} (attempt 2): {text_of(old[key])}")
    recorded = old.get("recorded_as")
    if recorded not in RECORDED_AS_MAP:
        die(f"{rid}: recorded_as {recorded!r} has no mapping (add it to RECORDED_AS_MAP)")
    if RECORDED_AS_MAP[recorded] != recorded:
        problems.append(("ledger-coerced", rid, f"recorded_as {recorded!r} -> {RECORDED_AS_MAP[recorded]!r}"))
    migration = old.get("migration")
    if not (migration in ("none", "on-mount", "on-first-write") or (isinstance(migration, str) and re.match(r"^explicit:\s*\S", migration))):
        die(f"{rid}: migration {migration!r} is not none, on-mount, on-first-write or 'explicit: <command>'")
    driver = old.get("driver_needed")
    if not isinstance(driver, str) or not driver:
        die(f"{rid}: driver_needed {driver!r} is not a non-empty string")
    if RECORDED_AS_MAP[recorded] == "none" and driver != "none":
        problems.append(("ledger-inconsistent", rid, f"recorded_as none with driver_needed {driver!r}"))
    if RECORDED_AS_MAP[recorded] == "older-driver" and driver in ("none", "latest"):
        problems.append(("ledger-inconsistent", rid, f"recorded_as older-driver with driver_needed {driver!r}"))
    rec = OrderedDict()
    rec["id"] = rid
    rec["change_key"] = old["change_key"]
    rec["cases"] = list(old.get("cases") or [])
    rec["recorded_as"] = RECORDED_AS_MAP[recorded]
    rec["driver_needed"] = driver
    rec["migration"] = migration
    rec["pointers"] = pointers.convert_all(old.get("source"))
    rec["notes"] = join_notes(*notes)
    return rec


def convert_sources(old_sources, trees):
    sources = []
    for s in old_sources:
        entry = OrderedDict()
        for key in ("name", "kind", "repo", "tag", "commit", "history_from", "paths"):
            if key in s:
                entry[key] = s[key]
        for key in s:
            if key not in entry and key != "writers":
                entry[key] = s[key]
        prose = s.get("writers")
        if s["name"] == "linux":
            entry["writers"] = [
                OrderedDict([("writer", "ext4 driver"), ("role", "reference-writer"), ("paths", ["fs/ext4/", "fs/jbd2/"])]),
                OrderedDict([("writer", "ext4 driver"), ("role", "reference-reader"), ("paths", ["fs/ext4/", "fs/jbd2/"])]),
                OrderedDict([("writer", "ext3 driver"), ("role", "reference-writer"), ("paths", ["fs/ext3/"]), ("until", "v4.3")])]
        elif s["name"] == "e2fsprogs":
            fuse = None
            for d in ("misc/", "fuse/"):
                if trees.has_file("e2fsprogs", d + "fuse2fs.c"):
                    fuse = d
                    break
            if fuse is None:
                die("fuse2fs.c is neither in misc/ nor in fuse/ at the pinned e2fsprogs tag")
            rows = (("mke2fs", "misc/"), ("tune2fs", "misc/"), ("e2fsck", "e2fsck/"), ("resize2fs", "resize/"), ("debugfs", "debugfs/"),
                    ("e2fsdroid", "contrib/android/"), ("fuse2fs", fuse), ("e4defrag", "misc/"), ("e2undo", "misc/"))
            entry["writers"] = [OrderedDict([("writer", w), ("role", "reference-writer"), ("paths", [p])]) for w, p in rows]
        elif prose:
            entry["writers"] = prose
        if prose and s["name"] in ("linux", "e2fsprogs"):
            entry["writer_notes"] = prose
        sources.append(entry)
    return OrderedDict([("authority", OrderedDict([("name", "linux"), ("class", "reference-implementation")])), ("sources", sources)])


def convert_anchor_map(path, reg, recipes):
    header, rows = read_tsv(path)
    if header != ["list", "item", "cases", "not_relevant_reason"] and header != ["list", "key", "cases", "not_relevant_reason"]:
        die(f"{path}: unexpected header {header}")
    out = ["\t".join(header)]
    changed = emptied = 0
    for n, cells in enumerate(rows, 2):
        if len(cells) != 4:
            die(f"{path}:{n}: {len(cells)} columns, expected 4")
        lst, item, cell, reason = cells
        if cell.strip() == "not-relevant" or not cell.strip():
            out.append("\t".join(cells))
            continue
        ids = [i for i in re.split(r"[,;\s]+", cell) if i]
        new, notes = [], []
        for i in ids:
            kind, final = reg.resolve(i)
            if kind in ("case", "invariant"):
                new.append(final)
            elif kind == "recipe":
                rec = recipes[final]
                forms = [f for f in rec["forms"] if reg.resolve(f)[0] == "case"]
                new += [reg.resolve(f)[1] for f in forms]
                notes.append(f"moved to writer recipe {final}")
            else:
                notes.append(f"{i} retired without a live target")
        # retired cases moved to an invariant
        new = dedupe(new)
        if new != ids:
            changed += 1
        if not new:
            emptied += 1
            why = "; ".join(dedupe(notes)) or "all cases retired"
            reason_out = (reason + "; " if reason else "") + why
            out.append("\t".join([lst, item, "not-relevant", reason_out]))
        else:
            out.append("\t".join([lst, item, ",".join(new), reason]))
    return out, changed, emptied


# ----------------------------------------------------------------------------------------------------------------------------
# Patches
# ----------------------------------------------------------------------------------------------------------------------------

def apply_patches(files, cases, invs, ledger, recipes, counts):
    for path in files:
        for n, patch in enumerate(read_jsonl(path), 1):
            where = f"{path}:{n}"
            rid = patch.get("id")
            if not isinstance(rid, str):
                die(f"{where}: no id")
            if set(patch) - {"id", "set", "append_notes"}:
                die(f"{where}: unknown key(s) {sorted(set(patch) - {'id', 'set', 'append_notes'})}")
            if rid in cases:
                rec, order, kind = cases[rid], CASE_ORDER, "case"
            elif rid in invs:
                rec, order, kind = invs[rid], INV_ORDER, "invariant"
            elif rid in ledger:
                rec, order, kind = ledger[rid], LEDGER_ORDER, "ledger"
            elif rid in recipes:
                rec, order, kind = recipes[rid], RECIPE_ORDER, "recipe"
            else:
                die(f"{where}: patch for unknown ID {rid}")
            for path_text, value in (patch.get("set") or {}).items():
                keys = path_text.split(".")
                if keys[0] not in order:
                    die(f"{where}: {rid}: {keys[0]!r} is not a field of a {kind} record")
                node = rec
                for depth, key in enumerate(keys[:-1]):
                    node = patch_step(node, key, where, rid, path_text, depth)
                last = keys[-1]
                if isinstance(node, list):
                    if not (last.isdigit() and int(last) < len(node)):
                        die(f"{where}: {rid}: {path_text}: index {last} outside the list")
                    node[int(last)] = value
                elif isinstance(node, dict):
                    node[last] = value
                else:
                    die(f"{where}: {rid}: {path_text}: parent is not an object or list")
                counts["set"] += 1
            if patch.get("append_notes"):
                text = patch["append_notes"]
                if not isinstance(text, str):
                    die(f"{where}: append_notes must be a string")
                rec["notes"] = join_notes(rec.get("notes", ""), text)
                counts["append_notes"] += 1


def patch_step(node, key, where, rid, path_text, depth):
    if isinstance(node, dict):
        if key not in node or node[key] is None:
            die(f"{where}: {rid}: {path_text}: path into a missing parent ({key!r})")
        return node[key]
    if isinstance(node, list):
        if not (key.isdigit() and int(key) < len(node)):
            die(f"{where}: {rid}: {path_text}: no element {key!r}")
        return node[int(key)]
    die(f"{where}: {rid}: {path_text}: path into a missing parent ({key!r})")


# ----------------------------------------------------------------------------------------------------------------------------
# Report
# ----------------------------------------------------------------------------------------------------------------------------

def tally(records, key):
    return Counter(r.get(key) for r in records)


def build_report(ctx):
    L = []
    add = L.append
    old_cases, cases, old_invs, invs = ctx["old_cases"], ctx["cases"], ctx["old_invs"], ctx["invs"]
    add("migration-report.txt (migrate_catalog.py)")
    add("")
    add("== Counts, before and after")
    live_old = sum(1 for c in old_cases if c["status"] != "retired")
    live_new = sum(1 for c in cases.values() if c["status"] != "retired")
    add(f"cases: before {len(old_cases)} ({live_old} live, {len(old_cases) - live_old} retired); after {len(cases)} "
        f"({live_new} live, {len(cases) - live_new} retired)")
    add("  status after: " + ", ".join(f"{k}={v}" for k, v in sorted(Counter(c["status"] for c in cases.values()).items())))
    add("  retired by reason after: " + ", ".join(f"{k}={v}" for k, v in sorted(Counter(c.get("retired_reason") for c in cases.values()
                                                                                       if c["status"] == "retired").items())))
    add("  confidence after: " + ", ".join(f"{k}={v}" for k, v in sorted(Counter(c["confidence"] for c in cases.values()).items())))
    add("  expected.reader after: " + ", ".join(f"{k}={v}" for k, v in sorted(Counter(c["expected"]["reader"] for c in cases.values()).items())))
    add("  build recipes after: by writer " + str(sum(1 for c in cases.values() for b in c["build"] if b["by"] == "writer"))
        + ", by field-edit " + str(sum(1 for c in cases.values() for b in c["build"] if b["by"] == "field-edit")))
    ilive_old = sum(1 for c in old_invs if c.get("status") != "retired")
    ilive_new = sum(1 for c in invs.values() if c["status"] != "retired")
    add(f"invariants: before {len(old_invs)} ({ilive_old} live); after {len(invs)} ({ilive_new} live, {len(invs) - ilive_new} retired)")
    add(f"ledger rows: before {ctx['n_old_ledger']}; after {len(ctx['ledger'])}")
    add(f"writer recipes: {len(ctx['recipes'])}")
    add(f"anchor-map rows: {ctx['anchor_rows']} (cells changed {ctx['anchor_changed']}, rows left without a case {ctx['anchor_emptied']})")
    add(f"links mirrored: interacts_with {ctx['mirrored'][0]}, supersedes/superseded_by {ctx['mirrored'][1]}")
    add(f"patches applied: {ctx['patch_counts']['set']} field sets, {ctx['patch_counts']['append_notes']} notes appended")
    add("")
    add("== Case decisions applied")
    dec = Counter(a for a, _t, _d in ctx["decisions"].values())
    for action in CASE_ACTIONS:
        add(f"  {action}: {dec.get(action, 0)}")
    add(f"  (cases without a row: {len(old_cases) - len(ctx['decisions'])}, kept)")
    add("== Invariant decisions applied")
    idec = Counter(a for a, _t, _d in ctx["inv_decisions"].values())
    for action in INV_ACTIONS:
        add(f"  {action}: {idec.get(action, 0)}")
    add("")
    add("== Per area (cases): old live -> new live (retired by decisions)")
    old_by_area = Counter(area_of(c["feature"]) for c in old_cases if c["status"] != "retired")
    new_by_area = Counter(c["area"] for c in cases.values() if c["status"] != "retired")
    for area in sorted(set(old_by_area) | set(new_by_area)):
        add(f"  {area}: {old_by_area[area]} -> {new_by_area[area]}")
    add("== Per area (invariants): live")
    add("  " + ", ".join(f"{k}={v}" for k, v in sorted(Counter(i["area"] for i in invs.values() if i["status"] != "retired").items())))
    add("")
    add("== Writer recipes")
    for rid in sorted(ctx["recipes"]):
        r = ctx["recipes"][rid]
        add(f"  {rid}: {len(r['_cases'])} case(s), writer {r['writer']}, forms {len(r['forms'])}: {shorten(r['what'], 90)}")
    add("")
    add("== Records not converted cleanly (category, ID, what)")
    cats = defaultdict(list)
    for cat, rid, msg in ctx["problems"]:
        cats[cat].append((rid, msg))
    for cat in sorted(cats):
        items = sorted(set(cats[cat]))
        ids = sorted({i for i, _m in items})
        add(f"-- {cat}: {len(items)} item(s) on {len(ids)} record(s)")
        for rid, msg in items:
            add(f"   {rid}: {msg}")
    if not cats:
        add("(none)")
    add("")
    add("== Not carried over")
    add("  cases: proof, producible_by, searched, quote of each source entry, basis")
    add("  ledger: nothing is dropped; change, at, past_form_*, searched and incomplete went into notes")
    return L


# ----------------------------------------------------------------------------------------------------------------------------
# Main
# ----------------------------------------------------------------------------------------------------------------------------

def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--old", required=True)
    ap.add_argument("--decisions", nargs="*", default=[])
    ap.add_argument("--inv-decisions", nargs="*", default=[])
    ap.add_argument("--patches", nargs="*", default=[])
    ap.add_argument("--out", required=True)
    ap.add_argument("--src-root", default=os.environ.get("CORPUS_SRC") or os.path.join(os.path.expanduser("~"), ".cache", "corpus-src"))
    ap.add_argument("--repo-root", default=".")
    ap.add_argument("--anchors")
    a = ap.parse_args(argv)
    old = Path(a.old)
    problems = []

    check_vocabulary(a.repo_root)
    old_cases = read_jsonl(old / "cases.jsonl")
    old_invs = read_jsonl(old / "invariants.jsonl")
    old_ledger = read_jsonl(old / "ledger.jsonl")
    try:
        old_sources = json.loads(read_text(old / "sources.json"))
    except json.JSONDecodeError as error:
        die(f"{old / 'sources.json'}: not JSON ({error})")
    if not isinstance(old_sources, list):
        die("the old sources.json must be a list of sources")
    for name, recs in (("cases", old_cases), ("invariants", old_invs), ("ledger", old_ledger)):
        ids = [r.get("id") for r in recs]
        if len(set(ids)) != len(ids):
            die(f"{name}: duplicate IDs in the old file")

    trees = Trees(a.src_root, old_sources)
    pointers = Pointers(trees, collect_refs([old_cases, old_invs, old_ledger]))
    anchors = a.anchors or str(Path(a.repo_root) / ".corpus-work" / "ext4" / "lists" / "on-disk")
    tables = FieldTables(trees.dirs["e2fsprogs"], anchors)
    ctx = BuildContext(tables, problems)

    cases = OrderedDict((c["id"], convert_case(c, pointers, ctx)) for c in sorted(old_cases, key=lambda r: r["id"]))
    invs = OrderedDict((c["id"], convert_invariant(c, pointers, ctx)) for c in sorted(old_invs, key=lambda r: r["id"]))
    ledger = OrderedDict((c["id"], convert_ledger(c, pointers, problems)) for c in sorted(old_ledger, key=lambda r: r["id"]))
    recipes = OrderedDict()

    decisions = read_decisions(a.decisions, CASE_ACTIONS, "case")
    inv_decisions = read_decisions(a.inv_decisions, INV_ACTIONS, "invariant")
    reg = Registry(cases, invs, recipes)
    old_retired = {rid for rid, rec in cases.items() if rec["status"] == "retired"}
    mark_case_decisions(decisions, cases, recipes, problems)
    mark_inv_decisions(inv_decisions, invs, cases)
    finalize_moves(reg, decisions, inv_decisions, problems)
    apply_merges(decisions, cases, old_retired)
    redirect_case_links(cases, reg, problems)
    for rid, rec in ledger.items():
        new, dropped = resolve_cases(rec["cases"], reg)
        rec["cases"] = new
        if not new:
            problems.append(("ledger-empty", rid, "no live case is left in cases after the redirection"))
    for rec in recipes.values():
        forms, dropped = resolve_cases(rec["forms"], reg)
        rec["forms"] = forms
    finish_invariants(invs, reg, problems)
    mirrored = mirror_links(cases, problems)
    finish_expected(cases)
    patch_counts = Counter()
    apply_patches(a.patches, cases, invs, ledger, recipes, patch_counts)

    # anchor map (after redirection, before output)
    anchor_lines, anchor_changed, anchor_emptied = convert_anchor_map(old / "anchor-map.tsv", reg, recipes)
    sources = convert_sources(old_sources, trees)

    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    recipe_lines = []
    for rid in sorted(recipes):
        r = recipes[rid]
        recipe_lines.append(dumps(ordered(OrderedDict((k, v) for k, v in r.items() if k != "_cases"), RECIPE_ORDER)))
    write_lines(out / "cases.jsonl", [dumps(ordered(cases[i], CASE_ORDER)) for i in sorted(cases)])
    write_lines(out / "invariants.jsonl", [dumps(ordered(invs[i], INV_ORDER)) for i in sorted(invs)])
    write_lines(out / "ledger.jsonl", [dumps(ordered(ledger[i], LEDGER_ORDER)) for i in sorted(ledger)])
    write_lines(out / "writer-recipes.jsonl", recipe_lines)
    with open(out / "sources.json", "w", encoding="utf-8", newline="\n") as handle:
        json.dump(sources, handle, ensure_ascii=False, indent=1)
        handle.write("\n")
    write_lines(out / "anchor-map.tsv", anchor_lines)
    report = build_report({"old_cases": old_cases, "cases": cases, "old_invs": old_invs, "invs": invs, "ledger": ledger,
                           "n_old_ledger": len(old_ledger), "recipes": recipes, "anchor_rows": len(anchor_lines) - 1,
                           "anchor_changed": anchor_changed, "anchor_emptied": anchor_emptied, "mirrored": mirrored,
                           "patch_counts": patch_counts, "decisions": decisions, "inv_decisions": inv_decisions,
                           "problems": problems})
    write_lines(out / "migration-report.txt", report)
    cats = Counter(c for c, _i, _m in problems)
    print(f"migrate_catalog: {len(cases)} cases, {len(invs)} invariants, {len(ledger)} ledger rows, {len(recipes)} recipes; "
          f"{len(problems)} item(s) not converted cleanly" + (": " + ", ".join(f"{k}={v}" for k, v in sorted(cats.items())) if cats else ""),
          file=sys.stderr)
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Fail as error:
        print(f"migrate_catalog: {error}", file=sys.stderr)
        sys.exit(1)
