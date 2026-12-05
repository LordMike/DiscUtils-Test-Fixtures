#!/usr/bin/env python3
"""Apply catalog/ext4/work/map/map-decisions.tsv to catalog/ext4/anchor-map.tsv.

Usage: python tools/corpus/ext4/apply_map.py [--catalog catalog/ext4] [--apply]

Dry run by default (prints what would change). Decision rows are `list::item<TAB>action<TAB>cases_or_reason`:
  rename        re-key the row to the new item name in the third column (cases and reason kept)
  drop          delete the row (third column is the reason, for the log)
  set           create the row with the case IDs in the third column (row must not exist)
  add-cases     add the case IDs to an existing row (kept sorted, no duplicates)
  not-relevant  create the row as `not-relevant` with the third column as reason (row must not exist)
  pattern       note only; changes nothing (item is not an anchor item)
Idempotent: a step whose result is already in the file is skipped.
"""
import argparse
import os

ap = argparse.ArgumentParser()
here = os.path.dirname(os.path.abspath(__file__))
ap.add_argument('--catalog', default=os.path.normpath(os.path.join(here, '..', '..', '..', 'catalog', 'ext4')))
ap.add_argument('--apply', action='store_true')
ap.add_argument('--decisions', help='decision file with rows `item<TAB>action<TAB>arg` (item without list:: applies to every row of that item); '
                'actions `map` (replace the cases of the row, arg = case IDs) and `not-relevant` (arg = reason) change existing rows')
a = ap.parse_args()
mp = os.path.join(a.catalog, 'anchor-map.tsv')
with open(mp, encoding='utf-8') as f:
    lines = f.read().split('\n')
trail = lines[-1] == ''
if trail:
    lines.pop()
header, body = lines[0], [(l.split('\t') + ['', '', '', ''])[:4] for l in lines[1:]]
idx = lambda: {(r[1], r[0]): n for n, r in enumerate(body)}
with open(a.decisions or os.path.join(a.catalog, 'work', 'map', 'map-decisions.tsv'), encoding='utf-8') as f:
    dec = [l.rstrip('\n').split('\t') for l in f.read().splitlines()[1:] if l.strip()]
counts, log = {}, []
def note(act, msg):
    counts[act] = counts.get(act, 0) + 1
    log.append(f'{act}: {msg}')
for key, act, arg in dec:
    if act in ('map', 'not-relevant') and '::' not in key:
        rows = [r for r in body if r[0] == key]
        if not rows:
            note('MISSING', f'{act} {key} (no row)'); continue
        for r in rows:
            if act == 'map':
                r[2] = arg.split(' || ')[0]
                if ' || ' in arg:          # `cases || reason` replaces the row's reason
                    r[3] = arg.split(' || ', 1)[1]
                elif r[3].startswith(('no automatic', 'defined')):
                    r[3] = ''
            else:
                r[2], r[3] = 'not-relevant', arg
            note(act, f'{r[1]}::{r[0]} -> {arg[:80]}')
        continue
    lst, item = key.split('::', 1)
    ix = idx(); k = (lst, item)
    if act == 'rename':
        if k in ix:
            body[ix[k]][0] = arg; note('rename', f'{lst} {item} -> {arg}')
        else:
            note('skip', f'rename {key} (already done or missing)')
    elif act == 'drop':
        if k in ix:
            del body[ix[k]]; note('drop', key)
        else:
            note('skip', f'drop {key} (already gone)')
    elif act in ('set', 'not-relevant'):
        if k in ix:
            note('skip', f'{act} {key} (row exists)'); continue
        body.append([item, lst, 'not-relevant' if act == 'not-relevant' else arg, arg if act == 'not-relevant' else ''])
        note(act, key)
    elif act == 'add-cases':
        if k not in ix:
            note('MISSING', f'add-cases {key}'); continue
        r = body[ix[k]]
        have = [c for c in r[2].split(',') if c]
        if r[2] == 'not-relevant':
            note('MISSING', f'add-cases {key} (row is not-relevant)'); continue
        new = sorted(set(have) | set(arg.split(',')))
        if new != sorted(have):
            r[2] = ','.join(new); note('add-cases', f'{key} +{len(new) - len(have)}')
        else:
            note('skip', f'add-cases {key} (already present)')
    elif act == 'pattern':
        note('pattern', f'{item}: {arg}')
    else:
        raise SystemExit(f'unknown action {act}')
for l in log:
    print(l)
print({k: v for k, v in sorted(counts.items())})
if a.apply:
    out = [header] + ['\t'.join(r) for r in body]
    with open(mp, 'w', encoding='utf-8', newline='\n') as f:
        f.write('\n'.join(out) + ('\n' if trail else ''))
    print('written', mp)
else:
    print('dry run; pass --apply to write')
