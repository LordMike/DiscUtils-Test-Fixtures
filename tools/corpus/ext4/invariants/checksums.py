#!/usr/bin/env python3
"""Invariant source list `checksums`: every checksummed on-disk structure of ext4 and jbd2, with the functions that verify,
set and compute its checksum in the kernel and in e2fsprogs.

Run under the WSL venv that has libclang (clang.cindex):
    wsl -d Ubuntu -- ~/.venvs/corpus/bin/python tools/corpus/ext4/invariants/checksums.py \
        --linux DIR --e2fsprogs DIR [--out FILE] [--struct-fields FILE] [--log FILE] [--jobs N] [--dump]

Method
  * Each .c file of the kernel scope (fs/ext4, fs/jbd2) and of the e2fsprogs scope (lib/ext2fs, e2fsck, misc) is parsed by
    libclang as a translation unit (kernel: -D__KERNEL__ x86_64, unconfigured tree; headers the pinned checkout lacks are
    stubbed with empty files, generated e2fsprogs headers are made from their .in files or stubbed). Function definitions and
    call expressions are read from the AST, so macro-expanded calls and inline functions in headers (`include/linux/jbd2.h`,
    `fs/ext4/ext4.h`) are seen. `*-test.c` kunit files are not parsed: they `#include` the real .c files.
  * ROWS below is the structure table. The structure names, the struct fields and the function names in it are typed once;
    the script then checks them against the source:
      - every named function must be defined in the named file (libclang), else the script exits non-zero;
      - every named struct field must be in struct-fields.tsv (its version is recorded in the log);
      - `algorithm` and `feature_gate` are not typed: they are read from the calls inside the row's functions
        (ext4_chksum/jbd2_chksum/crc16/crc32_be/ext2fs_crc* give the algorithm; `*_has_feature_*` and the `has_csum` helpers,
        expanded one level, give the gate).
  * Self-checks (any failure exits non-zero):
      1. every function defined in scope whose name contains `csum_verify` or `csum_set` is in exactly one row;
      2. every function in scope that calls a checksum primitive (ext4_chksum, jbd2_chksum, crc16, crc32c, crc32_be,
         ext2fs_crc32c_le, ext2fs_crc16, ext2fs_crc32_be) is in exactly one row, or in ASIDE with a reason;
      3. every caller of a row's compute function is in that row (so an inline verify or set site cannot be missed);
      4. every struct field whose name ends in csum, checksum, chksum or crc (with an optional _lo/_hi) in struct-fields.tsv
         is in exactly one row;
      5. independent text method: the `csum_verify` / `csum_set` definitions found by a regular expression over the source
         text, and the call counts of the checksum primitives found by a regular expression over comment-stripped text,
         equal the libclang results per file.
  * Exits non-zero when an expected file, function or field is missing.
"""
import argparse
import concurrent.futures as cf
import hashlib
import os
import re
import shutil
import subprocess
import sys
import tempfile

import clang.cindex as ci
from clang.cindex import CursorKind as CK

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(SCRIPT_DIR, '..', '..', '..', '..'))

# ------------------------------------------------------------------ scope

KERNEL_DIRS = ['fs/ext4', 'fs/jbd2']
KERNEL_HEADERS = ['include/linux/jbd2.h']          # headers whose definitions count as in scope besides KERNEL_DIRS/*.h
E2_DIRS = ['lib/ext2fs', 'e2fsck', 'misc', 'debugfs']

PRIMS = {'ext4_chksum', 'jbd2_chksum', 'crc16', 'crc32c', 'crc32_be', 'crc32_le', 'ext2fs_crc32c_le', 'ext2fs_crc16',
         'ext2fs_crc32_be'}
ALGO = {'ext4_chksum': 'crc32c', 'jbd2_chksum': 'crc32c', 'crc32c': 'crc32c', 'ext2fs_crc32c_le': 'crc32c',
        'crc16': 'crc16', 'ext2fs_crc16': 'crc16', 'crc32_be': 'crc32 (big-endian)', 'ext2fs_crc32_be': 'crc32 (big-endian)',
        'crc32_le': 'crc32 (little-endian)'}
PRED_RE = re.compile(r'^(ext4|jbd2|ext2fs)_(journal_)?has_(feature_\w+|csum\w*|group_desc_csum|\w*csum\w*)$|^jbd2_has_feature_\w+$')
EXPAND_RE = re.compile(r'has_(csum|group_desc)|has_\w*csum')
PREFILTER = re.compile(r'csum|chksum|crc16|crc32c|crc32_be')
VERIFY_RE = re.compile(r'csum_verify|csum_set')

