#!/usr/bin/env python3
"""Invariant source list `kernel-checks`: every site in the Linux ext4/jbd2/crypto/verity/unicode code that reports
corruption, and every validation function that contains such a site.

Run under the WSL venv that has libclang (clang.cindex) and with gcc and git on the PATH:
    wsl -d Ubuntu -- ~/.venvs/corpus/bin/python tools/corpus/ext4/invariants/kernel-checks.py \
        --linux /mnt/c/Users/MichaelBisbjerg/.cache/corpus-src/linux/v7.3 \
        [--e2fsprogs DIR] [--out FILE] [--validators-out FILE] [--log FILE]
(`--e2fsprogs` is accepted for the common calling convention and is not used by this list. The source roots default to
$CORPUS_SRC/linux/v7.3 and $CORPUS_SRC/e2fsprogs/v1.47.4; $CORPUS_SRC defaults to ~/.cache/corpus-src.)

What is a site (TARGETS below; the kind column):
  error-call, error-inode, error-file, abort, grp-locked-error  the ext4_error family, EXT4_ERROR_INODE, EXT4_ERROR_FILE,
                                                                ext4_abort, ext4_grp_locked_error (and the `__ext4_*` functions
                                                                they expand to, when written out directly)
  bitmap-corrupted                                              calls of ext4_mark_group_bitmap_corrupted
  warning                                                       ext4_warning, ext4_warning_inode (and `__` forms); every site is
                                                                listed, column `msg_flag` says whether the message contains a
                                                                corruption word (CORRUPT_WORDS), so a later step can filter
  jbd2-abort                                                    calls of jbd2_journal_abort (column `detail` = its errno argument)
  efscorrupted, efsbadcrc, euclean                              every use of the macro EFSCORRUPTED / EFSBADCRC / EUCLEAN
                                                                (column `detail` = return / assign / compare / arg / other)

Method
  * Each `.c` file of fs/ext4, fs/jbd2, fs/crypto, fs/verity, fs/unicode is parsed by libclang as a kernel translation
    unit with the detailed preprocessing record (same flags and include stubbing as anchors/struct-fields.py: the pinned
    checkout has no arch/ tree and no generated headers; unfindable includes are stubbed with empty files). A handful of
    CONFIG_ options (CONFIG_PRINTK, CONFIG_QUOTA, ...) are defined so that the code behind them is parsed.
  * Macro sites come from the preprocessing record (MACRO_INSTANTIATION cursors, whose extent covers the arguments, so the
    format string is read from the tokens), function sites from CALL_EXPR cursors. A call whose location equals a macro
    expansion is the expansion of that macro and is not counted again. The enclosing function is the FUNCTION_DECL definition
    whose extent contains the site. Sites in headers are found through the translation units that include them and are
    deduplicated.
  * Scope of the sites: the five directories above plus include/linux/jbd2.h (jbd2 inline functions live there).
  * Validators: every function definition in scope whose name matches `check|valid|verify` (this includes `csum_verify`)
    and that contains a site. A `warning` site counts only when its msg_flag is `y`.

Self-check by an independent method (fails the script on mismatch): for every target identifier, `git grep -n -w` over the
same paths gives a set of (file, line). Every libclang site line must be a grep line (apart from calls made through a
non-target macro, listed), and every grep line without a libclang site must be explained by a text-level rule applied to
the file (comment, string, macro definition, declaration/definition of the function, line inactive in the gcc -E output of every
translation unit that includes the file, file not parsed). A grep line that no rule explains fails the check.
Exit status: 0 success; 1 an expected file or symbol is missing, a parse failed or the self-check failed; 2 bad usage.
"""
import argparse
import collections
import os
import re
import shutil
import subprocess
import sys
import tempfile

import clang.cindex as ci
from clang.cindex import CursorKind as CK, TranslationUnit as TU

