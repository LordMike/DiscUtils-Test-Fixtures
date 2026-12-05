#!/usr/bin/env python3
"""Invariant source list `problem-codes`: every e2fsck problem code (e2fsck/problem.h, e2fsck/problem.c).

Run in WSL with libclang (the corpus venv) and gcc:
    ~/.venvs/corpus/bin/python problem-codes.py --e2fsprogs <e2fsprogs checkout> [--out catalog/ext4/invariants/problem-codes.tsv]
The root defaults to $CORPUS_SRC/e2fsprogs/v1.47.4 (CORPUS_SRC defaults to ~/.cache/corpus-src).

Method: code values come from the real preprocessor (`gcc -dM -E e2fsck/problem.h`, object-like `PR_<digit>...` macros). The
`problem_table` initializer in problem.c is parsed by libclang; each entry's own source tokens give the code name, the message
template (the string literals of N_(...), C escapes kept as written), prompt, flags, second_code. The section heading comment
above each code in problem.h (found by libclang's comment tokens) gives `pass`.
Self-check (independent): (1) macros from `gcc -dM -E` vs entries of problem_table, both directions; (2) the entry count of the
parsed table vs a plain-text count of lines starting `{ PR_` in problem.c; (3) the `pass_id` in each code name vs the code's high
bits and vs the section heading. Any mismatch exits 1. Exit 2 when an expected file or symbol is missing.
"""
import argparse
import os
import re
import subprocess
import sys

import clang.cindex as ci

HEADINGS = [
    (re.compile(r'^Pre-Pass 1\b'), 'Pre-Pass 1', 0),
    (re.compile(r'^Pass 1 errors'), 'Pass 1', 1),
    (re.compile(r'^Pass 1b errors'), 'Pass 1b', 1),
    (re.compile(r'^Pass 1e\b'), 'Pass 1e', 1),
    (re.compile(r'^Pass 2 errors'), 'Pass 2', 2),
    (re.compile(r'^Pass 3 errors'), 'Pass 3', 3),
    (re.compile(r'^Pass 3a\b'), 'Pass 3a', 3),
    (re.compile(r'^Pass 4 errors'), 'Pass 4', 4),
    (re.compile(r'^Pass 5 errors'), 'Pass 5', 5),
    (re.compile(r'^Post-Pass 5\b'), 'Post-Pass 5', 6),
]


def die(code, msg):
    print('problem-codes: ' + msg, file=sys.stderr)
    sys.exit(code)


def macros(root):
    """name -> int value of object-like PR_<digit>* macros, via the preprocessor."""
    hdr = os.path.join(root, 'e2fsck', 'problem.h')
    r = subprocess.run(['gcc', '-dM', '-E', '-x', 'c', hdr], capture_output=True, text=True)
    if r.returncode != 0:
        die(2, 'gcc failed on %s: %s' % (hdr, r.stderr.strip()))
    out = {}
    for line in r.stdout.splitlines():
        m = re.match(r'#define (PR_[0-9]\w*) (0x[0-9A-Fa-f]+)\s*$', line)
        if m:
            out[m.group(1)] = int(m.group(2), 16)
    return out


def parse(path, args, opts=0):
    tu = ci.Index.create().parse(path, args=args, options=opts)
    return tu


def headings_and_lines(root, args):
    """name -> (section label, digit, line of #define) from problem.h with comment tokens."""
    hdr = os.path.join(root, 'e2fsck', 'problem.h')
    tu = parse(hdr, args + ['-x', 'c'], ci.TranslationUnit.PARSE_DETAILED_PROCESSING_RECORD)
    cur = None
    out = {}
    for t in tu.get_tokens(extent=tu.cursor.extent):
        if t.kind == ci.TokenKind.COMMENT:
            text = re.sub(r'^/\*+|\*+/$', '', t.spelling)
            text = re.sub(r'^\s*\*\s?', '', text, flags=re.M).strip()
            for rx, label, digit in HEADINGS:
                if rx.match(text):
                    cur = (label, digit)
    for c in tu.cursor.get_children():
        pass
    # macro definitions in order with the heading that precedes them
    cur = None
    events = []
    for t in tu.get_tokens(extent=tu.cursor.extent):
        if t.kind == ci.TokenKind.COMMENT:
            text = re.sub(r'^/\*+|\*+/$', '', t.spelling)
            text = re.sub(r'^\s*\*\s?', '', text, flags=re.M).strip()
            for rx, label, digit in HEADINGS:
                if rx.match(text):
                    events.append((t.location.line, 'h', (label, digit)))
    for c in tu.cursor.get_children():
        if c.kind == ci.CursorKind.MACRO_DEFINITION and re.match(r'PR_[0-9]', c.spelling):
            if c.location.file and c.location.file.name == hdr:
                events.append((c.location.line, 'm', c.spelling))
    events.sort(key=lambda e: (e[0], e[1] != 'h'))
    for line, kind, val in events:
        if kind == 'h':
            cur = val
        else:
            out[val] = (cur, line)
    return out


def split_top(tokens):
    parts, depth, cur = [], 0, []
    for t in tokens:
        if t in '([{':
            depth += 1
        elif t in ')]}':
            depth -= 1
        if t == ',' and depth == 0:
            parts.append(cur)
            cur = []
        else:
            cur.append(t)
    parts.append(cur)
    return parts


