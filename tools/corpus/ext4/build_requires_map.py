#!/usr/bin/env python3
"""build_requires_map.py: map every free-text `requires` / `excludes` string of the ext4 catalog to normalised entries.

Reads catalog/ext4/cases.jsonl, finds the distinct string entries, and writes
catalog/ext4/work/global/requires-map.json:

    {"<string>": {"entries": [<entry>, ...], "trigger": "<text to append to the case's trigger>" | null}}

Entry forms (conventions section 3): {"option": "<tool>:<option>", "value": "<value>"} with the option key as an `item` of
anchors/tool-options.tsv, {"mount": "<option>"} with the option as in anchors/mount-options.tsv, {"case": "<CASE-ID>"}.
A string is parsed by the patterns below; strings no pattern fits are listed in OVERRIDES (decided by reading the cases that
use them).  Text that is not an option (a size, a group count, a kernel configuration) goes to `trigger`.  The script fails
when a string is neither parsed nor overridden, and checks every option key against the anchor lists.

Usage: python build_requires_map.py [--apply]   (without --apply: print the map and the problems, write nothing)
"""
import argparse
import csv
import json
import os
import re
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
CAT = os.path.join(ROOT, "catalog", "ext4")
OUT = os.path.join(CAT, "work", "global", "requires-map.json")

FEATURES = set("""64bit bigalloc casefold dir_index dir_nlink ea_inode encrypt ext_attr extent extra_isize fast_commit filetype
flex_bg has_journal huge_file inline_data journal_dev large_dir large_file meta_bg metadata_csum metadata_csum_seed mmp orphan_file
project quota resize_inode sparse_super sparse_super2 stable_inodes uninit_bg verity""".split())
FEATURE_ALIAS = {"extents": "extent", "journal": "has_journal"}
CASE = re.compile(r"EXT4-[A-Z0-9]+-\d{3}")
DROP_NOTES = {"the mke2fs default", "second variant", "optional"}  # remarks that carry no condition


def load_items():
    tool = set()
    with open(os.path.join(CAT, "anchors", "tool-options.tsv"), encoding="utf8") as f:
        for r in csv.reader(f, delimiter="\t", quoting=csv.QUOTE_NONE):
            tool.add(r[0])
    mount = set()
    with open(os.path.join(CAT, "anchors", "mount-options.tsv"), encoding="utf8") as f:
        for r in csv.reader(f, delimiter="\t", quoting=csv.QUOTE_NONE):
            if r[0].startswith("mount:"):
                mount.add(r[0][len("mount:"):])
    return tool, mount


def opt(key, value):
    return {"option": key, "value": value}


def feat_entries(tool, lst):
    out = []
    for f in lst.split(","):
        f = f.strip()
        neg = f.startswith("^")
        name = f.lstrip("^")
        name = FEATURE_ALIAS.get(name, name)
        if name not in FEATURES:
            return None
        out.append(opt(tool + ":-O", ("^" if neg else "") + name))
    return out


def parse_cmd(s, tool):
    """Parse '-O a,b -b 1024 -E x=y ...' after the tool name.  Returns (entries, leftover) or None."""
    entries = []
    rest = s.strip()
    while rest:
        m = re.match(r"(-[A-Za-z])\s+([^\s]+)\s*", rest)
        if not m:
            break
        flag, val = m.group(1), m.group(2)
        if "<" in val or val.endswith("...") or "/" in val and flag != "-l":
            return None
        if flag == "-O":
            e = feat_entries(tool, val)
            if e is None:
                return None
            entries += e
        elif flag == "-E":
            for part in val.split(","):
                k, _, v = part.partition("=")
                key = "%s:-E %s" % (tool, k)
                entries.append(opt(key, v if v else None))
        else:
            entries.append(opt("%s:%s" % (tool, flag), val))
        rest = rest[m.end():]
    if not entries:
        return None
    return entries, rest.strip()


