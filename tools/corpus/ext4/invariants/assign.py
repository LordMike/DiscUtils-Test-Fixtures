#!/usr/bin/env python3
"""Assign every row of the five ext4 invariant source lists to exactly one invariant area.

Inputs : catalog/ext4/invariants/{problem-codes,kernel-checks,kernel-validators,checksums,tests}.tsv
Outputs: catalog/ext4/work/invariants/assign.tsv      list, item, area, rule, areas
         catalog/ext4/work/invariants/assign.log.md   per-area counts
`areas` equals `area` except for tests, which may carry a second area (comma separated, primary first).
Rules are ordered regex tables; the first match wins. Rows no rule places go to OVERRIDES (item -> (area, reason)).
Exit status 1 if any row has no area.
"""
import csv, os, re, sys
from collections import Counter, defaultdict

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..", ".."))
INV = os.path.join(ROOT, "catalog", "ext4", "invariants")
OUT = os.path.join(ROOT, "catalog", "ext4", "work", "invariants")
AREAS = ["SUPER", "GROUPS", "INODE", "EXTENTS", "DIR", "HTREE", "INLINE", "XATTR",
         "JOURNAL", "FASTCOMMIT", "ORPHAN", "QUOTA", "CRYPT", "VERITY"]


def read(name):
    # tests.tsv has a free-text final column ("unmatched") that can hold raw binary and newlines (expected
    # output of image-dumping tests), so a row is a physical line that starts with "tests/"; other lines
    # continue the previous row's last column. Fields are split on tabs only (no CSV quoting, no NULs issue).
    with open(os.path.join(INV, name), "rb") as f:
        text = f.read().decode("utf-8", errors="replace")
    lines = text.split(chr(10))
    h = lines[0].rstrip(chr(13)).split(chr(9))
    rows = []
    for ln in lines[1:]:
        if name == "tests.tsv" and not ln.startswith("tests/"):
            continue
        if not ln.strip():
            continue
        parts = ln.rstrip(chr(13)).split(chr(9), len(h) - 1)
        rows.append(dict(zip(h, parts + [""] * (len(h) - len(parts)))))
    return rows


