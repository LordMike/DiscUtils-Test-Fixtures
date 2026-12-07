"""ext4 plug-in for the shared corpus tools in tools/corpus/common/ (SI-066).

The ext4-specific rules the ext4 run's private scripts had hard-coded live here; the common tools load this file with
gitrel.load_plugin("ext4") and look up the names below. It is a Python file, not JSON, because the writer mapping and the
writers-table predicates are code. A new format writes the names its tools need; each tool's header lists the hooks it uses and the
default when a hook is missing.

  TREES               trees, release-tag regex, prefix written before a tag in a release string ("" = the primary tree, here linux),
                      default cut-off (catalog/ext4/checkpoints.json overrides it), name-rev ref globs       (gitrel.py)
  WRITER_SPECS        rows of the writers table: (row, tree, kind, arg), kind add / S (pickaxe) / commit / pred
                      (a predicate over the source at every release tag, built with csource.py)            (build-writers-table.py)
  extra_rows(g)       further rows computed from git (debugfs set_fields.c field rows)                     (build-writers-table.py)
  map_writer(w, o, t) table rows a written_by entry's writer and option text name; raw_field_rows(text, t) the rows of raw-edit
                      fields (debugfs set_super_value <field>); GENERIC the rows that name a whole program  (build-writers-table.py era)
  BLOCK_IO            regex of block-I/O calls                                    (coverage.py --presort, triage-uncovered.py)
  derived_names(item, group)  prose spellings of an anchor item (feature name of a feature macro, a field without its struct)
                                                                                                           (triage-uncovered.py)
  WRITER_COMMAND      regex of a writer program run with arguments in a script or test                      (triage-uncovered.py)
  LIBRARY_API         regex of calls into the format library (libext2fs, ext4_ functions)                   (triage-uncovered.py)
  ANCHOR_KINDS        anchor list stem -> on-disk | recipe (SI-084)             (unmapped-anchors.py, triage-uncovered.py)
  SAMPLE_FILE         regex of file names that are on-disk samples (images)                                 (triage-uncovered.py)
  INCLUDE_ROOTS       include search roots per tree for project headers                                     (follow-includes.py)
"""
import re
from csource import *   # noqa: F401,F403  (C predicates: Pred, quoted_in_fn, case_in_fn, in_mask, literal, profile_key, ...)
from csource import _scan, nocomment, func_body  # noqa: F401

TREES = {
    'linux': {'re': r'^v\d+\.\d+(\.\d+)?$', 'cutoff': 'v2.6.28', 'prefix': '',
              'name_rev_refs': ['refs/tags/v[0-9]*'], 'name_rev_exclude': ['*-rc*']},
    'e2fsprogs': {'re': r'^v1\.\d+(\.\d+)?$', 'cutoff': 'v1.41.0', 'prefix': 'e2fsprogs ',
                  'name_rev_refs': ['refs/tags/v1.*'], 'name_rev_exclude': ['*-rc*', '*WIP*']},
}


SAMPLE_FILE = r"\.(?:img|image|raw|dd)(?:\.(?:gz|bz2|xz|zst))?$"

INCLUDE_ROOTS = {'linux': ['include/', 'include/uapi/', 'arch/x86/include/', 'arch/x86/include/uapi/'],
                 'e2fsprogs': ['lib/', '', 'lib/ext2fs/']}


BLOCK_IO = r"sb_bread|ext4_read_bh|bread|io_channel_read_blk|ext2fs_read_|ext4_getblk|ext4_bread"

WRITER_COMMAND = (r'\b(?:mke2fs|mkfs\.ext[234]|tune2fs|resize2fs|debugfs|e2fsck|e2fsdroid|fuse2fs|e2image|e2undo|e4defrag|chattr|e4crypt)\b'
                  r'(?:[ \t]+(?:\$\{?\w+\}?|"[^"\n]*"|\S+=\S+))*[ \t]+-[A-Za-z]')

# calls into the format library that reads or writes the volume (triage-uncovered.py: a file using it touches on-disk structures)
LIBRARY_API = r'\bext2fs_[a-z]\w*|\bext2_filsys\b|\bext4_[a-z]\w*\s*\('

# Kind of each anchor list (SI-084): "on-disk" lists (structures, fields, flags, enums, spec layout rows) are case sources and must be
# mapped; "recipe" lists (tool options, config keys, environment variables, mount options, ioctls) are build recipes, mapped only
# optionally (to a case's recipe), never reported unmapped and not used by triage. A list not named here is on-disk.
ANCHOR_KINDS = {'tool-options-mke2fs': 'recipe', 'tool-options-other': 'recipe', 'mount-options': 'recipe', 'ioctls': 'recipe'}


def derived_names(item, group):
    """prose spellings of an anchor item: the feature name of a feature macro (dir_index), the field of a struct field without the
    structure (s_hash_seed, hash_seed), the option of a tool option (mke2fs:-O -> -O is too short; kept only from 4 characters)"""
    out = set()
    m = re.match(r'^EXT[234]_FEATURE_(?:COMPAT|INCOMPAT|RO_COMPAT)_(\w+)$', item)
    if m:
        out.add(m.group(1).lower())
    m = re.match(r'^(?:EXT[234]|FS)_(\w+)_FL$', item)
    if m:
        out.add(m.group(1).lower())
    if '.' in item:
        f = item.rsplit('.', 1)[1]
        out.add(f)
        out.add(re.sub(r'^(?:s|i|bg|ee|ei|eh|e|h|j|t|mmp|ext4_)_', '', f))
    if ':' in item:
        out.add(item.split(':', 1)[1].split('/')[-1])
    return {n for n in out if len(n) >= 4 and re.search(r'[a-z]', n)}