def generic(s):
    """Return {"entries": [...], "trigger": ...} for the clear patterns, or None."""
    t = s.strip()
    if CASE.fullmatch(t):
        return {"entries": [{"case": t}], "trigger": None}
    note = None
    m = re.match(r"^(.*?)\s*\(([^()]*)\)\s*$", t)
    core = t
    if m and not CASE.search(t.split("(")[0]):
        core, note = m.group(1).strip(), m.group(2).strip()
    if note in DROP_NOTES:
        note = None
    notes = [note] if note else []
    # mount options
    m = re.fullmatch(r"mount -o (\S+)", core)
    if m:
        ents = []
        for part in m.group(1).split(","):
            k, _, v = part.partition("=")
            ents.append({"mount": k})
            if v:
                notes.append("mount option %s=%s" % (k, v))
        return {"entries": ents, "trigger": "; ".join(notes) or None}
    # mke2fs / tune2fs command lines
    m = re.match(r"^(mkfs|mke2fs|tune2fs)\s+(.*)$", core)
    if m:
        tool = "tune2fs" if m.group(1) == "tune2fs" else "mke2fs"
        body = m.group(2)
        if " then " in body or " or " in body or " and " in body:
            return None
        r = parse_cmd(body, tool)
        if r is None:
            return None
        ents, left = r
        if left:
            notes.insert(0, left)
        return {"entries": ents, "trigger": "; ".join(notes) or None}
    m = re.match(r"^(-[OE])\s+(.*)$", core)  # '-O dir_index', '-E orphan_file_size=1024'
    if m:
        r = parse_cmd(core, "mke2fs")
        if r and not r[1]:
            return {"entries": r[0], "trigger": "; ".join(notes) or None}
        return None
    # bare feature names
    neg = core.startswith("^")
    name = core.lstrip("^")
    name = FEATURE_ALIAS.get(name, name)
    if name in FEATURES:
        return {"entries": [opt("mke2fs:-O", ("^" if neg else "") + name)], "trigger": "; ".join(notes) or None}
    m = re.fullmatch(r"no ([a-z_0-9]+)", core)
    if m and FEATURE_ALIAS.get(m.group(1), m.group(1)) in FEATURES:
        return {"entries": [opt("mke2fs:-O", "^" + FEATURE_ALIAS.get(m.group(1), m.group(1)))], "trigger": "; ".join(notes) or None}
    m = re.fullmatch(r"blocksize=(\d+)", core)
    if m:
        return {"entries": [opt("mke2fs:-b", m.group(1))], "trigger": "; ".join(notes) or None}
    m = re.fullmatch(r"inode_size=(\d+)", core)
    if m:
        return {"entries": [opt("mke2fs:-I", m.group(1))], "trigger": "; ".join(notes) or None}
    m = re.fullmatch(r"(blocksize|inode_size)(>=)(\d+)", core)
    if m:
        return {"entries": [opt("mke2fs:-b" if m.group(1) == "blocksize" else "mke2fs:-I", ">=" + m.group(3))],
                "trigger": "; ".join(notes) or None}
    return None


