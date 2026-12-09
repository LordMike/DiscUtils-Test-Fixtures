#!/usr/bin/env python3
"""Light schema, vocabulary, link and duplicate-ID lint for the catalog files (conventions sections 1, 3 and 5).

Usage:
    python tools/corpus/common/lint-catalog.py catalog/<fs>/cases.jsonl [--done] [--proved] [--fix-symmetric]
    python tools/corpus/common/lint-catalog.py catalog/<fs>/{invariants,writer-recipes,ledger}.jsonl
    python tools/corpus/common/lint-catalog.py catalog/<fs>/{writers,variation,anchor-map,invariant-map}.tsv catalog/<fs>/sources.json
    options: --catalog DIR (where the sibling files are, default: the file's folder), --kind K (when the file name is not standard:
             cases, invariants, recipes, ledger, writers, variation, anchor-map, invariant-map, sources), --anchors DIR (the on-disk
             anchor lists, default DIR/anchors/on-disk)

Needs only Python 3.8 or later. Exits 1 when anything is reported, 2 on unreadable input. Several files may be given. Each problem
prints as `file:line ID: where: message [rule]`; stderr ends with the problem count per rule.

It checks shape and vocabulary of what is present, that every link resolves (and is not retired), and file-level rules (duplicate
IDs, every .jsonl sorted by ID, supersedes and interacts_with symmetry, one ID in supersedes/superseded_by). A live record whose
confidence is not `hypothesis` points at something (`pointers` not empty). variation.tsv: every object has a row for every dimension
slug (classes, or `n/a` with a reason in `basis`), each dimension with classes has exactly one class starting `typical:`, every class
names IDs of its kind. It does not judge claims: Phase 2 observes those.
--done          end of a phase: every live record is complete (required fields, build, expected.reader, writer names from
                writers.tsv), every struct of the on-disk anchors is a member of exactly one variation.tsv object (`members` rows),
                no `ref:` placeholder is left, no record still has an `open` entry.
--proved        end of proving (implies --done): no case left in `hypothesis`, and every `proven`, `could-not-trigger` or
                `reader-only` case has `producible_by`.
--fix-symmetric cases.jsonl only: add the missing mirror of interacts_with and supersedes/superseded_by (never overwrites a
                different value) and rewrite the file; the rest is reported as usual.
"""
import argparse
import json
import os
import re
import sys
import time
from collections import Counter
from pathlib import Path

STATUSES = ("hypothesis", "reader-only", "proven", "could-not-trigger", "not-relevant", "retired")
CONFIDENCE = ("observed", "sourced", "hypothesis")
RETIRED_REASONS = ("wrong", "duplicate", "out-of-scope", "moved-to-invariant")
READER = ("reads-as-valid", "refuse-mount", "mount-ro-only", "error-on-access", "remount-ro", "warn-continue", "uses-redundant-copy",
          "refuses-attach", "attaches-read-only", "read-range-fails", "not-detected", "unobserved")
CHECKER = ("no-change", "fix-no-loss", "fix-discards-data", "report-only", "abort", "not-detected", "unobserved")
PATHS = ("read", "write", "mount")
BUILD_BY = ("writer", "field-edit")
ROLES = ("reference-writer", "common-writer", "reference-reader", "foreign-creator")
CHECKSUM = ("recompute", "leave-stale")
DIMENSIONS = ("length-count", "encoding-case", "representation", "nesting-depth", "ordering", "holes-sparse", "version-feature",
              "redundancy", "damage-interrupted")
VAR_KINDS = {"case": ("case",), "invariant": ("invariant",), "out-of-limit": ("invariant",), "n/a": ()}
RECORDED_AS = ("none", "latest-tools-option", "latest-driver", "older-driver")
SOURCE_KINDS = ("git", "archive", "document", "observed")
AUTHORITY_CLASS = ("reference-implementation", "specification", "reverse-engineered")
OPEN_KINDS = ("user", "dispute")
PRODUCIBLE = ("latest-driver", "latest-tools-option", "older-driver", "format-tools-only", "none")

CASE_FIELDS = {"id", "area", "feature", "scenario", "status", "confidence", "build", "requires", "excludes", "expected", "files",
               "device", "reader_parameters", "lookup", "variants", "applies_to", "interacts_with", "supersedes", "superseded_by",
               "pointers", "retired_reason", "moved_to", "notes", "open",
               "trigger", "proof", "producible_by",          # written by Phase 2
               "anchors", "anchor_keys"}                     # stubs carry their anchor keys (field name not fixed by conventions)
INV_FIELDS = {"id", "area", "rule", "status", "confidence", "break", "expected", "applies_to_cases", "examples", "pointers",
              "retired_reason", "moved_to", "notes", "open", "anchors", "anchor_keys", "trigger", "proof", "producible_by"}
RECIPE_FIELDS = {"id", "what", "writer", "options", "pointers", "forms", "area", "status", "confidence", "retired_reason",
                 "moved_to", "notes"}
LEDGER_FIELDS = ("id", "change_key", "cases", "recorded_as", "driver_needed", "migration", "pointers", "notes")
EDIT_KEYS = {"structure", "field", "offset", "size", "value"}
BUILD_KEYS = {"writer": {"by", "writer", "options", "era", "how"}, "field-edit": {"by", "base", "edits", "how", "checksum"}}

HEDGES = re.compile(r"\b(may|maybe|might|possibly|likely|unlikely|probably|presumably|perhaps|seems?|appears? to|unclear|uncertain|"
                    r"unsure|not sure|tbd|todo|to be determined|could be|unverified)\b", re.IGNORECASE)
