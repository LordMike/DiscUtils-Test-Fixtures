#!/usr/bin/env python3
"""Extract the ext4 feature flag anchor list (corpus-discover step 2).

Run:   python -I feature_flags.py [--src-root DIR] [--linux-tag TAG] [--e2fsprogs-tag TAG] --out feature-flags.tsv
Needs: Python 3 with the `clang` package (libclang bindings); git on PATH only for tags that are not
       checked out under <src-root>/<name>/<tag> (then `git show <tag>:<path>` from any checkout of that source).
       --src-root defaults to $CORPUS_SRC, else ~/.cache/corpus-src.

Sources read (one file each, narrowed by path before parsing):
  linux      fs/ext4/ext4.h            EXT4_FEATURE_{COMPAT,RO_COMPAT,INCOMPAT}_*  and the *_FEATURE_*_SUPP masks
  e2fsprogs  lib/ext2fs/ext2_fs.h      EXT[234]_FEATURE_*_*                        and the *_FEATURE_*_SUPP masks
  e2fsprogs  lib/e2p/feature.c         feature_list[] and jrnl_feature_list[] name tables
  e2fsprogs  lib/ext2fs/ext2fs.h       EXT2_LIB_FEATURE_*_SUPP library masks
  e2fsprogs  lib/ext2fs/kernel-jbd.h   JBD2_FEATURE_* (self-check only)

Rows: group compat | ro_compat | incompat (flag bits), e2p-name (user-visible name -> flag), supp-mask (mask -> flags),
e2p-jrnl-name (journal feature name -> JBD2 flag), lib-supp-mask (EXT2_LIB_FEATURE_*_SUPP -> flags).
`how` is `parsed` for rows read from libclang's macro records / token stream. The self-check counts the same
items a second way (plain regex over the source text) and the script exits non-zero on any mismatch, a missing
file, a parse failure (anything but a not-found #include, which cannot be resolved without the full tree) or
a timeout (60 s per file, 600 s in total).
"""
import argparse, multiprocessing, os, re, subprocess, sys, time

PER_FILE_S, TOTAL_S = 60, 600
FLAG_RE = re.compile(r'^(EXT[234])_FEATURE_(RO_COMPAT|COMPAT|INCOMPAT)_([A-Z0-9_]+)$')
LIBSUPP_RE = re.compile(r'^EXT2_LIB_FEATURE_(RO_COMPAT|COMPAT|INCOMPAT)_SUPP$')
CLASS_GROUP = {'COMPAT': 'compat', 'RO_COMPAT': 'ro_compat', 'INCOMPAT': 'incompat'}


class Fail(Exception):
    pass


def fail(msg):
    print('feature_flags.py: ERROR: ' + msg, file=sys.stderr)
    sys.exit(1)


# ---- source access -------------------------------------------------------------------------------------------
def read_source(root, name, tag, path):
    """Return (text, label_path). Tree at <root>/<name>/<tag> if present, else git show from any checkout."""
    base = os.path.join(root, name)
    tree = os.path.join(base, tag)
    if os.path.isdir(tree):
        p = os.path.join(tree, path)
        if not os.path.isfile(p):
            raise Fail('missing expected file %s:%s (tree %s)' % (name, path, tree))
        with open(p, 'rb') as f:
            return f.read().decode('utf-8', 'replace'), p
    if os.path.isdir(base):
        for d in sorted(os.listdir(base)):
            if os.path.exists(os.path.join(base, d, '.git')):
                r = subprocess.run(['git', '-C', os.path.join(base, d), 'show', '%s:%s' % (tag, path)],
                                   capture_output=True)
                if r.returncode != 0:
                    raise Fail('git show %s:%s failed in %s: %s' % (tag, path, d, r.stderr.decode('utf-8', 'replace').strip()))
                return r.stdout.decode('utf-8', 'replace'), os.path.join(base, d, '<%s>' % tag, path)
    raise Fail('no source tree or git checkout for %s under %s' % (name, root))