# ------------------------------------------------------------------ the structure table
# keys: item, fields (struct-fields.tsv keys), kv/ks/kc/kx: kernel verify/set/compute/other users of the compute function,
# ev/es/ec/ex: the same for e2fsprogs, notes. A function is written `<file relative to the source root>:<function>`.
# Where the source has no function of its own for a role (inline compare, trigger), the function that holds the code is named.
K = 'fs/ext4/'
J = 'fs/jbd2/'
E = 'lib/ext2fs/csum.c:'
ROWS = [
    dict(item='superblock', fields=['ext4_super_block.s_checksum'],
         kv=[K + 'super.c:ext4_superblock_csum_verify', K + 'super.c:ext4_verify_csum_type', K + 'super.c:ext4_get_journal_blkdev'],
         ks=[K + 'super.c:ext4_superblock_csum_set', K + 'ioctl.c:ext4_update_backup_sb', K + 'resize.c:ext4_set_block_group_nr'],
         kc=[K + 'super.c:ext4_superblock_csum'], kx=[],
         ev=[E + 'ext2fs_superblock_csum_verify', E + 'ext2fs_verify_csum_type'], es=[E + 'ext2fs_superblock_csum_set'],
         ec=[E + 'ext2fs_superblock_csum'],
         notes='s_checksum_type selects the algorithm; the kernel and e2fsprogs accept only crc32c'),
    dict(item='group_desc', fields=['ext4_group_desc.bg_checksum'],
         kv=[K + 'super.c:ext4_group_desc_csum_verify'], ks=[K + 'super.c:ext4_group_desc_csum_set'],
         kc=[K + 'super.c:ext4_group_desc_csum'], kx=[K + 'super.c:ext4_check_descriptors', K + 'super.c:__ext4_remount'],
         ev=[E + 'ext2fs_group_desc_csum_verify'], es=[E + 'ext2fs_group_desc_csum_set'], ec=[E + 'ext2fs_group_desc_csum'],
         ex=['debugfs/set_fields.c:parse_gd_csum', 'e2fsck/super.c:check_super_block', 'misc/dumpe2fs.c:list_desc'],
         notes='one function computes both forms: crc32c truncated to 16 bits under metadata_csum, crc16 under gdt_csum'),
    dict(item='inode', fields=['ext4_inode.osd2.linux2.l_i_checksum_lo', 'ext4_inode.i_checksum_hi'],
         kv=[K + 'inode.c:ext4_inode_csum_verify'], ks=[K + 'inode.c:ext4_inode_csum_set'], kc=[K + 'inode.c:ext4_inode_csum'],
         ev=[E + 'ext2fs_inode_csum_verify'], es=[E + 'ext2fs_inode_csum_set'], ec=[E + 'ext2fs_inode_csum'],
         notes=''),
    dict(item='extent_block', fields=['ext4_extent_tail.et_checksum'],
         kv=[K + 'extents.c:ext4_extent_block_csum_verify'], ks=[K + 'extents.c:ext4_extent_block_csum_set'],
         kc=[K + 'extents.c:ext4_extent_block_csum'],
         ev=[E + 'ext2fs_extent_block_csum_verify'], es=[E + 'ext2fs_extent_block_csum_set'], ec=[E + 'ext2fs_extent_block_csum'],
         notes=''),
    dict(item='dirent_tail', fields=['ext4_dir_entry_tail.det_checksum'],
         kv=[K + 'namei.c:ext4_dirblock_csum_verify'], ks=[K + 'namei.c:ext4_dirblock_csum_set'], kc=[K + 'namei.c:ext4_dirblock_csum'],
         ev=[E + 'ext2fs_dirent_csum_verify', E + 'ext2fs_dir_block_csum_verify'], es=[E + 'ext2fs_dirent_csum_set', E + 'ext2fs_dir_block_csum_set'], ec=[E + 'ext2fs_dirent_csum'],
         notes='leaf directory block; ext2fs_dir_block_csum_verify and _set pick this row or htree_tail by block type'),
    dict(item='htree_tail', fields=['dx_tail.dt_checksum'],
         kv=[K + 'namei.c:ext4_dx_csum_verify'], ks=[K + 'namei.c:ext4_dx_csum_set'], kc=[K + 'namei.c:ext4_dx_csum'],
         ev=[E + 'ext2fs_dx_csum_verify'], es=[E + 'ext2fs_dx_csum_set'], ec=[E + 'ext2fs_dx_csum'], ex=['debugfs/htree.c:do_htree_dump', 'debugfs/htree.c:htree_dump_int_block'],
         notes='interior (index) directory block'),
    dict(item='xattr_block', fields=['ext4_xattr_header.h_checksum'],
         kv=[K + 'xattr.c:ext4_xattr_block_csum_verify'], ks=[K + 'xattr.c:ext4_xattr_block_csum_set'],
         kc=[K + 'xattr.c:ext4_xattr_block_csum'],
         ev=[E + 'ext2fs_ext_attr_block_csum_verify'], es=[E + 'ext2fs_ext_attr_block_csum_set'],
         ec=[E + 'ext2fs_ext_attr_block_csum'],
         notes=''),
    dict(item='ea_inode_hash', fields=[],
         kv=[K + 'xattr.c:ext4_xattr_inode_verify_hashes', K + 'xattr.c:ext4_xattr_inode_get_hash'],
         ks=[K + 'xattr.c:ext4_xattr_inode_set_hash'], kc=[K + 'xattr.c:ext4_xattr_inode_hash'], kx=[K + 'xattr.c:ext4_xattr_inode_lookup_create'],
         ev=[], es=['lib/ext2fs/ext_attr.c:xattr_create_ea_inode', 'misc/tune2fs.c:update_ea_inode_hash'], ec=[],
         notes='stored in the atime field of the EA inode (ext4_xattr_inode_get_hash), not in a field named for a checksum'),
    dict(item='block_bitmap', fields=['ext4_group_desc.bg_block_bitmap_csum_lo', 'ext4_group_desc.bg_block_bitmap_csum_hi'],
         kv=[K + 'bitmap.c:ext4_block_bitmap_csum_verify'], ks=[K + 'bitmap.c:ext4_block_bitmap_csum_set'], kc=[],
         ev=[E + 'ext2fs_block_bitmap_csum_verify'], es=[E + 'ext2fs_block_bitmap_csum_set'], ec=[],
         notes='the _hi half exists only when the group descriptor is large enough (EXT4_BG_BLOCK_BITMAP_CSUM_HI_END)'),
    dict(item='inode_bitmap', fields=['ext4_group_desc.bg_inode_bitmap_csum_lo', 'ext4_group_desc.bg_inode_bitmap_csum_hi'],
         kv=[K + 'bitmap.c:ext4_inode_bitmap_csum_verify'], ks=[K + 'bitmap.c:ext4_inode_bitmap_csum_set'], kc=[],
         ev=[E + 'ext2fs_inode_bitmap_csum_verify'], es=[E + 'ext2fs_inode_bitmap_csum_set'], ec=[],
         notes='the _hi half exists only when the group descriptor is large enough (EXT4_BG_INODE_BITMAP_CSUM_HI_END)'),
    dict(item='mmp', fields=['mmp_struct.mmp_checksum'],
         kv=[K + 'mmp.c:ext4_mmp_csum_verify'], ks=[K + 'mmp.c:ext4_mmp_csum_set'], kc=[K + 'mmp.c:ext4_mmp_csum'],
         ev=[E + 'ext2fs_mmp_csum_verify'], es=[E + 'ext2fs_mmp_csum_set'], ec=[E + 'ext2fs_mmp_csum'],
         notes=''),
    dict(item='orphan_file_block', fields=['ext4_orphan_block_tail.ob_checksum'],
         kv=[K + 'orphan.c:ext4_orphan_file_block_csum_verify'], ks=[K + 'orphan.c:ext4_orphan_file_block_trigger'], kc=[],
         ev=['lib/ext2fs/orphan.c:ext2fs_orphan_file_block_csum_verify', 'e2fsck/super.c:process_orphan_block'],
         es=['lib/ext2fs/orphan.c:ext2fs_orphan_file_block_csum_set', 'e2fsck/super.c:reinit_orphan_block', 'lib/ext2fs/orphan.c:mkorphan_proc'],
         ec=['lib/ext2fs/orphan.c:ext2fs_do_orphan_file_block_csum', 'lib/ext2fs/orphan.c:ext2fs_orphan_file_block_csum'],
         notes='no function named csum_set in the kernel: the journal trigger writes the checksum'),
    dict(item='jbd2_superblock', fields=['journal_superblock_s.s_checksum'],
         kv=[J + 'journal.c:journal_check_superblock'], ks=[J + 'journal.c:jbd2_write_superblock',
                                                          J + 'journal.c:jbd2_journal_set_features',
                                                          J + 'journal.c:jbd2_journal_clear_features'],
         kc=[J + 'journal.c:jbd2_superblock_csum'],
         ev=['e2fsck/journal.c:e2fsck_journal_sb_csum_verify', 'debugfs/journal.c:ext2fs_journal_sb_csum_verify'],
         es=['e2fsck/journal.c:e2fsck_journal_sb_csum_set', 'debugfs/journal.c:ext2fs_journal_sb_csum_set'],
         ec=['e2fsck/journal.c:e2fsck_journal_sb_csum', 'debugfs/journal.c:ext2fs_journal_sb_csum'],
         notes='no function named csum_verify or csum_set in the kernel; the compare and the assignment are inline (jbd2_journal_set_features also derives the seed)'),
    dict(item='jbd2_commit', fields=['commit_header.h_chksum'],
         kv=[J + 'recovery.c:jbd2_commit_block_csum_verify', J + 'recovery.c:jbd2_commit_block_csum_verify_partial',
             J + 'recovery.c:calc_chksums'],
         ks=[J + 'commit.c:jbd2_commit_block_csum_set', J + 'commit.c:jbd2_checksum_data'], kc=[],
         ev=['e2fsck/recovery.c:jbd2_commit_block_csum_verify', 'e2fsck/recovery.c:calc_chksums'],
         es=['debugfs/journal.c:jbd2_commit_block_csum_set', 'debugfs/do_journal.c:journal_commit_trans'], ec=[],
         notes='h_chksum[0] holds crc32c of the block under csum v2/v3 and crc32 of descriptor and data blocks under '
               'compat checksum (v1, JBD2_CRC32_CHKSUM); h_chksum_type and h_chksum_size describe it'),
    dict(item='jbd2_block_tail', fields=['jbd2_journal_block_tail.t_checksum'],
         kv=[J + 'recovery.c:jbd2_descriptor_block_csum_verify'], ks=[J + 'journal.c:jbd2_descriptor_block_csum_set'], kc=[],
         ev=['e2fsck/recovery.c:jbd2_descriptor_block_csum_verify'],
         es=['e2fsck/jfs_user.h:jbd2_descriptor_block_csum_set', 'debugfs/journal.c:jbd2_descr_block_csum_set',
             'debugfs/journal.c:jbd2_revoke_csum_set'], ec=[],
         notes='tail of descriptor blocks and revoke blocks: the revoke writer calls jbd2_descriptor_block_csum_set '
               '(fs/jbd2/revoke.c), the revoke reader calls jbd2_descriptor_block_csum_verify'),
    dict(item='jbd2_block_tag', fields=['journal_block_tag3_s.t_checksum', 'journal_block_tag_s.t_checksum'],
         kv=[J + 'recovery.c:jbd2_block_tag_csum_verify'], ks=[J + 'commit.c:jbd2_block_tag_csum_set'], kc=[],
         ev=['e2fsck/recovery.c:jbd2_block_tag_csum_verify'], es=['debugfs/journal.c:jbd2_block_tag_csum_set'], ec=[],
         notes='journal_block_tag3_s (csum v3) holds 32 bits, journal_block_tag_s (csum v2) holds the low 16 bits'),
    dict(item='fc_tail', fields=['ext4_fc_tail.fc_crc'],
         kv=[K + 'fast_commit.c:ext4_fc_replay_scan'], ks=[K + 'fast_commit.c:ext4_fc_write_tail', K + 'fast_commit.c:ext4_fc_reserve_space'],
         kc=[],
         ev=['e2fsck/journal.c:ext4_fc_replay_scan'], es=[], ec=[],
         notes='running crc32c over the tag-length-value records of the fast-commit area; no function named csum_verify '
               'or csum_set'),
]

