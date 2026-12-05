#!/usr/bin/env python3
"""Invariant source list `tests`: one row per e2fsprogs test directory (corpus-invariants step 1).

    python3 tests.py --e2fsprogs <e2fsprogs checkout> [--problem-codes catalog/ext4/invariants/problem-codes.tsv]
                     [--out catalog/ext4/invariants/tests.tsv] [--no-match]

Rows: every directory directly under tests/ that holds a `name` or `script` file. Directories with neither are reported on stderr.
Matching: each expect file's text is matched against the `description` templates of problem-codes.tsv. A template is expanded the
way e2fsck/message.c does (the `abbrevs[]` table is read from the pinned source, `@x` expanded recursively), every `%` conversion
becomes a within-line wildcard, whitespace runs match any whitespace. Matched spans are removed; of what is left, lines that are
pass headers, prompt answers ("Fix? yes"), summary lines and blanks are dropped, and the first line of each distinct remainder
(digits normalised) goes to `unmatched`. Pass-header codes (`*_PASS_HEADER`) are not reported in `problem_codes`.
Self-check (independent): `git ls-tree` of the tag lists the files under tests/; the count of directories having a name/script
there must equal the row count.
Exit codes: 2 expected file or directory missing, 1 self-check mismatch, 0 ok.
"""
import argparse
import csv
import os
import re
import subprocess
import sys


def die(code, msg):
    print(msg, file=sys.stderr)
    sys.exit(code)


def read(path):
    with open(path, encoding='utf-8', errors='replace', newline='') as f:
        return f.read().replace('\r\n', '\n')


def read_expect(path):
    """Expected-output file as text; a compressed or binary file (gzip magic, or a NUL byte in the first 8 KiB) is `<binary>`,
    so that no NUL or CR from decompressed data reaches the TSV."""
    with open(path, 'rb') as f:
        head = f.read(8192)
    if head[:2] == b'\x1f\x8b' or b'\x00' in head or path.endswith('.gz'):
        return '<binary>'
    return read(path)


def load_abbrevs(root):
    p = os.path.join(root, 'e2fsck', 'message.c')
    if not os.path.isfile(p):
        die(2, f'missing {p}')
    txt = read(p)
    m = re.search(r'static const char \*abbrevs\[\]\s*=\s*\{(.*?)\n\s*\};', txt, re.S)
    if not m:
        die(2, 'abbrevs[] not found in message.c')
    ab = {}
    for s in re.findall(r'N_\("((?:[^"\\]|\\.)*)"\)', m.group(1)):
        ab[s[0]] = s[1:]
    if len(ab) < 20:
        die(2, 'abbrevs[] parse looks wrong')
    return ab


def expand(tpl, ab, depth=0):
    def rep(m):
        c = m.group(1)
        if c == '@':
            return '@'
        if c in ab and depth < 10:
            return expand(ab[c], ab, depth + 1)
        return m.group(0)
    # a single left-to-right pass; "@@" must not start another abbreviation
    return re.sub(r'@(.)', rep, tpl)


def template_regex(desc, ab):
    t = desc.replace('\\n', '\n').replace('\\t', '\t').replace('\\"', '"')
    t = expand(t, ab).strip()
    parts = re.split(r'(%[A-Za-z]*[a-zA-Z%])', t)   # conversions like %b %Is %Dn %%
    out = []
    for i, p in enumerate(parts):
        if i % 2 == 1:
            out.append('%' if p == '%%' else r'[^\n]*?')
            continue
        for w in re.split(r'(\s+)', p):
            if not w:
                continue
            out.append(r'\s+' if w.isspace() else re.escape(w))
    lit = re.sub(r'%[A-Za-z]*[a-zA-Z%]', '', t)
    return ''.join(out), len(lit.strip())


