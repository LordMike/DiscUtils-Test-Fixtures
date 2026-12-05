#!/usr/bin/env python3
"""Self-test for `apply_patches.NEWREF`: every NEW-* id used as an id or reference in the pending patch files matches, and
nothing that is not an id matches. Run: python tools/corpus/ext4/test_newref.py"""
import glob
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import apply_patches as ap  # noqa: E402

ROOT = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
WORK = os.path.join(ROOT, 'catalog', 'ext4', 'work')
BROAD = re.compile(r'NEW-[A-Za-z0-9][A-Za-z0-9.\-]*')

MUST_MATCH = ['NEW-INTERACT-DIRENT-001', 'NEW-Vv2.6.28-001', 'NEW-V1450-001', 'NEW-V316-001', 'NEW-V1413-001', 'NEW-XATTR-002',
              'NEW-EXTENTS-014', 'NEW-INTERACT-XBLOCK-006']
MUST_NOT_MATCH = ['NEW-R02-001', 'NEW-R14-008', 'NEW-', 'NEW-XATTR', 'NEW-XATTR-12', 'NEW-XATTR-0012', 'NEW-XATTR-001.',
                  'new-XATTR-001', 'XNEW-XATTR-001x']


def walk(value):
    if isinstance(value, str):
        yield value
    elif isinstance(value, list):
        for v in value:
            yield from walk(v)
    elif isinstance(value, dict):
        for v in value.values():
            yield from walk(v)


def main():
    bad = []
    for s in MUST_MATCH:
        if not ap.NEWREF.fullmatch(s):
            bad.append(f'should match: {s}')
    for s in MUST_NOT_MATCH:
        if ap.NEWREF.fullmatch(s):
            bad.append(f'should not match: {s}')
    # trailing punctuation of an id inside prose is not part of it
    if ap.NEWREF.findall('see NEW-XATTR-001. and NEW-INTERACT-DIRENT-002, NEW-R02-001') != ['NEW-XATTR-001', 'NEW-INTERACT-DIRENT-002']:
        bad.append('findall in prose')
    files = sorted(glob.glob(os.path.join(WORK, 'fix', '*.patch.jsonl')) + glob.glob(os.path.join(WORK, 'version', '*.patch.jsonl')))
    ids, prose_only, n_tokens = set(), set(), 0
    for path in files:
        with open(path, encoding='utf-8') as fh:
            for ln, line in enumerate(fh, 1):
                if not line.strip():
                    continue
                op = json.loads(line)
                if op.get('op') == 'new':
                    nid = op['record']['id']
                    ids.add(nid)
                    if not ap.NEWREF.fullmatch(nid):
                        bad.append(f'{os.path.basename(path)}:{ln}: new record id {nid} does not match')
                for text in walk(op):
                    if text.startswith('NEW-') and BROAD.fullmatch(text):  # a whole-string reference (id, supersedes, ...)
                        ids.add(text)
                        if not ap.NEWREF.fullmatch(text):
                            bad.append(f'{os.path.basename(path)}:{ln}: reference {text} does not match')
                    for tok in BROAD.findall(text):
                        n_tokens += 1
                        core = tok.rstrip('.-')
                        if re.match(r'NEW-R\d\d-', core):
                            prose_only.add(core)
                            if ap.NEWREF.search(core):
                                bad.append(f'{os.path.basename(path)}:{ln}: wave-2 note reference {core} matched')
                        elif not ap.NEWREF.search(core):
                            bad.append(f'{os.path.basename(path)}:{ln}: token {core} is neither an id nor a NEW-Rnn note reference')
    print(f'{len(files)} pending patch files, {len(ids)} distinct NEW-* ids as ids or references, {n_tokens} NEW-* tokens in text, '
          f'{len(prose_only)} NEW-Rnn note references (excluded)')
    for b in bad:
        print('FAIL: ' + b)
    print('OK' if not bad else f'{len(bad)} failures')
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main())
