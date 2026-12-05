#!/usr/bin/env python3
"""Extract the ext4 anchor lists from the pinned sources.

Usage:
    python extract.py --linux <linux checkout> --e2fsprogs <e2fsprogs checkout> --out catalog/ext4/anchors

Every list is read from the source; nothing is typed in by hand except *which* files, prefixes and structs to read.
Each TSV starts with a header row. The `item` column is the anchor key that anchor-map.tsv refers to.
"""
import argparse
import os
import re
import sys

DEFINE_RE = re.compile(r'^\s*#\s*define\s+([A-Za-z_][A-Za-z0-9_]*)\s+(.*?)\s*$')


def read(path):
    with open(path, encoding='utf-8', errors='replace') as f:
        return f.read().replace('\r\n', '\n')


def strip_comment(value):
    """Split a define's value from a trailing comment."""
    comment = ''
    m = re.search(r'/\*(.*?)(\*/|$)', value)
    if m:
        comment = m.group(1).strip()
        value = value[:m.start()].strip()
    m = re.search(r'//(.*)$', value)
    if m:
        comment = comment or m.group(1).strip()
        value = value[:m.start()].strip()
    return value, comment


def defines(root, relpath, pattern, value_filter=None):
    """Yield (name, value, comment, ref) for each #define in relpath whose name matches pattern."""
    text = read(os.path.join(root, relpath))
    rx = re.compile(pattern)
    lines = text.split('\n')
    for i, line in enumerate(lines, 1):
        m = DEFINE_RE.match(line)
        if not m or not rx.fullmatch(m.group(1)):
            continue
        if m.group(1).endswith('(') or '(' in line.split(m.group(1), 1)[1][:1]:
            continue  # function-like macro
        value, comment = strip_comment(m.group(2))
        if value.endswith('\\'):
            continue
        if value_filter and not value_filter(value):
            continue
        # comments that continue on the next line
        if not comment and i < len(lines) and lines[i].strip().startswith('/*'):
            comment = strip_comment(lines[i])[1]
        yield m.group(1), value, comment, f'{relpath}:{i}'


def is_literal(value):
    return re.fullmatch(r'\(?\s*(0x[0-9A-Fa-f]+|\d+)[UuLl]*\s*\)?', value) is not None or \
        re.fullmatch(r'\(?\s*1U?L?\s*<<\s*\d+\s*\)?', value) is not None


def enum_members(root, relpath, pattern):
    """Yield (name, value, comment, ref) for each member of an `enum { ... }` in relpath whose name matches pattern.

    Values are the explicit `= N` or the implicit previous + 1 (the usual C rule, for literal initialisers).
    """
    text = read(os.path.join(root, relpath))
    rx = re.compile(pattern)
    for em in re.finditer(r'\benum\b[^{;()]*\{', text):
        end = text.index('}', em.end())
        body_start_line = text[:em.end()].count('\n') + 1
        nxt = 0
        for off, raw in enumerate(text[em.end():end].split('\n')):
            line, comment = strip_comment(raw)
            for item in line.split(','):
                item = item.strip()
                if not item:
                    continue
                m = re.fullmatch(r'([A-Za-z_]\w*)\s*(?:=\s*(0x[0-9A-Fa-f]+|\d+))?', item)
                if not m:
                    continue
                if m.group(2):
                    nxt = int(m.group(2), 0)
                if rx.fullmatch(m.group(1)):
                    yield m.group(1), str(nxt), comment, f'{relpath}:{body_start_line + off}'
                nxt += 1


def write_tsv(out, name, header, rows):
    path = os.path.join(out, name)
    with open(path, 'w', encoding='utf-8', newline='\n') as f:
        f.write('\t'.join(header) + '\n')
        for r in rows:
            f.write('\t'.join(str(c).replace('\t', ' ').replace('\n', ' ') for c in r) + '\n')
    print(f'{name}: {len(rows)} rows', file=sys.stderr)


# ---------------------------------------------------------------- feature flags