SCOPE_DIRS = ['fs/ext4', 'fs/jbd2', 'fs/crypto', 'fs/verity', 'fs/unicode']
SCOPE_FILES = ['include/linux/jbd2.h']
SKIP_C = {'fs/unicode/mkutf8data.c': 'host tool that generates utf8data.c_shipped; not kernel code'}
REQUIRED_FILES = ['fs/ext4/ext4.h', 'fs/ext4/super.c', 'fs/ext4/inode.c', 'fs/jbd2/journal.c', 'fs/jbd2/recovery.c',
                  'include/linux/jbd2.h', 'include/uapi/asm-generic/errno.h']

# identifier -> kind
TARGETS = {
    'ext4_error': 'error-call', 'ext4_error_err': 'error-call', '__ext4_error': 'error-call',
    'ext4_error_inode': 'error-inode', 'ext4_error_inode_err': 'error-inode', 'ext4_error_inode_block': 'error-inode',
    'EXT4_ERROR_INODE': 'error-inode', 'EXT4_ERROR_INODE_ERR': 'error-inode', '__ext4_error_inode': 'error-inode',
    'ext4_error_file': 'error-file', 'EXT4_ERROR_FILE': 'error-file', '__ext4_error_file': 'error-file',
    'ext4_abort': 'abort',
    'ext4_grp_locked_error': 'grp-locked-error', '__ext4_grp_locked_error': 'grp-locked-error',
    'ext4_mark_group_bitmap_corrupted': 'bitmap-corrupted',
    'ext4_warning': 'warning', 'ext4_warning_inode': 'warning', '__ext4_warning': 'warning', '__ext4_warning_inode': 'warning',
    'jbd2_journal_abort': 'jbd2-abort',
    'EFSCORRUPTED': 'efscorrupted', 'EFSBADCRC': 'efsbadcrc', 'EUCLEAN': 'euclean',
}
ERRNO_KINDS = {'efscorrupted', 'efsbadcrc', 'euclean'}
CORRUPT_WORDS = re.compile(r'corrupt|invalid|bad |bad$|checksum|csum|illegal|wrong|mismatch|overflow|beyond|exceed|'
                           r'out of (range|bounds)|too (large|big|small|many|long)|inconsistent|unsupported|crc', re.I)
VALIDATOR_NAME = re.compile(r'check|valid|verify', re.I)

CONFIGS = ['PRINTK', 'QUOTA', 'UNICODE', 'FS_ENCRYPTION', 'FS_VERITY', 'FS_VERITY_BUILTIN_SIGNATURES', 'EXT4_FS_POSIX_ACL',
           'EXT4_FS_SECURITY', 'FS_DAX', 'COMPAT', 'SYSCTL', 'BLOCK', 'PROC_FS', 'SECURITY', 'EXT4_FS', 'JBD2', 'SMP',
           'TRANSPARENT_HUGEPAGE', 'QFMT_V2']


def die(msg, code=1):
    print('FAIL: ' + msg, file=sys.stderr)
    sys.exit(code)


