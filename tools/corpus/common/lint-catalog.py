#!/usr/bin/env python3
"""Check a filesystem catalog file for records that are not definite.

Usage:
    python tools/corpus/common/lint-catalog.py catalog/<fs>/cases.jsonl [--done] [--proved]
    python tools/corpus/common/lint-catalog.py catalog/<fs>/invariants.jsonl [--done]

Needs only Python 3.8 or later. Exits 1 when anything is reported, so it can gate a merge or a phase.

Both files: hedged wording, "unknown" values, soft verdicts ("not traced", "convention-only", "unresolved"), missing citations,
citations without a quote or tag, negative claims ("never written", "no release ...") without a `searched` entry, and malformed
`incomplete` lists. Text inside quotation marks or backticks is ignored, so quoted documentation and identifiers are allowed.

Cases (conventions section 3): status values, retirement reason and `moved_to`, `since` and `written_by` (a list of ranges) on every
live case, version fields without a version-naming citation, machine-readable `requires` / `excludes`.

Invariants (corpus-invariants): `rule`, `break`, and what the official programs do (`driver` and `checker` entries with known
actions). The old strict/lenient fields (`class`, `expected`) and a `kernel` field (now `driver`) are reported: the corpus records
behaviour, not a reader policy, and the official driver is not always a kernel.

--done    end of a phase: every `incomplete` list must be empty. `observe` lists (closed drivers: claims only an observation of
          the official program can settle) are best effort and do not block it.
--proved  end of proving (Phase 2, implies --done): no case left in `hypothesis`, and every `proven`, `could-not-trigger` or
          `reader-only` case has `producible_by`.
"""
import json
import re
import sys

HEDGES = re.compile(
    r"\b(may|maybe|might|possibly|possible|likely|unlikely|probably|presumably|perhaps|seems?|appears? to|"
    r"unclear|uncertain|unsure|not sure|unknown|tbd|todo|to be determined|could be|"
    r"not traced|convention[- ]only|unresolved|no evidence|unverified)\b",
    re.IGNORECASE,
)
NEGATIVE = re.compile(
    r"\b(never written|never set|never writes|not found|no release|no driver|no writer|no tool|nothing writes|"
    r"does not exist|is absent from)\b",
    re.IGNORECASE,
)
QUOTED = re.compile(r"\"[^\"]*\"|'[^']*'|`[^`]*`|“[^”]*”|‘[^’]*’")
VERSIONED = re.compile(r"\bv?\d+\.\d+|\bcommit\b|\b[0-9a-f]{12,40}\b|release note", re.IGNORECASE)
PRODUCIBLE = ("latest-driver", "latest-tools-option", "older-driver", "format-tools-only", "none")
STATUSES = ("hypothesis", "reader-only", "proven", "could-not-trigger", "not-relevant", "retired")
RETIRED_REASONS = ("wrong", "duplicate", "out-of-scope", "moved-to-invariant")
DRIVER_ACTIONS = ("refuse-mount", "mount-ro-only", "error-on-access", "remount-ro", "warn-continue", "not-detected", "unobserved")
CHECKER_ACTIONS = ("fix-no-loss", "fix-discards-data", "report-only", "abort", "not-detected", "unobserved")
SKIP_TEXT = ("source", "searched", "quote")


def strings(value, path=""):
    if isinstance(value, str):
        yield path, value
    elif isinstance(value, dict):
        for key, item in value.items():
            yield from strings(item, f"{path}.{key}" if path else key)
    elif isinstance(value, list):
        for index, item in enumerate(value):
            yield from strings(item, f"{path}[{index}]")


def skip(path):
    head = re.split(r"[.\[]", path, maxsplit=1)[0]
    return (head in SKIP_TEXT or path.endswith(".quote") or ".source[" in path or path.startswith("incomplete")
            or path.startswith("observe"))


def lint_common(record, done):
    problems = []
    rid = record.get("id", "?")
    negative_claim = False
    for path, text in strings(record):
        if skip(path):
            continue
        if text.strip().lower() == "unknown":
            problems.append(f"{rid} {path}: 'unknown' as a value; record it as incomplete")
            continue
        bare = QUOTED.sub("", text)
        hit = HEDGES.search(bare)
        if hit:
            problems.append(f"{rid} {path}: '{hit.group(0)}': {text[:120]}")
        if NEGATIVE.search(bare):
            negative_claim = True
    if negative_claim and not record.get("searched"):
        problems.append(f"{rid}: negative claim without a 'searched' entry that shows it")
    for index, entry in enumerate(record.get("searched") or []):
        if not (isinstance(entry, dict) and all(entry.get(k) for k in ("pattern", "tree", "at", "paths", "result"))):
            problems.append(f"{rid} searched[{index}]: needs pattern, tree, at, paths and result")
    sources = record.get("source") or []
    if not sources:
        problems.append(f"{rid}: no citation")
    for index, entry in enumerate(sources):
        if not isinstance(entry, dict) or not entry.get("ref") or not entry.get("at"):
            problems.append(f"{rid} source[{index}]: needs ref and at")
        elif not entry.get("quote"):
            problems.append(f"{rid} source[{index}]: no quote, so the citation cannot be checked")
    incomplete = record.get("incomplete")
    if incomplete is None:
        problems.append(f"{rid}: no 'incomplete' list (use [] when finished)")
    elif not isinstance(incomplete, list) or not all(isinstance(e, dict) and e.get("field") and e.get("missing") for e in incomplete):
        problems.append(f"{rid} incomplete: each entry needs field and missing")
    elif done and incomplete:
        problems.append(f"{rid}: incomplete at the end of the phase: {json.dumps(incomplete)[:160]}")
    observe = record.get("observe")
    if observe is not None and not (isinstance(observe, list)
                                    and all(isinstance(e, dict) and e.get("field") and e.get("what") for e in observe)):
        problems.append(f"{rid} observe: each entry needs field and what")
    return problems


