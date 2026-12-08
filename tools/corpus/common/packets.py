#!/usr/bin/env python3
"""Reviewer packets: a batch's records with the source text they point to, each excerpt once, split at a size cap.

Usage, from the repository root:
    python tools/corpus/common/packets.py --fs <fs> --records BATCH.jsonl [...] --out-dir DIR [--max-lines 1500] [--context 5]
           [--repo-root .] [--src-root "${CORPUS_SRC:-$HOME/.cache/corpus-src}"]

For each record: its JSON line; the rows of catalog/<fs>/anchors/on-disk/*.tsv whose key is in its `anchors` (or `anchor_keys`); the
rows of catalog/<fs>/variation.tsv that name it or whose object it is in; and an excerpt per pointer: `[source:]path:line[-line][@tag]`
gives the lines with --context lines around (overlapping excerpts of one file are joined), `<source> <section>` the section from its
numbered heading to the next (at most 120 lines). An excerpt shared by several records is written once per packet. Source text is
read at the pinned tag (or @tag): documents from <src-root>/<name>/<version>/, git trees through one `git cat-file --batch` per
checkout. A pointer whose text cannot be read is listed as `MISSING` in the packet (check-citations.py is the gate for that).
Records are packed in input order into DIR/packet-<n>.md of at most --max-lines lines; a record whose own part is larger gets a
packet to itself (warned). Exit 2 on bad input. Python 3.9+, git.
"""
import argparse
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import gitrel as G  # noqa: E402

HEAD = re.compile(r"^\s*(\d+(?:\.\d+)*)\.?\s+[A-Za-z(\[]")


def excerpts(rec, texts, ctx):
    """{(label): [lines]} of the record's pointers; file pointers into one file are joined when they overlap"""
    spans, out = {}, {}
    for p in rec.get("pointers") or []:
        ptr = G.parse_pointer(p if isinstance(p, str) else "")
        if ptr["kind"] == "file":
            srcs = texts.named(ptr["source"]) if ptr["source"] else texts.sources
            for s in srcs:
                text = texts.text(s, ptr["path"], ptr["tag"])
                if text is not None:
                    spans.setdefault((s["name"], ptr["path"], ptr["tag"] or G.pinned(s), text), []).append((ptr["first"], ptr["last"]))
                    break
            else:
                out[f"MISSING {p}"] = []
        elif ptr["kind"] == "other":
            word = ptr["text"].split()
            src = texts.named(word[0]) if len(word) > 1 else []
            if not src:
                continue
            body = []
            for path in G.source_paths(src[0]):
                lines = (texts.text(src[0], path) or "").splitlines()
                at = next((i for i, l in enumerate(lines) if HEAD.match(l) and HEAD.match(l).group(1) == word[1].rstrip(".")), None)
                if at is not None:
                    end = next((i for i in range(at + 1, len(lines)) if HEAD.match(lines[i])), len(lines))
                    body = [f"{path}:{i + 1}: {lines[i]}" for i in range(at, min(end, at + 120))]
                    break
            out[f"{src[0]['name']} {word[1]}" if body else f"MISSING {p}"] = body
    for (name, path, tag, text), rngs in spans.items():
        lines = text.splitlines()
        merged = []
        for a, b in sorted((max(1, a - ctx), min(len(lines), b + ctx)) for a, b in rngs):
            if merged and a <= merged[-1][1] + 1:
                merged[-1][1] = max(merged[-1][1], b)
            else:
                merged.append([a, b])
        for a, b in merged:
            out[(name, path, tag, a, b)] = [f"{i:6}  {lines[i - 1]}" for i in range(a, b + 1)]
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--fs", required=True)
    ap.add_argument("--records", nargs="+", required=True)
    ap.add_argument("--out-dir", required=True)
    ap.add_argument("--max-lines", type=int, default=1500)
    ap.add_argument("--context", type=int, default=5)
    ap.add_argument("--repo-root", default=".")
    ap.add_argument("--src-root")
    a = ap.parse_args()
    catalog = Path(a.repo_root) / "catalog" / a.fs
    try:
        recs = [r for f in a.records for r in G.read_jsonl(f)]
        texts = G.SourceText(G.read_sources(catalog), a.src_root)
        anchor_rows = {}
        for f in sorted((catalog / "anchors" / "on-disk").glob("*.tsv")):
            header, rows = G.read_list(f)
            for _, row in rows:
                anchor_rows.setdefault(row["key"], []).append(f"{f.stem}\t" + "\t".join(row[h] for h in header))
    except (G.Fail, OSError, json.JSONDecodeError) as e:
        print(f"error: {e}", file=sys.stderr)
        return 2
    var = []
    vfile = catalog / "variation.tsv"
    if vfile.is_file():
        var = [l.split("\t") for l in vfile.read_text(encoding="utf-8").splitlines()[1:] if l.strip()]
    parts = []
    for r in recs:
        rid = r.get("id", "?")
        objs = {v[0] for v in var if len(v) > 5 and rid in re.split(r"[,;\s]+", v[5])}
        block = [f"## {rid}", "", json.dumps(r, ensure_ascii=False), ""]
        keys = r.get("anchors") or r.get("anchor_keys") or []
        rows = [row for k in keys for row in anchor_rows.get(k, [f"(no anchor row {k})"])]
        vrows = ["\t".join(v) for v in var if v and v[0] in objs]
        block += (["Anchors:", "```"] + rows + ["```", ""] if rows else []) + (["Variation:", "```"] + vrows + ["```", ""] if vrows else [])
        parts.append((block, excerpts(r, texts, a.context)))
    texts.close()
    out = Path(a.out_dir)
    out.mkdir(parents=True, exist_ok=True)
    def label(k):
        return k if isinstance(k, str) else f"{k[0]}:{k[1]}:{k[3]}-{k[4]}@{k[2]}"

    def shown(k, seen):
        """the excerpt already in the packet that holds k (same text, or a file range containing it), or None"""
        return next((s for s in seen if s == k or (not isinstance(k, str) and not isinstance(s, str) and s[:3] == k[:3]
                                                    and s[3] <= k[3] and k[4] <= s[4])), None)

    packets, cur, seen, size = [], [], [], 0
    for block, ex in parts:
        add = len(block) + sum(len(v) + 4 for k, v in ex.items() if not shown(k, seen))
        if cur and size + add > a.max_lines:
            packets.append(cur)
            cur, seen, size = [], [], 0
            add = len(block) + sum(len(v) + 4 for v in ex.values())
        if add > a.max_lines:
            print(f"warning: {block[0][3:]} alone is {add} lines (cap {a.max_lines})", file=sys.stderr)
        lines = list(block)
        for k, v in ex.items():
            if shown(k, seen):
                lines.append(f"(excerpt {label(k)}: see {label(shown(k, seen))} above)")
            else:
                seen.append(k)
                lines += [f"### {label(k)}", "```"] + v + ["```", ""]
        cur += lines
        size += len(lines)
    if cur:
        packets.append(cur)
    for i, p in enumerate(packets, 1):
        (out / f"packet-{i}.md").write_text("\n".join(p) + "\n", encoding="utf-8", newline="\n")
    print(f"{len(recs)} record(s) in {len(packets)} packet(s) under {out}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
