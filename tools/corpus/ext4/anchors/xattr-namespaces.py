#!/usr/bin/env python3
"""Anchor list xattr-namespaces for ext4 (replaces xattr_namespaces in extract.py).

Run inside WSL with the corpus venv (libclang) and gcc on PATH:
  wsl -d Ubuntu -- ~/.venvs/corpus/bin/python tools/corpus/ext4/anchors/xattr-namespaces.py \
      [--linux DIR] [--e2fsprogs DIR] [--out catalog/ext4/anchors/xattr-namespaces.tsv]
Source roots default to $CORPUS_SRC/linux/v7.3 and $CORPUS_SRC/e2fsprogs/v1.47.4 (CORPUS_SRC default ~/.cache/corpus-src).

Rows:
  EXT4_XATTR_INDEX_*            macros of fs/ext4/xattr.h (clang preprocessing record)
  handler:EXT4_XATTR_INDEX_*    entries of ext4_xattr_handler_map in fs/ext4/xattr.c (clang AST)
  EXT4_*XATTR*_NAME* etc.       name macros in xattr.h, ext4.h, inline.c, crypto.c
Self-checks (any mismatch exits 1):
  macros   : clang record vs `gcc -dM -E` (name set and value text) vs count of `#define <name>` lines in the file text
  handlers : AST designated-initialiser count vs lexical `[INDEX] = &name` token scan of the same declaration,
             with the conditional (#ifdef) branches enabled; every index name must be a macro found above
"""
import argparse, os, re, subprocess, sys, tempfile
import clang.cindex as ci

HEADERS = ['fs/ext4/xattr.h']
NAME_FILES = ['fs/ext4/ext4.h', 'fs/ext4/xattr.h', 'fs/ext4/inline.c', 'fs/ext4/crypto.c']
INDEX_RX = re.compile(r'EXT4_XATTR_INDEX_\w+')
NAME_RX = re.compile(r'EXT4_\w*XATTR\w*_NAME\w*|EXT4_\w+_ATTR_NAME|EXT4_\w*CONTEXT\w*')
MAP_VAR = 'ext4_xattr_handler_map'
MAP_FILE = 'fs/ext4/xattr.c'
CONFIGS = ['CONFIG_EXT4_FS_POSIX_ACL', 'CONFIG_EXT4_FS_SECURITY']

fails = []


def check(ok, msg):
    print(('PASS ' if ok else 'FAIL ') + msg, file=sys.stderr)
    if not ok:
        fails.append(msg)


def die(msg):
    print('error: ' + msg, file=sys.stderr)
    sys.exit(1)


def cargs(L, extra=()):
    return ['-x', 'c', '-nostdinc', '-I' + L + '/include', '-I' + L + '/arch/x86/include',
            '-I' + L + '/arch/x86/include/generated', '-I' + L + '/include/generated',
            '-I' + L + '/fs/ext4', '-D__KERNEL__', *extra]


def clang_macros(L, rel):
    """name -> (value text, line, end-of-define column) from clang's preprocessing record, main file only."""
    path = os.path.join(L, rel)
    idx = ci.Index.create()
    tu = idx.parse(path, args=cargs(L), options=ci.TranslationUnit.PARSE_DETAILED_PROCESSING_RECORD)
    out = {}
    for c in tu.cursor.get_children():
        if c.kind == ci.CursorKind.MACRO_DEFINITION and c.location.file and \
                os.path.samefile(c.location.file.name, path):
            toks = list(c.get_tokens())[1:]
            if toks and toks[0].spelling == '(' and toks[0].extent.start.column == c.extent.start.column + len(c.spelling):
                continue  # function-like
            out[c.spelling] = (' '.join(t.spelling for t in toks), c.location.line, c.extent.end.line)
    return out


