"""Release comparison for the ext4 catalog: clamp releases older than the cut-off (checkpoints.json)."""
import re


def key(rel):
    m = re.match(r"v?(\d+)\.(\d+)(?:\.(\d+))?", rel)
    return tuple(int(x) if x else 0 for x in m.groups())


def clamped(rel, repo):
    """True when the release is at or before the cut-off (kernel v2.6.28; e2fsprogs v1.41.3, the newest
    e2fsprogs release dated at or before it)."""
    if rel.startswith("<="):
        return True
    return key(rel) <= ((2, 6, 28) if repo == "linux" else (1, 41, 3))
