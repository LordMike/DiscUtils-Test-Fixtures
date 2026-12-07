#!/usr/bin/env python3
"""Collect the change points of a filesystem's on-disk format for the version survey (corpus-version-survey, section 2).

Usage (from the repository root):
    python tools/corpus/common/change-points.py --catalog catalog/<fs> --keys <change-keys.json> \
        --candidates <file-or-glob> [<file-or-glob> ...] --out <folder> [--src <corpus-src-root>]
    python tools/corpus/common/change-points.py --catalog catalog/<fs> --candidates <glob> --list-candidates

Needs Python 3.9 or later and git. Reads `<catalog>/cases.jsonl`, `<catalog>/sources.json` and `<catalog>/checkpoints.json`
(the `cutoff` per source), the candidate files (`ledger-candidates*.jsonl`) and the keys file, and the git history of each
source: `${CORPUS_SRC:-$HOME/.cache/corpus-src}/<name>/<tag>` as named in sources.json (any checkout of a source with full
history serves every tag). It never fetches and never modifies the catalog.

A change point is a version at which the on-disk form of something already in scope changed. Where it comes from:
  - every past-form case (`superseded_by` set; retired ones are listed, they carry no range),
  - every ledger candidate that describes a changed form, meaning or default (not merely "introduced in"),
  - the `since` of a case that adds a value to an existing field, where older releases wrote that field differently.
The keys file (JSON) is the decision record: it names each change point (id, change key, kind, what changed, areas, the cases
and candidates that belong to it, the releases at which it happened) and says why every other candidate is not one.
Candidates are identified by a hash of their case and text (`--list-candidates` prints them). The script does the rest:
  - fails on a past-form case, or a candidate that carries a change marker (before, until, replaced, ...), that the keys
    file does not account for, so a newer copy of the inputs cannot slip a change point through;
  - fails on a change point whose cases come from different features unless the keys file declares `areas` for it;
  - computes the range of releases that wrote the older form, per release line (kernel and tools are never compared), from
    the `written_by` of the past-form cases (and the keys file, where a change point has none);
  - checks every candidate citation against the source history (a commit exists, has the quoted subject and is contained in
    the release named; a `path:line` exists at the tag and holds the quote within 5 lines). A candidate with no citation that
    checks goes to `rejected.tsv`, and so does every candidate whose citation is a bare path without a line;
  - spot-checks at least one citation per change point, and writes the check into the record.

Writes to --out: `out.jsonl` (one change point per line), `rejected.tsv` (candidates that could not be tied to a source line,
or whose claim the keys file declares wrong), `not-change-points.tsv` (candidates that describe an introduction or a
behaviour but no older form, with the reason) and `releases.json` (the release order per line, read by checkpoints.py).
Exit status is 1 when anything above fails; nothing is guessed.
"""
import argparse
import glob
import hashlib
import json
import os
import re
import subprocess
import sys
from pathlib import Path

WINDOW = 5
MARKER = re.compile(
    r"\b(before|until|through|replaced?|replaces|instead|changed?|no longer|removed|widened|lowered|earlier|previously|"
    r"past form|used to|stopped|became|fixed|zero before|not before|up to|absent before|older|only since|only from|"
    r"rather than|was|were|differs?)\b",
    re.I,
)
SHA = re.compile(r"^([0-9a-f]{7,40})(?:\s|$)")
PATHLINE = re.compile(r"^(\S+?):(\d+)(?:\s|$)")


def fail(msg):
    print("change-points.py: " + msg, file=sys.stderr)
    sys.exit(1)


def norm(text):
    return re.sub(r"\s+", " ", text).strip()


def git(tree, *args, check=True):
    # The trees are partial clones: without GIT_NO_LAZY_FETCH git would fetch a missing blob over the network. Never fetch.
    env = dict(os.environ, GIT_NO_LAZY_FETCH="1")
    p = subprocess.run(["git", "-C", str(tree)] + list(args), capture_output=True, text=True, encoding="utf-8", errors="replace", env=env)
    if check and p.returncode != 0:
        fail("git %s failed in %s: %s" % (" ".join(args), tree, p.stderr.strip()))
    return p


