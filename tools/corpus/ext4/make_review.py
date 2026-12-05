#!/usr/bin/env python3
"""make_review.py: build catalog/ext4/work/since/review.jsonl, the decisions of the since review (wave 2, unit global).

Every first-pass row whose symbol is a *function* and whose release is after the cut-off is listed: either kept
("accept": the commit introduces the form the case describes) or replaced by the row of a better symbol (a flag, field,
constant or struct the form depends on), found by since_lookup.py (files _cand*-rows.jsonl).  The unresolved cases of the
first pass are settled the same way.  Output rows carry the decision and, for replacements, the full new row.
"""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from release_util import clamped  # noqa: E402
W = os.path.join(HERE, "..", "..", "..", "catalog", "ext4", "work", "since")


def rows(name):
    p = os.path.join(W, name)
    return {r["id"]: r for r in map(json.loads, open(p, encoding="utf8"))} if os.path.exists(p) else {}


# cand rows are keyed by case id, or "id#k" for the k-th alternative symbol
C = {}
for n in ("_cand-rows.jsonl", "_cand2-rows.jsonl", "_cand3-rows.jsonl", "_cand4-rows.jsonl"):
    C.update(rows(n))

# (case id) -> ("accept", why) | ("use", key-of-cand-row, why)  ("like" reuses the row of another case under this id)
ACCEPT_WHY = {
    "FASTCOMMIT": "fast commit is one feature introduced in one release; the commit adds the tag format and the code that writes and replays it",
    "VERITY": "fs-verity support and ext4's use of it arrive together; the commit adds the structure the case describes",
}
D = {}
def use(ids, key, why):
    for i in ids.split():
        D[i] = ("use", key, why)
def accept(ids, why):
    for i in ids.split():
        D[i] = ("accept", why)

