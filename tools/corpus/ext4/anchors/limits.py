#!/usr/bin/env python3
"""Anchor list `limits`: size, length, level and range limits defined as macros in the ext4 headers and sources.

Run where gcc is available (WSL):
    python3 limits.py [--linux <linux checkout>] [--e2fsprogs <e2fsprogs checkout>] [--out catalog/ext4/anchors/limits.tsv]
Source roots default to $CORPUS_SRC/linux/v7.3 and $CORPUS_SRC/e2fsprogs/v1.47.4 (CORPUS_SRC defaults to ~/.cache/corpus-src).

Method: the real preprocessor (`gcc -E -dD`) reads each file. `#include` lines are blanked (same line count) because the kernel
headers need a configured tree; every `#define` is then reported with its line from the preprocessor's own line markers. The
conditional branches are resolved by the preprocessor, so the file is preprocessed once per set of values that the conditionals
of that file test (see PASSES; `__KERNEL__`, `IS_ENABLED`) to see every branch; a macro is kept once, at its first definition.
Self-check (independent): every object-like `#define NAME` found by a plain scan of the file text, whose name passes the filter,
must be present in the preprocessor result; the count of both is printed. A mismatch exits 1. Exit 2 when a file is not found.
"""
import argparse
import os
import re
import subprocess
import sys
import tempfile

# Which macros are limits: name contains one of these words (selection of what to read, not a parser).
LIMIT_RE = re.compile(r'\w*(MAX|MIN|LEN|SIZE|LIMIT|LEVEL|BITS|N_BLOCKS|LINK_MAX)\w*')
EXCLUDE_PREFIXES = ('EXT4_IOC', 'EXT4_MB_', 'EXT4_FC_')
FILES = ('fs/ext4/ext4.h', 'fs/ext4/ext4_extents.h', 'fs/ext4/xattr.h', 'fs/ext4/namei.c', 'fs/ext4/inline.c')
# Extra -D sets so that conditional branches inactive in one pass are seen in another.
PASSES = [['-D__KERNEL__', '-DIS_ENABLED(x)=0'],
          ['-D__KERNEL__', '-DIS_ENABLED(x)=1', '-DCONFIG_EXT4_DEBUG', '-DEXT4_DEBUG', '-DCONFIG_QUOTA', '-DCONFIG_SMP',
           '-DCONFIG_64BIT', '-DCONFIG_UNICODE']]
MARK_RE = re.compile(r'^# (\d+) "([^"]*)"')


def wanted(name):
    return LIMIT_RE.fullmatch(name) and not name.startswith(EXCLUDE_PREFIXES)


def read_lines(path):
    with open(path, encoding='utf-8', errors='replace', newline='') as f:
        return f.read().replace('\r\n', '\n').split('\n')


def preprocess_with_lines(lines, flags, workdir):
    """Like preprocess, but the line of each define comes from `-dD` output order: gcc emits a line marker after each
    skipped region, and every output line corresponds to one source line otherwise."""
    src = os.path.join(workdir, 'in.c')
    with open(src, 'w', encoding='utf-8', newline='\n') as f:
        f.write('\n'.join('' if re.match(r'\s*#\s*include\b', l) else l for l in lines))
    r = subprocess.run(['gcc', '-E', '-dD', '-undef', '-nostdinc', '-w', *flags, src], capture_output=True, text=True)
    if r.returncode != 0:
        sys.exit(f'gcc failed: {r.stderr[:500]}')
    out, cur = {}, 1
    for ln in r.stdout.split('\n'):
        m = MARK_RE.match(ln)
        if m:
            cur = int(m.group(1))
            continue
        m = re.match(r'#define\s+([A-Za-z_]\w*)(\(?)\s*(.*)$', ln)
        if m:
            if not m.group(2) and m.group(1) not in out:
                out[m.group(1)] = (m.group(3).strip(), cur)
            # a multi-line macro is emitted on one line; its continuation lines make the source advance further, and
            # gcc then emits a line marker, so `cur` is resynchronised at the next marker.
        cur += 1
    return out


def trailing_comment(lines, line):
    """Comment text on the define's own line, or on the next line when that line is only a comment."""
    def comment_of(text):
        m = re.search(r'/\*(.*?)(\*/|$)', text) or re.search(r'//(.*)$', text)
        return m.group(1).strip() if m else None
    c = comment_of(lines[line - 1])
    if c:
        return c
    if line < len(lines) and lines[line].strip().startswith('/*') and not lines[line].lstrip().startswith('/**'):
        return comment_of(lines[line]) or ''
    return ''


def text_scan(lines):
    """Independent method: names of object-like #define lines found by scanning the text (continuations joined)."""
    names = {}
    for i, l in enumerate(lines, 1):
        m = re.match(r'\s*#\s*define\s+([A-Za-z_]\w*)(\(?)', l)
        if m and not m.group(2):
            names.setdefault(m.group(1), i)
    return names


def main():
    ap = argparse.ArgumentParser()
    base = os.environ.get('CORPUS_SRC') or os.path.join(os.path.expanduser('~'), '.cache', 'corpus-src')
    ap.add_argument('--linux', default=os.path.join(base, 'linux', 'v7.3'))
    ap.add_argument('--e2fsprogs', default=os.path.join(base, 'e2fsprogs', 'v1.47.4'))
    ap.add_argument('--out', default=os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..', '..',
                                                  'catalog', 'ext4', 'anchors', 'limits.tsv'))
    a = ap.parse_args()
    rows, fail = [], False
    with tempfile.TemporaryDirectory() as wd:
        for rel in FILES:
            path = os.path.join(a.linux, rel)
            if not os.path.isfile(path):
                print(f'NOT FOUND: {path}', file=sys.stderr)
                sys.exit(2)
            lines = read_lines(path)
            found = {}
            for flags in PASSES:
                for name, (value, line) in preprocess_with_lines(lines, flags, wd).items():
                    found.setdefault(name, (value, line))
            scan = {n: i for n, i in text_scan(lines).items() if wanted(n)}
            got = {n for n in found if wanted(n)}
            missing = sorted(set(scan) - got)
            extra = sorted(got - set(scan))
            print(f'{rel}: preprocessor {len(got)} limit macros, text scan {len(scan)}', file=sys.stderr)
            if missing or extra:
                fail = True
                print(f'  MISMATCH missing from preprocessor: {missing}; not in text scan: {extra}', file=sys.stderr)
            # check the line the preprocessor reported really holds the define
            for n in sorted(got):
                value, line = found[n]
                if not re.match(r'\s*#\s*define\s+' + re.escape(n) + r'\b', lines[line - 1]):
                    # resynchronise through the text scan, which is exact
                    line = scan.get(n, line)
                rows.append((n, value, trailing_comment(lines, line), f'{rel}:{line}'))
    if fail:
        sys.exit('self-check failed')
    rows.sort(key=lambda r: (FILES.index(r[3].split(':')[0]), int(r[3].split(':')[1])))
    with open(a.out, 'w', encoding='utf-8', newline='\n') as f:
        f.write('item\tvalue\tcomment\tsource\n')
        for r in rows:
            f.write('\t'.join(c.replace('\t', ' ') for c in r) + '\n')
    print(f'limits.tsv: {len(rows)} rows; self-check passed', file=sys.stderr)


if __name__ == '__main__':
    main()
