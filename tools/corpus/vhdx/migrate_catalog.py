#!/usr/bin/env python3
"""Migrate the attempt-1 VHDX catalog (old record shape) to the current record shapes (conventions section 3, corpus-invariants
"The record", corpus-version-survey ledger schema), applying a decision file.

Usage (from the repository root, Python 3.8 or later, needs git on the PATH and PYTHONUTF8=1 on Windows):
    PYTHONUTF8=1 python tools/corpus/vhdx/migrate_catalog.py --decisions <decisions.tsv> [--decisions <more.tsv> ...] [--rev 06bb0a0]
        [--writers catalog/vhdx/writers.tsv] [--out-dir catalog/vhdx] [--report <file>] [--needs <file>] [--repo-root .]

Inputs   catalog/vhdx/{cases,invariants,ledger}.jsonl and sources.json, each read from commit --rev with one `git show`;
         --decisions: TSV with header `id<TAB>action<TAB>target<TAB>note` (actions below); --writers: writers.tsv (optional: when
         it does not exist the reference writer is "Windows virtual disk stack").
Outputs  in --out-dir: cases.jsonl, invariants.jsonl, ledger.jsonl, writer-recipes.jsonl, sources.json, dups-decided.tsv (every
         .jsonl sorted by ID, UTF-8, LF). --report: counts before/after per status, feature and action, and the value mappings.
         --needs: TSV `id<TAB>what`, one row per live record the migration could not complete (build edits, missing text, a `fix`
         decision's note, links to a retired record, ...).
Decision actions (one exclusive action per ID; `area` may be added to any):
    to-recipe <form case IDs, may be empty>   writer recipe VHDX-R-NNN (numbered in ID order of the source records); the source is
                                              retired out-of-scope with moved_to the recipe
    duplicate <kept ID>                       retired duplicate, moved_to kept; pointers appended to the kept record; links to it
                                              rewritten to the kept ID; dups-decided.tsv row `<id> <kept> merged into <kept>`
    keep-apart <other ID>                     dups-decided.tsv row `keep-apart` (not exclusive: an ID may be kept apart from several others
                                              and also carry another action)
    restore-reader-only                       status reader-only, retired fields removed, build field-edit (into --needs)
    restore-as-invariant                      case retired moved-to-invariant, moved_to a new invariant VHDX-INV-<AREA>-<next> whose
                                              rule is the note (into --needs)
    retire <wrong|out-of-scope>               retired with that reason
    repoint <ID>                              for a record retired in attempt 1: moved_to becomes what <ID> turns into (the recipe VHDX-R-NNN
                                              when <ID> is a to-recipe source, else <ID> itself, which may be an invariant); a retired
                                              duplicate that now points at a recipe becomes out-of-scope; the prose moved_to is dropped
    fix                                       the note goes into --needs
    area <area>[,feature=<F>]                 sets area (and feature)
Exit status: 0 when every record converted; 1 on a record it cannot convert, a decision whose ID or target does not exist, or a
decision that contradicts another; 2 on unreadable input. Afterwards it runs tools/corpus/common/lint-catalog.py --fix-symmetric on
the new cases.jsonl (its output is appended to the report; the lint's own problems are reported, not an error of this script).
Limits: field-edit and break `edits` are left empty (the old records give no exact offsets) and listed in --needs; the lint reports
those as `field-edit` problems until a later unit fills them.
"""
import argparse
import collections
import json
import os
import re
import subprocess
import sys
from pathlib import Path

DEFAULT_WRITER = "Windows virtual disk stack"
RETIRED_REASONS = ("wrong", "duplicate", "out-of-scope", "moved-to-invariant")
READER = ("reads-as-valid", "refuse-mount", "mount-ro-only", "error-on-access", "remount-ro", "warn-continue",
          "uses-redundant-copy", "refuses-attach", "attaches-read-only", "read-range-fails", "not-detected", "unobserved")
CHECKER = ("no-change", "fix-no-loss", "fix-discards-data", "report-only", "abort", "not-detected", "unobserved")
# old driver/reader words -> the vocabulary of conventions section 3 (unknown words become unobserved)
READER_ALIASES = {"reads": "reads-as-valid", "read": "reads-as-valid", "ok": "reads-as-valid", "accept": "reads-as-valid",
                  "accepted": "reads-as-valid", "refuse": "refuse-mount", "refused": "refuse-mount", "rejects": "refuse-mount",
                  "rejected": "refuse-mount", "read-only": "mount-ro-only", "ro": "mount-ro-only", "error": "error-on-access"}
CHECKER_ALIASES = {"none": "no-change", "fix": "fix-no-loss", "repair": "fix-no-loss", "report": "report-only"}
SOURCED_WORDS = {"specified", "sourced", "stated", "documented", "cited", "spec", "specification", "observed"}
HYPOTHESIS_WORDS = {"inferred", "hypothesis", "assumed", "analogy", "guessed", "remembered", "derived", "unsure", "unknown"}
DEFAULT_AREA = {"IDENT": "header", "HEADER": "header", "LAYOUT": "header", "REGION": "region", "LOG": "log", "BAT": "bat",
                "BLOCK": "bat", "SBM": "sbm", "META": "metadata", "PARAM": "metadata", "SIZE": "metadata",
                "USERMETA": "metadata", "DIFF": "chain", "PLOC": "chain"}
INV_AREA = {"LAYOUT": "header", "LOG": "log", "BAT": "bat", "META": "metadata", "DIFF": "chain"}
AREA_TO_INV = {"header": "LAYOUT", "region": "LAYOUT", "log": "LOG", "bat": "bat".upper(), "sbm": "BAT", "metadata": "META",
               "chain": "DIFF"}
PATH_ALIASES = {"open": "mount", "mount": "mount", "attach": "mount", "read": "read", "write": "write"}
SPEC_SOURCES = {"ms-vhdx", "ms-dtyp", "rfc3720"}
SECTION_AT_START = re.compile(r"^(\d+(?:\.\d+)*)\.?\s")
REF = re.compile(r"^(\S+?):(\d+)(?:-(\d+))?(?:\s+(.*))?$", re.S)
CASE_ID = re.compile(r"^[A-Z][A-Z0-9]*-[A-Z0-9]+(?:-[A-Z0-9]+)*-\d{3,}$")
INV_ID = re.compile(r"^([A-Z][A-Z0-9]*)-INV-([A-Z0-9]+(?:-[A-Z0-9]+)*)-(\d{3,})$")
NEAR = 3                      # lines of one file within this distance are one place
GENERIC_WRITERS = ("Hyper-V PowerShell",)


class Failure(Exception):
    pass


def git_show(repo_root, rev, path):
    r = subprocess.run(["git", "-C", str(repo_root), "show", f"{rev}:{path}"], capture_output=True)
    if r.returncode != 0:
        raise Failure(f"git show {rev}:{path} failed: {r.stderr.decode('utf-8', 'replace').strip()}")
    return r.stdout.decode("utf-8")


def parse_jsonl(text, name):
    out = []
    for n, line in enumerate(text.split("\n"), 1):
        if line.strip():
            try:
                out.append(json.loads(line))
            except json.JSONDecodeError as e:
                raise Failure(f"{name}:{n}: not JSON ({e})")
    return out