def feature_flags(L, E):
    rows = []
    for name, value, comment, ref in defines(L, 'fs/ext4/ext4.h', r'EXT4_FEATURE_(COMPAT|RO_COMPAT|INCOMPAT)_\w+', is_literal):
        cls = re.match(r'EXT4_FEATURE_(COMPAT|RO_COMPAT|INCOMPAT)_', name).group(1).lower()
        rows.append((name, 'ext4', cls, value, comment, ref))
    for name, value, comment, ref in defines(E, 'lib/ext2fs/ext2_fs.h', r'EXT[234]_FEATURE_(COMPAT|RO_COMPAT|INCOMPAT)_\w+', is_literal):
        cls = re.match(r'EXT[234]_FEATURE_(COMPAT|RO_COMPAT|INCOMPAT)_', name).group(1).lower()
        rows.append((name, 'ext4', cls, value, comment, 'e2fsprogs:' + ref))
    for name, value, comment, ref in defines(L, 'include/linux/jbd2.h', r'JBD2_FEATURE_(COMPAT|RO_COMPAT|INCOMPAT)_\w+', is_literal):
        cls = re.match(r'JBD2_FEATURE_(COMPAT|RO_COMPAT|INCOMPAT)_', name).group(1).lower()
        rows.append((name, 'jbd2', cls, value, comment, ref))
    # e2fsprogs user-visible names (mke2fs -O / tune2fs -O)
    text = read(os.path.join(E, 'lib/e2p/feature.c'))
    for m in re.finditer(r'\{\s*E2P_FEATURE_(COMPAT|RO_INCOMPAT|INCOMPAT),\s*(\w+),\s*"([^"]+)"\s*\}', text):
        line = text[:m.start()].count('\n') + 1
        cls = {'RO_INCOMPAT': 'ro_compat'}.get(m.group(1), m.group(1).lower())
        rows.append((f'e2p:{m.group(3)}', 'ext4-name', cls, m.group(2), 'mke2fs/tune2fs feature name', f'e2fsprogs:lib/e2p/feature.c:{line}'))
    return ('item', 'scope', 'class', 'value', 'comment', 'source'), rows


# ---------------------------------------------------------------- inode flags and file types

def inode_flags(L, E):
    rows = []
    for name, value, comment, ref in defines(L, 'fs/ext4/ext4.h', r'EXT4_\w+_FL', is_literal):
        rows.append((name, value, comment, ref))
    for name, value, comment, ref in defines(E, 'lib/ext2fs/ext2_fs.h', r'EXT[234]_\w+_FL', is_literal):
        rows.append((name, value, comment, 'e2fsprogs:' + ref))
    for name, value, comment, ref in defines(L, 'include/uapi/linux/fs.h', r'FS_\w+_FL', is_literal):
        rows.append((name, value, comment, ref))
    # on-disk flag bit names via the EXT4_INODE_* enum (bit numbers)
    text = read(os.path.join(L, 'fs/ext4/ext4.h'))
    for m in re.finditer(r'^\s*(EXT4_INODE_\w+)\s*=\s*(\d+),\s*(/\*.*?\*/)?', text, re.M):
        line = text[:m.start()].count('\n') + 1
        rows.append((m.group(1), f'bit {m.group(2)}', (m.group(3) or '').strip('/* '), f'fs/ext4/ext4.h:{line}'))
    return ('item', 'value', 'comment', 'source'), rows


def file_types(L, E):
    rows = []
    for name, value, comment, ref in defines(L, 'fs/ext4/ext4.h', r'EXT4_FT_\w+'):
        rows.append((name, 'dirent file_type', value, comment, ref))
    for name, value, comment, ref in defines(L, 'include/uapi/linux/stat.h', r'S_IF\w+'):
        rows.append((name, 'i_mode format', value, comment, ref))
    return ('item', 'where', 'value', 'comment', 'source'), rows


def special_inodes(L, E):
    rows = []
    for name, value, comment, ref in defines(L, 'fs/ext4/ext4.h', r'EXT4_\w+_INO', is_literal):
        rows.append((name, value, comment, ref))
    for name, value, comment, ref in defines(E, 'lib/ext2fs/ext2_fs.h', r'EXT[234]_\w+_INO', is_literal):
        rows.append((name, value, comment, 'e2fsprogs:' + ref))
    return ('item', 'value', 'comment', 'source'), rows


# ---------------------------------------------------------------- enumerated field values

