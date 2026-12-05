#!/usr/bin/env python3
"""Catalog-wide normalisation of ext4 cases.jsonl (merge run 3). Idempotent; logs every change per case.

Usage: python tools/corpus/ext4/normalise_catalog.py [--write] [--log FILE]

 1. written_by.from / .to: a release string (`vX.Y[.Z]`, `e2fsprogs vX.Y[.Z]`, `<= v2.6.28`) or null. `from` at or before the
    cut-off (kernel v2.6.28, e2fsprogs v1.41.3) is `<= v2.6.28`. Free text -> null and the text goes into `notes`.
 2. notes that name a case ID that is not in the catalog ("Merged EXT4-...") -> "Also covers:" wording, no ID.
 3. requires / excludes option key `mkfs.ext4:-O` -> `mke2fs:-O`.
 4. EXT4-DIR-023: `requires ^dir_index` dropped (its trigger is five files and one unlink, which works on any directory).
 5. hidden quota inode forms (QUOTA-004..008, -011): the e2fsprogs v1.42 writer is named in `notes`.
 6. `since` of the form `<= v2.6.NN` with NN below 28 -> `<= v2.6.28`.
 7. wording fixes after the out-of-scope drops (INODE-003, INODE-039, HTREE-027) and the TIME-029 variant (see EDITS).
"""
import argparse, json, os, re, sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', '..'))
CASES = os.path.join(ROOT, 'catalog', 'ext4', 'cases.jsonl')
CUTOFF = {'linux': (2, 6, 28), 'e2fsprogs': (1, 41, 3)}
CLAMP = '<= v2.6.28'
REL = re.compile(r'^(v\d+\.\d+(\.\d+)?|e2fsprogs v\d+\.\d+(\.\d+)?|<= v2\.6\.28)$')
PARSE = re.compile(r'^\s*(?:(e2fsprogs|mke2fs|kernel|linux)\s+)?v?(\d+)\.(\d+)([a-z]?)(?:\.(\d+))?(-rc\d+)?\s*$', re.I)
# values that need a hand decision: (field, text) -> (new value, text for notes or None)
HAND = {
    ('to', 'kernel v6.13-rc2'): ('v6.12', 'written_by.to was `kernel v6.13-rc2`: the form is also in the tags v6.13-rc1 and v6.13-rc2 (231825b2e1ff, which ends it, is first contained in v6.13-rc3); v6.12 is the last release that wrote it.'),
    ('from', 'Linux 5.15 / e2fsprogs 1.47.0'): ('v5.15', 'written_by.from was `Linux 5.15 / e2fsprogs 1.47.0`: the kernel writes the form from v5.15; mke2fs -O orphan_file writes it from e2fsprogs v1.47.0 (default in the ext4 profile of mke2fs.conf since then).'),
    ('from', 'any'): (None, 'written_by.from was `any`: not a release; any release can produce this state (debugfs -w sif changes an inode owner without a quota update).'),
    ('to', 'mke2fs 0.2b'): (None, 'written_by.to was `mke2fs 0.2b`: only mke2fs 0.2b wrote this form (no release string for a pre-1.0 release).'),
}
OLD24 = ('the i_extra_isize 24 form (written only before the cut-off: kernel v2.6.23..v2.6.24, e2fsprogs v1.40..v1.40.11; '
         'out of scope)')
OLD_DIR = ('the name-sorted compact linear directory of e2fsck -fD (e2fsprogs 1.28 to 1.40.4; out of scope)')
# (id, field, old, new)
EDITS = [
    ('EXT4-INODE-039', 'notes', 'Past form of ' + OLD24 + '. The ext4 struct grows in v2.6.23.',
     'Past form of EXT4-INODE-003 (the 28-byte form). A 24-byte form (i_extra_isize 24) sits between them: kernels v2.6.23 and v2.6.24 '
     'and e2fsprogs v1.40 to v1.40.11 wrote it, all before the cut-off, so it has no case. The ext4 struct grows in v2.6.23.'),
    ('EXT4-INODE-003', 'notes', 'wrote 24 in v1.40 to v1.40.11 (' + OLD24 + ').',
     'wrote 24 in v1.40 to v1.40.11 (a form with no case: every writer predates the cut-off).'),
    ('EXT4-HTREE-027', 'notes', '(' + OLD_DIR + ').',
     '(entries sorted by name, e2fsck -fD of e2fsprogs 1.28 to 1.40.4; every writer predates the cut-off, so it has no case).'),
]
VARIANTS = {
    'EXT4-TIME-029': {'setting': '_hi byte (offset 0x274 s_wtime_hi, 0x275 s_mtime_hi, 0x276 s_mkfs_time_hi, 0x277 s_lastcheck_hi)',
                      'values': ['0 (every release)', 'non-zero: a time at or after 2106-02-07 UTC (second 2^32) or, in e2fsprogs v1.47.4, bits 32 and 33 of the seconds; the kernel writes the byte from v4.19 (6a0678a79bb3)']},
}
QUOTA_NOTE = ('A hidden quota inode with this content is also written by mke2fs and tune2fs -O quota from e2fsprogs v1.42 '
              '(EXT4-QUOTA-001); written_by.from names the earliest release of either writer, the kernel.')
QUOTA_IDS = ('EXT4-QUOTA-004', 'EXT4-QUOTA-005', 'EXT4-QUOTA-006', 'EXT4-QUOTA-007', 'EXT4-QUOTA-008', 'EXT4-QUOTA-011')


