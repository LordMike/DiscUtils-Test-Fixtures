#!/usr/bin/env python3
"""List ext4 source files that no catalog case cites, and batch them into reading units.

Inputs:  catalog/ext4/sources.json (paths per pinned source), the source cache
         ($CORPUS_SRC or ~/.cache/corpus-src/<name>/<tag>), catalog/ext4/cases.jsonl
         (source[].ref), catalog/ext4/anchors/*.tsv (source column),
         catalog/ext4/anchor-map.tsv (free text, scanned for path tokens).
Outputs: catalog/ext4/work/coverage/uncited.tsv  repo, path, lines, group
         catalog/ext4/work/coverage/cited.tsv    repo, path, lines, cases
         catalog/ext4/work/coverage/coverage.log.md

         catalog/ext4/work/coverage/citation-fixes.jsonl  {"id", "old_ref", "new_ref"}: applied to case
         source refs before deciding what is cited (cases.jsonl itself is never edited)
         catalog/ext4/work/coverage/presort.tsv, triage-dirs.tsv  (pre-sort of uncited files, step 6a item 3)

Exit status is non-zero when a file under sources.json paths is not accounted for (reconciliation).

Granularity: a file is cited when some reference names it exactly. An
e2fsprogs tests/<dir>/ is one unit; it counts as cited only when every file in
it is cited, otherwise the whole directory is listed as uncited.
"""
import collections
import csv
import glob
import json
import os
import re

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', '..'))
CAT = os.path.join(ROOT, 'catalog', 'ext4')
WORK = os.path.join(CAT, 'work', 'coverage')
CACHE = os.environ.get('CORPUS_SRC') or os.path.join(os.path.expanduser('~'), '.cache', 'corpus-src')
MAX_LINES = 10000

REPO_OF_KIND = {'kernel': 'linux', 'doc': 'linux', 'e2fsprogs': 'e2fsprogs', 'tools': 'e2fsprogs'}
PATH_TOKEN = re.compile(
    r'(?<![A-Za-z0-9_./-])(?:(e2fsprogs|linux):)?((?:fs|include|Documentation|lib|misc|debugfs|e2fsck|resize|tests|doc|scrub|e2p)/[A-Za-z0-9_./+-]+)')


def count_lines(p):
    n, last = 0, b''
    with open(p, 'rb') as f:
        while True:
            b = f.read(1 << 20)
            if not b:
                break
            n += b.count(b'\n')
            last = b[-1:]
    if last and last != b'\n':
        n += 1
    return n


