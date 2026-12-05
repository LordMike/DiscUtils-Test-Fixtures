#!/usr/bin/env python3
"""Write the source-check packets for the second-reader step (corpus-discover step 6).

Usage (from the repository root):
    python tools/corpus/ext4/make_check_packets.py [--catalog catalog/ext4] [--ids FILE --out DIR]

With --ids FILE (one case ID per line) only those cases get a packet, and with --out DIR the packets go to DIR
(default work/check/packets) instead; only the *.jsonl files in the output directory are replaced.

Reads
    catalog/ext4/cases.jsonl
    catalog/ext4/work/research/<area>.cases.jsonl   (the area each case came from)
Writes
    catalog/ext4/work/check/packets/<area>.jsonl

One line per case: {"id", "feature", "subject", "citations"}. "citations" is the case's source list unchanged;
"subject" is the feature name. No name, notes, logical_effect, trigger, proof or other wording goes into a packet,
so the second reader sees only the citation and the topic.

Retired cases get no packet. A case that is in no research file (coverage merge, wave 2, merge_additions.json) takes
the area whose prefix row in catalog/ext4/briefs/inv-assign.md names the prefix of its ID (EXT4-<PREFIX>-NNN); the area
name is the row's area in lower case. Each such case is listed in the report.
"""
import argparse
import collections
import glob
import json
import os
import sys


# Invariant areas that are not research areas, with the research area that holds their cases.
AREA_MAP = {'fastcommit': 'journal', 'groups': 'layout', 'htree': 'dir', 'orphan': 'state',
            'quota': 'integrity', 'verity': 'integrity'}


def prefix_table(cat):
    """prefix -> area (lower case), from the table in briefs/inv-assign.md."""
    table = {}
    with open(os.path.join(cat, 'briefs', 'inv-assign.md'), encoding='utf-8') as f:
        for line in f:
            cells = [c.strip() for c in line.strip().strip('|').split('|')]
            if line.startswith('|') and len(cells) == 2 and cells[0].isupper():
                for p in cells[1].split(','):
                    table[p.strip()] = AREA_MAP.get(cells[0].lower(), cells[0].lower())
    return table


def read_jsonl(path):
    with open(path, encoding='utf-8') as f:
        return [json.loads(line) for line in f if line.strip()]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--catalog', default='catalog/ext4')
    ap.add_argument('--ids', default=None, help='file with one case ID per line: write packets for these cases only')
    ap.add_argument('--out', default=None, help='output directory (default <catalog>/work/check/packets)')
    a = ap.parse_args()
    cat = a.catalog

    cases = [r for r in read_jsonl(os.path.join(cat, 'cases.jsonl')) if r.get('status') != 'retired']
    if a.ids:
        wanted = [l.strip() for l in open(a.ids, encoding='utf-8') if l.strip()]
        known = {r['id'] for r in cases}
        for cid in wanted:
            if cid not in known:
                print(f'not packed (missing or retired): {cid}')
        cases = [r for r in cases if r['id'] in set(wanted)]
    ptable = prefix_table(cat)

    area_of = {}
    feature_areas = collections.defaultdict(collections.Counter)
    prefix_areas = collections.defaultdict(collections.Counter)
    for path in sorted(glob.glob(os.path.join(cat, 'work', 'research', '*.cases.jsonl'))):
        area = os.path.basename(path).split('.')[0]
        for rec in read_jsonl(path):
            area_of.setdefault(rec['id'], area)
            feature_areas[rec['feature']][area] += 1
            prefix_areas[rec['id'].split('-')[1]][area] += 1

    out_dir = a.out or os.path.join(cat, 'work', 'check', 'packets')
    os.makedirs(out_dir, exist_ok=True)
    for old in glob.glob(os.path.join(out_dir, '*.jsonl')):
        os.remove(old)

    packets = collections.defaultdict(list)
    fallback = []
    unplaced = []
    for rec in cases:
        area = area_of.get(rec['id'])
        if area is None:
            pre = rec['id'].split('-')[1]
            # a prefix whose research cases sit in one research area follows them (CASEFOLD -> crypt)
            seen = prefix_areas.get(pre)
            area = seen.most_common(1)[0][0] if seen else ptable.get(pre)
            if area:
                fallback.append((rec['id'], area))
            else:
                unplaced.append(rec['id'])
                continue
        packets[area].append({
            'id': rec['id'],
            'feature': rec['feature'],
            'subject': rec['feature'],
            'citations': rec.get('source', []),
        })

    written = 0
    counts_out = {}
    for area in sorted(packets):
        rows = sorted(packets[area], key=lambda r: r['id'])
        path = os.path.join(out_dir, f'{area}.jsonl')
        with open(path, 'w', encoding='utf-8', newline='\n') as f:
            for r in rows:
                f.write(json.dumps(r, ensure_ascii=False) + '\n')
        counts_out[area] = len(rows)
        written += len(rows)

    for cid, area in fallback:
        print(f'area by prefix table: {cid} -> {area}')
    for cid in unplaced:
        print(f'unplaced (no research area and prefix not in table): {cid}')
    for area in sorted(counts_out):
        print(f'{area}: {counts_out[area]}')
    print(f'packets: {written} cases of {len(cases)} selected non-retired cases, {len(counts_out)} areas')
    return 0 if written == len(cases) else 1


if __name__ == '__main__':
    sys.exit(main())