# ---- mapping from writer/option text to table rows (from check_dates.py) ----------------------------------------
# (row, regex, rows it makes redundant).  Matching is case-insensitive over "<writer> <option>".
W = r'[^;]{0,60}?'
RULES = [
    ('mke2fs', r'\bmke2fs\b', []),
    ('tune2fs', r'\btune2fs\b|\be2label\b', []),
    ('e2fsck', r'\be2fsck\b', []),
    ('resize2fs', r'\bresize2fs\b', []),
    ('debugfs', r'\bdebugfs\b', []),
    ('fuse2fs', r'\bfuse2fs\b', []),
    ('e2fsdroid', r'\be2fsdroid\b', []),
    ('e2fsdroid -s', r'e2fsdroid -s\b', ['e2fsdroid']),
    ('e2fsdroid -f', r'e2fsdroid -f\b', ['e2fsdroid']),
    ('e2undo', r'\be2undo\b', []),
    ('e4defrag', r'\be4defrag\b', []),
    ('libext2fs', r'\blibext2fs\b|\bext2fs_\w+', []),
    ('mke2fs -d', r'mke2fs -d\b|create_inode\.c|mke2fs -d', ['mke2fs']),
    ('mke2fs -d copy_fs_verity', r'copy_fs_verity', ['mke2fs', 'mke2fs -d']),
    ('mke2fs -d COPY_FLAGS_MASK', r'COPY_FLAGS_MASK', ['mke2fs', 'mke2fs -d']),
    ('mke2fs -E hash_seed', r'mke2fs -E hash_seed', ['mke2fs']),
    ('mke2fs -O casefold', r'mke2fs -O casefold', ['mke2fs']),
    ('mke2fs -E encoding_flags', r'mke2fs -E encoding_flags', ['mke2fs', 'mke2fs -O casefold']),
    ('mke2fs -E fname_encoding_flags', r'mke2fs -E fname_encoding_flags', ['mke2fs']),
    ('tune2fs -O casefold', r'tune2fs -O casefold', ['tune2fs']),
    ('tune2fs -E encoding_flags', r'tune2fs -E encoding_flags', ['tune2fs', 'tune2fs -O casefold']),
    ('tune2fs -Q', r'tune2fs -Q\b', ['tune2fs']),
    ('e2fsck -D', r'e2fsck:? ?-D\b', ['e2fsck']),
    ('debugfs write', r'\bdebugfs\b' + W + r'\bwrite\b', ['debugfs']),
    ('debugfs write sparse-host holes', r'\bdebugfs\b' + W + r'\bwrite\b.*sparse (host )?file|sparse (host )?file.*\bdebugfs write',
     ['debugfs', 'debugfs write']),
    ('debugfs write any-host holes', r'any host file|SEEK_HOLE|FIEMAP|copy-in', ['debugfs', 'debugfs write']),
    ('debugfs mkdir', r'\bdebugfs\b' + W + r'\bmkdir\b', ['debugfs']),
    ('debugfs mknod', r'\bdebugfs\b' + W + r'\bmknod\b', ['debugfs']),
    ('debugfs symlink', r'\bdebugfs\b' + W + r'\bsymlink\b', ['debugfs']),
    ('debugfs link', r'\bdebugfs\b' + W + r'\b(link|ln)\b', ['debugfs']),
    ('debugfs unlink', r'\bdebugfs\b' + W + r'\b(unlink|rm)\b', ['debugfs']),
    ('debugfs expand_dir', r'\bdebugfs\b' + W + r'\bexpand_dir\b', ['debugfs']),
    ('debugfs punch', r'\bdebugfs\b' + W + r'\bpunch\b', ['debugfs']),
    ('debugfs fallocate', r'\bdebugfs\b' + W + r'\bfallocate\b', ['debugfs']),
    ('debugfs ea_set', r'\bdebugfs\b' + W + r'\bea_set\b', ['debugfs']),
    ('debugfs ea_rm', r'\bdebugfs\b' + W + r'\bea_rm\b', ['debugfs']),
    ('debugfs journal_open', r'\bdebugfs\b' + W + r'\bjournal_open\b', ['debugfs']),
    ('debugfs journal_write', r'\bdebugfs\b' + W + r'\bjournal_write\b', ['debugfs']),
    ('debugfs journal_close', r'\bdebugfs\b' + W + r'\bjournal_close\b', ['debugfs']),
    ('debugfs journal_run', r'\bdebugfs\b' + W + r'\bjournal_run\b', ['debugfs']),
    ('debugfs set_inode_field', r'\bdebugfs\b' + W + r'\b(set_inode_field|sif)\b', ['debugfs']),
    ('debugfs set_super_value', r'\bdebugfs\b' + W + r'\b(set_super_value|ssv)\b', ['debugfs']),
    ('debugfs set_block_group', r'\bdebugfs\b' + W + r'\b(set_block_group|set_bg|sbg)\b', ['debugfs']),
    ('debugfs set_mmp_value', r'\bdebugfs\b' + W + r'\b(set_mmp_value|smmp)\b', ['debugfs']),
    ('debugfs modify_inode', r'\bdebugfs\b' + W + r'\b(modify_inode)\b', ['debugfs']),
    ('debugfs dirty_filesys', r'\bdebugfs\b[\s|:]{0,4}dirty(_filesys)?\b|\bdirty_filesys\b', ['debugfs']),
    ('debugfs clri', r'\bdebugfs\b' + W + r'\bclri\b', ['debugfs']),
    ('debugfs freei', r'\bdebugfs\b' + W + r'\bfreei\b', ['debugfs']),
    ('debugfs seti', r'\bdebugfs\b' + W + r'\bseti\b', ['debugfs']),
    ('debugfs freeb', r'\bdebugfs\b' + W + r'\bfreeb\b', ['debugfs']),
    ('debugfs setb', r'\bdebugfs\b' + W + r'\bsetb\b', ['debugfs']),
    ('debugfs zap_block', r'\bdebugfs\b' + W + r'\bzap_block\b', ['debugfs']),
    ('libext2fs ext2fs_fallocate', r'ext2fs_fallocate', ['libext2fs']),
    ('libext2fs ext2fs_punch', r'ext2fs_punch', ['libext2fs']),
    ('libext2fs ext2fs_link', r'ext2fs_link', ['libext2fs']),
    ('libext2fs ext2fs_unlink', r'ext2fs_unlink', ['libext2fs']),
    ('libext2fs ext2fs_symlink', r'ext2fs_symlink', ['libext2fs']),
    ('libext2fs ext2fs_mkdir', r'ext2fs_mkdir', ['libext2fs']),
    ('libext2fs ext2fs_expand_dir', r'ext2fs_expand_dir', ['libext2fs']),
    ('libext2fs ext2fs_xattr_set', r'ext2fs_xattr_set\b', ['libext2fs']),
    ('libext2fs ext2fs_xattrs_write', r'ext2fs_xattrs_write', ['libext2fs']),
    ('libext2fs ext2fs_bmap2', r'ext2fs_bmap2', ['libext2fs']),
    ('libext2fs ext2fs_inode_size_set', r'ext2fs_inode_size_set', ['libext2fs']),
    ('libext2fs ext2fs_new_dir_block', r'ext2fs_new_dir_block', ['libext2fs']),
    ('libext2fs ext2fs_add_journal_inode', r'ext2fs_add_journal_inode', ['libext2fs']),
    ('libext2fs ext2fs_flush2', r'ext2fs_flush2', ['libext2fs']),
    ('libext2fs ext2fs_file_write', r'ext2fs_file_write', ['libext2fs']),
    ('libext2fs ext2fs_dirhash2', r'ext2fs_dirhash2', ['libext2fs']),
    ('libext2fs ext2fs_iblk', r'ext2fs_iblk', ['libext2fs']),
    ('libext2fs ext2fs_write_new_inode', r'ext2fs_write_new_inode', ['libext2fs']),
    ('libext2fs check_inode_uninit', r'check_inode_uninit', ['libext2fs']),
    ('ext4 driver', r'\bext[34]? ?(/ext4 )?driver|\bext3/ext4 driver|\bkernel\b', []),
    ('ext3 driver', r'\bext3 driver|\bext3/ext4 driver', []),
    ('ext4 driver jbd2', r'\bjbd2\b', ['ext4 driver']),
    ('ext4 driver FS_IOC_ENABLE_VERITY', r'FS_IOC_ENABLE_VERITY', ['ext4 driver']),
    ('ext4 driver EXT4_IOC_SET_TUNE_SB_PARAM', r'EXT4_IOC_SET_TUNE_SB_PARAM', ['ext4 driver']),
    ('ext4 driver casefold flag', r'chattr \+F|EXT4_CASEFOLD_FL', ['ext4 driver']),
    ('ext4 driver online resize', r'online resize', ['ext4 driver']),
    # ---- fix writers-table-4: rows for e2image, e2fsdroid letters, mklost+found, chattr, mke2fs -E/-T/-o values, E2FSCK_TIME, FS_IOC_ADD_ENCRYPTION_KEY.
    # A letter/value is matched case-sensitively ((?-i:...)): RULES are compiled with re.I, but -I/-i, -O/-o, -S/-s, -B/-b differ.
    ('e2image', r'\be2image\b', []),
] + [
    ('e2image -' + _l, r'\be2image\b\s*:?(?:\s+-\w+)*?\s+(?-i:-\w*%s)' % _l, ['e2image']) for _l in 'rQsIanbBfoOpc'
] + [
    ('e2fsdroid -' + _l, r'\be2fsdroid\b\s*:?(?:\s+-\w\b)*?\s+(?-i:-%s)(?![\w-])' % _l, ['e2fsdroid']) for _l in 'TCSpaDdBeug'
] + [
    ('mklost+found', r'mklost\+found', []),
    ('chattr', r'\bchattr\b', []),
    ('mke2fs -E', r'\b(?:mke2fs|mkfs\.ext4)\b(?:(?!tune2fs|e2fsck|debugfs)[^;]){0,60}?(?-i:(?<![\w-])-E\b)', ['mke2fs']),
    ('mke2fs -T', r'\b(?:mke2fs|mkfs\.ext4)\b(?:(?!tune2fs|e2fsck|debugfs)[^;]){0,60}?(?-i:(?<![\w-])-T\b)', ['mke2fs']),
    ('mke2fs -O fname_encoding', r'\b(?:mke2fs|mkfs\.ext4)\b(?:(?!tune2fs|e2fsck|debugfs)[^;]){0,60}?(?-i:(?<![\w-])-O)\s+(?:[\w^]+,)*fname_encoding\b', ['mke2fs']),
    ('mke2fs -o hurd', r'\b(?:mke2fs|mkfs\.ext4)\b(?:(?!tune2fs|e2fsck|debugfs)[^;]){0,60}?(?-i:(?<![\w-])-o)\s+(?:hurd|GNU)\b', ['mke2fs']),
    ('mke2fs -o freebsd', r'\b(?:mke2fs|mkfs\.ext4)\b(?:(?!tune2fs|e2fsck|debugfs)[^;]){0,60}?(?-i:(?<![\w-])-o)\s+freebsd\b', ['mke2fs']),
    ('mke2fs -o lites', r'\b(?:mke2fs|mkfs\.ext4)\b(?:(?!tune2fs|e2fsck|debugfs)[^;]){0,60}?(?-i:(?<![\w-])-o)\s+lites\b', ['mke2fs']),
    ('mke2fs -o 2', r'\b(?:mke2fs|mkfs\.ext4)\b(?:(?!tune2fs|e2fsck|debugfs)[^;]){0,60}?(?-i:(?<![\w-])-o)\s+\d+\b', ['mke2fs']),
    ('env E2FSCK_TIME', r'\bE2FSCK_TIME\b', ['e2fsck']),
    ('ext4 driver FS_IOC_ADD_ENCRYPTION_KEY', r'FS_IOC_ADD_ENCRYPTION_KEY', ['ext4 driver']),
]
RULES = [(r, re.compile(p, re.I | re.S), s) for r, p, s in RULES]

