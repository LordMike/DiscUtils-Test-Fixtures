#!/usr/bin/env python3
"""Record-format version 2 migration for VHDX: the `requires` token rules (section 6).

Usage: python tools/corpus/vhdx/migrate_v2_requires.py catalog/vhdx [--apply]
       (run lint-catalog.py on cases.jsonl first: the base-in-requires lines of its report say which entries go)

- A `{"case": <base>}` entry that names the route's own field-edit base is removed (the effective lists come from the base).
- `CreateVirtualDisk:CREATE_VIRTUAL_DISK_FLAG_<X>` (value `set`) is a create-time setting: it becomes
  `CreateVirtualDisk:Flags` with the flag name as the value.
- `SetVirtualDiskInformation:SET_VIRTUAL_DISK_INFO_<X>` is a later call on the disk, an action (record-format section 6): the entry is
  removed; the route's `how` and `options` already name the call.
Prints one line.
"""
import json
import re
import sys
from pathlib import Path

LINE = re.compile(r"^cases\.jsonl:\d+ (\S+): (?:build\[(\d+)\]\.)?requires\[(\d+)\]: names ")
FLAG = re.compile(r"^CreateVirtualDisk:(CREATE_VIRTUAL_DISK_FLAG_\w+)$")
INFO = re.compile(r"^SetVirtualDiskInformation:SET_VIRTUAL_DISK_INFO_\w+$")


def main():
    folder = Path(sys.argv[1])
    apply = "--apply" in sys.argv
    work = folder.parent.parent / ".corpus-work" / "vhdx"
    drop = {}
    for line in (work / "lint-report.txt").read_text(encoding="utf-8").splitlines():
        m = LINE.match(line)
        if m:
            drop.setdefault((m.group(1), None if m.group(2) is None else int(m.group(2))), []).append(int(m.group(3)))
    removed = renamed = 0
    out = []
    for line in (folder / "cases.jsonl").read_text(encoding="utf-8").splitlines():
        rec = json.loads(line)
        routes = rec["build"] if isinstance(rec["build"], list) else [rec["build"]]
        holders = [(None, rec)] + [(i, r) for i, r in enumerate(routes)]
        for idx, holder in holders:
            for key in ("requires", "excludes"):
                entries = holder.get(key)
                if not entries:
                    continue
                keep = []
                for i, e in enumerate(entries):
                    if key == "requires" and i in drop.get((rec["id"], idx), []):
                        removed += 1
                        continue
                    opt = e.get("option", "")
                    m = FLAG.match(opt)
                    if m:
                        e = {"option": "CreateVirtualDisk:Flags", "value": m.group(1)}
                        renamed += 1
                    elif INFO.match(opt):
                        removed += 1
                        continue
                    keep.append(e)
                holder[key] = keep
        out.append(json.dumps(rec, ensure_ascii=False))
    if apply:
        (folder / "cases.jsonl").write_text("\n".join(out) + "\n", encoding="utf-8", newline="\n")
    print(f"requires: {removed} entries removed, {renamed} renamed{'' if apply else ' [dry run]'}")


if __name__ == "__main__":
    main()