# ---------------------------------------------------------------- sources and releases

class Source:
    """One git source: its name (the release line), cache tree, release tags in order, and the cut-off and latest release."""

    def __init__(self, entry, src_root, cutoff_tag):
        name = entry["repo"].rstrip("/").rsplit("/", 1)[-1].removesuffix(".git")
        self.line = name
        self.sname = entry["name"]
        self.latest = entry["tag"]
        self.cutoff = cutoff_tag
        self.tree = Path(src_root) / name / entry["tag"]
        if not (self.tree / ".git").exists() and not self.tree.joinpath("HEAD").exists():
            fail("source tree missing: %s (fetch it first)" % self.tree)
        self.releases = self._releases()
        self.index = {t: i for i, t in enumerate(self.releases)}
        for t in (self.cutoff, self.latest):
            if t not in self.index:
                fail("%s: %s is not a release tag of the tree" % (self.line, t))

    def _releases(self):
        tags = git(self.tree, "tag", "--list").stdout.split()
        pat = re.compile(r"^v\d+(\.\d+)+$")
        rel = [t for t in tags if pat.match(t)]
        key = lambda t: tuple(int(x) for x in t[1:].split("."))
        rel.sort(key=key)
        lo, hi = key(self.cutoff), key(self.latest)
        rel = [t for t in rel if lo <= key(t) <= hi]
        # Releases of one line are a chain: every one is reachable from the latest, and their commit dates do not go backwards
        # (one traversal, instead of an ancestry test per pair). A tag that breaks either is not a mainline release.
        merged = set(git(self.tree, "tag", "--merged", self.latest).stdout.split())
        dates = {}
        for ln in git(self.tree, "for-each-ref", "--format=%(refname:short) %(*committerdate:unix) %(committerdate:unix)", "refs/tags").stdout.splitlines():
            parts = ln.split()
            if len(parts) == 2:
                dates[parts[0]] = int(parts[1])
        for t in rel:
            if t not in dates:
                fail("%s: cannot read the commit date of release %s" % (self.line, t))
        for t in rel:
            if t not in merged:
                fail("%s: release %s is not reachable from %s" % (self.line, t, self.latest))
        for a, b in zip(rel, rel[1:]):
            if dates[a] > dates[b]:
                fail("%s: release %s is dated after %s; the release order is not a chain" % (self.line, a, b))
        return rel

    def has_tag(self, tag):
        return git(self.tree, "rev-parse", "-q", "--verify", "refs/tags/%s^{commit}" % tag, check=False).returncode == 0


def load_sources(catalog, src_root):
    sources = json.loads((catalog / "sources.json").read_text(encoding="utf-8"))
    cut = json.loads((catalog / "checkpoints.json").read_text(encoding="utf-8")).get("cutoff")
    if not cut:
        fail("%s has no cutoff" % (catalog / "checkpoints.json"))
    out = {}
    for s in sources:
        if s.get("kind") != "git":
            continue
        line = s["repo"].rstrip("/").rsplit("/", 1)[-1].removesuffix(".git")
        if line in out:
            continue
        if line not in cut:
            fail("checkpoints.json cutoff has no entry for %s" % line)
        out[line] = Source(s, src_root, cut[line])
    if not out:
        fail("no git source in sources.json")
    return out


