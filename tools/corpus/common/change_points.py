#!/usr/bin/env python3
"""Collect version change points from a catalog and derive checkpoint releases.

corpus-version-survey steps 2-3. Filesystem-agnostic: --catalog catalog/<fs>.

Rule: SKILL.md steps 2-3 (a plain `since` is not a change point; see the log for what is counted).
Reads   <catalog>/cases.jsonl, <catalog>/ledger-candidates.jsonl, <catalog>/checkpoints.json (cutoff)
Writes  <catalog>/work/version/change-points.jsonl
        <catalog>/work/version/change-points.unparsed.jsonl
        <catalog>/checkpoints.json  (key "checkpoints" only; cutoff, decided_on, decided_by, reason kept)

Repo of a version is told from its form: 1.x is e2fsprogs; 2.6.N or 3.x..9.x (optionally with a leading v, an -rcN
suffix) is a Linux kernel. Anything else (for example "12.1" after "Unicode") is not read as a version.
Pinned versions (catalog/<fs>/sources.json tags, or --pin) are "current as of the survey": a ledger row that merely names
one (v7.3 behaviour, a tool-only fact) is not a change point and is skipped (counted in the summary). A change made in the
pinned release itself is one: it counts when a named past-form case (`superseded_by` set) has a `written_by.to`, because
that case's last writer is an earlier release and the pinned release is where the form stopped (example: a past form last
written by e2fsprogs v1.47.3 and replaced in v1.47.4). The past-form route (a) always counts a change at a pinned release.
Ledger rows of kind `old-only` (a form that is no longer written) count through the cases they name: a named case with a
`written_by.to` and no successor (`superseded_by` empty; a successor is already counted by route (a)) gives the change point
at the release after that last writer, with the range from the case's start to the last writer. An old-only row that names
no such case is not counted (its version text lists introductions and removals together and cannot be read as one change).

Release lists come from the source cache (${CORPUS_SRC:-~/.cache/corpus-src}/{linux,e2fsprogs}/<tag>, full clones).
Exit status 1 if change-points.unparsed.jsonl is non-empty, unless --allow-unparsed.

Older-form range: it starts at the cut-off release, or later when the change point names a past-form case (`superseded_by`
set) that first appears later: the range then starts at that case's `written_by.from`, else its `since` (older_form_start).
Only past-form cases narrow the range; the current-form cases of a default-change row say nothing about the older form. A
point at or before the release where the past form starts is that form's own start, not a change from it: it is counted, not
reported as unparsed.
`--self-test` runs the built-in tests (no catalog is read or written).
"""
import argparse, bisect, json, os, re, subprocess, sys

VER = re.compile(r'(?<![\w.])v?(\d+)\.(\d+)(?:\.(\d+))?(-rc\d+)?(?![\w]|\.\d)')
CHANGE_KINDS = {'format-change', 'default-change'}
OLD_ONLY = 'old-only'
KERNEL_LTS = {'v3.2', 'v3.4', 'v3.10', 'v3.12', 'v3.14', 'v3.16', 'v3.18', 'v4.1', 'v4.4', 'v4.9', 'v4.14', 'v4.19',
              'v5.4', 'v5.10', 'v5.15', 'v6.1', 'v6.6', 'v6.12'}
LE = re.compile(r'(<=|<|≤)\s*$')


def key(t):
    """Sort key: (major, minor, patch, is_release, rc number). rc sorts before the release."""
    a, b, c, rc = t
    return (a, b, c, 0 if rc else 1, rc or 0)


def parse_all(text):
    """Return ([(repo, tuple)], skipped_upper_bounds). Tuple = (a, b, c, rcnum|0)."""
    out = []
    for m in VER.finditer(text):
        a, b, c, rc = int(m.group(1)), int(m.group(2)), m.group(3), m.group(4)
        if LE.search(text[:m.start()]):
            continue  # "<= v2.6.28", "< 4.4" bound the past, they are not a change
        c = int(c) if c is not None else 0
        rcn = int(rc[3:]) if rc else 0
        if a == 1 and (b >= 33 or re.search(r'e2fsprogs\s+v?$', text[:m.start()])):
            repo = 'e2fsprogs'
        elif (a == 2 and b == 6 and m.group(3) is not None) or 3 <= a <= 9:
            repo = 'linux'
        else:
            continue
        out.append((repo, (a, b, c, rcn)))
    return out