QUOTED = re.compile(r"\"[^\"]*\"|'[^']*'|`[^`]*`|“[^”]*”|‘[^’]*’")
INV_ID = re.compile(r"^([A-Z][A-Z0-9]*)-INV-([A-Z0-9]+(?:-[A-Z0-9]+)*)-(\d{3,})$")
LED_ID = re.compile(r"^([A-Z][A-Z0-9]*)-V-(\d{3,})$")
REC_ID = re.compile(r"^([A-Z][A-Z0-9]*)-R-(\d{3,})$")
CASE_ID = re.compile(r"^([A-Z][A-Z0-9]*)-([A-Z0-9]+(?:-[A-Z0-9]+)*)-(\d{3,})$")
KINDS = {"cases": "case", "invariants": "invariant", "recipes": "recipe", "ledger": "ledger"}
FILES = {"cases.jsonl": "cases", "invariants.jsonl": "invariants", "writer-recipes.jsonl": "recipes", "ledger.jsonl": "ledger",
         "writers.tsv": "writers", "variation.tsv": "variation", "anchor-map.tsv": "anchor-map", "invariant-map.tsv": "invariant-map",
         "sources.json": "sources"}


def id_kind(value):
    for pattern, kind in ((INV_ID, "invariant"), (LED_ID, "ledger"), (REC_ID, "recipe"), (CASE_ID, "case")):
        if pattern.match(value):
            return kind
    return None


def is_str(v):
    return isinstance(v, str) and v.strip() != ""


def is_int(v):
    return isinstance(v, int) and not isinstance(v, bool)


def as_list(v):
    return [] if v is None else v if isinstance(v, list) else [v]


class Report:
    def __init__(self):
        self.items = []

    def add(self, file, line, rid, rule, where, msg):
        self.items.append((file, line, rid, rule, where, msg))

    def emit(self):
        for file, line, rid, rule, where, msg in self.items:
            print(f"{file}:{line} {rid}: {where + ': ' if where else ''}{msg} [{rule}]")


def read_text(path):
    return Path(path).read_text(encoding="utf-8-sig")


def read_jsonl(path, report=None):
    """[(line number, record or None, raw line)]; a line that is not a JSON object is reported, not fatal."""
    out = []
    for number, raw in enumerate(read_text(path).split("\n"), 1):
        if not raw.strip():
            continue
        try:
            record = json.loads(raw)
        except json.JSONDecodeError as error:
            record = None
            if report:
                report.add(path.name, number, "-", "json", "", f"not JSON ({error})")
        else:
            if not isinstance(record, dict):
                if report:
                    report.add(path.name, number, "-", "json", "", f"not a JSON object (got {type(record).__name__}): {raw.strip()[:60]}")
                record = None
        out.append((number, record, raw))
    return out


def read_tsv(path):
    lines = [l.rstrip("\r") for l in read_text(path).split("\n")]
    rows = [(n, l.split("\t")) for n, l in enumerate(lines, 1) if l.strip()]
    return rows[0][1] if rows else [], rows[1:]


class Ctx:
    """The catalog files beside the one being linted: the ID index for links, the writer names, the anchors."""

    def __init__(self, folder, own_kind, own_path, done, anchors):
        self.folder, self.done, self.anchors_dir = Path(folder), done, Path(anchors)
        self.recs = {k: {} for k in KINDS.values()}
        self.present = {}
        for name, key in FILES.items():
            if key in KINDS:
                path = Path(own_path) if key == own_kind else self.folder / name
                self.present[key] = path.is_file()
                if path.is_file():
                    for _, rec, _ in read_jsonl(path):
                        if rec and isinstance(rec.get("id"), str):
                            self.recs[KINDS[key]].setdefault(rec["id"], rec)
        writers = Path(own_path) if own_kind == "writers" else self.folder / "writers.tsv"
        self.writers = None
        if writers.is_file():
            header, rows = read_tsv(writers)
            if "writer" in header:
                col = header.index("writer")
                self.writers = {r[col] for _, r in rows if len(r) > col and r[col].strip()}
        self.prefix = None

    def lookup(self, value):
        kind = id_kind(value)
        return kind, (self.recs[kind].get(value) if kind else None)


def hedge_free(text):
    hit = HEDGES.search(QUOTED.sub("", text))
    return hit.group(0) if hit else None