def gcc_macros(L, rel):
    """name -> value text from `gcc -dM -E`; includes that cannot be resolved are tolerated with -fsyntax-only stubs."""
    p = subprocess.run(['gcc', '-dM', '-E'] + cargs(L) + [os.path.join(L, rel)], capture_output=True, text=True)
    out = {}
    for line in p.stdout.splitlines():
        m = re.match(r'#define (\w+)(\(.*?\))? ?(.*)$', line)
        if m and not m.group(2):
            out[m.group(1)] = m.group(3)
    return out, p.returncode, p.stderr


def macro_rows(L, rel, rx, log_prefix):
    path = os.path.join(L, rel)
    if not os.path.isfile(path):
        die('file not found: ' + path)
    cm = {k: v for k, v in clang_macros(L, rel).items() if rx.fullmatch(k)}
    text_lines = open(path, encoding='utf-8', errors='replace').read().split('\n')
    # independent count 1: `#define <name>` lines in the file text
    txt = {}
    for i, line in enumerate(text_lines, 1):
        m = re.match(r'\s*#\s*define\s+(\w+)', line)
        if m and rx.fullmatch(m.group(1)):
            txt[m.group(1)] = i
    check(set(cm) == set(txt), f'{log_prefix} {rel}: clang macros {len(cm)} == #define lines {len(txt)}')
    if set(cm) != set(txt):
        print('  only clang:', sorted(set(cm) - set(txt)), 'only text:', sorted(set(txt) - set(cm)), file=sys.stderr)
    # independent count 2: gcc -dM -E
    gm, rc, err = gcc_macros(L, rel)
    if rc != 0:
        print(f'  note: gcc -dM -E {rel} exited {rc}: {err.strip().splitlines()[:1]}', file=sys.stderr)
        # gcc cannot resolve the kernel include tree for this file: preprocess a copy with its #include lines removed
        with tempfile.NamedTemporaryFile('w', suffix='.h', delete=False) as t:
            t.write('\n'.join('' if re.match(r'\s*#\s*include', l) else l for l in text_lines))
        p = subprocess.run(['gcc', '-dM', '-E', '-x', 'c', t.name], capture_output=True, text=True)
        os.unlink(t.name)
        gm = {}
        for line in p.stdout.splitlines():
            m = re.match(r'#define (\w+)(\(.*?\))? ?(.*)$', line)
            if m and not m.group(2):
                gm[m.group(1)] = m.group(3)
    gsel = {k: v for k, v in gm.items() if rx.fullmatch(k)}
    check(set(gsel) == set(cm), f'{log_prefix} {rel}: clang {len(cm)} == gcc -dM -E {len(gsel)}')
    bad = [k for k in cm if k in gsel and gsel[k].strip() != cm[k][0].replace(' ', '').replace('"c"', '"c"') and
           gsel[k].replace(' ', '') != cm[k][0].replace(' ', '')]
    check(not bad, f'{log_prefix} {rel}: values agree between clang and gcc ({len(cm) - len(bad)}/{len(cm)})')
    rows = []
    for name, (val, line, endline) in sorted(cm.items(), key=lambda kv: kv[1][1]):
        src = text_lines[endline - 1]
        cmt = ''
        m = re.search(r'/\*\s*(.*?)\s*\*/', src[src.find(name) + len(name):])
        if m:
            cmt = m.group(1)
        rows.append((name, val.replace(' ', '') if not val.startswith('"') else val, cmt, f'{rel}:{line}'))
    return rows