def fmt(repo, t):
    a, b, c, rc = t
    if repo == 'e2fsprogs' or (repo == 'linux' and (a == 2 or c)):
        s = f'{a}.{b}.{c}'
    else:
        s = f'{a}.{b}'
    return 'v' + s + (f'-rc{rc}' if rc else '')


def case_start(c, repo):
    """First release of `repo` in which the case's form exists: written_by.from, else since; None if not a version of that repo."""
    wb = c.get('written_by') or {}
    for text in (wb.get('from'), c.get('since')):
        if text:
            for r, t in parse_all(str(text)):
                if r == repo:
                    return t
    return None


def older_form_start(byid, ids, repo):
    """Start of the older-form range for a change point naming the cases `ids`: the earliest start (case_start) among the
    named past-form cases (`superseded_by` set) that have one in `repo`; None (= the cut-off) when there is none, for example
    a row naming only current-form cases, or a past form with a `since` of `<= v2.6.28`."""
    starts = [case_start(byid[i], repo) for i in ids if i in byid and byid[i].get('superseded_by')]
    starts = [s for s in starts if s]
    return min(starts, key=key) if starts else None


def past_form_ended(byid, ids, repo):
    """True when a named past-form case (`superseded_by` set) has a `written_by.to` in `repo`: its last writer is an earlier
    release, so a change at the pinned release is real."""
    for i in ids:
        c = byid.get(i)
        if c and c.get('superseded_by') and (c.get('written_by') or {}).get('to'):
            if any(r == repo for r, _ in parse_all(str((c['written_by'])['to']))):
                return True
    return False


def cache_dir(name):
    root = os.environ.get('CORPUS_SRC') or os.path.join(os.path.expanduser('~'), '.cache', 'corpus-src')
    d = os.path.join(root, name)
    subs = sorted(os.listdir(d)) if os.path.isdir(d) else []
    return os.path.join(d, subs[-1]) if subs else None


def git(d, *args):
    return subprocess.run(['git', '-C', d, *args], capture_output=True, text=True, check=True).stdout


def releases(repo):
    """Sorted list of (key, tuple, tag) for release tags (no rc, no stable point releases of the kernel)."""
    name = repo
    d = cache_dir(name)
    if not d:
        sys.exit(f'no source cache for {name}')
    pat = re.compile(r'^v(2\.6\.\d+|[3-9]\.\d+)$') if repo == 'linux' else re.compile(r'^v1\.\d+(\.\d+)?$')
    rel = []
    for tag in git(d, 'tag').split():
        if pat.match(tag):
            p = parse_all(tag)
            if p and p[0][0] == repo:
                rel.append((key(p[0][1]), p[0][1], tag))
    rel.sort()
    return d, rel