ENUM_PREFIXES = [
    # (file, regex, field it is stored in)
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
    ('fs/ext4/ext4.h', r'EXT4_DIRENT_\w+', 'dirent'),
    ('fs/ext4/ext4_extents.h', r'EXT4_EXT_MAGIC|EXT_\w+_MAX_LEN', 'extent'),
    ('fs/ext4/xattr.h', r'EXT4_XATTR_MAGIC|EXT4_XATTR_\w+', 'xattr'),
    ('fs/ext4/fast_commit.h', r'EXT4_FC_TAG_\w+', 'fast commit tag'),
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


# enum { ... } members (no #define) whose values are stored or define a stored value: (file, regex, field)
ENUM_MEMBERS = [
    ('fs/ext4/fast_commit.h', r'EXT4_FC_REASON_\w+', 'fast commit ineligibility reason'),
]


def enum_values(L, E):
    rows, seen = [], set()
    for entry in ENUM_PREFIXES:
        rel, rx, field = entry[:3]
        root, prefix = (E, 'e2fsprogs:') if len(entry) > 3 else (L, '')
        if not os.path.exists(os.path.join(root, rel)):
            print(f'missing {rel}', file=sys.stderr)
            continue
        for name, value, comment, ref in defines(root, rel, rx):
            if name not in seen:
                seen.add(name)
                rows.append((name, field, value, comment, prefix + ref))
    for rel, rx, field in ENUM_MEMBERS:
        for name, value, comment, ref in enum_members(L, rel, rx):
            if name not in seen:
                seen.add(name)
                rows.append((name, field, value, comment, ref))
    return ('item', 'field', 'value', 'comment', 'source'), rows


LIMIT_RE = r'\w*(MAX|MIN|LEN|SIZE|LIMIT|LEVEL|BITS|N_BLOCKS|LINK_MAX)\w*'


def limits(L, E):
    rows = []
    for rel in ('fs/ext4/ext4.h', 'fs/ext4/ext4_extents.h', 'fs/ext4/xattr.h', 'fs/ext4/namei.c', 'fs/ext4/inline.c'):
        for name, value, comment, ref in defines(L, rel, LIMIT_RE):
            if name.startswith(('EXT4_IOC', 'EXT4_MB_', 'EXT4_FC_')):
                continue
            rows.append((name, value, comment, ref))
    return ('item', 'value', 'comment', 'source'), rows


# ---------------------------------------------------------------- struct fields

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
]

FIELD_RE = re.compile(r'^((?:const\s+|unsigned\s+|signed\s+|struct\s+|union\s+)*[A-Za-z_]\w*(?:\s+[A-Za-z_]\w*)?)\s+(.+?)\s*;\s*$')


def struct_body(text, name):
    m = re.search(r'(?:typedef\s+)?struct\s+' + re.escape(name) + r'\s*\{', text)
    if not m:
        # anonymous typedef: typedef struct { ... } name;
        for t in re.finditer(r'typedef\s+struct\s*\{', text):
            depth, i = 1, t.end()
            while depth and i < len(text):
                depth += {'{': 1, '}': -1}.get(text[i], 0)
                i += 1
            if re.match(r'\s*' + re.escape(name) + r'\s*;', text[i:]):
                return text[t.end():i - 1], text[:t.end()].count('\n') + 1
        return None, None
    depth, i = 1, m.end()
    while depth and i < len(text):
        c = text[i]
        if c == '{':
            depth += 1
        elif c == '}':
            depth -= 1
        i += 1
    return text[m.end():i - 1], text[:m.end()].count('\n') + 1


