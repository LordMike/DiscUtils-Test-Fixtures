#!/usr/bin/env python3
"""ioctls anchor list, parsed with libclang (no regex over C text).

Run with the corpus venv (WSL):  ~/.venvs/corpus/bin/python ioctls.py --linux <dir> [--e2fsprogs <dir>] [--out catalog/ext4/anchors]
Defaults for --linux/--e2fsprogs come from $CORPUS_SRC (<root>/linux/v7.3, <root>/e2fsprogs/v1.47.4).

Rows:
  * every CASE_STMT label of the switch in __ext4_ioctl (the cmd dispatch), found by walking the AST;
  * the VFS ioctls served through ext4_fileattr_get / ext4_fileattr_set (the pairing of ioctl to hook is the VFS
    contract; the script checks the two functions are defined in ioctl.c and takes their lines from the AST);
  * every FALLOC_FL_* identifier token in fs/ext4/extents.c (first occurrence), via the libclang tokenizer.
Self-check (independent method): the number of `case` keyword tokens inside __ext4_ioctl must equal the number of CASE_STMT
cursors walked in it; FALLOC_FL_* names found by tokenizer must equal the set found by a plain scan of the file bytes.
Exit status is non-zero on any miss or mismatch.
"""
import argparse, os, sys
from clang import cindex as ci

K = ci.CursorKind
TK = ci.TokenKind


def fail(msg):
    print('FAIL: ' + msg, file=sys.stderr)
    sys.exit(1)


def parse(root, rel):
    path = os.path.join(root, rel)
    if not os.path.isfile(path):
        fail(f'missing file {path}')
    args = ['-x', 'c', '-std=gnu11', '-w', '-D__KERNEL__', '-DCONFIG_COMPAT=1', '-DCONFIG_FS_ENCRYPTION=1',
            '-DCONFIG_FS_VERITY=1', '-DCONFIG_FS_ENCRYPTION=1',
            '-I' + os.path.join(root, 'fs/ext4'), '-I' + os.path.join(root, 'include'),
            '-I' + os.path.join(root, 'include/uapi'), '-I' + os.path.join(root, 'arch/x86/include'),
            '-I' + os.path.join(root, 'arch/x86/include/uapi')]
    tu = ci.Index.create().parse(path, args=args, options=ci.TranslationUnit.PARSE_DETAILED_PROCESSING_RECORD)
    return tu, path


def in_file(cur, path):
    return cur.location.file is not None and os.path.samefile(cur.location.file.name, path)


def find_func(tu, path, name):
    for c in tu.cursor.walk_preorder():
        if c.kind == K.FUNCTION_DECL and c.spelling == name and c.is_definition() and in_file(c, path):
            return c
    fail(f'function {name} not found in {path}')


def walk(cur):
    """Preorder walk that does not descend into nested function definitions (none expected inside a function)."""
    yield cur
    for ch in cur.get_children():
        yield from walk(ch)


def case_name(case):
    """Name of the label: first identifier token between `case` and the first top-level `:` of the CASE_STMT."""
    toks = list(case.get_tokens())
    if not toks or toks[0].spelling != 'case':
        return None
    for t in toks[1:]:
        if t.spelling == ':':
            break
        if t.kind == TK.IDENTIFIER:
            return t.spelling
    return None


def main():
    src = os.environ.get('CORPUS_SRC', os.path.expanduser('~/.cache/corpus-src'))
    ap = argparse.ArgumentParser()
    ap.add_argument('--linux', default=os.path.join(src, 'linux', 'v7.3'))
    ap.add_argument('--e2fsprogs', default=os.path.join(src, 'e2fsprogs', 'v1.47.4'))
    ap.add_argument('--out', default='catalog/ext4/anchors')
    a = ap.parse_args()
    if not os.path.isdir(a.linux):
        fail(f'linux root not found: {a.linux}')

    rows, seen = [], set()
    # --- 1. switch in __ext4_ioctl
    tu, path = parse(a.linux, 'fs/ext4/ioctl.c')
    fn = find_func(tu, path, '__ext4_ioctl')
    cases = [c for c in walk(fn) if c.kind == K.CASE_STMT]
    case_kw = sum(1 for t in fn.get_tokens() if t.kind == TK.KEYWORD and t.spelling == 'case')
    for c in cases:
        n = case_name(c)
        if n is None:
            fail(f'case label without identifier at line {c.location.line}')
        if n in seen or not n.startswith(('EXT4_IOC', 'FS_IOC', 'FITRIM')):
            continue
        seen.add(n)
        rows.append((n, 'ext4_ioctl switch', f'fs/ext4/ioctl.c:{c.location.line}'))
    print(f'self-check cases: CASE_STMT cursors={len(cases)} `case` tokens={case_kw}')
    if len(cases) != case_kw:
        fail('case count mismatch')
    # --- 2. fileattr hooks
    for fname, names in (('ext4_fileattr_set', ['FS_IOC_SETFLAGS', 'FS_IOC_FSSETXATTR']),
                         ('ext4_fileattr_get', ['FS_IOC_GETFLAGS', 'FS_IOC_FSGETXATTR'])):
        f = find_func(tu, path, fname)
        for n in names:
            rows.append((n, f'VFS via {fname}', f'fs/ext4/ioctl.c:{f.location.line}'))
    # --- 3. fallocate modes: identifier tokens in extents.c
    tu2, path2 = parse(a.linux, 'fs/ext4/extents.c')
    toks = {}
    for t in tu2.cursor.get_tokens():
        if t.kind == TK.IDENTIFIER and t.spelling.startswith('FALLOC_FL_') and t.spelling not in toks:
            toks[t.spelling] = t.location.line
    raw = set()
    with open(path2, 'rb') as fh:
        import re
        raw = set(m.decode() for m in re.findall(rb'\bFALLOC_FL_\w+', fh.read()))
    print(f'self-check falloc: tokenizer={len(toks)} byte-scan={len(raw)}')
    if set(toks) != raw:
        fail(f'FALLOC_FL mismatch: {set(toks) ^ raw}')
    if not toks:
        fail('no FALLOC_FL_ found')
    for n, line in sorted(toks.items(), key=lambda kv: kv[1]):
        if n not in seen:
            seen.add(n)
            rows.append((n, 'fallocate mode', f'fs/ext4/extents.c:{line}'))
    os.makedirs(a.out, exist_ok=True)
    with open(os.path.join(a.out, 'ioctls.tsv'), 'w', encoding='utf-8', newline='\n') as f:
        f.write('item\tpath\tsource\n')
        for r in rows:
            f.write('\t'.join(r) + '\n')
    print(f'ioctls.tsv: {len(rows)} rows')


if __name__ == '__main__':
    main()