# ---------------------------------------------------------------- problem codes
# Ordered; first match on the code name wins.
PC_RULES = [
    (r"^PR_\d+_ORPHAN_|^PR_6_ORPHAN_|ORPHAN_LIST_REFUGEES", "ORPHAN", "orphan list / orphan file"),
    (r"CRYPT|ENCODED_NAME_X", "CRYPT", "encryption"),
    (r"QUOTA", "QUOTA", "quota inode or quota file"),
    (r"CASEFOLD|BAD_ENCODED_NAME", "HTREE", "casefold (HTREE area covers CASEFOLD)"),
    (r"INLINE|SPECIAL_EXTENTS_IDATA|CLEAR_EXTENT_FOR_INLINE|CLEAR_INLINE_DATA", "INLINE", "inline data"),
    (r"^PR_(0|1|2|3|3A)_.*(HTREE|SIPHASH)|^PR_3A_|DIRHASH_HINT|^PR_2_LEAF_NODE_ONLY_CSUM", "HTREE", "htree / dx directory"),
    (r"^PR_2_HTREE_|^PR_2_UNEXPECTED_HTREE", "HTREE", "htree / dx directory"),
    (r"JOURNAL|JNL|^PR_6_RECREATE", "JOURNAL", "journal"),
    (r"MMP|RESIZE_INODE|RESERVED_GDT|RESIZE", "SUPER", "MMP / resize inode (SUPER area covers MMP, RESIZE)"),
    (r"^PR_1_(EA_|ATTR_|EXTATTR|READ_EA|BAD_EA|INODE_EA|ALLOCATE_REFCOUNT)|ADJ_EA_REFCOUNT|^PR_4_EA_INODE|EA_INODE_DIR_LINK|FILE_ACL", "XATTR", "extended attributes / EA inode / acl block"),
    (r"^PR_1_EXTRA_ISIZE", "INODE", "i_extra_isize"),
    (r"^PR_1_(MISALIGNED_CLUSTER|NO_BIGALLOC)", "GROUPS", "bigalloc cluster rule (GROUPS covers BIGALLOC)"),
    (r"^PR_1_BADBLOCKS_IN_BADBLOCKS|^PR_1_TOO_MANY_BAD", "INODE", "bad blocks inode (special inode)"),
    (r"^PR_1_(BB_|IB_|ITABLE_|BBINODE|BAD_PRIMARY|BAD_SUPERBLOCK|BAD_GROUP_DESC|RELOC_|CRITICAL_METADATA|ALLOCATE_[IB]BITMAP)", "GROUPS", "group metadata location / relocation"),
    (r"^PR_1B?_ALLOCATE_IBITMAP", "GROUPS", "inode bitmap allocation"),
    (r"EXTENT|^PR_1E_|UNINIT_DBLOCK|COLLAPSE_DBLOCK|CONVERT_SUBCLUSTER", "EXTENTS", "extent tree"),
    (r"^PR_1[BCD]_|ILLEGAL_BLOCK_NUM|BLOCK_OVERLAPS_METADATA|INODE_BLOCK_LATCH|INODE_BBLOCK_LATCH|DUP_BLOCKS_PREENSTOP", "EXTENTS", "block mapping and duplicate block claims (EXTENTS covers BLOCKMAP)"),
    (r"^PR_1_(ROOT_|RESERVED_BAD_MODE|ZERO_LENGTH_DIR|TOOBIG_DIR)", "INODE", "special inode / inode size"),
    (r"^PR_1_(FS_REV_LEVEL|TREAT_AS_DIRECTORY)", "SUPER", "revision level"),
    (r"^PR_1_(BB_FS_BLOCK)", "GROUPS", "bad block in fs block"),
    (r"^PR_1_", "INODE", "pass 1 inode scan checks"),
    (r"^PR_2_(BAD_CHAR_DEV|BAD_BLOCK_DEV|BAD_FIFO|BAD_SOCKET|FADDR_ZERO|FRAG_ZERO|FSIZE_ZERO|DIR_SIZE_HIGH_ZERO|BLOCKS_HI_ZERO|FEATURE_LARGE_FILES|BAD_MODE)", "INODE", "inode field or special file mode"),
    (r"^PR_2_INOREF_BG_INO_UNINIT", "GROUPS", "inode referenced in an uninitialised group"),
    (r"^PR_2_|^PR_3_(?!ALLOCATE_IBITMAP)", "DIR", "directory entries, connectivity (DIR covers NAMES, SYMLINK)"),
    (r"^PR_3_ALLOCATE_IBITMAP", "GROUPS", "inode bitmap allocation"),
    (r"^PR_4_", "INODE", "link counts (INODE covers LINKS)"),
    (r"^PR_5_", "GROUPS", "pass 5 bitmaps and counts"),
    (r"^PR_6_(UPDATE|WRITE)_QUOTAS", "QUOTA", "quota update"),
    (r"^PR_6_SET_BG_CHECKSUM", "GROUPS", "group descriptor checksum"),
    (r"^PR_6_", "SUPER", "final flush"),
    (r"^PR_0_(BB|IB|ITABLE)_NOT_GROUP|^PR_0_GDT|^PR_0_BB_UNINIT|CHECK_DESC|FREE_(INODE|BLOCK)_COUNT", "GROUPS", "group descriptors and counts"),
    (r"^PR_0_", "SUPER", "superblock checks"),
]

PC_OVERRIDES = {
}


def area_for_code(code):
    if code in PC_OVERRIDES:
        return PC_OVERRIDES[code][0], "override: " + PC_OVERRIDES[code][1]
    for rx, area, why in PC_RULES:
        if re.search(rx, code):
            return area, "code " + rx + " -> " + why
    return None, ""


