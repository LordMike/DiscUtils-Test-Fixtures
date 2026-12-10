#!/usr/bin/env python3
"""Check, group and count one wave of adversarial auditors' findings (corpus-audit).

Usage, from the repository root:
    python tools/corpus/common/audit-check.py --fs <fs> --wave <n> [--batch 15] [--repo-root .]
        [--src-root "${CORPUS_SRC:-$HOME/.cache/corpus-src}"]
    python tools/corpus/common/audit-check.py --fs <fs> --wave <n> --stats [--repo-root .]

Python 3.9+, stdlib only.

Check mode reads every <auditor>/findings.jsonl of .corpus-work/<fs>/audit/wave-<n>/ (auditors without DONE are listed and skipped)
and checks each finding by script, before any judge sees it:
  - it parses and has the keys of its kind (`wrong`, `missing` or `silent`; see the auditor brief);
  - `record` exists in the catalog (required for `wrong`), and `catalog_says` occurs in that record (whitespace and case ignored);
  - `source` (`tree:path:line` or `tree:path:first-last`) names a file of a source in sources.json, and `quote` occurs in those lines,
    three lines of slack either side (whitespace ignored; no ellipsis).
A finding that fails is dropped with its reason. The rest are grouped: `wrong` and `silent` by record and top-level field, `missing` by
source file and 60-line window. Writes checked.jsonl (every finding with id, status, reason, group), groups.jsonl (one line per group
with its findings) and judge/batch-<j>.jsonl (groups in batches of --batch for the judges).

Stats mode adds the judges' answers, judge/verdicts-<j>.jsonl (`{"group", "verdict": "confirmed"|"rejected"|"spec-silent",
"severity": "major"|"minor"|null, "why", "evidence"}`), and prints the wave's numbers: findings raw, dropped by check, groups,
confirmed (major, minor), rejected, spec-silent; confirmed per auditor kind and per lens; and, over twin pairs, the confirmed groups
each twin found and both found, with the Chapman estimate of confirmed problems in those slices that neither found. Appends the
line to .corpus-work/<fs>/audit/waves.tsv. Exit 1 while a group has no verdict.
"""
import argparse
import json
import os
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

SRC = re.compile(r"^([^:]+):(.+?):(\d+)(?:-(\d+))?$")
KEYS = {"wrong": ("record", "field", "catalog_says", "source", "quote", "problem", "test_impact"),
        "missing": ("source", "quote", "problem", "test_impact"),
        "silent": ("record", "source", "quote", "problem")}


def norm(s):
    return re.sub(r"\s+", " ", str(s)).strip().lower()


def load_jsonl(p):
    out = []
    if p.exists():
        for ln in p.read_text(encoding="utf-8").splitlines():
            if ln.strip():
                out.append(json.loads(ln))
    return out


def source_roots(cat, src_root):
    sources = json.loads((cat / "sources.json").read_text(encoding="utf-8"))
    roots = {}
    for s in sources.get("sources", []):
        name = s.get("name")
        for ver in (s.get("tag"), s.get("version"), s.get("commit")):
            if name and ver and (src_root / name / str(ver)).is_dir():
                roots[name] = src_root / name / str(ver)
                break
    return roots


