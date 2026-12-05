#!/usr/bin/env python3
"""Anchor list `struct-fields`: every field of the on-disk structs of ext4, jbd2, fscrypt, fsverity and quota.

Run under the WSL venv that has libclang (clang.cindex):
    wsl -d Ubuntu -- ~/.venvs/corpus/bin/python tools/corpus/ext4/anchors/struct-fields.py \
        [--linux DIR] [--e2fsprogs DIR] [--out FILE] [--discover FILE] [--log FILE]

Method
  * Each header is parsed by libclang as a kernel translation unit (-D__KERNEL__, x86_64, -I include -I include/uapi, ...).
    The pinned checkout has no arch/ tree and no generated headers; every `#include` that cannot be found is stubbed with
    an EMPTY file in a temporary directory and the parse is repeated (the list of stubs is printed and goes in the log).
    The on-disk structs only need the real uapi types (`__le32`, `__be16`, ...), which come from the real headers.
  * Layout (offset, size, bit width) comes from clang, not from reading the text.
  * Self-check by an independent method (fails the script on mismatch): the struct body in `gcc -E` output is brace-matched
    and its leaf members counted from the text; that count must equal clang's leaf field count. Also the last leaf's
    offset+size must lie inside the struct, with less than one alignment of tail padding.
  * Exits non-zero when a requested struct or file is not found, or a self-check fails.

Item key: `<struct>.<field>`; a field inside a record defined inside the struct (anonymous or tagged) is
`<struct>.<member>.<field>` (an unnamed member adds no path element), the same key format as the earlier extractor.

--discover FILE writes a report of structs defined in the on-disk areas that look on-disk (any `__le*`/`__be*` field, or
`__packed`) and are not in STRUCTS.
"""
import argparse
import glob
import os
import re
import shutil
import subprocess
import sys
import tempfile

import clang.cindex as ci
from clang.cindex import CursorKind as CK, TypeKind as TK

# (header relative to the linux root, [struct tags or typedef names])
STRUCTS = [
    ('fs/ext4/ext4.h', ['ext4_super_block', 'ext4_group_desc', 'ext4_inode', 'ext4_dir_entry', 'ext4_dir_entry_2',
                        'ext4_dir_entry_hash', 'ext4_dir_entry_tail', 'mmp_struct', 'ext4_orphan_block_tail']),
    ('fs/ext4/ext4_extents.h', ['ext4_extent_header', 'ext4_extent', 'ext4_extent_idx', 'ext4_extent_tail']),
    ('fs/ext4/xattr.h', ['ext4_xattr_header', 'ext4_xattr_ibody_header', 'ext4_xattr_entry']),
    ('fs/ext4/namei.c', ['fake_dirent', 'dx_countlimit', 'dx_entry', 'dx_root', 'dx_node', 'dx_tail']),
    ('fs/ext4/acl.h', ['ext4_acl_entry', 'ext4_acl_entry_short', 'ext4_acl_header']),
    ('fs/ext4/fast_commit.h', ['ext4_fc_tl', 'ext4_fc_head', 'ext4_fc_add_range', 'ext4_fc_del_range',
                               'ext4_fc_dentry_info', 'ext4_fc_inode', 'ext4_fc_tail']),
    ('include/linux/jbd2.h', ['journal_header_s', 'journal_block_tag3_s', 'journal_block_tag_s', 'jbd2_journal_block_tail',
                              'jbd2_journal_revoke_header_s', 'commit_header', 'journal_superblock_s']),
    ('fs/crypto/fscrypt_private.h', ['fscrypt_context_v1', 'fscrypt_context_v2', 'fscrypt_symlink_data']),
    ('include/uapi/linux/fsverity.h', ['fsverity_descriptor']),
    ('fs/quota/quotaio_v2.h', ['v2_disk_dqheader', 'v2_disk_dqinfo', 'v2r0_disk_dqblk', 'v2r1_disk_dqblk']),
    ('fs/quota/quota_tree.h', ['qt_disk_dqdbheader']),
    ('fs/quota/quotaio_v1.h', ['v1_disk_dqblk']),   # added: quota v1 on-disk record; the old list missed it
]

