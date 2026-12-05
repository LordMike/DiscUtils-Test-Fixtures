#!/usr/bin/env python3
"""Check packets for the invariants check step (corpus-invariants step 4).

    python tools/corpus/ext4/invariants/make_check_packets.py [--invariants catalog/ext4/invariants.jsonl]
                                                              [--out-dir catalog/ext4/work/invariants/check-packets]

Writes one file per area, <AREA>.jsonl, with one line per invariant:
    {"id", "sites": [<class_evidence and checker refs>], "break_target": "<structure and field names the break modifies>"}
The packet carries no rule text, class, expected behaviour or examples. `break_target` is built from the `break.how` text of the
invariant by keeping only structure names and field names (debugfs field arguments, identifiers with an underscore, backticked
names); none of the sentence is copied. When neither is found it is "unspecified: see sites".
Prints the packet count per area and the total.
"""
import argparse
import json
import re
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]

STRUCTS = [  # (regex, name); all matches are listed, in this order
    (r"\bprimary superblock\b|\bset_super_value\b|\bssv\b|\bs_[a-z_]+\b|\bsuperblock\b", "superblock"),
    (r"backup superblock", "backup superblock"),
    (r"\bset_bg\b|group descriptor|\bbg_[a-z_]+\b", "group descriptor"),
    (r"block bitmap", "block bitmap"),
    (r"inode bitmap", "inode bitmap"),
    (r"inode table", "inode table"),
    (r"\bset_inode_field\b|\bsif\b|\bi_block\b|\binode\b", "inode"),
    (r"extent (header|tree|node)|\beh_[a-z]+\b|\bee_[a-z]+\b|\bei_[a-z]+\b|\bet_checksum\b", "extent tree"),
    (r"indirect block|block map", "block map"),
    (r"dx_root|dx_node|htree|indexed dir|\bdx_[a-z]+\b|\binfo_length\b|\bindirect_levels\b", "htree index"),
    (r"directory|dir block|\brec_len\b|\bname_len\b|\bbmap\b", "directory block"),
    (r"xattr|\be_[a-z_]+\b|\bh_checksum\b|\bea_set\b|EA inode|\bfile_acl\b", "extended attribute"),
    (r"journal|\bjnl_[a-z_]+\b|\bh_magic\b|\bh_chksum\b|commit block|\bs_first\b", "journal"),
    (r"fast commit|\bFC area\b|HEAD tag|\bfc_[a-z]+\b", "fast commit area"),
    (r"orphan", "orphan list or file"),
    (r"quota", "quota file"),
    (r"fscrypt|encrypt|\bcontext\b|ciphertext|master_key", "fscrypt context or ciphertext"),
    (r"verity|descriptor byte|root_hash|merkle|trailer", "fs-verity metadata"),
    (r"inline|system\.data|i_block area", "inline data"),
    (r"\bMMP\b|mmp_[a-z]+", "MMP block"),
    (r"lost\+found", "lost+found"),
]
CMD_FIELD = [  # debugfs commands whose field argument is the target
    re.compile(r"\b(?:set_super_value|ssv)\s+([a-z_]+(?:\[[A-Za-z0-9_]+\])?)"),
    re.compile(r"\bset_bg\s+\S+\s+([a-z_]+)"),
    re.compile(r"\b(?:set_inode_field|sif)\s+(?:<[^>]*>|\S+)\s+([a-z_]+(?:\[[A-Za-z0-9_]+\])?)"),
]
STOP = {"with", "dumpe2fs", "on", "to", "a", "the", "set_super_value", "set_inode_field", "set_bg", "zap_block", "ea_set", "debugfs", "byte_edit", "metadata_csum", "uninit_bg",
        "dir_index", "inline_data", "huge_file", "large_file", "ea_inode", "orphan_file", "stable_inodes", "ext_attr", "imagic_inodes",
        "has_journal", "flex_bg", "casefold", "encrypt", "verity", "mmp", "quota", "project", "bigalloc", "extra_isize", "64bit",
        "ro_compat", "round_up", "in_the", "of_the"}
IDENT = re.compile(r"\b(?:[a-z]{1,4}_[a-z0-9_]+|[a-z]+_[a-z0-9_]+)\b")


def target(how):
    h = re.sub(r"<[^>]*>", " ", how)
    fields = []
    for rx in CMD_FIELD:
        fields += rx.findall(h)
    fields += re.findall(r"`([A-Za-z_][A-Za-z0-9_.]*)`", h)          # backticked names
    for t in IDENT.findall(h):                                        # identifiers with an underscore
        if t not in STOP and t not in fields:
            fields.append(t)
    fields = [f for f in dict.fromkeys(fields) if f not in STOP and f not in ("debugfs",)]
    # a field named with a feature-flag word is a feature bit of s_feature_*, keep it only if it is a real field token
    structs = [n for rx, n in STRUCTS if re.search(rx, how, re.I)]
    structs = list(dict.fromkeys(structs))
    if not fields and not structs:
        return "unspecified: see sites"
    out = []
    if structs:
        out.append("structure: " + ", ".join(structs))
    if fields:
        out.append("fields: " + ", ".join(fields))
    return "; ".join(out)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--invariants", default=str(ROOT / "catalog/ext4/invariants.jsonl"))
    ap.add_argument("--out-dir", default=str(ROOT / "catalog/ext4/work/invariants/check-packets"))
    a = ap.parse_args()
    inv = [json.loads(l) for l in Path(a.invariants).read_text(encoding="utf-8").splitlines() if l.strip()]
    out = Path(a.out_dir)
    out.mkdir(parents=True, exist_ok=True)
    byarea = {}
    for x in inv:
        byarea.setdefault(x["id"].split("-")[2], []).append(x)
    cnt = Counter()
    for area, xs in sorted(byarea.items()):
        with open(out / f"{area}.jsonl", "w", encoding="utf-8", newline="\n") as f:
            for x in sorted(xs, key=lambda r: r["id"]):
                p = {"id": x["id"], "sites": list(x.get("class_evidence", [])) + list(x.get("checker", [])),
                     "break_target": target(x["break"]["how"])}
                f.write(json.dumps(p, ensure_ascii=False) + "\n")
                cnt[area] += 1
    for k, v in sorted(cnt.items()):
        print(f"{k}\t{v}")
    print(f"total\t{sum(cnt.values())}")
    if sum(cnt.values()) != len(inv):
        sys.exit(1)


if __name__ == "__main__":
    main()
