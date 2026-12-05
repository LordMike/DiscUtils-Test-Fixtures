#!/usr/bin/env python3
"""Check catalog/ext4/ledger.jsonl (version survey step 5, assembled by assemble_ledger.py).

Checks
  - one record per change point: the count equals the lines of work/version/change-points.jsonl, ids are EXT4-V-000.. in index order,
    ids are unique
  - the `at` of a record equals the version of its change point (a difference is listed, it is not an error: one change point row
    can carry several release tags)
  - every case id named in `cases`, `new_cases`, `per_case` or the text fields exists in cases.jsonl (retired ones are listed)
  - every live (not retired) case with a past form (`written_by.to`), a `supersedes` or a `superseded_by` is named by some record
    (in `cases`, `new_cases`, `per_case` or `parts`), so that a change of form is never left without a decision
  - no NEW-* id is left in a record
  - `recorded_as` is none / latest-with-option / older-driver / older-driver-both; a latest-with-option record has an `option` (other
    records may carry one that describes a part of the change); `past_form_writable_by_latest` and `past_form_readable_by_latest` have a known value
  - `driver_needed` is null, "latest", or a release that is in checkpoints.json ("vX.Y" for the kernel, "e2fsprogs vX.Y.Z" for e2fsprogs)
    (a `none` record has null or "latest"; the others name a release or "latest")
Prints the counts by `recorded_as` and the union of the drivers needed. Exit 1 if an error was found.
"""
import collections
import json
import os
import re
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', '..'))
CAT = os.path.join(ROOT, 'catalog', 'ext4')
CASEID = re.compile(r'EXT4-(?!V-)[A-Z0-9]+-\d{3}')
RECORDED = {'none', 'latest-with-option', 'older-driver', 'older-driver-both'}
WRITABLE = {'yes', 'no', 'not-applicable'}


def read_jsonl(path):
    with open(path, encoding='utf-8') as handle:
        return [json.loads(line) for line in handle if line.strip()]


def main():
    ledger = read_jsonl(os.path.join(CAT, 'ledger.jsonl'))
    points = read_jsonl(os.path.join(CAT, 'work', 'version', 'change-points.jsonl'))
    cases = {r['id']: r for r in read_jsonl(os.path.join(CAT, 'cases.jsonl'))}
    checkpoints = json.load(open(os.path.join(CAT, 'checkpoints.json'), encoding='utf-8'))['checkpoints']
    releases = {('e2fsprogs ' if c['repo'] == 'e2fsprogs' else '') + c['release'] for c in checkpoints}
    errors, notes = [], []

    if len(ledger) != len(points):
        errors.append(f'count: {len(ledger)} records, {len(points)} change points')
    ids = [r['id'] for r in ledger]
    if len(set(ids)) != len(ids):
        errors.append('ids are not unique: ' + ', '.join(i for i, n in collections.Counter(ids).items() if n > 1))
    expected = ['EXT4-V-%03d' % i for i in range(len(points))]
    if ids != expected:
        errors.append(f'ids are not {expected[0]}..{expected[-1]} in order')

    named, retired_named = set(), collections.defaultdict(set)
    field_named = set()
    counts = collections.Counter()
    drivers = collections.Counter()
    for number, record in enumerate(ledger):
        rid = record['id']
        if number < len(points) and record.get('at') != points[number]['version']:
            notes.append(f'{rid}: at {record.get("at")!r} differs from the change point version {points[number]["version"]!r}')
        text = json.dumps(record, ensure_ascii=False)
        if re.search(r'NEW-(?!R\d\d-)[A-Za-z0-9]+(?:[-.][A-Za-z0-9]+)*?-\d{3}', text):
            errors.append(f'{rid}: a NEW-* id is left: ' + ', '.join(sorted(set(re.findall(r'NEW-[A-Za-z0-9.-]+-\d{3}', text)))))
        ref_fields = list(record.get('cases', [])) + list(record.get('new_cases', [])) + list(record.get('per_case', {}))
        for part in record.get('parts') or []:
            if isinstance(part, dict):
                ref_fields += list(part.get('cases', []))
        field_named.update(c for c in ref_fields if CASEID.fullmatch(c))
        for part in record.get('parts', {}) if isinstance(record.get('parts'), dict) else []:
            ref_fields.append(part)
        for cid in set(ref_fields) | set(CASEID.findall(text)):
            if not CASEID.fullmatch(cid):
                continue
            if cid not in cases:
                errors.append(f'{rid}: case {cid} does not exist')
            else:
                named.add(cid)
                if cases[cid]['status'] == 'retired':
                    retired_named[cid].add(rid)
        kind = record.get('recorded_as')
        if kind not in RECORDED:
            errors.append(f'{rid}: recorded_as {kind!r}')
        counts[kind] += 1
        if kind == 'latest-with-option' and not record.get('option'):
            errors.append(f'{rid}: no option for recorded_as latest-with-option')
        for key in ('past_form_writable_by_latest', 'past_form_readable_by_latest'):
            if record.get(key) not in WRITABLE:
                errors.append(f'{rid}: {key} {record.get(key)!r}')
        needed = record.get('driver_needed')
        if needed is None or needed == 'latest':
            if kind in ('older-driver', 'older-driver-both'):
                errors.append(f'{rid}: {kind} without a driver release')
        elif needed not in releases:
            errors.append(f'{rid}: driver_needed {needed!r} is not in checkpoints.json')
        else:
            drivers[needed] += 1
        if not record.get('source'):
            errors.append(f'{rid}: no source')
        if not record.get('change'):
            errors.append(f'{rid}: no change text')

    for cid, case in sorted(cases.items()):
        if case['status'] == 'retired' or cid in field_named:
            continue
        written = case.get('written_by') or {}
        if written.get('to') or case.get('supersedes') or case.get('superseded_by'):
            errors.append(f'{cid}: has a past form (written_by.to {written.get("to")!r}, supersedes {case.get("supersedes")!r}, '
                          f'superseded_by {case.get("superseded_by")!r}) and no ledger record names it')
    print(f'records: {len(ledger)} (change points {len(points)}); cases named: {len(named)}')
    print('recorded_as: ' + ', '.join(f'{k} {counts[k]}' for k in sorted(counts)))
    print('drivers needed (union): ' + ', '.join(sorted(drivers)) + (' and the latest driver' if any(
        r.get('driver_needed') == 'latest' for r in ledger) else ''))
    print('retired cases named: ' + (', '.join(f'{c} ({", ".join(sorted(v))})' for c, v in sorted(retired_named.items())) or 'none'))
    for line in notes:
        print('note: ' + line)
    for line in errors:
        print('ERROR: ' + line)
    print(f'RESULT: {"OK" if not errors else str(len(errors)) + " error(s)"}')
    return 1 if errors else 0


if __name__ == '__main__':
    sys.exit(main())