# Strings no pattern fits: decided by reading the cases that use them.  An entry list may be empty (condition only).
T = "mke2fs"
OVERRIDES = {
    "mkfs -O (any feature)": ([], "mke2fs -O with any feature"),
    "mkfs -O 64bit with image > 2^32 blocks": ([opt("mke2fs:-O", "64bit")], "image larger than 2^32 blocks"),
    "mkfs -O ^resize_inode,flex_bg (no meta_bg)": ([opt("mke2fs:-O", "^resize_inode"), opt("mke2fs:-O", "flex_bg"), opt("mke2fs:-O", "^meta_bg")], None),
    "mkfs -O resize_inode -E resize=<blocks>": ([opt("mke2fs:-O", "resize_inode"), opt("mke2fs:-E resize", None)], "resize value in blocks"),
    "extents feature": ([opt("mke2fs:-O", "extent")], None),
    "mkfs -O bigalloc (second variant)": ([opt("mke2fs:-O", "bigalloc")], None),
    "mkfs -O metadata_csum or tune2fs -O metadata_csum on a full block": ([], "mke2fs -O metadata_csum, or tune2fs -O metadata_csum on a full block"),
    "mkfs -O metadata_csum then debugfs feature uninit_bg": ([opt("mke2fs:-O", "metadata_csum")], "then debugfs: feature uninit_bg"),
    "mkfs -O ^dir_index then tune2fs -O dir_index": ([opt("mke2fs:-O", "^dir_index")], "then tune2fs -O dir_index"),
    "mkfs -O ^filetype then tune2fs -O filetype": ([opt("mke2fs:-O", "^filetype")], "then tune2fs -O filetype"),
    "mkfs -O has_journal,^fast_commit then tune2fs -O fast_commit": ([opt("mke2fs:-O", "has_journal"), opt("mke2fs:-O", "^fast_commit")], "then tune2fs -O fast_commit"),
    "mkfs -O project first, then tune2fs -O ^project": ([opt("mke2fs:-O", "project")], "then tune2fs -O ^project"),
    "mkfs -O uninit_bg (or metadata_csum)": ([], "mke2fs -O uninit_bg or metadata_csum"),
    "mkfs -O uninit_bg or metadata_csum": ([], "mke2fs -O uninit_bg or metadata_csum"),
    "uninit_bg or metadata_csum": ([], "uninit_bg or metadata_csum"),
    "mkfs -O resize_inode,flex_bg,sparse_super; mounted; grown past the current GDT block capacity": (
        [opt("mke2fs:-O", "resize_inode"), opt("mke2fs:-O", "flex_bg"), opt("mke2fs:-O", "sparse_super")],
        "mounted; grown past the current GDT block capacity"),
    "mkfs -O meta_bg,^resize_inode (with env MKE2FS_FIRST_META_BG=1)": (
        [opt("mke2fs:-O", "meta_bg"), opt("mke2fs:-O", "^resize_inode")], "environment MKE2FS_FIRST_META_BG=1"),
    "mkfs -T ext4 -g 256 -O 64bit on a large enough image that GDT+reserved > 192 blocks per group": (
        [opt("mke2fs:-T", "ext4"), opt("mke2fs:-g", "256"), opt("mke2fs:-O", "64bit")],
        "image large enough that GDT plus reserved GDT blocks exceed 192 blocks per group"),
    "mkfs -N 100 (tiny) and -i 4096 -b 4096 (maximum 32768 per group)": (
        [opt("mke2fs:-N", "100"), opt("mke2fs:-i", "4096"), opt("mke2fs:-b", "4096")],
        "two images: -N 100 (tiny) and -i 4096 -b 4096 (maximum 32768 inodes per group)"),
    "mkfs -N huge or -i small": ([], "mke2fs -N with a large inode count, or -i with a small bytes-per-inode ratio"),
    "mkfs -b 1024 -l <file with 20 entries>": ([opt("mke2fs:-b", "1024"), opt("mke2fs:-l", None)], "-l file with 20 entries"),
    "mkfs -b 1024 -l <file with 300 entries>": ([opt("mke2fs:-b", "1024"), opt("mke2fs:-l", None)], "-l file with 300 entries"),
    "mkfs -l <badblocks file listing <= 12 blocks inside the data area>": ([opt("mke2fs:-l", None)], "-l file listing at most 12 blocks inside the data area"),
    "mkfs -l <file naming the block of group 1's backup descriptor>": ([opt("mke2fs:-l", None)], "-l file naming the block of group 1's backup descriptor"),
    "mkfs -O bigalloc,extents -l <file>": ([opt("mke2fs:-O", "bigalloc"), opt("mke2fs:-O", "extent"), opt("mke2fs:-l", None)], "-l bad blocks file"),
    "mkfs -E offset=<bytes, multiple of block size>": ([opt("mke2fs:-E offset", None)], "offset in bytes, a multiple of the block size"),
    "mke2fs -E root_selinux=... (optional)": ([opt("mke2fs:-E root_selinux", None)], "root_selinux value of the case's choice"),
    "mkfs -E lazy_itable_init=1 (default on modern kernels) vs lazy_itable_init=0": (
        [opt("mke2fs:-E lazy_itable_init", None)], "two images: lazy_itable_init=1 and lazy_itable_init=0"),
    "mkfs -E lazy_itable_init=1": ([opt("mke2fs:-E lazy_itable_init", "1")], None),
    "mkfs -b 1024/2048/4096 (default group size)": ([opt("mke2fs:-b", None)], "block size 1024, 2048 or 4096 (default group size)"),
    "mkfs -b 65536 (also 8192, 16384, 32768)": ([opt("mke2fs:-b", "65536")], "also block sizes 8192, 16384, 32768"),
    "mkfs -b 8192 (or 16384, 32768)": ([opt("mke2fs:-b", "8192")], "or block sizes 16384, 32768"),
    "mkfs -b 1024 -O 64bit -E desc_size=1024": ([opt("mke2fs:-b", "1024"), opt("mke2fs:-O", "64bit"), opt("mke2fs:-E desc_size", "1024")], None),
    "mkfs -g 1000 (multiple of 8, 256 <= n <= 8*blocksize)": ([opt("mke2fs:-g", "1000")], "group size a multiple of 8 with 256 <= n <= 8 * blocksize"),
    "mkfs -g 1000 -b 1024, or -b 65536": ([opt("mke2fs:-g", "1000")], "block size 1024, or 65536"),
    "mkfs -b 1024 -O resize_inode (cap 256) on any size": ([opt("mke2fs:-b", "1024"), opt("mke2fs:-O", "resize_inode")], "reserved GDT cap of 256 blocks, any image size"),
    "mkfs -b 4096 (quota block 1 KiB is smaller than the fs block)": ([opt("mke2fs:-b", "4096")], "quota block size 1 KiB is smaller than the filesystem block"),
    "mkfs -b 4096 -i 4096 (32768 inodes per 128 MiB group)": ([opt("mke2fs:-b", "4096"), opt("mke2fs:-i", "4096")], "32768 inodes per 128 MiB group"),
    "mkfs -C 16384 (cluster size > blocksize)": ([opt("mke2fs:-C", "16384")], "cluster size larger than the block size"),
    "mkfs -J (journal)": ([opt("mke2fs:-J", None)], None),
    "mkfs -t ext3, populate, then tune2fs -O extent, then add more files": ([opt("mke2fs:-t", "ext3")], "populate, then tune2fs -O extent, then add more files"),
    "mkfs without has_journal then tune2fs -j while mounted": ([opt("mke2fs:-O", "^has_journal")], "then tune2fs -j while mounted"),
    "mkfs without the extents feature (-t ext2, -t ext3 or -O ^extent)": ([opt("mke2fs:-O", "^extent")], None),
    "mkfs -o hurd": ([opt("mke2fs:-o", "hurd")], None),
    "mkfs -t ext2": ([opt("mke2fs:-t", "ext2")], None),
    "mkfs -t ext3": ([opt("mke2fs:-t", "ext3")], None),
    "mkfs -I 128": ([opt("mke2fs:-I", "128")], None),
    "mkfs -E revision=0": ([opt("mke2fs:-E revision", "0")], None),
    "mke2fs -E encoding_flags=strict": ([opt("mke2fs:-E encoding_flags", "strict")], None),
    "-E orphan_file_size >= 2 blocks": ([opt("mke2fs:-E orphan_file_size", None)], "orphan file of at least 2 blocks"),
    "-E orphan_file_size=1024": ([opt("mke2fs:-E orphan_file_size", "1024")], None),
    "tune2fs -E hash_alg": ([opt("tune2fs:-E hash_alg", None)], None),
    "tune2fs -E hash_alg=legacy": ([opt("tune2fs:-E hash_alg", "legacy")], None),
    "tune2fs -E hash_alg=tea": ([opt("tune2fs:-E hash_alg", "tea")], None),
    "tune2fs -O ^dir_index": ([opt("tune2fs:-O", "^dir_index")], None),
    "tune2fs -O quota": ([opt("tune2fs:-O", "quota")], None),
    "mount -o usrjquota=aquota.user,jqfmt=vfsv0": ([{"mount": "usrjquota"}, {"mount": "jqfmt"}], "mount options usrjquota=aquota.user,jqfmt=vfsv0"),
    "mount -o usrjquota=aquota.user,jqfmt=vfsv1": ([{"mount": "usrjquota"}, {"mount": "jqfmt"}], "mount options usrjquota=aquota.user,jqfmt=vfsv1"),
    "mount -o jqfmt=vfsold": ([{"mount": "jqfmt"}], "mount option jqfmt=vfsold"),
    "mount -o data=journal": ([{"mount": "data"}], "mount option data=journal"),
    "data=journal or a debugfs-written block": ([], "mount -o data=journal, or a debugfs-written block"),
    "journal": ([opt("mke2fs:-O", "has_journal")], None),
    "journal optional": ([], "journal optional"),
    "resize_inode with reserved GDT blocks": ([opt("mke2fs:-O", "resize_inode")], "with reserved GDT blocks"),
    "64bit (descriptor >= 64 bytes) and a group counter above 65535": ([opt("mke2fs:-O", "64bit")], "descriptor size 64 bytes or more and a group count above 65535"),
    "extents (for -b)": ([opt("mke2fs:-O", "extent")], "for -b"),
    "extents feature enabled (mkfs -O extent)": ([opt("mke2fs:-O", "extent")], None),
    "filesystem with more than 2^32 blocks (mkfs -O 64bit,extent)": ([opt("mke2fs:-O", "64bit"), opt("mke2fs:-O", "extent")], "more than 2^32 blocks"),
    "extent-mapped file": ([opt("mke2fs:-O", "extent")], "extent-mapped file"),
    "bigalloc": ([opt("mke2fs:-O", "bigalloc")], None),
    "casefold directory": ([], "casefold directory"),
    "fs created without quota feature, with /aquota.user present": ([opt("mke2fs:-O", "^quota")], "/aquota.user present"),
    "quota feature absent": ([opt("mke2fs:-O", "^quota")], None),
    "^quota (3 and 4 are used with quota; owned by the integrity area)": ([opt("mke2fs:-O", "^quota")], "quota inode numbers 3 and 4 are used when the feature is on; owned by the integrity area"),
    "^resize_inode or exhausted reserved GDT": ([], "mke2fs -O ^resize_inode, or exhausted reserved GDT blocks"),
    "non-flex_bg": ([opt("mke2fs:-O", "^flex_bg")], None),
    "no extents flag on inode 7": ([], "no extents flag on inode 7"),
    "backups, meta_bg or flex_bg": ([], "backup descriptors, meta_bg or flex_bg"),
    "groups with no backup SB": ([], "groups with no backup superblock"),
    "-O large_file (the mke2fs default)": ([opt("mke2fs:-O", "large_file")], None),
    "blocksize=1024 and 4096 (two images)": ([], "two images: block size 1024 and 4096"),
    "blocksize=1024 (1023-byte target) or blocksize=4096 (4095 = PATH_MAX-1)": ([], "block size 1024 (1023-byte target) or 4096 (4095 = PATH_MAX-1)"),
    "blocksize=1024 or 4096": ([], "block size 1024 or 4096"),
    "blocksize=1024 for a 1 MiB journal": ([opt("mke2fs:-b", "1024")], "1 MiB journal"),
    "blocksize=1024 recommended": ([], "block size 1024 recommended"),
    "blocksize=1024 recommended for speed": ([], "block size 1024 recommended for speed"),
    "blocksize=4096 (page size)": ([opt("mke2fs:-b", "4096")], "page size"),
    "inode_size=128 or full ibody": ([], "inode size 128, or an inode body with no room left"),
    "inode_size>=256 for the extra-isize variant": ([opt("mke2fs:-I", ">=256")], "extra-isize variant"),
    "inodes_per_group < 8*blocksize (the normal case)": ([], "inodes per group below 8 * block size"),
    "separate journal device image made with mke2fs -O journal_dev": ([opt("mke2fs:-O", "journal_dev")], "separate journal device image"),
    "inline_data set by debugfs": ([], "inline_data feature set by debugfs"),
    "mkfs -O has_journal,^fast_commit": ([opt("mke2fs:-O", "has_journal"), opt("mke2fs:-O", "^fast_commit")], None),
    "mkfs -O dir_nlink,dir_index": ([opt("mke2fs:-O", "dir_nlink"), opt("mke2fs:-O", "dir_index")], None),
    "mkfs -O bigalloc,extents -b 4096 -C 536870912 (cluster 512 MiB)": ([opt("mke2fs:-O", "bigalloc"), opt("mke2fs:-O", "extent"), opt("mke2fs:-b", "4096"), opt("mke2fs:-C", "536870912")], "cluster size 512 MiB"),
    "mkfs -O flex_bg -G 4 (and -G 256 on a fs with fewer than 256 groups)": ([opt("mke2fs:-O", "flex_bg"), opt("mke2fs:-G", "4")], "also -G 256 on a filesystem with fewer than 256 groups"),
}
# free-text conditions that name no option: appended to `trigger`
CONDITIONS = {
    "64bit": None, "^64bit": None, "dir_index": None, "sparse_super": None, "flex_bg": None, "meta_bg": None, "metadata_csum": None,
    "resize_inode": None, "uninit_bg": None, "extents": None, "sparse_super2": None, "^meta_bg": None, "^resize_inode": None,
    "^sparse_super": None, "extents feature": None,
}


