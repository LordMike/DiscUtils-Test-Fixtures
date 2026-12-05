#!/usr/bin/env python3
"""Merge triage skips into sources-skipped.tsv, form reading groups, reconcile (corpus-discover step 6a).

Run after coverage.py. Reads work/coverage/{presort.tsv,cited.tsv,triage-*.tsv}.
Writes catalog/ext4/sources-skipped.tsv (append, no duplicate paths) and work/coverage/groups.tsv.
Exit status 1 when cited + skipped + grouped does not equal the files under sources.json paths.
"""
import csv, glob, json, os, sys, collections
sys.path.insert(0, os.path.dirname(__file__))
import coverage as C

CAT, WORK, MAX = C.CAT, C.WORK, C.MAX_LINES
TESTS_REASON = 'read by corpus-invariants'


def tsv(p):
    with open(p, encoding='utf-8', newline='') as fh:
        return list(csv.DictReader(fh, delimiter='\t', quoting=csv.QUOTE_NONE))


def all_files():
    cfg = json.load(open(os.path.join(CAT, 'sources.json'), encoding='utf-8'))
    files = {}
    for s in cfg['sources']:
        repo = C.REPO_OF_KIND[s['kind']]
        root = os.path.join(C.CACHE, repo, s['tag'])
        for p in s['paths']:
            full = os.path.join(root, *p.rstrip('/').split('/'))
            if p.endswith('/'):
                for dp, _, fns in os.walk(full):
                    for fn in fns:
                        files[(repo, os.path.relpath(os.path.join(dp, fn), root).replace(os.sep, '/'))] = os.path.join(dp, fn)
            else:
                files[(repo, p)] = full
    return {k: C.count_lines(v) for k, v in files.items()}


def in_tests(repo, path):
    return repo == 'e2fsprogs' and (path == 'tests' or path.startswith('tests/'))


def main():
    files = all_files()
    presort = {(r['repo'], r['path']): r for r in tsv(os.path.join(WORK, 'presort.tsv'))}
    cited_rows = tsv(os.path.join(WORK, 'cited.tsv'))
    cited = set()
    for r in cited_rows:
        k = (r['repo'], r['path'])
        if k in files:
            cited.add(k)
        else:  # a cited test unit
            cited.update(f for f in files if f[0] == r['repo'] and f[1].startswith(r['path'] + '/'))
    decisions = {}
    for f in sorted(glob.glob(os.path.join(WORK, 'triage-*.tsv'))):
        if f.endswith('triage-dirs.tsv'):
            continue
        for r in tsv(f):
            decisions[(r['repo'], r['path'])] = (r['decision'], r['reason'])

    # Skip list
    sk_path = os.path.join(CAT, 'sources-skipped.tsv')
    have = {}
    if os.path.isfile(sk_path):
        for r in tsv(sk_path):
            have[(r['repo'], r['path'])] = r['reason']
    new_rows, skipped, to_read, undecided = [('e2fsprogs', 'tests/', TESTS_REASON)], set(), set(), []
    for k, row in presort.items():
        repo, path = k
        if in_tests(repo, path):
            continue
        d = decisions.get(k)
        if row['bucket'] == 'read':
            to_read.add(k)
        elif d is None:
            undecided.append(k); to_read.add(k)
        elif d[0] == 'skip':
            new_rows.append((repo, path, d[1])); skipped.add(k)
        else:
            to_read.add(k)
    # decisions for files that presort did not list (should be none)
    extra = [k for k in decisions if k not in presort and not in_tests(*k)]
    added = 0
    with open(sk_path, 'a' if have else 'w', encoding='utf-8', newline='') as fh:
        if not have:
            fh.write('repo\tpath\treason\n')
        for repo, path, reason in new_rows:
            if (repo, path) in have:
                continue
            have[(repo, path)] = reason
            fh.write(f'{repo}\t{path}\t{reason.replace(chr(9), " ")}\n'); added += 1
    print(f'sources-skipped.tsv: {added} rows appended, {len(have)} total; undecided triage files -> reading: {undecided}; decisions not in presort: {extra}')

    # Reading groups
    leftover = sorted(k for k in to_read if k not in cited and k in files)
    by_dir = collections.OrderedDict()
    for k in leftover:
        by_dir.setdefault((k[0], os.path.dirname(k[1])), []).append(k)
    groups, cur, cl = [], [], 0
    def close():
        nonlocal cur, cl
        if cur: groups.append(cur)
        cur, cl = [], 0
    for dk, ks in by_dir.items():
        tot = sum(files[k] for k in ks)
        if tot <= MAX:
            if cl + tot > MAX or (cur and cur[0][0] != dk[0]): close()
            cur += ks; cl += tot
        else:
            close()
            for k in ks:
                if files[k] > MAX or cl + files[k] > MAX: close()
                cur.append(k); cl += files[k]
                if files[k] > MAX: close()
            close()
    close()
    with open(os.path.join(WORK, 'groups.tsv'), 'w', encoding='utf-8', newline='') as fh:
        fh.write('group\trepo\tpath\tlines\n')
        for i, g in enumerate(groups, 1):
            for k in g:
                fh.write(f'R{i:02d}\t{k[0]}\t{k[1]}\t{files[k]}\n')
    for i, g in enumerate(groups, 1):
        dirs = sorted({os.path.dirname(k[1]) or '.' for k in g})
        print(f'R{i:02d}  files={len(g)} lines={sum(files[k] for k in g)}  {g[0][0]}: {", ".join(dirs[:3])}{"..." if len(dirs) > 3 else ""}')

    # Reconcile
    grouped = {k for g in groups for k in g}
    tests = {k for k in files if in_tests(*k) and k not in cited}
    skip_all = skipped | tests
    union = cited | skip_all | grouped
    overlap = (skip_all & grouped) | (cited & grouped)
    missing = set(files) - union
    print(f'reconcile: files={len(files)} cited={len(cited)} skipped(triage)={len(skipped)} tests set aside (uncited)={len(tests)} grouped={len(grouped)}'
          f' missing={len(missing)} overlap={len(overlap)} sum={len(cited | skip_all) + len(grouped)}')
    if missing or overlap or len(union) != len(files):
        print('MISMATCH', sorted(missing)[:10], sorted(overlap)[:10]); sys.exit(1)


if __name__ == '__main__':
    main()