class Rec:
    """Problem reporter for one record."""

    def __init__(self, report, file, line, rid, ctx, live):
        self.report, self.file, self.line, self.rid, self.ctx, self.live = report, file, line, rid, ctx, live

    def err(self, rule, where, msg):
        self.report.add(self.file, self.line, self.rid, rule, where, msg)

    def link(self, where, value, kinds, allow_fresh=False):
        """Check one ID link: well formed, same format, resolves, expected kind, not retired (from a live record)."""
        if allow_fresh and value == "fresh image":
            return
        if not is_str(value):
            return self.err("link-id", where, f"must be an ID string, got {json.dumps(value)[:40]}")
        if value.startswith("ref:"):
            if self.ctx.done:
                self.err("placeholder", where, f"open cross-area placeholder {value!r}")
            return
        kind, target = self.ctx.lookup(value)
        if kind is None:
            return self.err("link-id", where, f"{value!r} is not a record ID")
        if self.ctx.prefix and value.split("-")[0] != self.ctx.prefix:
            return self.err("link-format", where, f"{value} belongs to another format (this catalog is {self.ctx.prefix})")
        if kind not in kinds:
            return self.err("link-kind", where, f"{value} is a {kind} ID, expected {' or '.join(kinds)}")
        if target is None:
            present = {"case": "cases", "invariant": "invariants", "recipe": "recipes", "ledger": "ledger"}[kind]
            note = "" if self.ctx.present.get(present) else f" (no {[f for f, k in FILES.items() if k == present][0]} beside this file)"
            return self.err("link-missing", where, f"{value} does not exist{note}")
        if self.live and target.get("status") == "retired":
            self.err("link-retired", where, f"{value} is retired")

    def links(self, where, value, kinds):
        if not isinstance(value, list):
            return self.err("field-type", where, "must be a list of IDs")
        seen = set()
        for i, item in enumerate(value):
            self.link(f"{where}[{i}]", item, kinds)
            if item in seen:
                self.err("link-dup", f"{where}[{i}]", f"{item} listed twice")
            seen.add(item)

    def strings(self, where, value, nonempty=False):
        if not isinstance(value, list) or not all(is_str(v) for v in value):
            return self.err("field-type", where, "must be a list of non-empty strings")
        if nonempty and not value:
            self.err("field-type", where, "must not be empty")

    def pointers(self, rec):
        if "pointers" in rec:
            self.strings("pointers", rec["pointers"])
        if self.live and rec.get("confidence") in ("sourced", "observed") and not rec.get("pointers"):
            self.err("pointer-missing", "pointers", f"confidence is {rec['confidence']} but nothing is pointed to")

    def vocab(self, where, value, allowed):
        if value not in allowed:
            self.err("vocab", where, f"{json.dumps(value)[:50]} is not one of {', '.join(allowed)}")

    def open_field(self, rec):
        if "open" not in rec:
            return
        entries = rec["open"]
        if not isinstance(entries, list):
            return self.err("open", "open", "must be a list of {question, kind, unit}")
        for i, entry in enumerate(entries):
            if not (isinstance(entry, dict) and set(entry) == {"question", "kind", "unit"} and is_str(entry.get("question"))
                    and entry.get("kind") in OPEN_KINDS and is_str(entry.get("unit"))):
                self.err("open", f"open[{i}]", f"needs question, kind ({' or '.join(OPEN_KINDS)}) and unit: {json.dumps(entry)[:80]}")
        if self.ctx.done and entries:
            self.err("open-entry", "open", f"{len(entries)} unresolved: {str(entries[0].get('question') if isinstance(entries[0], dict) else entries[0])[:70]}")

    def retirement(self, rec, own=None):
        """own: the kind of record being checked ("case", "invariant" or "recipe"); decides what moved_to may name."""
        status, reason, moved = rec.get("status"), rec.get("retired_reason"), rec.get("moved_to")
        if status != "retired":
            for field in ("retired_reason", "moved_to"):
                if rec.get(field) is not None:
                    self.err("retired", field, f"only a retired record has {field}")
            return
        allowed = RETIRED_REASONS + (("moved-to-case",) if own == "invariant" else ())
        if reason not in allowed:
            return self.err("retired", "retired_reason", f"{json.dumps(reason)} is not one of {', '.join(allowed)}")
        if moved is None:
            if reason in ("duplicate", "moved-to-invariant", "moved-to-case"):
                self.err("retired", "moved_to", f"retired as {reason} without moved_to")
            return
        # duplicate: the record kept, of the same kind; moved-to-invariant / moved-to-case: the other kind; out-of-scope: a writer recipe
        kinds = {"duplicate": (own,) if own in ("case", "invariant") else ("case", "invariant"), "moved-to-invariant": ("invariant",),
                 "moved-to-case": ("case",), "out-of-scope": ("recipe",), "wrong": ("case", "invariant", "recipe")}[reason]
        if kinds == ("recipe",) and not self.ctx.present.get("recipes") and is_str(moved) and id_kind(moved) == "recipe":
            return  # the recipe ID is well formed; writer-recipes.jsonl is not beside this file, so it cannot be resolved
        saved, self.live = self.live, False
        self.link("moved_to", moved, kinds)
        self.live = saved
        if isinstance(moved, str) and self.ctx.lookup(moved)[1] and self.ctx.lookup(moved)[1].get("status") == "retired":
            self.err("retired", "moved_to", f"{moved} is itself retired")

    def edits(self, where, edits):
        if not isinstance(edits, list) or not edits:
            return self.err("field-edit", where, "must be a non-empty list of {structure, field, offset, size, value}")
        for i, edit in enumerate(edits):
            w = f"{where}[{i}]"
            if not isinstance(edit, dict):
                self.err("field-edit", w, "must be an object")
                continue
            for key in ("structure", "field"):
                if not is_str(edit.get(key)):
                    self.err("field-edit", f"{w}.{key}", "missing or not a string")
            for key in ("offset", "size"):
                value = edit.get(key)
                if not is_int(value):
                    self.err("field-edit-int", f"{w}.{key}", f"must be an integer, got {json.dumps(value)[:30]}")
                elif value < 0 or (key == "size" and value < 1):
                    self.err("field-edit-int", f"{w}.{key}", f"{value} is out of range")
            if edit.get("value") is None or isinstance(edit.get("value"), (bool, list, dict)):
                self.err("field-edit", f"{w}.value", "missing, or not a string or number")
            for key in sorted(set(edit) - EDIT_KEYS):
                self.err("field-unknown", f"{w}.{key}", "not a field-edit key")

    def recipe(self, where, recipe, writer_check=True):
        if not isinstance(recipe, dict):
            return self.err("build", where, "must be an object")
        by = recipe.get("by")
        if by not in BUILD_BY:
            return self.err("vocab", f"{where}.by", f"{json.dumps(by)} is not one of {', '.join(BUILD_BY)}")
        for key in sorted(set(recipe) - BUILD_KEYS[by]):
            self.err("field-unknown", f"{where}.{key}", f"not a {by} build key")
        if not is_str(recipe.get("how")):
            self.err("build", f"{where}.how", "missing: the steps in prose")
        if by == "writer":
            self.writer_name(f"{where}.writer", recipe.get("writer"))
            if not isinstance(recipe.get("options"), list):
                self.err("build", f"{where}.options", "must be a list (empty when none)")
            era = recipe.get("era")
            if era == "latest":
                return
            if not (is_str(era) and era.startswith("older:")):
                return self.err("build", f"{where}.era", f"must be 'latest' or 'older:<writer> <release or era>', got {json.dumps(era)[:40]}")
            rest, known = era[len("older:"):], self.ctx.writers
            if known is not None:
                match = [w for w in known if rest.startswith(w + " ") and rest[len(w):].strip()]
                if not match:
                    self.err("writer", f"{where}.era", f"'{rest}' does not start with a writer of writers.tsv followed by a release or era")
            elif self.ctx.done:
                self.err("writer", f"{where}.era", "writers.tsv not found beside this file")
        else:
            base = recipe.get("base")
            if base != "fresh image":
                self.link(f"{where}.base", base, ("case",))
            self.edits(f"{where}.edits", recipe.get("edits"))
            if "checksum" in recipe:
                self.vocab(f"{where}.checksum", recipe["checksum"], CHECKSUM)

    def writer_name(self, where, name):
        if not is_str(name):
            return self.err("build", where, "missing or not a string")
        if self.ctx.writers is not None:
            if name not in self.ctx.writers:
                self.err("writer", where, f"{name!r} is not a writer of writers.tsv")
        elif self.ctx.done:
            self.err("writer", where, "writers.tsv not found beside this file")