def table(root, args):
    path = os.path.join(root, 'e2fsck', 'problem.c')
    tu = parse(path, args)
    fatal = [d for d in tu.diagnostics if d.severity >= 4 and 'problem' in str(d.location.file or '')]
    if fatal:
        die(2, 'parse failure: %s' % fatal[0])
    for c in tu.cursor.walk_preorder():
        if c.kind == ci.CursorKind.VAR_DECL and c.spelling == 'problem_table':
            init = [k for k in c.get_children() if k.kind == ci.CursorKind.INIT_LIST_EXPR]
            if not init:
                die(2, 'problem_table has no initializer')
            return [(e.location.line, [t.spelling for t in e.get_tokens()]) for e in init[0].get_children()]
    die(2, 'problem_table not found in %s' % path)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--e2fsprogs')
    ap.add_argument('--linux')  # accepted for uniform invocation, unused
    ap.add_argument('--out', default='catalog/ext4/invariants/problem-codes.tsv')
    a = ap.parse_args()
    src = os.environ.get('CORPUS_SRC') or os.path.expanduser('~/.cache/corpus-src')
    root = a.e2fsprogs or os.path.join(src, 'e2fsprogs', 'v1.47.4')
    for f in ('e2fsck/problem.h', 'e2fsck/problem.c', 'e2fsck/problemP.h'):
        if not os.path.isfile(os.path.join(root, f)):
            die(2, 'missing %s under %s' % (f, root))

    import tempfile
    stub = tempfile.mkdtemp()
    open(os.path.join(stub, 'config.h'), 'w').close()
    gccinc = subprocess.run(['gcc', '-print-file-name=include'], capture_output=True, text=True).stdout.strip()
    args = ['-I' + stub, '-I' + gccinc, '-I' + root + '/lib', '-I' + root + '/e2fsck', '-I' + root + '/lib/ext2fs',
            '-ferror-limit=0']

    mac = macros(root)
    heads = headings_and_lines(root, args)
    # flag values from problemP.h (preprocessor), to mark which names are flags
    entries = table(root, args)

    rows = []
    problems = []
    seen = {}
    for line, toks in entries:
        if toks[0] != '{':
            die(1, 'problem_table entry at line %d does not start with {' % line)
        parts = split_top(toks[1:-1])
        if parts == [['0']]:  # the `{ 0 }` terminator
            continue
        if not 4 <= len(parts) <= 7:
            die(1, 'problem_table entry at line %d has %d fields' % (line, len(parts)))
        parts += [['0']] * (7 - len(parts))  # trailing fields omitted in the source are zero-initialised
        name = parts[0][0]
        msg = ''.join(t[1:-1] for t in parts[1] if t.startswith('"'))
        prompt = ''.join(parts[2])
        flagtoks = [t for t in ''.join(parts[3]).split('|')]
        latch = [t for t in flagtoks if t.startswith('PR_LATCH_')]
        flags = [t for t in flagtoks if not t.startswith('PR_LATCH_') and t != '0']
        second = ''.join(parts[4])
        if name in seen:
            problems.append('duplicate table entry %s (lines %d, %d)' % (name, seen[name], line))
        seen[name] = line
        rows.append((name, line, msg, prompt, flags, latch, second))

    # self-check 1: macros vs table
    in_table, in_mac = set(seen), set(mac)
    undefined = sorted(in_mac - in_table)
    for n in undefined:  # reported, and kept as a row with in_table=no (a finding, not a script failure)
        print('REPORT: code defined in problem.h but absent from problem_table: %s' % n)
    for n in sorted(in_table - in_mac):
        problems.append('problem_table entry without a problem.h macro: %s' % n)
    # self-check 2: plain text count
    text = open(os.path.join(root, 'e2fsck', 'problem.c'), encoding='utf-8', errors='replace').read()
    plain = len(re.findall(r'^\s*\{\s*PR_[0-9]', text, flags=re.M))
    # self-check 3: pass id vs high bits vs heading
    out_rows = []
    n_table = len(rows)
    rows = rows + [(n, 0, '', '', [], [], '') for n in undefined]
    for name, line, msg, prompt, flags, latch, second in sorted(rows, key=lambda r: mac.get(r[0], -1)):
        code = mac.get(name)
        if code is None:
            continue
        pid = name.split('_')[1]
        digit = int(pid[0])
        h = heads.get(name)
        if (code >> 16) != digit:
            problems.append('%s: pass id %s vs high bits of 0x%06x' % (name, pid, code))
        if h is None or h[0] is None:
            problems.append('%s: no section heading above its definition' % name)
            label = ''
        else:
            label = h[0][0]
            if h[0][1] != digit:
                problems.append('%s: pass id %s vs section heading %s' % (name, pid, label))
        out_rows.append([name, '0x%06x' % code, label, msg.replace('\t', '\\t'), prompt, '|'.join(flags),
                         '|'.join(latch), second if second != '0' else '', pid, str(line),
                         'yes' if line else 'no'])

    print('macros (gcc -dM -E): %d; problem_table entries (libclang): %d; plain-text `{ PR_` lines: %d; defined but not in table: %d'
          % (len(in_mac), n_table, plain, len(undefined)))
    if plain != n_table:
        problems.append('libclang entry count %d vs plain-text count %d' % (n_table, plain))
    if problems:
        for p in problems:
            print('SELF-CHECK FAIL: ' + p, file=sys.stderr)
        sys.exit(1)
    print('self-check: every table entry has a macro (the reverse gaps are the REPORT lines); pass ids agree with high bits and headings')

    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    with open(a.out, 'w', encoding='utf-8', newline='\n') as f:
        f.write('\t'.join(['item', 'code', 'pass', 'description', 'prompt', 'flags', 'latch', 'second_code', 'pass_id',
                           'table_line', 'in_table']) + '\n')
        for r in out_rows:
            f.write('\t'.join(r) + '\n')
    print('wrote %d rows to %s' % (len(out_rows), a.out))


if __name__ == '__main__':
    main()