def parse_spec(spec, sources):
    """'<= v2.6.28', 'e2fsprogs v1.42', 'v3.8' -> (line, tag, le). The kernel is the source whose name has no tool prefix."""
    if spec is None:
        return None
    s = spec.strip()
    le = s.startswith("<=")
    if le:
        s = s[2:].strip()
    m = re.match(r"^(?:([A-Za-z0-9_-]+)\s+)?(v\d+(?:\.\d+)+)$", s)
    if not m:
        fail("cannot parse release spec %r" % spec)
    prefix, tag = m.group(1), m.group(2)
    if prefix:
        if prefix not in sources:
            fail("release spec %r names an unknown source %r" % (spec, prefix))
        line = prefix
    else:
        # A bare tag belongs to the one source whose releases hold it.
        holders = [n for n, src in sources.items() if tag in src.index]
        if len(holders) != 1:
            fail("release spec %r is ambiguous or outside every release list" % spec)
        line = holders[0]
    if tag not in sources[line].index:
        if le:
            tag = sources[line].cutoff
        else:
            fail("release %r is not a release of %s between its cut-off and latest" % (spec, line))
    if le and tag != sources[line].cutoff:
        fail("release spec %r: '<=' is only for the cut-off release %s" % (spec, sources[line].cutoff))
    return line, tag, le


# ---------------------------------------------------------------- citations

def tree_for(at, sources):
    """The source whose history holds the release `at` (a tool release may be written with its source name in front)."""
    first = at.split(" ", 1)[0]
    if first in sources and " " in at:
        return sources[first]
    if re.match(r"^v1\.", at) or at.startswith("E2FSPROGS"):
        return sources["e2fsprogs"] if "e2fsprogs" in sources else None
    return sources["linux"] if "linux" in sources else None


CACHE = {}


def verify_citation(ev, sources):
    """Cached on (ref, at, quote) so a rerun on the same trees costs nothing; the cache file is --cache."""
    if not isinstance(ev, dict):
        return _verify(ev, sources)
    k = "%s|%s|%s" % (ev.get("ref"), ev.get("at"), ev.get("quote"))
    if k not in CACHE:
        r = _verify(ev, sources)
        if not r[0]:
            return r  # failures are not kept: a tree may have gained the object since
        CACHE[k] = list(r)
    return tuple(CACHE[k])


def _verify(ev, sources):
    """Return (ok, reason). A citation is a commit ('sha subject') or a path:line with a verbatim quote."""
    if not isinstance(ev, dict):
        return False, "citation is free text, no line"
    ref, at, quote = ev.get("ref", ""), ev.get("at", ""), ev.get("quote", "")
    src = tree_for(at, sources)
    at = at.split(" ", 1)[-1]
    if src is None:
        return False, "no source for release %s" % at
    if not src.has_tag(at):
        return False, "tag %s not in %s" % (at, src.line)
    m = SHA.match(ref)
    if m:
        sha = m.group(1)
        if git(src.tree, "cat-file", "-e", sha + "^{commit}", check=False).returncode != 0:
            return False, "commit %s not found" % sha
        subject = git(src.tree, "log", "-1", "--format=%s", sha).stdout.strip()
        if quote and norm(subject) != norm(quote):
            return False, "commit %s subject differs from the quote" % sha
        if git(src.tree, "merge-base", "--is-ancestor", sha, at, check=False).returncode != 0:
            return False, "commit %s is not contained in %s" % (sha, at)
        return True, "commit" if quote else "commit exists and is contained in the release; no quote given, subject: " + subject
    m = PATHLINE.match(ref)
    if not m:
        return False, "ref names no line"
    path, line = m.group(1), int(m.group(2))
    p = git(src.tree, "show", "%s:%s" % (at, path), check=False)
    if p.returncode != 0:
        return False, "%s does not exist at %s, or its blob is not in the local cache (not fetched)" % (path, at)
    lines = p.stdout.splitlines()
    lo, hi = max(0, line - 1 - WINDOW), min(len(lines), line + WINDOW)
    if line > len(lines) or norm(quote) not in norm(" ".join(lines[lo:hi])):
        return False, "quote not within %d lines of %s:%d at %s" % (WINDOW, path, line, at)
    return True, "line"


# ---------------------------------------------------------------- inputs

