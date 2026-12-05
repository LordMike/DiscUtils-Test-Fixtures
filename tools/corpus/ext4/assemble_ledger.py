#!/usr/bin/env python3
"""Assemble catalog/ext4/ledger.jsonl from the decide records of the version survey (step 5).

Usage:  python tools/corpus/ext4/assemble_ledger.py          write catalog/ext4/ledger.jsonl
        python tools/corpus/ext4/assemble_ledger.py --check  also run check_ledger.py

Inputs  catalog/ext4/work/ledger/decide-<FROM>-<TO>.jsonl      one record per change point, id EXT4-V-NNN (NNN = index at decide time)
        catalog/ext4/work/fix/merge-decisions.json  key "ledger"  (hand decisions of merge run 7: index_map, removed, dropped_to_kept,
                                                      records, split_decide_004)
        catalog/ext4/work/fix/merge-state.json      key new_ids: NEW-DECIDE-* -> the case id the merge assigned
        catalog/ext4/work/version/change-points.jsonl  (line N = index N; the ledger has one record per line)
Output  catalog/ext4/ledger.jsonl, one record per change point, in index order, id EXT4-V-NNN with NNN = index in change-points.jsonl.

What the script does (nothing else):
  - records keep the content of the decide worker; the id follows the current index (`index_map`); a record whose number changed
    carries `decide_id` (the id the decide logs and the notes of the decide step use)
  - NEW-DECIDE-* ids become the assigned case ids; ids of dropped records become the id of the case that holds the form
  - `note` is merged into `notes`; `n/a` and missing values of a `none` record become `not-applicable` (and migration `none`)
  - hand decisions per decide id (`records`): set fields, append to notes / source, add new_cases, replace text
  - the decide record of index 4 is split in two (`split_decide_004`) because the corrected ledger-candidates row moved its large_file
    part to e2fsprogs v1.42.13
  - a decide id listed under `removed` is not a change point any more; its text is folded into the record named there
"""
import json
import os
import re
import subprocess
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', '..'))
CAT = os.path.join(ROOT, 'catalog', 'ext4')
NEWREF = re.compile(r'NEW-(?!R\d\d-)[A-Za-z0-9]+(?:[-.][A-Za-z0-9]+)*?-\d{3}(?!\d)')
VREF = re.compile(r'EXT4-V-(\d{3})')
ORDER = ['id', 'decide_id', 'change', 'at', 'cases', 'recorded_as', 'past_form_writable_by_latest', 'past_form_readable_by_latest',
         'migration', 'driver_needed', 'option', 'newest_writer', 'new_cases', 'per_case', 'parts', 'notes', 'source']


def read_jsonl(path):
    with open(path, encoding='utf-8') as handle:
        return [json.loads(line) for line in handle if line.strip()]