class Kernel:
    """Parses files of one linux checkout, stubbing missing includes (same approach as anchors/struct-fields.py)."""

    GENERIC = {'asm/types.h': '#include <asm-generic/types.h>',
               'asm/bitsperlong.h': '#define __BITS_PER_LONG 64\n#include <asm-generic/bitsperlong.h>',
               'asm/posix_types.h': '#include <asm-generic/posix_types.h>',
               'asm/byteorder.h': '#include <linux/byteorder/little_endian.h>',
               'asm/ioctl.h': '#include <asm-generic/ioctl.h>',
               'asm/errno.h': '#include <asm-generic/errno.h>'}

    def __init__(self, root):
        self.root = os.path.abspath(root)
        self.stubdir = tempfile.mkdtemp(prefix='corpus-kc-stubs-')
        self.stubbed = []
        gcc_inc = subprocess.run(['gcc', '-print-file-name=include'], capture_output=True, text=True).stdout.strip()
        if not os.path.isdir(gcc_inc):
            die('cannot find the gcc builtin include dir (gcc -print-file-name=include)')
        r = self.root
        self.flags = ['-nostdinc', '-D__KERNEL__', '-ffreestanding', '-std=gnu11', '-include', 'linux/kconfig.h',
                      '-include', 'linux/types.h', '-DCONFIG_64BIT=1', '-DCONFIG_X86_64=1', '-DCONFIG_HZ=250']
        self.flags += ['-DCONFIG_%s=1' % c for c in CONFIGS]
        self.flags += ['-isystem', gcc_inc, '-I', r + '/include', '-I', r + '/include/uapi', '-I', r + '/fs/ext4',
                       '-I', r, '-I', self.stubdir]
        self.index = ci.Index.create()
        for g in self.GENERIC:
            self.add_stub(g)

    def add_stub(self, name):
        stub = os.path.join(self.stubdir, name)
        os.makedirs(os.path.dirname(stub), exist_ok=True)
        with open(stub, 'w') as fh:
            fh.write(self.GENERIC.get(name, '') + '\n')
        self.stubbed.append(name)

    def seed(self, path):
        for _ in range(20):
            out = subprocess.run(['gcc', '-M', '-MG', '-w', '-x', 'c'] + self.flags + [path], capture_output=True, text=True).stdout
            deps = out.replace('\\\n', ' ').split()
            new = [d for d in deps if d.endswith('.h') and not os.path.isabs(d) and not os.path.exists(os.path.join(self.stubdir, d))
                   and not any(os.path.exists(os.path.join(r, d)) for r in (self.root + '/include', self.root + '/include/uapi', self.root))]
            if not new:
                return
            for d in new:
                self.add_stub(d)

    def parse(self, rel):
        path = os.path.join(self.root, rel)
        self.seed(path)
        for _ in range(500):
            tu = self.index.parse(path, args=['-x', 'c', '-target', 'x86_64-linux-gnu', '-ferror-limit=0'] + self.flags,
                                  options=TU.PARSE_DETAILED_PROCESSING_RECORD)
            fatal = [d for d in tu.diagnostics if d.severity >= ci.Diagnostic.Fatal]
            if not fatal:
                return tu
            m = re.match(r"'(.+)' file not found", fatal[0].spelling)
            if not m:
                die('fatal parse error in %s: %s' % (rel, fatal[0].spelling))
            self.add_stub(m.group(1))
        die('too many missing includes in ' + rel)

    def active_lines(self, rel):
        """{(relfile, line)} that produce non-blank output in `gcc -E` of the file (so are outside skipped #if regions)."""
        out = subprocess.run(['gcc', '-E', '-x', 'c', '-w'] + self.flags + [os.path.join(self.root, rel)],
                             capture_output=True, text=True, errors='replace').stdout
        if not out.strip():
            die('gcc -E produced nothing for ' + rel)
        active = set()
        cur, line = None, 0
        for ln in out.split('\n'):
            m = re.match(r'# (\d+) "([^"]*)"', ln)
            if m:
                cur, line = os.path.normpath(m.group(2)), int(m.group(1))
                continue
            if cur is not None and ln.strip():
                active.add((cur, line))
            line += 1
        return active


# ------------------------------------------------------------------ helpers

def rel_of(root, fname):
    """Path relative to the linux root, or None when outside it."""
    p = os.path.normpath(fname)
    r = os.path.normpath(root)
    if p.startswith(r + os.sep):
        return p[len(r) + 1:].replace(os.sep, '/')
    return None


def in_scope(rel):
    if rel is None:
        return False
    return rel in SCOPE_FILES or any(rel.startswith(d + '/') and '/' not in rel[len(d) + 1:] for d in SCOPE_DIRS)