# ---- raw-edit fields: `set_super_value <field>`, `set_inode_field <ino> <field>`, `set_block_group <n> <field>`, `set_mmp_value <field>`
FIELD_CMDS = [
    ('set_super_value', r'\b(?:set_super_value|ssv)\s+([A-Za-z_]\w*)'),
    ('set_inode_field', r'\b(?:set_inode_field|sif)\s+(?:<[^>]*>|\d+|/\S*)\s+([A-Za-z_]\w*)'),
    ('set_block_group', r'\b(?:set_block_group|set_bg|sbg)\s+(?:<[^>]*>|\d+)\s+([A-Za-z_]\w*)'),
    ('set_mmp_value', r'\b(?:set_mmp_value|smmp)\s+([A-Za-z_]\w*)'),
]
FIELD_CMDS = [(c, re.compile(p)) for c, p in FIELD_CMDS]
NOT_FIELDS = {'command', 'commands', 'field', 'fields', 'value', 'values', 'or', 'and', 'to', 'on', 'with', 'in', 'from', 'of',
              'the', 'a', 'for', 'is', 'then', 'writes', 'edit', 'raw', 'that', 'which', 'as', 'by', 'at'}
FIELD_PREFIX = {'set_super_value': 's_', 'set_inode_field': 'i_', 'set_block_group': 'bg_', 'set_mmp_value': 'mmp_'}


def raw_fields(text):
    """[(command, field as written)] named right after a raw-edit command of a debugfs writer text"""
    out = []
    if not re.search(r'\bdebugfs\b', text):
        return out
    text = re.sub(r'\b(set_super_value|set_inode_field|set_block_group|set_bg|set_mmp_value|ssv|sif|sbg|smmp)\s+(?=\1\b)', '', text)
    for cmd, rx in FIELD_CMDS:
        for m in rx.finditer(text):
            f = m.group(1)
            if f.lower() not in NOT_FIELDS and (cmd, f) not in out:
                out.append((cmd, f))
    return out


def field_row(cmd, f, table):
    """table row name for a raw-edit field, or None.  find_field strips the prefix (s_, i_, bg_); an array element `block[2]`
    is the field `block`; the _hi/_lo suffix names the half of a field that has a row."""
    base = re.sub(r'\[.*', '', f)
    cands = [base]
    pre = FIELD_PREFIX[cmd]
    if base.startswith(pre):
        cands.append(base[len(pre):])
    if cmd == 'set_block_group' and base.startswith('bg_'):
        cands.append(base[3:])
    for c in list(cands):
        for suf in ('_hi', '_lo', '_high', '_low'):
            if c.endswith(suf):
                cands.append(c[:-len(suf)])
    for c in cands:
        row = 'debugfs %s %s' % (cmd, c)
        if row in table and table[row] != 'NOT FOUND':
            return row
    return None


LIBRARY_ROW = r'^libext2fs\b'

GENERIC = {'mke2fs', 'tune2fs', 'e2fsck', 'resize2fs', 'debugfs', 'fuse2fs', 'e2fsdroid', 'e2undo', 'e4defrag', 'libext2fs',
           'ext4 driver', 'ext3 driver', 'e2image'}


def map_writer(writer, option, table):
    """rows named by the writer text (specific rows also by the option text; the option often names the mke2fs
    used only to prepare the volume), with redundant generic rows removed."""
    both = '%s %s' % (writer, option)
    hit = [r for r, rx, _ in RULES if r in table and rx.search(writer if r in GENERIC else both)]
    drop = set()
    for r, rx, sup in RULES:
        if r in hit:
            drop.update(sup)
    # fix writers-table-4: the generic 'mke2fs -E' row binds only when no specific 'mke2fs -E <option>' row matches; the specific rows
    # are looked up in the table for every option the text names (a rule-less option such as orphan_file_size gets its own row)
    if 'mke2fs -E' in hit:
        names = []
        for m in re.finditer(r'(?<![\w-])-E\s+([A-Za-z_][\w-]*)(?:=[^\s,]*)?((?:,[A-Za-z_][\w-]*(?:=[^\s,]*)?)*)(?:\s*/\s*([A-Za-z_]\w*))?', both):
            names += [m.group(1)] + re.findall(r'[A-Za-z_][\w-]*', re.sub(r'=[^\s,]*', '', m.group(2) or '')) + ([m.group(3)] if m.group(3) else [])
        for n in names:
            row = 'mke2fs -E ' + E_ALIAS.get(n, n)
            if row in table and table[row] != 'NOT FOUND' and row not in hit:
                hit.append(row)
        if any(r.startswith('mke2fs -E ') for r in hit):
            drop.update(['mke2fs', 'mke2fs -E'])
    # a text naming an ext4 driver sub-feature alongside a user-space tool keeps both
    return [r for r in hit if r not in drop]



E_ALIAS = {'extents': 'extent', 'fname_encoding': 'casefold', 'gdt_csum': 'uninit_bg'}


def raw_field_rows(text, table):
    """[(command, field, row or None)] for the raw-edit fields a debugfs writer text names"""
    return [(cmd, f, field_row(cmd, f, table)) for cmd, f in raw_fields(text)]


# ---- writers table rows (from build_writers_table.py) ------------------------------------------------------------------------
A = 'add'      # file added: git log --diff-filter=A -- <paths>
S = 'S'        # pickaxe:    git log -S<regex> --pickaxe-regex -- <paths>; the token is matched WHOLE (see wordpat)
C = 'commit'   # named commit(s)
P = 'pred'     # content predicate evaluated on the source of every release tag (parser site / mask / command table)

_REQ = re.compile(r'\brequest\s+\w+\s*,\s*"(?:[^"\\]|\\.)*"\s*,\s*([^;]*);', re.S)


def ct_command(name, file='debugfs/debug_cmds.ct'):
    """name is one of the command names (aliases) of a `request` entry of the debugfs command table"""
    def p(rd):
        t = rd(file)
        return t is not None and any(name in [a.strip() for a in m.group(1).split(',')] for m in _REQ.finditer(t))
    return p



E, L = 'e2fsprogs', 'linux'
DC = ['debugfs/debug_cmds.ct']
MK, TU, E2F = 'misc/mke2fs.c', 'misc/tune2fs.c', 'e2fsck/unix.c'


def ext_opt(prog, path, fn, tok, row_desc=None):
    """-E / -J / -o style token: the literal "tok" appears in the program's option-parsing function"""
    return Pred(quoted_in_fn(tok, path, fn), path,
                '"%s" literal in %s() of %s' % (tok, fn, '/'.join(path)), [('"%s"' % tok, path)])


def letter_opt(letter, path, fn):
    return Pred(case_in_fn(letter, [path], fn), [path], "case '%s' in %s() of %s" % (letter, fn, path),
                [("case '%s'" % letter, [path])])