# ---------------------------------------------------------------- kernel sites
# (file regex, function regex or None) -> area. First match wins.
KF_RULES = [
    (r"^fs/jbd2/", None, "JOURNAL", "jbd2"),
    (r"^fs/ext4/ext4_jbd2\.c", None, "JOURNAL", "ext4 journal glue"),
    (r"^fs/ext4/fast_commit\.c", None, "FASTCOMMIT", "fast_commit.c"),
    (r"^fs/ext4/extents\.c", r"replay", "FASTCOMMIT", "extents.c replay helper used by fast commit"),
    (r"^fs/ext4/extents(_status)?\.c|^fs/ext4/indirect\.c|^fs/ext4/move_extent\.c", None, "EXTENTS", "extents / indirect block map"),
    (r"^fs/ext4/xattr\.c|^fs/ext4/acl\.c", None, "XATTR", "xattr.c / acl.c"),
    (r"^fs/ext4/inline\.c", None, "INLINE", "inline.c"),
    (r"^fs/ext4/verity\.c", None, "VERITY", "verity.c"),
    (r"^fs/crypto/|^fs/ext4/crypto\.c", None, "CRYPT", "fscrypt"),
    (r"^fs/ext4/symlink\.c", r"encrypted", "CRYPT", "encrypted symlink"),
    (r"^fs/ext4/symlink\.c", None, "DIR", "symlink (DIR covers SYMLINK)"),
    (r"^fs/ext4/orphan\.c", None, "ORPHAN", "orphan.c"),
    (r"^fs/ext4/ialloc\.c", r"orphan", "ORPHAN", "orphan list read"),
    (r"^fs/ext4/(ialloc|balloc|mballoc|fsmap)\.c", None, "GROUPS", "allocators and bitmaps"),
    (r"^fs/ext4/block_validity\.c", r"check_blockref", "EXTENTS", "indirect block reference check (BLOCKMAP)"),
    (r"^fs/ext4/block_validity\.c", None, "GROUPS", "system zone of metadata blocks"),
    (r"^fs/ext4/(mmp|resize)\.c", None, "SUPER", "mmp / resize"),
    (r"^fs/ext4/hash\.c", None, "HTREE", "directory hash"),
    (r"^fs/ext4/namei\.c", r"dx_|dx$|do_split|make_indexed_dir|check_dx_root|htree", "HTREE", "namei.c dx/htree function"),
    (r"^fs/ext4/(namei|dir)\.c", None, "DIR", "namei.c / dir.c"),
    (r"^fs/ext4/inode\.c", r"map_blocks|mpage_|check_block_validity|map_create|map_query", "EXTENTS", "inode.c block mapping"),
    (r"^fs/ext4/inode\.c", None, "INODE", "inode.c"),
    (r"^fs/ext4/page-io\.c", None, "INODE", "data writeback I/O error on file pages"),
    (r"^fs/ext4/ioctl\.c", r"swap_inode_boot_loader", "INODE", "swaps inode 5 with a file"),
    (r"^fs/ext4/ioctl\.c", None, "SUPER", "ioctl touching the superblock"),
    (r"^fs/ext4/sysfs\.c", None, "SUPER", "sysfs error trigger"),
    (r"^fs/ext4/super\.c", r"journal|recovery_complete", "JOURNAL", "super.c journal function"),
    (r"^fs/ext4/super\.c", r"quota|dquot", "QUOTA", "super.c quota function"),
    (r"^fs/ext4/super\.c", r"group_desc_init|count_overhead", "GROUPS", "super.c group descriptor function"),
    (r"^fs/ext4/super\.c", None, "SUPER", "super.c"),
]
KF_OVERRIDES = {
}


def area_for_site(file, func):
    for frx, fnrx, area, why in KF_RULES:
        if re.search(frx, file) and (fnrx is None or re.search(fnrx, func)):
            return area, "file %s%s -> %s" % (frx, "" if fnrx is None else " + func " + fnrx, why)
    return None, ""


