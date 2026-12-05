#!/usr/bin/env python3
"""Anchor list `enum-values`: values stored in on-disk fields (superblock state, errors, hash versions, journal block types, ...).

Run inside WSL with the venv that has libclang (gcc is needed for the preprocessor):
    ~/.venvs/corpus/bin/python enum-values.py [--linux DIR] [--e2fsprogs DIR] [--out FILE]

Method (no regex parsing of C):
  * `#define` constants: the real preprocessor (`gcc -E -dD`) run on the header with its `#include` lines blanked
    (line numbers are kept), then filtered by the list's name patterns. Function-like macros are dropped.
  * `enum { ... }` members: libclang (`enum_value`), so implicit values, nested enums and anonymous enums are handled by a C parser.
Self-checks (any failure exits non-zero):
  1. every (file, pattern) entry must yield at least one item and every file must exist;
  2. defines: the set of names found by the preprocessor must equal the set found by a plain line scan for
     `#define <NAME>` (object-like) matching the pattern, except names the scan finds only inside inactive `#if` blocks are
     reported (and fail unless listed in KNOWN_INACTIVE);
  3. enums: gcc compiles the header with `_Static_assert(NAME == value)` for every member read by libclang; any mismatch fails;
  4. the line named in `source` must contain the item's name.
The rows are the same `item field value comment source` columns as the old list.

At older tags (`--at-tag`): the extractor reads the v7.3 layout, so a tree other than the pin needs an exported copy of the tag
(`git -c core.protectNTFS=false archive <tag> | tar -x -C <dir>` on Windows). With `--at-tag` an item, file or table that the tag
does not have is reported as `ABSENT: ...` on stdout and skipped, self-check mismatches are printed as `NOTE: ...` instead of
failing, and the rows that were found are still written. Without it nothing changes (exit non-zero on any failure).
"""
import argparse
import os
import re
import subprocess
import sys
import tempfile