def ct_cmd(name):
    return Pred(ct_command(name), DC, 'command "%s" is an alias of a request entry of debugfs/debug_cmds.ct' % name,
                [(name, DC)])
SPECS = [
    # tool, tree, kind, arg (paths for A; (pattern, paths) for S; shas for C)
    ('mke2fs', E, A, ['misc/mke2fs.c']),
    ('tune2fs', E, A, ['misc/tune2fs.c']),
    ('e2fsck', E, A, ['e2fsck/unix.c']),
    ('resize2fs', E, A, ['resize/main.c']),
    ('debugfs', E, A, ['debugfs/debugfs.c']),
    ('fuse2fs', E, A, ['misc/fuse2fs.c']),
    ('e2undo', E, A, ['misc/e2undo.c']),
    ('e4defrag', E, A, ['misc/e4defrag.c']),
    ('libext2fs', E, A, ['lib/ext2fs/ext2fs.h']),
    ('mke2fs -d', E, A, ['misc/create_inode.c']),
    ('mke2fs -d copy_fs_verity', E, S, ('copy_fs_verity', ['misc/create_inode.c'])),
    ('mke2fs -d COPY_FLAGS_MASK', E, S, ('COPY_FLAGS_MASK', ['misc/create_inode.c'])),
    ('mke2fs -E hash_seed', E, P, ext_opt('mke2fs', [MK], 'parse_extended_opts', 'hash_seed')),
    ('mke2fs -E encoding_flags', E, P, ext_opt('mke2fs', [MK], 'parse_extended_opts', 'encoding_flags')),
    ('tune2fs -E encoding_flags', E, P, ext_opt('tune2fs', [TU], 'parse_extended_opts', 'encoding_flags')),
    ('tune2fs -Q', E, P, letter_opt('Q', TU, 'parse_tune2fs_options')),
    ('e2fsck -D', E, P, letter_opt('D', E2F, 'PRS')),
    ('debugfs write', E, P, ct_cmd('write')),
    ('debugfs write sparse-host holes', E, C, ['c756ec42']),
    ('debugfs write any-host holes', E, C, ['76f132349182']),
    ('debugfs mkdir', E, P, ct_cmd('mkdir')),
    ('debugfs mknod', E, P, ct_cmd('mknod')),
    ('debugfs symlink', E, P, ct_cmd('symlink')),
    ('debugfs link', E, P, ct_cmd('link')),
    ('debugfs unlink', E, P, ct_cmd('unlink')),
    ('debugfs expand_dir', E, P, ct_cmd('expand_dir')),
    ('debugfs punch', E, P, ct_cmd('punch')),
    ('debugfs fallocate', E, P, ct_cmd('fallocate')),
    ('debugfs ea_set', E, P, ct_cmd('ea_set')),
    ('debugfs ea_rm', E, P, ct_cmd('ea_rm')),
    ('debugfs journal_open', E, P, ct_cmd('journal_open')),
    ('debugfs journal_write', E, P, ct_cmd('journal_write')),
    ('debugfs journal_close', E, P, ct_cmd('journal_close')),
    ('debugfs journal_run', E, P, ct_cmd('journal_run')),
    ('debugfs set_inode_field', E, P, ct_cmd('set_inode_field')),
    ('debugfs set_super_value', E, P, ct_cmd('set_super_value')),
    ('debugfs zap_block', E, P, ct_cmd('zap_block')),
    # raw-edit commands (fix-3): the command row dates the command; a field row (below, from set_fields.c) dates one field
    ('debugfs set_block_group', E, P, ct_cmd('set_block_group')),     # also set_bg / sbg: same debug_cmds.ct entry
    ('debugfs set_mmp_value', E, P, ct_cmd('set_mmp_value')),
    ('debugfs modify_inode', E, P, ct_cmd('modify_inode')),
    ('debugfs dirty_filesys', E, P, ct_cmd('dirty_filesys')),
    ('debugfs clri', E, P, ct_cmd('clri')),
    ('debugfs freei', E, P, ct_cmd('freei')),
    ('debugfs seti', E, P, ct_cmd('seti')),
    ('debugfs freeb', E, P, ct_cmd('freeb')),
    ('debugfs setb', E, P, ct_cmd('setb')),
    ('libext2fs ext2fs_fallocate', E, A, ['lib/ext2fs/fallocate.c']),
    ('libext2fs ext2fs_punch', E, A, ['lib/ext2fs/punch.c']),
    ('libext2fs ext2fs_link', E, A, ['lib/ext2fs/link.c']),
    ('libext2fs ext2fs_unlink', E, A, ['lib/ext2fs/unlink.c']),
    ('libext2fs ext2fs_symlink', E, A, ['lib/ext2fs/symlink.c']),
    ('libext2fs ext2fs_mkdir', E, A, ['lib/ext2fs/mkdir.c']),
    ('libext2fs ext2fs_expand_dir', E, A, ['lib/ext2fs/expanddir.c']),
    ('libext2fs ext2fs_xattr_set', E, S, ('ext2fs_xattr_set', ['lib/ext2fs/ext_attr.c'])),
    ('libext2fs ext2fs_xattrs_write', E, S, ('ext2fs_xattrs_write', ['lib/ext2fs/ext_attr.c'])),
    ('libext2fs ext2fs_bmap2', E, S, ('ext2fs_bmap2', ['lib/ext2fs/bmap.c'])),
    ('libext2fs ext2fs_inode_size_set', E, S, ('ext2fs_inode_size_set', ['lib/ext2fs/'])),
    ('libext2fs ext2fs_new_dir_block', E, S, ('ext2fs_new_dir_block', ['lib/ext2fs/'])),
    ('libext2fs ext2fs_add_journal_inode', E, S, ('ext2fs_add_journal_inode', ['lib/ext2fs/'])),
    ('libext2fs ext2fs_flush2', E, S, ('ext2fs_flush2', ['lib/ext2fs/'])),
    ('libext2fs ext2fs_file_write', E, S, ('ext2fs_file_write', ['lib/ext2fs/fileio.c'])),
    ('libext2fs ext2fs_dirhash2', E, S, ('ext2fs_dirhash2', ['lib/ext2fs/'])),
    ('libext2fs ext2fs_iblk', E, S, ('ext2fs_iblk_add_blocks', ['lib/ext2fs/'])),
    ('libext2fs ext2fs_write_new_inode', E, S, ('ext2fs_write_new_inode', ['lib/ext2fs/'])),
    ('libext2fs check_inode_uninit', E, S, ('check_inode_uninit', ['lib/ext2fs/'])),
    ('ext4 driver', L, S, ('ext4_fill_super', ['fs/ext4/super.c'])),
    ('ext3 driver', L, A, ['fs/ext3/super.c']),
    ('ext4 driver jbd2', L, A, ['fs/jbd2/journal.c']),
    ('ext4 driver FS_IOC_ENABLE_VERITY', L, S, ('FS_IOC_ENABLE_VERITY', ['fs/ext4/ioctl.c'])),
    ('ext4 driver EXT4_IOC_SET_TUNE_SB_PARAM', L, S, ('EXT4_IOC_SET_TUNE_SB_PARAM', ['fs/ext4/ioctl.c'])),
    ('ext4 driver casefold flag', L, S, ('EXT4_CASEFOLD_FL', ['fs/ext4/ext4.h'])),
    ('ext4 driver online resize', L, S, ('ext4_group_add', ['fs/ext4/resize.c'])),
]

