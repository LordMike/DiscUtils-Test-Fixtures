#!/usr/bin/env python3
"""Anchor list file-types: EXT4_FT_* (dirent file_type) and S_IF* (i_mode format).

Macros come from the real preprocessor (`gcc -dM -E`), not from regex over C text. Run it where gcc is
available (WSL), e.g.:
  wsl -d Ubuntu -- ~/.venvs/corpus/bin/python tools/corpus/ext4/anchors/file-types.py
Source roots: --linux / --e2fsprogs, default $CORPUS_SRC (or ~/.cache/corpus-src) /linux/v7.3 etc.
Exits non-zero when a requested prefix or file is missing or the self-check fails.
"""
import argparse
import os
import re
import subprocess
import sys
import tempfile

# (header, name regex, "where" label)
REQUESTS = [
    ('fs/ext4/ext4.h', r'EXT4_FT_\w+', 'dirent file_type'),
    ('include/uapi/linux/stat.h', r'S_IF\w+', 'i_mode format'),
]


def fail(msg):
    print('FAIL: ' + msg, file=sys.stderr)
    sys.exit(1)


def preprocess(path):
    """Run gcc -dM -E on the header. #include lines are removed from a temp copy (kernel headers are not
    self-contained); conditionals and #define lines are evaluated by the real preprocessor."""
    with open(path, encoding='utf-8', errors='replace') as f:
        lines = f.read().replace('\r\n', '\n').split('\n')
    kept = [('' if re.match(r'\s*#\s*include\b', l) else l) for l in lines]  # keep line numbers
    with tempfile.TemporaryDirectory() as d:
        tmp = os.path.join(d, 'h.h')
        with open(tmp, 'w', encoding='utf-8', newline='\n') as f:
            f.write('\n'.join(kept))
        r = subprocess.run(['gcc', '-dM', '-E', '-x', 'c', tmp], capture_output=True, text=True)
    if r.returncode != 0:
        fail(f'gcc failed on {path}: {r.stderr.strip()[:500]}')
    macros = {}
    for l in r.stdout.splitlines():
        m = re.match(r'#define (\w+)(\(?)\S*\s*(.*)$', l)
        if m and not m.group(2):
            macros[m.group(1)] = m.group(3).strip()
    return macros, lines


def main():
    ap = argparse.ArgumentParser()
    root = os.environ.get('CORPUS_SRC') or os.path.expanduser('~/.cache/corpus-src')
    ap.add_argument('--linux', default=os.path.join(root, 'linux', 'v7.3'))
    ap.add_argument('--e2fsprogs', default=os.path.join(root, 'e2fsprogs', 'v1.47.4'))  # unused by this list
    here = os.path.dirname(os.path.abspath(__file__))
    ap.add_argument('--out', default=os.path.normpath(os.path.join(here, '..', '..', '..', '..', 'catalog', 'ext4', 'anchors')))
    a = ap.parse_args()

    rows, report = [], []
    for rel, pat, where in REQUESTS:
        path = os.path.join(a.linux, rel)
        if not os.path.isfile(path):
            fail(f'file not found: {path}')
        macros, lines = preprocess(path)
        rx = re.compile(pat)
        names = sorted((n for n in macros if rx.fullmatch(n)), key=lambda n: n)
        if not names:
            fail(f'no macro matches {pat} in {rel}')
        # independent count: #define lines in the file text
        drx = re.compile(r'^\s*#\s*define\s+(' + pat + r')\b(?!\()')
        textdefs = {}
        for i, l in enumerate(lines, 1):
            m = drx.match(l)
            if m:
                textdefs.setdefault(m.group(1), (i, l))
        n_pp, n_txt = len(names), len(textdefs)
        report.append(f'{rel} {pat}: preprocessor {n_pp}, text {n_txt}')
        if n_pp != n_txt or set(names) != set(textdefs):
            fail(f'count mismatch in {rel}: preprocessor {n_pp} vs text {n_txt}; '
                 f'diff {sorted(set(names) ^ set(textdefs))}')
        for n in names:
            i, l = textdefs[n]
            cm = re.search(r'/\*(.*?)\*/\s*$', l)
            comment = cm.group(1).strip() if cm else ''
            val = macros[n]
            # value check: the text line's value (comment stripped) must equal the preprocessor's value
            body = re.sub(r'/\*.*?\*/|//.*$', '', l.split(n, 1)[1]).strip()
            if body != val:
                fail(f'value mismatch for {n}: text {body!r} vs preprocessor {val!r}')
            rows.append((i, rel, n, where, val, comment))

    # order: as in the source files (request order, then line)
    order = {rel: k for k, (rel, _, _) in enumerate(REQUESTS)}
    rows.sort(key=lambda r: (order[r[1]], r[0]))
    out = os.path.join(a.out, 'file-types.tsv')
    with open(out, 'w', encoding='utf-8', newline='\n') as f:
        f.write('item\twhere\tvalue\tcomment\tsource\n')
        for i, rel, n, where, val, comment in rows:
            f.write(f'{n}\t{where}\t{val}\t{comment}\t{rel}:{i}\n')
    for r in report:
        print('self-check OK: ' + r)
    print(f'file-types.tsv: {len(rows)} rows -> {out}')


if __name__ == '__main__':
    main()