def handler_rows(L, indexes):
    path = os.path.join(L, MAP_FILE)
    if not os.path.isfile(path):
        die('file not found: ' + path)
    idx = ci.Index.create()
    tu = idx.parse(path, args=cargs(L, ['-D' + c + '=1' for c in CONFIGS]))
    var = None
    for c in tu.cursor.walk_preorder():
        if c.kind == ci.CursorKind.VAR_DECL and c.spelling == MAP_VAR and c.location.file and \
                os.path.samefile(c.location.file.name, path):
            var = c
            break
    if var is None:
        die(f'{MAP_VAR} not found in {path}')
    # AST method: the INIT_LIST_EXPR of the array; each designated initialiser is an expression whose children are
    # the index (INTEGER_LITERAL, spelled as the macro in source) and the value (&handler)
    ast = []
    for il in var.get_children():
        if il.kind != ci.CursorKind.INIT_LIST_EXPR:
            continue
        for d in il.get_children():
            kids = list(d.get_children())
            lit = next((k for k in kids if k.kind == ci.CursorKind.INTEGER_LITERAL), None)
            ref = next((k for k in d.walk_preorder() if k.kind == ci.CursorKind.DECL_REF_EXPR), None)
            if lit is None or ref is None:
                die(f'unexpected initialiser shape at {MAP_FILE}:{d.location.line}')
            # the literal is macro-expanded and has no tokens of its own; the initialiser's own tokens start `[ INDEX ]`
            dt = [t.spelling for t in d.get_tokens()]
            ix = dt[1] if len(dt) > 2 and dt[0] == '[' else None
            ast.append((d.location.line, ix, ref.spelling))
    # token method: lexical `[ INDEX ] = & name` over the declaration extent
    toks = [t.spelling for t in var.get_tokens()]
    lines = [t.location.line for t in var.get_tokens()]
    tokm = []
    for i in range(len(toks) - 5):
        if toks[i] == '[' and toks[i + 2] == ']' and toks[i + 3] == '=' and toks[i + 4] == '&':
            tokm.append((lines[i], toks[i + 1], toks[i + 5]))
    check(len(ast) == len(tokm) and len(tokm) > 0,
          f'handler map {MAP_VAR}: AST designated initialisers {len(ast)} == lexical [INDEX]=&name scan {len(tokm)}')
    check(ast == tokm, 'handler map: AST (line,index,handler) triples == token scan triples')
    rows = []
    for line, ix, h in tokm:
        check(ix in indexes, f'handler map index {ix} is a macro of xattr.h')
        rows.append((f'handler:{ix}', h, 'handler map entry', f'{MAP_FILE}:{line}'))
    return rows


def main():
    ap = argparse.ArgumentParser()
    src = os.environ.get('CORPUS_SRC', os.path.expanduser('~/.cache/corpus-src'))
    ap.add_argument('--linux', default=os.path.join(src, 'linux', 'v7.3'))
    ap.add_argument('--e2fsprogs', default=os.path.join(src, 'e2fsprogs', 'v1.47.4'))
    ap.add_argument('--out', default='catalog/ext4/anchors/xattr-namespaces.tsv')
    a = ap.parse_args()
    if not os.path.isdir(a.linux):
        die('linux root not found: ' + a.linux)
    if not os.path.isdir(a.e2fsprogs):
        die('e2fsprogs root not found: ' + a.e2fsprogs)

    rows = macro_rows(a.linux, 'fs/ext4/xattr.h', INDEX_RX, 'index')
    if not rows:
        die('no EXT4_XATTR_INDEX_ macros found')
    handlers = handler_rows(a.linux, {r[0] for r in rows})
    if not handlers:
        die('no handler map entries found')
    names = []
    for rel in NAME_FILES:
        names += macro_rows(a.linux, rel, NAME_RX, 'names')
    if not names:
        die('no xattr name macros found')
    out = rows + handlers + names
    if fails:
        print(f'{len(fails)} self-check(s) failed; not writing {a.out}', file=sys.stderr)
        sys.exit(1)
    with open(a.out, 'w', encoding='utf-8', newline='\n') as f:
        f.write('item\tvalue\tcomment\tsource\n')
        for r in out:
            f.write('\t'.join(str(c).replace('\t', ' ') for c in r) + '\n')
    print(f'wrote {a.out}: {len(out)} rows (index {len(rows)}, handler {len(handlers)}, names {len(names)})', file=sys.stderr)


if __name__ == '__main__':
    main()