def lint_case(rec, ctx, r, done, proved):
    live = r.live
    if id_kind(str(rec.get("id"))) != "case":
        r.err("id", "id", f"{rec.get('id')!r} is not a case ID <FS>-<FEATURE>-<NNN>")
    elif is_str(rec.get("feature")) and rec["feature"] != str(rec["id"]).rsplit("-", 1)[0]:
        r.err("id", "feature", f"{rec['feature']!r} does not match the ID's feature {str(rec['id']).rsplit('-', 1)[0]!r}")
    for key in sorted(set(rec) - CASE_FIELDS):
        r.err("field-unknown", key, "not a field of the case record (conventions section 3)")
    if done and live:
        for key in ("area", "feature", "scenario", "status", "confidence", "build", "expected"):
            if rec.get(key) in (None, "", [], {}):
                r.err("field-missing", key, "required on every live case")
    for key in ("area", "feature", "scenario", "notes"):
        if key in rec and not isinstance(rec[key], str):
            r.err("field-type", key, "must be a string")
    if isinstance(rec.get("scenario"), str):
        if "\n" in rec["scenario"]:
            r.err("field-type", "scenario", "must be one line")
        hit = hedge_free(rec["scenario"])
        if hit:
            r.err("hedge", "scenario", f"hedging in scenario ('{hit}'): name the form; uncertainty goes in confidence and notes")
    if "status" in rec:
        r.vocab("status", rec["status"], STATUSES)
    if "confidence" in rec:
        r.vocab("confidence", rec["confidence"], CONFIDENCE)
    r.retirement(rec, "case")
    r.pointers(rec)
    r.open_field(rec)
    if "build" in rec and live:
        build = rec["build"]
        if isinstance(build, list):
            if not build:
                r.err("build", "build", "empty list")
            for i, recipe in enumerate(build):
                r.recipe(f"build[{i}]", recipe)
        else:
            r.recipe("build", build)
    for key in ("requires", "excludes"):
        if key not in rec:
            continue
        if not isinstance(rec[key], list):
            r.err("requires", key, "must be a list")
            continue
        for i, entry in enumerate(rec[key]):
            w = f"{key}[{i}]"
            if not isinstance(entry, dict):
                r.err("requires", w, "must be an object")
            elif set(entry) == {"option", "value"}:
                opt = entry["option"]
                if not (is_str(opt) and re.match(r"^[^:\s]+:\S+", opt)):
                    r.err("requires", w, f"option must be '<tool>:<option>', got {json.dumps(opt)[:40]}")
                if not isinstance(entry["value"], str):
                    r.err("requires", w, "value must be a string")
            elif set(entry) == {"mount"}:
                if not is_str(entry["mount"]):
                    r.err("requires", w, "mount must be a string")
            elif set(entry) == {"case"}:
                r.link(f"{w}.case", entry["case"], ("case",))
                if entry["case"] == rec.get("id"):
                    r.err("link-self", w, "requires the case itself")
            else:
                r.err("requires", w, f"not machine-readable: {json.dumps(entry)[:80]}")
    if "expected" in rec:
        exp = rec["expected"]
        if not isinstance(exp, dict):
            r.err("expected", "expected", "must be an object {reader, checker, logical_effect}")
        else:
            for key in sorted(set(exp) - {"reader", "checker", "logical_effect", "observed"}):
                r.err("field-unknown", f"expected.{key}", "not an expected key")
            if "reader" in exp:
                r.vocab("expected.reader", exp["reader"], READER)
            elif done and live:
                r.err("field-missing", "expected.reader", "required on every live case")
            if "checker" in exp:
                r.vocab("expected.checker", exp["checker"], CHECKER)
            if "logical_effect" in exp and not isinstance(exp["logical_effect"], str):
                r.err("field-type", "expected.logical_effect", "must be a string")
            if "observed" in exp and not isinstance(exp["observed"], dict):
                r.err("field-type", "expected.observed", "must be an object (Phase 2's observation)")
    if "files" in rec:
        files = rec["files"]
        if not isinstance(files, list) or not files:
            r.err("files", "files", "must be a non-empty list of {role[, case]}")
        else:
            for i, f in enumerate(files):
                if not (isinstance(f, dict) and is_str(f.get("role")) and set(f) <= {"role", "case"}):
                    r.err("files", f"files[{i}]", f"needs role (and optionally case): {json.dumps(f)[:60]}")
                elif "case" in f:
                    r.link(f"files[{i}].case", f["case"], ("case",))
    if "device" in rec:
        dev = rec["device"]
        if not (isinstance(dev, dict) and set(dev) <= {"sector_size", "length"} and dev):
            r.err("device", "device", "must be {sector_size, length}")
        else:
            if "sector_size" in dev and not (is_int(dev["sector_size"]) and dev["sector_size"] > 0):
                r.err("device", "device.sector_size", "must be a positive integer")
            if "length" in dev and not (is_str(dev["length"]) or (is_int(dev["length"]) and dev["length"] > 0)):
                r.err("device", "device.length", "must be bytes or a description")
    if "reader_parameters" in rec and not (isinstance(rec["reader_parameters"], dict) and rec["reader_parameters"]):
        r.err("field-type", "reader_parameters", "must be a non-empty object")
    if "lookup" in rec:
        if not isinstance(rec["lookup"], list) or not rec["lookup"]:
            r.err("lookup", "lookup", "must be a non-empty list")
        else:
            for i, v in enumerate(rec["lookup"]):
                ok = isinstance(v, dict) and is_str(v.get("name")) and (
                    (set(v) == {"name", "opens"} and is_str(v["opens"])) or (set(v) == {"name", "absent"} and v["absent"] is True))
                if not ok:
                    r.err("lookup", f"lookup[{i}]", f"needs name and opens, or name and absent: true: {json.dumps(v)[:60]}")
    if "variants" in rec:
        if not isinstance(rec["variants"], list):
            r.err("variants", "variants", "must be a list")
        else:
            for i, v in enumerate(rec["variants"]):
                if not (isinstance(v, dict) and set(v) == {"setting", "values"} and is_str(v["setting"])
                        and isinstance(v["values"], list) and v["values"] and all(is_str(x) for x in v["values"])):
                    r.err("variants", f"variants[{i}]", f"needs setting and a non-empty values list: {json.dumps(v)[:60]}")
    if "applies_to" in rec:
        r.strings("applies_to", rec["applies_to"])
    if "interacts_with" in rec:
        r.links("interacts_with", rec["interacts_with"], ("case",))
        if rec.get("id") in as_list(rec["interacts_with"]):
            r.err("link-self", "interacts_with", "lists the case itself")
    for key in ("supersedes", "superseded_by"):
        if key in rec and rec[key] is not None:
            if not isinstance(rec[key], str):
                r.err("supersedes", key, "holds one case ID (or null)")
                continue
            r.link(key, rec[key], ("case",))
            if rec[key] == rec.get("id"):
                r.err("link-self", key, "names the case itself")
    if proved and rec.get("status") == "hypothesis":
        r.err("proved", "status", "still a hypothesis after proving")
    if proved and rec.get("status") in ("proven", "could-not-trigger", "reader-only"):
        if not str(rec.get("producible_by") or "").startswith(PRODUCIBLE):
            r.err("proved", "producible_by", f"{rec['status']} without producible_by")