def check(a):
    repo, src_root = Path(a.repo_root).resolve(), Path(a.src_root)
    cat = repo / "catalog" / a.fs
    wave_dir = repo / ".corpus-work" / a.fs / "audit" / f"wave-{a.wave}"
    manifest = json.loads((wave_dir / "wave.json").read_text(encoding="utf-8"))
    records = {}
    for fn in ("cases.jsonl", "invariants.jsonl", "writer-recipes.jsonl", "ledger.jsonl"):
        for r in load_jsonl(cat / fn):
            records[r["id"]] = r
    roots = source_roots(cat, src_root)
    file_cache = {}
    checked, not_done = [], []
    for au in manifest["auditors"]:
        d = wave_dir / au["auditor"]
        if not (d / "DONE").exists():
            not_done.append(au["auditor"])
            continue
        for k, ln in enumerate((d / "findings.jsonl").read_text(encoding="utf-8").splitlines() if (d / "findings.jsonl").exists() else []):
            if not ln.strip():
                continue
            f = {"id": f"{au['auditor']}-{k + 1}", "auditor": au["auditor"], "auditor_kind": au["kind"], "lens": au["lens"]}
            reason = None
            try:
                f.update(json.loads(ln))
            except ValueError:
                reason = "not JSON"
            kind = f.get("kind")
            if not reason and kind not in KEYS:
                reason = f"kind {kind!r}"
            if not reason:
                miss = [x for x in KEYS[kind] if not f.get(x)]
                if miss:
                    reason = "missing " + ",".join(miss)
            rec = f.get("record")
            if not reason and rec and rec not in records:
                reason = f"no record {rec}"
            if not reason and kind == "wrong" and norm(f["catalog_says"]) not in norm(json.dumps(records[rec], ensure_ascii=False)):
                reason = "catalog_says not in record"
            if not reason:
                m = SRC.match(str(f["source"]).strip())
                if not m or m.group(1) not in roots:
                    reason = "source not tree:path:line of a source"
                else:
                    p = roots[m.group(1)] / m.group(2)
                    if p not in file_cache:
                        file_cache[p] = p.read_text(encoding="utf-8", errors="replace").splitlines() if p.is_file() else None
                    lines = file_cache[p]
                    if lines is None:
                        reason = "no such file"
                    else:
                        s, e = int(m.group(3)), int(m.group(4) or m.group(3))
                        window = norm(" ".join(lines[max(0, s - 4):e + 3]))
                        q = norm(f["quote"])
                        if "..." in q or "…" in q or not q or q not in window:
                            reason = "quote not at the cited lines"
                        f["_file"], f["_line"] = f"{m.group(1)}:{m.group(2)}", s
            if reason:
                f["status"], f["reason"] = "dropped", reason
            else:
                f["status"] = "kept"
                if kind == "missing":
                    f["group"] = f"missing|{f['_file']}|{f['_line'] // 60}"
                else:
                    field = re.split(r"[.\[]", str(f.get("field") or "-"))[0]
                    f["group"] = f"{kind}|{rec}|{field}"
            f.pop("_file", None)
            f.pop("_line", None)
            checked.append(f)
    groups = defaultdict(list)
    for f in checked:
        if f["status"] == "kept":
            groups[f["group"]].append(f)
    (wave_dir / "checked.jsonl").write_text("".join(json.dumps(f, ensure_ascii=False) + "\n" for f in checked), encoding="utf-8")
    glines = [{"group": g, "findings": fs} for g, fs in sorted(groups.items())]
    (wave_dir / "groups.jsonl").write_text("".join(json.dumps(g, ensure_ascii=False) + "\n" for g in glines), encoding="utf-8")
    jd = wave_dir / "judge"
    jd.mkdir(exist_ok=True)
    for old in jd.glob("batch-*.jsonl"):
        old.unlink()
    for j in range(0, len(glines), a.batch):
        (jd / f"batch-{j // a.batch + 1}.jsonl").write_text(
            "".join(json.dumps(g, ensure_ascii=False) + "\n" for g in glines[j:j + a.batch]), encoding="utf-8")
    reasons = Counter(f["reason"] for f in checked if f["status"] == "dropped")
    print(f"wave {a.wave}: {len(checked)} findings from {len(manifest['auditors']) - len(not_done)} auditors; "
          f"{sum(reasons.values())} dropped by check; {len(glines)} groups in {(len(glines) + a.batch - 1) // a.batch} judge batches")
    for r, c in reasons.most_common():
        print(f"  dropped {c}: {r}")
    if not_done:
        print("not done (skipped): " + " ".join(not_done))


def chapman(n1, n2, m):
    return (n1 + 1) * (n2 + 1) / (m + 1) - 1