def build(strings, tool_items, mount_items):
    out, problems = {}, []
    for s in sorted(strings):
        if s in OVERRIDES:
            ents, trig = OVERRIDES[s]
            res = {"entries": ents, "trigger": trig}
        else:
            res = generic(s)
            if res is None:
                res = {"entries": [], "trigger": s}  # a condition that is not an option
                res["condition_only"] = True
        for e in res["entries"]:
            if "option" in e and e["option"] not in tool_items:
                problems.append("%r: option key %r is not in tool-options.tsv" % (s, e["option"]))
            if "mount" in e and e["mount"] not in mount_items:
                problems.append("%r: mount option %r is not in mount-options.tsv" % (s, e["mount"]))
        out[s] = res
    return out, problems


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--apply", action="store_true")
    a = ap.parse_args()
    tool_items, mount_items = load_items()
    strings = set()
    for l in open(os.path.join(CAT, "cases.jsonl"), encoding="utf8"):
        c = json.loads(l)
        for k in ("requires", "excludes"):
            for e in c.get(k) or []:
                if isinstance(e, str):
                    strings.add(e)
    m, problems = build(strings, tool_items, mount_items)
    for p in problems:
        print("PROBLEM", p)
    cond = [s for s, r in m.items() if r.get("condition_only")]
    print("strings %d, with entries %d, condition-only %d, problems %d" % (len(m), sum(1 for r in m.values() if r["entries"]), len(cond), len(problems)))
    if a.apply:
        os.makedirs(os.path.dirname(OUT), exist_ok=True)
        with open(OUT, "w", encoding="utf8", newline="\n") as f:
            json.dump(m, f, indent=1, ensure_ascii=False, sort_keys=True)
            f.write("\n")
        print("wrote", OUT)
    else:
        for s, r in sorted(m.items()):
            print(("COND " if r.get("condition_only") else "     ") + repr(s) + " -> " + json.dumps(r["entries"]) + " | " + repr(r["trigger"]))
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