def norm_release(field, text):
    """-> (value, note) for a written_by from/to."""
    if text is None or (isinstance(text, str) and REL.match(text) and not (field == 'from' and clamp_needed(text))):
        return text, None
    if (field, text) in HAND:
        return HAND[(field, text)]
    if isinstance(text, str) and text.startswith('<='):
        return CLAMP, None
    m = PARSE.match(text)
    if not m:
        return None, f'written_by.{field} was `{text}`: not a release.'
    word, a, b, letter, c, rc = m.groups()
    a, b = int(a), int(b)
    third = int(c) if c is not None else 0
    word = (word or '').lower()
    if word in ('e2fsprogs', 'mke2fs') or (not word and a <= 1):
        repo = 'e2fsprogs'
    else:
        repo = 'linux'
    if letter:   # 0.5b and similar: no release string, before the cut-off
        if field == 'from':
            return CLAMP, None
        return None, f'written_by.{field} was `{text}`: a pre-1.0 release without a release string.'
    if field == 'from' and (a, b, third) <= CUTOFF[repo]:
        return CLAMP, None
    if repo == 'linux':
        value = f'v{a}.{b}.{c}' if (a == 2 and c is not None) else f'v{a}.{b}'
    else:
        value = f'e2fsprogs v{a}.{b}' + (f'.{c}' if c is not None else '')
    return value, None


def clamp_needed(text):
    m = PARSE.match(text.replace('e2fsprogs ', 'e2fsprogs '))
    if not m:
        return False
    word, a, b, letter, c, rc = m.groups()
    a, b, third = int(a), int(b), int(c) if c is not None else 0
    repo = 'e2fsprogs' if ((word or '').lower() == 'e2fsprogs' or (not word and a <= 1)) else 'linux'
    return (a, b, third) <= CUTOFF[repo]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--write', action='store_true')
    ap.add_argument('--log', default=None)
    args = ap.parse_args()
    cases = [json.loads(l) for l in open(CASES, encoding='utf-8') if l.strip()]
    ids = {c['id'] for c in cases}
    log = []

    def note(cid, kind, detail):
        log.append({'id': cid, 'kind': kind, 'detail': detail})

    for c in cases:
        cid = c['id']
        w = c.get('written_by') or {'from': None, 'to': None, 'option': None}
        notes = c.get('notes') or ''
        add = []
        for field in ('from', 'to'):
            old = w.get(field)
            new, why = norm_release(field, old)
            if new != old:
                w[field] = new
                note(cid, 'written_by.' + field + (' -> null' if new is None else ''), f'{old!r} -> {new!r}')
            if why and why not in notes:
                add.append(why)
        c['written_by'] = w
        # dangling "Merged <ID>" in notes
        def repl(m):
            if m.group(2) in ids:
                return m.group(0)
            note(cid, 'notes: Merged -> Also covers', m.group(2))
            return 'Also covers' + m.group(3)
        notes2 = re.sub(r'\b([Mm]erged) (EXT4-[A-Z0-9]+-\d{3})(:?)', repl, notes)
        if notes2 != notes:
            notes = notes2
        for why in add:
            notes = (notes + ' ' + why).strip()
        # option key
        for field in ('requires', 'excludes'):
            for entry in c.get(field) or []:
                if isinstance(entry, dict) and entry.get('option') == 'mkfs.ext4:-O':
                    entry['option'] = 'mke2fs:-O'
                    note(cid, 'option key', f'{field}: mkfs.ext4:-O -> mke2fs:-O')
        if cid == 'EXT4-DIR-023':
            before = list(c['requires'])
            c['requires'] = [r for r in before if r != {'option': 'mke2fs:-O', 'value': '^dir_index'}]
            if c['requires'] != before:
                note(cid, 'requires', 'dropped mke2fs:-O ^dir_index (trigger does not need it)')
        if cid in QUOTA_IDS and QUOTA_NOTE not in notes:
            notes = (notes + ' ' + QUOTA_NOTE).strip()
            note(cid, 'notes', 'named the e2fsprogs v1.42 hidden-inode writer')
        for (eid, efield, old, new_text) in EDITS:
            if cid == eid and old in notes:
                notes = notes.replace(old, new_text)
                note(cid, 'notes edit', old[:60])
        if cid in VARIANTS and VARIANTS[cid] not in (c.get('variants') or []):
            c['variants'] = (c.get('variants') or []) + [VARIANTS[cid]]
            note(cid, 'variants', VARIANTS[cid]['setting'][:60])
        sin = c.get('since')
        if isinstance(sin, str) and re.match(r'^<= v2\.6\.(\d+)$', sin) and sin != CLAMP:
            c['since'] = CLAMP
            note(cid, 'since', f'{sin!r} -> {CLAMP!r}')
        c['notes'] = notes
    if args.log:
        with open(args.log, 'w', encoding='utf-8', newline='\n') as h:
            for row in log:
                h.write(json.dumps(row, ensure_ascii=False) + '\n')
    kinds = {}
    for row in log:
        kinds[row['kind']] = kinds.get(row['kind'], 0) + 1
    print(json.dumps(kinds, indent=1))
    if args.write:
        with open(CASES, 'w', encoding='utf-8', newline='\n') as h:
            for c in sorted(cases, key=lambda c: c['id']):
                h.write(json.dumps(c, ensure_ascii=False) + '\n')
        print('written', CASES)
    return 0


if __name__ == '__main__':
    sys.exit(main())