# ---- rows for the options and features a record's `requires` can name (since-before-requires) ----------------
# Row names:  'mke2fs -O <feature>'    first release whose mke2fs accepts the feature: the macro is in mke2fs's ok_features mask
#                                      AND lib/e2p/feature.c names the feature (e2p_edit_feature parses the name first)
#             'tune2fs -O <feature>'   same with tune2fs's ok_features (set) or clear_ok_features (clear) masks
#             'e2p feature <feature>'  first release whose feature table (lib/e2p/feature.c) holds the string "<feature>"
#             'mke2fs -E <opt>', 'mke2fs -J <opt>', 'mke2fs -<letter>', 'tune2fs -<letter>', 'tune2fs -E <opt>', 'env <NAME>' ...
#             The option rows ask the program's own parser (the literal in parse_extended_opts / parse_journal_opts, the case
#             label in the getopt switch), never "does the token occur anywhere in the file".
FEATURE_MACROS = {
    '64bit': 'EXT4_FEATURE_INCOMPAT_64BIT', 'bigalloc': 'EXT4_FEATURE_RO_COMPAT_BIGALLOC',
    'dir_index': 'EXT2_FEATURE_COMPAT_DIR_INDEX', 'dir_nlink': 'EXT4_FEATURE_RO_COMPAT_DIR_NLINK',
    'ea_inode': 'EXT4_FEATURE_INCOMPAT_EA_INODE', 'encrypt': 'EXT4_FEATURE_INCOMPAT_ENCRYPT',
    'ext_attr': 'EXT2_FEATURE_COMPAT_EXT_ATTR', 'extent': 'EXT3_FEATURE_INCOMPAT_EXTENTS',
    'extra_isize': 'EXT4_FEATURE_RO_COMPAT_EXTRA_ISIZE', 'fast_commit': 'EXT4_FEATURE_COMPAT_FAST_COMMIT',
    'filetype': 'EXT2_FEATURE_INCOMPAT_FILETYPE', 'flex_bg': 'EXT4_FEATURE_INCOMPAT_FLEX_BG',
    'has_journal': 'EXT3_FEATURE_COMPAT_HAS_JOURNAL', 'huge_file': 'EXT4_FEATURE_RO_COMPAT_HUGE_FILE',
    'inline_data': 'EXT4_FEATURE_INCOMPAT_INLINE_DATA', 'journal_dev': 'EXT3_FEATURE_INCOMPAT_JOURNAL_DEV',
    'large_dir': 'EXT4_FEATURE_INCOMPAT_LARGEDIR', 'large_file': 'EXT2_FEATURE_RO_COMPAT_LARGE_FILE',
    'meta_bg': 'EXT2_FEATURE_INCOMPAT_META_BG', 'metadata_csum': 'EXT4_FEATURE_RO_COMPAT_METADATA_CSUM',
    'metadata_csum_seed': 'EXT4_FEATURE_INCOMPAT_CSUM_SEED', 'mmp': 'EXT4_FEATURE_INCOMPAT_MMP',
    'orphan_file': 'EXT4_FEATURE_COMPAT_ORPHAN_FILE', 'project': 'EXT4_FEATURE_RO_COMPAT_PROJECT',
    'quota': 'EXT4_FEATURE_RO_COMPAT_QUOTA', 'resize_inode': 'EXT2_FEATURE_COMPAT_RESIZE_INODE',
    'sparse_super': 'EXT2_FEATURE_RO_COMPAT_SPARSE_SUPER', 'sparse_super2': 'EXT4_FEATURE_COMPAT_SPARSE_SUPER2',
    'stable_inodes': 'EXT4_FEATURE_COMPAT_STABLE_INODES', 'uninit_bg': 'EXT4_FEATURE_RO_COMPAT_GDT_CSUM',
    'verity': 'EXT4_FEATURE_RO_COMPAT_VERITY', 'read-only': 'EXT4_FEATURE_RO_COMPAT_READONLY',
}
FEATURE_C = 'lib/e2p/feature.c'
MK_MASK, TU_MASK = ['ok_features'], ['ok_features', 'clear_ok_features']


def e2p_names(names):
    names = [names] if isinstance(names, str) else names
    return Pred(quoted_in_fn(names, [FEATURE_C], None), [FEATURE_C],
                'feature table of %s holds %s' % (FEATURE_C, ' / '.join('"%s"' % n for n in names)),
                [('"%s"' % n, [FEATURE_C]) for n in names])


def accepted(prog, path, arrays, macros, names):
    """prog accepts -O <name>: macro in the mask array(s) of `path` and the e2p table names the feature"""
    macros = [macros] if isinstance(macros, str) else macros
    e = e2p_names(names)
    return Pred(all_of(in_mask(macros, path, arrays), e.fn), [path, FEATURE_C],
                '%s in %s mask %s (%s)' % (' / '.join(macros), prog, '+'.join(arrays), e.desc),
                [(m, [path]) for m in macros] + e.pick)


for _f, _m in sorted(FEATURE_MACROS.items()):
    SPECS.append(('mke2fs -O ' + _f, E, P, accepted('mke2fs', MK, MK_MASK, _m, _f)))
    SPECS.append(('tune2fs -O ' + _f, E, P, accepted('tune2fs', TU, TU_MASK, _m, _f)))
    SPECS.append(('e2p feature ' + _f, E, P, e2p_names(_f)))
SPECS.append(('debugfs feature', E, P, ct_cmd('feature')))
# casefold was named fname_encoding in v1.45.0: the row follows the feature bit, not the name
_CF = ['EXT4_FEATURE_INCOMPAT_CASEFOLD', 'EXT4_FEATURE_INCOMPAT_FNAME_ENCODING']
SPECS.append(('mke2fs -O casefold', E, P, accepted('mke2fs', MK, MK_MASK, _CF, 'casefold')))
SPECS.append(('tune2fs -O casefold', E, P, accepted('tune2fs', TU, TU_MASK, _CF, 'casefold')))
SPECS.append(('mke2fs -O casefold (feature bit)', E, P, accepted('mke2fs', MK, MK_MASK, _CF, ['casefold', 'fname_encoding'])))
SPECS.append(('tune2fs -O casefold (feature bit)', E, P, accepted('tune2fs', TU, TU_MASK, _CF, ['casefold', 'fname_encoding'])))
# the ext4 driver sets the encrypt flag itself on a read-write mount with test_dummy_encryption (6ddb2447846a, v4.1)
SPECS.append(('ext4 driver test_dummy_encryption sets encrypt', L, C, ['6ddb2447846a']))
for _o in ['lazy_itable_init', 'lazy_journal_init', 'packed_meta_blocks', 'root_owner', 'root_perms', 'orphan_file_size',
           'mmp_update_interval', 'quotatype', 'test_fs', 'revision', 'stride', 'stripe_width', 'num_backup_sb',
           'resize', 'discard', 'offset', 'desc_size']:
    SPECS.append(('mke2fs -E ' + _o, E, P, ext_opt('mke2fs', [MK], 'parse_extended_opts', _o)))
for _o in ['size', 'device', 'location', 'fast_commit_size', 'v1_superblock']:
    SPECS.append(('mke2fs -J ' + _o, E, P, ext_opt('mke2fs', ['misc/util.c', MK], 'parse_journal_opts', _o)))
for _l in 'bdegGiILmMNoU':
    if _l != 'd':
        SPECS.append(('mke2fs -' + _l, E, P, letter_opt(_l, MK, 'PRS')))
for _l in 'CcgijoTuzI':
    SPECS.append(('tune2fs -' + _l, E, P, letter_opt(_l, TU, 'parse_tune2fs_options')))
for _o in ['hash_alg', 'mount_opts', 'stride', 'stripe_width', 'clear_mmp', 'force_fsck', 'test_fs']:
    SPECS.append(('tune2fs -E ' + _o, E, P, ext_opt('tune2fs', [TU], 'parse_extended_opts', _o)))
for _o in ['debug', 'bsdgroups', 'user_xattr', 'acl', 'uid16', 'journal_data', 'journal_data_ordered',
           'journal_data_writeback', 'nobarrier', 'block_validity', 'discard', 'nodelalloc']:
    SPECS.append(('tune2fs -o ' + _o, E, P, ext_opt('tune2fs', ['lib/e2p/mntopts.c'], None, _o)))
