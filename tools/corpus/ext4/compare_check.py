#!/usr/bin/env python3
"""Join the second-reader answers to their cases for the settling step (corpus-discover step 6).

Usage (from the repository root):
    python tools/corpus/ext4/compare_check.py [--catalog catalog/ext4]

Reads
    catalog/ext4/cases.jsonl
    catalog/ext4/work/check/packets/<area>.jsonl     (the ids and citations each check worker was given)
    catalog/ext4/work/check/<area>.jsonl             (check answers, one line per citation, written by check workers)
        {"id", "citation_index", "ref", "found": true|false, "states": "...", "version_named": "..." | null}
Writes
    catalog/ext4/work/check/compare/<area>.jsonl
        {"id", "case": {name, logical_effect, notes, since, written_by, basis}, "answers": [...]}
    one line per case in the area's packet, answers ordered by citation_index
    catalog/ext4/work/check/compare/summary.json     count per area of cases with any found: false

It does not judge agreement between the case and the answers; a settling worker does that.
"""
import argparse
import collections
import glob
import json
import os
import sys

ANSWER_KEYS = ('id', 'citation_index', 'ref', 'found', 'states', 'version_named')


def read_jsonl(path):
    with open(path, encoding='utf-8') as f:
        return [json.loads(line) for line in f if line.strip()]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--catalog', default='catalog/ext4')
    a = ap.parse_args()
    cat = a.catalog
    check_dir = os.path.join(cat, 'work', 'check')
    packet_dir = os.path.join(check_dir, 'packets')
    out_dir = os.path.join(check_dir, 'compare')
    os.makedirs(out_dir, exist_ok=True)

    cases = {r['id']: r for r in read_jsonl(os.path.join(cat, 'cases.jsonl'))}
    problems = []
    summary = {}
    total_cases = 0
    total_answers = 0

    for packet_path in sorted(glob.glob(os.path.join(packet_dir, '*.jsonl'))):
        area = os.path.basename(packet_path).split('.')[0]
        packet_ids = [p['id'] for p in read_jsonl(packet_path)]

        answers = collections.defaultdict(list)
        answer_path = os.path.join(check_dir, f'{area}.jsonl')
        if os.path.exists(answer_path):
            for ans in read_jsonl(answer_path):
                missing = [k for k in ANSWER_KEYS if k not in ans]
                if missing:
                    problems.append(f'{area}: answer for {ans.get("id")} lacks {missing}')
                    continue
                if not isinstance(ans['found'], bool):
                    problems.append(f'{area}: {ans["id"]} found is not boolean')
                    continue
                if ans['id'] not in packet_ids:
                    problems.append(f'{area}: answer for {ans["id"]} is not in its packet')
                    continue
                answers[ans['id']].append(ans)
                total_answers += 1

        bad = 0
        rows = []
        for cid in packet_ids:
            case = cases[cid]
            got = sorted(answers.get(cid, []), key=lambda x: x['citation_index'])
            if any(not x['found'] for x in got):
                bad += 1
            rows.append({
                'id': cid,
                'case': {
                    'name': case.get('name'),
                    'logical_effect': case.get('logical_effect'),
                    'notes': case.get('notes'),
                    'since': case.get('since'),
                    'written_by': case.get('written_by'),
                    'basis': case.get('basis'),
                },
                'answers': got,
            })
        total_cases += len(rows)

        with open(os.path.join(out_dir, f'{area}.jsonl'), 'w', encoding='utf-8', newline='\n') as f:
            for r in rows:
                f.write(json.dumps(r, ensure_ascii=False) + '\n')
        summary[area] = {'cases': len(rows), 'with_found_false': bad,
                         'cases_with_answers': sum(1 for r in rows if r['answers'])}

    with open(os.path.join(out_dir, 'summary.json'), 'w', encoding='utf-8', newline='\n') as f:
        json.dump(summary, f, indent=2, sort_keys=True)
        f.write('\n')

    for area in sorted(summary):
        s = summary[area]
        print(f'{area}: cases {s["cases"]}, with answers {s["cases_with_answers"]}, with found false {s["with_found_false"]}')
    for p in problems:
        print('problem:', p)
    print(f'compared {total_cases} cases, {total_answers} answers')
    return 1 if problems else 0


if __name__ == '__main__':
    sys.exit(main())