def stats(a):
    repo = Path(a.repo_root).resolve()
    audit = repo / ".corpus-work" / a.fs / "audit"
    wave_dir = audit / f"wave-{a.wave}"
    manifest = json.loads((wave_dir / "wave.json").read_text(encoding="utf-8"))
    checked = load_jsonl(wave_dir / "checked.jsonl")
    groups = {g["group"]: g for g in load_jsonl(wave_dir / "groups.jsonl")}
    verdicts = {}
    for p in sorted((wave_dir / "judge").glob("verdicts-*.jsonl")):
        for v in load_jsonl(p):
            verdicts[v["group"]] = v
    missing = [g for g in groups if g not in verdicts]
    conf = {g for g, v in verdicts.items() if v.get("verdict") == "confirmed"}
    sev = Counter(verdicts[g].get("severity") for g in conf)
    vc = Counter(v.get("verdict") for g, v in verdicts.items() if g in groups)
    by_kind, by_lens, found_by = Counter(), Counter(), defaultdict(set)
    for g in conf:
        auds = {f["auditor"] for f in groups[g]["findings"]}
        for f in groups[g]["findings"]:
            found_by[f["auditor"]].add(g)
        for k in {f["auditor_kind"] for f in groups[g]["findings"]}:
            by_kind[k] += 1
        for l in {f["lens"] for f in groups[g]["findings"]}:
            by_lens[l] += 1
    n1 = n2 = m = 0
    for au in manifest["auditors"]:
        if "twin_of" in au:
            A, B = found_by[au["twin_of"]], found_by[au["auditor"]]
            n1, n2, m = n1 + len(A), n2 + len(B), m + len(A & B)
    dropped = sum(1 for f in checked if f["status"] == "dropped")
    line = (f"wave {a.wave}\tauditors {len(manifest['auditors'])}\tfindings {len(checked)}\tdropped {dropped}\tgroups {len(groups)}\t"
            f"confirmed {len(conf)} (major {sev.get('major', 0)}, minor {sev.get('minor', 0)})\trejected {vc.get('rejected', 0)}\t"
            f"spec-silent {vc.get('spec-silent', 0)}\tunjudged {len(missing)}")
    print(line.replace("\t", "; "))
    print("confirmed by auditor kind: " + ", ".join(f"{k} {c}" for k, c in by_kind.most_common()))
    for l, c in by_lens.most_common():
        print(f"  lens {c}: {l}")
    # per noise mode: findings written, dropped by check, confirmed groups found (major), per auditor
    mode_of = {au["auditor"]: au.get("noise_mode", manifest.get("noise")) for au in manifest["auditors"]}
    per = defaultdict(lambda: [0, 0, 0, 0, 0])  # auditors, findings, dropped, confirmed, major
    for au, m in mode_of.items():
        per[m][0] += 1
        per[m][3] += len(found_by[au])
        per[m][4] += sum(1 for g in found_by[au] if verdicts[g].get("severity") == "major")
    for f in checked:
        per[mode_of[f["auditor"]]][1] += 1
        per[mode_of[f["auditor"]]][2] += f["status"] == "dropped"
    for m, (n, fi, dr, co, ma) in sorted(per.items()):
        print(f"noise {m}: {n} auditors, {fi} findings ({dr} dropped by check), {co} confirmed ({ma} major), "
              f"{co / n:.1f} confirmed per auditor")
    if n1 or n2:
        est = chapman(n1, n2, m)
        union = n1 + n2 - m
        print(f"twins: first twin {n1}, second twin {n2}, both {m}; estimated confirmed problems in the twins' slices {est:.1f}, "
              f"of which neither found about {max(0.0, est - union):.1f}")
        line += f"\ttwins {n1}/{n2}/{m}\tmissed-est {max(0.0, est - union):.1f}"
    if not missing:
        wt = audit / "waves.tsv"
        old = [l for l in (wt.read_text(encoding="utf-8").splitlines() if wt.exists() else []) if not l.startswith(f"wave {a.wave}\t")]
        wt.write_text("\n".join(old + [line]) + "\n", encoding="utf-8")
    else:
        print(f"{len(missing)} group(s) without a verdict")
        sys.exit(1)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--fs", required=True)
    ap.add_argument("--wave", type=int, required=True)
    ap.add_argument("--stats", action="store_true")
    ap.add_argument("--batch", type=int, default=15)
    ap.add_argument("--repo-root", default=".")
    ap.add_argument("--src-root", default=os.environ.get("CORPUS_SRC", str(Path.home() / ".cache/corpus-src")))
    a = ap.parse_args()
    (stats if a.stats else check)(a)


if __name__ == "__main__":
    main()