# ---------------------------------------------------------------- checksums
CSUM = {
    "superblock": "SUPER", "group_desc": "GROUPS", "inode": "INODE", "extent_block": "EXTENTS",
    "dirent_tail": "DIR", "htree_tail": "HTREE", "xattr_block": "XATTR", "ea_inode_hash": "XATTR",
    "block_bitmap": "GROUPS", "inode_bitmap": "GROUPS", "mmp": "SUPER", "orphan_file_block": "ORPHAN",
    "jbd2_superblock": "JOURNAL", "jbd2_commit": "JOURNAL", "jbd2_block_tail": "JOURNAL",
    "jbd2_block_tag": "JOURNAL", "fc_tail": "FASTCOMMIT",
}

# ---------------------------------------------------------------- tests
# Fallback for tests with no matched problem code: ordered keyword rules on name and item.
TEST_NAME_RULES = [
    (r"ea_inode|xattr|extended attribute|\bea_|_ea_|acl", "XATTR"),
    (r"inline", "INLINE"),
    (r"orphan", "ORPHAN"),
    (r"quota", "QUOTA"),
    (r"journal|jbd|\bjnl|logdump", "JOURNAL"),
    (r"fast.?commit|\bfc_", "FASTCOMMIT"),
    (r"verity", "VERITY"),
    (r"encrypt|crypt", "CRYPT"),
    (r"casefold|htree|\bdx_|hash|dirindex|dir_index|dx", "HTREE"),
    (r"extent|bmap|blockmap|sparse|fallocate|eofblocks|punch|hole|uninit", "EXTENTS"),
    (r"symlink|dirent|directory|\bdir\b|lost\+found|dupdot|filename|names?\b|dotdot", "DIR"),
    (r"bitmap|group desc|descriptor|bigalloc|cluster|flex_bg|\bgdt|uninit_bg|itable|inode table", "GROUPS"),
    (r"resize|mmp|superblock|\bsuper\b|blocksize|block size|_block\b|feature|revision|rev\b|os_type|label|uuid|mkfs|tune2fs|mke2fs|dumpe2fs", "SUPER"),
    (r"inode|special|links?|time|uid|gid|owner|project|flags|immutable|i_size|i_blocks|size", "INODE"),
]
# Last resort for tests with no problem code and no keyword hit: the e2fsprogs tests/ name prefix.
TEST_PREFIX_RULES = [
    (r"^j_", "JOURNAL", "j_ tests exercise the journal"),
    (r"^m_", "SUPER", "m_ tests check mke2fs output (superblock and layout options)"),
    (r"^r_", "SUPER", "r_ tests check resize2fs (resize, reserved GDT, meta_bg)"),
    (r"^t_", "SUPER", "t_ tests check tune2fs feature changes (superblock features, csum seed)"),
    (r"^u_", "SUPER", "u_ tests check the e2undo tool; no ext4 structure of their own, filed under SUPER"),
]
TEST_OVERRIDES = {
    "tests/d_loaddump": ("INODE", None, "debugfs write/dump of regular file data"),
    "tests/e_brel_bma": ("GROUPS", None, "library block relocation table (used to move group metadata)"),
    "tests/f_okgroup": ("GROUPS", None, "last group smaller than the minimum size"),
    "tests/f_pre_1970_date_encoding": ("INODE", None, "inode timestamp epoch bits"),
    "tests/f_shared_blocks_ok": ("EXTENTS", None, "shared blocks between files (shared_blocks feature)"),
    "tests/i_bad_csum": ("SUPER", None, "e2image on a filesystem with bad checksums; image format test"),
    "tests/i_qcow": ("SUPER", None, "e2image qcow2 output; image format test"),
    "tests/t_ext_jnl_rm": ("JOURNAL", None, "removes an external journal"),
}


# Pass 5 bitmap/count codes, pass 6 flush codes and pass headers show up in most repair tests as side effects of the
# damage; they count a fifth as much as other codes when picking a test's area.
SIDE_EFFECT = re.compile(r"^PR_5_|^PR_6_|PASS_HEADER|^PR_0_FREE_|^PR_[01]_GDT_CSUM")