# functions that call a checksum primitive and are not a structure's verify/set/compute: reason required
SEED = 'derives a checksum seed (crc32c of the UUID or of inode number and generation); the seed is not stored in a checksummed structure'
WRAP = 'wrapper that calls the checksum primitive; its callers are the rows'
UNDO = 'e2undo undo-file format (header_crc, sb_crc, blk_crc, key_crc); not an ext4 or jbd2 on-disk structure'
ASIDE = {
    ('fs/ext4/ext4.h', 'ext4_chksum'): WRAP,
    ('include/linux/jbd2.h', 'jbd2_chksum'): WRAP,
    ('e2fsck/jfs_user.h', 'jbd2_chksum'): WRAP,
    ('fs/ext4/ialloc.c', '__ext4_new_inode'): SEED,
    ('fs/ext4/inode.c', '__ext4_iget'): SEED,
    ('fs/ext4/ioctl.c', 'ext4_reset_inode_seed'): SEED,
    ('fs/ext4/super.c', 'ext4_init_metadata_csum'): SEED,
    ('fs/jbd2/journal.c', 'journal_load_superblock'): SEED,
    ('e2fsck/journal.c', 'e2fsck_journal_load'): SEED,
    ('debugfs/journal.c', 'ext2fs_journal_load'): SEED,
    ('debugfs/do_journal.c', 'update_journal_csum'): SEED,
    ('lib/ext2fs/csum.c', 'ext2fs_init_csum_seed'): SEED,
    ('misc/mke2fs.c', 'main'): SEED + ' (s_checksum_seed)',
    ('misc/tune2fs.c', 'update_feature_set'): SEED,
    ('lib/ext2fs/undo_io.c', 'check_filesystem'): UNDO,
    ('lib/ext2fs/undo_io.c', 'try_reopen_undo_file'): UNDO,
    ('lib/ext2fs/undo_io.c', 'undo_write_tdb'): UNDO,
    ('lib/ext2fs/undo_io.c', 'write_undo_indexes'): UNDO,
    ('misc/e2undo.c', 'check_filesystem'): UNDO,
    ('misc/e2undo.c', 'main'): UNDO,
}