def self_test():
    """Unit tests of the range start, then (when the source cache exists) a run on a temporary catalog shaped like the
    casefold case: a past form written from e2fsprogs 1.45.0 and its successor from 1.45.1."""
    import tempfile
    byid = {
        'T-OLD': {'id': 'T-OLD', 'since': 'e2fsprogs v1.45.0', 'written_by': {'from': 'e2fsprogs 1.45.0', 'to': 'e2fsprogs 1.45.0'},
                  'superseded_by': 'T-NEW'},
        'T-NEW': {'id': 'T-NEW', 'since': 'e2fsprogs v1.45.1', 'written_by': {'from': 'e2fsprogs 1.45.1', 'to': None}},
        'T-SINCE': {'id': 'T-SINCE', 'since': 'v4.13-rc1 (dec214d00e0d ...)', 'written_by': None, 'superseded_by': 'T-NEW'},
        'T-CLAMP': {'id': 'T-CLAMP', 'since': '<= v2.6.28', 'written_by': None, 'superseded_by': 'T-NEW'},
        'T-NOWB': {'id': 'T-NOWB', 'since': 'e2fsprogs v1.43.0', 'written_by': {'from': None, 'to': None}, 'superseded_by': 'T-NEW'},
    }
    fmt_ = lambda s: s and fmt('e2fsprogs', s)
    assert fmt_(older_form_start(byid, ['T-NEW', 'T-OLD'], 'e2fsprogs')) == 'v1.45.0'
    assert older_form_start(byid, ['T-NEW'], 'e2fsprogs') is None                      # a current form does not narrow the range
    assert fmt_(older_form_start(byid, ['T-NOWB'], 'e2fsprogs')) == 'v1.43.0'          # since when written_by.from is empty
    assert older_form_start(byid, ['T-CLAMP'], 'e2fsprogs') is None                    # clamped since: the cut-off
    assert older_form_start(byid, ['T-SINCE'], 'e2fsprogs') is None                    # other repo: ignored
    assert fmt('linux', older_form_start(byid, ['T-SINCE', 'T-OLD'], 'linux')) == 'v4.13-rc1'   # the rc sorts before the release; the range start is the first release at or after it
    assert older_form_start(byid, ['NOPE'], 'e2fsprogs') is None
    print('unit tests: ok')
    if not (cache_dir('linux') and cache_dir('e2fsprogs')):
        print('source cache not found: end-to-end test skipped')
        return 0
    with tempfile.TemporaryDirectory() as d:
        def w(name, lines):
            with open(os.path.join(d, name), 'w', encoding='utf-8', newline='\n') as f:
                f.write(''.join(json.dumps(x) + '\n' for x in lines))
        old = dict(byid['T-OLD'], name='old form', superseded_by='T-NEW', supersedes=None)
        new = dict(byid['T-NEW'], name='new form', supersedes='T-OLD', superseded_by=None)
        # a past form last written by v1.47.3 and replaced in the pinned release v1.47.4; a past form without successor (old-only)
        porph = {'id': 'T-PORPH', 'name': 'pinned past form', 'since': 'e2fsprogs v1.47.0', 'superseded_by': 'T-PNEW', 'supersedes': None,
                 'written_by': {'from': 'e2fsprogs 1.47.0', 'to': 'e2fsprogs 1.47.3'}}
        pnew = {'id': 'T-PNEW', 'name': 'pinned current form', 'since': 'e2fsprogs v1.47.4', 'supersedes': 'T-PORPH', 'superseded_by': None,
                'written_by': {'from': 'e2fsprogs 1.47.4', 'to': None}}
        gone = {'id': 'T-GONE', 'name': 'form no longer written', 'since': 'e2fsprogs v1.44.0', 'supersedes': None, 'superseded_by': None,
                'written_by': {'from': 'e2fsprogs 1.44.0', 'to': 'e2fsprogs 1.44.2'}}
        cur = {'id': 'T-CUR', 'name': 'current only', 'since': 'e2fsprogs v1.44.0', 'supersedes': None, 'superseded_by': None,
               'written_by': {'from': 'e2fsprogs 1.44.0', 'to': None}}
        w('cases.jsonl', [old, new, porph, pnew, gone, cur])
        w('ledger-candidates.jsonl', [
            {'kind': 'format-change', 'versions': 'v1.45.0', 'cases': ['T-NEW', 'T-OLD'], 'what': 'first appears'},
            {'kind': 'format-change', 'versions': 'v1.45.1', 'cases': ['T-NEW', 'T-OLD'], 'what': 'changes'},
            {'kind': 'default-change', 'versions': 'e2fsprogs 1.47.4', 'cases': ['T-PNEW', 'T-PORPH'], 'what': 'default at the pinned release'},
            {'kind': 'default-change', 'versions': 'e2fsprogs 1.47.4', 'cases': ['T-CUR'], 'what': 'behaviour of the pinned release only'},
            {'kind': 'old-only', 'versions': 'e2fsprogs 1.44.0 to 1.44.2', 'cases': ['T-GONE'], 'what': 'no longer written'},
            {'kind': 'old-only', 'versions': 'not in mainline', 'cases': ['T-CUR'], 'what': 'names no case with a last writer'}])
        with open(os.path.join(d, 'checkpoints.json'), 'w', encoding='utf-8') as f:
            json.dump({'cutoff': 'v2.6.28'}, f)
        sys.argv = ['change_points.py', '--catalog', d, '--pin', 'v7.3', '--pin', 'v1.47.4']
        import contextlib, io
        with contextlib.redirect_stdout(io.StringIO()):
            main()
        pts = [json.loads(l) for l in open(os.path.join(d, 'work', 'version', 'change-points.jsonl'), encoding='utf-8')]
        got = {(p['version'], p['kind']): (p['older_form']['first'], p['older_form']['last']) for p in pts}
        assert ('v1.45.0', 'ledger') not in got, got                     # casefold-like: nothing older than its first release
        assert got.get(('v1.45.1', 'ledger')) == ('v1.45.0', 'v1.45.0'), got   # range starts at the past form's from, not the cut-off
        assert got.get(('v1.45.1', 'past-form')) == ('v1.45.0', 'v1.45.0'), got
        # pinned release: counted through a past-form case with a last writer (ledger row and route a), not through a row that
        # names only a current-form case; old-only: counted through a case with a last writer and no successor, at the release after it
        assert got.get(('v1.47.4', 'ledger')) == ('v1.47.0', 'v1.47.3'), got
        assert got.get(('v1.47.4', 'past-form')) == ('v1.47.0', 'v1.47.3'), got
        assert [p['cases'] for p in pts if p['version'] == 'v1.47.4' and p['kind'] == 'ledger'] == [['T-PNEW', 'T-PORPH']], pts
        assert got.get(('v1.44.3', 'ledger')) == ('v1.44.0', 'v1.44.2'), got
        assert sum(1 for p in pts if p['version'] in ('v1.44.3', 'v1.47.4')) == 3, got
        unparsed = open(os.path.join(d, 'work', 'version', 'change-points.unparsed.jsonl'), encoding='utf-8').read()
        assert unparsed == '', unparsed
    print('end-to-end test: ok')
    return 0