def lint_invariant(rec, ctx, r, done):
    live = r.live
    if id_kind(str(rec.get("id"))) != "invariant":
        r.err("id", "id", f"{rec.get('id')!r} is not an invariant ID <FS>-INV-<AREA>-<NNN>")
    for key in sorted(set(rec) - INV_FIELDS):
        r.err("field-unknown", key, "not a field of the invariant record (corpus-invariants)")
    if done and live:
        for key in ("area", "rule", "status", "confidence", "break", "expected"):
            if rec.get(key) in (None, "", [], {}):
                r.err("field-missing", key, "required on every live invariant")
    for key in ("area", "rule", "notes"):
        if key in rec and not isinstance(rec[key], str):
            r.err("field-type", key, "must be a string")
    if "status" in rec:
        r.vocab("status", rec["status"], STATUSES)
    if "confidence" in rec:
        r.vocab("confidence", rec["confidence"], CONFIDENCE)
    r.retirement(rec, "invariant")
    r.pointers(rec)
    r.open_field(rec)
    if "examples" in rec:
        r.strings("examples", rec["examples"])
    if "applies_to_cases" in rec:
        r.links("applies_to_cases", rec["applies_to_cases"], ("case",))
    brk = rec.get("break")
    if brk is not None and live:
        if not isinstance(brk, dict):
            r.err("break", "break", "must be an object {base, edits, checksum, also_breaks, how}")
        else:
            for key in sorted(set(brk) - {"base", "edits", "checksum", "also_breaks", "how"}):
                r.err("field-unknown", f"break.{key}", "not a break key")
            r.link("break.base", brk.get("base"), ("case",), allow_fresh=True)
            r.edits("break.edits", brk.get("edits"))
            for key in ("checksum", "how"):
                if key in brk and not isinstance(brk[key], str):
                    r.err("field-type", f"break.{key}", "must be a string")
            if done and not is_str(brk.get("checksum")):
                r.err("field-missing", "break.checksum", "say what happens to the structure's checksum")
            if "also_breaks" in brk:
                r.links("break.also_breaks", brk["also_breaks"], ("invariant",))
                if rec.get("id") in as_list(brk["also_breaks"]):
                    r.err("link-self", "break.also_breaks", "lists the invariant itself")
    exp = rec.get("expected")
    if exp is not None:
        if not isinstance(exp, dict):
            r.err("expected", "expected", "must be {reader: [...], checker: [...]}")
        else:
            for key in sorted(set(exp) - {"reader", "checker", "observed"}):
                r.err("field-unknown", f"expected.{key}", "not an expected key")
            if "observed" in exp and not isinstance(exp["observed"], dict):
                r.err("field-type", "expected.observed", "must be an object (Phase 2's observation)")
            for key, actions, extra in (("reader", READER, "depends_on"), ("checker", CHECKER, "problem")):
                entries = exp.get(key)
                if entries is None:
                    if key == "reader" and done and live:
                        r.err("field-missing", "expected.reader", "at least one reader entry is required")
                    continue
                if not isinstance(entries, list) or (key == "reader" and done and live and not entries):
                    r.err("expected", f"expected.{key}", "must be a list with at least one entry" if key == "reader" else "must be a list")
                    continue
                for i, entry in enumerate(entries):
                    w = f"expected.{key}[{i}]"
                    if not isinstance(entry, dict):
                        r.err("expected", w, "must be an object")
                        continue
                    allowed = {"action", extra, "path" if key == "reader" else "tool"}
                    for k in sorted(set(entry) - allowed):
                        r.err("field-unknown", f"{w}.{k}", f"not a {key} entry key")
                    r.vocab(f"{w}.action", entry.get("action"), actions)
                    if key == "reader" and "path" in entry:
                        r.vocab(f"{w}.path", entry["path"], PATHS)
                    if key == "checker" and not is_str(entry.get("tool")):
                        r.err("expected", f"{w}.tool", "missing: which checker")
                    if extra in entry and not isinstance(entry[extra], str):
                        r.err("field-type", f"{w}.{extra}", "must be a string")


