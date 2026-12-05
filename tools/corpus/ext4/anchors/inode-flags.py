#!/usr/bin/env python3
"""Anchor list `inode-flags`: ext4 inode flag macros and the EXT4_INODE_* bit-number enum.

Run inside WSL with the corpus venv (libclang) and gcc on PATH:

    ~/.venvs/corpus/bin/python inode-flags.py [--linux DIR] [--e2fsprogs DIR] [--out FILE]

Defaults: sources from $CORPUS_SRC (or ~/.cache/corpus-src) as linux/v7.3 and e2fsprogs/v1.47.4; output
catalog/ext4/anchors/inode-flags.tsv relative to the repository root (found from this script's location).

Method
  macros : `gcc -dM -E` on each header (missing includes are stubbed empty), filtered by name prefix/suffix;
           libclang's detailed preprocessing record supplies source line and trailing comment.
  enum   : libclang cursors (ENUM_CONSTANT_DECL) for the EXT4_INODE_* enum in fs/ext4/ext4.h.
Self-check (any mismatch exits 1)
  macros : count from gcc -dM == count of MACRO_DEFINITION cursors in the file (libclang) == count of
           `#define NAME` lines in the file text, per header and pattern.
  enum   : cursor count == count of enumerator identifiers found by walking the enum's raw tokens;
           and for each EXT4_INODE_<X> with a literal EXT4_<X>_FL macro, EXT4_<X>_FL == 1 << bit.
Exit codes: 0 ok, 1 self-check failure, 2 a requested file / pattern / enum was not found.

At older tags (`--at-tag`): the extractor reads the v7.3 layout, so a tree other than the pin needs an exported copy of the tag
(`git -c core.protectNTFS=false archive <tag> | tar -x -C <dir>` on Windows). With `--at-tag` an item, file or table that the tag
does not have is reported as `ABSENT: ...` on stdout and skipped, self-check mismatches are printed as `NOTE: ...` instead of
failing, and the rows that were found are still written. Without it nothing changes (exit non-zero on any failure).
"""
import argparse
import collections
import os
import re
import subprocess
import sys
import tempfile

from clang import cindex

# (root key, header path, name prefix, name suffix, source prefix in the TSV)
MACRO_SETS = [
    ('linux', 'fs/ext4/ext4.h', 'EXT4_', '_FL', ''),
    ('e2fsprogs', 'lib/ext2fs/ext2_fs.h', 'EXT2_', '_FL', 'e2fsprogs:'),
    ('e2fsprogs', 'lib/ext2fs/ext2_fs.h', 'EXT3_', '_FL', 'e2fsprogs:'),
    ('e2fsprogs', 'lib/ext2fs/ext2_fs.h', 'EXT4_', '_FL', 'e2fsprogs:'),
    ('e2fsprogs', 'lib/ext2fs/ext2_fs.h', 'FS_', '_FL', 'e2fsprogs:'),
    ('linux', 'include/uapi/linux/fs.h', 'FS_', '_FL', ''),
]
ENUM_FILE = 'fs/ext4/ext4.h'
ENUM_PREFIX = 'EXT4_INODE_'
LITERAL = re.compile(r'\(?\s*(0x[0-9A-Fa-f]+|\d+)[UuLl]*\s*\)?$|\(?\s*1U?L?\s*<<\s*\d+\s*\)?$')


class Fail(Exception):
    def __init__(self, msg, code=1):
        super().__init__(msg)
        self.code = code


def gcc_args(root, relpath, stubdir):
    """Stub every include that does not resolve (kernel/e2fsprogs generated and system headers)."""
    path = os.path.join(root, relpath)
    base = ['gcc', '-x', 'c', '-nostdinc', '-I', stubdir, '-I', os.path.dirname(path)]
    for _ in range(8):
        r = subprocess.run(base + ['-M', '-MG', path], capture_output=True, text=True)
        if r.returncode != 0:
            raise Fail(f'gcc -M failed for {relpath}: {r.stderr.strip()[:300]}', 2)
        made = False
        for tok in r.stdout.replace('\\\n', ' ').split()[1:]:
            if os.path.exists(tok) or os.path.exists(os.path.join(stubdir, tok)):
                continue
            if os.path.isabs(tok) or tok.startswith('..'):
                continue
            stub = os.path.join(stubdir, tok)
            os.makedirs(os.path.dirname(stub), exist_ok=True)
            open(stub, 'w').close()
            made = True
        if not made:
            return base
    raise Fail(f'include stubbing did not converge for {relpath}', 2)


def gcc_macros(base, path):
    r = subprocess.run(base + ['-dM', '-E', path], capture_output=True, text=True)
    if r.returncode != 0:
        raise Fail(f'gcc -dM -E failed for {path}: {r.stderr.strip()[:300]}', 2)
    out = {}
    for line in r.stdout.splitlines():
        m = re.match(r'#define (\w+)(\(?)\s?(.*)$', line)  # preprocessor output: one define per line
        if m and not m.group(2):
            out[m.group(1)] = m.group(3).strip()
    return out


