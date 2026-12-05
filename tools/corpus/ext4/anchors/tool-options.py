#!/usr/bin/env python3
"""Anchor list tool-options: mke2fs/tune2fs getopt letters, -E tokens, tune2fs -Q tokens.

Run with libclang (WSL venv): ~/.venvs/corpus/bin/python tool-options.py [--e2fsprogs DIR] [--out FILE]
Items come from the C AST (string-literal argument of getopt / initializer of optstring, and the string
literals compared against `token` in the option-handler functions). Self-check: the same lists derived
independently from the man pages misc/mke2fs.8.in and misc/tune2fs.8.in; differences are printed and
written to the log (they do not fail the run, they are reported).

At older tags (`--at-tag`): the extractor reads the v7.3 layout, so a tree other than the pin needs an exported copy of the tag
(`git -c core.protectNTFS=false archive <tag> | tar -x -C <dir>` on Windows). With `--at-tag` an item, file or table that the tag
does not have is reported as `ABSENT: ...` on stdout and skipped, self-check mismatches are printed as `NOTE: ...` instead of
failing, and the rows that were found are still written. Without it nothing changes (exit non-zero on any failure).
With `--at-tag` the tune2fs -Q handler is also looked up as `parse_quota_opts` (the name before `option_handle_function`)
and the file is parsed with `-DCONFIG_QUOTA`, which older tags need to see the quota tokens; without it neither applies.
"""
import argparse, os, re, sys, tempfile
from clang import cindex as ci

TOOLS = {
    'mke2fs': dict(rel='misc/mke2fs.c', man='misc/mke2fs.8.in',
                   handlers={'parse_extended_opts': 'E'}),
    'tune2fs': dict(rel='misc/tune2fs.c', man='misc/tune2fs.8.in',
                    handlers={'parse_extended_opts': 'E', 'option_handle_function': 'Q'}),
}


def literal(cur):
    """String value of a literal expression under cur (first STRING_LITERAL found)."""
    for c in cur.walk_preorder():
        if c.kind == ci.CursorKind.STRING_LITERAL:
            return c.spelling[1:-1].encode().decode('unicode_escape')
    return None


AT_TAG_HANDLERS = {'tune2fs': {'parse_quota_opts': 'Q'}}   # optional handlers, tried only with --at-tag


def parse(path, e2dir, tmp, at_tag=False):
    idx = ci.Index.create()
    args = ['-fsyntax-only', '-ferror-limit=0', '-DHAVE_CONFIG_H'] + (['-DCONFIG_QUOTA'] if at_tag else []) + ['-I' + tmp, '-I' + os.path.join(e2dir, 'lib'),
            '-I' + os.path.join(e2dir, 'misc'), '-I' + e2dir]
    tu = idx.parse(path, args=args, options=ci.TranslationUnit.PARSE_DETAILED_PROCESSING_RECORD)
    return tu


def from_ast(tool, e2dir, tmp, at_tag=False, absent=None):
    cfg = dict(TOOLS[tool])
    handlers = dict(cfg['handlers'])
    optional = set()
    if at_tag:
        for k, v in AT_TAG_HANDLERS.get(tool, {}).items():
            handlers[k] = v
            optional.add(k)
    cfg['handlers'] = handlers
    cfg['found'] = set()
    path = os.path.join(e2dir, cfg['rel'])
    tu = parse(path, e2dir, tmp, at_tag)
    getopt_strs, tokens = [], []
    for cur in tu.cursor.walk_preorder():
        if not cur.location.file or os.path.abspath(cur.location.file.name) != os.path.abspath(path):
            continue
        # getopt(argc, argv, "<string>") or getopt(argc, argv, optstring) with char optstring[] = "<string>"
        if cur.kind == ci.CursorKind.VAR_DECL and cur.spelling == 'optstring':
            s = literal(cur)
            if s:
                getopt_strs.append((s, cur.location.line))
        if cur.kind == ci.CursorKind.CALL_EXPR and cur.spelling == 'getopt':
            args = list(cur.get_arguments())
            if len(args) == 3 and args[2].kind != ci.CursorKind.DECL_REF_EXPR and not any(
                    c.kind == ci.CursorKind.DECL_REF_EXPR and c.spelling == 'optstring' for c in args[2].walk_preorder()):
                s = literal(args[2])
                if s:
                    getopt_strs.append((s, cur.location.line))
    # token comparisons inside handler functions
    for fn in tu.cursor.get_children():
        if fn.kind == ci.CursorKind.FUNCTION_DECL and fn.spelling in cfg['handlers'] and fn.is_definition():
            if os.path.abspath(fn.location.file.name) != os.path.abspath(path):
                continue
            for c in fn.walk_preorder():
                if c.kind == ci.CursorKind.CALL_EXPR and c.spelling in ('strcmp', 'strncmp'):
                    a = list(c.get_arguments())
                    if len(a) >= 2 and any(x.kind == ci.CursorKind.DECL_REF_EXPR and x.spelling == 'token'
                                           for x in a[0].walk_preorder()):
                        s = literal(a[1])
                        if s is not None:
                            tokens.append((cfg['handlers'][fn.spelling], s, c.location.line))
            cfg.setdefault('found', set()).add(fn.spelling)
    missing = set(cfg['handlers']) - cfg.get('found', set())
    if at_tag:
        for m in sorted(missing):
            absent.append(f'{tool}: handler function {m} (not required at a tag)')
        if len(getopt_strs) != 1:
            absent.append(f'{tool}: expected exactly one getopt option string, found {getopt_strs}')
        return (getopt_strs[0] if getopt_strs else ('', 0)), tokens
    if missing:
        sys.exit(f'{tool}: handler function(s) not found: {sorted(missing)}')
    if len(getopt_strs) != 1:
        sys.exit(f'{tool}: expected exactly one getopt option string, found {getopt_strs}')
    return getopt_strs[0], tokens


