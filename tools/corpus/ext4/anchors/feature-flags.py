#!/usr/bin/env python3
"""Anchor list `feature-flags`: ext4 / jbd2 feature flag macros and the e2fsprogs feature-name tables.

Run inside WSL with the corpus venv:
    ~/.venvs/corpus/bin/python tools/corpus/ext4/anchors/feature-flags.py [--linux DIR] [--e2fsprogs DIR] [--out DIR]

Defaults: --linux $CORPUS_SRC/linux/v7.3, --e2fsprogs $CORPUS_SRC/e2fsprogs/v1.47.4, CORPUS_SRC defaulting to ~/.cache/corpus-src,
--out catalog/ext4/anchors (relative to the repository root, found from this script's location).

Macros: `gcc -dM -E` on the header (its own #include lines blanked, so the header's own #defines are all that is seen),
filtered by prefix. Compiled as kernel code (`-D__KERNEL__`, `IS_ENABLED()` stubbed to 0) because jbd2.h hides its
FEATURE_*_FUNCS macros otherwise; the line-scan self-check catches any macro the preprocessor hides. Name tables (lib/e2p/feature.c): libclang token/cursor walk of the `feature_list` and `jrnl_feature_list` arrays.
Exits non-zero when a file, prefix or table is missing or a self-check fails.
"""
import argparse
import os
import re
import subprocess
import sys
import tempfile

import clang.cindex as ci

SPEC = [
    # (root key, file, regex of macro names, scope, ref prefix)
    ('linux', 'fs/ext4/ext4.h', r'EXT4_FEATURE_(COMPAT|RO_COMPAT|INCOMPAT)_\w+', 'ext4', ''),
    ('e2fsprogs', 'lib/ext2fs/ext2_fs.h', r'EXT[234]_FEATURE_(COMPAT|RO_COMPAT|INCOMPAT)_\w+', 'ext4', 'e2fsprogs:'),
    ('linux', 'include/linux/jbd2.h', r'JBD2_FEATURE_(COMPAT|RO_COMPAT|INCOMPAT)_\w+', 'jbd2', ''),
]
TABLES = ['feature_list', 'jrnl_feature_list']
LITERAL = re.compile(r'\(?\s*(0x[0-9A-Fa-f]+|\d+)[UuLl]*\s*\)?|\(?\s*1U?L?\s*<<\s*\d+\s*\)?')
DEFINE_LINE = re.compile(r'^\s*#\s*define\s+([A-Za-z_]\w*)(\(?)\s*(.*?)\s*$')
fail = []


def read_lines(path):
    with open(path, encoding='utf-8', errors='replace') as f:
        return f.read().replace('\r\n', '\n').split('\n')


def gcc_macros(path):
    """Return {name: body} for the object-like and function-like macros the header itself defines."""
    lines = read_lines(path)
    stripped = '\n'.join('' if re.match(r'\s*#\s*include\b', l) else l for l in lines)  # keep line count
    with tempfile.NamedTemporaryFile('w', suffix='.h', delete=False, encoding='utf-8') as t:
        t.write(stripped)
    try:
        out = subprocess.run(['gcc', '-dM', '-E', '-D__KERNEL__', '-DIS_ENABLED(x)=0', '-x', 'c', t.name], capture_output=True, text=True, check=True).stdout
    finally:
        os.unlink(t.name)
    macros = {}
    for l in out.split('\n'):
        m = re.match(r'#define ([A-Za-z_]\w*)(\([^)]*\))?(?: (.*))?$', l) if l.startswith('#define') else None
        if m:
            macros[m.group(1)] = (m.group(2), m.group(3) or '')
    return macros, lines


def macro_rows(root, relpath, rx, scope, refprefix):
    path = os.path.join(root, relpath)
    if not os.path.isfile(path):
        fail.append(f'file not found: {path}')
        return []
    macros, lines = gcc_macros(path)
    rx = re.compile(rx)
    names = {n for n in macros if rx.fullmatch(n)}
    # self-check: independent count of `#define NAME` lines (line scan, includes function-like) must give the same name set
    scan = {}
    for i, l in enumerate(lines, 1):
        m = DEFINE_LINE.match(l)
        if m and rx.fullmatch(m.group(1)):
            scan.setdefault(m.group(1), i)
    print(f'self-check macros {relpath}: gcc -dM {len(names)} names, line scan {len(scan)} names', file=sys.stderr)
    if names != set(scan):
        fail.append(f'{relpath}: gcc and line scan disagree: only gcc {sorted(names - set(scan))}, only scan {sorted(set(scan) - names)}')
    if not names:
        fail.append(f'{relpath}: no macro matches {rx.pattern}')
    rows = []
    for name in sorted(names, key=lambda n: scan.get(n, 0)):
        params, body = macros[name]
        if params is not None or not LITERAL.fullmatch(body):
            continue  # function-like or non-literal value (masks such as *_SUPP)
        line = scan[name]
        cm = re.search(r'/\*(.*?)(\*/|$)|//(.*)$', lines[line - 1].split(name, 1)[1])
        comment = ((cm.group(1) if cm.group(1) is not None else cm.group(3)) or '').strip() if cm else ''
        if not comment and line < len(lines) and lines[line].strip().startswith('/*'):
            comment = lines[line].strip().strip('/*').strip().rstrip('*/').strip()
        cls = re.search(r'_FEATURE_(COMPAT|RO_COMPAT|INCOMPAT)_', name).group(1).lower()
        rows.append((name, scope, cls, body, comment, f'{refprefix}{relpath}:{line}'))
    return rows