def parse_tu(base, path):
    idx = cindex.Index.create()
    args = [a for a in base[1:] if a not in ('-x', 'c')]  # drop gcc driver pair, add as clang args
    return idx.parse(path, args=['-x', 'c'] + args,
                     options=cindex.TranslationUnit.PARSE_DETAILED_PROCESSING_RECORD
                     | cindex.TranslationUnit.PARSE_INCOMPLETE)


def line_comment(tu, f, line):
    """Block comment that follows code on `line`, found by tokenising that line (libclang keeps comments)."""
    a = cindex.SourceLocation.from_position(tu, f, line, 1)
    b = cindex.SourceLocation.from_position(tu, f, line + 1, 1)
    toks = list(tu.get_tokens(extent=cindex.SourceRange.from_locations(a, b)))
    if not any(t.kind != cindex.TokenKind.COMMENT for t in toks):
        return ''
    for t in toks:
        if t.kind == cindex.TokenKind.COMMENT and t.location.line == line:
            return t.spelling.strip('/* ').strip()
    return ''


def text_defines(path):
    """Names of `#define NAME` lines in the file (independent count: plain line scan)."""
    names = []
    with open(path, encoding='utf-8', errors='replace') as fh:
        for line in fh:
            m = re.match(r'\s*#\s*define\s+(\w+)(\()?', line)
            if m and not m.group(2):
                names.append(m.group(1))
    return names


def macro_rows(roots, stubdir, report, at_tag=False, absent=None):
    rows = []
    cache = {}
    for rk, rel, pre, suf, srcpre in MACRO_SETS:
        root = roots[rk]
        path = os.path.join(root, rel)
        if not os.path.isfile(path):
            if at_tag:
                absent.append(f'file {rel} ({pre}*{suf})')
                continue
            raise Fail(f'file not found: {path}', 2)
        if path not in cache:
            base = gcc_args(root, rel, stubdir)
            tu = parse_tu(base, path)
            f = tu.get_file(path)
            clang_defs = {}
            for c in tu.cursor.get_children():
                if c.kind == cindex.CursorKind.MACRO_DEFINITION and c.location.file and \
                        os.path.samefile(c.location.file.name, path):
                    clang_defs[c.spelling] = c
            cache[path] = (gcc_macros(base, path), tu, f, clang_defs, text_defines(path))
        gm, tu, f, cdefs, tdefs = cache[path]
        sel = lambda n: n.startswith(pre) and n.endswith(suf) and len(n) > len(pre) + len(suf)
        g = sorted(n for n in gm if sel(n))
        c = sorted(n for n in cdefs if sel(n) and not cindex.conf.lib.clang_Cursor_isMacroFunctionLike(cdefs[n]))
        t = sorted(n for n in set(text_defines(path)) if sel(n))
        # gcc also reports macros defined by real (quoted) includes; restrict to ones this file defines
        g_in_file = [n for n in g if n in cdefs]
        ok = len(g_in_file) == len(c) == len(t) and g_in_file == c == t
        report.append(f'macros {rel} {pre}*{suf}: gcc -dM={len(g)} (defined in file={len(g_in_file)}), '
                      f'libclang={len(c)}, text #define={len(t)} -> {"OK" if ok else "MISMATCH"}')
        if not g:
            if at_tag:
                absent.append(f'no macros match {pre}*{suf} in {rel}')
                continue
            raise Fail(f'no macros match {pre}*{suf} in {rel}', 2)
        if not ok:
            if not at_tag:
                raise Fail(f'macro count mismatch for {rel} {pre}*{suf}: gcc {g_in_file} clang {c} text {t}')
            report.append(f'NOTE: macro count mismatch for {rel} {pre}*{suf}: gcc {g_in_file} clang {c} text {t}')
        for n in c:
            cur = cdefs[n]
            line = cur.location.line
            val = gm[n]
            kind = 'literal' if LITERAL.match(val) else 'expr'
            rows.append((n, val, line_comment(tu, f, line), f'{srcpre}{rel}:{line}', kind))
    return rows