NOISE = [re.compile(p) for p in (
    r'^\s*$', r'^Pass \d[A-Z]?[: ]', r'^.{0,60}\? (yes|no)\s*$', r'^Exit status is \d+',
    r'^test_filesys: ', r'^\*+ ', r'^Running additional passes', r'^Restarting e2fsck', r'^Filesystem did not have a UUID',
    r'^\.\./e2fsck/e2fsck: ', r'^Warning: skipping journal recovery')]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--e2fsprogs', required=True)
    ap.add_argument('--problem-codes', default='catalog/ext4/invariants/problem-codes.tsv')
    ap.add_argument('--out', default='catalog/ext4/invariants/tests.tsv')
    ap.add_argument('--no-match', action='store_true')
    a = ap.parse_args()
    tests = os.path.join(a.e2fsprogs, 'tests')
    if not os.path.isdir(tests):
        die(2, f'missing {tests}')

    rows, neither = [], []
    for d in sorted(os.listdir(tests)):
        dp = os.path.join(tests, d)
        if not os.path.isdir(dp):
            continue
        files = sorted(os.listdir(dp))
        if 'name' not in files and 'script' not in files:
            neither.append(d)
            continue
        imgs = [f for f in files if re.match(r'image', f)]
        expects = [f for f in files if re.match(r'expect', f)]
        rows.append({
            'item': f'tests/{d}', 'prefix': (d.split('_', 1)[0] + '_') if '_' in d else d,
            'name': read(os.path.join(dp, 'name')).strip().replace('\n', ' ').replace('\t', ' ') if 'name' in files else '',
            'image': ','.join(imgs) if imgs else 'none', 'has_script': 'yes' if 'script' in files else 'no',
            'expect_files': ','.join(expects), 'e2fsck_output': 'no', 'problem_codes': '', 'unmatched': '',
            '_text': '\n'.join(read_expect(os.path.join(dp, f)) for f in expects)})

    # independent count
    r = subprocess.run(['git', '-C', a.e2fsprogs, 'ls-tree', '-r', '--name-only', 'HEAD', 'tests/'], capture_output=True, text=True)
    if r.returncode != 0:
        die(2, 'git ls-tree failed: ' + r.stderr[:200])
    has, alld = set(), set()
    for ln in r.stdout.split('\n'):
        p = ln.split('/')
        if len(p) == 3:
            alld.add(p[1])
            if p[2] in ('name', 'script'):
                has.add(p[1])
    print(f'directories under tests/: {len(alld)}; with name or script: {len(has)}; rows: {len(rows)}; neither: {sorted(alld - has)}')
    if has != {r_['item'][6:] for r_ in rows}:
        die(1, 'self-check mismatch: ' + str(has ^ {r_['item'][6:] for r_ in rows}))

    matched_any = False
    if not a.no_match and os.path.isfile(a.problem_codes):
        ab = load_abbrevs(a.e2fsprogs)
        pats = []
        with open(a.problem_codes, encoding='utf-8', newline='') as f:
            for pr in csv.DictReader(f, delimiter='\t'):
                if 'PASS_HEADER' in pr['item'] or not pr.get('description'):
                    continue
                rx, n = template_regex(pr['description'], ab)
                if n < 6:      # a template with almost no literal text matches anything
                    print(f"skipped template (too little literal text): {pr['item']}", file=sys.stderr)
                    continue
                pats.append((pr['item'], re.compile(rx, re.S)))
        matched_any = True
        for row in rows:
            text = row['_text'].replace('<binary>', '')
            if not re.search(r'^Pass 1: |^Exit status is|e2fsck', text, re.M):
                continue
            row['e2fsck_output'] = 'yes'
            codes, rest = [], text
            for item, rx in pats:
                if rx.search(text):
                    codes.append(item)
                    rest = rx.sub('\n', rest)
            un, seen = [], set()
            for ln in rest.split('\n'):
                if any(n.match(ln) for n in NOISE):
                    continue
                key = re.sub(r'\d+', 'N', ln.strip())
                if key not in seen:
                    seen.add(key)
                    un.append(ln.strip())
            row['problem_codes'] = ' '.join(sorted(set(codes)))
            row['unmatched'] = ' | '.join(un).replace('\t', ' ')
    elif not a.no_match:
        print(f'{a.problem_codes} not present: match step not run', file=sys.stderr)

    cols = ['item', 'prefix', 'name', 'image', 'has_script', 'expect_files', 'e2fsck_output', 'problem_codes', 'unmatched']
    os.makedirs(os.path.dirname(a.out) or '.', exist_ok=True)
    with open(a.out, 'w', encoding='utf-8', newline='') as f:
        f.write('\t'.join(cols) + '\n')
        for row in rows:
            f.write('\t'.join(row[c] for c in cols) + '\n')
    print(f'wrote {len(rows)} rows to {a.out}; matching {"run" if matched_any else "not run"}')


if __name__ == '__main__':
    main()