for _r in ROWS:
    for _k in ('kv', 'ks', 'kc', 'kx', 'ev', 'es', 'ec', 'ex'):
        _r.setdefault(_k, [])


def die(msg):
    print('FAIL: ' + msg, file=sys.stderr)
    sys.exit(1)


# ------------------------------------------------------------------ parsing

class Env:
    """Parse environment for one source tree: include paths and a directory of stub headers."""

    def __init__(self, kind, root):
        self.kind = kind
        self.root = os.path.abspath(root)
        self.stubdir = tempfile.mkdtemp(prefix='corpus-csum-%s-' % kind)
        self.stubbed = []
        gcc_inc = subprocess.run(['gcc', '-print-file-name=include'], capture_output=True, text=True).stdout.strip()
        if not os.path.isdir(gcc_inc):
            die('cannot find the gcc builtin include dir')
        r = self.root
        if kind == 'linux':
            self.flags = ['-nostdinc', '-D__KERNEL__', '-ffreestanding', '-std=gnu11', '-include', 'linux/kconfig.h',
                          '-include', 'linux/types.h', '-DCONFIG_64BIT=1', '-DCONFIG_X86_64=1', '-DCONFIG_HZ=250',
                          '-isystem', gcc_inc, '-I', r + '/include', '-I', r + '/include/uapi', '-I', r + '/fs/ext4', '-I', r,
                          '-I', self.stubdir]
            for g, body in {'asm/types.h': '#include <asm-generic/types.h>',
                            'asm/bitsperlong.h': '#define __BITS_PER_LONG 64\n#include <asm-generic/bitsperlong.h>',
                            'asm/posix_types.h': '#include <asm-generic/posix_types.h>',
                            'asm/byteorder.h': '#include <linux/byteorder/little_endian.h>',
                            'asm/ioctl.h': '#include <asm-generic/ioctl.h>'}.items():
                self.add_stub(g, body)
        else:
            self.flags = ['-std=gnu11', '-D_GNU_SOURCE', '-isystem', gcc_inc, '-DHAVE_CONFIG_H', '-I', self.stubdir, '-I', r + '/lib',
                          '-I', r + '/lib/ext2fs', '-I', r + '/lib/et', '-I', r + '/lib/support', '-I', r + '/e2fsck',
                          '-I', r + '/misc', '-I', r + '/debugfs', '-I', r + '/resize', '-I', r]
            shutil.copy(r + '/lib/config.h.in', self.stubdir + '/config.h')
            with open(r + '/lib/ext2fs/ext2_types.h.in') as fh:
                t = fh.read()
            t = (t.replace('@ASM_TYPES_HEADER@', '#include <asm/types.h>').replace('@SIZEOF_INT@', '4')
                 .replace('@SIZEOF_LONG@', '8').replace('@SIZEOF_LONG_LONG@', '8').replace('@SIZEOF_SHORT@', '2'))
            t = t.replace('@PUBLIC_CONFIG_HEADER@', '')
            t = re.sub(r'@\w+@', '0', t)
            with open(self.stubdir + '/ext2fs_types_gen.h', 'w') as fh:
                fh.write(t)
            self.add_stub('ext2fs/ext2_types.h', '#include "../ext2fs_types_gen.h"')
            self.add_stub('ext2_types.h', '#include "ext2fs_types_gen.h"')

    def add_stub(self, name, body=''):
        stub = os.path.join(self.stubdir, name)
        os.makedirs(os.path.dirname(stub), exist_ok=True)
        with open(stub, 'w') as fh:
            fh.write(body + '\n')
        if body == '':
            self.stubbed.append(name)


