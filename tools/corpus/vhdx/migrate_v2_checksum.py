#!/usr/bin/env python3
"""Record-format version 2 migration for VHDX: normalise `checksum` on every field-edit route and break element (section 5).

Usage: python tools/corpus/vhdx/migrate_v2_checksum.py catalog/vhdx [--apply]

A missing or prose `checksum` becomes one of recompute, leave-stale, none:
- a prose value that starts with one of the three words (or "no checksum") keeps that word; the prose moves to `how`;
- a missing value where no edited structure carries a checksum (BAT, metadata, parent locator, sector bitmap, file identifier
  contents, payload) is `none`, with a sentence added to `how`;
- everything else (a header, region table or log entry among the edited structures with no value stated) is listed in
  checksum-unresolved.tsv for a fix unit.
Rewrites the files as JSON lines in the existing key order. Prints one line.
"""
import json
import re
import sys
from pathlib import Path

CSUM = re.compile(r"^(?:header (?:\d|slot|section)|region table(?: \d| copy| header)?$|log (?:entry|sequence|header)|file header)", re.I)
NONE_ONLY = re.compile(r"^(?:BAT|metadata|parent locator|sector bitmap|file identifier|payload|block)", re.I)


def classify(value):
    v = value.strip().lower()
    for word in ("recompute", "leave-stale"):
        if v.startswith(word):
            return word
    if v.startswith("none") or v.startswith("no checksum"):
        return "none"
    return None


def routes(rec):
    b = rec.get("break") if "rule" in rec else rec.get("build")
    return b if isinstance(b, list) else [b] if b else []


def main():
    folder = Path(sys.argv[1])
    apply = "--apply" in sys.argv
    changed = unresolved = 0
    rows = []
    for name in ("cases.jsonl", "invariants.jsonl"):
        out = []
        for line in (folder / name).read_text(encoding="utf-8").splitlines():
            rec = json.loads(line)
            for rt in routes(rec):
                if not isinstance(rt, dict) or "edits" not in rt or rt.get("by", "field-edit") != "field-edit":
                    continue
                ck = rt.get("checksum")
                if ck in ("recompute", "leave-stale", "none"):
                    continue
                if isinstance(ck, str) and ck.strip():
                    word = classify(ck)
                    if word:
                        rt["how"] = (rt.get("how", "") + " Checksum: " + ck.strip()).strip()
                        rt["checksum"] = word
                        changed += 1
                        continue
                structs = [str(e.get("structure", "")) for e in rt["edits"]]
                if not any(CSUM.search(s) for s in structs):
                    rt["checksum"] = "none"
                    why = ck.strip() if isinstance(ck, str) and ck.strip() else "none; the edited structure carries no checksum."
                    rt["how"] = (rt.get("how", "") + " Checksum: " + why).strip()
                    changed += 1
                else:
                    unresolved += 1
                    rows.append("\t".join([rec["id"], str(ck)[:80].replace("\t", " "), "; ".join(s[:50] for s in structs)]))
            out.append(json.dumps(rec, ensure_ascii=False, separators=(", ", ": ")) if False else json.dumps(rec, ensure_ascii=False))
        if apply:
            (folder.parent.parent / ".corpus-work" / "vhdx" / "v2").mkdir(parents=True, exist_ok=True)
            (folder / name).write_text("\n".join(out) + "\n", encoding="utf-8")
    (folder.parent.parent / ".corpus-work" / "vhdx" / "v2" / "checksum-unresolved.tsv").write_text("\n".join(rows) + "\n", encoding="utf-8")
    print(f"checksum: {changed} set, {unresolved} unresolved (checksum-unresolved.tsv){'' if apply else ' [dry run]'}")


if __name__ == "__main__":
    main()