def run8_layer(rows, points):
    """Merge run 8: the change points moved (six new ones) and the gap records and the step 3 records fill them.

    rows       run-7 records (index = run-7 change point index, text in run-7 ids)
    work/ledger/change-points.run7.jsonl     the 99 change points of run 7 (key repo, version, kind, older_form -> new index)
    work/ledger/run8.layer.json              gap_points (gap record id -> change point [repo, version, kind, first case]),
                                              gap_drop (decided again in step 3), gap_merge_into (the gap record's cases join an existing
                                              record as a part), gap_replace (the gap record replaces the record of the same id)
    work/ledger/gap.records.jsonl            records of the gap check (text in run-7 ids; `why` is audit text and is dropped)
    work/ledger/step3.records.jsonl          records decided in step 3 (text in run-8 ids, `point` locates the change point)
    """
    layer = json.load(open(os.path.join(CAT, 'work', 'ledger', 'run8.layer.json'), encoding='utf-8'))
    old = read_jsonl(os.path.join(CAT, 'work', 'ledger', 'change-points.run7.jsonl'))
    assert len(old) == len(rows), 'run-7 change points and run-7 records differ in number'

    def key(p):
        return (p['repo'], p['version'], p['kind'], json.dumps(p.get('older_form'), sort_keys=True))

    where = {key(p): i for i, p in enumerate(points)}
    to_new = {i: where[key(p)] for i, p in enumerate(old)}
    assert len(set(to_new.values())) == len(old), 'two run-7 change points map to one'

    def shift(value, field=None):
        if isinstance(value, str):
            if field in ('id', 'decide_id'):
                return value
            return VREF.sub(lambda m: 'EXT4-V-%03d' % to_new.get(int(m.group(1)), int(m.group(1))), value)
        if isinstance(value, list):
            return [shift(v, field) for v in value]
        if isinstance(value, dict):
            return {k: shift(v, k) for k, v in value.items()}
        return value

    def locate(point):
        repo, version, kind, case = point
        hits = [i for i, p in enumerate(points) if (p['repo'], p['version'], p['kind']) == (repo, version, kind) and case in p['cases']]
        assert len(hits) == 1, f'change point {point}: {len(hits)} matches'
        return hits[0]

    final = {to_new[i]: shift(r) for i, r in enumerate(rows)}
    for number, record in final.items():
        record['id'] = 'EXT4-V-%03d' % number
        if 'decide_id' not in record and number != int(rows[[k for k, v in to_new.items() if v == number][0]]['id'][-3:]):
            record['decide_id'] = rows[[k for k, v in to_new.items() if v == number][0]]['id']
    old_ids = {r['id']: to_new[i] for i, r in enumerate(rows)}   # run-7 final id -> new index

    for gap in read_jsonl(os.path.join(CAT, 'work', 'ledger', 'gap.records.jsonl')):
        gid = gap.pop('id')
        gap.pop('why', None)
        gap.pop('not_recorded', None)
        gap = shift(gap)
        if gid in layer['gap_drop']:
            continue
        if gid in layer['gap_replace']:
            number = old_ids[gid]
            keep = final[number].get('decide_id')
            final[number] = gap
            gap['id'] = 'EXT4-V-%03d' % number
            if keep:
                gap['decide_id'] = keep
        elif gid in layer['gap_merge_into']:
            number = locate(layer['gap_merge_into'][gid])
            base = final[number]
            part_base = {k: base[k] for k in ('cases', 'recorded_as', 'past_form_writable_by_latest', 'driver_needed') if k in base}
            part_new = {k: gap[k] for k in ('cases', 'recorded_as', 'past_form_writable_by_latest', 'driver_needed') if k in gap}
            base['cases'] = list(base['cases']) + [c for c in gap['cases'] if c not in base['cases']]
            base['change'] = base['change'] + ' ' + gap['change']
            base['notes'] = ((base.get('notes') or '') + ' ' + gap['notes']).strip()
            base['source'] = list(base['source']) + [s for s in gap['source'] if s not in base['source']]
            base['parts'] = [part_base, part_new]
            for k in ('recorded_as', 'past_form_writable_by_latest', 'past_form_readable_by_latest', 'migration', 'driver_needed', 'newest_writer'):
                base[k] = gap[k]
        else:
            number = locate(layer['gap_points'][gid])
            assert number not in final, f'{gid}: change point {number} already has a record'
            gap['id'] = 'EXT4-V-%03d' % number
            final[number] = gap
    for record in read_jsonl(os.path.join(CAT, 'work', 'ledger', 'step3.records.jsonl')):
        number = locate(record.pop('point'))
        assert number not in final, f'{record["id"]}: change point {number} already has a record'
        record['id'] = 'EXT4-V-%03d' % number
        final[number] = record
    missing = sorted(set(range(len(points))) - set(final))
    assert not missing, f'change points without a record: {missing}'
    out = []
    for number in sorted(final):
        record = final[number]
        ordered = {k: record[k] for k in ORDER if k in record}
        ordered.update({k: v for k, v in record.items() if k not in ordered})
        out.append(ordered)
    return out