def lint_recipe(rec, ctx, r, done):
    if id_kind(str(rec.get("id"))) != "recipe":
        r.err("id", "id", f"{rec.get('id')!r} is not a writer recipe ID <FS>-R-<NNN>")
    for key in sorted(set(rec) - RECIPE_FIELDS):
        r.err("field-unknown", key, "not a field of the writer recipe")
    if done and r.live:
        for key in ("what", "writer", "options", "pointers", "forms"):
            if key not in rec or rec[key] in (None, ""):
                r.err("field-missing", key, "required on every live recipe")
    for key in ("what", "notes"):
        if key in rec and not isinstance(rec[key], str):
            r.err("field-type", key, "must be a string")
    if "writer" in rec:
        r.writer_name("writer", rec["writer"])
    if "options" in rec and not isinstance(rec["options"], list):
        r.err("field-type", "options", "must be a list")
    if "status" in rec:
        r.vocab("status", rec["status"], STATUSES)
    if "confidence" in rec:
        r.vocab("confidence", rec["confidence"], CONFIDENCE)
    r.retirement(rec, "recipe")
    r.pointers(rec)
    if "forms" in rec:
        r.links("forms", rec["forms"], ("case",))


def lint_ledger(rec, ctx, r, done):
    if id_kind(str(rec.get("id"))) != "ledger":
        r.err("id", "id", f"{rec.get('id')!r} is not a ledger ID <FS>-V-<NNN>")
    for key in sorted(set(rec) - set(LEDGER_FIELDS)):
        r.err("field-unknown", key, "the ledger schema is fixed; anything else goes in notes")
    for key in LEDGER_FIELDS:
        if key not in rec:
            r.err("field-missing", key, "the ledger schema is fixed: every field is present")
    if "change_key" in rec and not is_str(rec["change_key"]):
        r.err("field-type", "change_key", "must be a non-empty string")
    if "notes" in rec and not isinstance(rec["notes"], str):
        r.err("field-type", "notes", "must be a string")
    if "cases" in rec:
        r.links("cases", rec["cases"], ("case",))
    if "recorded_as" in rec:
        r.vocab("recorded_as", rec["recorded_as"], RECORDED_AS)
    mig = rec.get("migration")
    if "migration" in rec and not (mig in ("none", "on-mount", "on-first-write") or (is_str(mig) and re.match(r"^explicit:\s*\S", mig))):
        r.err("vocab", "migration", f"{json.dumps(mig)[:40]} is not none, on-mount, on-first-write or 'explicit: <command>'")
    if "driver_needed" in rec and not is_str(rec["driver_needed"]):
        r.err("field-type", "driver_needed", "must be latest, none, or the release (era) of the older writer")
    if rec.get("recorded_as") == "none" and rec.get("driver_needed") not in (None, "none"):
        r.err("ledger", "driver_needed", "a row closed as recorded_as none has driver_needed none")
    if rec.get("recorded_as") == "older-driver" and rec.get("driver_needed") in ("none", "latest"):
        r.err("ledger", "driver_needed", "older-driver names the release (era) of the older writer")
    if "pointers" in rec:
        r.strings("pointers", rec["pointers"])
    r.pointers(rec)


def lint_records(path, kind, ctx, done, proved, fix, report):
    entries = read_jsonl(path, report)
    name = path.name
    seen, previous, records = {}, None, []
    for number, rec, raw in entries:
        if rec is None:
            continue
        rid = rec.get("id")
        r = Rec(report, name, number, rid if isinstance(rid, str) else "?", ctx, rec.get("status") not in ("retired", "not-relevant"))
        records.append((number, rec, r))
        if not is_str(rid):
            r.err("id", "id", "missing or not a string")
            continue
        if rid in seen:
            r.err("id-dup", "id", f"duplicate of line {seen[rid]}")
        seen.setdefault(rid, number)
        if previous is not None and rid < previous:
            r.err("sort", "id", f"out of order after {previous} (every catalog .jsonl is sorted by ID)")
        previous = rid if previous is None or rid > previous else previous
        if kind == "cases":
            lint_case(rec, ctx, r, done, proved)
        elif kind == "invariants":
            lint_invariant(rec, ctx, r, done)
        elif kind == "recipes":
            lint_recipe(rec, ctx, r, done)
        else:
            lint_ledger(rec, ctx, r, done)
    if kind == "cases":
        fixed = symmetry(records, ctx, fix)
        if fix and fixed:
            rewrite(path, entries, records)
            print(f"fixed {fixed} link(s) in {name}", file=sys.stderr)
    if kind == "ledger":
        ledger_rows(records, ctx, done)
    return len(records)


def symmetry(records, ctx, fix):
    """interacts_with and supersedes/superseded_by must be mirrored; with fix, add the missing side (never overwrite)."""
    byid = {rec["id"]: (rec, r) for _, rec, r in records if isinstance(rec.get("id"), str)}
    fixed = 0
    for _, rec, r in records:
        if rec.get("status") == "retired" or not isinstance(rec.get("id"), str):
            continue
        me = rec["id"]
        for other in as_list(rec.get("interacts_with")):
            if other not in byid or other == me or byid[other][0].get("status") == "retired":
                continue
            theirs = byid[other][0].get("interacts_with")
            if isinstance(theirs, list) and me in theirs:
                continue
            if fix and (theirs is None or isinstance(theirs, list)):
                byid[other][0]["interacts_with"] = sorted((theirs or []) + [me])
                fixed += 1
            else:
                r.err("symmetric", "interacts_with", f"{other} does not list {me} in interacts_with")
        for mine, back in (("supersedes", "superseded_by"), ("superseded_by", "supersedes")):
            for other in as_list(rec.get(mine)):
                if other not in byid or other == me:
                    continue
                theirs = byid[other][0].get(back)
                if me in as_list(theirs):
                    continue
                if fix and theirs is None:
                    byid[other][0][back] = me
                    fixed += 1
                else:
                    r.err("supersedes", mine, f"{other} has {back} {json.dumps(theirs)}, not {me}")
    return fixed