def cand_hash(case, what):
    return hashlib.sha1(("%s\x00%s" % (case, what)).encode("utf-8")).hexdigest()[:8]


def load_candidates(patterns):
    files = []
    for p in patterns:
        files.extend(sorted(glob.glob(p, recursive=True)))
    if not files:
        fail("no candidate file matches %s" % patterns)
    out, seen = [], {}
    for f in files:
        for n, line in enumerate(Path(f).read_text(encoding="utf-8").splitlines(), 1):
            if not line.strip():
                continue
            try:
                d = json.loads(line)
            except ValueError as e:
                fail("%s:%d is not JSON: %s" % (f, n, e))
            for k in ("case", "what", "evidence"):
                if k not in d:
                    fail("%s:%d has no %r" % (f, n, k))
            h = cand_hash(d["case"], d["what"])
            if h in seen:
                seen[h]["also_in"].append(f)
                continue
            d["hash"], d["file"], d["line"], d["also_in"] = h, f.replace("\\", "/"), n, []
            seen[h] = d
            out.append(d)
    return out


def load_cases(catalog):
    cases = {}
    for n, line in enumerate((catalog / "cases.jsonl").read_text(encoding="utf-8").splitlines(), 1):
        if line.strip():
            d = json.loads(line)
            cases[d["id"]] = d
    return cases


# ---------------------------------------------------------------- change points

def older_ranges(cp, cases, sources):
    """Per release line, the closed intervals in which an older form was written, and whether the latest still writes it."""
    per = {}
    def add(line, frm, to, writer, case):
        per.setdefault(line, []).append({"from": frm, "to": to, "writer": writer, "case": case})
    for cid in cp.get("past_cases", []):
        c = cases[cid]
        if c["status"] == "retired":
            continue
        for w in c.get("written_by") or []:
            f = parse_spec(w["from"], sources)
            to = parse_spec(w["to"], sources) if w.get("to") else None
            line = f[0]
            if to and to[0] != line:
                fail("%s: written_by range %r..%r mixes release lines" % (cid, w["from"], w["to"]))
            if to and sources[line].index[to[1]] < sources[line].index[f[1]]:
                fail("%s: written_by range ends before it starts (%r..%r)" % (cid, w["from"], w["to"]))
            add(line, f[1], to[1] if to else None, w["writer"], cid)
    for r in cp.get("older_form", []):
        f = parse_spec(r["from"], sources)
        to = parse_spec(r["to"], sources) if r.get("to") else None
        add(f[0], f[1], to[1] if to else None, r.get("writer", "keys file"), r.get("case"))
    out = {}
    for line, rs in per.items():
        idx = sources[line].index
        rel = sources[line].releases
        closed = sorted({(idx[r["from"]], idx[r["to"]]) for r in rs if r["to"]}, key=lambda x: (x[1], x[0]))
        entry = {
            "latest_still_writes": any(r["to"] is None for r in rs),
            # Every closed interval is a range in which a release wrote a form no later release does: one release inside
            # each is needed. Intervals of different writers stay apart (an ext3 range is not an ext4 range).
            "needs_release_in": [{"from": rel[a], "to": rel[b],
                                  "writers": sorted({r["writer"] for r in rs if r["to"] and idx[r["from"]] == a and idx[r["to"]] == b})}
                                 for a, b in closed],
            "all_writers": sorted({"%s: %s..%s" % (r["writer"], r["from"], r["to"] or "latest") for r in rs}),
        }
        out[line] = entry
    return out