def one_line(text):
    return re.sub(r"\s+", " ", str(text or "")).strip()


def sentence(text):
    t = one_line(text)
    return t


def first_word(pointer):
    return pointer.split(None, 1)[0]


# ------------------------------------------------------------------------------------------------------- sources, pointers
class SourceIndex:
    """Maps a file path of an old `ref` to the source that holds it, and knows each source's pinned version."""

    def __init__(self, sources_json):
        self.sources = [s for s in sources_json["sources"] if s.get("kind") != "observed"]
        self.by_name = {s["name"]: s for s in self.sources}
        self.cache = {}

    def pinned(self, s):
        revs = s.get("revisions") or []
        return str(s.get("tag") or s.get("version") or (revs[-1].get("version") if revs else ""))

    def entries(self, s):
        paths = list(s.get("paths") or [])
        for r in s.get("revisions") or []:
            paths += r.get("paths") or []
        for p in s.get("pages") or []:
            if isinstance(p, dict):
                paths += [p.get(k) for k in ("file", "path", "out") if p.get(k)]
        return paths

    def find(self, path):
        if path in self.cache:
            return self.cache[path]
        hits = []
        for s in self.sources:
            for e in self.entries(s):
                if e == path or (e.endswith("/") and path.startswith(e)):
                    hits.append(s)
                    break
        if len(hits) != 1:
            raise Failure(f"source file {path!r} belongs to {len(hits)} sources ({', '.join(h['name'] for h in hits)})")
        self.cache[path] = hits[0]
        return hits[0]


def short_symbol(text, limit=60):
    t = one_line(text)
    if len(t) <= limit:
        return t
    cut = t[:limit].rsplit(" ", 1)[0]
    return cut or t[:limit]


def convert_pointers(refs, index):
    """Old `source` entries ({ref, at, quote}) -> pointers. A spec reference with a section number, read at the source's pinned
    version, becomes `<source> <section>`; any other becomes `<source>:<path>:<line>[-<line>][@<at>] <symbol>` (`@<at>` when the
    revision is not the pinned one, e.g. `ms-vhdx:ms-vhdx.txt:381@1.0`). De-duplicated in first-seen order: the same section, the
    same file line, and lines within NEAR lines of one file at one revision (padding) count as one place. Quotes are dropped."""
    out, seen, kept_lines = [], set(), {}
    for entry in refs or []:
        ref, at = entry.get("ref", ""), str(entry.get("at") or "")
        m = REF.match(ref.strip())
        if not m:
            raise Failure(f"cannot parse source ref {ref!r}")
        path, first, last, desc = m.group(1), int(m.group(2)), m.group(3), m.group(4) or ""
        source = index.find(path)
        pinned = index.pinned(source)
        sec = SECTION_AT_START.match(desc.strip() + " ") if source["name"] in SPEC_SOURCES and (not at or at == pinned) else None
        if sec and re.search(r"\.0$", sec.group(1)):
            sec = None                                   # a revision number ("1.0 Table 13"), not a section
        if sec:
            pointer = f"{source['name']} {sec.group(1)}"
            if pointer in seen:
                continue
            seen.add(pointer)
            out.append(pointer)
            continue
        key = (source["name"], path, at)
        if any(abs(first - n) <= NEAR for n in kept_lines.get(key, [])):
            continue
        kept_lines.setdefault(key, []).append(first)
        where = f"{source['name']}:{path}:{first}" + (f"-{last}" if last else "")
        if at and at != pinned:
            where += f"@{at}"
        symbol = short_symbol(desc)
        out.append(where + (f" {symbol}" if symbol else ""))
    return out


def merge_pointers(base, extra):
    seen = {first_word(p) if ":" in first_word(p) else p for p in base}
    out = list(base)
    for p in extra:
        k = first_word(p) if ":" in first_word(p) else p
        if k not in seen:
            seen.add(k)
            out.append(p)
    return out


# --------------------------------------------------------------------------------------------------------------- decisions
def read_decisions(path):
    lines = Path(path).read_text(encoding="utf-8-sig").split("\n")
    rows = [(n, l.rstrip("\r").split("\t")) for n, l in enumerate(lines, 1) if l.strip()]
    if not rows or [c.strip() for c in rows[0][1][:4]] != ["id", "action", "target", "note"]:
        raise Failure(f"{path}: header must be id<TAB>action<TAB>target<TAB>note")
    out = []
    for n, cells in rows[1:]:
        cells = (cells + ["", "", "", ""])[:4]
        out.append((n,) + tuple(c.strip() for c in cells))
    return out


ACTIONS = ("to-recipe", "duplicate", "keep-apart", "restore-reader-only", "restore-as-invariant", "retire", "fix", "area", "repoint")


# ------------------------------------------------------------------------------------------------------ build conversion
def writer_options(written_by, stack):
    """Options strings from old written_by entries: a cmdlet, diskpart, WMI method or API becomes `New-VHD -Fixed`, not a writer."""
    options, older = [], None
    for w in written_by or []:
        name, opt = one_line(w.get("writer")), one_line(w.get("option"))
        if w.get("to"):
            older = older or w["to"]
        if name == stack:
            text = opt
        else:
            for g in GENERIC_WRITERS:
                if name == g:
                    name = ""
                elif name.startswith(g + " "):
                    name = name[len(g) + 1:]
            text = opt if (not name or opt.startswith(name)) else (f"{name} {opt}".strip() if opt else name)
            if name and opt and name.split()[0] in opt.split()[:1]:
                text = opt
        if text and text not in options:
            options.append(text)
    return options, older


def checksum_word(text):
    t = one_line(text).lower()
    if not t:
        return None
    if re.search(r"\b(not recomputed|left stale|stale|unchanged checksum|leave-stale)\b", t):
        return "leave-stale"
    if re.search(r"\brecomputed\b|\brecompute\b", t) and not re.search(r"\bno checksum\b", t):
        return "recompute"
    return None