DISCOVER_DIRS = ['fs/ext4', 'fs/jbd2', 'fs/crypto', 'fs/verity', 'fs/quota']
DISCOVER_EXTRA = ['include/linux/jbd2.h', 'include/uapi/linux/fsverity.h', 'include/uapi/linux/fscrypt.h',
                  'include/uapi/linux/ext4.h', 'include/linux/quotaio_v1.h', 'include/uapi/linux/quota.h']


def die(msg):
    print('FAIL: ' + msg, file=sys.stderr)
    sys.exit(1)


class Kernel:
    """Parses files of one linux checkout, stubbing missing includes. Stubs accumulate in one temp dir."""

    def __init__(self, root):
        self.root = os.path.abspath(root)
        self.stubdir = tempfile.mkdtemp(prefix='corpus-stubs-')
        self.stubbed = []
        gcc_inc = subprocess.run(['gcc', '-print-file-name=include'], capture_output=True, text=True).stdout.strip()
        if not os.path.isdir(gcc_inc):
            die('cannot find the gcc builtin include dir (gcc -print-file-name=include)')
        r = self.root
        self.flags = ['-nostdinc', '-D__KERNEL__', '-ffreestanding', '-std=gnu11', '-include', 'linux/kconfig.h', '-include', 'linux/types.h',
                      '-DCONFIG_64BIT=1', '-DCONFIG_X86_64=1', '-DCONFIG_HZ=250',
                      '-isystem', gcc_inc, '-I', r + '/include', '-I', r + '/include/uapi', '-I', r + '/fs/ext4',
                      '-I', r, '-I', self.stubdir]
        self.index = ci.Index.create()

    # arch headers the pinned checkout lacks (no arch/ tree). x86_64 uses the generic version of these.
    GENERIC = {'asm/types.h': '#include <asm-generic/types.h>',
               'asm/bitsperlong.h': '#define __BITS_PER_LONG 64\n#include <asm-generic/bitsperlong.h>',
               'asm/posix_types.h': '#include <asm-generic/posix_types.h>',
               'asm/byteorder.h': '#include <linux/byteorder/little_endian.h>',
               'asm/ioctl.h': '#include <asm-generic/ioctl.h>'}

    def add_stub(self, name):
        stub = os.path.join(self.stubdir, name)
        os.makedirs(os.path.dirname(stub), exist_ok=True)
        with open(stub, 'w') as fh:
            fh.write(self.GENERIC.get(name, '') + '\n')
        self.stubbed.append(name)

    def seed(self, path):
        """One `gcc -M -MG` pass lists the headers it cannot find, so most stubs are made without re-parsing."""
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
        if not os.path.isfile(path):
            die('file not found: ' + rel)
        for g in self.GENERIC:   # the generic ones carry real content: make them first
            if g not in self.stubbed:
                self.add_stub(g)
        self.seed(path)
        for _ in range(500):
            tu = self.index.parse(path, args=['-x', 'c', '-target', 'x86_64-linux-gnu', '-ferror-limit=0',
                                              '-fparse-all-comments'] + self.flags)
            fatal = [d for d in tu.diagnostics if d.severity >= ci.Diagnostic.Fatal]
            if not fatal:
                return tu
            m = re.match(r"'(.+)' file not found", fatal[0].spelling)
            if not m:
                die('fatal parse error in %s: %s' % (rel, fatal[0].spelling))
            self.add_stub(m.group(1))
        die('too many missing includes in ' + rel)

    def preprocess(self, rel):
        """gcc -E -P output of the file, with the same flags and the same stubs."""
        out = subprocess.run(['gcc', '-E', '-P', '-x', 'c', '-w'] + self.flags + [os.path.join(self.root, rel)],
                             capture_output=True, text=True)
        # the unconfigured tree makes gcc report #error / division problems outside the structs; only the text is used
        if not out.stdout.strip():
            die('gcc -E produced nothing for %s:\n%s' % (rel, out.stderr[-1500:]))
        return out.stdout


# ------------------------------------------------------------------ clang side