def build(args):
    root = Path(args.src or os.environ.get("CORPUS_SRC") or Path.home() / ".cache" / "corpus-src")
    catalog = Path(args.catalog)
    sources = load_sources(catalog, root)
    cases = load_cases(catalog)
    cands = load_candidates(args.candidates)
    by_hash = {c["hash"]: c for c in cands}
    keys = json.loads(Path(args.keys).read_text(encoding="utf-8"))
    errors = []

    # --- keys file against the inputs
    assigned = {}
    cp_ids, change_keys = set(), set()
    for cp in keys["change_points"]:
        for need in ("id", "change_key", "kind", "what", "past_cases"):
            if need not in cp:
                errors.append("change point %r has no %r" % (cp.get("id", cp.get("change_key")), need))
        if cp["id"] in cp_ids or cp["change_key"] in change_keys:
            errors.append("duplicate change point id or key: %s / %s" % (cp["id"], cp["change_key"]))
        cp_ids.add(cp["id"]); change_keys.add(cp["change_key"])
        for cid in cp.get("past_cases", []) + cp.get("current_cases", []) + cp.get("other_cases", []):
            if cid not in cases:
                errors.append("%s names case %s, which is not in cases.jsonl" % (cp["id"], cid))
        for h in cp.get("candidates", []):
            if h not in by_hash:
                errors.append("%s names candidate %s, which is in no candidate file" % (cp["id"], h))
            elif h in assigned:
                errors.append("candidate %s is in %s and %s" % (h, assigned[h], cp["id"]))
            else:
                assigned[h] = cp["id"]
    past = {cid for cid, c in cases.items() if c.get("superseded_by")}
    in_cp = {}
    for cp in keys["change_points"]:
        for cid in cp.get("past_cases", []):
            if cid in in_cp:
                errors.append("past-form case %s is in %s and %s" % (cid, in_cp[cid], cp["id"]))
            in_cp[cid] = cp["id"]
    for cid in sorted(past - set(in_cp)):
        errors.append("past-form case %s (superseded_by %s) is in no change point" % (cid, cases[cid]["superseded_by"]))
    for cid in sorted(set(in_cp) - past):
        errors.append("%s lists %s as a past-form case, but it has no superseded_by" % (in_cp[cid], cid))

    excluded = {}
    for grp in keys.get("not_change_points", []):
        for h in grp["candidates"]:
            if h not in by_hash:
                errors.append("not_change_points names candidate %s, which is in no candidate file" % h)
            elif h in assigned or h in excluded:
                errors.append("candidate %s is both assigned/excluded twice" % h)
            else:
                excluded[h] = grp
    rejected_decl = {}
    for grp in keys.get("rejected", []):
        for h in grp["candidates"]:
            if h not in by_hash:
                errors.append("rejected names candidate %s, which is in no candidate file" % h)
            elif h in assigned or h in excluded or h in rejected_decl:
                errors.append("candidate %s is classified twice" % h)
            else:
                rejected_decl[h] = grp
    for c in cands:
        h = c["hash"]
        if h not in assigned and h not in excluded and h not in rejected_decl and MARKER.search(c["what"]):
            errors.append("candidate %s (%s) carries a change marker and is not classified: %s" % (h, c["case"], c["what"][:110]))

    # --- verify candidate citations (once per candidate that is used or declared rejected)
    verdict = {}
    def check(c):
        if c["hash"] in verdict:
            return verdict[c["hash"]]
        evs = c["evidence"] if isinstance(c["evidence"], list) else [c["evidence"]]
        res = []
        for ev in evs:
            ok, why = verify_citation(ev, sources)
            res.append({"ok": ok, "why": why, "ref": ev.get("ref") if isinstance(ev, dict) else str(ev),
                        "at": ev.get("at") if isinstance(ev, dict) else None})
        verdict[c["hash"]] = res
        return res

    rejected_rows, notchange_rows = [], []
    for h, grp in sorted(rejected_decl.items()):
        c = by_hash[h]
        rejected_rows.append((h, c["case"], grp["reason"], c["what"]))
    for h, c in sorted(by_hash.items()):
        if h in assigned:
            res = check(c)
            if not any(r["ok"] for r in res):
                rejected_rows.append((h, c["case"], "no citation ties to a source line: " + "; ".join(r["why"] for r in res), c["what"]))
    dead = {r[0] for r in rejected_rows}
    for h, grp in sorted(excluded.items()):
        c = by_hash[h]
        notchange_rows.append((h, c["case"], grp["reason"], c["what"]))
    for h, c in sorted(by_hash.items()):
        if h not in assigned and h not in excluded and h not in rejected_decl:
            notchange_rows.append((h, c["case"], "introduction or description only; no older form stated (no change marker)", c["what"]))

    # --- build the change points
    records = []
    for cp in keys["change_points"]:
        cs = cp.get("past_cases", []) + cp.get("current_cases", []) + cp.get("other_cases", [])
        feats = {cases[c]["feature"] for c in cs if c in cases}
        allowed = set(cp.get("areas", []))
        if allowed:
            if not feats <= allowed:
                errors.append("%s: cases come from %s, outside the declared areas %s" % (cp["id"], sorted(feats), sorted(allowed)))
            if len(feats) > 1 and not cp.get("area_reason"):
                errors.append("%s: several areas %s without an area_reason" % (cp["id"], sorted(feats)))
        elif len(feats) > 1:
            errors.append("%s: cases come from unrelated areas %s (declare areas and area_reason if they are related)" % (cp["id"], sorted(feats)))
        for cid in cp.get("past_cases", []):
            c = cases[cid]
            tgt = c["superseded_by"]
            if tgt not in cs and tgt not in cases:
                errors.append("%s: %s is superseded_by %s, which is not a case" % (cp["id"], cid, tgt))
        ranges = older_ranges(cp, cases, sources)
        at = {}
        for spec in cp.get("at", []):
            line, tag, _ = parse_spec(spec, sources)
            at.setdefault(line, []).append(tag)
        for line in at:
            at[line] = sorted(set(at[line]), key=lambda t: sources[line].index[t])
        discrepancies = []
        for line, r in ranges.items():
            declared = at.get(line, [])
            for iv in r["needs_release_in"]:
                nxt = sources[line].index[iv["to"]] + 1
                after = sources[line].releases[nxt] if nxt < len(sources[line].releases) else None
                if after not in declared:
                    discrepancies.append("%s: an older form is written up to %s (%s), the next release is %s, the change point declares %s" % (line, iv["to"], "; ".join(iv["writers"]), after, declared or "none"))
        cand_recs, tied, extra_recs = [], 0, []
        for h in cp.get("candidates", []):
            c = by_hash[h]
            res = verdict.get(h) or check(c)
            ok = any(r["ok"] for r in res)
            tied += 1 if ok else 0
            cand_recs.append({"hash": h, "case": c["case"], "file": c["file"], "line": c["line"], "what": c["what"], "tied": ok,
                              "citations": [{"ref": r["ref"], "at": r["at"], "ok": r["ok"], "why": r["why"]} for r in res]})
        for ev in cp.get("extra_evidence", []):
            ok, why = verify_citation(ev, sources)
            if not ok:
                errors.append("%s: extra evidence %r fails: %s" % (cp["id"], ev.get("ref"), why))
            tied += 1 if ok else 0
            extra_recs.append({"ref": ev["ref"], "at": ev["at"], "quote": ev["quote"], "claim": ev.get("claim"), "ok": ok, "why": why})
        case_cites = []
        for cid in cp.get("past_cases", []):
            for s in cases[cid].get("source", []):
                ok, why = verify_citation(s, sources)
                case_cites.append({"case": cid, "ref": s["ref"], "at": s["at"], "ok": ok, "why": why})
                if len(case_cites) >= 3:
                    break
            if len(case_cites) >= 3:
                break
        if not tied and not any(c["ok"] for c in case_cites):
            errors.append("%s: no citation of its candidates, its extra evidence or its past-form cases checks against the source" % cp["id"])
        spot = next(({"ref": r["ref"], "at": r["at"], "via": "candidate " + cr["hash"]} for cr in cand_recs for r in cr["citations"] if r["ok"]), None) \
            or next(({"ref": e["ref"], "at": e["at"], "via": "extra evidence"} for e in extra_recs if e["ok"]), None) \
            or next(({"ref": r["ref"], "at": r["at"], "via": "past-form case " + r["case"]} for r in case_cites if r["ok"]), None)
        rec = {
            "id": cp["id"],
            "change_key": cp["change_key"],
            "kind": cp["kind"],
            "what": cp["what"],
            "areas": sorted(feats),
            "at": at,
            "older_form": ranges,
            "cases": {
                "past": [c for c in cp.get("past_cases", []) if cases[c]["status"] != "retired"],
                "past_retired": [c for c in cp.get("past_cases", []) if cases[c]["status"] == "retired"],
                "current": cp.get("current_cases", []),
                "other": cp.get("other_cases", []),
            },
            "candidates": cand_recs,
            "extra_evidence": extra_recs,
            "past_case_citations": case_cites,
            "spot_check": spot,
            "discrepancies": discrepancies + cp.get("discrepancies", []),
            "notes": cp.get("notes", ""),
        }
        records.append(rec)

    if errors:
        for e in errors:
            print("change-points.py: " + e, file=sys.stderr)
        sys.exit(1)

    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    records.sort(key=lambda r: r["id"])
    write(out / "out.jsonl", "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in records))
    tsv = lambda rows, head: "\t".join(head) + "\n" + "".join("\t".join(str(x).replace("\t", " ").replace("\n", " ") for x in r) + "\n" for r in rows)
    write(out / "rejected.tsv", tsv(sorted(rejected_rows), ["candidate", "case", "reason", "claim"]))
    write(out / "not-change-points.tsv", tsv(sorted(notchange_rows), ["candidate", "case", "reason", "claim"]))
    rel = {n: {"cutoff": s.cutoff, "latest": s.latest, "releases": s.releases} for n, s in sorted(sources.items())}
    write(out / "releases.json", json.dumps(rel, indent=1) + "\n")
    print("change points: %d; candidates: %d (assigned %d, rejected %d, not a change point %d)" %
          (len(records), len(cands), len(assigned) - len([1 for h in assigned if h in dead]), len(rejected_rows), len(notchange_rows)))


def write(path, text):
    tmp = Path(str(path) + ".tmp")
    tmp.write_text(text, encoding="utf-8", newline="\n")
    for i in range(20):
        try:
            os.replace(tmp, path)
            return
        except PermissionError:
            import time
            time.sleep(0.25)
    fail("cannot replace %s" % path)


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--catalog", required=True, help="catalog/<fs> folder")
    ap.add_argument("--keys", help="the change-keys JSON file")
    ap.add_argument("--candidates", nargs="+", required=True, help="candidate files or globs")
    ap.add_argument("--out", help="output folder")
    ap.add_argument("--cache", help="file that keeps citation checks between runs (delete it after the trees change)")
    ap.add_argument("--src", help="corpus source root (default $CORPUS_SRC or ~/.cache/corpus-src)")
    ap.add_argument("--list-candidates", action="store_true", help="print hash, file and text of every candidate and exit")
    args = ap.parse_args()
    if args.list_candidates:
        for c in load_candidates(args.candidates):
            print("%s\t%s\t%s\t%s\t%s" % (c["hash"], "M" if MARKER.search(c["what"]) else "-", c["file"].split("/")[-2], c["case"], c["what"]))
        return
    if not args.keys or not args.out:
        fail("--keys and --out are required")
    cache = Path(args.cache) if args.cache else None
    if cache and cache.exists():
        CACHE.update(json.loads(cache.read_text(encoding="utf-8")))
    try:
        build(args)
    finally:
        if cache:
            cache.write_text(json.dumps(CACHE), encoding="utf-8")


if __name__ == "__main__":
    main()
