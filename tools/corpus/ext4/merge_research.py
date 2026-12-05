#!/usr/bin/env python3
"""Merge the per-area research output of the ext4 research agents into the catalog.

Usage (from the repository root):
    python tools/corpus/ext4/merge_research.py [--catalog catalog/ext4]

Reads
    catalog/ext4/work/research/<area>.cases.jsonl, <area>.anchor-map.tsv, <area>.version-notes.jsonl
    catalog/ext4/anchors/*.tsv                     (written by anchors/extract.py)
    tools/corpus/ext4/merge_decisions.json         hand decisions: duplicates, cross-area references, status
    tools/corpus/ext4/merge_additions.json         cases and anchor-map rows added while closing the anchor map
Writes
    catalog/ext4/cases.jsonl, anchor-map.tsv, ledger-candidates.jsonl

Every run starts from the research files again, so the output is a pure function of the inputs. The script prints a report of
everything it normalised or could not resolve and exits 1 when something is left unresolved.
"""
import argparse
import collections
import glob
import json
import os
import re
import sys

FIELDS = ['id', 'feature', 'name', 'status', 'basis', 'source', 'since', 'version_signal', 'written_by', 'applies_to',
          'interacts_with', 'requires', 'excludes', 'variants', 'producible_by', 'trigger', 'proof', 'logical_effect', 'notes']
KINDS = ('kernel', 'doc', 'e2fsprogs')
PINS = ('v7.3', 'v1.47.4')
BASIS = ('specified', 'observed')
SIGNALS = ('version-number', 'flag:compat', 'flag:ro_compat', 'flag:incompat', 'structure-version', 'none')
APPLIES = ('file', 'directory', 'symlink', 'chardev', 'blockdev', 'fifo', 'socket', 'filesystem', 'journal', 'group', 'special-inode')
STATUSES = ('hypothesis', 'proven', 'could-not-trigger', 'not-relevant', 'retired')
VN_KINDS = ('format-change', 'default-change', 'old-only', 'new-only', 'refused-by-newer', 'tool-only')
ID_RE = re.compile(r'EXT4-[A-Z0-9]+-\d{3}(?!\d)')
ID_FULL = re.compile(r'EXT4-[A-Z0-9]+-\d{3}')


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


def uniq(seq):
    seen, out = set(), []
    for x in seq:
        if x not in seen:
            seen.add(x)
            out.append(x)
    return out


class Report:
    def __init__(self):
        self.lines = collections.defaultdict(list)

    def add(self, kind, text):
        self.lines[kind].append(text)

    def counts(self):
        return {k: len(v) for k, v in sorted(self.lines.items())}

    def dump(self, unresolved_kinds):
        for k, v in sorted(self.lines.items()):
            print(f'-- {k}: {len(v)}')
            for t in v[:40]:
                print('   ', t)
            if len(v) > 40:
                print(f'    ... {len(v) - 40} more')
        return any(k in unresolved_kinds for k in self.lines)


# ------------------------------------------------------------------------------------------------ normalisation