def main():
    decisions = json.load(open(os.path.join(CAT, 'work', 'fix', 'merge-decisions.json'), encoding='utf-8'))['ledger']
    new_ids = json.load(open(os.path.join(CAT, 'work', 'fix', 'merge-state.json'), encoding='utf-8'))['new_ids']
    points = read_jsonl(os.path.join(CAT, 'work', 'version', 'change-points.jsonl'))
    index_map = {int(k): v for k, v in decisions['index_map'].items()}
    removed = {int(k): v for k, v in decisions['removed'].items()}
    kept = decisions['dropped_to_kept']

    def final_ref(token):
        seen = set()
        while token in kept and token not in seen:
            seen.add(token)
            token = kept[token]
        return new_ids.get(token, token)

    def fix(value, key=None):
        if isinstance(value, str):
            if key in ('id', 'decide_id'):
                return value
            value = NEWREF.sub(lambda m: final_ref(m.group(0)), value)
            return VREF.sub(lambda m: 'EXT4-V-%03d' % index_map.get(int(m.group(1)), int(m.group(1))), value)
        if isinstance(value, list):
            return [fix(v, key) for v in value]
        if isinstance(value, dict):
            return {k: fix(v, k) for k, v in value.items()}
        return value

    old = []
    names = sorted(f for f in os.listdir(os.path.join(CAT, 'work', 'ledger')) if re.fullmatch(r'decide-\d+-\d+\.jsonl', f))
    names.sort(key=lambda f: int(f.split('-')[1]))
    for name in names:
        old += read_jsonl(os.path.join(CAT, 'work', 'ledger', name))
    by_old = {r['id']: r for r in old}
    assert [r['id'] for r in old] == ['EXT4-V-%03d' % i for i in range(len(old))], 'decide records are not 000..N in order'

    def apply_overrides(record):
        spec = decisions['records'].get(record['id'])
        if not spec:
            return
        record.update(spec.get('set', {}))
        for before, after in spec.get('replace_text', []):
            text = json.dumps(record, ensure_ascii=False)
            assert json.dumps(before, ensure_ascii=False)[1:-1] in text, f'{record["id"]}: text to replace not found'
            record.update(json.loads(text.replace(json.dumps(before, ensure_ascii=False)[1:-1],
                                                  json.dumps(after, ensure_ascii=False)[1:-1])))
        if spec.get('add_new_cases'):
            record['new_cases'] = list(record.get('new_cases', [])) + spec['add_new_cases']
        if spec.get('append_notes'):
            record['notes'] = ((record.get('notes') or '') + ' ' + spec['append_notes']).strip()
        for src in spec.get('append_source', []):
            if src not in record['source']:
                record['source'].append(src)

    def normalise(record):
        for key in ('past_form_writable_by_latest', 'past_form_readable_by_latest'):
            if record.get(key) == 'n/a':
                record[key] = 'not-applicable'
            elif record.get(key) is None and record.get('recorded_as') == 'none':
                record[key] = 'not-applicable'
        if record.get('migration') is None and record.get('recorded_as') == 'none':
            record['migration'] = 'none'
        if 'note' in record:
            record['notes'] = ' '.join(x for x in (record.pop('note'), record.get('notes')) if x)
        if 'new_cases' in record:
            record['new_cases'] = list(dict.fromkeys(final_ref(c) for c in record['new_cases']))

    out = {}
    split = decisions['split_decide_004']
    for rec in old:
        number = int(rec['id'][-3:])
        record = json.loads(json.dumps(rec))
        if number in removed:
            continue
        # a record folded into another gets its text appended through `records` (decisions), nothing to do here
        apply_overrides(record)
        if number == 4:
            big = json.loads(json.dumps(record))
            for key in ('change', 'at', 'cases', 'per_case'):
                big[key] = split['large_file'][key]
            big['notes'] = split['large_file']['notes']
            big.pop('note', None)
            new_number = split['large_file_index']
            big['decide_id'] = record['id']
            big['id'] = 'EXT4-V-%03d' % new_number
            normalise(big)
            out[new_number] = big
            bundle = json.loads(json.dumps(split['bundle']))
            normalise(bundle)
            out[split['bundle_index']] = bundle
            continue
        new_number = index_map.get(number, number)
        if new_number != number:
            record['decide_id'] = record['id']
            record['id'] = 'EXT4-V-%03d' % new_number
        normalise(record)
        out[new_number] = record

    assert sorted(out) == list(range(len(out))), f'ledger indexes are not contiguous: missing {sorted(set(range(len(out))) - set(out))}'
    rows = []
    for number in sorted(out):
        record = fix(out[number])
        ordered = {k: record[k] for k in ORDER if k in record}
        ordered.update({k: v for k, v in record.items() if k not in ordered})
        rows.append(ordered)
    rows = run8_layer(rows, points)
    with open(os.path.join(CAT, 'ledger.jsonl'), 'w', encoding='utf-8', newline='\n') as handle:
        for row in rows:
            handle.write(json.dumps(row, ensure_ascii=False) + '\n')
    print(f'ledger.jsonl: {len(rows)} records (change points: {len(points)})')
    if '--check' in sys.argv:
        return subprocess.call([sys.executable, os.path.join(ROOT, 'tools', 'corpus', 'ext4', 'check_ledger.py')])
    return 0


if __name__ == '__main__':
    sys.exit(main())
