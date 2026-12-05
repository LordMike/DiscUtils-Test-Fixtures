#!/usr/bin/env python3
"""Check catalog/ext4/anchor-map.tsv against the anchor lists and cases.jsonl.

Usage:
    python tools/corpus/ext4/anchors/check_map.py [--catalog catalog/ext4]

Reports, and exits 1 when any report is not empty:
  unmapped      anchor items (list + item) whose row has neither case IDs nor `not-relevant` with a reason
  missing case  case IDs in the map that do not exist in cases.jsonl
  no row        anchor items without a row
  extra row     rows whose list + item is not in any anchor list
  duplicate row two rows for the same list + item
"""
import argparse
import glob
import json
import os
import re
import sys

ID = re.compile(r'EXT4-[A-Z0-9]+-\d{3}')


def main():
    here = os.path.dirname(os.path.abspath(__file__))
    ap = argparse.ArgumentParser()
    ap.add_argument('--catalog', default=os.path.join(here, '..', '..', '..', '..', 'catalog', 'ext4'))
    cat = os.path.normpath(ap.parse_args().catalog)

    anchors = []
    for path in sorted(glob.glob(os.path.join(cat, 'anchors', '*.tsv'))):
        lst = os.path.basename(path)[:-4]
        with open(path, encoding='utf-8') as f:
            for line in list(f)[1:]:
                item = line.split('\t')[0].strip()
                if item and (lst, item) not in anchors:
                    anchors.append((lst, item))
    cases = set()
    with open(os.path.join(cat, 'cases.jsonl'), encoding='utf-8') as f:
        for line in f:
            if line.strip():
                cases.add(json.loads(line)['id'])

    rows, dup = {}, []
    with open(os.path.join(cat, 'anchor-map.tsv'), encoding='utf-8') as f:
        header = f.readline().rstrip('\n').split('\t')
        if header != ['item', 'list', 'cases', 'reason']:
            sys.exit(f'bad header: {header}')
        for line in f:
            if not line.strip():
                continue
            item, lst, cell, reason = (line.rstrip('\n').split('\t') + ['', '', '', ''])[:4]
            if (lst, item) in rows:
                dup.append((lst, item))
            rows[(lst, item)] = (cell, reason)

    unmapped, missing, norow = [], [], []
    for key in anchors:
        if key not in rows:
            norow.append(key)
            continue
        cell, reason = rows[key]
        if cell == 'not-relevant':
            if not reason.strip():
                unmapped.append((key, 'not-relevant without a reason'))
        elif not cell:
            unmapped.append((key, 'no cases, no not-relevant'))
        else:
            for cid in cell.split(','):
                if not ID.fullmatch(cid) or cid not in cases:
                    missing.append((key, cid))
    extra = [k for k in rows if k not in set(anchors)]

    problems = 0
    for title, items in (('unmapped', unmapped), ('missing case', missing), ('no row', norow), ('extra row', extra), ('duplicate row', dup)):
        print(f'{title}: {len(items)}')
        for it in items[:200]:
            print('   ', it)
        problems += len(items)
    nr = sum(1 for k in anchors if rows.get(k, ('',))[0] == 'not-relevant')
    print(f'{len(anchors)} anchor items, {nr} not-relevant, {len(cases)} cases')
    sys.exit(1 if problems else 0)


if __name__ == '__main__':
    main()