def struct_fields(L, E):
    rows = []
    for rel, names in STRUCTS:
        text = read(os.path.join(L, rel))
        for sname in names:
            body, start = struct_body(text, sname)
            if body is None:
                rows.append((f'{sname}.?', sname, '', '', 'STRUCT NOT FOUND', rel))
                continue
            stack = []  # nested union/struct, named after closing
            pending = []
            lines = body.split('\n')
            in_comment = False
            for off, raw in enumerate(lines):
                line = raw
                comment = ''
                # drop block comments that span lines
                if in_comment:
                    if '*/' in line:
                        line = line.split('*/', 1)[1]
                        in_comment = False
                    else:
                        continue
                comments = []
                while True:
                    cm = re.search(r'/\*(.*?)(\*/|$)', line)
                    if not cm:
                        break
                    comments.append(cm.group(1).strip())
                    if not cm.group(2):
                        in_comment = True
                        line = line[:cm.start()]
                        break
                    line = line[:cm.start()] + ' ' + line[cm.end():]
                # an offset marker like /*68*/ is not the description
                comment = ' '.join(c for c in comments if not re.fullmatch(r'[0-9A-Fa-fx]+', c))
                line = re.sub(r'//.*$', '', line)
                line = re.sub(r'\b(__nonstring|__packed|__aligned\([^)]*\)|__attribute__\(\([^)]*\)\))', '', line).strip()
                if not line or line.startswith('#'):
                    continue
                ref = f'{rel}:{start + off}'
                if re.match(r'^(union|struct)\s*(\w+\s*)?\{$', line):
                    stack.append(len(pending))
                    continue
                cm2 = re.match(r'^\}\s*(\w*)\s*(\[[^\]]*\])?\s*(__packed|__attribute__\S*)?\s*;$', line)
                if cm2:
                    label = cm2.group(1) or '(anon)'
                    first = stack.pop() if stack else 0
                    for k in range(first, len(pending)):
                        p = pending[k]
                        pending[k] = (label + '.' + p[0],) + p[1:]
                    continue
                fm = FIELD_RE.match(line)
                if not fm:
                    continue
                ftype = fm.group(1)
                for decl in fm.group(2).split(','):
                    decl = decl.strip()
                    dm = re.match(r'^(\**)\s*(\w+)\s*((?:\[[^\]]*\])*)\s*(?::\s*(\d+))?\s*(__packed)?$', decl)
                    if not dm:
                        continue
                    t = ftype + dm.group(1) + dm.group(3) + (f':{dm.group(4)}' if dm.group(4) else '')
                    pending.append((dm.group(2), t, comment, ref))
            for fname, ftype, comment, ref in pending:
                rows.append((f'{sname}.{fname}', sname, fname, ftype, comment, ref))
    return ('item', 'struct', 'field', 'type', 'comment', 'source'), rows


# ---------------------------------------------------------------- options

def mount_options(L, E):
    rows = []
    text = read(os.path.join(L, 'fs/ext4/super.c'))
    body_start = text.index('static const struct fs_parameter_spec ext4_param_specs[] = {')
    body_end = text.index('};', body_start)
    for m in re.finditer(r'fsparam_(\w+)\s*\(\s*"([^"]+)"\s*,\s*(\w+)', text[body_start:body_end]):
        line = text[:body_start + m.start()].count('\n') + 1
        rows.append((f'mount:{m.group(2)}', 'mount', m.group(1), m.group(3), f'fs/ext4/super.c:{line}'))
    # options marked removed / deprecated in the token table
    for m in re.finditer(r'\{\s*(Opt_\w+)\s*,\s*([^,]+?)\s*,\s*([^}]+?)\}', text):
        pass
    # superblock default mount options as e2fsprogs names them
    etext = read(os.path.join(E, 'lib/e2p/mntopts.c'))
    for m in re.finditer(r'\{\s*(\w+)\s*,\s*"([^"]+)"\s*\}', etext):
        line = etext[:m.start()].count('\n') + 1
        rows.append((f'defm:{m.group(2)}', 's_default_mount_opts', 'flag', m.group(1), f'e2fsprogs:lib/e2p/mntopts.c:{line}'))
    return ('item', 'kind', 'param_type', 'token', 'source'), rows


def tool_options(L, E):
    rows = []
    for tool, rel in (('mke2fs', 'misc/mke2fs.c'), ('tune2fs', 'misc/tune2fs.c')):
        text = read(os.path.join(E, rel))
        # getopt option letters
        m = re.search(r'getopt\s*\(\s*argc\s*,\s*argv\s*,\s*((?:"[^"]*"\s*)+)\)', text)
        optstring = None
        if m:
            optstring = ''.join(re.findall(r'"([^"]*)"', m.group(1)))
        else:
            m2 = re.search(r'optstring\s*(?:\[\w*\])?\s*=\s*((?:"[^"]*"\s*)+);', text)
            if m2:
                optstring = ''.join(re.findall(r'"([^"]*)"', m2.group(1)))
        if optstring:
            for i, ch in enumerate(optstring):
                if ch == ':':
                    continue
                arg = 'arg' if i + 1 < len(optstring) and optstring[i + 1] == ':' else 'flag'
                rows.append((f'{tool}:-{ch}', tool, 'getopt', arg, f'e2fsprogs:{rel}'))
        # -E extended options
        for m in re.finditer(r'(?:strcmp|strncmp)\s*\(\s*token\s*,\s*"([^"]+)"', text):
            line = text[:m.start()].count('\n') + 1
            rows.append((f'{tool}:-E {m.group(1)}', tool, 'extended', '', f'e2fsprogs:{rel}:{line}'))
    # de-duplicate, keep first source
    seen, out = set(), []
    for r in rows:
        if r[0] in seen:
            continue
        seen.add(r[0])
        out.append(r)
    return ('item', 'tool', 'kind', 'arg', 'source'), out