def rewrite(path, entries, records):
    changed = {number: rec for number, rec, _ in records}
    lines = read_text(path).split("\n")
    for number, rec, raw in entries:
        if rec is not None and json.dumps(rec, ensure_ascii=False) != json.dumps(json.loads(raw), ensure_ascii=False):
            lines[number - 1] = json.dumps(rec, ensure_ascii=False) + ("\r" if raw.endswith("\r") else "")
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text("\n".join(lines), encoding="utf-8", newline="")
    for attempt in range(10):
        try:
            os.replace(tmp, path)
            return
        except PermissionError:
            time.sleep(0.5)
    raise SystemExit(f"cannot replace {path}: still open in another process")


def ledger_rows(records, ctx, done):
    keys, named = {}, set()
    for number, rec, r in records:
        key = rec.get("change_key")
        if is_str(key):
            if key in keys:
                r.err("ledger", "change_key", f"same change point as line {keys[key]}: one row per change point")
            keys.setdefault(key, number)
        named.update(c for c in as_list(rec.get("cases")) if isinstance(c, str))
    if done and ctx.present.get("cases"):
        report = records[0][2].report if records else None
        for cid, case in sorted(ctx.recs["case"].items()):
            builds = [b for b in as_list(case.get("build")) if isinstance(b, dict)]
            past = case.get("superseded_by") or any(str(b.get("era")).startswith("older:") for b in builds)
            if past and case.get("status") != "retired" and cid not in named and report:
                report.add("ledger.jsonl", 0, cid, "ledger", "", "live past-form case is named in no ledger row")


def lint_tsv(path, kind, ctx, done, report):
    header, rows = read_tsv(path)
    name = path.name
    want = {"writers": ["writer", "option", "role", "era", "pointer"],
            "variation": ["object", "dimension", "class", "kind", "basis", "ids"]}.get(kind, ["list", "key", "cases", "not_relevant_reason"])
    if header != want:
        report.add(name, 1, "-", "tsv-header", "", f"header must be {' '.join(want)}, got {' '.join(header)}")
        return len(rows)
    seen, good = {}, []
    for number, cells in rows:
        if len(cells) != len(want):
            report.add(name, number, "-", "tsv-row", "", f"{len(cells)} column(s), expected {len(want)}")
            continue
        row = dict(zip(want, (c.strip() for c in cells)))
        key = tuple(row[k] for k in want[:3] if k != "cases") if kind != "writers" else (row["writer"], row["option"])
        r = Rec(report, name, number, "|".join(key), ctx, True)
        good.append((row, r))
        if key in seen:
            r.err("id-dup", "", f"duplicate of line {seen[key]}")
        seen.setdefault(key, number)
        if kind == "writers":
            for k in ("writer", "role", "era") + (("pointer",) if done else ()):
                if not row[k]:
                    r.err("field-missing", k, "empty")
            if row["role"]:
                r.vocab("role", row["role"], ROLES)
        elif kind == "variation":
            variation_row(row, r)
        else:
            ids = [i for i in re.split(r"[,;\s]+", row["cases"]) if i]
            if row["cases"] == "not-relevant":
                ids = []
                if not row["not_relevant_reason"]:
                    r.err("anchor-map", "not_relevant_reason", "not-relevant without a reason")
            elif not ids and not row["not_relevant_reason"] and done:
                r.err("anchor-map", "cases", "maps to no record and gives no reason")
            for i, v in enumerate(ids):
                r.link(f"cases[{i}]", v, ("invariant",) if kind == "invariant-map" else ("case", "invariant"))
    if kind == "variation":
        variation_table(good, name, ctx, done, report)
    return len(rows)


def variation_row(row, r):
    dim, kind = row["dimension"], row["kind"]
    for k in ("object", "dimension", "class", "kind"):
        if not row[k]:
            r.err("field-missing", k, "empty")
    if dim and dim != "members" and dim not in DIMENSIONS:
        r.err("vocab", "dimension", f"{dim!r} is not members or one of {', '.join(DIMENSIONS)}")
    if kind and kind not in VAR_KINDS:
        return r.err("vocab", "kind", f"{kind!r} is not one of {', '.join(VAR_KINDS)}")
    ids = [i for i in re.split(r"[,;\s]+", row["ids"]) if i]
    if dim == "members":
        if kind != "n/a" or ids:
            r.err("variation", "members", "a members row lists structs in class, with kind n/a and no ids")
    elif kind == "n/a":
        if not row["basis"] or row["basis"].lower().startswith("not considered"):
            r.err("variation", "basis", "n/a needs a reason in basis ('not considered' is not one)")
    else:
        if not ids:
            r.err("variation", "ids", "a class names a case or invariant: ids is empty")
        if not row["basis"]:
            r.err("variation", "basis", "say what defines the class: a pointer, a writer, or 'none: treated as corruption'")
    for i, v in enumerate(ids):
        r.link(f"ids[{i}]", v, VAR_KINDS.get(kind) or ("case", "invariant"))