def string_text(tokens):
    """Format string: the first run of adjacent string literals after the first token (the name)."""
    parts = []
    for t in tokens[1:]:
        if t.kind == ci.TokenKind.LITERAL and t.spelling.startswith('"'):
            parts.append(t.spelling[1:-1])
        elif parts:
            break
    return ''.join(parts)


def split_args(tokens):
    """Top-level arguments of a call from the token list (name, '(', ..., ')')."""
    args, depth, cur = [], 0, []
    started = False
    for t in tokens:
        s = t.spelling
        if not started:
            if s == '(':
                started = True
                depth = 1
            continue
        if s in '([{' and t.kind == ci.TokenKind.PUNCTUATION:
            depth += 1
        elif s in ')]}' and t.kind == ci.TokenKind.PUNCTUATION:
            depth -= 1
            if depth == 0:
                break
        if s == ',' and depth == 1 and t.kind == ci.TokenKind.PUNCTUATION:
            args.append(cur)
            cur = []
        else:
            cur.append(s)
    if cur or args:
        args.append(cur)
    return [' '.join(a) for a in args]


def errno_context(tu, cursor):
    """How an errno macro is used: look at the tokens just before it on the statement."""
    f = cursor.location.file
    start = ci.SourceLocation.from_position(tu, f, max(1, cursor.location.line - 3), 1)
    toks = [t for t in tu.get_tokens(extent=ci.SourceRange.from_locations(start, cursor.extent.start))
            if t.kind != ci.TokenKind.COMMENT]
    prev = [t.spelling for t in toks][-3:]
    while prev and prev[-1] in ('-', '(', '!'):
        prev.pop()
    p = prev[-1] if prev else ''
    if p == 'return':
        return 'return'
    if p in ('=', '|=', '?', ':'):
        return 'assign' if p == '=' else 'other'
    if p in ('==', '!=', '<', '>', '<=', '>=', '&&', '||'):
        return 'compare'
    if p in (',',) or (prev and p == '(') or p.isidentifier():
        return 'arg'
    return 'other'


# ------------------------------------------------------------------ text-level rules (the independent method)

def lex_blank(text):
    """Return (no_comments, code_only): text with comments blanked, and with comments and string/char contents blanked.
    Newlines are kept so line numbers hold."""
    out1, out2 = [], []
    i, n = 0, len(text)
    while i < n:
        c = text[i]
        two = text[i:i + 2]
        if two == '//':
            j = text.find('\n', i)
            j = n if j < 0 else j
            # a backslash-continued line comment goes on
            while j < n and text[j - 1] == '\\':
                j2 = text.find('\n', j + 1)
                j = n if j2 < 0 else j2
            seg = text[i:j]
            blank = re.sub(r'[^\n]', ' ', seg)
            out1.append(blank)
            out2.append(blank)
            i = j
        elif two == '/*':
            j = text.find('*/', i + 2)
            j = n if j < 0 else j + 2
            blank = re.sub(r'[^\n]', ' ', text[i:j])
            out1.append(blank)
            out2.append(blank)
            i = j
        elif c in '"\'':
            j = i + 1
            while j < n and text[j] != c:
                if text[j] == '\\':
                    j += 1
                if j < n and text[j] == '\n' and c == '\'':
                    break
                j += 1
            j = min(j + 1, n)
            seg = text[i:j]
            out1.append(seg)
            out2.append(c + re.sub(r'[^\n]', ' ', seg[1:-1]) + c if len(seg) >= 2 else seg)
            i = j
        else:
            out1.append(c)
            out2.append(c)
            i += 1
    return ''.join(out1), ''.join(out2)


class FileText:
    def __init__(self, path):
        with open(path, encoding='utf-8', errors='replace', newline='') as fh:
            text = fh.read().replace('\r\n', '\n')
        self.raw = text.split('\n')
        nc, co = lex_blank(text)
        self.nocomment = nc.split('\n')
        self.code = co.split('\n')
        # lines that belong to a #define (including backslash continuations)
        self.define_lines = set()
        cont = False
        for i, ln in enumerate(self.nocomment, 1):
            if cont or re.match(r'\s*#\s*define\b', ln):
                self.define_lines.add(i)
                cont = ln.rstrip().endswith('\\')
            else:
                cont = False