def enum_rows(roots, stubdir, report, macro_vals, at_tag=False, absent=None):
    root = roots['linux']
    path = os.path.join(root, ENUM_FILE)
    if not os.path.isfile(path):
        if at_tag:
            absent.append(f'file {ENUM_FILE} ({ENUM_PREFIX}* enum)')
            return []
        raise Fail(f'file not found: {path}', 2)
    base = gcc_args(root, ENUM_FILE, stubdir)
    tu = parse_tu(base, path)
    f = tu.get_file(path)
    rows = []
    found = False
    for c in tu.cursor.get_children():
        if c.kind != cindex.CursorKind.ENUM_DECL or not c.location.file or \
                not os.path.samefile(c.location.file.name, path):
            continue
        consts = [k for k in c.get_children() if k.kind == cindex.CursorKind.ENUM_CONSTANT_DECL
                  and k.spelling.startswith(ENUM_PREFIX)]
        if not consts:
            continue
        found = True
        # second method: walk the enum's raw tokens; an enumerator is an identifier right after `{` or `,`
        toks = [t for t in c.get_tokens() if t.kind != cindex.TokenKind.COMMENT]
        ids, prev, depth = [], None, 0
        for t in toks:
            if t.spelling == '{':
                depth += 1
            elif t.spelling == '}':
                depth -= 1
            elif t.kind == cindex.TokenKind.IDENTIFIER and depth == 1 and prev in ('{', ','):
                ids.append(t.spelling)
            prev = t.spelling
        ids = [i for i in ids if i.startswith(ENUM_PREFIX)]
        names = [k.spelling for k in consts]
        ok = names == ids
        report.append(f'enum {ENUM_FILE} {ENUM_PREFIX}*: libclang cursors={len(names)}, token walk={len(ids)} '
                      f'-> {"OK" if ok else "MISMATCH"}')
        if not ok:
            if not at_tag:
                raise Fail(f'enum member mismatch: cursors {names} tokens {ids}')
            report.append(f'NOTE: enum member mismatch: cursors {names} tokens {ids}')
        bad = []
        checked = 0
        for k in consts:
            bit = k.enum_value
            flag = macro_vals.get('EXT4_' + k.spelling[len(ENUM_PREFIX):] + '_FL')
            if flag is not None and LITERAL.match(flag):
                checked += 1
                v = eval(re.sub(r'(?<=[0-9A-Fa-f])[UuLl]+\b', '', flag), {'__builtins__': {}})  # literal-only text
                if v != 1 << bit:
                    bad.append((k.spelling, bit, flag))
            line = k.location.line
            rows.append((k.spelling, f'bit {bit}', line_comment(tu, f, line), f'{ENUM_FILE}:{line}', 'bit'))
        report.append(f'enum bit vs EXT4_<X>_FL == 1<<bit: {checked} pairs checked, {len(bad)} bad '
                      f'-> {"OK" if not bad else "MISMATCH"}')
        if bad:
            if not at_tag:
                raise Fail(f'bit/flag disagreement: {bad}')
            report.append(f'NOTE: bit/flag disagreement: {bad}')
    if not found:
        if at_tag:
            absent.append(f'no enum with {ENUM_PREFIX}* members in {ENUM_FILE}')
            return rows
        raise Fail(f'no enum with {ENUM_PREFIX}* members in {ENUM_FILE}', 2)
    return rows


def main():
    here = os.path.dirname(os.path.abspath(__file__))
    repo = os.path.abspath(os.path.join(here, '..', '..', '..', '..'))
    cs = os.environ.get('CORPUS_SRC') or os.path.join(os.path.expanduser('~'), '.cache', 'corpus-src')
    ap = argparse.ArgumentParser()
    ap.add_argument('--linux', default=os.path.join(cs, 'linux', 'v7.3'))
    ap.add_argument('--e2fsprogs', default=os.path.join(cs, 'e2fsprogs', 'v1.47.4'))
    ap.add_argument('--out', default=os.path.join(repo, 'catalog', 'ext4', 'anchors', 'inode-flags.tsv'))
    ap.add_argument('--report', help='also write the self-check lines to this file')
    ap.add_argument('--at-tag', action='store_true', help='report absent files/macros/enum and failed self-checks instead of exiting; still write rows')
    a = ap.parse_args()
    roots = {'linux': a.linux, 'e2fsprogs': a.e2fsprogs}
    report = []
    absent = []
    try:
        with tempfile.TemporaryDirectory() as stubdir:
            rows = macro_rows(roots, stubdir, report, a.at_tag, absent)
            vals = {r[0]: r[1] for r in rows if not r[3].startswith('e2fsprogs:')}
            rows += enum_rows(roots, stubdir, report, vals, a.at_tag, absent)
        report += ['ABSENT: ' + x for x in absent]
    except Fail as e:
        print('\n'.join(report), file=sys.stderr)
        print(f'FAIL: {e}', file=sys.stderr)
        return e.code
    # order: linux macros, e2fsprogs macros, enum (macro_rows already in MACRO_SETS order, enum last)
    with open(a.out, 'w', encoding='utf-8', newline='\n') as fh:
        fh.write('item\tvalue\tcomment\tsource\tkind\n')
        for r in rows:
            fh.write('\t'.join(str(c).replace('\t', ' ').replace('\n', ' ') for c in r) + '\n')
    report.append(f'wrote {len(rows)} rows to {os.path.relpath(a.out, repo)}')
    print('\n'.join(report))
    if a.report:
        with open(a.report, 'w', encoding='utf-8', newline='\n') as fh:
            fh.write('\n'.join(report) + '\n')
    return 0


if __name__ == '__main__':
    sys.exit(main())
