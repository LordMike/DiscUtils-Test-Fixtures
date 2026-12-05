#!/usr/bin/env python3
"""Merge the area invariant files into catalog/ext4/invariants.jsonl (corpus-invariants, after step 2, step 3 map).

Dry run by default; with --apply it writes
    catalog/ext4/invariants.jsonl
    catalog/ext4/invariants/map.tsv
    catalog/ext4/work/invariants/merge.log.md
Run it from the repository root. The output depends only on the input files, so a second run changes nothing.

Inputs
    catalog/ext4/work/invariants/<AREA>.jsonl, <AREA>.map.tsv   the 14 area files
    catalog/ext4/work/invariants/merge-new.jsonl                invariants written at the merge (leads, rules other areas owed)
    catalog/ext4/work/invariants/merge-decisions.json           aliases, edits, retired-case redirects, lead coverage, notes
    catalog/ext4/work/invariants/leads.jsonl                    failure cases retired from the feature catalog
    catalog/ext4/work/invariants/assign.tsv                     primary area of each list item
    catalog/ext4/cases.jsonl                                    final case list (read only)

Steps
    1. Duplicates: an alias in merge-decisions.json is folded into the kept record (applies_to_cases, evidence, checkers,
       examples and sources are unioned) and every map row that named the alias is rewritten to the kept ID(s).
    2. Leads: every lead must be covered by an existing or a new invariant (merge-decisions.json "leads").
    3. New invariants are added; edits (narrowed rules, corrected `since`, extra sources) are applied.
    4. applies_to_cases is resolved against the final case list: retired cases are replaced by their redirect, IDs that do
       not exist fail the run.
    5. The five lists are mapped (catalog/ext4/invariants/map.tsv) and checked with check_map.py.
"""
import argparse
import json
import re
import subprocess
import sys
import tempfile
from collections import Counter, OrderedDict, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
sys.path.insert(0, str(HERE))
import check_map  # noqa: E402

WORK = ROOT / "catalog/ext4/work/invariants"
CASES = ROOT / "catalog/ext4/cases.jsonl"
OUT_INV = ROOT / "catalog/ext4/invariants.jsonl"
OUT_MAP = ROOT / "catalog/ext4/invariants/map.tsv"
OUT_LOG = WORK / "merge.log.md"
LINT = ROOT / "tools/corpus/common/lint-catalog.py"
AREAS = ["SUPER", "GROUPS", "INODE", "EXTENTS", "DIR", "HTREE", "INLINE", "XATTR", "JOURNAL", "FASTCOMMIT", "ORPHAN", "QUOTA", "CRYPT", "VERITY"]
KEYS = ["id", "rule", "class", "class_evidence", "checker", "applies_to_cases", "break", "expected", "examples", "since", "source"]
ID_RE = re.compile(r"EXT4-INV-[A-Z]+-\d{3}")
UNION_ALL = ["applies_to_cases", "class_evidence", "checker", "examples", "source"]


class MergeError(Exception):
    pass


def jsonl(path):
    out = []
    with open(path, encoding="utf8") as f:
        for n, line in enumerate(f, 1):
            if line.strip():
                try:
                    out.append(json.loads(line))
                except json.JSONDecodeError as exc:
                    raise MergeError(f"{path}:{n}: {exc}")
    return out


def tsv(path):
    return check_map.read_all(path)


def dedupe(items):
    """Order-preserving dedupe of strings or of citation dicts (by kind and ref)."""
    seen, out = set(), []
    for it in items:
        key = (it.get("kind"), it.get("ref")) if isinstance(it, dict) else it
        if key not in seen:
            seen.add(key)
            out.append(it)
    return out


def id_sort_key(i):
    m = re.match(r"EXT4-INV-([A-Z]+)-(\d+)$", i)
    return (AREAS.index(m.group(1)), int(m.group(2)))


def area_of(i):
    return i.split("-")[2]