OLD = "an on-disk form that ext2/ext3 already had; the first-pass function commit is a later refactoring or move, so the structure the form is made of is searched instead"
use("BITMAPS-003", "EXT4-BITMAPS-003", OLD)
use("BITMAPS-008", "EXT4-BITMAPS-008", "EXT4_BG_INODE_ZEROED is the flag the case reads; added with uninitialised block groups")
use("BITMAPS-009 SPECIALINO-010", "EXT4-BITMAPS-009", "bg_itable_unused is the field the case reads; added with uninitialised block groups")
use("BLOCKMAP-017 BLOCKMAP-025", "EXT4-BLOCKMAP-025", OLD + " (a hole in a block map is a zero pointer; the punch-hole path only produces it later)")
use("BLOCKSIZE-001", "EXT4-BLOCKSIZE-001", OLD)
use("CASEFOLD-012", "EXT4-CASEFOLD-012", "EXT4_CASEFOLD_FL is the inode flag the case needs; introduced with casefolding")
use("CRYPT-002", "EXT4-CRYPT-002", "s_encrypt_pw_salt is the field the case reads; introduced with ext4 encryption")
use("CRYPT-013", "EXT4-CRYPT-013", "the mode constant under its original name (the first-pass commit only renamed it)")
use("CRYPT-014", "EXT4-CRYPT-014", "the mode constant under its original name (the first-pass commit only renamed it)")
accept("CRYPT-015 CRYPT-016", "the commit that adds the mode pair to the valid-modes tables is the one that introduces the mode")
use("CRYPT-016", "EXT4-CRYPT-016", "SM4-XTS mode constant first appears in the SM4 commit; the first-pass commit is HCTR2")
use("CRYPT-017 CRYPT-018 CRYPT-026", "EXT4-CRYPT-027", "encryption of ext4 files starts with the commit that stores the context xattr; the first-pass commit only changes bio handling")
use("CRYPT-019", "EXT4-CRYPT-019", "ext4_encrypted_zeroout is the first form of the zero-out path of encrypted files")
use("CRYPT-027", "EXT4-CRYPT-027", "EXT4_XATTR_INDEX_ENCRYPTION is the xattr index the context is stored under")
use("DIR-005 DIR-007 DIR-008 DIR-009 DIR-010 DIR-012 DIR-017 NAMES-004 NAMES-005 NAMES-009 NAMES-010 NAMES-011 NAMES-012 NAMES-013 NAMES-014 NAMES-016", "EXT4-DIR-005", OLD + " (directory entries are ext2/ext3 structures)")
use("DIR-013 HTREE-016", "EXT4-DIR-013", "EXT4_INDEX_FL (EXT3_INDEX_FL) is the flag the case reads; present from the start of the ext3 history")
use("DIR-014", "EXT4-DIR-014", "ext4_dir_entry_tail is the checksum tail the case is about; introduced with metadata_csum")
accept("EAINODE-002 EAINODE-005", ACCEPT_WHY.get("EAINODE", "the xattr-in-inode commit introduces the EA inode code the case describes"))
use("EXTENTS-009 EXTENTS-010 SPARSE-001 SPARSE-002 SPARSE-003 SPARSE-004 SPARSE-005", "EXT4-EXTENTS-009", "EXT4_EXT_MAGIC marks the extent header; the extent tree form exists from the first extent commit; the first-pass commit only adds validation")
use("EXTENTS-014", "EXT4-EXTENTS-014", "unwritten extents beyond EOF come with fallocate support")
use("EXTENTS-019", "EXT4-EXTENTS-019", "EXT4_EXTENTS_FL; v2.6.28 __ext4_new_inode sets the flag for directories too (checked at the tag)")
use("GROUPS-001 GROUPS-026 GROUPS-027 GROUPS-029", "EXT4-GROUPS-001", OLD)
use("GROUPS-002", "EXT4-GROUPS-002", OLD)
use("GROUPS-010", "EXT4-GROUPS-010", "s_desc_size is the field that makes larger descriptors possible")
accept("BLOCKMAP-023", "ext4_ind_migrate is the extent-to-block-map conversion the case describes (commit: support simple conversion of extent-mapped inodes to use i_blocks)")
accept("CASEFOLD-014", "ext4_sb_read_encoding is introduced by the commit that puts the charset encoding in the superblock")
accept("GROUPS-019", "the commit adds packed_meta_blocks to mke2fs, the only writer of the form")
use("GROUPS-024", "EXT4-GROUPS-024", "meta_bg together with flex_bg exists once flex_bg exists; EXT4_FEATURE_INCOMPAT_FLEX_BG is the later of the two flags")
use("GROUPS-028", "EXT4-GROUPS-028", OLD)
use("INODE-004", "EXT4-INODE-004", OLD)
use("INODE-013", "EXT4-INODE-013", "the extra_isize ro_compat flag, whose absence on 256-byte inodes is the case")
use("JOURNAL-003 JOURNAL-004 JOURNAL-008 JOURNAL-010", "EXT4-JOURNAL-003", OLD)
D["JOURNAL-004"] = ("use", "EXT4-JOURNAL-004", OLD)
D["JOURNAL-008"] = ("use", "EXT4-JOURNAL-008", OLD)
D["JOURNAL-010"] = ("use", "EXT4-JOURNAL-010", OLD)
use("JOURNAL-005 JOURNAL-006", "EXT4-JOURNAL-005", "an extent-mapped journal inode needs EXT4_EXTENTS_FL; v2.6.28 jbd2_journal_bmap maps through bmap(), which handles extents (checked at the tag)")
use("JOURNAL-011", "EXT4-JOURNAL-011", "the ext4 superblock checksum the journal device carries is introduced by the superblock checksum commit")
use("JOURNAL-031", "EXT4-JOURNAL-031#1", "journal_revoke_header_t is the revoke block header; several revoke blocks exist from the start of the journal")
use("JOURNAL-035", "EXT4-JOURNAL-035", "JBD2_FEATURE_INCOMPAT_CSUM_V3 introduces checksum v3, the case's form")
accept("MMP-009 MMP-012", "the MMP commit introduces the multiple-mount-protection block and its checks")
use("ORPHAN-003", "EXT4-ORPHAN-003", OLD)
accept("ORPHAN-020", "the commit introduces the orphan file and its block tail")
use("OWNER-003", "EXT4-OWNER-003", OLD)
accept("OWNER-008", "root_owner is added to mke2fs by the commit; RelNotes v1.42.8 (doc/RelNotes/v1.42.txt) announces the option")
accept("OWNER-009", "root_perms is added by the commit; doc/RelNotes/v1.47.1.txt announces it")
D["PROJECT-003"] = ("use", "EXT4-PROJECT-003", "ext4: add project quota support (689c958cbe6b); the earlier commit only reserved code points")
use("QUOTA-006", "EXT4-QUOTA-006", "do_insert_tree exists in fs/quota_v2.c at the v2.6.28 tag; the first-pass commit only moved the files")
use("RESIZE-006", "EXT4-RESIZE-006", OLD)
accept("RESIZE-010 RESIZE-011", "the commit adds the online resize path the case describes")
use("RESIZE-014", "EXT4-RESIZE-014", "the commit adds the bigalloc trim of the requested size in ext4_resize_fs")
use("RESIZE-015", "EXT4-RESIZE-015", OLD)
use("SPECIALINO-015", "EXT4-SPECIALINO-015", "e2fsprogs creates lost+found at mke2fs time from the first release")
use("STATE-011", "EXT4-STATE-011", OLD)
use("SUPER-006 SUPER-018 SUPER-025 SUPER-035 SUPER-038 SUPER-066", "EXT4-SUPER-006", OLD)
D["SUPER-018"] = ("use", "EXT4-SUPER-018", OLD)
D["SUPER-025"] = ("use", "EXT4-SUPER-025", OLD)
D["SUPER-035"] = ("use", "EXT4-SUPER-035", OLD)
D["SUPER-038"] = ("use", "EXT4-SUPER-038", OLD)
D["SUPER-066"] = ("use", "EXT4-SUPER-066", OLD)
use("SUPER-022", "EXT4-SUPER-022", "EXT2_FLAGS_UNSIGNED_HASH introduces the second hash flag; both-set is a combination of the two")
use("SUPER-026", "EXT4-SUPER-026", "DX_HASH_SIPHASH is the hash version value 6 the case names")
use("SUPER-032", "EXT4-SUPER-032", "s_mount_opts is the field the case fills")
accept("TIME-026", "the post-2038 timestamp commit adds ext2fs_inode_xtime_set, where the 28-bit mask is")
accept("VERITY-003 VERITY-004 VERITY-005 VERITY-006 VERITY-007 VERITY-008 VERITY-013 VERITY-016 VERITY-017 VERITY-018", ACCEPT_WHY["VERITY"])
accept("FASTCOMMIT-008 FASTCOMMIT-009 FASTCOMMIT-012 FASTCOMMIT-013 FASTCOMMIT-016 FASTCOMMIT-021 FASTCOMMIT-023 FASTCOMMIT-024", ACCEPT_WHY["FASTCOMMIT"])
use("XATTR-004 XATTR-005", "EXT4-XATTR-004", OLD)
D["XATTR-005"] = ("use", "EXT4-XATTR-005", OLD)
use("XATTR-011", "EXT4-XATTR-011", OLD + " (e_name_index 0 is the unprefixed form)")
# unresolved in the first pass
U = {
 "BLOCKMAP-032": ("EXT4-BLOCKMAP-032", "block maps with metadata_csum need the metadata_csum feature; first release is the inode checksum commit"),
 "BLOCKSIZE-003": ("EXT4-BLOCKSIZE-003", OLD),
 "FASTCOMMIT-014": ("EXT4-FASTCOMMIT-014", "EXT4_FC_TAG_UNLINK is part of the rename form; ext4_rename tracks link and unlink in v5.10 (checked)"),
 "JOURNAL-046": ("EXT4-JOURNAL-046", "mount modes data=ordered and writeback exist from ext3"),
 "JOURNAL-048": ("EXT4-JOURNAL-048", "has_journal flag exists from ext3"),
 "NAMES-017": ("EXT4-NAMES-017", OLD),
 "OWNER-005": ("EXT4-OWNER-005", OLD),
 "OWNER-010": ("EXT4-OWNER-010", "i_mode is a field of the ext2/ext3 inode from the start"),
 "RESIZE-016": ("EXT4-RESIZE-016", "resize2fs moves inode tables since its first releases"),
 "RESIZE-017": ("EXT4-RESIZE-017", "resize2fs shrinks (blocks_to_move) since its first releases"),
 "RESIZE-018": ("EXT4-RESIZE-018", "RESIZE_ENABLE_64BIT is the flag of resize2fs -b"),
 "STATE-024": ("EXT4-STATE-024", OLD),
 "VERITY-014": ("EXT4-VERITY-014", "EXT4_VERITY_FL marks verity inodes; verity on an encrypted file needs both features, and verity is the later one"),
 "XATTR-027": ("EXT4-XATTR-027", OLD + " (e_value_offs is the shared-value field)"),
 "SYMLINK-010": ("EXT4-SYMLINK-010", "EA inodes first exist with the xattr-in-inode commit; the form needs an EA inode"),
}
for k, (key, why) in U.items():
    D[k] = ("use", key, why)

