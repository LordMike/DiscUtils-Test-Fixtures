#!/usr/bin/env python3
"""Apply the coverage reading results (corpus-discover step 6a) to the ext4 catalog.

Usage (from the repository root):
    python tools/corpus/ext4/merge_coverage.py            # dry run: prints the summary, writes nothing
    python tools/corpus/ext4/merge_coverage.py --apply    # writes the catalog files

Reads   catalog/ext4/work/coverage/R<nn>.{jsonl,cites.jsonl,skips.tsv,ledger.jsonl}, citation-fixes.jsonl
        catalog/ext4/work/coverage/apply-decisions.json   (duplicates, links, citation replacements; hand decisions)
        catalog/ext4/work/xref/restore.jsonl              (EXT4-TIME-021)
Writes  catalog/ext4/cases.jsonl, sources-skipped.tsv, ledger-candidates.jsonl
        catalog/ext4/work/coverage/apply-idmap.tsv        (NEW-* id -> assigned id)
        catalog/ext4/work/coverage/apply-baseline/*       (copies of the three files before the first --apply)
        catalog/ext4/work/coverage/apply-state.json       (hashes of the files the last --apply wrote)

Idempotent: every run starts from the baseline copies (made on the first --apply) and the inputs, so the output is a pure function of
them. Once other workers edit the three files after an --apply, a second --apply is refused (the hashes no longer match) unless
--rebase is given, which takes the current files as the new baseline.

Exit status 1 when something is left unresolved.
"""
import argparse
import collections
import copy
import glob
import hashlib
import json
import os
import re
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, '..', '..', '..'))
CAT = os.path.join(ROOT, 'catalog', 'ext4')
WORK = os.path.join(CAT, 'work', 'coverage')
XREF = os.path.join(CAT, 'work', 'xref')
BASE = os.path.join(WORK, 'apply-baseline')

FIELDS = ['id', 'feature', 'name', 'status', 'basis', 'source', 'since', 'version_signal', 'written_by', 'supersedes', 'superseded_by',
          'applies_to', 'interacts_with', 'requires', 'excludes', 'variants', 'producible_by', 'trigger', 'proof', 'logical_effect',
          'notes']
AT = {'kernel': 'v7.3', 'doc': 'v7.3', 'e2fsprogs': 'v1.47.4'}
NEW_RE = re.compile(r'NEW-R\d\d-\d{3}')
ID_RE = re.compile(r'EXT4-[A-Z0-9]+-\d{3}$')
KERNEL_CUTOFF = (2, 6, 28)
E2FS_CUTOFF = (1, 41, 3)   # last e2fsprogs release dated before v2.6.28 (2008-12-24): v1.41.3 is 2008-10-12, v1.41.4 is 2009-01-27
CUT = '<= v2.6.28'


def read_jsonl(path):
    out = []
    with open(path, encoding='utf-8') as f:
        for n, line in enumerate(f, 1):
            if line.strip():
                try:
                    out.append(json.loads(line))
                except json.JSONDecodeError as e:
                    raise SystemExit(f'{path}:{n}: {e}')
    return out


def write_jsonl(path, rows):
    with open(path, 'w', encoding='utf-8', newline='\n') as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + '\n')


def sha(path):
    return hashlib.sha256(open(path, 'rb').read()).hexdigest() if os.path.exists(path) else None


def uniq(seq):
    seen, out = set(), []
    for x in seq:
        k = json.dumps(x, sort_keys=True)
        if k not in seen:
            seen.add(k)
            out.append(x)
    return out


def remap(obj, f):
    """Apply f to every string inside obj."""
    if isinstance(obj, str):
        return f(obj)
    if isinstance(obj, list):
        return [remap(x, f) for x in obj]
    if isinstance(obj, dict):
        return {k: remap(v, f) for k, v in obj.items()}
    return obj


class Rep:
    def __init__(self):
        self.d = collections.defaultdict(list)

    def add(self, kind, text):
        self.d[kind].append(text)

    def dump(self, bad_kinds):
        for k, v in sorted(self.d.items()):
            print(f'-- {k}: {len(v)}' + ('   [UNRESOLVED]' if k in bad_kinds else ''))
            for t in v[:25]:
                print('    ', t)
            if len(v) > 25:
                print(f'     ... {len(v) - 25} more')
        return any(k in bad_kinds for k in self.d)


# ---------------------------------------------------------------------------------------------------------- since