# (file, name regex, field it is stored in[, 'e' = e2fsprogs tree]); same coverage as the previous extractor.
ENUM_PREFIXES = [
    ('fs/ext4/ext4.h', r'EXT4_(VALID|ERROR|ORPHAN)_FS|EXT4_FC_REPLAY', 's_state'),
    ('fs/ext4/ext4.h', r'EXT4_ERRORS_\w+', 's_errors'),
    ('fs/ext4/ext4.h', r'EXT4_OS_\w+', 's_creator_os'),
    ('fs/ext4/ext4.h', r'EXT4_(GOOD_OLD|DYNAMIC)_REV', 's_rev_level'),
    ('fs/ext4/ext4.h', r'EXT4_DEFM_\w+', 's_default_mount_opts'),
    ('fs/ext4/ext4.h', r'EXT2_FLAGS_\w+', 's_flags'),
    ('fs/ext4/ext4.h', r'DX_HASH_\w+', 's_def_hash_version / dx_root_info.hash_version'),
    ('fs/ext4/ext4.h', r'EXT4_ENC_\w+', 's_encoding / s_encoding_flags'),
    ('fs/ext4/ext4.h', r'EXT4_CRC32C_CHKSUM', 's_checksum_type'),
    ('fs/ext4/ext4.h', r'EXT4_BG_\w+', 'bg_flags'),
    ('fs/ext4/ext4.h', r'EXT4_MMP_\w+', 'mmp_struct'),
    ('fs/ext4/ext4.h', r'EXT4_ERR_\w+', 's_first_error_errcode / s_last_error_errcode'),
    ('fs/ext4/ext4.h', r'EXT4_\w+_MAGIC|EXT4_SUPER_MAGIC', 'magic'),
    ('fs/ext4/ext4.h', r'EXT4_FT_DIR_CSUM', 'dirent tail'),
    ('fs/ext4/ext4_extents.h', r'EXT4_EXT_MAGIC|EXT_\w+_MAX_LEN', 'extent'),
    ('fs/ext4/xattr.h', r'EXT4_XATTR_MAGIC|EXT4_XATTR_\w+', 'xattr'),
    ('fs/ext4/fast_commit.h', r'EXT4_FC_TAG_\w+', 'fast commit tag'),
    ('fs/ext4/fast_commit.h', r'EXT4_FC_REASON_\w+', 'fast commit ineligibility reason'),
    ('include/linux/jbd2.h', r'JBD2_(\w+_BLOCK|MAGIC_NUMBER|CRC32_CHKSUM|MD5_CHKSUM|SHA1_CHKSUM|CRC32C_CHKSUM|FLAG_\w+|USERS_MAX|\w+_CHKSUM_SIZE)', 'journal'),
    ('include/linux/jbd2.h', r'JBD2_SUPERBLOCK_V\d', 'journal block type (superblock v1 / v2)'),
    ('include/linux/jbd2.h', r'JBD2_MIN_JOURNAL_BLOCKS|JBD2_DEFAULT_FAST_COMMIT_BLOCKS', 'journal size'),
    ('fs/ext4/ext4.h', r'EXT4_(DEF_RESUID|DEF_RESGID|DEF_PROJID|DFL_\w+)', 's_def_resuid / s_def_resgid / s_checkinterval / s_max_mnt_count defaults'),
    ('fs/ext4/ext4.h', r'EXT4_(NDIR_BLOCKS|IND_BLOCK|DIND_BLOCK|TIND_BLOCK|DIR_PAD)', 'i_block slots / dirent padding'),
    ('fs/ext4/acl.h', r'EXT4_ACL_VERSION', 'ext4_acl_header.a_version'),
    ('fs/ext4/hash.c', r'DELTA|K[123]', 'htree hash algorithm constants'),
    ('fs/ext4/inline.c', r'EXT4_INLINE_\w+', 'inline directory layout'),
    ('fs/ext4/orphan.c', r'EXT4_MAX_ORPHAN_FILE_BLOCKS', 'orphan file size'),
    ('fs/ext4/xattr.c', r'(NAME|VALUE|BLOCK)_HASH_SHIFT', 'xattr entry / block hash'),
    ('fs/crypto/fname.c', r'FSCRYPT_FNAME_\w+', 'encrypted filename'),
    ('fs/crypto/fscrypt_private.h', r'HKDF_CONTEXT_\w+|FSCRYPT_FNAME_\w+', 'fscrypt key derivation / filename'),
    ('include/uapi/linux/ext4.h', r'EXT4_GOING_FLAGS_\w+', 'EXT4_IOC_SHUTDOWN flags'),
    ('include/uapi/linux/ext4.h', r'EXT4_IOC_CHECKPOINT_FLAG_\w+', 'EXT4_IOC_CHECKPOINT flags'),
    ('lib/ext2fs/ext2_fs.h', r'EXT3_JNL_BACKUP_BLOCKS', 's_jnl_blocks (journal inode i_block backup)', 'e'),
    ('lib/ext2fs/ext2_fs.h', r'EXT2_HASH_\w+', 's_def_hash_version (e2fsprogs names)', 'e'),
    ('lib/ext2fs/ext2_fs.h', r'EXT2_FLAGS_(IS_SNAPSHOT|FIX_SNAPSHOT|FIX_EXCLUDE)', 's_flags (e2fsprogs only)', 'e'),
    ('lib/ext2fs/ext2_fs.h', r'EXT4_(ENCRYPTION_MODE|\w+_KEY_SIZE|KEY_DESCRIPTOR_SIZE|MAX_SALT_SIZE|PBKDF2_ITERATIONS|CRYPTO_BLOCK_SIZE|MAX_PASSPHRASE_SIZE)\w*', 'pre-fscrypt ext4 encryption context', 'e'),
    ('lib/ext2fs/ext2_fs.h', r'EXT2_(MIN_DESC_SIZE\w*|MIN_BLOCK_LOG_SIZE|MAX_BLOCK_LOG_SIZE|MAX_CLUSTER_LOG_SIZE|LABEL_LEN)', 'format limits', 'e'),
    ('lib/ext2fs/kernel-jbd.h', r'JBD2_FC_BLOCK', 'journal block type (fast commit, e2fsprogs)', 'e'),
    ('lib/support/quotaio.h', r'QFMT_VFS_\w+', 'quota format id', 'e'),
    ('lib/support/quotaio_v2.h', r'V2_VERSION_\w+', 'quota file version', 'e'),
    ('lib/support/quotaio_tree.h', r'QT_\w+', 'quota tree', 'e'),
    ('include/uapi/linux/fscrypt.h', r'FSCRYPT_(MODE|POLICY|CONTEXT|KEY_IDENTIFIER|KEY_DESCRIPTOR)\w*', 'fscrypt'),
    ('fs/crypto/fscrypt_private.h', r'FSCRYPT_CONTEXT_\w+|FSCRYPT_FILE_NONCE_SIZE|FS_KEY_DERIVATION_NONCE_SIZE', 'fscrypt context'),
    ('include/uapi/linux/fsverity.h', r'FS_VERITY_HASH_ALG_\w+', 'fsverity descriptor'),
    ('fs/quota/quotaio_v2.h', r'V2_\w+', 'quota file'),
]