def from_man(tool, e2dir):
    """Option letters and -E/-Q token names listed in the man page (OPTIONS section)."""
    lines = open(os.path.join(e2dir, TOOLS[tool]['man']), encoding='utf-8').read().split('\n')
    start = next((i for i, l in enumerate(lines) if l.startswith('.SH OPTIONS')), None)
    if start is None:
        return set(), set()
    end = next((i for i in range(start + 1, len(lines)) if lines[i].startswith('.SH ')), len(lines))
    opts, toks = set(), set()
    cur = None
    i = start + 1
    while i < end:
        if lines[i].startswith('.TP') and i + 1 < end:
            h = lines[i + 1]
            m = re.match(r'\.(?:B|BI|BR|I)\s+(.*)$', h)
            if m:
                body = m.group(1).strip().strip('"')
                mo = re.match(r'\\-(\w)\b', body)
                if mo:
                    cur = mo.group(1)
                    opts.add(cur)
                elif cur in ('E', 'Q'):
                    name = re.split(r'[=\s"\[\\]', body)[0].replace('\\-', '-').replace('\\fR', '')
                    if name:
                        toks.add((cur, name))
            i += 2
            continue
        i += 1
    return opts, toks


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--e2fsprogs')
    ap.add_argument('--out')
    ap.add_argument('--at-tag', action='store_true', help='report absent files/handlers and failed self-checks instead of exiting; still write rows')
    a = ap.parse_args()
    src = os.environ.get('CORPUS_SRC', os.path.expanduser('~/.cache/corpus-src'))
    e2 = a.e2fsprogs or os.path.join(src, 'e2fsprogs', 'v1.47.4')
    here = os.path.dirname(os.path.abspath(__file__))
    out = a.out or os.path.normpath(os.path.join(here, '..', '..', '..', '..', 'catalog', 'ext4', 'anchors', 'tool-options.tsv'))
    absent = []
    tools = {}
    for name, t in TOOLS.items():
        ok = True
        for f in (t['rel'], t['man']):
            if not os.path.exists(os.path.join(e2, f)):
                if not a.at_tag:
                    sys.exit(f'not found: {f}')
                absent.append(f'{name}: file {f}')
                ok = ok and f != t['rel']
        if ok:
            tools[name] = t
    rows, report, fail = [], [], False
    with tempfile.TemporaryDirectory() as tmp:
        open(os.path.join(tmp, 'config.h'), 'w').close()
        for tool, cfg in tools.items():
            (optstr, gl), tokens = from_ast(tool, e2, tmp, a.at_tag, absent)
            letters = []
            for i, ch in enumerate(optstr):
                if ch == ':':
                    continue
                arg = 'arg' if optstr[i + 1:i + 2] == ':' else 'flag'
                letters.append(ch)
                rows.append((f'{tool}:-{ch}', tool, 'getopt', arg, f'e2fsprogs:{cfg["rel"]}:{gl}'))
            seen = set()
            for opt, tok, line in tokens:
                item = f'{tool}:-{opt} {tok}'
                if item in seen:
                    continue
                seen.add(item)
                rows.append((item, tool, 'extended' if opt == 'E' else 'quota', '', f'e2fsprogs:{cfg["rel"]}:{line}'))
            # self-check 1: independent regex count of token comparisons in the handler text (line ranges of AST fns unused)
            text = open(os.path.join(e2, cfg['rel']), encoding='utf-8').read()
            n_regex = len(re.findall(r'\bstr(?:n)?cmp\s*\(\s*token\s*,\s*"', text))
            n_ast = len(tokens)
            report.append(f'{tool}: getopt letters={len(letters)} ; token comparisons AST={n_ast} regex-over-file={n_regex}')
            if n_ast != n_regex:
                report.append(f'  FAIL: AST token count != regex count for {tool}')
                fail = True
            # self-check 2: man pages
            mopts, mtoks = from_man(tool, e2)
            code_opts = set(letters)
            code_toks = {(o, t.lstrip('^')) for o, t, _ in tokens} | set()
            code_toks_all = {(o, t) for o, t, _ in tokens}
            report.append(f'{tool}: options in code not in man page: {sorted(code_opts - mopts)}')
            report.append(f'{tool}: options in man page not in code: {sorted(mopts - code_opts)}')
            ct = {(o, t.lstrip('^')) for o, t, _ in tokens}
            ct |= {(o, t) for o, t, _ in tokens}
            mt = mtoks | {(o, t.lstrip('^')) for o, t in mtoks}
            report.append(f'{tool}: tokens in code not in man page: {sorted(x for x in code_toks_all if x not in mt)}')
            report.append(f'{tool}: tokens in man page not in code: {sorted(x for x in mtoks if x not in ct)}')
    with open(out, 'w', encoding='utf-8', newline='\n') as f:
        f.write('item\ttool\tkind\targ\tsource\n')
        for r in rows:
            f.write('\t'.join(r) + '\n')
    print('\n'.join(report))
    for x in absent:
        print('ABSENT: ' + x)
    print(f'wrote {len(rows)} rows to {out}')
    sys.exit(1 if fail and not a.at_tag else 0)


if __name__ == '__main__':
    main()
