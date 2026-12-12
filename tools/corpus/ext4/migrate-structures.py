#!/usr/bin/env python3
"""Make each edit's `structure` start with a locator of catalog/ext4/locators.tsv (record-format section 5, SI-091).

Usage:
    python tools/corpus/ext4/migrate-structures.py catalog/ext4/cases.jsonl catalog/ext4/invariants.jsonl [--check]

Mechanical rewrites of the name part only; the rest of the text stays:
  - a leading `old ` or `new ` is dropped;
  - `name.field...` becomes `name` (the field is the edit's own `field`);
  - `name:` becomes `name `.
Structures that still start with no locator are left for the fix pass (the lint lists them). Prints one line of counts.
"""
import argparse
import json
import re
import sys
from collections import Counter

PREFIX = [("ext4_extent_idx, ", "ext4_extent_idx "), ("inserted tag, ext4_fc_add_range.fc_ex", "ext4_fc_add_range fc_ex"),
          ("fc area block, ", "fc area block "), ("jbd2 journal_superblock_t", "journal_superblock_t"),
          ("journal_block_tag_t, ", "journal_block_tag_t "), ("same entry", "ext4_xattr_entry same entry"),
          ("first in-inode entry of", "ext4_xattr_entry first in-inode entry of"), ("group descriptors", "ext4_group_desc (group descriptors)"),
          ("root directory block", "directory block (root)"), ("descriptor block", "journal descriptor block"),
          ("journal commit block", "commit_header (journal commit block)"), ("revoke block", "jbd2_journal_revoke_header_t (revoke block)"),
          ("same block", "xattr block same block"), ("journaled data block", "journal block journaled data block"),
          ("image block", "block image block"), ("orphan file logical block", "orphan file block logical block"),
          ("verity descriptor size trailer:", "verity descriptor size trailer"), ("fsverity_descriptor, ", "fsverity_descriptor ")]
RULES = [(re.compile(r"^(?:old|new) "), ""), (re.compile(r"^([A-Za-z_][A-Za-z0-9_]*)\.[A-Za-z_][A-Za-z0-9_.]*"), r"\1"),
         (re.compile(r"^([A-Za-z_][A-Za-z0-9_]*):\s*"), r"\1 ")]


def fix_edits(b, counts):
    ch = False
    for e in b.get("edits") or []:
        s = e.get("structure")
        if not isinstance(s, str):
            continue
        new = s
        for old, rep in PREFIX:
            if new.startswith(old):
                new = rep + new[len(old):]
                break
        for rx, rep in RULES:
            new = rx.sub(rep, new, count=1)
        if new != s:
            e["structure"] = new
            counts["structure"] += 1
            ch = True
    return ch


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("files", nargs="+")
    ap.add_argument("--check", action="store_true")
    args = ap.parse_args()
    counts = Counter()
    for path in args.files:
        out, changed = [], 0
        with open(path, encoding="utf-8", newline="") as f:
            lines = f.read().split("\n")
        for line in lines:
            if line.strip():
                r = json.loads(line)
                ch = False
                for key in ("build", "break"):
                    v = r.get(key)
                    for b in (v if isinstance(v, list) else [v]):
                        if isinstance(b, dict):
                            ch |= fix_edits(b, counts)
                if ch:
                    changed += 1
                    line = json.dumps(r, ensure_ascii=False)
            out.append(line)
        if changed and not args.check:
            with open(path, "w", encoding="utf-8", newline="") as f:
                f.write("\n".join(out))
        counts["records:" + path.rsplit("/", 1)[-1]] = changed
    print(" ".join(f"{k}={v}" for k, v in counts.items()))


if __name__ == "__main__":
    sys.exit(main())