# Names a plain line scan sees but the preprocessor does not (inside an inactive #if, or #undef'd). Filled in only after
# looking at the reported names; every entry says why.
KNOWN_INACTIVE = {}

COMMENT_RE = re.compile(r'/\*(.*?)(\*/|$)')


def read_lines(path):
    with open(path, encoding='utf-8', errors='replace') as f:
        return f.read().replace('\r\n', '\n').split('\n')


def trailing_comment(lines, lineno):
    """Comment on the source line (or, for an uncommented define, one that starts the next line)."""
    line = lines[lineno - 1]
    m = COMMENT_RE.search(line)
    if m:
        return m.group(1).strip()
    m = re.search(r'//(.*)$', line)
    if m:
        return m.group(1).strip()
    if lineno < len(lines) and lines[lineno].strip().startswith('/*'):
        m = COMMENT_RE.search(lines[lineno])
        if m:
            return m.group(1).strip()
    return ''


class Header:
    """One header with its `#include` lines blanked (same line numbers), plus the real preprocessor / parser results."""

    def __init__(self, root, rel, tmpdir):
        self.root, self.rel = root, rel
        self.lines = read_lines(os.path.join(root, rel))
        blanked = ['' if re.match(r'\s*#\s*include\b', l) else l for l in self.lines]
        self.path = os.path.join(tmpdir, rel.replace('/', '__'))
        with open(self.path, 'w', encoding='utf-8', newline='\n') as f:
            f.write('\n'.join(blanked))
        self._defs = None
        self._enums = None

    def defines(self):
        """[(name, value, line)] of object-like macros, in order, from `gcc -E -dD`."""
        if self._defs is None:
            out = subprocess.run(['gcc', '-E', '-dD', '-nostdinc', '-x', 'c', '-w', '-D__KERNEL__', '-DIS_ENABLED(x)=0', self.path],
                                 capture_output=True, text=True)
            if out.returncode != 0:
                print(f'gcc -E failed for {self.rel}:\n{out.stderr[:2000]}', file=sys.stderr)
                sys.exit(2)
            res, cur, cur_file = [], 0, None
            for raw in out.stdout.split('\n'):
                m = re.match(r'# (\d+) "([^"]*)"', raw)
                if m:
                    cur, cur_file = int(m.group(1)), m.group(2)
                    continue
                if cur_file == self.path:
                    d = re.match(r'#define ([A-Za-z_]\w*)(\(?)(?:\s+(.*))?$', raw)
                    if d and not d.group(2):
                        res.append((d.group(1), (d.group(3) or '').strip(), cur))
                cur += 1
            self._defs = res
        return self._defs

    def enums(self):
        """[(name, value, line)] of every enum constant, from libclang."""
        if self._enums is None:
            import clang.cindex as ci
            tu = ci.Index.create().parse(self.path, args=['-nostdinc', '-x', 'c', '-w', '-ferror-limit=0'])
            res = []
            for c in tu.cursor.walk_preorder():
                if c.kind == ci.CursorKind.ENUM_CONSTANT_DECL and c.location.file and c.location.file.name == self.path:
                    res.append((c.spelling, c.enum_value, c.location.line))
            self._enums = res
        return self._enums

    def scan_defines(self, rx):
        """Names from a plain line scan of object-like `#define NAME` lines (independent of the preprocessor)."""
        names = {}
        for i, line in enumerate(self.lines, 1):
            m = re.match(r'\s*#\s*define\s+([A-Za-z_]\w*)(?!\w|\()', line)
            if m and rx.fullmatch(m.group(1)):
                names.setdefault(m.group(1), i)
        return names

    def check_enum_values(self, members):
        """gcc evaluates `NAME == value` for each enum member libclang reported."""
        if not members:
            return []
        src = '\n'.join(self.lines_blanked()) + '\n'
        n_header = src.count('\n')
        for name, value, _ in members:
            src += f'_Static_assert({name} == {value}, "ENUMCHECK {name}");\n'
        p = os.path.join(os.path.dirname(self.path), 'check__' + os.path.basename(self.path) + '.c')
        with open(p, 'w', encoding='utf-8', newline='\n') as f:
            f.write(src)
        out = subprocess.run(['gcc', '-fsyntax-only', '-nostdinc', '-x', 'c', '-w', p], capture_output=True, text=True)
        names = {n for n, _, _ in members}
        bad = []
        for l in out.stderr.split('\n'):
            if 'ENUMCHECK' in l or 'static assertion' in l:
                bad.append(l)
                continue
            m = re.search(r'\W(\w+)\W undeclared', l)
            # only an error on the generated assert lines (after the header) about a member name counts
            if m and m.group(1) in names and int(re.search(r'\.c:(\d+):', l).group(1)) > n_header:
                bad.append(l)
        return bad

    def lines_blanked(self):
        with open(self.path, encoding='utf-8') as f:
            return f.read().split('\n')


