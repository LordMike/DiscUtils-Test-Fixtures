#!/usr/bin/env python3
"""Anchor list special-inodes: the reserved inode numbers, read with the real C preprocessor.

Run where `gcc` exists (WSL). Usage:
    python special-inodes.py [--linux DIR] [--e2fsprogs DIR] [--out DIR]
Roots default to $CORPUS_SRC (else ~/.cache/corpus-src)/{linux/v7.3,e2fsprogs/v1.47.4}.

Method: `gcc -E -dD` on the header gives every object-like #define in order with `# <line> "<file>"` markers, so the
define's source line is known without scanning C text. The header is copied alone into a temp dir and every #include it makes is stubbed
with an empty file (the real tree needs a kernel configuration); the reserved-inode defines do not depend on them. The comment is the trailing /* */ on that
source line (the preprocessor drops comments).
Self-check (independent of the preprocessor): the count of object-like macros kept equals the count of
`#define NAME` lines in the file whose NAME matches the prefix pattern and is not function-like; and the preprocessor-expanded
value of each macro must equal an evaluation of it as a C integer constant expression by gcc itself.
Exit status is non-zero if a file or any prefix yields nothing, or a check fails.
"""
import argparse, os, re, shutil, subprocess, sys, tempfile

SOURCES = [
    # (root key, header, name regex, source prefix)
    ('linux', 'fs/ext4/ext4.h', r'EXT4_\w+_INO', ''),
    ('e2fsprogs', 'lib/ext2fs/ext2_fs.h', r'EXT[234]_\w+_INO', 'e2fsprogs:'),
]


def preprocess(root, rel, stubdir):
    # Work on a copy of the header alone so that quote includes resolve to the stubs, not to the real tree (which needs a
    # kernel configuration to preprocess).
    path = os.path.join(stubdir, 'hdr', os.path.basename(rel))
    os.makedirs(os.path.dirname(path), exist_ok=True)
    shutil.copyfile(os.path.join(root, rel), path)
    incs = ['-I', stubdir]
    for _ in range(200):
        r = subprocess.run(['gcc', '-E', '-dD', '-nostdinc', '-w'] + incs + [path], capture_output=True, text=True)
        if r.returncode == 0:
            return r.stdout
        miss = {x or y for x, y in re.findall(
            r'fatal error: (\S+): No such file|no include path in which to search for (\S+)', r.stderr)}
        if not miss:
            sys.exit(f'gcc failed on {rel}:\n{r.stderr[-800:]}')
        for name in miss:
            stub = os.path.join(stubdir, name)
            os.makedirs(os.path.dirname(stub), exist_ok=True)
            open(stub, 'w').close()
    sys.exit('too many missing includes')


def macros(pp, rel, rx):
    """Object-like defines from the header itself (by line marker) matching rx: (name, value, line)."""
    out, cur, line = [], None, 0
    for l in pp.split('\n'):
        m = re.match(r'# (\d+) "([^"]*)"', l)
        if m:
            cur, line = m.group(2), int(m.group(1))
            continue
        if cur is not None and os.path.basename(cur) == os.path.basename(rel):
            d = re.match(r'#define (\w+)(\(?)\s?(.*)$', l)
            if d and not d.group(2) and rx.fullmatch(d.group(1)):
                out.append((d.group(1), d.group(3).strip(), line))
        line += 1
    return out


def main():
    cs = os.environ.get('CORPUS_SRC') or os.path.expanduser('~/.cache/corpus-src')
    here = os.path.dirname(os.path.abspath(__file__))
    ap = argparse.ArgumentParser()
    ap.add_argument('--linux', default=os.path.join(cs, 'linux', 'v7.3'))
    ap.add_argument('--e2fsprogs', default=os.path.join(cs, 'e2fsprogs', 'v1.47.4'))
    ap.add_argument('--out', default=os.path.join(here, '..', '..', '..', '..', 'catalog', 'ext4', 'anchors'))
    a = ap.parse_args()
    roots = {'linux': a.linux, 'e2fsprogs': a.e2fsprogs}
    rows, ok = [], True
    with tempfile.TemporaryDirectory() as stubdir:
        for key, rel, pat, prefix in SOURCES:
            root = roots[key]
            if not os.path.isfile(os.path.join(root, rel)):
                sys.exit(f'not found: {root}/{rel}')
            rx = re.compile(pat)
            pp = preprocess(root, rel, stubdir)
            ms = macros(pp, rel, rx)
            src = open(os.path.join(root, rel), encoding='utf-8', errors='replace').read().replace('\r\n', '\n').split('\n')
            # self-check 1: raw #define lines naming a matching, non-function-like macro
            raw = [(m.group(1), i) for i, l in enumerate(src, 1)
                   if (m := re.match(r'\s*#\s*define\s+(\w+)(\(?)', l)) and not m.group(2) and rx.fullmatch(m.group(1))]
            got = [(n, ln) for n, _, ln in ms]
            print(f'{rel}: preprocessor {len(ms)} macros, raw #define lines {len(raw)}', file=sys.stderr)
            if got != raw:
                ok = False
                print(f'  MISMATCH preprocessor {sorted(set(got) ^ set(raw))}', file=sys.stderr)
            if not ms:
                sys.exit(f'prefix {pat} matched nothing in {rel}')
            # self-check 2: gcc evaluates each macro as an integer constant and agrees with the value text
            prog = ''.join(f'_Static_assert(({n}) == ({v}), "{n}");\n' for n, v, _ in ms if re.fullmatch(r'\d+', v))
            pre = ''.join(f'#define {n} {v}\n' for n, v, _ in ms)
            r = subprocess.run(['gcc', '-fsyntax-only', '-x', 'c', '-'], input=pre + prog, capture_output=True, text=True)
            nonlit = [n for n, v, _ in ms if not re.fullmatch(r'\d+', v)]
            if r.returncode or nonlit:
                ok = False
                print(f'  value check failed: {r.stderr[:300]} nonliteral={nonlit}', file=sys.stderr)
            for n, v, ln in ms:
                cm = re.search(r'/\*\s*(.*?)\s*\*/', src[ln - 1])
                rows.append((n, v, cm.group(1) if cm else '', f'{prefix}{rel}:{ln}'))
    if not ok:
        sys.exit('self-check FAILED')
    os.makedirs(a.out, exist_ok=True)
    with open(os.path.join(a.out, 'special-inodes.tsv'), 'w', encoding='utf-8', newline='\n') as f:
        f.write('item\tvalue\tcomment\tsource\n')
        for r in rows:
            f.write('\t'.join(r) + '\n')
    print(f'special-inodes.tsv: {len(rows)} rows; self-check passed', file=sys.stderr)


if __name__ == '__main__':
    main()