def variation_table(good, name, ctx, done, report):
    """per object: every dimension slug has a row, one `typical:` class per dimension with classes; with done, the members cover
    the structs of the on-disk anchors exactly once"""
    objects = {}
    for row, r in good:
        objects.setdefault(row["object"], []).append(row)
    member_of = {}
    for obj, rows in sorted(objects.items()):
        for dim in DIMENSIONS:
            mine = [x for x in rows if x["dimension"] == dim]
            classes = [x for x in mine if x["kind"] != "n/a"]
            if not mine:
                report.add(name, 0, obj, "variation", dim, "no row for this dimension (classes, or n/a with a reason)")
            elif classes and sum(1 for x in classes if x["class"].startswith("typical:")) != 1:
                report.add(name, 0, obj, "variation", dim, "needs exactly one class starting 'typical:'")
        for x in rows:
            if x["dimension"] == "members":
                for st in (t.strip() for t in x["class"].split(",") if t.strip()):
                    member_of.setdefault(st, []).append(obj)
    if not done:
        return
    structs = struct_names(ctx.anchors_dir, report)
    for st in sorted(structs):
        objs = member_of.get(st, [])
        if len(objs) != 1:
            report.add(name, 0, st, "variation", "members", f"struct of the on-disk anchors is a member of {len(objs)} object(s)"
                       + (f": {', '.join(objs)}" if objs else "") + "; it belongs to exactly one")
    for st in sorted(set(member_of) - structs) if structs else []:
        report.add(name, 0, st, "variation", "members", "member is no struct of the on-disk anchors")


def struct_names(folder, report):
    """Groups of the on-disk anchor rows whose value is offset:size (struct fields, spec layout rows): the structures."""
    names = set()
    files = sorted(folder.glob("*.tsv")) if folder.is_dir() else []
    if not files:
        print(f"note: no on-disk anchor lists in {folder}; struct membership not checked", file=sys.stderr)
    for f in files:
        header, rows = read_tsv(f)
        if header[:3] != ["item", "group", "value"]:
            report.add(f.name, 1, "-", "tsv-header", "", "anchor list header must start item group value")
            continue
        names.update(c[1] for _, c in rows if len(c) > 2 and re.match(r"^b?[\d?]+:\d+", c[2]) and c[1])
    return names


def lint_sources(path, ctx, done, report):
    name = path.name
    try:
        data = json.loads(read_text(path))
    except json.JSONDecodeError as error:
        report.add(name, 1, "-", "json", "", f"not JSON ({error})")
        return 0
    authority = data.get("authority") if isinstance(data, dict) else None
    sources = data.get("sources") if isinstance(data, dict) else data
    r = Rec(report, name, 1, "sources", ctx, True)
    if not isinstance(sources, list):
        r.err("sources", "", "must be a list of sources (or an object with a 'sources' list)")
        return 0
    names = []
    for i, s in enumerate(sources):
        w = f"sources[{i}]"
        if not isinstance(s, dict):
            r.err("sources", w, "must be an object")
            continue
        if not is_str(s.get("name")):
            r.err("sources", w, "no name")
        else:
            names.append(s["name"])
            w = f"{s['name']}"
        r.vocab(f"{w}.kind", s.get("kind"), SOURCE_KINDS)
        if s.get("kind") == "git":
            for k in ("repo", "tag") + (("commit",) if done else ()):
                if not is_str(s.get(k)):
                    r.err("sources", f"{w}.{k}", "missing")
        if s.get("kind") in ("git", "archive", "document") and not (isinstance(s.get("paths"), list) and s["paths"]) \
                and not s.get("revisions"):
            r.err("sources", f"{w}.paths", "must be a non-empty list")
        for j, wr in enumerate(s.get("writers") or []):
            if not (isinstance(wr, dict) and is_str(wr.get("writer"))):
                r.err("sources", f"{w}.writers[{j}]", f"must be an object with writer and role, got {json.dumps(wr)[:50]}")
            else:
                r.vocab(f"{w}.writers[{j}].role", wr.get("role"), ROLES)
    if authority is None and done:
        r.err("sources", "authority", "sources.json names one authority and its class")
    elif authority is not None:
        aname = authority.get("name") if isinstance(authority, dict) else authority
        if aname not in names:
            r.err("sources", "authority", f"{aname!r} is not a source of this file")
        if isinstance(authority, dict):
            r.vocab("authority.class", authority.get("class"), AUTHORITY_CLASS)
    return len(sources)


def die(message):
    print(message, file=sys.stderr)
    sys.exit(2)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("files", nargs="+")
    ap.add_argument("--done", action="store_true")
    ap.add_argument("--proved", action="store_true")
    ap.add_argument("--fix-symmetric", action="store_true")
    ap.add_argument("--catalog")
    ap.add_argument("--anchors")
    ap.add_argument("--kind", choices=sorted(set(FILES.values())))
    a = ap.parse_args()
    done = a.done or a.proved
    report, total = Report(), 0
    for f in a.files:
        path = Path(f)
        kind = a.kind or FILES.get(path.name)
        if not kind:
            die(f"{f}: not a catalog file name; pass --kind")
        if not path.is_file():
            die(f"{f}: not found")
        folder = a.catalog or path.parent
        ctx = Ctx(folder, kind, path, done, a.anchors or Path(folder) / "anchors" / "on-disk")
        prefixes = Counter(i.split("-")[0] for k in KINDS.values() for i in ctx.recs[k])
        ctx.prefix = prefixes.most_common(1)[0][0] if prefixes else None
        try:
            if kind in KINDS:
                total += lint_records(path, kind, ctx, done, a.proved, a.fix_symmetric and kind == "cases", report)
            elif kind == "sources":
                total += lint_sources(path, ctx, done, report)
            else:
                total += lint_tsv(path, kind, ctx, done, report)
        except UnicodeDecodeError as error:
            die(f"{f}: not UTF-8 ({error})")
    report.emit()
    rules = Counter(item[3] for item in report.items)
    print(f"{total} record(s), {len(report.items)} problem(s)" + (": " + ", ".join(f"{k}={v}" for k, v in sorted(rules.items())) if rules else ""),
          file=sys.stderr)
    sys.exit(1 if report.items else 0)


if __name__ == "__main__":
    main()