SPECS += [
    ('e2fsck -E bmap2extent', E, P, ext_opt('e2fsck', [E2F], 'parse_extended_opts', 'bmap2extent')),
    ('e2undo -f', E, P, letter_opt('f', 'misc/e2undo.c', 'main')),
    ('resize2fs -S', E, P, letter_opt('S', 'resize/main.c', 'main')),
    ('resize2fs -b', E, P, letter_opt('b', 'resize/main.c', 'main')),
    ('resize2fs -s', E, P, letter_opt('s', 'resize/main.c', 'main')),
    ('env E2FSPROGS_FAKE_TIME', E, S, ('E2FSPROGS_FAKE_TIME', ['lib/ext2fs/', 'misc/', 'e2fsck/', 'lib/e2p/'])),
    ('env E2FSPROGS_UNDO_DIR', E, S, ('E2FSPROGS_UNDO_DIR', ['lib/ext2fs/', 'misc/', 'e2fsck/', 'resize/'])),
    ('env MKE2FS_FIRST_META_BG', E, S, ('MKE2FS_FIRST_META_BG', ['misc/mke2fs.c'])),
    ('env RESIZE2FS_FORCE_ITABLE_INIT', E, S, ('RESIZE2FS_FORCE_ITABLE_INIT', ['resize/'])),
    ('env RESIZE2FS_FORCE_LAZY_ITABLE_INIT', E, S, ('RESIZE2FS_FORCE_LAZY_ITABLE_INIT', ['resize/'])),
    ('mke2fs.conf enable_periodic_fsck', E, S, ('"enable_periodic_fsck"', ['misc/mke2fs.c'])),
    ('mke2fs.conf make_hugefiles', E, S, ('"make_hugefiles"', ['misc/mke2fs.c', 'misc/mk_hugefiles.c'])),
]
# e2fsdroid (contrib/android), an official writer by user decision 2026-12-06 ("Include it.")
SPECS += [
    ('e2fsdroid', E, A, ['contrib/android/e2fsdroid.c']),
    ('e2fsdroid -s', E, C, ['611d34137760']),
    ('e2fsdroid -f', E, P, letter_opt('f', 'contrib/android/e2fsdroid.c', 'main')),
]


# ---- fix writers-table-2: rows for writers that the catalog's written_by entries (or the brief) name and the table lacked ----
# New predicate helpers (same method as above: the program's own parser / table / lookup, at every release tag).
def literal(tok, files, what):
    """the C string literal "tok" anywhere in the code (comments removed) of the files; `what` says which kind of site it is"""
    return Pred(quoted_in_fn(tok, files, None), files, '"%s" literal in %s (%s)' % (tok, '/'.join(files), what),
                [('"%s"' % tok, files)])


def profile_key(key, files):
    """config key: "key" is an argument of a profile lookup call (get_*_from_profile / profile_get_*) in the files"""
    rx = re.compile(r'(?:_from_profile|profile_get_\w+)\s*\([^;]*?"%s"' % re.escape(key), re.S)
    return Pred(lambda rd: bool(rx.search(_scan(rd, files, None, 'fn'))), files,
                'profile lookup of "%s" (get_*_from_profile / profile_get_*) in %s' % (key, '/'.join(files)),
                [('"%s"' % key, files)])


def getenv_call(name, files):
    """env var: getenv("NAME") (also ext2fs_safe_getenv) in the files"""
    rx = re.compile(r'getenv\s*\(\s*"%s"' % re.escape(name))
    return Pred(lambda rd: bool(rx.search(_scan(rd, files, None, 'fn'))), files,
                'getenv("%s") call in %s' % (name, '/'.join(files)), [('"%s"' % name, files)])


def ct_cmd_letter(name, letter, fn):
    """debugfs command `name` exists in debug_cmds.ct AND its handler fn has `case 'letter'` in its getopt switch"""
    DB = 'debugfs/debugfs.c'
    c, l = ct_command(name), case_in_fn(letter, [DB], fn)
    return Pred(all_of(c, l), DC + [DB], 'command "%s" in debug_cmds.ct and case \'%s\' in %s() of %s' % (name, letter, fn, DB),
                [(name, DC), ("case '%s'" % letter, [DB])])


def tune2fs_J(tok):
    """tune2fs -J <tok>: case 'J' in parse_tune2fs_options AND the literal in parse_journal_opts (misc/util.c, or tune2fs.c in old releases)"""
    a, b = letter_opt('J', TU, 'parse_tune2fs_options'), quoted_in_fn(tok, ['misc/util.c', TU], 'parse_journal_opts')
    return Pred(all_of(a.fn, b), ['misc/util.c', TU],
                "case 'J' in parse_tune2fs_options() of %s and \"%s\" literal in parse_journal_opts() of misc/util.c" % (TU, tok),
                [("case 'J'", [TU]), ('"%s"' % tok, ['misc/util.c', TU])])


RESIZE_SRC = ['resize/online.c', 'resize/main.c', 'resize/resize2fs.c']
SPECS += [
    # debugfs commands and flags
    ('debugfs bmap -a', E, P, ct_cmd_letter('bmap', 'a', 'do_bmap')),
    ('debugfs close_filesys -a', E, P, ct_cmd_letter('close_filesys', 'a', 'do_close_filesys')),
    ('debugfs copy_inode', E, P, ct_cmd('copy_inode')),
    ('debugfs undelete', E, P, ct_cmd('undelete')),               # also undel: same debug_cmds.ct entry
    ('debugfs rm', E, P, ct_cmd('rm')),
    ('debugfs rmdir', E, P, ct_cmd('rmdir')),
    ('debugfs kill_file', E, P, ct_cmd('kill_file')),
    ('debugfs close_filesys', E, P, ct_cmd('close_filesys')),
    # environment variables: the getenv call
    ('env SOURCE_DATE_EPOCH', E, P, getenv_call('SOURCE_DATE_EPOCH', ['lib/ext2fs/initialize.c', 'lib/ext2fs/openfs.c'])),
    ('env RESIZE2FS_KERNEL_VERSION', E, P, getenv_call('RESIZE2FS_KERNEL_VERSION', RESIZE_SRC)),
    # mke2fs options
    ('mke2fs -E root_selinux', E, P, ext_opt('mke2fs', [MK], 'parse_extended_opts', 'root_selinux')),
    ('mke2fs -E encoding', E, P, ext_opt('mke2fs', [MK], 'parse_extended_opts', 'encoding')),
    ('mke2fs -E fname_encoding', E, P, ext_opt('mke2fs', [MK], 'parse_extended_opts', 'fname_encoding')),
    ('mke2fs -E fname_encoding_flags', E, P, ext_opt('mke2fs', [MK], 'parse_extended_opts', 'fname_encoding_flags')),
    ('mke2fs -z', E, P, letter_opt('z', MK, 'PRS')),
    ('mke2fs -r', E, P, letter_opt('r', MK, 'PRS')),
    ('mke2fs -S', E, P, letter_opt('S', MK, 'PRS')),
    ('mke2fs -l', E, P, letter_opt('l', MK, 'PRS')),
    ('mke2fs -c', E, P, letter_opt('c', MK, 'PRS')),
    ('e2fsck -c', E, P, letter_opt('c', E2F, 'PRS')),
    # tune2fs options
    ('tune2fs -E orphan_file_size', E, P, ext_opt('tune2fs', [TU], 'parse_extended_opts', 'orphan_file_size')),
    ('tune2fs -J size', E, P, tune2fs_J('size')),
    ('tune2fs -J device', E, P, tune2fs_J('device')),
    ('e2label', E, P, literal('e2label', [TU], 'tune2fs.c runs as e2label when argv[0] is e2label')),
] + [('tune2fs -' + _l, E, P, letter_opt(_l, TU, 'parse_tune2fs_options')) for _l in 'UeLMmr'] + [
    # mke2fs.conf keys: the profile lookup in mke2fs.c / mk_hugefiles.c
    ('mke2fs.conf ' + _k, E, P, profile_key(_k, [MK])) for _k in
    ['reserved_ratio', 'default_mntopts', 'hash_alg', 'set_raid_stride', 'set_raid_stripe', 'force_undo', 'undo_dir']
] + [
    ('mke2fs.conf ' + _k, E, P, profile_key(_k, ['misc/mk_hugefiles.c', MK])) for _k in
    ['num_hugefiles', 'hugefiles_size', 'hugefiles_align', 'hugefiles_dir', 'zero_hugefiles']
] + [
    ('mke2fs undo default dir /var/lib/e2fsprogs', E, P, literal('/var/lib/e2fsprogs', [MK], 'default of the undo_dir lookup, the undo file path when E2FSPROGS_UNDO_DIR is unset')),
]