def main():
    here = os.path.dirname(os.path.abspath(__file__))
    cs = os.environ.get('CORPUS_SRC') or os.path.expanduser('~/.cache/corpus-src')
    ap = argparse.ArgumentParser()
    ap.add_argument('--linux', default=os.path.join(cs, 'linux', 'v7.3'))
    ap.add_argument('--e2fsprogs', default=os.path.join(cs, 'e2fsprogs', 'v1.47.4'))
    ap.add_argument('--out', default=os.path.normpath(os.path.join(here, '..', '..', '..', '..', 'catalog', 'ext4', 'anchors', 'enum-values.tsv')))
    ap.add_argument('--at-tag', action='store_true', help='report absent files/patterns and failed self-checks instead of exiting; still write rows')
    a = ap.parse_args()

    fail = []
    absent = []
    rows, seen = [], set()
    tmp = tempfile.mkdtemp(prefix='enumvalues-')
    headers = {}
    stats = {'defines': 0, 'enum members': 0, 'scan names checked': 0, 'enum asserts': 0}
    checked_enum_files = set()
    for entry in ENUM_PREFIXES:
        rel, pat, field = entry[:3]
        root, prefix = (a.e2fsprogs, 'e2fsprogs:') if len(entry) > 3 else (a.linux, '')
        if not os.path.exists(os.path.join(root, rel)):
            (absent if a.at_tag else fail).append(f'missing file {rel}')
            continue
        key = (root, rel)
        if key not in headers:
            headers[key] = Header(root, rel, tmp)
        h = headers[key]
        rx = re.compile(pat)
        found = []
        # preprocessor
        defs = [(n, v, ln) for n, v, ln in h.defines() if rx.fullmatch(n)]
        scan = h.scan_defines(rx)
        stats['scan names checked'] += len(scan)
        for n in set(scan) - {n for n, _, _ in defs}:
            if (rel, n) not in KNOWN_INACTIVE:
                fail.append(f'{rel}: `#define {n}` at line {scan[n]} is not seen by the preprocessor (inactive #if / #undef?)')
        for n in {n for n, _, _ in defs} - set(scan):
            fail.append(f'{rel}: preprocessor defines {n} but the line scan does not find it')
        for n, v, ln in defs:
            found.append((n, v, ln))
        stats['defines'] += len(defs)
        # enum members
        ems = [(n, v, ln) for n, v, ln in h.enums() if rx.fullmatch(n)]
        for n, v, ln in ems:
            found.append((n, str(v), ln))
        stats['enum members'] += len(ems)
        if ems and key not in checked_enum_files:
            checked_enum_files.add(key)
        if not found:
            (absent if a.at_tag else fail).append(f'no item for pattern {pat!r} in {rel}')
        for n, v, ln in found:
            if n in seen:
                continue
            seen.add(n)
            if n not in h.lines[ln - 1]:
                # a multi-line define can report a later line; accept it only when the name is within the previous lines
                if not any(n in h.lines[k] for k in range(max(0, ln - 4), ln)):
                    fail.append(f'{rel}:{ln} does not contain {n}')
            rows.append((n, field, v, trailing_comment(h.lines, ln), f'{prefix}{rel}:{ln}'))

    # enum value check, once per header, over all members read from it (not only the matching ones)
    for (root, rel), h in headers.items():
        members = h.enums()
        if not members:
            continue
        bad = h.check_enum_values(members)
        stats['enum asserts'] += len(members)
        for b in bad:
            fail.append(f'enum check {rel}: {b.strip()}')

    print(f'items: {len(rows)}; ' + '; '.join(f'{k}: {v}' for k, v in stats.items()))
    for x in absent:
        print('ABSENT: ' + x)
    if fail and a.at_tag:
        for f in fail:
            print('NOTE: ' + f)
    elif fail:
        print('SELF-CHECK FAILED:', file=sys.stderr)
        for f in fail:
            print('  ' + f, file=sys.stderr)
        sys.exit(1)
    else:
        print('self-check passed: preprocessor names == line-scan names; clang enum values confirmed by gcc _Static_assert')
    with open(a.out, 'w', encoding='utf-8', newline='\n') as f:
        f.write('item\tfield\tvalue\tcomment\tsource\n')
        for r in rows:
            f.write('\t'.join(str(c).replace('\t', ' ').replace('\n', ' ') for c in r) + '\n')
    print(f'wrote {a.out}')


if __name__ == '__main__':
    main()
