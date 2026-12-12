#!/usr/bin/env python3
"""Write catalog/vhdx/keys.tsv (record-format section 6): every option key the records spell in `requires`, `excludes`, `variants`
and a route's lists, with its tool, kind and a pointer from the recipe lists (.corpus-work/vhdx/lists/recipe/).

Usage: python tools/corpus/vhdx/make_keys.py catalog/vhdx
Keys without a recipe-list row get the pointer `unlisted` and are printed: the next run adds the row or renames the key.
"""
import csv
import json
import sys
from pathlib import Path


def used_keys(folder):
    keys = set()
    for name in ("cases.jsonl", "invariants.jsonl"):
        for line in (folder / name).read_text(encoding="utf-8").splitlines():
            rec = json.loads(line)
            b = rec.get("build") if "rule" not in rec else rec.get("break")
            routes = b if isinstance(b, list) else [b] if b else []
            for holder in [rec] + [r for r in routes if isinstance(r, dict)]:
                for k in ("requires", "excludes"):
                    keys |= {e["option"] for e in holder.get(k) or [] if "option" in e}
            keys |= {v["setting"] for v in rec.get("variants") or [] if "setting" in v and v["setting"] != "mount"}
    return keys


def recipe_rows(work):
    rows = []
    for f in sorted((work / "lists" / "recipe").glob("*.tsv")):
        with open(f, encoding="utf-8", newline="") as fh:
            rows += [(f.stem, r) for r in csv.DictReader(fh, delimiter="\t")]
    return rows


def main():
    folder = Path(sys.argv[1])
    work = folder.parent.parent / ".corpus-work" / "vhdx"
    rows = recipe_rows(work)
    out, missing = [], []
    for key in sorted(used_keys(folder)):
        tool, opt = key.split(":", 1)
        pointer = None
        for stem, r in rows:
            item, group = r["item"], r["group"]
            if item.lstrip("-") != opt.lstrip("-") and item != opt:
                continue
            if tool.lower() in group.lower().replace("hyper-v powershell ", "") or tool.lower() in group.lower() or (
                    tool == "qemu-img" and stem == "qemu-img"):
                pointer = r["ref"]
                break
        if not pointer and tool in ("CreateVirtualDisk", "MirrorVirtualDisk"):
            # API structure members and flag enums of virtdisk.h: the member name is the last word of the key
            want = opt.split(".")[-1]
            for stem, r in rows:
                if stem != "virtdisk-api":
                    continue
                if (opt == "Flags" and r["item"].startswith("CREATE_VIRTUAL_DISK_FLAG_")) or (
                        r["item"] == want and tool.replace("VirtualDisk", "").upper() in r["group"].upper().replace("_VIRTUAL_DISK", "")):
                    pointer = r["ref"]
                    break
        if not pointer:
            missing.append(key)
            pointer = "unlisted"
        out.append((key, tool, "option", pointer))
    with open(folder / "keys.tsv", "w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh, delimiter="\t", lineterminator="\n")
        w.writerow(["key", "tool", "kind", "pointer"])
        w.writerows(out)
    print(f"keys.tsv: {len(out)} keys, {len(missing)} without a recipe-list row" + (": " + ", ".join(missing) if missing else ""))


if __name__ == "__main__":
    main()
