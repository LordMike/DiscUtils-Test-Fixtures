"""Symbol extraction for find_since.py: candidate defining symbols from a case's source refs."""
import re

TOKEN = re.compile(r"[A-Za-z_][A-Za-z0-9_]*")
STRUCT = re.compile(r"\bstruct\s+([a-z][a-z0-9_]+)")
FIELD = re.compile(r"^(s|i|bg|ee|eh|ei|h|t|r|e|l|m|d|c|jh|dt|di|de|dx|mmp|di|ci|ce|bh|fc|fi)_[a-z0-9_]+$")
STOP = {
    "e2fsck_main", "e2fsck_run", "main_loop", "ext2fs_open", "ext2fs_close", "ext2fs_flush", "pass1_check",
    "ext4_error", "ext4_msg", "ext4_warning", "ext4_abort", "ext4_std_error", "ext4_fill_super", "ext4_iget",
    "__ext4_iget", "ext4_mount", "ext4_lookup", "ext4_readdir", "ext4_create", "ext4_mkdir", "ext4_unlink",
    "ext4_rename", "ext4_evict_inode", "ext4_fc_replay", "ext4_commit_super", "e2fsck_pass1", "e2fsck_pass2",
    "ext4_map_blocks", "ext4_mb_new_blocks", "ext4_new_inode", "mke2fs_main", "debugfs_main",
}
SKIP_MACRO = re.compile(r"^(E[A-Z]+|PR_[0-9A-Z_]*_?)$")  # errno names are never underscore-bearing anyway


def tokens_of(text):
    """Return ordered unique identifier-like tokens (with an underscore, len>=5) in text."""
    seen, out = set(), []
    for t in TOKEN.findall(text):
        if "_" not in t.strip("_") or len(t) < 5:
            continue
        if t not in seen:
            seen.add(t)
            out.append(t)
    return out


def classify(t):
    if t.isupper() or re.fullmatch(r"[A-Z][A-Z0-9_]+", t):
        return "macro"
    if FIELD.match(t):
        return "field"
    return "function"


def macro_rank(t):
    if "FEATURE" in t:
        return 0
    if re.search(r"(_FL|_FL_|_FLAG|_FLAGS|_MAGIC|_INO|_OS_|_FT_|_MNT|_MOUNT|_STATE|_SB_|_MIN_|_MAX_|_DEF_|_SEQ_|_CSUM|_HASH|_BLOCK|_TAG|_ALGO|_TYPE)", t):
        return 1
    return 2


def candidates(case):
    """Ordered candidates: list of dicts {symbol, kind, repo, ref_kind, ref}. Best first."""
    cands = []
    for ref in case["source"]:
        text = ref["ref"]
        path, _, rest = text.partition(":")
        # do not take identifiers out of the path itself (test names, file names)
        body = rest if rest else ""
        repo = "e2fsprogs" if ref["kind"] == "e2fsprogs" else "linux"
        if ref["kind"] == "e2fsprogs" and (path.startswith("tests/") or path.startswith("doc/")):
            # tests/ and doc/ refs name a test or a release note, not a defining symbol
            body = rest if path.startswith("doc/") else ""
        if ref["kind"] == "doc" and not path.endswith((".rst", ".txt")):
            continue
        for s in STRUCT.findall(body):
            if "_" in s:
                cands.append(dict(symbol="struct " + s, kind="struct", repo=repo, ref_kind=ref["kind"], ref=text))
        for t in tokens_of(body):
            if t in STOP:
                continue
            k = classify(t)
            cands.append(dict(symbol=t, kind=k, repo=repo, ref_kind=ref["kind"], ref=text))
    return cands


def rank(c, idx):
    k = c["kind"]
    if k == "macro":
        base = 0 + macro_rank(c["symbol"]) * 0.1
        if c["symbol"].startswith(("EXT4_", "EXT3_", "EXT2_", "JBD2_", "FSCRYPT_", "FS_", "FSVERITY_")):
            base -= 0.05
    elif k == "struct":
        base = 1
    elif k == "field":
        base = 2
    else:
        base = 3
    # a kernel-side symbol outranks an e2fsprogs-side one: the kernel defines the on-disk form
    repo_pen = 0.0 if c["repo"] == "linux" else 0.5
    return (base + repo_pen, idx)


def ordered(case):
    cs = candidates(case)
    seen, uniq = set(), []
    for c in cs:
        key = (c["symbol"], c["repo"])
        if key not in seen:
            seen.add(key)
            uniq.append(c)
    return [c for _, c in sorted(((rank(c, i), c) for i, c in enumerate(uniq)), key=lambda x: x[0])]