DECL_RE = '^\\s*(?:(?:extern|static|noinline|inline|__always_inline|__printf\\(\\d+,\\s*\\d+\\))\\s+)*(?:[A-Za-z_][\\w ]*[ \\*])?%s\\s*\\('


def explain(ft, ident, lineno, parsed, active_by_file, rel):
    """Return the name of the rule explaining a grep line that libclang did not report, or None."""
    if rel not in parsed:
        return 'file-not-parsed'
    raw = ft.raw[lineno - 1]
    word = re.compile(r'(?<![A-Za-z0-9_])' + re.escape(ident) + r'(?![A-Za-z0-9_])')
    if not word.search(ft.code[lineno - 1]):
        return 'string' if word.search(ft.nocomment[lineno - 1]) else 'comment'
    if lineno in ft.define_lines:
        return 'macro-definition'
    code = ft.code[lineno - 1]
    if re.match(DECL_RE % re.escape(ident), code) and not re.match(r'\s*(return|goto|else)\b', code):
        prev = ft.code[lineno - 2].strip() if lineno >= 2 else ''
        if '=' not in code.split(ident)[0]:
            return 'declaration'
    if re.match(r'\s*' + re.escape(ident) + r'\s*\(', code) and lineno >= 2 and re.match(r'^[A-Za-z_][\w \*]*$', ft.code[lineno - 2].strip() or '-'):
        return 'declaration'
    if (rel, lineno) not in active_by_file.get(rel, set()):
        return 'inactive-code'
    return None


# ------------------------------------------------------------------ main