def split_top(tokens):
    parts, cur, depth = [], [], 0
    for t in tokens:
        s = t.spelling
        if s in '({[' and t.kind == ci.TokenKind.PUNCTUATION:
            depth += 1
        elif s in ')}]' and t.kind == ci.TokenKind.PUNCTUATION:
            depth -= 1
        if s == ',' and depth == 0:
            parts.append(cur)
            cur = []
        else:
            cur.append(s)
    if cur:
        parts.append(cur)
    return parts


def table_rows(e2, relpath):
    path = os.path.join(e2, relpath)
    if not os.path.isfile(path):
        fail.append(f'file not found: {path}')
        return []
    tu = ci.Index.create().parse(path, args=['-I' + os.path.join(e2, 'lib'), '-I' + os.path.dirname(path), '-ferror-limit=0'])
    decls = {}

    def walk(c):
        if c.kind == ci.CursorKind.VAR_DECL and c.spelling in TABLES and c.location.file and c.location.file.name == path:
            decls[c.spelling] = c
        for ch in c.get_children():
            walk(ch)
    walk(tu.cursor)
    text_lines = read_lines(path)
    rows = []
    classmap = {'E2P_FEATURE_COMPAT': 'compat', 'E2P_FEATURE_INCOMPAT': 'incompat', 'E2P_FEATURE_RO_INCOMPAT': 'ro_compat'}
    for tname in TABLES:
        if tname not in decls:
            fail.append(f'{relpath}: table {tname} not found')
            continue
        init = [c for c in decls[tname].get_children() if c.kind == ci.CursorKind.INIT_LIST_EXPR][0]
        elems = list(init.get_children())
        n_named = 0
        for el in elems:
            parts = split_top(list(el.get_tokens())[1:-1])  # drop the element's braces
            if len(parts) != 3:
                fail.append(f'{relpath}:{el.location.line}: element has {len(parts)} fields')
                continue
            cls_t, mask_t, str_t = parts
            if len(str_t) != 1 or not str_t[0].startswith('"'):
                continue  # terminator {0, 0, 0}
            n_named += 1
            if len(cls_t) != 1 or cls_t[0] not in classmap or len(mask_t) != 1:
                fail.append(f'{relpath}:{el.location.line}: unexpected class/mask {cls_t} {mask_t}')
                continue
            rows.append((f'e2p:{str_t[0].strip(chr(34))}', 'ext4-name', classmap[cls_t[0]], mask_t[0],
                         'mke2fs/tune2fs feature name' if tname == 'feature_list' else 'mke2fs/tune2fs feature name',
                         f'e2fsprogs:{relpath}:{el.location.line}'))
        # self-check: quoted strings between the table's declaration and its closing `};` (second method, text based)
        start = decls[tname].location.line - 1
        end = next(i for i in range(start, len(text_lines)) if text_lines[i].startswith('};'))
        n_text = sum(len(re.findall(r'"[^"]+"\s*\}', l)) for l in text_lines[start:end + 1])
        print(f'self-check {tname}: libclang {len(elems)} elements, {n_named} named; text scan {n_text} named', file=sys.stderr)
        if n_named != n_text:
            fail.append(f'{tname}: libclang named {n_named} vs text scan {n_text}')
    return rows


def main():
    here = os.path.dirname(os.path.abspath(__file__))
    repo = os.path.abspath(os.path.join(here, '..', '..', '..', '..'))
    src = os.environ.get('CORPUS_SRC', os.path.expanduser('~/.cache/corpus-src'))
    ap = argparse.ArgumentParser()
    ap.add_argument('--linux', default=os.path.join(src, 'linux', 'v7.3'))
    ap.add_argument('--e2fsprogs', default=os.path.join(src, 'e2fsprogs', 'v1.47.4'))
    ap.add_argument('--out', default=os.path.join(repo, 'catalog', 'ext4', 'anchors'))
    a = ap.parse_args()
    roots = {'linux': a.linux, 'e2fsprogs': a.e2fsprogs}
    rows = []
    for key, rel, rx, scope, pre in SPEC:
        rows += macro_rows(roots[key], rel, rx, scope, pre)
    rows += table_rows(a.e2fsprogs, 'lib/e2p/feature.c')
    if fail:
        for f in fail:
            print('FAIL:', f, file=sys.stderr)
        sys.exit(1)
    header = ('item', 'scope', 'class', 'value', 'comment', 'source')
    os.makedirs(a.out, exist_ok=True)
    with open(os.path.join(a.out, 'feature-flags.tsv'), 'w', encoding='utf-8', newline='\n') as f:
        f.write('\t'.join(header) + '\n')
        for r in rows:
            f.write('\t'.join(str(c).replace('\t', ' ').replace('\n', ' ') for c in r) + '\n')
    print(f'feature-flags.tsv: {len(rows)} rows', file=sys.stderr)


if __name__ == '__main__':
    main()