def main():
    cfg = json.load(open(os.path.join(CAT, 'sources.json'), encoding='utf-8'))
    roots, files, missing = {}, {}, []
    for s in cfg['sources']:
        repo = REPO_OF_KIND[s['kind']]
        roots[repo] = os.path.join(CACHE, repo, s['tag'])
        for p in s['paths']:
            full = os.path.join(roots[repo], *p.rstrip('/').split('/'))
            if p.endswith('/'):
                if not os.path.isdir(full):
                    missing.append(f'{repo}:{p}')
                    continue
                for dp, _, fns in os.walk(full):
                    for fn in fns:
                        rel = os.path.relpath(os.path.join(dp, fn), roots[repo]).replace('\\', '/')
                        files[(repo, rel)] = None
            else:
                if not os.path.isfile(full):
                    missing.append(f'{repo}:{p}')
                    continue
                files[(repo, p)] = None
    for (repo, rel) in list(files):
        files[(repo, rel)] = count_lines(os.path.join(roots[repo], *rel.split('/')))

    # Citations.
    cites = collections.Counter()
    unmatched = collections.Counter()
    out_of_scope = collections.Counter()

    dir_refs = collections.Counter()  # e2fsprogs tests/<dir> named as a whole

    dir_cites = collections.Counter()   # case refs naming a directory
    free_dirs = collections.Counter()   # free-text mentions of a directory (not citations)

    def add(hint, path, where, free=False):
        path = path.replace('\\', '/')
        path = re.sub(r'^(\./)+', '', path).lstrip('/').rstrip('.')
        order = [hint] if hint else []
        order += [r for r in ('linux', 'e2fsprogs') if r not in order]
        for repo in order:
            if (repo, path) in files:
                cites[(repo, path)] += 1
                return
            parts = path.split('/')
            if repo == 'e2fsprogs' and len(parts) == 2 and parts[0] == 'tests':
                dir_refs[(repo, path)] += 1
                return
        for repo in order:
            if os.path.isfile(os.path.join(roots.get(repo, ''), *path.split('/'))):
                out_of_scope[path] += 1
                return
        for repo in order:
            if os.path.isdir(os.path.join(roots.get(repo, ''), *path.rstrip('/').split('/'))):
                (free_dirs if free else dir_cites)[path if free else where] += 1
                return
        unmatched[path if ' ' not in path else where] += 1

    fixes = {}
    fx = os.path.join(WORK, 'citation-fixes.jsonl')
    if os.path.isfile(fx):
        for line in open(fx, encoding='utf-8'):
            if line.strip():
                d = json.loads(line)
                fixes[(d['id'], d['old_ref'])] = d['new_ref']
    fixes_used = set()
    for line in open(os.path.join(CAT, 'cases.jsonl'), encoding='utf-8'):
        c = json.loads(line)
        for s in c.get('source', []):
            ref = s.get('ref', '')
            if (c['id'], ref) in fixes:
                fixes_used.add((c['id'], ref))
                ref = fixes[(c['id'], ref)]
            hint = REPO_OF_KIND.get(s.get('kind'))
            head = ref.split(':')[0].strip()
            add(hint, head, f'{c["id"]}: {ref}')
    for f in sorted(glob.glob(os.path.join(CAT, 'anchors', '*.tsv'))):
        with open(f, encoding='utf-8', newline='') as fh:
            for row in csv.DictReader(fh, delimiter='\t'):
                for m in PATH_TOKEN.finditer(row.get('source') or ''):
                    add(m.group(1) and REPO_OF_KIND[m.group(1)], m.group(2), os.path.basename(f), True)
    with open(os.path.join(CAT, 'anchor-map.tsv'), encoding='utf-8') as fh:
        for m in PATH_TOKEN.finditer(fh.read()):
            add(m.group(1) and REPO_OF_KIND[m.group(1)], m.group(2), 'anchor-map.tsv', True)

    # Test directories are one unit each; a unit is cited only when every file in it is.
    def unit_key(repo, path):
        parts = path.split('/')
        if repo == 'e2fsprogs' and len(parts) > 2 and parts[0] == 'tests':
            return ('tests', '/'.join(parts[:2]))
        return None

    dir_files = collections.defaultdict(list)
    for (repo, rel) in files:
        k = unit_key(repo, rel)
        if k:
            dir_files[(repo,) + k].append((repo, rel))
    test_units = {}
    for key, members in dir_files.items():
        cited = all(cites[m] > 0 for m in members) or dir_refs[(key[0], key[2])] > 0
        test_units[key] = (cited, sum(files[m] for m in members), sum(cites[m] for m in members))

    uncited_rows, cited_rows = [], []  # rows: (repo, path, lines, cases) ; uncited: (repo, path, lines, unit_label, block)
    for (repo, rel), lines in sorted(files.items()):
        key = unit_key(repo, rel)
        if key:
            continue
        if cites[(repo, rel)] > 0:
            cited_rows.append((repo, rel, lines, cites[(repo, rel)]))
        else:
            uncited_rows.append((repo, rel, lines, os.path.dirname(rel)))
    for key, (cited, lines, n) in sorted(test_units.items()):
        repo, _, d = key
        if cited:
            cited_rows.append((repo, d, lines, n))
        else:
            uncited_rows.append((repo, d, lines, 'TESTDIR'))

    # Pack uncited rows into reading units, keeping a directory together where possible.
    blocks = collections.OrderedDict()
    for row in uncited_rows:
        blocks.setdefault((row[0], row[3]), []).append(row)
    units = []  # (kind, label, lines, rows)
    for (repo, bkey), rows in blocks.items():
        total = sum(r[2] for r in rows)
        if bkey == 'TESTDIR':
            for r in rows:
                units.append(('test', f'{r[0]}/{r[1]}', r[2], [r]))
        elif total <= MAX_LINES or len(rows) == 1:
            units.append(('file' if len(rows) == 1 else 'dir', f'{repo}/{rows[0][1] if len(rows) == 1 else bkey + "/*"}', total, rows))
        else:
            for r in rows:
                units.append(('file', f'{repo}/{r[1]}', r[2], [r]))

    groups = []  # (kind, [units])
    cur, cur_lines, cur_kind = [], 0, None
    def close():
        if cur:
            groups.append((cur_kind, list(cur)))
    for u in units:
        kind, label, lines, rows = u
        if lines > MAX_LINES:
            close(); cur, cur_lines = [], 0
            groups.append((kind, [u]))
            cur_kind = None
            continue
        if cur and (kind != cur_kind or cur_lines + lines > MAX_LINES):
            close(); cur, cur_lines = [], 0
        if not cur:
            cur_kind = kind
        cur.append(u); cur_lines += lines
    close()

    os.makedirs(WORK, exist_ok=True)
    gi = 0
    out_rows = []
    for kind, us in groups:
        gi += 1
        labels = [u[1] for u in us]
        if len(labels) == 1:
            desc = labels[0]
        elif len(labels) <= 3:
            desc = ', '.join(labels)
        else:
            desc = f'{labels[0]} .. {labels[-1]} ({len(labels)} units)'
        if kind == 'test':
            desc = f'e2fsprogs/tests (names+expect files): {desc}'
        gname = f'G{gi:02d} {desc}'
        for u in us:
            for r in u[3]:
                out_rows.append((r[0], r[1], r[2], gname))
    with open(os.path.join(WORK, 'uncited.tsv'), 'w', encoding='utf-8', newline='') as fh:
        fh.write('repo\tpath\tlines\tgroup\n')
        for r in out_rows:
            fh.write('\t'.join(map(str, r)) + '\n')
    with open(os.path.join(WORK, 'cited.tsv'), 'w', encoding='utf-8', newline='') as fh:
        fh.write('repo\tpath\tlines\tcases\n')
        for r in cited_rows:
            fh.write('\t'.join(map(str, r)) + '\n')

    # Reconciliation: every file under paths is a cited file, an uncited file, or a member of a test unit.
    acc = collections.defaultdict(list)
    for (repo, rel) in files:
        key = unit_key(repo, rel)
        if key:
            acc[(repo, rel)].append('unit-cited' if test_units[(repo,) + key][0] else 'unit-uncited')
        elif cites[(repo, rel)] > 0:
            acc[(repo, rel)].append('cited')
        else:
            acc[(repo, rel)].append('uncited')
    row_files = collections.Counter()  # files reached through the rows actually written
    for r in cited_rows + [(r[0], r[1], r[2], None) for r in out_rows]:
        repo, path = r[0], r[1]
        if (repo, path) in files:
            row_files[(repo, path)] += 1
        else:
            for m in dir_files.get((repo, 'tests', path), []):
                row_files[m] += 1
    unaccounted = [f for f in files if row_files[f] != 1]
    cnt = collections.Counter(v[0] for v in acc.values())
    lines_by = collections.Counter()
    for f, v in acc.items():
        lines_by[v[0]] += files[f]
    recon = [
        f'- cited files: {cnt["cited"]} ({lines_by["cited"]} lines)',
        f'- uncited files: {cnt["uncited"]} ({lines_by["uncited"]} lines)',
        f'- files inside cited test units: {cnt["unit-cited"]} in {sum(1 for v in test_units.values() if v[0])} units ({lines_by["unit-cited"]} lines)',
        f'- files inside uncited test units: {cnt["unit-uncited"]} in {sum(1 for v in test_units.values() if not v[0])} units ({lines_by["unit-uncited"]} lines)',
        f'- sum: {sum(cnt.values())} files, {sum(lines_by.values())} lines; files in scope: {len(files)}, {sum(files.values())} lines',
        f'- rows: {len(cited_rows)} cited + {len(out_rows)} uncited (unit rows stand for several files)',
        f'- files not reached by exactly one row: {len(unaccounted)}',
    ]

    # Pre-sort of uncited rows (step 6a item 3).
    ident = re.compile(r'[A-Za-z_][A-Za-z0-9_]*')
    cid = re.compile(r'^[A-Za-z_][A-Za-z0-9_]*$')
    anchor_syms, struct_syms, field_syms, field_skipped = set(), set(), set(), set()
    for f in sorted(glob.glob(os.path.join(CAT, 'anchors', '*.tsv'))):
        base = os.path.basename(f)
        with open(f, encoding='utf-8', newline='') as fh:
            for row in csv.DictReader(fh, delimiter='\t'):
                it = (row.get('item') or '').strip()
                if base == 'struct-fields.tsv':
                    st, fl = (row.get('struct') or '').strip(), (row.get('field') or '').strip()
                    if st and st != 'struct' and cid.match(st):
                        struct_syms.add(st)
                    if cid.match(fl):
                        # bare words (flags, name, count, ...) occur in every file; require a prefix-style name
                        (field_syms if '_' in fl and len(fl) >= 4 else field_skipped).add(fl)
                elif cid.match(it):
                    anchor_syms.add(it)
    syms = anchor_syms | struct_syms | field_syms
    tio_exact = {
        'sb_bread', 'sb_bread_unmovable', 'sb_getblk', 'sb_getblk_gfp', 'ext4_bread', 'ext4_bread_batch', 'ext4_getblk',
        'ext4_sb_bread', 'ext4_sb_bread_unmovable', 'ext4_read_bh', 'ext4_read_bh_lock', 'ext4_read_bh_nowait',
        '__bread', '__bread_gfp', '__getblk', '__breadahead', 'bdev_getblk', 'bh_submit_read', 'submit_bh', 'submit_bio',
        'submit_bio_wait', 'bio_add_page', 'blkdev_issue_zeroout', 'blkdev_issue_discard', 'sb_issue_discard',
        'sb_issue_zeroout', 'read_mapping_page', 'read_cache_folio', 'pread', 'pwrite', 'pread64', 'pwrite64',
        'lseek', 'lseek64', 'readahead', 'io_channel_write_byte', 'io_channel_cache_readahead', 'io_channel_flush',
    }
    tio_re = re.compile(r'^(io_channel_(read|write)_blk\w*|ext2fs_(read|write)_\w+|\w*_?bread\w*)$')

    def scan(repo, rel):
        with open(os.path.join(roots[repo], *rel.split('/')), 'rb') as fh:
            txt = fh.read().decode('latin-1')
        a = t = 0
        for w in ident.findall(txt):
            if w in syms:
                a += 1
            if w in tio_exact or tio_re.match(w):
                t += 1
        return a, t

    pre = []  # repo, path, lines, anchor_hits, tio_hits, bucket
    for (repo, path, lines, _g) in out_rows:
        members = [(repo, path)] if (repo, path) in files else dir_files[(repo, 'tests', path)]
        a = t = 0
        for m in members:
            x, y = scan(*m)
            a += x; t += y
        pre.append((repo, path, lines, a, t, 'read' if a or t else 'triage'))
    with open(os.path.join(WORK, 'presort.tsv'), 'w', encoding='utf-8', newline='') as fh:
        fh.write('repo\tpath\tlines\tanchor_hits\ttio_hits\tbucket\n')
        for r in pre:
            fh.write('\t'.join(map(str, r)) + '\n')
    tri = collections.OrderedDict()
    for r in pre:
        if r[5] != 'triage':
            continue
        d = os.path.dirname(r[1]) if (r[0], r[1]) in files else 'tests'
        e = tri.setdefault((r[0], d), [0, 0])
        e[0] += 1; e[1] += r[2]
    with open(os.path.join(WORK, 'triage-dirs.tsv'), 'w', encoding='utf-8', newline='') as fh:
        fh.write('repo\tdir\tfiles\tlines\n')
        for (repo, d), (n, l) in tri.items():
            fh.write(f'{repo}\t{d or "."}\t{n}\t{l}\n')
    nread = sum(1 for r in pre if r[5] == 'read')
    ntri = len(pre) - nread
    lread = sum(r[2] for r in pre if r[5] == 'read')
    ltri = sum(r[2] for r in pre if r[5] == 'triage')

    total_lines = sum(files.values())
    unc_lines = sum(r[2] for r in out_rows)
    glines = [sum(u[2] for u in us) for _, us in groups]
    log = [
        '# ext4 coverage log',
        '',
        f'Sources: linux {cfg["sources"][0]["tag"]}, e2fsprogs {cfg["sources"][2]["tag"]}, cache {CACHE}.',
        '',
        f'- Files in scope: {len(files)} ({total_lines} lines). Test directories counted as units: {len(test_units)}.',
        f'- Cited (rows in cited.tsv): {len(cited_rows)}.',
        f'- Uncited (rows in uncited.tsv): {len(out_rows)} files or test directories, {unc_lines} lines.',
        f'- Reading groups: {len(groups)} (lines per group: min {min(glines) if glines else 0}, max {max(glines) if glines else 0}).',
        f'- Distinct cited paths matched: {len(cites)}; citations counted: {sum(cites.values())}.',
        f'- Cited paths that exist in the cache but are outside sources.json paths: {len(out_of_scope)}.',
        f'- Unmatched references (not in scope, not in cache, or not a path): {len(unmatched)} distinct.',
        f'- Missing sources.json paths: {", ".join(missing) if missing else "none"}.',
        '',
        '## Reconciliation',
        '',
    ] + recon + [
        '',
        f'## Pre-sort',
        '',
        f'- Anchor symbols: {len(anchor_syms)} identifiers from the item column, {len(struct_syms)} struct names, {len(field_syms)} field names ({len(field_skipped)} bare field names skipped: {", ".join(sorted(field_skipped))}).',
        f'- Rows: {nread} read ({lread} lines), {ntri} triage ({ltri} lines), {len(tri)} directories with triage rows. Test-directory units are scanned over all their files and counted as one row.',
        f'- Block I/O names: {", ".join(sorted(tio_exact))}; patterns {tio_re.pattern}',
        '',
        '## Citation fixes',
        '',
        f'- citation-fixes.jsonl entries: {len(fixes)}, applied: {len(fixes_used)}.',
        f'- Case refs that name a directory: {len(dir_cites)}' + ''.join(f'; `{k}`' for k in sorted(dir_cites)),
        f'- Directory names in anchor free text (not citations, ignored): {len(free_dirs)}' + ''.join(f'; `{k}`' for k in sorted(free_dirs)),
        '',
        '## Unmatched references',
        '',
    ]
    log += [f'- `{k}` ({v})' for k, v in sorted(unmatched.items())] or ['- none']
    log += ['', '## Cited but outside sources.json paths', ''] + ([f'- `{k}`' for k in sorted(out_of_scope)] or ['- none'])
    with open(os.path.join(WORK, 'coverage.log.md'), 'w', encoding='utf-8') as fh:
        fh.write('\n'.join(log) + '\n')
    print('\n'.join(log[:40]))
    # Every uncited file must be set aside in sources-skipped.tsv (a row may name a directory with a trailing slash).
    skipped = set()
    sk = os.path.join(CAT, 'sources-skipped.tsv')
    if os.path.isfile(sk):
        with open(sk, encoding='utf-8', newline='') as fh:
            for line in fh.read().split(chr(10))[1:]:
                c = line.split(chr(9))
                if len(c) >= 3 and c[0] and c[1]:
                    skipped.add((c[0], c[1]))

    def is_skipped(repo, path):
        if (repo, path) in skipped:
            return True
        parts = path.split('/')
        return any((repo, '/'.join(parts[:i]) + '/') in skipped for i in range(1, len(parts)))

    not_set_aside = [(r[0], r[1]) for r in out_rows if not is_skipped(r[0], r[1])]
    print(f'uncited rows: {len(out_rows)}; set aside in sources-skipped.tsv: {len(out_rows) - len(not_set_aside)}; neither cited nor set aside: {len(not_set_aside)}')
    if not_set_aside:
        print('NOT SET ASIDE:', not_set_aside[:20])
    if unaccounted:
        print('UNACCOUNTED:', unaccounted[:20])
    if unaccounted or not_set_aside:
        raise SystemExit(1)


if __name__ == '__main__':
    main()