# ---- libclang worker (runs in a subprocess so it can be timed out) --------------------------------------------
def parse_worker(label, text, want_vars):
    import clang.cindex as ci
    from clang.cindex import TranslationUnit as T, CursorKind as K
    idx = ci.Index.create()
    tu = idx.parse(label, args=['-x', 'c', '-nostdinc', '-w', '-ferror-limit=0'], unsaved_files=[(label, text)],
                   options=T.PARSE_DETAILED_PROCESSING_RECORD | T.PARSE_SKIP_FUNCTION_BODIES)
    bad = [d.spelling for d in tu.diagnostics if d.severity >= 3 and 'file not found' not in d.spelling]
    if bad:
        return {'error': 'parse diagnostics: ' + '; '.join(bad[:3])}
    norm = lambda s: os.path.normcase(os.path.abspath(s))
    out = {'macros': [], 'vars': {}}
    for c in tu.cursor.get_children():
        if c.location.file is None or norm(c.location.file.name) != norm(label):
            continue
        if c.kind == K.MACRO_DEFINITION and 'FEATURE' in c.spelling:
            toks = [t.spelling for t in c.get_tokens()]
            out['macros'].append((c.spelling, toks, c.location.line))
    if want_vars:
        # The declaration's own extent stops before the initialiser when an unresolved #include leaves its
        # element type incomplete, so read the token stream of the file and cut `<var> [ ] = { ... }` out of it.
        toks = [(t.spelling, t.location.line) for t in tu.get_tokens(extent=tu.cursor.extent)
                if t.location.file is not None and norm(t.location.file.name) == norm(label)]
        names = [t[0] for t in toks]
        for i in range(len(names) - 3):
            if names[i] in want_vars and names[i + 1:i + 4] == ['[', ']', '=']:
                want_var = names[i]
                depth, j = 0, i + 3
                while True:
                    j += 1
                    if j >= len(toks):
                        return {'error': 'unterminated initialiser of ' + want_var}
                    if names[j] == '{':
                        depth += 1
                    elif names[j] == '}':
                        depth -= 1
                        if depth == 0:
                            break
                out['vars'][want_var] = toks[i + 3:j + 1]
    return out


def run_parse(pool, label, text, want_vars, deadline):
    t0 = time.time()
    left = deadline - t0
    if left <= 0:
        raise Fail('total time limit of %d s exceeded' % TOTAL_S)
    r = pool.apply_async(parse_worker, (label, text, want_vars))
    try:
        res = r.get(timeout=min(PER_FILE_S, left))
    except multiprocessing.TimeoutError:
        raise Fail('parse of %s exceeded the time limit' % label)
    if 'error' in res:
        raise Fail('%s: %s' % (label, res['error']))
    return res


# ---- extraction ----------------------------------------------------------------------------------------------
def line_comment(text_lines, line):
    m = re.search(r'/\*\s*(.*?)\s*\*/', text_lines[line - 1])
    return m.group(1) if m else ''


def flags_and_masks(src, macros, text, path, group_of_flags=True):
    lines = text.split('\n')
    flags, masks = [], []
    for name, toks, line in macros:
        body = toks[1:]
        lm = LIBSUPP_RE.match(name)
        if lm:
            ids = [t for t in body if FLAG_RE.match(t) or t.startswith('EXT4_LIB_')]
            if not ids:
                raise Fail('mask %s has no flags in %s' % (name, ' '.join(body)))
            masks.append((name, 'lib-supp-mask', '|'.join(ids), '%s:%s:%d' % (src, path, line), 'parsed',
                          'class ' + CLASS_GROUP[lm.group(1)]))
            continue
        m = FLAG_RE.match(name)
        if m and m.group(3) not in ('SUPP',) and not m.group(3).endswith('FUNCS'):
            if len(body) == 1 and re.match(r'^0[xX][0-9A-Fa-f]+$', body[0]):
                flags.append((name, CLASS_GROUP[m.group(2)], body[0], '%s:%s:%d' % (src, path, line), 'parsed',
                              line_comment(lines, line)))
        elif m and m.group(3) == 'SUPP':
            ids = [t for t in body if FLAG_RE.match(t)]
            if not ids and body != ['0']:
                raise Fail('mask %s has no flags in %s' % (name, ' '.join(body)))
            masks.append((name, 'supp-mask', '|'.join(ids) if ids else '0', '%s:%s:%d' % (src, path, line), 'parsed',
                          'class ' + CLASS_GROUP[m.group(2)]))
    return flags, masks


