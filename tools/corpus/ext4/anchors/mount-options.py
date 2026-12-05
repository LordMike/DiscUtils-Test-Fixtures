#!/usr/bin/env python3
"""Anchor list mount-options: ext4_param_specs (fs/ext4/super.c) and mntopt_list (e2fsprogs lib/e2p/mntopts.c).

Run with the libclang venv, e.g. (WSL):  ~/.venvs/corpus/bin/python mount-options.py [--linux DIR] [--e2fsprogs DIR]
The param table is a C initializer of fsparam_*() macro expansions. libclang gives the macro instances (preprocessing
record) and the real lexer tokens of their arguments; the real preprocessor (gcc -E) expands the same text for the
independent count. Exits non-zero on any missing file/table or any self-check mismatch.

At older tags (`--at-tag`): the extractor reads the v7.3 layout, so a tree other than the pin needs an exported copy of the tag
(`git -c core.protectNTFS=false archive <tag> | tar -x -C <dir>` on Windows). With `--at-tag` an item, file or table that the tag
does not have is reported as `ABSENT: ...` on stdout and skipped, self-check mismatches are printed as `NOTE: ...` instead of
failing, and the rows that were found are still written. Without it nothing changes (exit non-zero on any failure).
Kernels before fs_parser (ext4_param_specs) keep options in a `tokens[]` table of fs/ext4/super.c; that form is not read
and is reported as ABSENT.
"""
import argparse, os, re, subprocess, sys, tempfile
from clang import cindex

CK = cindex.CursorKind
TK = cindex.TokenKind
HERE = os.path.dirname(os.path.abspath(__file__))
DEFAULT_OUT = os.path.normpath(os.path.join(HERE, '..', '..', '..', '..', 'catalog', 'ext4', 'anchors', 'mount-options.tsv'))


AT_TAG = False


class Absent(Exception):
    pass


def die(msg, absent=False):
    if absent and AT_TAG:
        raise Absent(msg)
    print('FAIL: ' + msg, file=sys.stderr)
    sys.exit(1)


def need(path):
    if not os.path.isfile(path):
        die('file not found: ' + path, absent=True)
    return path


def tokens_of(path, extra=()):
    tu = cindex.Index.create().parse(path, args=['-x', 'c', '-nostdinc', *extra],
                                     options=cindex.TranslationUnit.PARSE_DETAILED_PROCESSING_RECORD
                                     | cindex.TranslationUnit.PARSE_SKIP_FUNCTION_BODIES)
    return tu, list(tu.get_tokens(extent=tu.cursor.extent))


def find_braced(toks, name):
    """Token index range [open, close] of the `{ ... }` initializer of the array `name[] = {`."""
    for i in range(len(toks) - 4):
        if (toks[i].spelling == name and toks[i + 1].spelling == '[' and toks[i + 2].spelling == ']'
                and toks[i + 3].spelling == '=' and toks[i + 4].spelling == '{'):
            depth = 0
            for j in range(i + 4, len(toks)):
                if toks[j].spelling == '{':
                    depth += 1
                elif toks[j].spelling == '}':
                    depth -= 1
                    if depth == 0:
                        return i + 4, j
    die('initializer of %s not found' % name, absent=True)


def split_args(toks):
    """Split tokens of a macro call `name ( a , b , c )` into top-level argument token lists."""
    assert toks[1].spelling == '(' and toks[-1].spelling == ')'
    args, cur, depth = [], [], 0
    for t in toks[2:-1]:
        s = t.spelling
        if s in '([{' and t.kind == TK.PUNCTUATION:
            depth += 1
        elif s in ')]}' and t.kind == TK.PUNCTUATION:
            depth -= 1
        if s == ',' and depth == 0 and t.kind == TK.PUNCTUATION:
            args.append(cur); cur = []
        else:
            cur.append(t)
    args.append(cur)
    return args


def param_table(linux):
    sup = need(os.path.join(linux, 'fs/ext4/super.c'))
    hdr = need(os.path.join(linux, 'include/linux/fs_parser.h'))
    _, toks = tokens_of(sup)
    a, b = find_braced(toks, 'ext4_param_specs')
    first, last = toks[a].location.line, toks[b].location.line
    lines = open(sup, encoding='utf-8', errors='replace').read().replace('\r\n', '\n').split('\n')
    region = lines[first - 1:last]
    # conditionals inside the table: enable every CONFIG_ symbol they test so all entries are visible
    cfgs = sorted({m for l in region if re.match(r'\s*#\s*(if|ifdef|elif)\b', l) for m in re.findall(r'CONFIG_\w+', l)})
    # fs_parser.h macro block: the real header text from __fsparam to the end (the header's own includes are not needed)
    hl = open(hdr, encoding='utf-8', errors='replace').read().replace('\r\n', '\n').split('\n')
    start = next(i for i, l in enumerate(hl) if l.startswith('#define __fsparam'))
    macro_block = '\n'.join(hl[start:]).replace('#endif /* _LINUX_FS_PARSER_H */', '')
    hdr_macros = set(re.findall(r'^#define\s+(fsparam_\w+)', macro_block, re.M))
    head = macro_block + '\nstatic const struct fs_parameter_spec ext4_param_specs[] = {\n'
    delta = first - head.count('\n')   # synthetic line + delta = line in super.c (region[0] is the declaration line)
    src = head + '\n'.join(region[1:]) + '\n'
    cdefs = ['-D%s=1' % c for c in cfgs]
    with tempfile.TemporaryDirectory() as d:
        p = os.path.join(d, 'table.c')
        open(p, 'w').write(src)
        tu, ttoks = tokens_of(p, cdefs)
        insts = [c for c in tu.cursor.walk_preorder()
                 if c.kind == CK.MACRO_INSTANTIATION and c.spelling in hdr_macros and c.location.line >= 1
                 and c.location.file and c.location.file.name == p]
        rows = []
        for c in insts:
            ct = list(tu.get_tokens(extent=c.extent))
            args = split_args(ct)
            name_toks = [t for t in args[0] if t.kind == TK.LITERAL]
            if len(args[0]) != len(name_toks) or not name_toks:
                die('non-literal option name at line %d' % c.location.line)
            name = ''.join(t.spelling.strip('"') for t in name_toks)
            tok = args[1][0].spelling
            extra = ''.join(t.spelling for t in args[2]) if len(args) > 2 else ''
            rows.append((c.spelling[len('fsparam_'):], name, tok, extra, c.location.line + delta))
        # independent count: real preprocessor expansion, count of `.name =` designators
        e = subprocess.run(['gcc', '-E', '-P', '-x', 'c', *cdefs, p], capture_output=True, text=True)
        if e.returncode:
            die('gcc -E failed: ' + e.stderr[:300])
        expanded_names = re.findall(r'\.name\s*=\s*((?:"[^"]*"\s*)+),', e.stdout)
        # second independent count: any `fsparam_x (` call in the raw region text with comments removed
        raw = re.sub(r'/\*.*?\*/', '', '\n'.join(region), flags=re.S)
        raw_calls = re.findall(r'\bfsparam_\w+\s*\(', raw)
    return rows, expanded_names, raw_calls, cfgs, last - first + 1