def area_for_test(row):
    codes = row["problem_codes"].split()
    cnt = Counter()
    first = {}
    for c in codes:
        a, _ = area_for_code(c)
        if a:
            cnt[a] += 0.2 if SIDE_EFFECT.search(c) else 1.0
            first.setdefault(a, len(first))
    if cnt:
        ranked = sorted(cnt, key=lambda a: (-cnt[a], first[a]))
        rule = "problem codes %s -> %s" % (
            row["problem_codes"].replace(" ", ","), "+".join("%s:%.1f" % (a, cnt[a]) for a in ranked))
        return ranked[0], (ranked[1] if len(ranked) > 1 else None), rule
    text = (row["name"] + " " + row["item"].split("/")[-1]).lower()
    for rx, area in TEST_NAME_RULES:
        if re.search(rx, text):
            return area, None, "name matches /%s/" % rx
    name = row["item"].split("/")[-1]
    for rx, area, why in TEST_PREFIX_RULES:
        if re.search(rx, name):
            return area, None, "name prefix: " + why
    return None, None, ""


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    out = []
    missing = []

    def add(lst, item, area, rule, areas=None):
        if area is None:
            missing.append((lst, item))
            return
        assert area in AREAS, area
        out.append((lst, item, area, rule, areas or area))

    for r in read("problem-codes.tsv"):
        a, rule = area_for_code(r["item"])
        add("problem-codes", r["item"], a, rule)
    for r in read("kernel-checks.tsv"):
        if r["item"] in KF_OVERRIDES:
            a, why = KF_OVERRIDES[r["item"]]
            add("kernel-checks", r["item"], a, "override: " + why)
            continue
        a, rule = area_for_site(r["file"], r["function"])
        add("kernel-checks", r["item"], a, rule)
    for r in read("kernel-validators.tsv"):
        a, rule = area_for_site(r["file"], r["function"])
        add("kernel-validators", r["item"], a, rule)
    for r in read("checksums.tsv"):
        add("checksums", r["item"], CSUM.get(r["item"]), "structure " + r["item"])
    for r in read("tests.tsv"):
        if r["item"] in TEST_OVERRIDES:
            a, b, why = TEST_OVERRIDES[r["item"]]
            add("tests", r["item"], a, "override: " + why, a + ("," + b if b else ""))
            continue
        a, b, rule = area_for_test(r)
        add("tests", r["item"], a, rule, None if a is None else a + ("," + b if b else ""))

    os.makedirs(OUT, exist_ok=True)
    with open(os.path.join(OUT, "assign.tsv"), "w", encoding="utf-8", newline="") as f:
        f.write("list\titem\tarea\trule\tareas\n")
        for row in out:
            f.write("\t".join(row) + "\n")

    lists = ["problem-codes", "kernel-checks", "kernel-validators", "checksums", "tests"]
    tab = defaultdict(Counter)
    for lst, _, area, _, _ in out:
        tab[area][lst] += 1
    lines = ["# ext4 invariant list assignment", "",
             "Generated by `tools/corpus/ext4/invariants/assign.py`. Every row of the five lists gets one primary area;",
             "tests may also carry a second area (column `areas`).", "",
             "| Area | " + " | ".join(lists) + " | total |", "|---|" + "---|" * (len(lists) + 1)]
    tot = Counter()
    for a in AREAS:
        vals = [tab[a][l] for l in lists]
        tot.update({l: tab[a][l] for l in lists})
        lines.append("| %s | %s | %d |" % (a, " | ".join(map(str, vals)), sum(vals)))
    lines.append("| **all** | %s | %d |" % (" | ".join(str(tot[l]) for l in lists), sum(tot.values())))
    second = sum(1 for r in out if "," in r[4])
    lines += ["", "Tests with a second area: %d." % second, "",
              "Rows with no area: %d." % len(missing)]
    for m in missing:
        lines.append("- %s %s" % m)
    txt = "\n".join(lines) + "\n"
    with open(os.path.join(OUT, "assign.log.md"), "w", encoding="utf-8", newline="\n") as f:
        f.write(txt)
    print(txt)
    return 1 if missing else 0


if __name__ == "__main__":
    sys.exit(main())