def build(args):
    notes = []
    dec = json.loads((WORK / "merge-decisions.json").read_text(encoding="utf8"))
    cases = {c["id"]: c for c in jsonl(CASES)}

    # ---- load the area records
    recs = OrderedDict()
    for area in AREAS:
        for r in jsonl(WORK / f"{area}.jsonl"):
            if r["id"] in recs:
                raise MergeError(f"duplicate id {r['id']}")
            if area_of(r["id"]) != area:
                raise MergeError(f"{r['id']} found in {area}.jsonl")
            recs[r["id"]] = r
    base_count = len(recs)
    base_by_area = Counter(area_of(i) for i in recs)

    # ---- 1. aliases
    aliases = dec["aliases"]
    targets = {}
    for a, spec in aliases.items():
        if a not in recs:
            raise MergeError(f"alias {a} is not an area invariant")
        t = spec["into"]
        for x in t:
            if x in aliases:
                raise MergeError(f"alias {a} points at alias {x}")
            if x not in recs:
                raise MergeError(f"alias {a} points at missing {x}")
        targets[a] = t
    for a, spec in aliases.items():
        kept = recs[spec["into"][0]]
        src = recs[a]
        for field in spec.get("union", UNION_ALL):
            kept[field] = dedupe(list(kept[field]) + list(src[field]))
    for a in aliases:
        del recs[a]

    # ---- 3. new invariants
    new_recs = jsonl(WORK / "merge-new.jsonl")
    for r in new_recs:
        if r["id"] in recs or r["id"] in aliases:
            raise MergeError(f"new invariant {r['id']} collides with an existing id")
        recs[r["id"]] = r

    # ---- edits
    edit_log = []
    for i, ed in dec["edits"].items():
        if i not in recs:
            raise MergeError(f"edit for missing {i}")
        r = recs[i]
        for field, value in ed.get("set", {}).items():
            r[field] = value
        for field, key in (("source", "source_add"), ("class_evidence", "class_evidence_add"), ("checker", "checker_add"), ("examples", "examples_add")):
            if key in ed:
                r[field] = dedupe(list(r[field]) + ed[key])
        if "applies_add" in ed:
            r.setdefault("applies_to_cases", [])
            r["applies_to_cases"] = list(r["applies_to_cases"]) + ed["applies_add"]
        edit_log.append((i, ed))

    # ---- 4. applies_to_cases
    redirect = dec["retired_redirect"]
    redirected = Counter()
    empty = []
    for i, r in recs.items():
        out = []
        for c in r["applies_to_cases"]:
            if c not in cases:
                raise MergeError(f"{i}: case {c} does not exist")
            if cases[c]["status"] == "hypothesis":
                out.append(c)
            else:
                if c not in redirect:
                    raise MergeError(f"{i}: case {c} is {cases[c]['status']} and has no redirect")
                redirected[c] += 1
                for t in redirect[c]:
                    if t not in cases or cases[t]["status"] != "hypothesis":
                        raise MergeError(f"redirect {c} -> {t}: target is not a live case")
                    out.append(t)
        r["applies_to_cases"] = sorted(set(out))
        if not r["applies_to_cases"]:
            empty.append(i)
    unexpected_empty = [i for i in empty if i not in dec["empty_applies_ok"]]
    if unexpected_empty:
        raise MergeError("empty applies_to_cases: " + ", ".join(unexpected_empty))

    # ---- field checks
    for i, r in recs.items():
        for k in KEYS:
            if k not in r:
                raise MergeError(f"{i}: missing {k}")
        if r["class"] not in ("strict", "lenient"):
            raise MergeError(f"{i}: class {r['class']}")
        if set(r["expected"]) != {"strict", "lenient"} or not set(r["expected"].values()) <= {"error", "tolerate"}:
            raise MergeError(f"{i}: expected {r['expected']}")
        if not r["class_evidence"] or not r["break"].get("how") or not r["source"]:
            raise MergeError(f"{i}: empty class_evidence, break or source")
    ordered = [recs[i] for i in sorted(recs, key=id_sort_key)]
    ordered = [OrderedDict((k, r[k]) for k in KEYS) for r in ordered]

    # ---- 2. leads
    leads = jsonl(WORK / "leads.jsonl")
    lead_rows = []
    if len(dec["leads"]) != len(leads) or [d["lead"] for d in dec["leads"]] != list(range(len(leads))):
        raise MergeError("merge-decisions.json must hold one entry per lead, in order")
    for d, lead in zip(dec["leads"], leads):
        for x in d["covered_by"]:
            if x not in recs:
                raise MergeError(f"lead {d['lead']}: {x} is not an invariant")
        lead_rows.append((d["lead"], lead["from"], lead["rule"], d["covered_by"], d["new"]))

    # ---- 5. map
    assign = {}
    for row in tsv(WORK / "assign.tsv")[1:]:
        assign[(row[0], row[1])] = row[2]
    area_rows = defaultdict(list)
    for area in AREAS:
        for row in tsv(WORK / f"{area}.map.tsv"):
            if len(row) < 3 or (row[0], row[1]) == ("list", "item"):
                continue
            area_rows[(row[0], row[1])].append((area, row[2].strip()))
    lists = check_map.load_lists()
    final_ids = set(recs)
    rewritten = Counter()
    multi = 0
    map_rows = []
    override = dec["map_override"]
    for name in check_map.LISTS:
        done = set()
        for item in lists[name]:
            if item in done:
                continue
            done.add(item)
            key = (name, item)
            rows = area_rows.get(key, [])
            okey = f"{name}\t{item}"
            if okey in override:
                map_rows.append((name, item, override[okey]))
                continue
            if not rows:
                continue  # reported as unmapped by the check
            if len(rows) > 1:
                multi += 1
            ids, reasons = [], []
            for area, value in rows:
                if value.startswith("set-aside:"):
                    reasons.append((area, value))
                    continue
                for i in ID_RE.findall(value):
                    new_ids = targets.get(i, [i])
                    if i in targets:
                        rewritten[i] += 1
                    ids.extend(x for x in new_ids if x in final_ids)
            ids = sorted(set(ids), key=id_sort_key)
            if ids:
                map_rows.append((name, item, ",".join(ids)))
            else:
                primary = assign.get(key)
                pick = next((v for a, v in reasons if a == primary), reasons[0][1] if reasons else "")
                map_rows.append((name, item, pick))
    problems = check_map.check(map_rows, lists, final_ids)
    check_lines, check_bad = check_map.report(problems, lists, map_rows, final_ids)

    return dict(dec=dec, cases=cases, recs=recs, ordered=ordered, base_count=base_count, base_by_area=base_by_area, aliases=aliases,
                targets=targets, new_recs=new_recs, edit_log=edit_log, redirected=redirected, empty=empty, lead_rows=lead_rows,
                map_rows=map_rows, check_lines=check_lines, check_bad=check_bad, rewritten=rewritten, multi=multi, lists=lists)