def scan_file(args):
    """Parse one file; returns (rel, defs, calls, stubs) where
    defs  = [(name, rel_file, line)] function definitions located in a scope file,
    calls = [(enclosing_func, enclosing_file, callee, line)] every call by name inside such a function."""
    kind, root, rel, scope_dirs, scope_files = args
    env = Env(kind, root)
    index = ci.Index.create()
    path = os.path.join(env.root, rel)
    tu = None
    # one `gcc -M -MG` pass lists the headers that cannot be found, so most stubs are made without re-parsing
    for _ in range(30):
        out = subprocess.run(['gcc', '-M', '-MG', '-w', '-x', 'c'] + env.flags + [path], capture_output=True, text=True).stdout
        deps = out.replace('\\\n', ' ').split()
        new = [d for d in deps if d.endswith('.h') and not os.path.isabs(d) and not os.path.exists(os.path.join(env.stubdir, d))
               and not any(os.path.exists(os.path.join(r, d)) for r in [env.root + '/include', env.root + '/include/uapi', env.root,
                                                                       os.path.dirname(path), env.root + '/lib', env.root + '/lib/ext2fs',
                                                                       env.root + '/e2fsck', env.root + '/misc', env.root + '/lib/et',
                                                                       env.root + '/lib/support', env.root + '/debugfs', env.root + '/resize'])]
        if not new:
            break
        for d in new:
            env.add_stub(d)
    for _ in range(600):
        a = ['-x', 'c', '-target', 'x86_64-linux-gnu', '-ferror-limit=0'] + env.flags
        tu = index.parse(path, args=a)
        fatal = [d for d in tu.diagnostics if d.severity >= ci.Diagnostic.Fatal]
        if not fatal:
            break
        m = re.match(r"'(.+)' file not found", fatal[0].spelling)
        if not m:
            die('fatal parse error in %s: %s' % (rel, fatal[0].spelling))
        env.add_stub(m.group(1))
    else:
        die('too many missing includes in ' + rel)

    def in_scope(f):
        if f is None:
            return None
        p = os.path.relpath(os.path.normpath(f.name), env.root).replace(os.sep, '/')
        if p in scope_files or any(p.startswith(d + '/') and p.count('/') == d.count('/') + 1 for d in scope_dirs):
            return p
        return None

    defs, calls = [], []

    def walk(c, fn):
        for ch in c.get_children():
            if ch.kind == CK.FUNCTION_DECL and ch.is_definition():
                p = in_scope(ch.location.file)
                if p:
                    defs.append((ch.spelling, p, ch.location.line))
                    walk(ch, (ch.spelling, p))
                else:
                    walk(ch, None)
                continue
            if fn and ch.kind == CK.CALL_EXPR and ch.spelling:
                calls.append((fn[0], fn[1], ch.spelling, ch.location.line))
            walk(ch, fn)

    walk(tu.cursor, None)
    shutil.rmtree(env.stubdir, ignore_errors=True)
    return rel, defs, calls, env.stubbed