def version_tuple(s):
    return tuple(int(x) for x in re.findall(r'\d+', s)[:3])


def clamp_since(since):
    """Return (new_since, changed). since older than v2.6.28 (or an e2fsprogs release dated before it) becomes '<= v2.6.28'."""
    if not isinstance(since, str) or not since.strip():
        return since, False
    s = since.strip()
    if s.startswith('<= v2.6.28'):
        return since, False
    m = re.match(r'^(?:<=\s*)?(?:(e2fsprogs|mke2fs)\s+)?v?(\d+(?:\.\d+)*[a-z]?(?:-rc\d+)?)', s)
    if not m:
        return since, False
    tool, ver = m.group(1), m.group(2)
    t = version_tuple(ver)
    major = t[0]
    if tool or major == 1 or major == 0:           # e2fsprogs/mke2fs release (kernel versions start at 2)
        if t < E2FS_CUTOFF or (t[:2] < E2FS_CUTOFF[:2]) or t == E2FS_CUTOFF:
            return CUT, True
        return since, False
    if t < KERNEL_CUTOFF or t == KERNEL_CUTOFF:
        return CUT, True
    return since, False


# ---------------------------------------------------------------------------------------------------------- main

def load_baseline(apply_mode, rebase, rep):
    names = ['cases.jsonl', 'sources-skipped.tsv', 'ledger-candidates.jsonl']
    state_p = os.path.join(WORK, 'apply-state.json')
    if os.path.isdir(BASE) and not rebase:
        if os.path.exists(state_p):
            st = json.load(open(state_p, encoding='utf-8'))
            for n in names:
                if st.get(n) and sha(os.path.join(CAT, n)) != st[n]:
                    raise SystemExit(f'{n} was changed after the last --apply; not overwriting it. Use --rebase to take the current files as the baseline.')
        src = BASE
    else:
        src = CAT
        if os.path.isdir(BASE) and rebase:
            shutil.rmtree(BASE)
    return {n: os.path.join(src, n) for n in names}, names


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--apply', action='store_true')
    ap.add_argument('--rebase', action='store_true')
    a = ap.parse_args()
    rep = Rep()
    paths, names = load_baseline(a.apply, a.rebase, rep)
    existing = read_jsonl(paths['cases.jsonl'])
    decisions = json.load(open(os.path.join(WORK, 'apply-decisions.json'), encoding='utf-8'))

    # ---- baseline cases, with the link fields every record carries now
    cases = collections.OrderedDict()
    for r in existing:
        r = dict(r)
        r.setdefault('supersedes', None)
        r.setdefault('superseded_by', None)
        cases[r['id']] = r
    n_existing = len(cases)
    max_no = collections.defaultdict(int)
    for cid in cases:
        f, n = cid.rsplit('-', 1)
        max_no[f] = max(max_no[f], int(n))

    # ---- collect NEW records
    new = collections.OrderedDict()
    origin = {}
    for p in sorted(glob.glob(os.path.join(WORK, 'R[0-9][0-9].jsonl'))):
        grp = os.path.basename(p).split('.')[0]
        for rec in read_jsonl(p):
            if not rec['id'].startswith('NEW-'):
                rep.add('non-NEW record in a group file', f'{grp}: {rec["id"]}')
                continue
            if rec['id'] in new:
                rep.add('duplicate NEW id', rec['id'])
                continue
            r = dict(rec)
            for k in ('variants',):
                r.setdefault(k, [])
            for k in ('producible_by', 'supersedes', 'superseded_by'):
                r.setdefault(k, None)
            # feature: same form as the existing records (EXT4-<AREA>), the area prefix of the id
            feat = str(r['feature']).strip().upper()
            if not feat.startswith('EXT4-'):
                feat = 'EXT4-' + feat
            if feat != r['feature']:
                rep.add('feature normalised', f'{r["id"]}: {r["feature"]} -> {feat}')
            r['feature'] = feat
            new[r['id']] = r
            origin[r['id']] = grp

    # ---- duplicates: decisions
    drops = {}
    for d in decisions['merge']:
        if d['drop'] not in new or d['into'] not in new:
            rep.add('merge decision names an unknown NEW id', json.dumps(d)[:100])
            continue
        drops[d['drop']] = d

    def canon(x):
        seen = []
        while x in drops:
            if x in seen:
                raise SystemExit(f'merge cycle at {x}')
            seen.append(x)
            x = drops[x]['into']
        return x

    # candidate pairs the script finds: same feature, shares an exact source ref (file: symbol) outside git history
    def refkeys(r):
        return {s['ref'].split(' (')[0].strip() for s in r['source'] if not s['ref'].startswith('git')}
    reviewed = set()
    for g in decisions['keep_distinct']:
        for i in g['ids']:
            for j in g['ids']:
                reviewed.add((i, j))
    for d in decisions['merge']:
        reviewed.add((d['drop'], d['into']))
        reviewed.add((d['into'], d['drop']))
    ids = list(new)
    n_pairs = 0
    for i, x in enumerate(ids):
        for y in ids[i + 1:]:
            if new[x]['feature'] == new[y]['feature'] and refkeys(new[x]) & refkeys(new[y]):
                n_pairs += 1
                if (x, y) not in reviewed:
                    rep.add('unreviewed duplicate candidate', f'{x} / {y}: {sorted(refkeys(new[x]) & refkeys(new[y]))[:2]}')

    # ---- fold the dropped records into their targets
    for old, d in drops.items():
        src, dst = new[old], new[canon(old)]
        dst['source'] = uniq(dst['source'] + src['source'])
        dst['applies_to'] = uniq(dst['applies_to'] + [x for x in src['applies_to'] if x not in dst['applies_to']])
        dst['interacts_with'] = uniq(dst['interacts_with'] + src['interacts_with'])
        for k in ('supersedes', 'superseded_by'):
            if dst[k] is None and src[k] is not None:
                dst[k] = src[k]
        dst['notes'] = (dst['notes'].rstrip() + ' ' + d['notes_add']).strip() if d.get('notes_add') else dst['notes']
        rep.add('duplicate folded', f'{old} -> {canon(old)}')
    survivors = [i for i in new if i not in drops]

    # ---- assign ids
    idmap = collections.OrderedDict()
    restore = read_jsonl(os.path.join(XREF, 'restore.jsonl'))
    for r in restore:
        f, n = r['id'].rsplit('-', 1)
        max_no[f] = max(max_no[f], int(n))
    for nid in sorted(survivors):
        f = new[nid]['feature']
        max_no[f] += 1
        idmap[nid] = f'{f}-{max_no[f]:03d}'
    for old in drops:
        idmap[old] = idmap[canon(old)]

    def fix(s):
        return NEW_RE.sub(lambda m: idmap.get(m.group(0), m.group(0)), s)

    final_new = collections.OrderedDict()
    for nid in sorted(survivors):
        r = remap(new[nid], fix)
        r['id'] = idmap[nid]
        final_new[r['id']] = r

    # restored cases
    restored = []
    for rec in restore:
        r = dict(rec)
        for k in ('supersedes', 'superseded_by', 'producible_by'):
            r.setdefault(k, None)
        r.setdefault('variants', [])
        if r['id'] in cases:
            rep.add('restore target already present', r['id'])
            continue
        final_new[r['id']] = remap(r, fix)
        restored.append(r['id'])

    # ---- since clamp, source form, field order for the new records
    for r in final_new.values():
        ns, ch = clamp_since(r['since'])
        if ch:
            ev = r['since']
            r['since'] = ns
            r['notes'] = (r['notes'].rstrip() + f' Version evidence before the cut-off: {ev}.').strip()
            rep.add('since clamped to "<= v2.6.28"', f'{r["id"]}: {ev[:70]}')
        src = []
        for s in r['source']:
            s = dict(s)
            s.setdefault('at', AT.get(s['kind']))
            src.append(s)
        r['source'] = uniq(src)
        if not r['source']:
            rep.add('no citation', r['id'])
    for cid, r in final_new.items():
        cases[cid] = r
        for f in ('written_by',):
            r[f] = dict(r[f])

    # ---- links: drop bare references; check every id exists
    for cid in list(final_new):
        r = cases[cid]
        keep = []
        for x in r['interacts_with']:
            if ID_RE.match(x) and x in cases:
                keep.append(x)
            elif ID_RE.match(x):
                rep.add('interacts_with target does not exist', f'{cid}: {x}')
            else:
                rep.add('non-id interacts_with entry dropped', f'{cid}: {x}')
        r['interacts_with'] = sorted(set(x for x in keep if x != cid))
        for k in ('supersedes', 'superseded_by'):
            if r[k] is not None and r[k] not in cases:
                rep.add('link target does not exist', f'{cid}.{k}: {r[k]}')
    # decision links on existing cases
    for l in decisions['links']:
        t = idmap.get(l['superseded_by'], l['superseded_by'])
        c = cases.get(l['id'])
        if c is None or t not in cases:
            rep.add('link decision names an unknown case', json.dumps(l)[:100])
            continue
        c['superseded_by'] = t
    # reverse links, for every record that is new or changed here
    touched = set(final_new) | {l['id'] for l in decisions['links']}
    for cid in sorted(touched):
        r = cases[cid]
        for x in r['interacts_with']:
            if cid not in cases[x]['interacts_with']:
                cases[x]['interacts_with'] = sorted(set(cases[x]['interacts_with'] + [cid]))
                rep.add('reverse interacts_with added', f'{x} <- {cid}') if x in existing_ids(existing) else None
        if r['supersedes'] is not None:
            o = cases[r['supersedes']]
            if o['superseded_by'] in (None, cid):
                o['superseded_by'] = cid
            else:
                rep.add('link conflict', f'{o["id"]}.superseded_by is {o["superseded_by"]}, wanted {cid}')
        if r['superseded_by'] is not None:
            o = cases[r['superseded_by']]
            if o['supersedes'] in (None, cid):
                o['supersedes'] = cid
            else:
                rep.add('link conflict', f'{o["id"]}.supersedes is {o["supersedes"]}, wanted {cid}')
    for n in decisions.get('notes_append', []):
        if n['id'] in cases and n['text'] not in cases[n['id']]['notes']:
            cases[n['id']]['notes'] = (cases[n['id']]['notes'].rstrip() + ' ' + n['text']).strip()

    # ---- citations
    cites_added = 0
    for p in sorted(glob.glob(os.path.join(WORK, 'R[0-9][0-9].cites.jsonl'))):
        for rec in read_jsonl(p):
            cid = idmap.get(rec['id'], rec['id'])
            if cid not in cases:
                rep.add('citation for an unknown case', f'{os.path.basename(p)}: {rec["id"]}')
                continue
            s = dict(rec['source_add'])
            s.setdefault('at', AT[s['kind']])
            have = {(x['kind'], x['ref']) for x in cases[cid]['source']}
            if (s['kind'], s['ref']) in have:
                continue
            cases[cid]['source'].append(s)
            cites_added += 1
    for rec in decisions['citation_replace']:
        c = cases[rec['id']]
        hit = [s for s in c['source'] if s['ref'] == rec['old_ref']]
        if not hit:
            rep.add('citation replacement not found', f'{rec["id"]}: {rec["old_ref"][:60]}')
            continue
        for s in hit:
            s['ref'] = rec['new_ref']
        c['source'] = uniq(c['source'])
    fixed = 0
    for rec in read_jsonl(os.path.join(WORK, 'citation-fixes.jsonl')):
        c = cases.get(rec['id'])
        hit = [s for s in c['source'] if s['ref'] == rec['old_ref']] if c else []
        if not hit:
            rep.add('citation fix not applicable', f'{rec["id"]}: {rec["old_ref"][:60]}')
            continue
        for s in hit:
            s['ref'] = rec['new_ref']
        c['source'] = uniq(c['source'])
        fixed += 1

    # ---- no NEW-* left anywhere
    for cid, r in cases.items():
        if NEW_RE.search(json.dumps(r, ensure_ascii=False)):
            rep.add('NEW-* reference left in a record', cid)
    out = []
    for cid in sorted(cases):
        r = cases[cid]
        out.append({k: r[k] for k in FIELDS})

    # ---- skips
    cited_heads = set()
    for r in out:
        for s in r['source']:
            cited_heads.add(s['ref'].split(':')[0].strip())
    with open(paths['sources-skipped.tsv'], encoding='utf-8', newline='') as f:
        skip_lines = f.read().split('\n')
    if skip_lines and skip_lines[-1] == '':
        skip_lines.pop()
    have_skip = {tuple(l.split('\t')[:2]) for l in skip_lines[1:]}
    added_skips, dropped_cited, dup_skips = [], [], 0
    for p in sorted(glob.glob(os.path.join(WORK, 'R[0-9][0-9].skips.tsv'))):
        with open(p, encoding='utf-8', newline='') as f:
            rows = [l for l in f.read().split('\n') if l.strip()]
        for l in rows:
            cells = l.split('\t')
            if cells[:2] == ['repo', 'path']:
                continue
            if len(cells) < 3:
                rep.add('skip row without a reason', f'{os.path.basename(p)}: {l[:80]}')
                continue
            key = (cells[0], cells[1])
            if key in have_skip:
                dup_skips += 1
                continue
            if cells[1] in cited_heads:
                dropped_cited.append(cells[1])
                continue
            have_skip.add(key)
            added_skips.append('\t'.join(cells[:3]))

    # ---- ledger
    ledger = read_jsonl(paths['ledger-candidates.jsonl'])
    lkey = lambda w: re.sub(r'\W+', ' ', w.lower()).strip()
    have_l = {lkey(r['what']) for r in ledger}
    added_ledger, dup_ledger = [], 0
    for p in sorted(glob.glob(os.path.join(WORK, 'R[0-9][0-9].ledger.jsonl'))):
        for rec in read_jsonl(p):
            rec = remap(rec, fix)
            rec['cases'] = sorted(set(rec.get('cases', [])))
            for c in rec['cases']:
                if c not in cases:
                    rep.add('ledger case id does not exist', f'{os.path.basename(p)}: {c}')
            if lkey(rec['what']) in have_l:
                dup_ledger += 1
                continue
            have_l.add(lkey(rec['what']))
            if rec.get('status') not in ('verified', 'unverified'):
                rep.add('ledger row without status', rec['what'][:60])
            added_ledger.append(rec)

    # ---- summary
    per_area = collections.Counter(c.rsplit('-', 1)[0] for c in final_new)
    print(f'cases: {n_existing} -> {len(out)}; new {len(final_new) - len(restored)} (from {len(new)} NEW records, {len(drops)} folded), restored {len(restored)}')
    for k, v in sorted(per_area.items()):
        print(f'  {k}: +{v}')
    print(f'candidate duplicate pairs found: {n_pairs}; decisions: {len(drops)} merged, {len(decisions["keep_distinct"])} distinct groups')
    print(f'citations: {cites_added} added, {fixed} fixes applied, {len(decisions["citation_replace"])} replacements')
    print(f'skips: {len(added_skips)} appended, {dup_skips} already present, {len(dropped_cited)} dropped because the file is cited: {dropped_cited}')
    print(f'ledger: {len(added_ledger)} appended ({collections.Counter(r.get("status") for r in added_ledger)}), {dup_ledger} duplicates')
    bad = rep.dump({'unreviewed duplicate candidate', 'duplicate NEW id', 'merge decision names an unknown NEW id', 'no citation',
                    'interacts_with target does not exist', 'link target does not exist', 'link decision names an unknown case',
                    'link conflict', 'citation for an unknown case', 'citation replacement not found',
                    'NEW-* reference left in a record', 'ledger case id does not exist', 'ledger row without status',
                    'skip row without a reason', 'non-NEW record in a group file', 'restore target already present'})
    if not a.apply:
        print('dry run: nothing written')
        sys.exit(1 if bad else 0)
    if bad:
        print('unresolved items: nothing written')
        sys.exit(1)

    # ---- write
    if not os.path.isdir(BASE):
        os.makedirs(BASE)
        for n in names:
            shutil.copyfile(os.path.join(CAT, n), os.path.join(BASE, n))
    write_jsonl(os.path.join(CAT, 'cases.jsonl'), out)
    with open(os.path.join(CAT, 'sources-skipped.tsv'), 'w', encoding='utf-8', newline='\n') as f:
        f.write('\n'.join(skip_lines + added_skips) + '\n')
    write_jsonl(os.path.join(CAT, 'ledger-candidates.jsonl'), ledger + added_ledger)
    with open(os.path.join(WORK, 'apply-idmap.tsv'), 'w', encoding='utf-8', newline='\n') as f:
        f.write('old\tnew\tnote\n')
        for o, n in idmap.items():
            f.write(f'{o}\t{n}\t{"folded into this case" if o in drops else ""}\n')
        for r in restored:
            f.write(f'{r}\t{r}\trestored\n')
    json.dump({n: sha(os.path.join(CAT, n)) for n in names}, open(os.path.join(WORK, 'apply-state.json'), 'w', encoding='utf-8'), indent=1)
    print('written')


def existing_ids(existing, _cache={}):
    if 'ids' not in _cache:
        _cache['ids'] = {r['id'] for r in existing}
    return _cache['ids']


if __name__ == '__main__':
    main()