def e2p_rows(var_tokens, src, path, group):
    toks = var_tokens
    # initialiser: first '{' after '=' opens the table; each entry is { class, mask, "name" }
    try:
        start = [i for i, (s, _) in enumerate(toks) if s == '='][0] + 1
    except IndexError:
        raise Fail('feature_list has no initialiser')
    rows, i = [], start + 1
    while i < len(toks):
        if toks[i][0] == '{':
            j = i + 1
            ent, cur = [], []
            while toks[j][0] != '}':
                if toks[j][0] == ',':
                    ent.append(cur); cur = []
                else:
                    cur.append(toks[j])
                j += 1
            if cur:
                ent.append(cur)
            if len(ent) != 3:
                raise Fail('feature_list entry near line %d has %d fields' % (toks[i][1], len(ent)))
            cls, mask, nm = ent
            if len(mask) == 1 and mask[0][0] == '0' and len(nm) == 1 and nm[0][0] == '0':
                break  # sentinel { 0, 0, 0 }
            if len(nm) != 1 or not nm[0][0].startswith('"'):
                raise Fail('feature_list name not a string near line %d' % nm[0][1])
            rows.append((nm[0][0].strip('"'), group, mask[0][0], '%s:%s:%d' % (src, path, nm[0][1]), 'parsed',
                         'class ' + cls[0][0]))
            i = j
        i += 1
    return rows


def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('--src-root', default=os.environ.get('CORPUS_SRC') or os.path.join(os.path.expanduser('~'), '.cache', 'corpus-src'))
    ap.add_argument('--linux-tag', default='v7.3')
    ap.add_argument('--e2fsprogs-tag', default='v1.47.4')
    ap.add_argument('--out', required=True)
    a = ap.parse_args()
    deadline = time.time() + TOTAL_S
    try:
        files = [('linux', a.linux_tag, 'fs/ext4/ext4.h', None),
                 ('e2fsprogs', a.e2fsprogs_tag, 'lib/ext2fs/ext2_fs.h', None),
                 ('e2fsprogs', a.e2fsprogs_tag, 'lib/ext2fs/ext2fs.h', None),
                 ('e2fsprogs', a.e2fsprogs_tag, 'lib/e2p/feature.c', ['feature_list', 'jrnl_feature_list'])]
        rows, texts, e2p, jrnl, flagsets, libm = [], {}, [], [], {}, []
        with multiprocessing.Pool(1) as pool:
            for src, tag, path, var in files:
                text, label = read_source(a.src_root, src, tag, path)
                texts[(src, path)] = text
                res = run_parse(pool, label, text, var, deadline)
                if var:
                    for v in var:
                        if v not in res['vars']:
                            if v == 'jrnl_feature_list':
                                # optional: e2fsprogs before the journal feature name table has no such table
                                print('SKIP: optional table %s is not in %s at %s: no e2p-jrnl-name rows' % (v, path, tag),
                                      file=sys.stderr)
                                continue
                            raise Fail('table %s not found in %s' % (v, path))
                    e2p = e2p_rows(res['vars']['feature_list'], src, path, 'e2p-name')
                    if 'jrnl_feature_list' in res['vars']:
                        jrnl = e2p_rows(res['vars']['jrnl_feature_list'], src, path, 'e2p-jrnl-name')
                else:
                    f, m = flags_and_masks(src, res['macros'], text, path)
                    if path.endswith('ext2fs.h'):
                        if f or len(m) != 3:
                            raise Fail('%s: expected 3 lib masks and no flag bits, got %d and %d' % (path, len(m), len(f)))
                        libm = m
                    else:
                        flagsets[src] = (f, m)
                    rows += f + m
        jb, _ = read_source(a.src_root, 'e2fsprogs', a.e2fsprogs_tag, 'lib/ext2fs/kernel-jbd.h')
        texts[('e2fsprogs', 'lib/ext2fs/kernel-jbd.h')] = jb
        rows += e2p + jrnl
        self_check(rows, flagsets, texts, e2p, jrnl, libm)
    except Fail as e:
        fail(str(e))
    rows.sort(key=lambda r: (r[1], r[0], r[3].split(':')[0]))
    with open(a.out, 'w', newline='\n', encoding='utf-8') as f:
        f.write('item\tgroup\tvalue\tref\thow\tnotes\n')
        for r in rows:
            f.write('\t'.join(x.replace('\t', ' ') for x in r) + '\n')
    c = {}
    for r in rows:
        c[r[1]] = c.get(r[1], 0) + 1
    print('wrote %d rows to %s: %s' % (len(rows), a.out, ', '.join('%s=%d' % kv for kv in sorted(c.items()))))
    print('self-check: ok')


