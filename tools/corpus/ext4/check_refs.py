#!/usr/bin/env python3
"""Check cross-references in the ext4 catalog.

Usage (from the repository root): python tools/corpus/ext4/check_refs.py [--catalog catalog/ext4] [--options-report FILE]

Checks, over cases.jsonl:
  - every ID in interacts_with, supersedes, superseded_by exists;
  - every entry in requires/excludes that looks like an ID exists; other entries are format options or free text and are listed
    (distinct values with counts) so they can be checked against anchors/tool-options.tsv;
  - IDs embedded in free-text requires/excludes entries exist;
  - interacts_with is symmetric (A lists B => B lists A);
  - supersedes / superseded_by are reciprocal;
  - no case references itself.
Exit status 1 when any check fails. The option listing is informational and does not change the exit status.
"""
import argparse
import collections
import json
import re
import sys

ID_FULL = re.compile(r'EXT4-[A-Z0-9]+-\d{3}')


def as_list(v):
    if v is None:
        return []
    return v if isinstance(v, list) else [v]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--catalog', default='catalog/ext4')
    ap.add_argument('--options-report', default=None, help='write the distinct requires/excludes option values here (TSV)')
    a = ap.parse_args()
    cases = [json.loads(l) for l in open(f'{a.catalog}/cases.jsonl', encoding='utf-8') if l.strip()]
    byid = {c['id']: c for c in cases}
    errs = collections.defaultdict(list)
    if len(byid) != len(cases):
        errs['duplicate-id'].append('cases.jsonl has repeated IDs')
    opts = collections.Counter()
    for c in cases:
        i = c['id']
        for f in ('interacts_with', 'supersedes', 'superseded_by'):
            for r in as_list(c.get(f)):
                if r == i:
                    errs['self-reference'].append(f'{i}.{f}')
                elif r not in byid:
                    errs['missing-id'].append(f'{i}.{f} -> {r}')
        for f in ('requires', 'excludes'):
            for r in as_list(c.get(f)):
                if isinstance(r, dict):  # structured option entry (normalise_requires.py)
                    r = json.dumps(r, sort_keys=True)
                if ID_FULL.fullmatch(r):
                    if r not in byid:
                        errs['missing-id'].append(f'{i}.{f} -> {r}')
                else:
                    opts[(f, r)] += 1
                    for m in ID_FULL.findall(r):
                        if m not in byid:
                            errs['missing-id'].append(f'{i}.{f} text mentions {m}')
        if c.get('status') != 'retired':
            for f in ('interacts_with', 'supersedes', 'superseded_by', 'requires', 'excludes'):
                for r in as_list(c.get(f)):
                    if isinstance(r, str) and r in byid and byid[r].get('status') == 'retired':
                        errs['retired-referenced'].append(f'{i}.{f} -> {r}')
        for r in as_list(c.get('interacts_with')):
            if r in byid and r != i and i not in as_list(byid[r].get('interacts_with')):
                errs['asymmetric-interaction'].append(f'{i} -> {r} (no back reference)')
        for r in as_list(c.get('supersedes')):
            if r in byid and byid[r].get('superseded_by') != i:
                errs['supersede-not-reciprocal'].append(f'{i}.supersedes {r}, but {r}.superseded_by = {byid[r].get("superseded_by")}')
        for r in as_list(c.get('superseded_by')):
            t = byid.get(r)
            # supersedes is single-valued: accept when the target's supersedes names another case and its notes name this one
            if t and t.get('supersedes') not in (None, i) and i in (t.get('notes') or ''):
                continue
            if r in byid and byid[r].get('supersedes') != i:
                errs['supersede-not-reciprocal'].append(f'{i}.superseded_by {r}, but {r}.supersedes = {byid[r].get("supersedes")}')
    print(f'cases: {len(cases)}')
    for k, v in sorted(errs.items()):
        print(f'FAIL {k}: {len(v)}')
        for t in v[:50]:
            print('   ', t)
        if len(v) > 50:
            print(f'    ... {len(v) - 50} more')
    print(f'requires/excludes entries that are not IDs: {sum(opts.values())} uses, {len(opts)} distinct values')
    if a.options_report:
        with open(a.options_report, 'w', encoding='utf-8', newline='\n') as f:
            f.write('field\tuses\tvalue\n')
            for (fld, v), n in sorted(opts.items(), key=lambda kv: (kv[0][0], kv[0][1].lower())):
                f.write(f'{fld}\t{n}\t{v}\n')
        print(f'written: {a.options_report}')
    if errs:
        print('RESULT: FAIL')
        return 1
    print('RESULT: OK')
    return 0


if __name__ == '__main__':
    sys.exit(main())
