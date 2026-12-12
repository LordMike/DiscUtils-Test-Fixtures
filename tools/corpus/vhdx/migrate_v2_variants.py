#!/usr/bin/env python3
"""Record-format version 2 migration for VHDX: `variants` in the machine-readable shape (section 6).

Usage: python tools/corpus/vhdx/migrate_v2_variants.py catalog/vhdx [--apply]

A variant `{"setting": <prose name>, "values": [...]}` becomes `{"setting": "<tool>:<option>", "values": [...]}` where a New-VHD,
Convert-VHD or Optimize-VHD option chooses it (sizes in MB become bytes, one token each), and `{"prose": <name>, "values": [...]}`
for everything else (a property no single option chooses: disk type is the switch pair -Dynamic / -Fixed, a header slot, a
corruption choice). Prints one line.
"""
import json
import re
import sys
from pathlib import Path

MB = re.compile(r"^(\d+) MB$")


def block_bytes(values):
    if all(MB.match(v) for v in values):
        return [str(int(MB.match(v).group(1)) * 1048576) for v in values]
    return None


def map_variant(rec_id, v):
    name, values = v["setting"], v["values"]
    low = name.lower()
    if low.startswith("logical sector size") and "paired" not in low and "of " not in low.replace("logical sector size", "", 1)[:4]:
        return {"setting": "New-VHD:-LogicalSectorSizeBytes", "values": values}
    if low == "logicalsectorsize":
        return {"setting": "New-VHD:-LogicalSectorSizeBytes", "values": values}
    if low in ("physical sector size", "physical sector size of the child"):
        return {"setting": "New-VHD:-PhysicalSectorSizeBytes", "values": values}
    if low.startswith("block size") and "order" not in low or low in ("blocksize", "payload block size (blocksize)"):
        key = "Convert-VHD:-BlockSizeBytes" if rec_id.startswith("VHDX-CONVERT") else "New-VHD:-BlockSizeBytes"
        converted = block_bytes(values)
        if converted:
            return {"setting": key, "values": converted}
    if low == "compact mode":
        return {"setting": "Optimize-VHD:-Mode", "values": values}
    if rec_id == "VHDX-CONVERT-005" and low == "disk type":
        return {"setting": "Convert-VHD:-VHDType", "values": values}
    return {"prose": name, "values": values}


def main():
    folder = Path(sys.argv[1])
    apply = "--apply" in sys.argv
    mapped = prose = 0
    out = []
    for line in (folder / "cases.jsonl").read_text(encoding="utf-8").splitlines():
        rec = json.loads(line)
        new = []
        for v in rec.get("variants") or []:
            if "setting" in v and ":" not in v["setting"] and v["setting"] != "mount":
                v = map_variant(rec["id"], v)
                if "setting" in v:
                    mapped += 1
                else:
                    prose += 1
            new.append(v)
        if "variants" in rec:
            rec["variants"] = new
        out.append(json.dumps(rec, ensure_ascii=False))
    if apply:
        (folder / "cases.jsonl").write_text("\n".join(out) + "\n", encoding="utf-8", newline="\n")
    print(f"variants: {mapped} to a setting, {prose} to prose{'' if apply else ' [dry run]'}")


if __name__ == "__main__":
    main()