def inner_record(t, parent):
    """The record declaration of type t when it is defined inside `parent` (anonymous or tagged), else None."""
    d = t.get_canonical().get_declaration()
    if d.kind in (CK.STRUCT_DECL, CK.UNION_DECL) and d.is_definition():
        # in C a tagged struct defined inside another still has the file as its semantic parent: test the source extent
        a, b = d.extent, parent.extent
        if (a.start.file and b.start.file and a.start.file.name == b.start.file.name
                and b.start.offset <= a.start.offset and a.end.offset <= b.end.offset and d != parent):
            return d
    return None


def find_struct(tu, rel, name, root):
    """Definition cursor of struct/typedef `name` located in file `rel`."""
    want = os.path.normpath(os.path.join(root, rel))
    hit = None
    for c in tu.cursor.walk_preorder():
        if c.location.file is None or os.path.normpath(c.location.file.name) != want:
            continue
        if c.kind == CK.STRUCT_DECL and c.spelling == name and c.is_definition():
            return c
        if c.kind == CK.TYPEDEF_DECL and c.spelling == name:
            d = c.underlying_typedef_type.get_canonical().get_declaration()
            if d.kind == CK.STRUCT_DECL and d.is_definition():
                hit = d
    return hit


def leaves(parent, base_bits, prefix):
    """Yield (path, cursor, bit offset) for every leaf field of record declaration `parent`.
    Records defined inside it (anonymous or tagged, e.g. `struct dx_root_info {...} info;`) are expanded;
    fields whose type is defined elsewhere are leaves."""
    for f in parent.type.get_fields():
        off = base_bits + f.get_field_offsetof()
        path = prefix + ([f.spelling] if f.spelling else [])
        inner = inner_record(f.type, parent)
        if inner is not None:
            yield from leaves(inner, off, path)
        else:
            yield path, f, off


def type_bits(f):
    t = f.type
    if f.is_bitfield():
        return f.get_bitfield_width()
    s = t.get_size()
    if s < 0:
        s = 0   # flexible array: no storage
    return s * 8


def comment_for(lines, f):
    """The trailing comment on the field's last line, else the comment block directly above."""
    end = f.extent.end.line
    line = lines[end - 1]
    after = line[f.extent.end.column - 1:] if f.extent.end.line == end else ''
    m = re.search(r'/\*(.*?)(\*/|$)', after) or re.search(r'//(.*)$', after)
    if m:
        txt = m.group(1).strip()
        if re.fullmatch(r'[0-9A-Fa-fx]+', txt):  # a /*68*/ offset marker
            txt = ''
        if txt:
            return txt
    # a comment on the line(s) above that ends there
    i = f.extent.start.line - 2
    block = []
    while i >= 0 and lines[i].strip():
        s = lines[i].strip()
        if s.startswith(('*', '/*', '//')) or s.endswith('*/'):
            block.insert(0, s)
            i -= 1
            if s.startswith(('/*', '//')):
                break
        else:
            break
    txt = ' '.join(re.sub(r'^(/\*+|\*+/|\*|//)\s*|\s*\*+/$', '', b).strip() for b in block).strip()
    return txt


# ------------------------------------------------------------------ gcc side (independent leaf count)

def strip_attrs(s):
    # __attribute__ ((...)) with balanced parentheses
    while True:
        m = re.search(r'__attribute__\s*\(\(', s)
        if not m:
            return s
        depth, i = 2, m.end()
        while depth and i < len(s):
            depth += {'(': 1, ')': -1}.get(s[i], 0)
            i += 1
        s = s[:m.start()] + ' ' + s[i:]


def matching(s, i):
    """Index just after the brace that closes the one opened at s[i-1]."""
    depth = 1
    while depth:
        c = s[i]
        depth += {'{': 1, '}': -1}.get(c, 0)
        i += 1
    return i


def count_leaves_text(body):
    """Leaf members of a struct body (text between the braces). Anonymous records are expanded,
    named inner records are not (a named struct type is a leaf)."""
    body = strip_attrs(body)
    n, i, member_start = 0, 0, 0
    depth_paren = 0
    while i < len(body):
        c = body[i]
        if c == '{':
            end = matching(body, i + 1)
            inner = body[i + 1:end - 1]
            head = body[member_start:i]
            tail_end = body.index(';', end)
            declarators = body[end:tail_end]
            n += count_leaves_text(inner)   # a record defined inside (anonymous or tagged) is expanded
            i = tail_end + 1
            member_start = i
            continue
        if c == ';':
            n += count_declarators(body[member_start:i])
            member_start = i + 1
        i += 1
    return n


