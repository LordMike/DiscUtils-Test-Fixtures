#!/usr/bin/env python3
"""Check a filesystem catalog for records that are not definite.

Usage:
    python lint-catalog.py catalog/<fs>/cases.jsonl [--proved]

Without --proved, reports hedged wording, "unknown" strings, missing citations and version fields filled without a
version-naming citation. With --proved (the end of proving, in Phase 2), also fails on any case still in status `hypothesis` and on
`proven` or `could-not-trigger` cases without `producible_by`.

Text inside single or double quotation marks is ignored when looking for hedges, so quoted documentation and tool
messages are allowed. Exits 1 when anything is reported.
"""
import json
import re
import sys

HEDGES = re.compile(
    r"\b(may|maybe|might|possibly|possible|likely|unlikely|probably|presumably|perhaps|seems?|appears? to|"
    r"unclear|uncertain|unsure|not sure|unknown|tbd|todo|to be determined|could be)\b",
    re.IGNORECASE,
)
QUOTED = re.compile(r"\"[^\"]*\"|'[^']*'|`[^`]*`|“[^”]*”|‘[^’]*’")
VERSIONED = re.compile(r"\bv?\d+\.\d+|\bcommit\b|\b[0-9a-f]{12,40}\b|release note", re.IGNORECASE)
PRODUCIBLE = ("latest-driver", "latest-tools-option", "older-driver", "format-tools-only", "none")


def strings(value, path=""):
    if isinstance(value, str):
        yield path, value
    elif isinstance(value, dict):
        for key, item in value.items():
            yield from strings(item, f"{path}.{key}" if path else key)
    elif isinstance(value, list):
        for index, item in enumerate(value):
            yield from strings(item, f"{path}[{index}]")


def lint(record, final):
    problems = []
    case = record.get("id", "?")
    for path, text in strings(record):
        if path.startswith("source"):
            continue
        if text.strip().lower() == "unknown":
            problems.append(f"{case} {path}: 'unknown' as a value; use null")
            continue
        hit = HEDGES.search(QUOTED.sub("", text))
        if hit:
            problems.append(f"{case} {path}: hedged wording '{hit.group(0)}': {text[:120]}")
    if not record.get("source"):
        problems.append(f"{case}: no citation")
    if record.get("since") or any((record.get("written_by") or {}).get(k) for k in ("from", "to")):
        cites = json.dumps(record.get("source", []))
        if not VERSIONED.search(cites):
            problems.append(f"{case}: version field filled but no citation names a version or commit")
    for field in ("requires", "excludes"):
        for entry in record.get(field) or []:
            if not (isinstance(entry, dict) and (("option" in entry and "value" in entry) or "mount" in entry or "case" in entry)):
                problems.append(f"{case} {field}: not machine-readable: {json.dumps(entry)[:100]}")
    status = record.get("status")
    if status not in ("retired", "not-relevant") and not record.get("since"):
        problems.append(f"{case}: no 'since' (the version that introduced it, or '<= <cut-off>')")
    if final and status == "hypothesis":
        problems.append(f"{case}: still a hypothesis after proving")
    if final and status in ("proven", "could-not-trigger"):
        producible = str(record.get("producible_by") or "")
        if not producible.startswith(PRODUCIBLE):
            problems.append(f"{case}: {status} without producible_by")
    return problems


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    final = "--proved" in sys.argv
    if len(args) != 1:
        sys.exit(__doc__)
    problems = []
    with open(args[0], encoding="utf-8") as handle:
        for number, line in enumerate(handle, 1):
            if not line.strip():
                continue
            try:
                record = json.loads(line)
            except json.JSONDecodeError as error:
                problems.append(f"line {number}: not JSON ({error})")
                continue
            problems.extend(lint(record, final))
    for problem in problems:
        print(problem)
    print(f"{len(problems)} problem(s)", file=sys.stderr)
    sys.exit(1 if problems else 0)


if __name__ == "__main__":
    main()