def self_check(rows, flagsets, texts, e2p, jrnl, libm):
    """Second way: plain regex counts over the source text."""
    flag_re = re.compile(r'^[ \t]*#[ \t]*define[ \t]+(EXT[234]_FEATURE_(?:RO_COMPAT|COMPAT|INCOMPAT)_(?!SUPP\b)[A-Z0-9_]+)[ \t]+0[xX][0-9A-Fa-f]+', re.M)
    supp_re = re.compile(r'^[ \t]*#[ \t]*define[ \t]+(EXT[234]_FEATURE_(?:RO_COMPAT|COMPAT|INCOMPAT)_SUPP)\b', re.M)
    for (src, path), text in texts.items():
        if path.endswith('.c') or path.endswith('/ext2fs.h') or path.endswith('kernel-jbd.h'):
            continue
        want_f = sorted(flag_re.findall(text))
        want_m = sorted(supp_re.findall(text))
        got_f = sorted(r[0] for r in flagsets[src][0])
        got_m = sorted(r[0] for r in flagsets[src][1])
        if want_f != got_f:
            raise Fail('self-check: %s flag rows differ from text count (text %d, rows %d): %s' % (
                src, len(want_f), len(got_f), sorted(set(want_f) ^ set(got_f))[:6]))
        if want_m != got_m:
            raise Fail('self-check: %s supp-mask rows differ from text count (text %d, rows %d)' % (src, len(want_m), len(got_m)))
        if not want_f:
            raise Fail('self-check: no flags counted in %s' % path)
    # e2p table: every row's flag exists among the e2fsprogs flag rows; names counted by text
    e2_flags = {r[0] for r in flagsets['e2fsprogs'][0]}
    for r in e2p:
        if r[2] not in e2_flags:
            raise Fail('self-check: e2p-name %s maps to %s which is not an e2fsprogs flag row' % (r[0], r[2]))
    ft = texts[('e2fsprogs', 'lib/e2p/feature.c')]
    m = re.search(r'feature_list\[\]\s*=\s*\{(.*?)\n\};', ft, re.S)
    if not m:
        raise Fail('self-check: feature_list not found by text')
    names = re.findall(r'"([^"]+)"\s*\}', m.group(1))
    if sorted(names) != sorted(r[0] for r in e2p):
        raise Fail('self-check: e2p-name rows differ from text count (text %d, rows %d)' % (len(names), len(e2p)))

    # journal table: names by text, flags must be #defined in kernel-jbd.h
    m = re.search(r'jrnl_feature_list\[\]\s*=\s*\{(.*?)\n\};', ft, re.S)
    if not m and jrnl:
        raise Fail('self-check: jrnl_feature_list not found by text')
    jn = re.findall(r'"([^"]+)"\s*\}', m.group(1)) if m else []
    if sorted(jn) != sorted(r[0] for r in jrnl) or (m and not jn):
        raise Fail('self-check: e2p-jrnl-name rows differ from text count (text %d, rows %d)' % (len(jn), len(jrnl)))
    jdef = set(re.findall(r'^[ 	]*#[ 	]*define[ 	]+((?:JBD2|JFS)_FEATURE_[A-Z0-9_]+)[ 	]+0[xX]', texts[('e2fsprogs', 'lib/ext2fs/kernel-jbd.h')], re.M))
    for r in jrnl:
        if r[2] not in jdef:
            raise Fail('self-check: e2p-jrnl-name %s maps to %s which kernel-jbd.h does not define' % (r[0], r[2]))
    # library masks: text count of the defines, and every flag they name is an e2fsprogs flag row (or EXT4_LIB_*)
    lt = texts[('e2fsprogs', 'lib/ext2fs/ext2fs.h')]
    # a mask defined in more than one #if branch is one name: the active definition is the row
    want = sorted(set(re.findall(r'^[ 	]*#[ 	]*define[ 	]+(EXT2_LIB_FEATURE_(?:RO_COMPAT|COMPAT|INCOMPAT)_SUPP)\b', lt, re.M)))
    if want != sorted(r[0] for r in libm):
        raise Fail('self-check: lib-supp-mask rows differ from text count (text %d, rows %d)' % (len(want), len(libm)))
    for r in libm:
        for t in r[2].split('|'):
            if t not in e2_flags and not t.startswith('EXT4_LIB_'):
                raise Fail('self-check: lib mask %s names %s which is not an e2fsprogs flag row' % (r[0], t))


if __name__ == '__main__':
    multiprocessing.freeze_support()
    main()
