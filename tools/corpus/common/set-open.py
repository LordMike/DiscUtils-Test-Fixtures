#!/usr/bin/env python3
"""Add `open` entries to records by script: disputes left after the one re-review (kind dispute), questions for the user (kind user).

Usage:
    python tools/corpus/common/set-open.py RECORDS.jsonl [MORE.jsonl ...] --questions Q.tsv --kind dispute|user --unit UNIT [--out F]

Q.tsv has one `ID<TAB>question` per line (the --disputes-file of `driver.py done`, or the orchestrator's questions). Each question
becomes `{"question", "kind", "unit"}` appended to the record's `open` list, unless the same question is already there. Every ID must
be in one of the record files. The files are rewritten in place (sorted by ID, through a temporary file and a replace), or, with one
input file, written to --out (the dispute unit's out.jsonl). Exit 1 on an unknown ID, 2 on bad input. Python 3.9+, stdlib only.
"""
import argparse
import json
import os
import sys
import time
from pathlib import Path


def write(path, recs):
    tmp = Path(str(path) + ".tmp")
    tmp.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in sorted(recs, key=lambda r: r["id"])),
                   encoding="utf-8", newline="\n")
    for _ in range(50):
        try:
            os.replace(tmp, path)
            return
        except PermissionError:
            time.sleep(0.1)
    raise SystemExit(f"error: cannot replace {path}: still open in another process")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("files", nargs="+")
    ap.add_argument("--questions", required=True)
    ap.add_argument("--kind", required=True, choices=["dispute", "user"])
    ap.add_argument("--unit", required=True)
    ap.add_argument("--out")
    a = ap.parse_args()
    if a.out and len(a.files) != 1:
        print("error: --out takes one input file", file=sys.stderr)
        return 2
    questions = []
    for n, line in enumerate(Path(a.questions).read_text(encoding="utf-8").splitlines(), 1):
        if line.strip():
            rid, _, q = line.partition("\t")
            if not rid.strip() or not q.strip():
                print(f"error: {a.questions}:{n}: needs ID<TAB>question", file=sys.stderr)
                return 2
            questions.append((rid.strip(), q.strip()))
    files = {}
    for f in a.files:
        try:
            files[f] = [json.loads(l) for l in Path(f).read_text(encoding="utf-8").splitlines() if l.strip()]
        except (OSError, json.JSONDecodeError) as e:
            print(f"error: {f}: {e}", file=sys.stderr)
            return 2
    where = {r.get("id"): r for recs in files.values() for r in recs}
    unknown = sorted({rid for rid, _ in questions if rid not in where})
    if unknown:
        print(f"error: not in {', '.join(a.files)}: {', '.join(unknown)}", file=sys.stderr)
        return 1
    added = 0
    for rid, q in questions:
        entry = {"question": q, "kind": a.kind, "unit": a.unit}
        lst = where[rid].setdefault("open", [])
        if not any(isinstance(e, dict) and e.get("question") == q for e in lst):
            lst.append(entry)
            added += 1
    for f, recs in files.items():
        write(a.out or f, recs)
    print(f"{added} open entr{'y' if added == 1 else 'ies'} added to {len({r for r, _ in questions})} record(s)", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