# ---------------------------------------------------------------- ioctls

def ioctls(L, E):
    rows = []
    text = read(os.path.join(L, 'fs/ext4/ioctl.c'))
    start = text.index('static long __ext4_ioctl(') if '__ext4_ioctl(' in text else text.index('long ext4_ioctl(')
    end = text.index('#ifdef CONFIG_COMPAT', start) if '#ifdef CONFIG_COMPAT' in text[start:] else len(text)
    seen = set()
    for m in re.finditer(r'^\s*case\s+(\w+)\s*:', text[start:end], re.M):
        name = m.group(1)
        if name in seen or not re.match(r'(EXT4_IOC|FS_IOC|FITRIM)', name):
            continue
        seen.add(name)
        line = text[:start + m.start()].count('\n') + 1
        rows.append((name, 'ext4_ioctl switch', f'fs/ext4/ioctl.c:{line}'))
    # flag/xattr ioctls handled by the VFS through ext4's fileattr operations
    for fn, names in (('ext4_fileattr_set', ['FS_IOC_SETFLAGS', 'FS_IOC_FSSETXATTR']),
                      ('ext4_fileattr_get', ['FS_IOC_GETFLAGS', 'FS_IOC_FSGETXATTR'])):
        m = re.search(r'^int\s+' + fn + r'\s*\(', text, re.M)
        if m:
            line = text[:m.start()].count('\n') + 1
            for n in names:
                rows.append((n, f'VFS via {fn}', f'fs/ext4/ioctl.c:{line}'))
    # other on-disk-changing VFS entry points ext4 implements (fallocate modes)
    ftext = read(os.path.join(L, 'fs/ext4/extents.c'))
    for m in re.finditer(r'\b(FALLOC_FL_\w+)\b', ftext):
        name = m.group(1)
        if name in seen:
            continue
        seen.add(name)
        line = ftext[:m.start()].count('\n') + 1
        rows.append((name, 'fallocate mode', f'fs/ext4/extents.c:{line}'))
    return ('item', 'path', 'source'), rows


# ---------------------------------------------------------------- xattr namespaces

def xattr_namespaces(L, E):
    rows = []
    for name, value, comment, ref in defines(L, 'fs/ext4/xattr.h', r'EXT4_XATTR_INDEX_\w+'):
        rows.append((name, value, comment, ref))
    text = read(os.path.join(L, 'fs/ext4/xattr.c'))
    for m in re.finditer(r'\[(EXT4_XATTR_INDEX_\w+)\]\s*=\s*&(\w+)', text):
        line = text[:m.start()].count('\n') + 1
        rows.append((f'handler:{m.group(1)}', m.group(2), 'handler map entry', f'fs/ext4/xattr.c:{line}'))
    # well-known attribute names ext4 itself stores
    for rel in ('fs/ext4/ext4.h', 'fs/ext4/xattr.h', 'fs/ext4/inline.c', 'fs/ext4/crypto.c'):
        for name, value, comment, ref in defines(L, rel, r'EXT4_\w*XATTR\w*_NAME\w*|EXT4_\w+_ATTR_NAME|EXT4_\w*CONTEXT\w*'):
            rows.append((name, value, comment, ref))
    return ('item', 'value', 'comment', 'source'), rows


LISTS = [
    ('feature-flags.tsv', feature_flags),
    ('inode-flags.tsv', inode_flags),
    ('file-types.tsv', file_types),
    ('special-inodes.tsv', special_inodes),
    ('enum-values.tsv', enum_values),
    ('limits.tsv', limits),
    ('struct-fields.tsv', struct_fields),
    ('mount-options.tsv', mount_options),
    ('tool-options.tsv', tool_options),
    ('ioctls.tsv', ioctls),
    ('xattr-namespaces.tsv', xattr_namespaces),
]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--linux', required=True)
    ap.add_argument('--e2fsprogs', required=True)
    ap.add_argument('--out', required=True)
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    for fname, fn in LISTS:
        header, rows = fn(a.linux, a.e2fsprogs)
        write_tsv(a.out, fname, header, rows)


if __name__ == '__main__':
    main()