def lint_case(record, done, proved):
    problems = lint_common(record, done)
    rid = record.get("id", "?")
    status = record.get("status")
    live = status not in ("retired", "not-relevant")
    if status not in STATUSES:
        problems.append(f"{rid}: status {status!r} is not one of {', '.join(STATUSES)}")
    if status == "retired":
        reason = record.get("retired_reason")
        if reason not in RETIRED_REASONS:
            problems.append(f"{rid}: retired_reason {reason!r} is not one of {', '.join(RETIRED_REASONS)}")
        if reason in ("duplicate", "moved-to-invariant") and not record.get("moved_to"):
            problems.append(f"{rid}: retired as {reason} without moved_to")
    if status != "retired" and not record.get("since"):
        problems.append(f"{rid}: no 'since' (first release of an official writer, or '<= <cut-off>')")
    ranges = record.get("written_by")
    if live and status != "reader-only":
        if not isinstance(ranges, list) or not ranges:
            problems.append(f"{rid}: written_by must be a non-empty list of ranges")
        else:
            for index, entry in enumerate(ranges):
                if not (isinstance(entry, dict) and entry.get("from") and entry.get("writer") and "to" in entry):
                    problems.append(f"{rid} written_by[{index}]: needs from, to (null while still written) and writer")
    has_range = isinstance(ranges, list) and any(isinstance(e, dict) and (e.get("from") or e.get("to")) for e in ranges)
    if record.get("since") or has_range:
        if not VERSIONED.search(json.dumps(record.get("source", []))):
            problems.append(f"{rid}: version field filled but no citation names a version or commit")
    for field in ("requires", "excludes"):
        for entry in record.get(field) or []:
            if not (isinstance(entry, dict) and (("option" in entry and "value" in entry) or "mount" in entry or "case" in entry)):
                problems.append(f"{rid} {field}: not machine-readable: {json.dumps(entry)[:100]}")
    if proved and status == "hypothesis":
        problems.append(f"{rid}: still a hypothesis after proving")
    if proved and status in ("proven", "could-not-trigger", "reader-only"):
        if not str(record.get("producible_by") or "").startswith(PRODUCIBLE):
            problems.append(f"{rid}: {status} without producible_by")
    return problems


def lint_invariant(record, done):
    problems = lint_common(record, done)
    rid = record.get("id", "?")
    for old in ("class", "class_evidence", "expected", "kernel"):
        if old in record:
            problems.append(f"{rid}: '{old}' is obsolete; record what the driver and checker do instead")
    if not record.get("rule"):
        problems.append(f"{rid}: no rule")
    if not record.get("break"):
        problems.append(f"{rid}: no break")
    for field, actions in (("driver", DRIVER_ACTIONS), ("checker", CHECKER_ACTIONS)):
        entries = record.get(field)
        if not isinstance(entries, list) or not entries:
            problems.append(f"{rid}: '{field}' must list what the official {field} does")
            continue
        for index, entry in enumerate(entries):
            if not isinstance(entry, dict) or entry.get("action") not in actions:
                problems.append(f"{rid} {field}[{index}]: action must be one of {', '.join(actions)}")
            elif entry.get("action") == "unobserved":
                if not record.get("observe"):
                    problems.append(f"{rid} {field}[{index}]: unobserved without an 'observe' entry saying what to observe")
            elif entry.get("action") != "not-detected" and not entry.get("source"):
                problems.append(f"{rid} {field}[{index}]: no citation for the action")
            elif entry.get("action") == "not-detected" and not record.get("searched"):
                problems.append(f"{rid} {field}[{index}]: not-detected without a 'searched' entry")
    return problems


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    proved = "--proved" in sys.argv
    done = "--done" in sys.argv or proved
    if len(args) != 1:
        sys.exit(__doc__)
    problems = []
    counts = {"records": 0, "incomplete": 0}
    with open(args[0], encoding="utf-8") as handle:
        for number, line in enumerate(handle, 1):
            if not line.strip():
                continue
            try:
                record = json.loads(line)
            except json.JSONDecodeError as error:
                problems.append(f"line {number}: not JSON ({error})")
                continue
            counts["records"] += 1
            if record.get("incomplete"):
                counts["incomplete"] += 1
            if "rule" in record or "-INV-" in str(record.get("id", "")):
                problems.extend(lint_invariant(record, done))
            else:
                problems.extend(lint_case(record, done, proved))
    for problem in problems:
        print(problem)
    print(f"{counts['records']} record(s), {counts['incomplete']} with incomplete entries, {len(problems)} problem(s)",
          file=sys.stderr)
    sys.exit(1 if problems else 0)


if __name__ == "__main__":
    main()