def count_declarators(s):
    s = s.strip()
    if not s:
        return 0
    # split on commas outside () and []
    parts, depth, cur = [], 0, ''
    for c in s:
        if c in '([':
            depth += 1
        elif c in ')]':
            depth -= 1
        if c == ',' and depth == 0:
            parts.append(cur)
            cur = ''
        else:
            cur += c
    parts.append(cur)
    return len([p for p in parts if p.strip()])


def text_leaf_count(pp, name, typedef_ok=True):
    m = re.search(r'\bstruct\s+' + re.escape(name) + r'\s*(__attribute__\s*\(\(.*?\)\)\s*)?\{', pp)
    if not m:
        m2 = re.search(r'\btypedef\s+struct\s*\{', pp)
        found = None
        for mm in re.finditer(r'\btypedef\s+struct\s*(__attribute__\s*\(\(.*?\)\)\s*)?\{', pp):
            end = matching(pp, mm.end())
            if re.match(r'\s*(__attribute__\s*\(\(.*?\)\)\s*)?' + re.escape(name) + r'\s*;', pp[end:]):
                found = (mm.end(), end)
                break
        if not found:
            return None
        return count_leaves_text(pp[found[0]:found[1] - 1])
    end = matching(pp, m.end())
    return count_leaves_text(pp[m.end():end - 1])


# ------------------------------------------------------------------ main work