def normalise(rec, area, rep):
    """Return the record with the catalog field order, small deviations fixed and every fix reported."""
    r = dict(rec)
    cid = r.get('id', '?')
    for k in ('variants',):
        r.setdefault(k, [])
    r.setdefault('producible_by', None)
    for k in FIELDS:
        if k not in r:
            rep.add('missing field', f'{cid}: {k}')
            r[k] = [] if k in ('source', 'applies_to', 'interacts_with', 'requires', 'excludes', 'variants') else None
    extra = [k for k in r if k not in FIELDS]
    if extra:
        rep.add('unknown field dropped', f'{cid}: {extra}')
    if not ID_FULL.fullmatch(cid) or not cid.startswith(r['feature'] + '-'):
        rep.add('bad id/feature', f'{cid} / {r["feature"]}')
    for k in ('name', 'trigger', 'proof', 'logical_effect', 'notes'):
        if not isinstance(r[k], str):
            rep.add('non-string field', f'{cid}: {k}')
            r[k] = '' if r[k] is None else str(r[k])
        r[k] = r[k].strip()
    if r['status'] != 'hypothesis':
        rep.add('status normalised', f'{cid}: {r["status"]} -> hypothesis')
        r['status'] = 'hypothesis'
    if r['basis'] not in BASIS:
        rep.add('bad basis', f'{cid}: {r["basis"]}')
    # sources
    src = []
    for s in r['source'] or []:
        if not (isinstance(s, dict) and set(s) == {'kind', 'ref', 'at'} and s['kind'] in KINDS and s['at'] in PINS and str(s['ref']).strip()):
            rep.add('bad source', f'{cid}: {s}')
            continue
        src.append({'kind': s['kind'], 'ref': s['ref'].strip(), 'at': s['at']})
    r['source'] = uniq_dicts(src)
    if not r['source']:
        rep.add('no citation', cid)
    if r['basis'] == 'specified' and not any(s['kind'] == 'doc' for s in r['source']):
        rep.add('basis specified without a doc citation -> observed', cid)
        r['basis'] = 'observed'
    # version fields
    if r['version_signal'] not in SIGNALS:
        rep.add('bad version_signal', f'{cid}: {r["version_signal"]}')
    if isinstance(r['since'], str):
        r['since'] = re.sub(r';?\s*kernel since unknown', '', r['since']).strip() or None
    elif r['since'] is not None:
        rep.add('bad since', f'{cid}: {r["since"]!r}')
        r['since'] = str(r['since'])
    w = r['written_by']
    if not isinstance(w, dict) or set(w) != {'from', 'to', 'option'}:
        rep.add('bad written_by', f'{cid}: {w!r}')
        w = {'from': (w or {}).get('from') if isinstance(w, dict) else None, 'to': (w or {}).get('to') if isinstance(w, dict) else None,
             'option': (w or {}).get('option') if isinstance(w, dict) else None}
    r['written_by'] = {k: (str(w[k]).strip() or None) if w[k] is not None else None for k in ('from', 'to', 'option')}
    for k in ('applies_to', 'interacts_with', 'requires', 'excludes'):
        if not isinstance(r[k], list) or any(not isinstance(x, str) for x in r[k]):
            rep.add('bad list field', f'{cid}: {k}')
            r[k] = [str(x) for x in (r[k] if isinstance(r[k], list) else [r[k]])]
        r[k] = uniq([x.strip() for x in r[k] if x.strip()])
    for a in r['applies_to']:
        if a not in APPLIES:
            rep.add('bad applies_to', f'{cid}: {a}')
    if not r['applies_to']:
        rep.add('empty applies_to', cid)
    r['_area'] = area
    return r


def carry_status(dst, src):
    """Keep the ledger row's `status` and `version_citation` fields when rows are merged; a verified row wins."""
    st = src.get('status')
    if st and (dst.get('status') != 'verified'):
        dst['status'] = st
        if src.get('version_citation'):
            dst['version_citation'] = src['version_citation']
    elif st == 'verified' and 'version_citation' not in dst and src.get('version_citation'):
        dst['version_citation'] = src['version_citation']


def uniq_dicts(items):
    seen, out = set(), []
    for d in items:
        key = json.dumps(d, sort_keys=True)
        if key not in seen:
            seen.add(key)
            out.append(d)
    return out


# ------------------------------------------------------------------------------------------------ merge