def main():
    if '--self-test' in sys.argv:
        sys.exit(self_test())
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--catalog', required=True)
    ap.add_argument('--allow-unparsed', action='store_true')
    ap.add_argument('--pin', action='append', default=[], help='extra pinned version to skip (v7.3)')
    a = ap.parse_args()
    cat = a.catalog
    cases = [json.loads(l) for l in open(os.path.join(cat, 'cases.jsonl'), encoding='utf-8') if l.strip()]
    ledger = [json.loads(l) for l in open(os.path.join(cat, 'ledger-candidates.jsonl'), encoding='utf-8') if l.strip()]
    cpj = json.load(open(os.path.join(cat, 'checkpoints.json'), encoding='utf-8'))
    cutoff = cpj['cutoff']

    pins = set(a.pin)
    sj = os.path.join(cat, 'sources.json')
    if os.path.exists(sj):
        for m in re.finditer(r'"(?:tag|at|version)"\s*:\s*"([^"]+)"', open(sj, encoding='utf-8').read()):
            pins.add(m.group(1))
    pinset = {(r, t) for p in pins for r, t in parse_all(p)}

    dl, rel_l = releases('linux')
    de, rel_e = releases('e2fsprogs')
    rels = {'linux': rel_l, 'e2fsprogs': rel_e}
    dirs = {'linux': dl, 'e2fsprogs': de}

    cut = parse_all(cutoff)
    if not cut or cut[0][0] != 'linux':
        sys.exit('cutoff must be a kernel version')
    cut_tag = [t for k, tt, t in rel_l if tt == cut[0][1]][0]
    # e2fsprogs cut-off release: the newest release published at or before the kernel cut-off release date
    cut_ts = int(git(dl, 'log', '-1', '--format=%ct', cut_tag).strip())
    cut_e = None
    for k, tt, tag in rel_e:
        if int(git(de, 'log', '-1', '--format=%ct', tag).strip()) <= cut_ts:
            cut_e = (k, tt, tag)
    cutoff_key = {'linux': key(cut[0][1]), 'e2fsprogs': cut_e[0]}

    stats = {'pin-skipped': 0, 'bad-range': 0, 'no-version-text': 0, 'ledger-kind-not-a-change': 0,
             'past-form-before-cutoff': 0, 'plain-since-ignored': 0, 'first-appears-at-change': 0,
             'old-only-counted': 0, 'old-only-no-past-writer': 0}
    unparsed = []
    byid = {c['id']: c for c in cases}
    keys = {r: [k for k, _, _ in rels[r]] for r in rels}

    def bad(src, ident, text, why):
        unparsed.append({'source': src, 'id': ident, 'text': text, 'why': why})

    def rel_before(repo, k):
        """Index of the last release strictly before key k, or None."""
        j = bisect.bisect_left(keys[repo], k) - 1
        return j if j >= 0 else None

    def rel_at_or_before(repo, k):
        j = bisect.bisect_right(keys[repo], k) - 1
        return j if j >= 0 else None

    cutidx = {'linux': keys['linux'].index(cutoff_key['linux']), 'e2fsprogs': keys['e2fsprogs'].index(cutoff_key['e2fsprogs'])}
    points = {}

    def add(repo, t, kind, cid, what, lo_t=None, hi_t=None, pinned_ok=False):
        """Change point at version t. Range of the older form: [lo_t or cut-off, hi_t or the release before t].
        A change at a pinned release is skipped unless pinned_ok."""
        if (repo, t) in pinset and not pinned_ok:
            stats['pin-skipped'] += 1
            return
        if key(t) <= cutoff_key[repo]:
            stats['past-form-before-cutoff'] += 1
            return
        if lo_t is not None and key(lo_t) >= key(t):
            stats['first-appears-at-change'] += 1   # the named past form starts at t: t is its own start, nothing older to test
            return
        lo = cutidx[repo]
        if lo_t is not None:
            j = bisect.bisect_left(keys[repo], key(lo_t))   # first release at or after the start
            lo = max(lo, j)
        hi = rel_before(repo, key(t)) if hi_t is None else rel_at_or_before(repo, key(hi_t))
        if hi is None or hi < lo:
            stats['bad-range'] += 1
            bad('range', cid, fmt(repo, t), 'older-form range is empty or ends before the cut-off')
            return
        v = fmt(repo, t)
        p = points.setdefault((repo, v, kind, lo, hi), {'version': v, 'repo': repo, 'cases': [], 'what': [], 'kind': kind,
                                                        '_key': key(t), 'lo': lo, 'hi': hi})
        for c in cid:
            if c not in p['cases']:
                p['cases'].append(c)
        if what and what not in p['what']:
            p['what'].append(what)

    # (a) past forms: the past-form case carries `superseded_by: <current case>` and the writing range in written_by
    for old in cases:
        cur_ids = [old['superseded_by']] if isinstance(old.get('superseded_by'), str) else (old.get('superseded_by') or [])
        old_id = old['id']
        for cur_id in cur_ids:
            c = byid.get(cur_id)
            if not c:
                bad('cases.superseded_by', old_id, cur_id, 'superseding case not in catalog')
                continue
            wb = old.get('written_by') or {}
            fr = parse_all(str(wb['from'])) if wb.get('from') else []
            to = parse_all(str(wb['to'])) if wb.get('to') else []
            sn = parse_all(str(c.get('since') or ''))
            if wb.get('to') and not to:
                bad('cases.written_by.to', old_id, wb['to'], 'no parseable version')
                continue
            if to:
                repo, tt = to[0]
                nxt = bisect.bisect_right(keys[repo], key(tt))
                if nxt >= len(rels[repo]):
                    continue
                # change point = the release after the last one that wrote the past form
                cp_t = rels[repo][nxt][1]
                if key(tt) < cutoff_key[repo]:
                    stats['past-form-before-cutoff'] += 1
                    continue
                add(repo, cp_t, 'past-form', [c['id'], old_id], f"{c['name']} (past form {old_id})",
                    fr[0][1] if fr and fr[0][0] == repo else case_start(old, repo), tt, pinned_ok=True)
            elif sn:
                repo, t = sn[0]
                add(repo, t, 'past-form', [c['id'], old_id], f"{c['name']} (past form {old_id})",
                    fr[0][1] if fr and fr[0][0] == repo else case_start(old, repo), None)
            else:
                bad('cases.superseded_by', c['id'], c.get('since'), 'cannot place the change: past form has no written_by.to and the since is not a version')
    # a plain since is not a change point
    for c in cases:
        s = c.get('since')
        if s and not c.get('supersedes') and not c.get('superseded_by') and not str(s).startswith('<='):
            stats['plain-since-ignored'] += 1

    # (b) ledger rows that describe a changed form, meaning or default
    for i, r in enumerate(ledger):
        if r.get('kind') == OLD_ONLY:
            n_old = 0
            for cid in r.get('cases', []):
                c = byid.get(cid)
                wb = (c or {}).get('written_by') or {}
                if not c or c.get('superseded_by') or not wb.get('to') or c.get('status') == 'retired':
                    continue
                for repo, tt in parse_all(str(wb['to']))[:1]:
                    nxt = bisect.bisect_right(keys[repo], key(tt))
                    if nxt >= len(rels[repo]) or key(tt) < cutoff_key[repo]:
                        continue
                    add(repo, rels[repo][nxt][1], 'ledger', [cid] + [x for x in r.get('cases', []) if x != cid], r.get('what'),
                        case_start(c, repo), tt, pinned_ok=True)
                    n_old += 1
            stats['old-only-counted' if n_old else 'old-only-no-past-writer'] += 1
            continue
        if r.get('kind') not in CHANGE_KINDS:
            stats['ledger-kind-not-a-change'] += 1
            continue
        txt = r.get('versions')
        if not txt:
            stats['no-version-text'] += 1
            continue
        ps = parse_all(str(txt))
        if not ps:
            if not re.search(r'(?<![\w.])v?\d+\.\d+', str(txt)):
                bad('ledger-candidates', i, txt, 'no parseable version')
            continue
        for repo, t in ps:
            add(repo, t, 'ledger', r.get('cases', []), r.get('what'), older_form_start(byid, r.get('cases', []), repo),
                pinned_ok=past_form_ended(byid, r.get('cases', []), repo))

    out = sorted(points.values(), key=lambda p: (p['repo'], p['_key'], p['kind'], p['lo'], p['hi']))
    for p in out:
        p['what'] = '; '.join(p['what'])
        p['older_form'] = {'first': rels[p['repo']][p['lo']][2], 'last': rels[p['repo']][p['hi']][2]}
    wdir = os.path.join(cat, 'work', 'version')
    os.makedirs(wdir, exist_ok=True)
    with open(os.path.join(wdir, 'change-points.jsonl'), 'w', encoding='utf-8', newline='\n') as f:
        for p in out:
            f.write(json.dumps({k: p[k] for k in ('version', 'repo', 'cases', 'what', 'kind', 'older_form')}, ensure_ascii=False) + '\n')
    with open(os.path.join(wdir, 'change-points.unparsed.jsonl'), 'w', encoding='utf-8', newline='\n') as f:
        for u in unparsed:
            f.write(json.dumps(u, ensure_ascii=False) + '\n')

    # step 3: smallest set of releases with one inside every older-form range
    chosen = {}   # repo -> {release index: [change point indexes]}
    for repo in ('linux', 'e2fsprogs'):
        idxs = sorted([i for i, p in enumerate(out) if p['repo'] == repo], key=lambda i: (out[i]['hi'], out[i]['lo']))
        ch = []
        for n, i in enumerate(idxs):
            p = out[i]
            if any(p['lo'] <= c <= p['hi'] for c in ch):
                continue
            # window in which one release still serves this range and every later range that contains the range's end
            grp = [out[j] for j in idxs[n:] if out[j]['lo'] <= p['hi']]
            wlo = max(g['lo'] for g in grp)
            pick = p['hi']
            if repo == 'linux':
                lts = [x for x in range(p['hi'], wlo - 1, -1) if rels[repo][x][2] in KERNEL_LTS]
                if lts:
                    pick = lts[0]
            ch.append(pick)
        ch.append(cutidx[repo])   # the cut-off release
        chosen[repo] = sorted(set(ch))
    cpl = []
    for repo in ('linux', 'e2fsprogs'):
        for c in chosen[repo]:
            cov = [i for i, p in enumerate(out) if p['repo'] == repo and p['lo'] <= c <= p['hi']]
            cpl.append({'release': rels[repo][c][2], 'repo': repo, 'covers': cov,
                        'cutoff': c == cutidx[repo]})
    cpj['checkpoints'] = cpl
    with open(os.path.join(cat, 'checkpoints.json'), 'w', encoding='utf-8', newline='\n') as f:
        json.dump(cpj, f, indent=2, ensure_ascii=False)
        f.write('\n')

    from collections import Counter
    cnt = Counter((p['repo'], p['kind']) for p in out)
    L = ['# Change points and checkpoints (change_points.py)', '',
         f"Run: `python tools/corpus/common/change_points.py --catalog {cat}`. Source cache: {dl} and {de}.",
         f"Cut-off: {cutoff} (kernel); e2fsprogs cut-off release {cut_e[2]} = newest release dated at or before {cut_tag}.", '',
         'Rule (SKILL.md steps 2-3, SI-023): change points are past-form cases (`superseded_by` set), ledger rows of kind '
         + '/'.join(sorted(CHANGE_KINDS)) + ', each with the range of releases that wrote the older form. A plain `since` is not one. '
         'Not detected by script: a `since` that adds a value to an existing field or flag set (NOT DETECTED: records carry no link from a value to its parent field or flag set, and no ledger kind marks it, so it needs a field or a worker).',
         f'Kernel long-term releases preferred (constant KERNEL_LTS in the script, a selection preference, not a catalog claim); e2fsprogs has none.', '',
         f'Change points: {len(out)}', '']
    for (r, k), n in sorted(cnt.items()):
        L.append(f'- {r} / {k}: {n}')
    L += ['', f"Not counted: {stats['plain-since-ignored']} cases with a plain since; {stats['ledger-kind-not-a-change']} ledger rows of other kinds "
          f"(tool-only, new-only, refused-by-newer); {stats['old-only-no-past-writer']} old-only rows that name no case with a last writer "
          f"({stats['old-only-counted']} old-only rows counted); {stats['pin-skipped']} pinned-version mentions; "
          f"{stats['past-form-before-cutoff']} change points whose older form ended before the cut-off; {stats['first-appears-at-change']} change points at the release where their past-form case starts (no older form); {stats['no-version-text']} change-kind ledger rows with no version text.", '']
    L.append(f"Checkpoints: {len(cpl)} for {len(out)} change points (linux {len(chosen['linux'])}, e2fsprogs {len(chosen['e2fsprogs'])}, each including its cut-off release)")
    L.append('')
    for c in cpl:
        L.append(f"- {c['release']} ({c['repo']}){' [cut-off]' if c['cutoff'] else ''}: covers {len(c['covers'])} change points: "
                 + ', '.join(out[i]['version'] for i in c['covers']))
    L += ['', 'Change points (older-form range):', '']
    for i, p in enumerate(out):
        L.append(f"- [{i}] {p['repo']} {p['version']} {p['kind']}: {p['older_form']['first']}..{p['older_form']['last']}: {', '.join(p['cases'])}")
    L += ['', f'Unparsed rows: {len(unparsed)} (change-points.unparsed.jsonl)', '']
    for u in unparsed:
        L.append(f"- {u['source']} {u['id']}: {json.dumps(u['text'], ensure_ascii=False)} ({u['why']})")
    open(os.path.join(wdir, 'change-points.log.md'), 'w', encoding='utf-8', newline='\n').write('\n'.join(L) + '\n')
    print('\n'.join(L))
    if unparsed and not a.allow_unparsed:
        sys.exit(1)


if __name__ == '__main__':
    main()