def extract(k, rel, names, pp_cache, lines_cache):
    tu = k.parse(rel)
    if rel not in pp_cache:
        pp_cache[rel] = k.preprocess(rel)
        with open(os.path.join(k.root, rel), encoding='utf-8', errors='replace') as fh:
            lines_cache[rel] = fh.read().replace('\r\n', '\n').split('\n')
    pp, lines = pp_cache[rel], lines_cache[rel]
    rows, checks = [], []
    for name in names:
        d = find_struct(tu, rel, name, k.root)
        if d is None:
            die('struct not found: %s in %s' % (name, rel))
        t = d.type
        size = t.get_size()
        if size <= 0:
            die('struct %s has no size (%d): unresolved types' % (name, size))
        fl = list(leaves(d, 0, []))
        if not fl:
            die('struct %s in %s has no fields for clang (size %d): its definition did not parse' % (name, rel, size))
        bad = [p for p, f, o in fl if f.type.kind == TK.INVALID or (f.type.get_size() < 0 and f.type.kind != TK.INCOMPLETEARRAY)]
        if bad:
            die('struct %s: fields with unresolved types: %s' % (name, bad))
        last_end = max(o + type_bits(f) for p, f, o in fl)
        pad = size * 8 - last_end
        align = t.get_align() * 8
        ok_layout = 0 <= pad < max(align, 8)
        text_n = text_leaf_count(pp, name)
        ok_count = text_n == len(fl)
        checks.append((name, size, len(fl), text_n, pad // 8, ok_layout and ok_count))
        for path, f, off in fl:
            if f.location.file is None:
                die('field without location: %s.%s' % (name, '.'.join(path)))
            floc = os.path.relpath(f.location.file.name, k.root).replace('\\', '/')
            cm = comment_for(lines, f) if floc == rel else ''
            ftype = f.type.spelling
            if f.is_bitfield():
                ftype += ':%d' % f.get_bitfield_width()
            rows.append(('%s.%s' % (name, '.'.join(path)), name, '.'.join(path), ftype, cm,
                         '%s:%d' % (floc, f.location.line), str(off // 8) if off % 8 == 0 else '%d.%d' % (off // 8, off % 8),
                         str(type_bits(f) // 8) if type_bits(f) % 8 == 0 and not f.is_bitfield() else '%db' % type_bits(f)))
    return rows, checks


def discover(k, known, out):
    """Structs in the on-disk areas that look on-disk and are not in `known`."""
    files = []
    for d in DISCOVER_DIRS:
        files += sorted(glob.glob(os.path.join(k.root, d, '*.[ch]')))
    files = [os.path.relpath(f, k.root).replace('\\', '/') for f in files] + DISCOVER_EXTRA
    seen, found = set(), []
    for rel in files:
        if not os.path.isfile(os.path.join(k.root, rel)):
            continue
        tu = k.parse(rel)
        want = os.path.normpath(os.path.join(k.root, rel))
        for c in tu.cursor.walk_preorder():
            if c.kind != CK.STRUCT_DECL or not c.is_definition() or c.is_anonymous() or c.location.file is None:
                continue
            if os.path.normpath(c.location.file.name) != want:
                continue
            fields = list(c.type.get_fields())
            le = [f for f in fields if re.search(r'__(le|be)(16|32|64)\b', f.type.spelling)]
            packed = any(a.kind == CK.PACKED_ATTR for a in c.get_children())
            if not (le or packed or 'disk' in c.spelling):
                continue
            key = (c.spelling, rel)
            if key in seen:
                continue
            seen.add(key)
            if c.spelling in known:
                continue
            found.append((c.spelling, rel, c.location.line, len(fields), len(le), 'packed' if packed else '',
                          c.type.get_size()))
    with open(out, 'w', encoding='utf-8', newline='\n') as f:
        f.write('struct\tfile\tline\tfields\tle_be_fields\tpacked\tsize\n')
        for r in sorted(found):
            f.write('\t'.join(str(x) for x in r) + '\n')
    return found


def main():
    ap = argparse.ArgumentParser()
    src = os.environ.get('CORPUS_SRC', os.path.expanduser('~/.cache/corpus-src'))
    ap.add_argument('--linux', default=os.path.join(src, 'linux', 'v7.3'))
    ap.add_argument('--e2fsprogs', default=os.path.join(src, 'e2fsprogs', 'v1.47.4'))
    ap.add_argument('--out', default='catalog/ext4/anchors/struct-fields.tsv')
    ap.add_argument('--discover', help='write the report of unlisted on-disk-looking structs here')
    ap.add_argument('--extra', action='append', default=[], help='rel:name,name additional struct to include')
    args = ap.parse_args()
    if not os.path.isdir(args.linux):
        die('linux root not found: ' + args.linux)
    structs = [(r, list(n)) for r, n in STRUCTS]
    for e in args.extra:
        rel, names = e.split(':')
        structs.append((rel, names.split(',')))

    k = Kernel(args.linux)
    pp_cache, lines_cache = {}, {}
    allrows, allchecks, nstruct = [], [], 0
    for rel, names in structs:
        rows, checks = extract(k, rel, names, pp_cache, lines_cache)
        allrows += rows
        allchecks += checks
    print('self-check (struct, size, clang leaves, gcc-text leaves, tail pad bytes, ok):')
    for c in allchecks:
        print('  %-30s %5d %4d %4d %3d %s' % c)
    fails = [c for c in allchecks if not c[5]]
    print('stubbed includes (empty, except the generic asm/ ones): %d' % len(k.stubbed))
    print('  ' + ' '.join(sorted(set(k.stubbed))))
    print('structs: %d, fields: %d, self-check failures: %d' % (len(allchecks), len(allrows), len(fails)))
    if args.discover:
        found = discover(k, {n for _, ns in structs for n in ns}, args.discover)
        print('discover: %d unlisted on-disk-looking structs -> %s' % (len(found), args.discover))
        print('stubbed after discover: %d' % len(set(k.stubbed)))
    shutil.rmtree(k.stubdir, ignore_errors=True)
    if fails:
        die('self-check failed for: ' + ', '.join(c[0] for c in fails))
    keys = [r[0] for r in allrows]
    if len(keys) != len(set(keys)):
        die('duplicate item keys')
    with open(args.out, 'w', encoding='utf-8', newline='\n') as f:
        f.write('item\tstruct\tfield\ttype\tcomment\tsource\toffset\tsize\n')
        for r in allrows:
            f.write('\t'.join(x.replace('\t', ' ').replace('\n', ' ') for x in r) + '\n')


if __name__ == '__main__':
    main()