def source_files(root, dirs, skip_re=r'-test\.c$'):
    out = []
    for d in dirs:
        full = os.path.join(root, d)
        if not os.path.isdir(full):
            die('missing directory ' + full)
        for f in sorted(os.listdir(full)):
            if f.endswith('.c') and not re.search(skip_re, f):
                txt = open(os.path.join(full, f), encoding='utf-8', errors='replace').read()
                if PREFILTER.search(txt):   # only files that mention a checksum are parsed
                    out.append(d + '/' + f)
    return out


def scan_tree(kind, root, dirs, extra_headers, jobs):
    files = source_files(root, dirs)
    for h in extra_headers:
        if not os.path.isfile(os.path.join(root, h)):
            die('missing file ' + h)
    scope_files = set(extra_headers)
    # headers inside the scope dirs count too
    for d in dirs:
        for f in os.listdir(os.path.join(root, d)):
            if f.endswith('.h'):
                scope_files.add(d + '/' + f)
    jobs_args = [(kind, root, rel, dirs, scope_files) for rel in files]
    defs, calls, stubs = {}, [], set()
    with cf.ProcessPoolExecutor(max_workers=jobs) as ex:
        futs = [ex.submit(scan_file, j) for j in jobs_args]
        for n, fu in enumerate(cf.as_completed(futs), 1):
            rel, d, c, st = fu.result()
            print('  [%d/%d] %s' % (n, len(futs), rel), flush=True)
            for name, p, line in d:
                defs[(p, name)] = line
            calls.extend(set(c))
            stubs.update(st)
    return files, defs, sorted(set(calls)), sorted(stubs)


# ------------------------------------------------------------------ text method

def strip_comments(t):
    t = re.sub(r'/\*.*?\*/', lambda m: re.sub(r'[^\n]', ' ', m.group(0)), t, flags=re.S)
    return re.sub(r'//[^\n]*', '', t)


DEF_RE = re.compile(r'^[A-Za-z_][\w \t\*]*?\b(\w*(?:csum_verify|csum_set)\w*)\s*\([^;{]*?\)\s*\n?\s*\{', re.M | re.S)
CALL_RE = re.compile(r'\b(' + '|'.join(sorted(PRIMS)) + r')\s*\(')


# text that the compiler does not see in a normal build: the `#ifdef DEBUG` test harness at the end of csum.c, and the
# self-tests of the primitives' own files
TEXT_CUT = {'lib/ext2fs/csum.c': '\n#ifdef DEBUG\n'}
TEXT_SKIP = {'lib/ext2fs/crc16.c', 'lib/ext2fs/crc32c.c'}


def read_text(root, rel):
    t = open(os.path.join(root, rel), encoding='utf-8', errors='replace').read()
    cut = TEXT_CUT.get(rel)
    if cut and cut in t:
        t = t[:t.rindex(cut)]
    # little-endian build: drop `#ifdef WORDS_BIGENDIAN` bodies, keep their `#else` bodies
    t = re.sub(r'#ifdef WORDS_BIGENDIAN\n.*?#else\n(.*?)#endif\n', r'\1', t, flags=re.S)
    t = re.sub(r'#ifdef WORDS_BIGENDIAN\n.*?#endif\n', '', t, flags=re.S)
    return strip_comments(t)


def text_defs(root, rels):
    out = set()
    for rel in rels:
        t = read_text(root, rel)
        for m in DEF_RE.finditer(t):
            out.add((rel, m.group(1)))
    return out


def text_calls(root, rels):
    """Per file: call sites of a checksum primitive outside its own definition."""
    out = {}
    for rel in rels:
        if rel in TEXT_SKIP:
            continue
        t = read_text(root, rel)
        n = 0
        for m in CALL_RE.finditer(t):
            line_start = t.rfind('\n', 0, m.start()) + 1
            prefix = t[line_start:m.start()]
            if re.match(r'\s*(#\s*define|_INLINE_|static|extern|inline|__u\d+|u\d+|int|void|unsigned)\b', prefix):
                continue   # definition, declaration or macro definition
            n += 1
        if n:
            out[rel] = n
    return out


# ------------------------------------------------------------------ main

def md5(path):
    return hashlib.md5(open(path, 'rb').read()).hexdigest()