def dump_jsonl(records):
    return "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in records)


def dump_map(rows):
    return "list\titem\tinvariant_ids_or_reason\n" + "".join(f"{a}\t{b}\t{c}\n" for a, b, c in rows)


def run_lint(text):
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / "invariants.jsonl"
        p.write_text(text, encoding="utf8", newline="\n")
        res = subprocess.run([sys.executable, str(LINT), str(p)], capture_output=True, text=True, encoding="utf8")
    out = (res.stdout + res.stderr).strip()
    return res.returncode, out.replace(str(p), "catalog/ext4/invariants.jsonl")


def short(text, n=150):
    text = " ".join(text.split())
    return text if len(text) <= n else text[: n - 3] + "..."


def make_log(s, lint_rc, lint_out):
    ordered, dec = s["ordered"], s["dec"]
    L = []
    w = L.append
    w("# ext4 invariants merge log")
    w("")
    w("Written by `tools/corpus/ext4/invariants/merge.py --apply`. Inputs: the 14 area files in `catalog/ext4/work/invariants/`, "
      "`leads.jsonl` (54 leads), `merge-new.jsonl`, `merge-decisions.json`, the merged `catalog/ext4/cases.jsonl` (784 records, read only).")
    w("")
    w(f"Result: `catalog/ext4/invariants.jsonl` holds {len(ordered)} invariants: {s['base_count']} written by the areas, "
      f"minus {len(s['aliases'])} folded into another record, plus {len(s['new_recs'])} written at the merge.")
    w("")
    w("## Invariants by area and class")
    w("")
    w("| Area | written by area | folded away | new | final | strict | lenient |")
    w("|---|---|---|---|---|---|---|")
    fin = Counter((area_of(r["id"]), r["class"]) for r in ordered)
    folded = Counter(area_of(a) for a in s["aliases"])
    newc = Counter(area_of(r["id"]) for r in s["new_recs"])
    tot = Counter()
    for a in AREAS:
        row = [s["base_by_area"][a], folded[a], newc[a], fin[(a, "strict")] + fin[(a, "lenient")], fin[(a, "strict")], fin[(a, "lenient")]]
        tot.update(dict(enumerate(row)))
        w(f"| {a} | " + " | ".join(str(x) for x in row) + " |")
    w("| **all** | " + " | ".join(f"**{tot[i]}**" for i in range(6)) + " |")
    w("")
    w("## 1. Duplicates across areas")
    w("")
    w("Found by script (pairs from different areas with similar rule text, the same problem code or the same kernel function, "
      "and the list rows two areas mapped differently), then decided by reading both records. The alias is removed; the kept record gets "
      "the union of `applies_to_cases`, `class_evidence`, `checker`, `examples` and `source`; every map row that named the alias now names the kept ID.")
    w("")
    w("| Alias (removed) | Kept | Reason |")
    w("|---|---|---|")
    for a, spec in s["aliases"].items():
        w(f"| {a} | {', '.join(spec['into'])} | {spec['reason']} |")
    w("")
    w("Pairs read and kept as separate records:")
    w("")
    for k in dec["kept_separate"]:
        w(f"- {', '.join(k['ids'])}: {k['reason']}")
    w("")
    w("Notes from the orchestrator that name overlaps: INV-HTREE-022/023 versus INODE-036 (INODE-036 folded into HTREE-023; HTREE-022 is another rule); "
      "INODE-037..041 versus XATTR, INLINE and HTREE (037, 038, 039 folded into XATTR-018, -024, -019; 040 into INLINE-005; 041 is a "
      "class variant of HTREE-002 and stays); JOURNAL-043 versus FASTCOMMIT (no FASTCOMMIT twin; the record stays and now names FASTCOMMIT-001 and -002); "
      "DIR rows that map to HTREE invariants (HTREE-020 folded into DIR-028 and DIR-029; HTREE-003 and -011 stay).")
    w("")
    w("Edits to area records made at the merge:")
    w("")
    for i, ed in s["edit_log"]:
        parts = [k for k in ("set", "source_add", "class_evidence_add", "examples_add", "applies_add") if k in ed]
        w(f"- {i}: {', '.join(parts)}" + (f". {ed['note']}" if ed.get("note") else ""))
    w("")
    w("## 2. Leads (54 failure cases retired from the feature catalog)")
    w("")
    n_new = sum(1 for r in s["lead_rows"] if r[4])
    w(f"{len(s['lead_rows']) - n_new} leads are covered by an existing invariant; {n_new} became new invariants "
      f"({', '.join(sorted({x for r in s['lead_rows'] for x in r[4]}))}).")
    w("")
    w("| # | from | lead (shortened) | covered by | new |")
    w("|---|---|---|---|---|")
    for i, frm, rule, cov, new in s["lead_rows"]:
        w(f"| {i} | {frm} | {short(rule, 110).replace('|', '/')} | {', '.join(c[9:] for c in cov)} | {'yes' if new else ''} |")
    w("")
    w("## 3. Rules other areas were to write")
    w("")
    for n in dec["notes_rules"]:
        ids = ", ".join(i[9:] for i in n["ids"])
        w(f"- {n['rule']}: {n['status']}" + (f" ({ids})" if ids else ""))
    w("")
    w("## 4. applies_to_cases against the final case list")
    w("")
    w(f"Every `applies_to_cases` entry exists in `cases.jsonl`. Retired cases that invariants named were replaced by the kept cases in "
      f"`merge-decisions.json` `retired_redirect` ({sum(s['redirected'].values())} references to {len(s['redirected'])} retired cases). "
      "Cases added to the empty lists named in the notes: DIR-034 (lost+found), DIR-039 (inline symlink), GROUPS-033..035 (bad blocks inode), "
      "VERITY-001 (inline conversion, VERITY-015), plus EXTENTS-023, JOURNAL-026, -027 and -043.")
    w("")
    for i in s["empty"]:
        w(f"- {i} still names no case: {dec['empty_applies_ok'][i]}.")
    w(f"- The case EXT4-INLINE-029 named in the notes does not exist; VERITY-015 (small inline file converted when verity is enabled) is used.")
    w("")
    w("## 5. Map check")
    w("")
    w(f"`catalog/ext4/invariants/map.tsv` has one row per list item ({len(s['map_rows'])} rows). Items that two areas mapped "
      f"({s['multi']} tests) take the union of the invariant IDs, else the primary area's set-aside reason. "
      f"{sum(1 for r in s['map_rows'] if r[2].startswith('set-aside:'))} rows are set aside, "
      f"{sum(1 for r in s['map_rows'] if not r[2].startswith('set-aside:'))} map to invariants. `check_map.py` output:")
    w("")
    w("```")
    L.extend(s["check_lines"])
    w("```")
    w("")
    w("## 6. Lint")
    w("")
    w("`python tools/corpus/common/lint-catalog.py catalog/ext4/invariants.jsonl`:")
    w("")
    w("```")
    w(lint_out if lint_out else "(no output)")
    w(f"exit code {lint_rc}")
    w("```")
    w("")
    w("## 7. Class not settled (for the check step)")
    w("")
    w("Gathered from the area logs, `wave2-notes.md` and the merge. The check step reads the other reference for each. "
      "Notes by the orchestrator: a kernel check that fires only on allocate, free or lazy-init paths does not make a rule strict; a kernel "
      "refusal that applies only to read-write mounts counts as tolerated for the class (flag for user review).")
    w("")
    for c in dec["class_not_settled"]:
        ids = []
        for x in c["ids"]:
            full = "EXT4-INV-" + x
            if full in s["targets"]:
                ids.append(f"{x} (now {', '.join(t[9:] for t in s['targets'][full])})")
            else:
                ids.append(x)
        w(f"- {', '.join(ids)}: {c['why']}")
    w("")
    w("Tests whose expected exit status the JOURNAL worker could not match to a rule: `j_corrupt_revoke_csum`, `j_corrupt_descr_tid` "
      "(both expect exit 0); check them at the check step.")
    w("")
    return "\n".join(L) + "\n"


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--apply", action="store_true", help="write the output files (default: dry run)")
    args = ap.parse_args()
    try:
        s = build(args)
    except MergeError as exc:
        print("merge failed:", exc, file=sys.stderr)
        return 2
    inv_text = dump_jsonl(s["ordered"])
    lint_rc, lint_out = run_lint(inv_text)
    log = make_log(s, lint_rc, lint_out)
    outputs = [(OUT_INV, inv_text), (OUT_MAP, dump_map(s["map_rows"])), (OUT_LOG, log)]
    print(f"invariants: {len(s['ordered'])} (area files {s['base_count']}, folded {len(s['aliases'])}, new {len(s['new_recs'])})")
    print(f"map rows: {len(s['map_rows'])}; check_map: {'clean' if not s['check_bad'] else str(s['check_bad']) + ' problem(s)'}")
    print(f"lint: exit {lint_rc}" + (("\n" + lint_out) if lint_rc else ""))
    changed = 0
    for path, text in outputs:
        old = path.read_text(encoding="utf8") if path.exists() else None
        state = "unchanged" if old == text else ("new" if old is None else "changed")
        changed += state != "unchanged"
        print(f"  {path.relative_to(ROOT)}: {state}")
        if args.apply:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text, encoding="utf8", newline="\n")
    if not args.apply:
        print("dry run: nothing written (use --apply)")
    return 1 if (s["check_bad"] or lint_rc) else 0


if __name__ == "__main__":
    sys.exit(main())