def main():
    here = os.path.dirname(os.path.abspath(__file__))
    ap = argparse.ArgumentParser()
    ap.add_argument('--catalog', default=os.path.join(here, '..', '..', '..', 'catalog', 'ext4'))
    ap.add_argument('--decisions', default=os.path.join(here, 'merge_decisions.json'))
    ap.add_argument('--additions', default=os.path.join(here, 'merge_additions.json'))
    a = ap.parse_args()
    cat = os.path.normpath(a.catalog)
    rep = Report()

    decisions = json.load(open(a.decisions, encoding='utf-8'))
    additions = json.load(open(a.additions, encoding='utf-8')) if os.path.exists(a.additions) else {}

    # ---- load and normalise
    staged, area_of = {}, {}
    areas = sorted(os.path.basename(p).split('.')[0] for p in glob.glob(os.path.join(cat, 'work', 'research', '*.cases.jsonl')))
    for area in areas:
        for rec in read_jsonl(os.path.join(cat, 'work', 'research', f'{area}.cases.jsonl')):
            r = normalise(rec, area, rep)
            if r['id'] in staged:
                rep.add('duplicate id', r['id'])
                continue
            staged[r['id']] = r
            area_of[r['id']] = area

    # ---- decisions: removals
    removals = decisions.get('remove', {})
    for old, d in removals.items():
        if old not in staged:
            rep.add('decision for unknown case', old)
        for t in d['into']:
            if t not in staged:
                rep.add('decision target unknown', f'{old} -> {t}')

    def canon(cid, seen=()):
        """The surviving case that replaced cid."""
        if cid in removals:
            if cid in seen:
                raise SystemExit(f'removal cycle at {cid}')
            return canon(removals[cid]['into'][0], seen + (cid,))
        return cid

    def canon_all(cid):
        """Every surviving case the removed cid was redirected to (for the anchor map)."""
        if cid not in removals:
            return [cid]
        out = []
        for t in removals[cid]['into']:
            out.extend(canon_all(t))
        return uniq(out)

    cases = {k: v for k, v in staged.items() if k not in removals}

    def remap_text(s):
        return ID_RE.sub(lambda m: canon(m.group(0)) if m.group(0) in removals else m.group(0), s)

    for r in cases.values():
        for k in ('name', 'trigger', 'proof', 'logical_effect', 'notes'):
            r[k] = remap_text(r[k])
        for k in ('requires', 'excludes'):
            r[k] = uniq([remap_text(x) for x in r[k]])
            r[k] = [x for x in r[k] if x != r['id']]

    # fold each removed case into its first target
    for old, d in removals.items():
        if old not in staged:
            continue
        src, dst = staged[old], cases[canon(old)]
        dst['source'] = uniq_dicts(dst['source'] + src['source'])
        dst['applies_to'] = [x for x in APPLIES if x in set(dst['applies_to']) | set(src['applies_to'])]
        if dst['since'] is None and src['since']:
            dst['since'] = src['since']
        if not any(dst['written_by'].values()) and any(src['written_by'].values()):
            dst['written_by'] = dict(src['written_by'])
        dst['notes'] = (dst['notes'] + ' ' + d['note']).strip()
        for k in ('trigger', 'proof'):
            if d.get(k + '_add'):
                dst[k] = (dst[k] + ' ' + d[k + '_add']).strip()

    # ---- statuses and gaps
    for cid, d in decisions.get('status', {}).items():
        if cid not in cases:
            rep.add('status decision for unknown case', cid)
            continue
        if d['status'] not in STATUSES:
            rep.add('bad status decision', cid)
        cases[cid]['status'] = d['status']
        cases[cid]['notes'] = (cases[cid]['notes'] + ' ' + d['note']).strip()
    for cid, text in decisions.get('gaps', {}).items():
        if cid in cases:
            cases[cid]['notes'] = (cases[cid]['notes'] + ' ' + text).strip()
        else:
            rep.add('gap decision for unknown case', cid)

    # ---- interactions
    interacts = decisions.get('interacts', {})
    for cid in interacts:
        if cid not in staged:
            rep.add('interacts decision for unknown case', cid)
    new_inter = {}
    for cid, r in cases.items():
        own = r['_area']
        keep, cross = [], []
        for x in r['interacts_with']:
            if ID_FULL.fullmatch(x) and x in staged:
                (keep if area_of[x] == own else cross).append(canon(x))
            else:
                cross.append(x)
        # the removed duplicates' own-area references move to the survivor
        for old in removals:
            if old in staged and canon(old) == cid:
                keep += [canon(x) for x in staged[old]['interacts_with'] if x in staged and area_of[x] == area_of[old]]
        if cid in interacts:
            final = keep + interacts[cid]
        else:
            bare = [x for x in cross if not (ID_FULL.fullmatch(x) and x in staged or x in cases)]
            if bare:
                rep.add('unresolved interacts_with', f'{cid}: {bare}')
            final = keep + [canon(x) for x in cross if ID_FULL.fullmatch(x) and x in staged]
            if cross and not bare:
                rep.add('cross-area reference kept without a decision', f'{cid}: {cross}')
        final = [x for x in uniq(final) if x != cid]
        for x in final:
            if x not in cases:
                rep.add('interacts_with target does not exist', f'{cid}: {x}')
        new_inter[cid] = [x for x in final if x in cases]
    # symmetry
    for cid, lst in list(new_inter.items()):
        for x in lst:
            if cid not in new_inter[x]:
                new_inter[x].append(cid)
    for cid, r in cases.items():
        r['interacts_with'] = sorted(new_inter[cid])

    # ---- additions (new cases from closing the anchor map)
    for rec in additions.get('cases', []):
        r = normalise(rec, 'added', rep)
        if r['id'] in cases or r['id'] in staged:
            rep.add('duplicate id', f'{r["id"]} (additions)')
            continue
        for k in ('interacts_with', 'requires', 'excludes'):
            r[k] = [x for x in r[k]]
        cases[r['id']] = r
        area_of[r['id']] = 'added'
        for x in r['interacts_with']:
            if x in cases and r['id'] not in cases[x]['interacts_with']:
                cases[x]['interacts_with'] = sorted(cases[x]['interacts_with'] + [r['id']])
    for r in cases.values():
        for x in r['interacts_with'] + [y for y in r['requires'] + r['excludes'] if ID_FULL.fullmatch(y)]:
            if x not in cases:
                rep.add('reference to a missing case', f'{r["id"]}: {x}')

    # ---- feature check and write
    out = []
    for cid in sorted(cases):
        r = cases[cid]
        out.append({k: r[k] for k in FIELDS})
    write_jsonl(os.path.join(cat, 'cases.jsonl'), out)
    per_feature = collections.Counter(r['feature'] for r in out)

    # ---- anchors
    anchors = {}  # (list, item) -> True, ordered
    for path in sorted(glob.glob(os.path.join(cat, 'anchors', '*.tsv'))):
        lst = os.path.basename(path)[:-4]
        with open(path, encoding='utf-8') as f:
            for line in list(f)[1:]:
                item = line.split('\t')[0].strip()
                if item:
                    anchors.setdefault((lst, item), True)

    rows_by_area = collections.defaultdict(lambda: collections.defaultdict(lambda: {'cases': [], 'reasons': [], 'nr': False, 'see': []}))
    for area in areas:
        p = os.path.join(cat, 'work', 'research', f'{area}.anchor-map.tsv')
        if not os.path.exists(p):
            rep.add('missing anchor map', area)
            continue
        with open(p, encoding='utf-8') as f:
            lines = [ln.rstrip('\n') for ln in f][1:]
        for ln in lines:
            if not ln.strip():
                continue
            cells = (ln.split('\t') + ['', '', '', ''])[:4]
            item, lst, cell, reason = (c.strip() for c in cells)
            if (lst, item) not in anchors:
                rep.add('anchor-map row for an item not in the anchor lists', f'{area}: {lst} {item}')
                continue
            e = rows_by_area[area][(lst, item)]
            for tok in re.split(r'[,\s]+', cell):
                if not tok:
                    continue
                if ID_FULL.fullmatch(tok):
                    e['cases'].append(tok)
                elif tok == 'not-relevant':
                    e['nr'] = True
                elif tok.startswith('see-area:'):
                    e['see'].append(tok.split(':', 1)[1])
                else:
                    rep.add('unparsed anchor-map cell token', f'{area}: {lst} {item}: {tok}')
            m = re.match(r'see-area:\s*(\w+)', reason)
            if m:
                e['see'].append(m.group(1))
            elif reason:
                e['reasons'].append(reason)

    merged = {}
    for key in anchors:
        merged[key] = {'cases': [], 'reasons': [], 'nr': False, 'nr_reasons': []}
    for area, rows in rows_by_area.items():
        for key, e in rows.items():
            m = merged[key]
            m['cases'] += e['cases']
            if e['nr']:
                m['nr'] = True
                m['nr_reasons'] += e['reasons']
            else:
                m['reasons'] += e['reasons']
            for owner in e['see']:
                other = rows_by_area.get(owner, {}).get(key)
                if other and other['cases']:
                    m['cases'] += other['cases']
                elif other and other['nr']:
                    m['nr'] = True
                    m['nr_reasons'] += other['reasons']
                else:
                    rep.add('see-area target has no row', f'{area} -> {owner}: {key[0]} {key[1]}')

    for add in additions.get('map', []):
        key = (add['list'], add['item'])
        if key not in anchors:
            rep.add('additions map row for an item not in the anchor lists', f'{key}')
            continue
        m = merged[key]
        if add.get('replace'):
            m.update({'cases': [], 'reasons': [], 'nr': False, 'nr_reasons': []})
        if add['cases'] == 'not-relevant':
            m['nr'] = True
            m['nr_reasons'].append(add['reason'])
        else:
            m['cases'] += add['cases']
            if add.get('reason'):
                m['reasons'].append(add['reason'])

    out_rows = []
    for key in anchors:
        m = merged[key]
        ids = []
        for c in m['cases']:
            for t in canon_all(c):
                if t in cases:
                    ids.append(t)
                else:
                    rep.add('anchor-map case id does not exist', f'{key[0]} {key[1]}: {c}')
        ids = sorted(uniq(ids))
        if ids:
            cell, reason = ','.join(ids), '; '.join(uniq(m['reasons']))
        elif m['nr']:
            cell, reason = 'not-relevant', '; '.join(uniq(m['nr_reasons']))
            if not reason:
                rep.add('not-relevant without a reason', f'{key[0]} {key[1]}')
        else:
            cell, reason = '', ''
        # an agent's "see-area:<area>" pointer is routing text, not a reason
        reason = '; '.join(seg for seg in (x.strip() for x in reason.split(';')) if seg and 'see-area:' not in seg)
        reason = re.sub(r'\s+', ' ', reason)
        out_rows.append((key[1], key[0], cell, reason))
    with open(os.path.join(cat, 'anchor-map.tsv'), 'w', encoding='utf-8', newline='\n') as f:
        f.write('item\tlist\tcases\treason\n')
        for row in out_rows:
            f.write('\t'.join(row) + '\n')
    unmapped = [r for r in out_rows if not r[2]]
    nr = [r for r in out_rows if r[2] == 'not-relevant']

    # ---- version notes
    vn = {}
    for area in areas:
        p = os.path.join(cat, 'work', 'research', f'{area}.version-notes.jsonl')
        if not os.path.exists(p):
            continue
        for rec in read_jsonl(p):
            if rec.get('kind') not in VN_KINDS:
                rep.add('version-note kind normalised', f'{rec.get("kind")} -> format-change: {rec["what"][:60]}')
                rec['kind'] = 'format-change'
            ids = []
            for c in rec.get('cases', []):
                for t in canon_all(c):
                    if t in cases:
                        ids.append(t)
                    else:
                        rep.add('version-note case id does not exist', f'{area}: {c}')
            key = re.sub(r'\W+', ' ', rec['what'].lower()).strip()
            if key in vn:
                v = vn[key]
                v['area'] = ','.join(uniq(v['area'].split(',') + [rec['area']]))
                v['cases'] = sorted(uniq(v['cases'] + ids))
                v['source'] = uniq_dicts(v['source'] + rec['source'])
                if v['confidence'] != 'cited' and rec['confidence'] == 'cited':
                    v['confidence'] = 'cited'
                carry_status(v, rec)
                if rec['versions'] not in v['versions']:
                    v['versions'] = v['versions'] + '; ' + rec['versions']
                rep.add('version notes merged (identical claim)', rec['what'][:80])
            else:
                vn[key] = {'area': rec['area'], 'what': rec['what'].strip(), 'cases': sorted(uniq(ids)), 'kind': rec['kind'],
                           'versions': rec['versions'], 'source': uniq_dicts(rec['source']), 'confidence': rec['confidence']}
                carry_status(vn[key], rec)
    # claims worded differently by several areas: decisions["version_notes"]["merge"] lists regexes that identify them
    vdec = decisions.get('version_notes', {})
    for grp in vdec.get('merge', []):
        hits = []
        for pat in grp['match']:
            found = [k for k, v in vn.items() if re.search(pat, v['what'])]
            if len(found) != 1:
                rep.add('version-note merge pattern did not match exactly one note', f'{pat}: {len(found)}')
                continue
            hits.append(found[0])
        if len(hits) < 2:
            continue
        first = vn[hits[0]]
        for k in hits[1:]:
            v = vn.pop(k)
            first['area'] = ','.join(uniq(first['area'].split(',') + v['area'].split(',')))
            first['cases'] = sorted(uniq(first['cases'] + v['cases']))
            first['source'] = uniq_dicts(first['source'] + v['source'])
            if v['confidence'] == 'cited':
                first['confidence'] = 'cited'
            carry_status(first, v)
            if v['versions'] not in first['versions']:
                first['versions'] += '; ' + v['versions']
            rep.add('version notes merged (same claim, different wording)', v['what'][:80])
    for pat, ids in vdec.get('add_cases', {}).items():
        found = [v for v in vn.values() if re.search(pat, v['what'])]
        if len(found) != 1:
            rep.add('version-note add_cases pattern did not match exactly one note', pat)
            continue
        found[0]['cases'] = sorted(uniq(found[0]['cases'] + ids))
    for v in vn.values():
        for c in v['cases']:
            if c not in cases:
                rep.add('version-note case id does not exist', c)
    vn_rows = sorted(vn.values(), key=lambda v: (v['cases'][:1], v['what']))
    write_jsonl(os.path.join(cat, 'ledger-candidates.jsonl'), vn_rows)

    # ---- not-covered.md: hand-written sections from the decisions, then the not-relevant cases and anchor items
    lines = ['# ext4: not covered', '',
             'Generated by tools/corpus/ext4/merge_research.py from merge_decisions.json ("not_covered") and the catalog. Anchor items and',
             'features that are set aside, each with the reason.', '']
    for sec in decisions.get('not_covered', []):
        lines += [f'## {sec["title"]}', '']
        for it in sec['items']:
            lines.append(f'- {it}')
        lines.append('')
    nr_cases = [r for r in out if r['status'] == 'not-relevant']
    if nr_cases:
        lines += ['## Cases with status not-relevant', '']
        for r in nr_cases:
            lines.append(f'- {r["id"]} ({r["name"]}): {r["notes"].split(". ")[-1].strip()}')
        lines.append('')
    lines += ['## Anchor items marked not-relevant', '',
              f'{len(nr)} items, grouped by anchor list and reason. A person should review this list.', '']
    by_list = collections.defaultdict(lambda: collections.defaultdict(list))
    for item, lst, cell, reason in out_rows:
        if cell == 'not-relevant':
            by_list[lst][reason].append(item)
    for lst in sorted(by_list):
        lines += [f'### {lst}', '']
        for reason, items in sorted(by_list[lst].items(), key=lambda kv: (-len(kv[1]), kv[0])):
            lines.append(f'- {reason}: ' + ', '.join(f'`{i}`' for i in items))
        lines.append('')
    with open(os.path.join(cat, 'not-covered.md'), 'w', encoding='utf-8', newline=chr(10)) as f:
        f.write(chr(10).join(lines).rstrip(chr(10)) + chr(10))

    # ---- summary
    print(f'cases: {len(out)} ({len(staged)} staged, {len(removals)} duplicates removed, {len(additions.get("cases", []))} added)')
    for feat, n in sorted(per_feature.items()):
        print(f'  {feat}: {n}')
    print(f'anchor items: {len(out_rows)}; mapped {len(out_rows) - len(unmapped) - len(nr)}, not-relevant {len(nr)}, unmapped {len(unmapped)}')
    print(f'version notes: {len(vn_rows)}')
    bad = rep.dump({'unresolved interacts_with', 'duplicate id', 'bad source', 'no citation', 'bad basis', 'bad version_signal',
                    'bad id/feature', 'interacts_with target does not exist', 'reference to a missing case', 'decision target unknown',
                    'decision for unknown case', 'bad applies_to', 'missing field', 'anchor-map case id does not exist',
                    'version-note case id does not exist', 'not-relevant without a reason'})
    sys.exit(1 if bad else 0)


if __name__ == '__main__':
    main()