# ------------------------------------------------------------------------------------------------------------------ main
class Migration:
    def __init__(self, a):
        self.a = a
        self.root = Path(a.repo_root)
        self.needs = collections.defaultdict(list)
        self.report = []
        self.basis_map = collections.Counter()
        self.retired_issues = set()
        self.action_counts = collections.Counter()

    def need(self, rid, what):
        what = one_line(what)
        if what not in self.needs[rid]:
            self.needs[rid].append(what)

    def load(self):
        a = self.a
        base = "catalog/vhdx/"
        self.old_cases = parse_jsonl(git_show(self.root, a.rev, base + "cases.jsonl"), "cases.jsonl")
        self.old_inv = parse_jsonl(git_show(self.root, a.rev, base + "invariants.jsonl"), "invariants.jsonl")
        self.old_led = parse_jsonl(git_show(self.root, a.rev, base + "ledger.jsonl"), "ledger.jsonl")
        self.old_sources = json.loads(git_show(self.root, a.rev, base + "sources.json"))
        self.stack = DEFAULT_WRITER
        self.writer_rows = []
        wp = Path(a.writers)
        if wp.is_file():
            lines = [l.rstrip("\r").split("\t") for l in wp.read_text(encoding="utf-8-sig").split("\n") if l.strip()]
            header = lines[0]
            if header[:3] != ["writer", "option", "role"]:
                raise Failure(f"{wp}: header must start writer option role")
            self.writer_rows = [dict(zip(header, (r + [""] * len(header))[:len(header)])) for r in lines[1:]]
            names = [r["writer"] for r in self.writer_rows if r["role"] == "reference-writer"]
            if not names:
                raise Failure(f"{wp}: no reference-writer row")
            if DEFAULT_WRITER not in names:
                self.stack = names[0]
        self.new_sources = self.convert_sources()
        self.index = SourceIndex(self.new_sources)
        ids = [r["id"] for r in self.old_cases + self.old_inv]
        if len(ids) != len(set(ids)):
            raise Failure("duplicate record IDs in the old catalog")

    # -------------------------------------------------------------------------------------------------- decisions
    def apply_decisions(self):
        cases = {r["id"]: r for r in self.old_cases}
        invs = {r["id"]: r for r in self.old_inv}
        self.dec = collections.defaultdict(dict)       # id -> action -> (target, note)
        self.areas, self.features = {}, {}
        problems = []
        self.keep_apart = []                           # (id, other) rows; keep-apart never conflicts with anything
        rows = [row for path in self.a.decisions for row in read_decisions(path)]
        for n, rid, action, target, note in rows:
            if action not in ACTIONS:
                problems.append(f"decisions:{n}: unknown action {action!r}")
                continue
            if rid not in cases and rid not in invs:
                problems.append(f"decisions:{n}: ID {rid} does not exist in the old catalog")
                continue
            if action in ("duplicate", "keep-apart"):
                if target not in (cases if rid in cases else invs):
                    problems.append(f"decisions:{n}: {action} target {target!r} is not a {'case' if rid in cases else 'invariant'} of the old catalog")
                    continue
                if target == rid:
                    problems.append(f"decisions:{n}: {action} target is the record itself")
                    continue
            if action == "repoint":
                if target not in cases and target not in invs:
                    problems.append(f"decisions:{n}: repoint target {target!r} does not exist in the old catalog")
                    continue
                if target == rid:
                    problems.append(f"decisions:{n}: repoint target is the record itself")
                    continue
            if action == "to-recipe":
                for t in [x.strip() for x in target.split(",") if x.strip()]:
                    if t not in cases:
                        problems.append(f"decisions:{n}: to-recipe form {t!r} is not a case of the old catalog")
            if action == "restore-reader-only" and rid not in cases:
                problems.append(f"decisions:{n}: restore-reader-only needs a case")
            if action == "restore-as-invariant":
                if rid not in cases:
                    problems.append(f"decisions:{n}: restore-as-invariant needs a case")
                if not note:
                    problems.append(f"decisions:{n}: restore-as-invariant needs the rule as note")
            if action == "retire" and target not in ("wrong", "out-of-scope"):
                problems.append(f"decisions:{n}: retire target must be wrong or out-of-scope (use duplicate, restore-as-invariant, to-recipe for the others), got {target!r}")
            if action == "area":
                parts = [p.strip() for p in re.split(r"[,;]", target) if p.strip()]
                for p in parts:
                    if p.startswith("feature="):
                        self.features[rid] = p[len("feature="):]
                    else:
                        self.areas[rid] = p
                m = re.search(r"feature=(\S+)", note)
                if m and rid not in self.features:
                    self.features[rid] = m.group(1)
                if rid not in self.areas and rid not in self.features:
                    problems.append(f"decisions:{n}: area row without an area")
                continue
            if action == "keep-apart":
                if (rid, target) not in self.keep_apart:
                    self.keep_apart.append((rid, target))
                self.action_counts[action] += 1
                continue
            if action in self.dec[rid]:
                problems.append(f"decisions:{n}: {rid} has {action} twice")
            self.dec[rid][action] = (target, note)
            self.action_counts[action] += 1
        self.action_counts["area"] = len(set(self.areas) | set(self.features))
        for rid, acts in self.dec.items():
            excl = [x for x in acts if x not in ("fix", "keep-apart")]
            if len(excl) > 1:
                problems.append(f"{rid}: contradicting decisions {', '.join(sorted(excl))}")
        if problems:
            raise Failure("\n".join(problems))

    # -------------------------------------------------------------------------------------------------- conversions
    def confidence(self, basis, rid):
        b = one_line(basis).lower()
        if b in SOURCED_WORDS:
            c = "sourced"
        elif b in HYPOTHESIS_WORDS:
            c = "hypothesis"
        else:
            raise Failure(f"{rid}: basis {basis!r} has no mapping to confidence")
        self.basis_map[(b, c)] += 1
        return c

    def reader_action(self, old):
        v = one_line(old).lower()
        if v in READER:
            return v
        return READER_ALIASES.get(v, "unobserved")

    def convert_case(self, old):
        rid = old["id"]
        d = self.dec.get(rid, {})
        feature = self.features.get(rid, old["feature"])
        area = self.areas.get(rid) or DEFAULT_AREA.get(old["feature"].split("-", 1)[1] if "-" in old["feature"] else "")
        status = old["status"]
        if status not in ("hypothesis", "reader-only", "retired", "proven", "could-not-trigger", "not-relevant"):
            raise Failure(f"{rid}: unknown status {status!r}")
        notes = []
        pointers = convert_pointers(old.get("source"), self.index)
        confidence = self.confidence(old.get("basis"), rid)
        # build
        options, older = writer_options(old.get("written_by"), self.stack)
        trigger = one_line(old.get("trigger"))
        reader_only = status == "reader-only" or "restore-reader-only" in d
        if reader_only:
            base = next((r["case"] for r in old.get("requires", []) if "case" in r), "fresh image")
            build = {"by": "field-edit", "base": base, "edits": []}
            cw = checksum_word(trigger)
            if cw:
                build["checksum"] = cw
            build["how"] = trigger
        else:
            era = "latest" if not older else f"older:{self.stack} {one_line(older)}"
            build = {"by": "writer", "writer": self.stack, "options": options, "era": era, "how": trigger}
        since = one_line(old.get("since"))
        if since:
            if reader_only or since.lower().startswith("n/a"):
                notes.append(f"Era (attempt 1): {since}.")
            else:
                notes.append(f"Written since {since} (attempt 1).")
        if one_line(old.get("proof")):
            notes.append(f"Proof idea (attempt 1): {one_line(old['proof'])}")
        requires, excludes = [], []
        for key, dest in (("requires", requires), ("excludes", excludes)):
            for r in old.get(key) or []:
                if isinstance(r, dict) and set(r) == {"case"}:
                    dest.append({"case": r["case"]})
                elif (isinstance(r, dict) and set(r) == {"option", "value"} and isinstance(r["option"], str)
                      and re.match(r"^[^:\s]+:\S+", r["option"]) and isinstance(r["value"], str)):
                    dest.append({"option": r["option"], "value": r["value"]})
                elif isinstance(r, dict) and set(r) == {"mount"}:
                    dest.append(r)
                else:
                    notes.append(f"{key.capitalize()} (attempt 1, free text): {one_line(json.dumps(r, ensure_ascii=False))}")
        if old.get("notes"):
            notes.append(one_line(old["notes"]))
        new = {"id": rid, "area": area, "feature": feature, "scenario": one_line(old["name"]), "status": status,
               "confidence": confidence, "build": build, "requires": requires, "excludes": excludes,
               "expected": {"reader": self.reader_action(old.get("reader") or old.get("driver_behaviour")),
                            "checker": CHECKER_ALIASES.get(one_line(old.get("checker")).lower(), one_line(old.get("checker")).lower())
                            if one_line(old.get("checker")).lower() in CHECKER + tuple(CHECKER_ALIASES) else "unobserved",
                            "logical_effect": one_line(old.get("logical_effect"))}}
        for key in ("files", "device", "reader_parameters", "lookup"):
            if old.get(key):
                new[key] = old[key]
        new["variants"] = old.get("variants") or []
        new["applies_to"] = old.get("applies_to") or []
        new["interacts_with"] = list(old.get("interacts_with") or [])
        new["supersedes"] = old.get("supersedes")
        new["superseded_by"] = old.get("superseded_by")
        new["pointers"] = pointers
        if status == "retired":
            reason = old.get("retired_reason")
            if reason not in RETIRED_REASONS:
                raise Failure(f"{rid}: retired with reason {reason!r}")
            new["retired_reason"] = reason
            moved = old.get("moved_to")
            if moved and (CASE_ID.match(moved) or INV_ID.match(moved)):
                new["moved_to"] = moved
            elif moved:
                notes.append(f"Moved to (attempt 1, not a record ID): {one_line(moved)}")
            if reason in ("duplicate", "moved-to-invariant") and "moved_to" not in new and "repoint" not in self.dec.get(rid, {}):
                self.retired_issues.add(rid)
                self.need(rid, f"retired as {reason} without a record ID in moved_to (old text: {one_line(moved)[:120]}): "
                               "a decision (duplicate, restore-as-invariant, retire) is needed")
        if notes:
            new["notes"] = "\n".join(notes)
        # needs from the old record
        if old.get("incomplete") and status != "retired":
            for item in old["incomplete"]:
                self.need(rid, "incomplete (attempt 1): " + (item if isinstance(item, str) else json.dumps(item, ensure_ascii=False)))
        new["_options"] = options
        return new

    def convert_invariant(self, old):
        rid = old["id"]
        m = INV_ID.match(rid)
        if not m:
            raise Failure(f"{rid}: not an invariant ID")
        area = self.areas.get(rid) or INV_AREA.get(m.group(2))
        pointers = convert_pointers(old.get("source"), self.index)
        notes = []
        brk = old.get("break") or {}
        reader = []
        for e in old.get("driver") or []:
            path = PATH_ALIASES.get(one_line(e.get("path")).lower())
            if path is None:
                raise Failure(f"{rid}: driver path {e.get('path')!r} has no mapping")
            entry = {"path": path, "action": self.reader_action(e.get("action"))}
            if e.get("depends_on"):
                entry["depends_on"] = one_line(e["depends_on"])
            reader.append(entry)
            pointers = merge_pointers(pointers, convert_pointers(e.get("source"), self.index))
        checker = []
        for e in old.get("checker") or []:
            act = one_line(e.get("action")).lower()
            entry = {"tool": one_line(e.get("tool")), "action": act if act in CHECKER else CHECKER_ALIASES.get(act, "unobserved")}
            if e.get("problem"):
                entry["problem"] = one_line(e["problem"])
            checker.append(entry)
            pointers = merge_pointers(pointers, convert_pointers(e.get("source"), self.index))
        pointers = merge_pointers(pointers, convert_pointers(brk.get("source"), self.index))
        cs = brk.get("checksum")
        new_break = {"base": brk.get("case", "fresh image"), "edits": [], "checksum": checksum_word(cs) or one_line(cs),
                     "also_breaks": list(brk.get("also_breaks") or []), "how": one_line(brk.get("how"))}
        if not new_break["checksum"]:
            del new_break["checksum"]
        for key, label in (("precondition", "Break precondition"), ("preconditions", "Break preconditions"),
                           ("isolation", "Break isolation"), ("target", "Break target"), ("explanation", "Break explanation")):
            v = brk.get(key)
            if v:
                notes.append(f"{label} (attempt 1): {one_line(v if isinstance(v, str) else json.dumps(v, ensure_ascii=False))}")
        if old.get("notes"):
            notes.append(one_line(old["notes"]))
        new = {"id": rid, "area": area, "rule": one_line(old["rule"]), "status": old.get("status", "hypothesis"),
               "confidence": None, "break": new_break, "expected": {"reader": reader, "checker": checker},
               "applies_to_cases": list(old.get("applies_to_cases") or []), "examples": list(old.get("examples") or []),
               "pointers": pointers}
        new["confidence"] = self.confidence(old.get("basis", "specified" if pointers else "hypothesis"), rid) if "basis" in old else (
            "sourced" if pointers else "hypothesis")
        if "basis" not in old:
            self.basis_map[("(no basis field: from pointers)", new["confidence"])] += 1
        if new["status"] not in ("hypothesis", "retired"):
            new["status"] = "hypothesis"
        if notes:
            new["notes"] = "\n".join(notes)
        for item in old.get("incomplete") or []:
            self.need(rid, "incomplete (attempt 1): " + (item if isinstance(item, str) else json.dumps(item, ensure_ascii=False)))
        return new

    def convert_ledger(self, old):
        rid = old["id"]
        notes = [one_line(old.get("change"))]
        if one_line(old.get("decision")):
            notes.append(f"Decision (attempt 1): {one_line(old['decision'])}")
        if one_line(old.get("reason")):
            notes.append(f"Reason (attempt 1): {one_line(old['reason'])}")
        if old.get("at"):
            notes.append("Revisions: " + ", ".join(old["at"]) + ".")
        if old.get("notes"):
            notes.append(one_line(old["notes"]))
        ra = old.get("recorded_as")
        mapped = {"none": "none", "latest": "latest-driver", "latest-tools-option": "latest-tools-option",
                  "latest-driver": "latest-driver", "older-driver": "older-driver", "field-edit": "latest-driver"}.get(ra)
        if mapped is None:
            raise Failure(f"{rid}: recorded_as {ra!r} has no mapping")
        self.ledger_map[(ra, mapped)] += 1
        if ra == "field-edit":
            notes.append("Old recorded_as was field-edit (attempt 1); the new vocabulary has no such value.")
            self.need(rid, "ledger recorded_as was field-edit: no equivalent in the new vocabulary, mapped to latest-driver")
        drv = old.get("driver_needed")
        mig = old.get("migration") or "none"
        return {"id": rid, "change_key": one_line(old["change_key"]), "cases": list(old.get("cases") or []), "recorded_as": mapped,
                "driver_needed": drv if isinstance(drv, str) and drv else "none", "migration": mig,
                "pointers": convert_pointers(old.get("source"), self.index), "notes": "\n".join(n for n in notes if n)}

    # ------------------------------------------------------------------------------------------------- the run
    def run(self):
        self.load()
        self.apply_decisions()
        self.ledger_map = collections.Counter()
        cases = {}
        for old in self.old_cases:
            cases[old["id"]] = self.convert_case(old)
        invs = {}
        for old in self.old_inv:
            invs[old["id"]] = self.convert_invariant(old)
        ledger = [self.convert_ledger(o) for o in self.old_led]
        before = collections.Counter(r["status"] for r in self.old_cases)
        before_f = collections.Counter(r["feature"] for r in self.old_cases)
        before_inv = collections.Counter(r.get("status", "hypothesis") for r in self.old_inv)

        # decisions that rewrite records
        recipes = []
        redirect = {}
        dups_rows = []
        all_recs = {**cases, **invs}
        for rid, other in self.keep_apart:
            dups_rows.append((rid, other, "keep-apart"))
        for rid in sorted(self.dec):
            acts = self.dec[rid]
            rec = all_recs[rid]
            if "to-recipe" in acts:
                recipes.append(rid)
            if "retire" in acts:
                rec["status"], rec["retired_reason"] = "retired", acts["retire"][0]
            if "fix" in acts:
                self.need(rid, "fix: " + (acts["fix"][1] or acts["fix"][0]))
            if "restore-reader-only" in acts:
                rec["status"] = "reader-only"
                rec.pop("retired_reason", None)
                rec.pop("moved_to", None)
                self.need(rid, "restore-reader-only: field-edit build has no edits (structure, field, offset, size, value) and "
                               "no checksum handling" + (f"; note: {acts['restore-reader-only'][1]}" if acts["restore-reader-only"][1] else ""))
        # numbering of recipes in ID order of the source records
        recipe_recs = []
        recipe_of = {}
        for n, rid in enumerate(sorted(recipes), 1):
            acts = self.dec[rid]["to-recipe"]
            src = all_recs[rid]
            rec_id = f"VHDX-R-{n:03d}"
            forms = sorted({x.strip() for x in acts[0].split(",") if x.strip()})
            recipe = {"id": rec_id, "what": src.get("scenario") or src.get("rule"), "writer": self.stack,
                      "options": list(src.get("_options") or []), "pointers": list(src.get("pointers") or []), "forms": forms,
                      "notes": acts[1]}
            recipe_recs.append(recipe)
            src["status"], src["retired_reason"], src["moved_to"] = "retired", "out-of-scope", rec_id
            recipe_of[rid] = rec_id
        for rid in sorted(self.dec):
            if "repoint" not in self.dec[rid]:
                continue
            rec = all_recs[rid]
            if rec["status"] != "retired":
                raise Failure(f"{rid}: repoint needs a retired record")
            t = self.dec[rid]["repoint"][0]
            rec["moved_to"] = recipe_of.get(t, t)
            if t in recipe_of and rec.get("retired_reason") == "duplicate":
                rec["retired_reason"] = "out-of-scope"
        # duplicates (decided and attempt-1 ones)
        for rid, acts in self.dec.items():
            if "duplicate" in acts:
                kept = acts["duplicate"][0]
                src = all_recs[rid]
                src["status"], src["retired_reason"], src["moved_to"] = "retired", "duplicate", kept
                if rid in invs:
                    self.retired_issues.add(rid)
                    self.need(rid, f"duplicate invariant merged into {kept}: lint-catalog expects the moved_to of a duplicate to be a case "
                                   "(rule link-kind); the rule has no invariant-duplicate form yet")
                dups_rows.append((rid, kept, f"merged into {kept}"))
        for rid, rec in all_recs.items():
            if rec["status"] == "retired" and rec.get("retired_reason") == "duplicate" and rec.get("moved_to"):
                redirect[rid] = rec["moved_to"]

        def resolve(x):
            seen = [x]
            while x in redirect:
                x = redirect[x]
                if x in seen:
                    raise Failure(f"duplicate cycle: {' -> '.join(seen + [x])}")
                seen.append(x)
            return x

        for rid in redirect:
            resolve(rid)
        for rid, kept in sorted(redirect.items()):
            k = resolve(kept)
            if k not in all_recs:
                raise Failure(f"{rid}: duplicate target {k} does not exist")
            if all_recs[k]["status"] == "retired":
                raise Failure(f"{rid}: duplicate target {k} is retired ({all_recs[k].get('retired_reason')})")
            all_recs[k]["pointers"] = merge_pointers(all_recs[k].get("pointers") or [], all_recs[rid].get("pointers") or [])
        # restore-as-invariant: new invariants
        next_no = collections.defaultdict(int)
        for iid in invs:
            m = INV_ID.match(iid)
            next_no[m.group(2)] = max(next_no[m.group(2)], int(m.group(3)))
        for rid in sorted(self.dec):
            acts = self.dec[rid]
            if "restore-as-invariant" not in acts:
                continue
            case = cases[rid]
            inv_area = AREA_TO_INV.get(case.get("area") or "", None) or INV_AREA_FROM_FEATURE.get(case["feature"].split("-", 1)[1])
            if not inv_area:
                raise Failure(f"{rid}: restore-as-invariant: no invariant area for case area {case.get('area')!r}")
            next_no[inv_area] += 1
            iid = f"VHDX-INV-{inv_area}-{next_no[inv_area]:03d}"
            build = case["build"]
            base = build.get("base") or next((r["case"] for r in case["requires"] if "case" in r), "fresh image")
            invs[iid] = {"id": iid, "area": case.get("area"), "rule": acts["restore-as-invariant"][1], "status": "hypothesis",
                         "confidence": case["confidence"], "break": {"base": base, "edits": [], "also_breaks": [],
                                                                      "how": one_line(build.get("how"))},
                         "expected": {"reader": [{"path": "read", "action": "unobserved"}], "checker": []},
                         "applies_to_cases": [], "examples": [], "pointers": list(case["pointers"]),
                         "notes": f"Restored from {rid} (attempt 1 retired it as a case)."}
            case["status"], case["retired_reason"], case["moved_to"] = "retired", "moved-to-invariant", iid
            self.need(iid, "new invariant from restore-as-invariant: break.edits empty, expected not observed")
            self.need(rid, f"restore-as-invariant: rule moved to {iid}")
        all_recs = {**cases, **invs}
        # a case whose feature differs from the feature of its ID gets a new ID in its feature (next free number); every
        # reference to it is rewritten (exact string matches in every record, the decision-derived tables and the redirects)
        self.renames = {}
        used = collections.defaultdict(int)
        for cid in cases:
            f, _, n = cid.rpartition("-")
            used[f] = max(used[f], int(n))
        for cid in sorted(cases):
            f = cid.rpartition("-")[0]
            if cases[cid]["feature"] != f:
                f2 = cases[cid]["feature"]
                used[f2] += 1
                self.renames[cid] = f"{f2}-{used[f2]:03d}"

        def ren_walk(v):
            if isinstance(v, str):
                return self.renames.get(v, v)
            if isinstance(v, list):
                return [ren_walk(x) for x in v]
            if isinstance(v, dict):
                return {k: ren_walk(x) for k, x in v.items()}
            return v

        if self.renames:
            cases = {self.renames.get(k, k): ren_walk(v) for k, v in cases.items()}
            invs = {k: ren_walk(v) for k, v in invs.items()}
            ledger = [ren_walk(l) for l in ledger]
            recipe_recs = [ren_walk(r) for r in recipe_recs]
            dups_rows = [tuple(self.renames.get(x, x) for x in row) for row in dups_rows]
            redirect = {self.renames.get(k, k): self.renames.get(v, v) for k, v in redirect.items()}
            self.needs = collections.defaultdict(list, {self.renames.get(k, k): v for k, v in self.needs.items()})
            self.retired_issues = {self.renames.get(k, k) for k in self.retired_issues}
            self.dec = {self.renames.get(k, k): v for k, v in self.dec.items()}
            all_recs = {**cases, **invs}
        # links
        def fix_list(lst, me):
            out = []
            for x in lst or []:
                y = resolve(x)
                if y != me and y not in out:
                    out.append(y)
            return out

        restored = {rid for rid, acts in self.dec.items() if "restore-reader-only" in acts}
        for cid, c in cases.items():
            # a restored case is no longer superseded by (or superseding) the record it was a duplicate of
            if cid in restored:
                c["superseded_by"] = None
            if c.get("supersedes") in restored:
                c["supersedes"] = None
            c["interacts_with"] = fix_list(c["interacts_with"], cid)
            for key in ("supersedes", "superseded_by"):
                if c[key]:
                    y = resolve(c[key])
                    c[key] = None if y == cid else y
            for key in ("requires", "excludes"):
                seen, out = set(), []
                for r in c[key]:
                    if "case" in r:
                        y = resolve(r["case"])
                        if y == cid:
                            continue
                        r = {"case": y}
                    s = json.dumps(r, sort_keys=True)
                    if s not in seen:
                        seen.add(s)
                        out.append(r)
                c[key] = out
            if c["build"].get("by") == "field-edit" and c["build"]["base"] != "fresh image":
                c["build"]["base"] = resolve(c["build"]["base"])
            for f in c.get("files") or []:
                if f.get("case"):
                    f["case"] = resolve(f["case"])
        for iid, i in invs.items():
            i["applies_to_cases"] = fix_list(i["applies_to_cases"], iid)
            if i["break"]["base"] != "fresh image":
                i["break"]["base"] = resolve(i["break"]["base"])
            i["break"]["also_breaks"] = [resolve(x) for x in i["break"]["also_breaks"] if resolve(x) != iid]
        for led in ledger:
            led["cases"] = fix_list(led["cases"], "")
        for rec in recipe_recs:
            rec["forms"] = fix_list(rec["forms"], "")
        # links from live records to a retired case: rewritten to the live case the retired one was moved to (following the chain);
        # when it was moved to an invariant or a recipe, or nowhere, the link is dropped (each is listed in the report)
        self.dropped = []
        self.rewritten = []

        def live_case(x):
            y, seen = x, set()
            while y in all_recs and all_recs[y]["status"] == "retired":
                m = all_recs[y].get("moved_to")
                if not m or m in seen or m not in all_recs:
                    return None
                seen.add(y)
                y = m
            return y if y in cases else None

        def relink(owner, x):
            if x not in all_recs or all_recs[x]["status"] != "retired":
                return x
            y = live_case(x)
            if y is None or y == owner:
                self.dropped.append((owner, x, all_recs[x].get("retired_reason"), all_recs[x].get("moved_to")))
                return None
            self.rewritten.append((owner, x, y))
            return y

        def relink_list(owner, lst):
            out = []
            for x in lst:
                y = relink(owner, x)
                if y and y not in out:
                    out.append(y)
            return out

        for cid, c in cases.items():
            if c["status"] == "retired":
                continue
            c["interacts_with"] = relink_list(cid, c["interacts_with"])
            for key in ("supersedes", "superseded_by"):
                if c[key]:
                    c[key] = relink(cid, c[key])
            for key in ("requires", "excludes"):
                out = []
                for r in c[key]:
                    if "case" in r:
                        y = relink(cid, r["case"])
                        if not y:
                            continue
                        r = {"case": y}
                    if r not in out:
                        out.append(r)
                c[key] = out
            if c["build"].get("by") == "field-edit" and c["build"]["base"] != "fresh image":
                c["build"]["base"] = relink(cid, c["build"]["base"]) or c["build"]["base"]
            for f in c.get("files") or []:
                if f.get("case"):
                    f["case"] = relink(cid, f["case"]) or f["case"]
        for iid, i in invs.items():
            if i["status"] == "retired":
                continue
            i["applies_to_cases"] = relink_list(iid, i["applies_to_cases"])
            if i["break"]["base"] != "fresh image":
                i["break"]["base"] = relink(iid, i["break"]["base"]) or i["break"]["base"]
        for led in ledger:
            led["cases"] = relink_list(led["id"], led["cases"])
        for rec in recipe_recs:
            rec["forms"] = relink_list(rec["id"], rec["forms"])
        # retired duplicate invariants are dropped: the kept invariant already carries their pointers and every link was
        # rewritten to it (their dups-decided.tsv rows stay)
        self.dropped_invs = sorted(i for i, r in invs.items() if r["status"] == "retired" and r.get("retired_reason") == "duplicate")
        for iid in self.dropped_invs:
            del invs[iid]
            self.retired_issues.discard(iid)
            self.needs.pop(iid, None)
        all_recs = {**cases, **invs}
        # needs and link checks for live records
        for cid, c in cases.items():
            if c["status"] == "retired":
                continue
            b = c["build"]
            if b["by"] == "field-edit":
                if not b["edits"]:
                    self.need(cid, "field-edit build: edits (structure, field, offset, size, value) not exact in the old record" +
                              ("" if "checksum" in b else "; checksum handling not stated"))
            elif not b["options"] and not self.old_by_id(cid).get("written_by"):
                self.need(cid, "no writer named in the old record (written_by empty): confirm which writer and options build it")
            if not b["how"]:
                self.need(cid, "build.how is empty (the old trigger was empty)")
            if not c["expected"]["logical_effect"]:
                self.need(cid, "expected.logical_effect is empty (the old record gave none)")
            if c["confidence"] == "sourced" and not c["pointers"]:
                c["confidence"] = "hypothesis"
                self.need(cid, "confidence lowered to hypothesis: no pointers")
            for x in c["interacts_with"] + [c["supersedes"], c["superseded_by"]] + [r["case"] for r in c["requires"] + c["excludes"] if "case" in r]:
                if x and x in all_recs and all_recs[x]["status"] == "retired":
                    self.need(cid, f"links to retired record {x} ({all_recs[x].get('retired_reason')} -> {all_recs[x].get('moved_to')})")
                elif x and x not in all_recs:
                    raise Failure(f"{cid}: link to unknown record {x}")
        for iid, i in invs.items():
            if i["status"] == "retired":
                continue
            if not i["break"]["edits"] and iid not in self.needs:
                self.need(iid, "break.edits empty: no exact structure/field/offset/size/value derivable from the old record")
            elif not i["break"]["edits"]:
                self.need(iid, "break.edits empty")
            if not i["break"]["how"]:
                self.need(iid, "break.how is empty")
            if i["confidence"] == "sourced" and not i["pointers"]:
                i["confidence"] = "hypothesis"
            for x in i["applies_to_cases"] + [i["break"]["base"]]:
                if x != "fresh image" and all_recs.get(x) is None:
                    raise Failure(f"{iid}: link to unknown record {x}")
                if x != "fresh image" and all_recs[x]["status"] == "retired":
                    self.need(iid, f"links to retired record {x} ({all_recs[x].get('retired_reason')} -> {all_recs[x].get('moved_to')})")
            for x in i["break"]["also_breaks"]:
                if x not in invs:
                    raise Failure(f"{iid}: also_breaks names unknown invariant {x}")
                if invs[x]["status"] == "retired":
                    self.need(iid, f"also_breaks names retired invariant {x} ({invs[x].get('retired_reason')} -> {invs[x].get('moved_to')})")
        for led in ledger:
            for x in led["cases"]:
                if x not in cases:
                    raise Failure(f"{led['id']}: case {x} unknown")
                if cases[x]["status"] == "retired":
                    self.need(led["id"], f"names retired case {x} ({cases[x].get('retired_reason')} -> {cases[x].get('moved_to')})")
        for cid, c in cases.items():
            if c["status"] != "retired":
                if not c.get("area"):
                    raise Failure(f"{cid}: no area (feature {c['feature']} has no default and the decisions give none)")
        # retired records that carry a moved_to to a recipe etc. are checked by lint; remove helper keys
        for c in cases.values():
            c.pop("_options", None)
            if c.get("area") is None:
                c.pop("area")
        for i in invs.values():
            if i.get("area") is None:
                raise Failure(f"{i['id']}: no area")
        # sources.json
        sources = self.new_sources
        # write
        out = Path(self.a.out_dir)
        out.mkdir(parents=True, exist_ok=True)
        write_jsonl(out / "cases.jsonl", cases.values())
        write_jsonl(out / "invariants.jsonl", invs.values())
        write_jsonl(out / "ledger.jsonl", ledger)
        write_jsonl(out / "writer-recipes.jsonl", recipe_recs)
        (out / "sources.json").write_text(json.dumps(sources, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="")
        rows = sorted(set(dups_rows))
        (out / "dups-decided.tsv").write_text("a\tb\tdecision\n" + "".join(f"{a}\t{b}\t{c}\n" for a, b, c in rows),
                                              encoding="utf-8", newline="")
        self.rewrite_maps(out, resolve)
        if self.a.renames:
            Path(self.a.renames).parent.mkdir(parents=True, exist_ok=True)
            Path(self.a.renames).write_text("".join(f"{o}\t{n}\n" for o, n in sorted(self.renames.items())), encoding="utf-8", newline="")
        live = {rid for rid, r in {**cases, **invs}.items() if r["status"] != "retired"} | {l["id"] for l in ledger}
        needs_lines = [f"{rid}	{w}" for rid in sorted(self.needs) if (rid in live or rid in self.retired_issues) for w in self.needs[rid]
                       if not ((rid in live or all_recs[rid].get("moved_to")) and w.startswith("retired as ") and "without a record ID" in w)]
        Path(self.a.needs).parent.mkdir(parents=True, exist_ok=True)
        Path(self.a.needs).write_text("".join(l + "\n" for l in needs_lines), encoding="utf-8", newline="")
        # report
        after = collections.Counter(c["status"] for c in cases.values())
        after_f = collections.Counter(c["feature"] for c in cases.values() if c["status"] != "retired")
        self.final = (cases, invs)
        self.write_report(before, after, before_f, after_f, before_inv, collections.Counter(i["status"] for i in invs.values()),
                          len(ledger), len(recipe_recs), needs_lines, out)
        self.lint_symmetric(out)

    def rewrite_maps(self, out, resolve):
        """Rename case IDs and replace dropped duplicate invariants by the kept one in the `cases` column of the two map files."""
        for name in ("anchor-map.tsv", "invariant-map.tsv"):
            path = out / name
            if not path.is_file():
                continue
            lines = path.read_text(encoding="utf-8").split("\n")
            res = []
            for n, line in enumerate(lines):
                cols = line.split("\t")
                if n > 0 and len(cols) >= 3 and cols[2] != "not-relevant":
                    ids = []
                    for x in cols[2].split(","):
                        x = x.strip()
                        x = self.renames.get(x, x)
                        if x in self.dropped_invs:
                            x = resolve(x)
                        if x and x not in ids:
                            ids.append(x)
                    cols[2] = ",".join(ids)
                res.append("\t".join(cols))
            path.write_text("\n".join(res), encoding="utf-8", newline="")

    def old_by_id(self, cid):
        if not hasattr(self, "_old_index"):
            self._old_index = {r["id"]: r for r in self.old_cases}
        return self._old_index[cid]

    def convert_sources(self):
        old = json.loads(json.dumps(self.old_sources))
        auth = old.get("authority") or {}
        names = [s["name"] for s in old["sources"]]
        name = auth.get("name") or auth.get("source")
        if name not in names:
            raise Failure(f"sources.json: authority {name!r} is not a source")
        new_auth = {"name": name, "class": "specification"}
        for k in ("title", "reason"):
            if auth.get(k):
                new_auth[k] = auth[k]
        sources = []
        for s in old["sources"]:
            if s.get("authority"):
                a = s["authority"]
                s["authority"] = {"name": a.get("name") or a.get("source") or s["name"], "class": "specification",
                                  **{k: a[k] for k in ("title", "reason") if a.get(k)}}
            if s["name"] == name and s.get("revisions") and not s.get("version"):
                s["version"] = "8.0"                      # the pinned (latest full) revision; the last revision is errata only
                if "8.0" not in [r.get("version") for r in s["revisions"]]:
                    raise Failure("ms-vhdx has no revision 8.0")
            if s.get("writers"):
                s["writers"] = [w if isinstance(w, dict) else {"writer": self.stack, "role": "reference-writer", "via": w}
                                for w in s["writers"]]
            sources.append(s)
        writers = []
        if self.writer_rows:
            for r in self.writer_rows:
                w = {"writer": r["writer"], "role": r["role"]}
                if w not in writers:
                    writers.append(w)
        else:
            writers = [{"writer": DEFAULT_WRITER, "role": "reference-writer"}, {"writer": DEFAULT_WRITER, "role": "reference-reader"}]
        windows = {"name": "windows", "kind": "observed", "builds": [], "writers": writers}
        old_w = old.get("writers")
        if isinstance(old_w, dict):
            if old_w.get("writers"):
                windows["programs"] = old_w["writers"]
        if not any(s["name"] == "windows" for s in sources):
            sources.append(windows)
        out = {k: v for k, v in old.items() if k not in ("authority", "sources", "writers")}
        out = {"fs": old.get("fs", "vhdx"), **{k: v for k, v in out.items() if k != "fs"}}
        out["authority"] = new_auth
        out["sources"] = sources
        return out

    def write_report(self, before, after, before_f, after_f, before_inv, after_inv, n_led, n_rec, needs_lines, out):
        r = self.report
        r.append("# migrate_catalog report")
        r.append("")
        r.append(f"rev {self.a.rev}; decisions {', '.join(self.a.decisions)}; reference writer: {self.stack}")
        r.append("")
        r.append("## cases by status (before -> after)")
        for k in sorted(set(before) | set(after)):
            r.append(f"{k}\t{before.get(k, 0)}\t{after.get(k, 0)}")
        r.append(f"total\t{sum(before.values())}\t{sum(after.values())}")
        r.append("")
        r.append("## invariants by status (before -> after)")
        for k in sorted(set(before_inv) | set(after_inv)):
            r.append(f"{k}\t{before_inv.get(k, 0)}\t{after_inv.get(k, 0)}")
        r.append(f"total\t{sum(before_inv.values())}\t{sum(after_inv.values())}")
        r.append("")
        r.append(f"ledger rows {n_led}; writer recipes {n_rec}")
        r.append("")
        fcases, finvs = self.final
        old_ret = {c["id"]: c for c in self.old_cases if c["status"] == "retired"}
        r.append("## retired by reason (before -> after)")
        for label, old_recs, new_recs in (("cases", self.old_cases, fcases.values()), ("invariants", self.old_inv, finvs.values())):
            b = collections.Counter(x.get("retired_reason") for x in old_recs if x.get("status") == "retired")
            f = collections.Counter(x.get("retired_reason") for x in new_recs if x["status"] == "retired")
            for k in sorted(set(b) | set(f), key=str):
                r.append(f"{label}	{k}	{b.get(k, 0)}	{f.get(k, 0)}")
        r.append("")
        dups = [rid for rid, a in self.dec.items() if "duplicate" in a]
        r.append(f"## duplicates merged by decision: {len(dups)} ({sum(1 for x in dups if x in fcases)} cases, "
                 f"{sum(1 for x in dups if x in finvs)} invariants); keep-apart rows: {len(self.keep_apart)}")
        restored = sorted(rid for rid, a in self.dec.items() if "restore-reader-only" in a or "restore-as-invariant" in a)
        r.append(f"## restored: {len(restored)} ({', '.join(restored)})")
        r.append("")
        r.append("## live cases per feature (before incl. retired -> after live)")
        for k in sorted(set(before_f) | set(after_f)):
            r.append(f"{k}\t{before_f.get(k, 0)}\t{after_f.get(k, 0)}")
        r.append("")
        r.append("## decisions per action")
        for k in ACTIONS:
            r.append(f"{k}\t{self.action_counts.get(k, 0)}")
        r.append("")
        r.append("## basis -> confidence mapping (distinct values, record counts)")
        for (b, c), n in sorted(self.basis_map.items()):
            r.append(f"{b} -> {c}\t{n}")
        r.append("")
        r.append("## ledger recorded_as mapping")
        for (b, c), n in sorted(self.ledger_map.items()):
            r.append(f"{b} -> {c}\t{n}")
        r.append("")
        r.append(f"## IDs renamed because a decision changed the feature: {len(self.renames)}")
        for o, n in sorted(self.renames.items()):
            r.append(f"{o}	{n}")
        r.append("")
        r.append(f"## retired duplicate invariants dropped: {len(self.dropped_invs)} ({', '.join(self.dropped_invs)})")
        r.append("")
        r.append(f"## links from live records rewritten to the live case a retired case moved to: {len(self.rewritten)}")
        for o, x, y in sorted(self.rewritten):
            r.append(f"{o}	{x}	{y}")
        r.append("")
        r.append(f"## links from live records dropped (retired target moved to a recipe, an invariant or nowhere): {len(self.dropped)}")
        for cid, x, reason, moved in sorted(self.dropped):
            r.append(f"{cid}	{x}	{reason}	{moved or ''}")
        r.append("")
        per = collections.Counter(l.split("\t")[0] for l in needs_lines)
        r.append(f"## needs: {len(needs_lines)} item(s) on {len(per)} record(s) (see {self.a.needs})")

    def lint_symmetric(self, out):
        lint = Path(__file__).resolve().parents[1] / "common" / "lint-catalog.py"
        if not lint.is_file():
            raise Failure(f"{lint} not found")
        env = dict(os.environ, PYTHONUTF8="1")
        r = subprocess.run([sys.executable, str(lint), str(out / "cases.jsonl"), "--fix-symmetric"], capture_output=True, env=env)
        text = (r.stdout + r.stderr).decode("utf-8", "replace")
        if r.returncode == 2:
            raise Failure("lint-catalog.py could not read the output:\n" + text)
        self.report.append("")
        self.report.append("## lint-catalog.py cases.jsonl --fix-symmetric")
        lines = [l.rstrip("\r") for l in text.strip().split("\n")]
        counts = collections.Counter(m.group(1) for m in (re.search(r"\[([a-z-]+)\]$", l) for l in lines) if m)
        self.report.append(next((l for l in lines if "problem(s)" in l), ""))
        self.report.append("by rule: " + ", ".join(f"{k}={v}" for k, v in sorted(counts.items())))
        self.report += [l for l in lines if l.startswith("fixed ")]


INV_AREA_FROM_FEATURE = {"IDENT": "LAYOUT", "HEADER": "LAYOUT", "LAYOUT": "LAYOUT", "REGION": "LAYOUT", "LOG": "LOG", "BAT": "BAT",
                         "BLOCK": "BAT", "SBM": "BAT", "META": "META", "PARAM": "META", "SIZE": "META", "USERMETA": "META",
                         "DIFF": "DIFF", "PLOC": "DIFF"}


def write_jsonl(path, records):
    recs = sorted(records, key=lambda r: r["id"])
    path.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in recs), encoding="utf-8", newline="")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--rev", default="06bb0a0")
    ap.add_argument("--decisions", required=True, action="append", help="decisions TSV; may be given more than once, applied in order")
    ap.add_argument("--writers", default="catalog/vhdx/writers.tsv")
    ap.add_argument("--out-dir", default="catalog/vhdx")
    ap.add_argument("--report", default=None)
    ap.add_argument("--needs", default=None)
    ap.add_argument("--renames", default=None, help="write the TSV of IDs changed because a decision changed the feature (old, new)")
    ap.add_argument("--repo-root", default=".")
    a = ap.parse_args()
    a.report = a.report or str(Path(a.out_dir) / "migrate-report.md")
    a.needs = a.needs or str(Path(a.out_dir) / "migrate-needs.tsv")
    for d in a.decisions:
        if not Path(d).is_file():
            print(f"error: {d}: not found", file=sys.stderr)
            sys.exit(2)
    m = Migration(a)
    try:
        m.run()
    except Failure as e:
        print(f"error: {e}", file=sys.stderr)
        sys.exit(1)
    Path(a.report).parent.mkdir(parents=True, exist_ok=True)
    Path(a.report).write_text("\n".join(m.report) + "\n", encoding="utf-8", newline="")
    print("\n".join(m.report))


if __name__ == "__main__":
    main()