# the first-pass rows that must be reviewed (function symbols after the cut-off) and the unresolved ones
first = {r["id"]: r for r in map(json.loads, open(os.path.join(W, "since.jsonl"), encoding="utf8"))}
cases = {json.loads(l)["id"]: json.loads(l) for l in open(os.path.join(W, "..", "..", "cases.jsonl"), encoding="utf8")}
LIKE_EXTRA = {}  # case ids that borrow another case's key: the row is copied with the id replaced


def main():
    out, missing = [], []
    for short, dec in sorted(D.items()):
        cid = "EXT4-" + short
        if cid not in cases:
            missing.append(cid); continue
        old = first.get(cid)
        if dec[0] == "accept":
            out.append({"id": cid, "decision": "accept", "why": dec[1], "symbol": old["symbol"], "release": old["release"], "commit": old["commit"]})
            continue
        key = dec[1]
        row = C.get(key)
        if row is None:
            missing.append("%s: no lookup row %s" % (cid, key)); continue
        row = dict(row, id=cid)
        if cid == "EXT4-QUOTA-006":  # the symbol is in fs/quota_v2.c at the tag, outside the scanned paths
            row.update(release="<= v2.6.28", method="tag-check", defined_by="present at the v2.6.28 tag (fs/quota_v2.c)",
                       citation={"kind": "kernel-history", "ref": "v2.6.28 fs/quota_v2.c: do_insert_tree", "at": "<= v2.6.28"})
        for k in ("why", "n_commits"):
            row.pop(k, None)
        out.append({"id": cid, "decision": "replace" if old else "settle-unresolved", "why": dec[2],
                    "old": ({"symbol": old["symbol"], "release": old["release"], "commit": old["commit"][:12]} if old else None), "row": row})
    todo = [r["id"] for r in first.values() if r["symbol_kind"] == "function" and not clamped(r["release"], r["repo"]) and not cases[r["id"]]["since"]]
    seen = {o["id"] for o in out}
    for t in todo:
        if t not in seen:
            missing.append("not reviewed: " + t)
    with open(os.path.join(W, "review.jsonl"), "w", encoding="utf8", newline="\n") as f:
        for o in out:
            f.write(json.dumps(o, ensure_ascii=False) + "\n")
    print("review rows %d (accept %d, replace %d, unresolved settled %d)" % (len(out), sum(o["decision"] == "accept" for o in out), sum(o["decision"] == "replace" for o in out), sum(o["decision"] == "settle-unresolved" for o in out)))
    for m in missing:
        print("PROBLEM", m)


if __name__ == "__main__":
    main()