def main():
    ap = argparse.ArgumentParser()
    cs = os.environ.get('CORPUS_SRC')
    ap.add_argument('--linux', default=cs and os.path.join(cs, 'linux', 'v7.3'))
    ap.add_argument('--e2fsprogs', default=cs and os.path.join(cs, 'e2fsprogs', 'v1.47.4'))
    ap.add_argument('--out', default=os.path.join(REPO, 'catalog/ext4/invariants/checksums.tsv'))
    ap.add_argument('--struct-fields', default=os.path.join(REPO, 'catalog/ext4/anchors/struct-fields.tsv'))
    ap.add_argument('--log', default=None)
    ap.add_argument('--jobs', type=int, default=8)
    ap.add_argument('--dump', action='store_true', help='print the scan result and stop')
    a = ap.parse_args()
    if not a.linux or not a.e2fsprogs:
        die('--linux and --e2fsprogs are required')
    for r in (a.linux, a.e2fsprogs):
        if not os.path.isdir(r):
            die('not a directory: ' + r)
    log = []

    def say(s=''):
        print(s)
        log.append(s)

    # --- libclang scan
    kfiles, kdefs, kcalls, kstubs = scan_tree('linux', a.linux, KERNEL_DIRS, KERNEL_HEADERS, a.jobs)
    efiles, edefs, ecalls, estubs = scan_tree('e2', a.e2fsprogs, E2_DIRS, [], a.jobs)
    say('parsed %d kernel files, %d e2fsprogs files; %d kernel and %d e2fsprogs function definitions in scope'
        % (len(kfiles), len(efiles), len(kdefs), len(edefs)))
    defs = dict(kdefs)
    defs.update(edefs)
    calls = kcalls + ecalls

    users = {}   # (file, func) -> set of primitives called
    for fn, fp, callee, line in calls:
        if callee in PRIMS:
            users.setdefault((fp, fn), set()).add(callee)

    if a.dump:
        for k in sorted(users):
            print(k, sorted(users[k]))
        for k in sorted(defs):
            if VERIFY_RE.search(k[1]):
                print('DEF', k)
        return

    # --- struct-fields version
    sf_md5 = md5(a.struct_fields)
    sf_mtime = os.path.getmtime(a.struct_fields)
    import time
    say('struct-fields.tsv: md5 %s, mtime %s' % (sf_md5, time.strftime('%Y-%m-%d %H:%M:%S', time.localtime(sf_mtime))))
    fields = {}
    with open(a.struct_fields, encoding='utf-8') as fh:
        hdr = fh.readline().rstrip('\n').split('\t')
        for line in fh:
            p = line.rstrip('\n').split('\t')
            fields[p[0]] = dict(zip(hdr, p))

    # --- validate the table
    allfuncs = {}   # (file, func) -> row index list
    problems = []
    roles = ['kv', 'ks', 'kc', 'kx', 'ev', 'es', 'ec', 'ex']
    for i, row in enumerate(ROWS):
        for fk in row['fields']:
            if fk not in fields:
                problems.append('row %s: field %s not in struct-fields.tsv' % (row['item'], fk))
        for r in roles:
            for f in row[r]:
                rel, fn = f.rsplit(':', 1)
                if (rel, fn) not in defs:
                    problems.append('row %s: function %s is not defined in %s' % (row['item'], fn, rel))
                allfuncs.setdefault((rel, fn), []).append((i, r))
    if problems:
        die('table does not match the source:\n  ' + '\n  '.join(problems))

    # --- self-check 1: csum_verify / csum_set definitions
    errors = []
    for (rel, fn), line in sorted(defs.items()):
        if VERIFY_RE.search(fn):
            rows = sorted(set(i for i, _ in allfuncs.get((rel, fn), [])))
            if len(rows) != 1:
                errors.append('check 1: %s:%s (line %d) is in %d rows' % (rel, fn, line, len(rows)))
    n1 = sum(1 for k in defs if VERIFY_RE.search(k[1]))
    say('check 1: %d csum_verify/csum_set definitions, each in exactly one row' % n1 if not errors else 'check 1 FAILED')

    # --- self-check 2: callers of checksum primitives
    n2 = 0
    for (rel, fn), prims in sorted(users.items()):
        n2 += 1
        rows = sorted(set(i for i, _ in allfuncs.get((rel, fn), [])))
        if (rel, fn) in ASIDE:
            if rows:
                errors.append('check 2: %s:%s is both in a row and in ASIDE' % (rel, fn))
            continue
        if len(rows) != 1:
            errors.append('check 2: %s:%s calls %s and is in %d rows' % (rel, fn, sorted(prims), len(rows)))
    say('check 2: %d functions call a checksum primitive (%d set aside with a reason), each in exactly one row or set aside'
        % (n2, len(ASIDE)))

    # --- self-check 3: callers of compute functions
    callers = {}
    for fn, fp, callee, line in calls:
        callers.setdefault(callee, set()).add((fp, fn))
    n3 = 0
    for i, row in enumerate(ROWS):
        for f in row['kc'] + row['ec']:
            rel, fn = f.rsplit(':', 1)
            for c in sorted(callers.get(fn, ())):
                if c == (rel, fn):
                    continue
                n3 += 1
                if i not in [j for j, _ in allfuncs.get(c, [])]:
                    errors.append('check 3: %s:%s calls %s (row %s) and is not in that row' % (c[0], c[1], fn, row['item']))
    say('check 3: %d callers of compute functions, each in its compute function\'s row' % n3)

    # --- self-check 4: checksum fields
    fre = re.compile(r'(csum|checksum|chksum|crc)(_lo|_hi)?$')
    csum_fields = sorted(k for k, v in fields.items() if fre.search(v['field']))
    n4 = 0
    for k in csum_fields:
        n = sum(1 for row in ROWS if k in row['fields'])
        n4 += 1
        if n != 1:
            errors.append('check 4: field %s is in %d rows' % (k, n))
    for row in ROWS:
        for fk in row['fields']:
            if fk not in csum_fields:
                errors.append('check 4: row %s lists %s, which does not match the checksum field name pattern' % (row['item'], fk))
    say('check 4: %d checksum fields in struct-fields.tsv, each in exactly one row' % n4)

    # --- self-check 5: text method
    kt = text_defs(a.linux, kfiles + [h for h in KERNEL_HEADERS] + ['fs/ext4/ext4.h'])
    et = text_defs(a.e2fsprogs, efiles + ['e2fsck/jfs_user.h'])
    cl_k = set(k for k in kdefs if VERIFY_RE.search(k[1]))
    cl_e = set(k for k in edefs if VERIFY_RE.search(k[1]))
    for name, t, c in (('kernel', kt, cl_k), ('e2fsprogs', et, cl_e)):
        for x in sorted(t - c):
            errors.append('check 5: %s text finds definition %s:%s, libclang does not' % (name, x[0], x[1]))
        for x in sorted(c - t):
            errors.append('check 5: %s libclang finds definition %s:%s, text does not' % (name, x[0], x[1]))
    say('check 5a: text vs libclang definitions of csum_verify/csum_set: kernel %d vs %d, e2fsprogs %d vs %d'
        % (len(kt), len(cl_k), len(et), len(cl_e)))
    tk = text_calls(a.linux, kfiles + KERNEL_HEADERS + ['fs/ext4/ext4.h', 'fs/ext4/ext4_jbd2.h', 'fs/jbd2/transaction.c'])
    te = text_calls(a.e2fsprogs, efiles + ['e2fsck/jfs_user.h'])
    ck, ce = {}, {}
    for fn, fp, callee, line in set(kcalls):
        if callee in PRIMS:
            ck[fp] = ck.get(fp, 0) + 1
    for fn, fp, callee, line in set(ecalls):
        if callee in PRIMS:
            ce[fp] = ce.get(fp, 0) + 1
    for name, t, c in (('kernel', tk, ck), ('e2fsprogs', te, ce)):
        for f in sorted(set(t) | set(c)):
            if t.get(f, 0) != c.get(f, 0):
                errors.append('check 5: %s %s: text finds %d calls of checksum primitives, libclang %d'
                              % (name, f, t.get(f, 0), c.get(f, 0)))
    say('check 5b: calls of checksum primitives, text vs libclang: kernel %d vs %d, e2fsprogs %d vs %d'
        % (sum(tk.values()), sum(ck.values()), sum(te.values()), sum(ce.values())))
    if errors:
        for e in errors:
            print('FAIL: ' + e, file=sys.stderr)
        sys.exit(1)

    # --- derive algorithm and gate; write rows
    callmap = {}
    for fn, fp, callee, line in calls:
        callmap.setdefault((fp, fn), set()).add(callee)

    def preds(fp, fn, depth=0):
        out = set()
        for c in callmap.get((fp, fn), ()):
            if PRED_RE.match(c):
                m = re.match(r'^(?:ext4|jbd2|ext2fs)_(?:journal_)?has_(?:feature_)?(.*)$', c)
                if re.search(r'csum|checksum', m.group(1)):   # only the checksum features gate a checksum
                    out.add(m.group(1))
                if depth < 2 and EXPAND_RE.search(c):
                    for (p2, f2) in [k for k in defs if k[1] == c]:
                        out |= preds(p2, f2, depth + 1)
        return out

    def derive(row):
        algos, gates = [], set()
        for r in ('kv', 'ks', 'kc', 'ev', 'es', 'ec'):
            for f in row[r]:
                rel, fn = f.rsplit(':', 1)
                for c in sorted(callmap.get((rel, fn), ())):
                    if c in ALGO and ALGO[c] not in algos:
                        algos.append(ALGO[c])
                gates |= preds(rel, fn)
        return algos, gates

    cols = ['item', 'algorithm', 'field', 'kernel_verify', 'kernel_set', 'kernel_compute', 'e2fsprogs_verify',
            'e2fsprogs_set', 'e2fsprogs_compute', 'other_users', 'feature_gate', 'notes']
    os.makedirs(os.path.dirname(a.out), exist_ok=True)
    with open(a.out, 'w', encoding='utf-8', newline='\n') as fh:
        fh.write('\t'.join(cols) + '\n')
        for row in ROWS:
            algos, gates = derive(row)
            rec = [row['item'], ' | '.join(algos), '; '.join(row['fields']),
                   '; '.join(row['kv']), '; '.join(row['ks']), '; '.join(row['kc']),
                   '; '.join(row['ev']), '; '.join(row['es']), '; '.join(row['ec']),
                   '; '.join(row['kx'] + row['ex']), '; '.join(sorted(gates)), row['notes']]
            fh.write('\t'.join(rec) + '\n')
    say('wrote %d rows to %s' % (len(ROWS), os.path.relpath(a.out, REPO)))
    if a.log:
        with open(a.log, 'a', encoding='utf-8') as fh:
            fh.write('\n'.join(log) + '\n')



if __name__ == '__main__':
    main()