# ---- fix writers-table-3: rows reviewers found missing (tune2fs -J sub-options, debugfs set_current_time, e2fsck -E, kernel ioctls) ----
# Same method: the program's own parser / command table / ioctl switch, evaluated on every release tag.
def tune2fs_J_used(tok, used_rx, used_desc):
    """tune2fs -J <tok>: as tune2fs_J, AND tune2fs.c itself consumes what parse_journal_opts sets (used_rx matches the code of tune2fs.c)"""
    base = tune2fs_J(tok)
    rx = re.compile(used_rx, re.S)
    return Pred(all_of(base.fn, lambda rd: bool(rx.search(_scan(rd, [TU], None, 'fn')))), base.files,
                base.desc + '; and tune2fs.c uses it (%s)' % used_desc, base.pick)


def ct_cmd_letter_in(name, letter, fn, file):
    """debugfs command `name` exists in debug_cmds.ct AND `case 'letter'` in its handler fn in `file`"""
    c, l = ct_command(name), case_in_fn(letter, [file], fn)
    return Pred(all_of(c, l), DC + [file], 'command "%s" in debug_cmds.ct and case \'%s\' in %s() of %s' % (name, letter, fn, file),
                [(name, DC), ("case '%s'" % letter, [file])])


def fuse_opt(tok):
    """fuse2fs -o <tok>: FUSE2FS_OPT("tok", ...) entry of the option table in misc/fuse2fs.c"""
    rx = re.compile(r'FUSE2FS_OPT\s*\(\s*"%s"' % re.escape(tok))
    return Pred(lambda rd: bool(rx.search(_scan(rd, ['misc/fuse2fs.c'], None, 'fn'))), ['misc/fuse2fs.c'],
                'FUSE2FS_OPT("%s", ...) entry of the fuse2fs own option table in misc/fuse2fs.c (an option not in that table is passed on to libfuse)' % tok,
                [('"%s"' % tok, ['misc/fuse2fs.c'])])


def ext_opt_dev(prog, path, fn, tok):
    """ext_opt; clear_all_uninit_bits sits inside #ifdef CONFIG_DEVELOPER_FEATURES (developer builds only): say so in the row"""
    p = ext_opt(prog, path, fn, tok)
    if tok == 'clear_all_uninit_bits':
        p.desc += ' (inside #ifdef CONFIG_DEVELOPER_FEATURES: compiled in developer builds only)'
    return p


IOCTL_C = 'fs/ext4/ioctl.c'


def ioctl_case(names, also_fileattr=False):
    """kernel ioctl: `case NAME:` (any of the names, an old and a new spelling of one ioctl number) in the ioctl switch of fs/ext4/ioctl.c
    (ext4_ioctl / __ext4_ioctl).  also_fileattr: from v5.13 FS_IOC_[GS]ETFLAGS / FS_IOC_FS[GS]ETXATTR leave the switch and are served
    by ext4_fileattr_set(), defined in the same file; that definition counts too."""
    names = [names] if isinstance(names, str) else names
    rx = re.compile(r'\bcase\s+(?:%s)\s*:' % '|'.join(re.escape(n) for n in names))

    def p(rd):
        t = rd(IOCTL_C)
        if t is None:
            return False
        t = nocomment(t)
        if rx.search(func_body(t, 'ext4_ioctl') + '\n' + func_body(t, '__ext4_ioctl')):
            return True
        return bool(also_fileattr and func_body(t, 'ext4_fileattr_set'))
    desc = '`case %s:` in the ioctl switch (ext4_ioctl / __ext4_ioctl) of %s' % (' / '.join(names), IOCTL_C)
    if also_fileattr:
        desc += ' or, from v5.13, ext4_fileattr_set() defined in it'
    return Pred(p, [IOCTL_C], desc, [('case ' + n, [IOCTL_C]) for n in names])


SPECS += [
    # debugfs
    ('debugfs set_current_time', E, P, ct_cmd('set_current_time')),
    ('debugfs bmap', E, P, ct_cmd('bmap')),
    ('debugfs -w', E, P, letter_opt('w', 'debugfs/debugfs.c', 'main')),
    ('debugfs -R', E, P, letter_opt('R', 'debugfs/debugfs.c', 'main')),
    ('debugfs ea_set -r', E, P, ct_cmd_letter_in('ea_set', 'r', 'do_set_xattr', 'debugfs/xattrs.c')),
    ('debugfs journal_open -c', E, P, ct_cmd_letter_in('journal_open', 'c', 'do_journal_open', 'debugfs/do_journal.c')),
    ('debugfs journal_open -v', E, P, ct_cmd_letter_in('journal_open', 'v', 'do_journal_open', 'debugfs/do_journal.c')),
    ('debugfs journal_write -b', E, P, ct_cmd_letter_in('journal_write', 'b', 'do_journal_write', 'debugfs/do_journal.c')),
    ('debugfs journal_write -r', E, P, ct_cmd_letter_in('journal_write', 'r', 'do_journal_write', 'debugfs/do_journal.c')),
    ('debugfs journal_write -c', E, P, ct_cmd_letter_in('journal_write', 'c', 'do_journal_write', 'debugfs/do_journal.c')),
    # tune2fs -J: the shared parse_journal_opts literal AND tune2fs.c consuming the value it sets
    ('tune2fs -J location', E, P, tune2fs_J_used('location', r'\bjournal_location_string\b', 'journal_location_string')),
    ('tune2fs -J v1_superblock', E, P, tune2fs_J_used('v1_superblock', r'ext2fs_add_journal_inode\w*\s*\([^;]*\bjournal_flags\b',
                                                      'journal_flags passed to ext2fs_add_journal_inode*')),
    ('tune2fs -J fast_commit_size', E, P, tune2fs_J_used('fast_commit_size', r'figure_journal_size\s*\([^;]*\bjournal_fc_size\b',
                                                         'journal_fc_size passed to figure_journal_size')),
    # mke2fs -O alias spelling
    ('mke2fs -O extents', E, P, accepted('mke2fs', MK, MK_MASK, 'EXT3_FEATURE_INCOMPAT_EXTENTS', 'extents')),
    # fuse2fs option table
    ('fuse2fs -o rw', E, P, fuse_opt('rw')),
] + [
    # e2fsck -E: every literal of parse_extended_opts() (bmap2extent already has its row)
    ('e2fsck -E ' + _o, E, P, ext_opt_dev('e2fsck', [E2F], 'parse_extended_opts', _o)) for _o in
    ['ea_ver', 'readahead_kb', 'fragcheck', 'journal_only', 'discard', 'nodiscard', 'optimize_extents', 'no_optimize_extents',
     'inode_count_fullmap', 'no_inode_count_fullmap', 'log_filename', 'problem_log', 'fixes_only', 'unshare_blocks',
     'check_encoding', 'clear_all_uninit_bits']
] + [
    # kernel ioctls (tree linux): first release whose fs/ext4/ioctl.c handles it
    ('ext4 driver ' + _n, L, P, ioctl_case(_a, _fa)) for _n, _a, _fa in [
        ('FS_IOC_SETFLAGS', ['FS_IOC_SETFLAGS', 'EXT4_IOC_SETFLAGS'], True),
        ('EXT4_IOC_SETFLAGS', ['FS_IOC_SETFLAGS', 'EXT4_IOC_SETFLAGS'], True),
        ('FS_IOC_FSSETXATTR', ['FS_IOC_FSSETXATTR', 'EXT4_IOC_FSSETXATTR'], True),
        ('EXT4_IOC_MIGRATE', 'EXT4_IOC_MIGRATE', False),
        ('EXT4_IOC_MOVE_EXT', 'EXT4_IOC_MOVE_EXT', False),
        ('EXT4_IOC_SETFSUUID', 'EXT4_IOC_SETFSUUID', False),
        ('EXT4_IOC_CHECKPOINT', 'EXT4_IOC_CHECKPOINT', False),
        ('EXT4_IOC_SWAP_BOOT', 'EXT4_IOC_SWAP_BOOT', False),
        ('EXT4_IOC_GROUP_ADD', 'EXT4_IOC_GROUP_ADD', False),
        ('EXT4_IOC_GROUP_EXTEND', 'EXT4_IOC_GROUP_EXTEND', False),
        ('EXT4_IOC_RESIZE_FS', 'EXT4_IOC_RESIZE_FS', False),
        # one ioctl number, spelled EXT4_IOC_* until the fscrypt rename: the FS_IOC_ row follows the ioctl, the EXT4_IOC_ row the old spelling
        ('FS_IOC_SET_ENCRYPTION_POLICY', ['FS_IOC_SET_ENCRYPTION_POLICY', 'EXT4_IOC_SET_ENCRYPTION_POLICY'], False),
        ('EXT4_IOC_SET_ENCRYPTION_POLICY', 'EXT4_IOC_SET_ENCRYPTION_POLICY', False),
        ('FS_IOC_GET_ENCRYPTION_PWSALT', ['FS_IOC_GET_ENCRYPTION_PWSALT', 'EXT4_IOC_GET_ENCRYPTION_PWSALT'], False),
        ('FS_IOC_SETFSLABEL', 'FS_IOC_SETFSLABEL', False),
        ('FS_IOC_GETFSLABEL', 'FS_IOC_GETFSLABEL', False),
    ]
]