def mntopts(e2):
    path = need(os.path.join(e2, 'lib/e2p/mntopts.c'))
    tu, toks = tokens_of(path)
    a, b = find_braced(toks, 'mntopt_list')
    rows = []
    inner = toks[a + 1:b]
    k = 0
    while k < len(inner):
        if inner[k].spelling == '{':
            m = k
            while inner[m].spelling != '}':
                m += 1
            items = [t for t in inner[k + 1:m] if t.spelling != ',']
            rows.append(items)
            k = m
        k += 1
    out = []
    for items in rows:
        if items[0].spelling == '0':
            continue  # { 0, 0 } terminator
        out.append((items[0].spelling, items[1].spelling.strip('"'), items[0].location.line))
    # independent count: entries of the form `{ NAME, "str" }` located by the raw text
    txt = open(path, encoding='utf-8', errors='replace').read()
    body = txt[txt.index('mntopt_list[]'):]
    body = body[:body.index('};')]
    raw = re.findall(r'^\s*\{\s*\w+\s*,\s*"[^"]*"\s*\}', body, re.M)
    return out, raw


def main():
    src = os.environ.get('CORPUS_SRC', os.path.expanduser('~/.cache/corpus-src'))
    ap = argparse.ArgumentParser()
    ap.add_argument('--linux', default=os.path.join(src, 'linux', 'v7.3'))
    ap.add_argument('--e2fsprogs', default=os.path.join(src, 'e2fsprogs', 'v1.47.4'))
    ap.add_argument('--out', default=DEFAULT_OUT)
    ap.add_argument('--at-tag', action='store_true', help='report absent files/tables and failed self-checks instead of exiting; still write rows')
    a = ap.parse_args()
    global AT_TAG
    AT_TAG = a.at_tag

    try:
        rows, exp, raw_calls, cfgs, _ = param_table(a.linux)
    except Absent as e:
        print('ABSENT: ext4_param_specs: %s' % e)
        rows, exp, raw_calls, cfgs = [], [], [], []
    else:
        print('param table: %d fsparam entries (libclang macro instances), %d `.name =` in gcc -E output, %d raw fsparam_ calls; '
              'conditionals enabled: %s' % (len(rows), len(exp), len(raw_calls), ', '.join(cfgs) or 'none'))
        if not (len(rows) == len(exp) == len(raw_calls)) or not rows:
            if a.at_tag:
                print('NOTE: param table count mismatch')
            else:
                die('param table count mismatch')
        exp_names = [re.sub(r'"\s*"', '', x).strip('"') for x in exp]
        if exp_names != [r[1] for r in rows]:
            if a.at_tag:
                print('NOTE: option names differ between libclang and preprocessor output')
            else:
                die('option names differ between libclang and preprocessor output')

    try:
        d, draw = mntopts(a.e2fsprogs)
    except Absent as e:
        print('ABSENT: mntopt_list: %s' % e)
        d, draw = [], []
    else:
        print('mntopt_list: %d entries (libclang tokens), %d by raw-text count' % (len(d), len(draw)))
        if len(d) != len(draw) or not d:
            if a.at_tag:
                print('NOTE: mntopt_list count mismatch')
            else:
                die('mntopt_list count mismatch')

    out = [('item', 'kind', 'param_type', 'token', 'source')]
    seen = set()
    for typ, name, tok, extra, line in rows:
        key = 'mount:' + name
        if key in seen:   # the source declares the option twice (flag and u32 forms); keep both rows, as the existing list does
            print('note: option %r declared more than once in ext4_param_specs (kept, same item key)' % name)
        seen.add(key)
        out.append((key, 'mount', typ, tok, 'fs/ext4/super.c:%d' % line))
    for tok, name, line in d:
        out.append(('defm:' + name, 's_default_mount_opts', 'flag', tok, 'e2fsprogs:lib/e2p/mntopts.c:%d' % line))
    with open(a.out, 'w', newline='\n') as f:
        for r in out:
            f.write('\t'.join(r) + '\n')
    print('self-check passed; wrote %d rows to %s' % (len(out) - 1, a.out))


if __name__ == '__main__':
    main()
