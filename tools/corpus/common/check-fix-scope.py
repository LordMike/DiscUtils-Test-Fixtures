#!/usr/bin/env python3
"""Fix-scope gate (SI-056): a fix unit may change only the records, or the claims, on its fix list.

Usage:
    python tools/corpus/common/check-fix-scope.py --fix-list <list> --before <before.jsonl> --after <after.jsonl> [--changed-out <file>]

Fix list: one entry per line, `#` comments and blank lines ignored.
    <ID>                      the whole record may change (and may be retired)
    <ID><TAB><path>           only that claim: a field path such as `since`, `written_by[1].from`, `driver[0].action`, `notes`;
                              a path covers everything below it (`written_by` covers `written_by[1].from`)
    +<ID>                     a new record with this ID may be added (a fix that splits a record)
Records are matched by `id`. A change is any field whose value differs (compared recursively; list items by position), a record
added, or a record removed. Prints `OUT-OF-SCOPE <ID> <path>: <what>` for each change the list does not allow and `UNTOUCHED <ID>`
(on stderr, information only) for listed records the fix did not change. --changed-out writes `<ID><TAB><path>` for every allowed
change: the claims that go to the one re-review (driver.py uses it). Exit 1 on any out-of-scope change, 2 on bad input, else 0.
Python 3.9+, stdlib only.
"""
import argparse
import json
import sys


def load(path):
    out = {}
    with open(path, encoding="utf-8") as fh:
        for n, line in enumerate(fh, 1):
            if not line.strip():
                continue
            try:
                r = json.loads(line)
            except json.JSONDecodeError as e:
                raise SystemExit(f"error: {path}:{n}: not JSON ({e})")
            if "id" not in r:
                raise SystemExit(f"error: {path}:{n}: record without id")
            if r["id"] in out:
                raise SystemExit(f"error: {path}:{n}: id {r['id']} twice")
            out[r["id"]] = r
    return out


def diff(a, b, path=""):
    """paths whose values differ"""
    if isinstance(a, dict) and isinstance(b, dict):
        out = []
        for k in sorted(set(a) | set(b), key=str):
            p = f"{path}.{k}" if path else k
            if k not in a or k not in b:
                out.append(p)
            else:
                out += diff(a[k], b[k], p)
        return out
    if isinstance(a, list) and isinstance(b, list):
        out = []
        for i in range(max(len(a), len(b))):
            p = f"{path}[{i}]"
            if i >= len(a) or i >= len(b):
                out.append(p)
            else:
                out += diff(a[i], b[i], p)
        return out
    return [] if a == b else [path or "(record)"]


def covers(allowed, path):
    return any(path == p or path.startswith(p + ".") or path.startswith(p + "[") for p in allowed)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--fix-list", required=True)
    ap.add_argument("--before", required=True)
    ap.add_argument("--after", required=True)
    ap.add_argument("--changed-out")
    a = ap.parse_args()
    whole, claims, new = set(), {}, set()
    with open(a.fix_list, encoding="utf-8") as fh:
        for line in fh:
            line = line.split("#", 1)[0].rstrip()
            if not line.strip():
                continue
            parts = line.strip().split("\t")
            rid = parts[0].strip()
            if rid.startswith("+"):
                new.add(rid[1:])
            elif len(parts) == 1:
                whole.add(rid)
            else:
                claims.setdefault(rid, set()).add(parts[1].strip())
    if not (whole or claims or new):
        print("error: empty fix list", file=sys.stderr)
        return 2
    before, after = load(a.before), load(a.after)
    bad, changed = [], []
    for rid in sorted(set(before) | set(after)):
        if rid not in after:
            if rid in whole:
                changed.append((rid, "(record)"))
            else:
                bad.append(f"OUT-OF-SCOPE {rid} (record): removed")
            continue
        if rid not in before:
            if rid in new or rid in whole:
                changed.append((rid, "(record)"))
            else:
                bad.append(f"OUT-OF-SCOPE {rid} (record): added")
            continue
        for p in diff(before[rid], after[rid]):
            if rid in whole or covers(claims.get(rid, ()), p):
                changed.append((rid, p))
            else:
                bad.append(f"OUT-OF-SCOPE {rid} {p}: changed")
    touched = {r for r, _ in changed}
    for rid in sorted((whole | set(claims) | new) - touched):
        print(f"UNTOUCHED {rid}", file=sys.stderr)
    for line in bad:
        print(line)
    if a.changed_out:
        with open(a.changed_out, "w", encoding="utf-8", newline="\n") as fh:
            fh.write("".join(f"{r}\t{p}\n" for r, p in changed))
    print(f"{len(changed)} allowed change(s) in {len(touched)} record(s), {len(bad)} out of scope", file=sys.stderr)
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