# ---- fix writers-table-4: e2image, e2fsdroid options, mklost+found, chattr and the other tokens found by script (tmp/find_misses4.py) ----
# Same method: the program's own getopt switch / literal / ioctl switch, evaluated on every release tag.
E2IMG, E2FSD = 'misc/e2image.c', 'contrib/android/e2fsdroid.c'


def mke2fs_o_value(tok):
    """mke2fs -o <tok>: case 'o' in PRS() AND set_os() (the parser of the value) accepts the literal "tok" (or, for tok 'number', isdigit)"""
    a = letter_opt('o', MK, 'PRS')
    if tok == 'number':
        rx = re.compile(r'\bisdigit\s*\(')
        b = lambda rd: bool(rx.search(_scan(rd, [MK], 'set_os', 'fn')))
        pk = [('isdigit', [MK])]
        d = "case 'o' in PRS() of %s and an isdigit() branch in set_os() (numeric creator OS)" % MK
    else:
        b = quoted_in_fn(tok, [MK], 'set_os')
        pk = [('"%s"' % tok, [MK])]
        d = "case 'o' in PRS() of %s and the \"%s\" literal in set_os() of %s" % (MK, tok, MK)
    return Pred(all_of(a.fn, b), [MK], d, [("case 'o'", [MK])] + pk)


SPECS += [
    # e2image: the program, then every letter of its getopt string (it writes an image or, with -I, installs one)
    ('e2image', E, A, [E2IMG]),
] + [('e2image -' + _l, E, P, letter_opt(_l, E2IMG, 'main')) for _l in 'rQsIanbBfoOpc'] + [
    # e2fsdroid: every letter of its getopt string not yet in the table (-f has a row; -s is dated by its commit)
    ('e2fsdroid -' + _l, E, P, letter_opt(_l, E2FSD, 'main')) for _l in 'TCSpaDdBeug'
] + [
    ('mklost+found', E, A, ['misc/mklost+found.c']),
    ('chattr', E, A, ['misc/chattr.c']),
    # mke2fs letters that a written_by / requires entry names and the table lacked
    ('mke2fs -E', E, P, letter_opt('E', MK, 'PRS')),
    ('mke2fs -T', E, P, letter_opt('T', MK, 'PRS')),
    # mke2fs -O fname_encoding: the old spelling of the casefold feature name (v1.45.0 only; the table names it)
    ('mke2fs -O fname_encoding', E, P, accepted('mke2fs', MK, MK_MASK, _CF, 'fname_encoding')),
    # mke2fs -o <creator os>: the values set_os() parses
    ('mke2fs -o hurd', E, P, mke2fs_o_value('hurd')),
    ('mke2fs -o freebsd', E, P, mke2fs_o_value('freebsd')),
    ('mke2fs -o lites', E, P, mke2fs_o_value('lites')),
    ('mke2fs -o 2', E, P, mke2fs_o_value('number')),
    # environment variable
    ('env E2FSCK_TIME', E, P, getenv_call('E2FSCK_TIME', ['e2fsck/e2fsck.c', E2F])),
    # kernel ioctl: fscrypt key ioctl served by ext4_ioctl (fs/ext4/ioctl.c)
    ('ext4 driver FS_IOC_ADD_ENCRYPTION_KEY', L, P, ioctl_case('FS_IOC_ADD_ENCRYPTION_KEY')),
]



WRITER_SPECS = SPECS

# ---- field rows: first release whose debugfs/set_fields.c table holds the field --------------------------------------------
# A field row 'debugfs <command> <field>' is usable only from the first release whose table has the field (exclude_bitmap
# reached the block-group table in v1.42 via 16c581d0e8d9).  Rows exist for every field of the tables, so a field the tables
# never had maps to no row (build-writers-table.py era reports it).  Dated by content of the release tag, then the introducing commit is found
# by pickaxe and checked with merge-base (first_release): a disagreement is written into how_found.
FIELDS_FILE = 'debugfs/set_fields.c'
TABLE_CMD = [(r'super\w*_fields', 'set_super_value'), (r'inode\w*_fields', 'set_inode_field'),
             (r'\w*(?:bg|gd)\w*_fields', 'set_block_group'), (r'mmp\w*_fields', 'set_mmp_value')]
_TBL = re.compile(r'struct\s+field_set_info\s+(\w+)\s*\[\s*\]\s*=\s*\{')
_ROW = re.compile(r'^\s*\{\s*"([^"]+)"')


def table_fields(text):
    """{command: {field}} for the tables of one set_fields.c"""
    out, cur = {}, None
    for ln in text.splitlines():
        m = _TBL.search(ln)
        if m:
            cur = next((c for rx, c in TABLE_CMD if re.fullmatch(rx, m.group(1))), None)
            continue
        if cur is None:
            continue
        if ln.startswith('};'):
            cur = None
            continue
        m = _ROW.match(ln)
        if m:
            out.setdefault(cur, set()).add(m.group(1))
    return out


def extra_rows(g):
    """Field rows 'debugfs <command> <field>': dated by the content of every release tag (set_fields.c through the cat-file batch),
    then the introducing commit is found by one batched pickaxe over set_fields.c (one `git log -p`) and checked against the release
    (first_releases). g is gitrel.Git. Returns rows (name, first_release, commit, how_found)."""
    tree = E
    tags = g.releases(tree)
    per = {t: table_fields(g.show(tree, t, FIELDS_FILE) or '') for t in tags}
    first = {}
    for t in tags:
        for cmd, fs in per[t].items():
            for f in fs:
                first.setdefault((cmd, f), t)
    cut = g.cutoff(tree)
    late = sorted({f for (cmd, f), t in first.items() if g.vkey(t) > g.vkey(cut)})
    hits = g.pickaxe(tree, ['"%s"' % f for f in late], [FIELDS_FILE], regex=False)
    shas = sorted({s for v in hits.values() for s in v})
    rels = g.first_releases(tree, shas)
    out = []
    pending = []
    for (cmd, f), t in sorted(first.items()):
        name = 'debugfs %s %s' % (cmd, f)
        if g.vkey(t) <= g.vkey(cut):
            out.append((name, g.fmt_release(tree, t), '', "set_fields.c table of %s holds the field (checked at every release tag from %s on)" % (cmd, t)))
            continue
        cands = hits.get('"%s"' % f, [])
        pick = next((s for s in cands if rels[s][0] == t), None)
        if pick is None:
            out.append((name, g.fmt_release(tree, t), '', 'earliest release tag whose set_fields.c table of %s has the field: %s; no pickaxe commit maps to it (%d candidates)' % (cmd, t, len(cands))))
            continue
        pending.append((name, t, pick, f, cmd))
    info = g.log_info(tree, [p[2] for p in pending])
    for name, t, pick, f, cmd in pending:
        out.append((name, g.fmt_release(tree, t), pick[:12],
                    "git log -S'\"%s\"' -- %s; earliest release tag whose table of %s has the field: %s; %s; merge-base --is-ancestor %s %s true"
                    % (f, FIELDS_FILE, cmd, t, info.get(pick, '')[:90], pick[:12], t)))
    order = {'debugfs %s %s' % k: i for i, k in enumerate(sorted(first))}
    return sorted(out, key=lambda r: order[r[0]])