def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    here = os.path.dirname(os.path.abspath(__file__))
    repo = os.path.normpath(os.path.join(here, '..', '..', '..', '..'))
    src = os.environ.get('CORPUS_SRC', os.path.expanduser('~/.cache/corpus-src'))
    ap.add_argument('--linux', default=os.path.join(src, 'linux', 'v7.3'))
    ap.add_argument('--e2fsprogs', default=os.path.join(src, 'e2fsprogs', 'v1.47.4'), help='accepted, not used by this list')
    ap.add_argument('--out', default=os.path.join(repo, 'catalog', 'ext4', 'invariants', 'kernel-checks.tsv'))
    ap.add_argument('--validators-out', default=os.path.join(repo, 'catalog', 'ext4', 'invariants', 'kernel-validators.tsv'))
    ap.add_argument('--log', default=None, help='write the self-check output here too')
    a = ap.parse_args()

    root = os.path.abspath(a.linux)
    logbuf = []

    def say(s=''):
        print(s)
        logbuf.append(s)

    for rel in REQUIRED_FILES:
        if not os.path.isfile(os.path.join(root, rel)):
            die('expected file not found under --linux %s: %s' % (a.linux, rel))
    cfiles = []
    for d in SCOPE_DIRS:
        full = os.path.join(root, d)
        if not os.path.isdir(full):
            die('expected directory not found: ' + d)
        for fn in sorted(os.listdir(full)):
            rel = d + '/' + fn
            if fn.endswith('.c'):
                if rel in SKIP_C:
                    say('set aside: %s (%s)' % (rel, SKIP_C[rel]))
                else:
                    cfiles.append(rel)
    if not cfiles:
        die('no .c files found')
    say('translation units: %d .c files in %s' % (len(cfiles), ', '.join(SCOPE_DIRS)))

    k = Kernel(root)
    sites = {}       # (rel, line, col, name) -> dict
    funcs = {}       # (rel, start line) -> dict(name, start_off, end_off, start, end)
    seen_files = set()   # in-scope files that some TU contains
    active = collections.defaultdict(set)   # rel -> {lines active in some TU}
    calls_via_macro = []
    parsed = set()
    for rel_c in cfiles:
        tu = k.parse(rel_c)
        # active lines by the other preprocessor
        for (f, ln) in k.active_lines(rel_c):
            r = rel_of(root, f)
            if in_scope(r):
                active[r].add(ln)
        main_path = os.path.normpath(os.path.join(root, rel_c))
        inst_at = {}
        top = list(tu.cursor.get_children())
        for c in top:
            fl = c.location.file
            if fl is None:
                continue
            r = rel_of(root, fl.name)
            if not in_scope(r):
                continue
            seen_files.add(r)
            if c.kind == CK.FUNCTION_DECL and c.is_definition():
                key = (r, c.extent.start.line)
                if key not in funcs:
                    funcs[key] = {'name': c.spelling, 'file': r, 'start': c.extent.start.line, 'end': c.extent.end.line,
                                  'so': c.extent.start.offset, 'eo': c.extent.end.offset, 'cursor': None}
                    funcs[key]['cursor'] = c
        # macro instantiations
        for c in top:
            if c.kind != CK.MACRO_INSTANTIATION or c.location.file is None:
                continue
            r = rel_of(root, c.location.file.name)
            if not in_scope(r):
                continue
            inst_at[(r, c.location.line, c.location.column)] = c.spelling
            if c.spelling in TARGETS:
                key = (r, c.location.line, c.location.column, c.spelling)
                if key not in sites:
                    toks = list(c.get_tokens())
                    d = {'file': r, 'line': c.location.line, 'col': c.location.column, 'name': c.spelling,
                         'kind': TARGETS[c.spelling], 'message': '', 'detail': '', 'off': c.location.offset}
                    if d['kind'] in ERRNO_KINDS:
                        d['detail'] = errno_context(tu, c)
                    else:
                        d['message'] = string_text(toks)
                        if d['kind'] == 'jbd2-abort':
                            args = split_args(toks)
                            d['detail'] = args[1] if len(args) > 1 else ''
                    sites[key] = d
        # call expressions inside the function definitions of this TU
        for key, fn in list(funcs.items()):
            if fn.get('walked'):
                continue
            fn['walked'] = True
            for c in fn['cursor'].walk_preorder():
                if c.kind != CK.CALL_EXPR or c.spelling not in TARGETS or c.location.file is None:
                    continue
                r = rel_of(root, c.location.file.name)
                if not in_scope(r):
                    continue
                loc = (r, c.location.line, c.location.column)
                if loc in inst_at:
                    if inst_at[loc] not in TARGETS:
                        calls_via_macro.append((loc, inst_at[loc], c.spelling))
                        key2 = loc + (c.spelling,)
                        if key2 not in sites:
                            toks = list(c.get_tokens())
                            d = {'file': r, 'line': loc[1], 'col': loc[2], 'name': c.spelling, 'kind': TARGETS[c.spelling],
                                 'message': '', 'detail': 'via-macro:' + inst_at[loc], 'off': c.location.offset}
                            sites[key2] = d
                    continue
                key2 = loc + (c.spelling,)
                if key2 in sites:
                    continue
                toks = list(c.get_tokens())
                d = {'file': r, 'line': loc[1], 'col': loc[2], 'name': c.spelling, 'kind': TARGETS[c.spelling],
                     'message': string_text(toks), 'detail': '', 'off': c.location.offset}
                if d['kind'] == 'jbd2-abort':
                    args = split_args(toks)
                    d['detail'] = args[1] if len(args) > 1 else ''
                sites[key2] = d
        for fn in funcs.values():
            fn['cursor'] = None
        parsed.add(rel_c)
        print('  parsed %-34s sites so far %d, functions so far %d' % (rel_c, len(sites), len(funcs)), file=sys.stderr)
    parsed |= seen_files
    say('stubbed includes: %d' % len(k.stubbed))

    # symbols that must occur
    found = collections.Counter(s['name'] for s in sites.values())
    missing = [n for n in TARGETS if n not in found and n not in ('__ext4_error', '__ext4_error_inode', '__ext4_error_file', '__ext4_warning', '__ext4_warning_inode', '__ext4_grp_locked_error')]
    # __ext4_* names are listed when written out directly; the others must occur at least once
    for n in missing:
        say('expected symbol without a site: ' + n)
    if missing:
        die('expected symbols missing: ' + ', '.join(missing))

    # enclosing function
    by_file = collections.defaultdict(list)
    for fn in funcs.values():
        by_file[fn['file']].append(fn)
    rows = []
    unresolved = 0
    for s in sites.values():
        fn = None
        for cand in by_file.get(s['file'], []):
            if cand['so'] <= s['off'] <= cand['eo']:
                fn = cand
                break
        s['function'] = fn['name'] if fn else ''
        s['fnkey'] = (fn['file'], fn['start']) if fn else None
        if fn is None:
            unresolved += 1
        flag = ''
        if s['kind'] == 'warning':
            flag = 'y' if CORRUPT_WORDS.search(s['message']) else 'n'
        s['msg_flag'] = flag
        rows.append(s)
    rows.sort(key=lambda s: (s['file'], s['line'], s['col'], s['name']))
    seen_item = collections.Counter()
    for s in rows:
        item = '%s:%s:%d' % (s['file'], s['function'] or '-', s['line'])
        seen_item[item] += 1
        if seen_item[item] > 1:
            item += '#%d' % seen_item[item]
        s['item'] = item

    def esc(v):
        return str(v).replace('\t', ' ').replace('\n', ' ')

    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    cols = ['item', 'file', 'function', 'line', 'kind', 'message', 'identifier', 'detail', 'msg_flag']
    with open(a.out, 'w', encoding='utf-8', newline='\n') as fh:
        fh.write('\t'.join(cols) + '\n')
        for s in rows:
            fh.write('\t'.join(esc(v) for v in (s['item'], s['file'], s['function'], s['line'], s['kind'], s['message'],
                                                 s['name'], s['detail'], s['msg_flag'])) + '\n')
    say('%s: %d rows (%d without an enclosing function: file-scope or macro-body sites)' % (os.path.basename(a.out), len(rows), unresolved))
    say('by kind: ' + ', '.join('%s %d' % kv for kv in sorted(collections.Counter(s['kind'] for s in rows).items())))
    for s in rows:
        if not s['function']:
            say('  no function: %s:%d %s' % (s['file'], s['line'], s['name']))

    # validators
    vrows = []
    per_fn = collections.defaultdict(list)
    for s in rows:
        if s['fnkey']:
            per_fn[s['fnkey']].append(s)
    for key, fn in sorted(funcs.items()):
        m = VALIDATOR_NAME.findall(fn['name'])
        if not m:
            continue
        ss = per_fn.get(key, [])
        counted = [s for s in ss if not (s['kind'] == 'warning' and s['msg_flag'] != 'y')]
        if not counted:
            continue
        vrows.append({'item': '%s:%s' % (fn['file'], fn['name']), 'file': fn['file'], 'function': fn['name'], 'line': fn['start'],
                      'end_line': fn['end'], 'matched': '+'.join(sorted(set(x.lower() for x in m))), 'sites': len(counted),
                      'kinds': ','.join(sorted(set(s['kind'] for s in counted))),
                      'unflagged_warnings': sum(1 for s in ss if s['kind'] == 'warning' and s['msg_flag'] != 'y')})
    vcols = ['item', 'file', 'function', 'line', 'end_line', 'matched', 'sites', 'kinds', 'unflagged_warnings']
    with open(a.validators_out, 'w', encoding='utf-8', newline='\n') as fh:
        fh.write('\t'.join(vcols) + '\n')
        for v in vrows:
            fh.write('\t'.join(esc(v[c]) for c in vcols) + '\n')
    say('%s: %d rows (functions matching check|valid|verify that contain a report site)' % (os.path.basename(a.validators_out), len(vrows)))
    # independent count of validator functions by name only
    named = sum(1 for fn in funcs.values() if VALIDATOR_NAME.search(fn['name']))
    say('  functions in scope matching the name filter: %d; of these with a site: %d' % (named, len(vrows)))

    # ---- self-check: git grep vs libclang
    say('')
    say('self-check: libclang sites vs `git grep -n -w` (lines)')
    paths = [d + '/' for d in SCOPE_DIRS] + SCOPE_FILES
    texts = {}
    lc_lines = collections.defaultdict(set)
    for s in rows:
        lc_lines[s['name']].add((s['file'], s['line']))
        # a multi-line invocation: the identifier is on the first line only
    bad = 0
    total_grep = total_lc = 0
    categories = collections.Counter()
    detail_rows = []
    via_macro_lines = {(loc[0], loc[1], c) for (loc, m, c) in calls_via_macro}
    for ident in sorted(TARGETS):
        g = subprocess.run(['git', '-C', root, 'grep', '-n', '-w', '-F', ident, '--'] + paths, capture_output=True, text=True,
                           errors='replace')
        if g.returncode not in (0, 1):
            die('git grep failed: ' + g.stderr.strip())
        glines = set()
        for ln in g.stdout.splitlines():
            m = re.match(r'(.+?):(\d+):', ln)
            if m:
                glines.add((m.group(1), int(m.group(2))))
        # git grep -c equivalent
        cnt_c = len(glines)
        lc = lc_lines.get(ident, set())
        total_grep += cnt_c
        total_lc += len(lc)
        only_lc = sorted(lc - glines)
        only_g = sorted(glines - lc)
        # a multi-line invocation: libclang's line is the first line of the call; the grep line is the same
        for (f, ln) in only_lc:
            if (f, ln, ident) in via_macro_lines:
                categories['clang-only: call made through another macro'] += 1
                detail_rows.append((ident, f, ln, 'clang-only: call made through another macro'))
            else:
                bad += 1
                detail_rows.append((ident, f, ln, 'UNEXPLAINED clang-only'))
        for (f, ln) in only_g:
            if f not in texts:
                texts[f] = FileText(os.path.join(root, f))
            why = explain(texts[f], ident, ln, parsed, active, f)
            if why is None:
                # the identifier may be an argument/continuation of a site on an earlier line of the same invocation
                bad += 1
                detail_rows.append((ident, f, ln, 'UNEXPLAINED grep-only: ' + texts[f].raw[ln - 1].strip()[:90]))
            else:
                categories[why] += 1
                detail_rows.append((ident, f, ln, why))
        say('  %-34s grep lines %4d  libclang lines %4d  grep-only %3d  clang-only %d' % (ident, cnt_c, len(lc), len(only_g), len(only_lc)))
    say('  total: grep lines %d, libclang lines %d' % (total_grep, total_lc))
    say('  differences explained by rule: ' + ', '.join('%s %d' % kv for kv in sorted(categories.items())))
    say('')
    say('difference rows (identifier, file:line, reason):')
    for ident, f, ln, why in detail_rows:
        say('  %s\t%s:%d\t%s' % (ident, f, ln, why))
    if a.log:
        with open(a.log, 'w', encoding='utf-8', newline='\n') as fh:
            fh.write('\n'.join(logbuf) + '\n')
    shutil.rmtree(k.stubdir, ignore_errors=True)
    if bad:
        die('self-check: %d unexplained differences' % bad)
    say('self-check passed')
    if a.log:
        with open(a.log, 'w', encoding='utf-8', newline='\n') as fh:
            fh.write('\n'.join(logbuf) + '\n')


if __name__ == '__main__':
    main()
