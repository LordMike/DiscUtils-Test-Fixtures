"""Date gate for case records (read only).  Usage: check_dates.py <cases.jsonl> [--summary] [--map] [--requires-map] [--cutoff-search] [--catalog <cases.jsonl>] [--extra <records.jsonl>]...

Output lines:  ID field kind: detail        Exit 1 if any line.
Kinds
  from-before-writer   written_by[i].from earlier than the first release of the writer tool (writers-first-release.tsv)
  from-tree            written_by[i].from is in the other tree from every tool the writer names
  writer-unmapped      writer/option text maps to no table row (not guessed; reported)
  bad-release          a release string is not a real mainline release tag of its tree (-rc, WIP, unknown, bad form)
  precutoff-form       a release before the cut-off written as a tag instead of '<= cut-off'
  to-before-from       written_by[i].to earlier than from
  since-mismatch       since is not the earliest from over written_by
  since-no-writers     record other than reader-only with empty written_by
  commit-not-found     sha cited in source resolves in neither tree
  commit-tree          sha found in the other tree from the one `at` names
  commit-not-in-at     commit is not an ancestor of the `at` release
  commit-not-first     `at` is not the first release containing the commit (claim: first release)
  commit-unreleased    commit is in no release tag
  no-cutoff-search     (--cutoff-search) since after the cut-off with no searched entry at the cut-off tag
  since-before-requires  since is earlier than the first release that can meet a `requires` option or feature (rows 'mke2fs -O <f>',
                       'tune2fs -O <f>', 'mke2fs -E <o>' ... of writers-first-release.tsv; debugfs `feature` counts for flag-only features)
  from-before-requires   a written_by entry of the tree that sets the prerequisite starts before it (same rule, per entry)
  requires-unmapped    a `requires` option entry that maps to no table row (not guessed; reported)
  from-too-late        WARNING (exit 0 when it is the only kind): a writer entry that names only generic tools (no option row, no
                       `requires` floor) starts later than a release whose code already holds a cited quote of its tree: the cited
                       path at the release before `from` contains the quote, or a source is cited at a release earlier than `from`
  writer-unmapped also covers a raw-edit field (debugfs set_super_value / set_inode_field / set_block_group (set_bg) /
                       set_mmp_value <field>) that has no row 'debugfs <command> <field>' in the table: a field row dates the field
                       (first release whose debugfs/set_fields.c table has it); a field never in a table is reported, not defaulted
Extra:  --requires-map prints how every distinct `requires` entry maps.
Case entries: a `requires` entry {"case": "<ID>"} is dated by that case's `since` (prerequisite form: a writer entry starts no earlier
        than the first release where the prerequisite exists, so it is a floor for every written_by entry; kinds since-before-requires,
        from-before-requires, since-mismatch apply).  The case is looked up in --catalog (default catalog/ext4/cases.jsonl under the
        current directory, when it exists), then in every --extra file, then in the input file itself (a later source wins).  A case
        found nowhere is reported as requires-unmapped.
"""
import json, os, re, sys, time
HERE = os.path.dirname(os.path.abspath(__file__))
# this copy may sit outside the tools folder: gitrel.py and the table are taken from here, else from the live tools folder
if not os.path.exists(os.path.join(HERE, 'gitrel.py')):
    HERE = os.path.normpath(os.path.join(HERE, '..', '..', 'tools'))
sys.path.insert(0, HERE)
import gitrel as G

CASE_SINCE = {}     # case ID -> `since` string, filled from --catalog, --extra and the input file
TABLE = os.path.join(HERE, 'writers-first-release.tsv')

# ---- mapping from writer/option text to table rows -------------------------------------------------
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


def load_table():
    rows = {}
    with open(TABLE, encoding='utf8') as f:
        next(f)
        for line in f:
            p = line.rstrip('\n').split('\t')
            rows[p[0]] = p[1]
    return rows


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


# ---- `requires` entries -> table rows -------------------------------------------------------------------------
# The first release that can meet an entry is its earliest route; a route is the latest of its rows.
# Feature routes: mke2fs -O, tune2fs -O, debugfs `feature` (a named-field edit, user decision) only for a feature whose bare flag
# gives a volume the driver reads as normal (FLAG_ONLY; a feature that needs a layout, an inode, a block or checksums does not
# qualify: setting 64bit on a 32-bit layout is not a 64bit volume), and a driver that sets the flag itself (KERNEL_ROUTE).
# Option routes: the option's own row, or a debugfs named-field edit where the option only stores a field (NAMED_FIELD).
FLAG_ONLY = {'dir_index', 'ext_attr', 'filetype', 'large_file', 'huge_file', 'dir_nlink', 'extra_isize', 'extent',
             'inline_data', 'ea_inode', 'encrypt', 'project', 'large_dir', 'stable_inodes', 'verity', 'flex_bg'}
FEATURE_ALIAS = {'extents': 'extent', 'fname_encoding': 'casefold', 'gdt_csum': 'uninit_bg'}
FEATURE_ROW_SUFFIX = {'casefold': ' (feature bit)'}      # the feature was named fname_encoding in v1.45.0
FEATURE_TOKENS = {'casefold': ['casefold', 'fname_encoding'], 'uninit_bg': ['uninit_bg', 'gdt_csum']}
KERNEL_ROUTE = {'encrypt': 'ext4 driver test_dummy_encryption sets encrypt'}
NAMED_FIELD = {'mke2fs -e': 'debugfs set_super_value', 'mke2fs -U': 'debugfs set_super_value',
               'tune2fs -E hash_alg': 'debugfs set_super_value', 'mke2fs.conf enable_periodic_fsck': 'debugfs set_super_value',
               'mke2fs -E root_owner': 'debugfs set_inode_field', 'mke2fs -E root_perms': 'debugfs set_inode_field'}
TOOL_OF = {'mkfs.ext4': 'mke2fs', 'mke2fs': 'mke2fs', 'tune2fs': 'tune2fs', 'e2fsck': 'e2fsck', 'resize2fs': 'resize2fs',
           'e2undo': 'e2undo', 'fuse2fs': 'fuse2fs', 'e2fsdroid': 'e2fsdroid', 'e2image': 'e2image'}
E_ALIAS = {'encoding': 'encoding_flags', 'desc-size': 'desc_size', 'stripe-width': 'stripe_width',
           'nodiscard': 'discard'}
WRITER_TOOLS = ['mke2fs', 'tune2fs', 'e2fsck', 'resize2fs', 'debugfs', 'fuse2fs', 'e2fsdroid', 'e2undo', 'e4defrag', 'e2image']


def _live(table, row):
    return row in table and table[row] != 'NOT FOUND'


def _route_release(table, rows):
    """(Rel, row) of the latest row of one route, or None when a row is missing"""
    if not all(_live(table, r) for r in rows):
        return None
    return max(((Rel(table[r]), r) for r in rows), key=lambda x: x[0].key())


def _best(table, routes):
    got = [x for x in (_route_release(table, rt) for rt in routes) if x]
    return min(got, key=lambda x: x[0].key()) if got else None


def feature_routes(table, f):
    f = FEATURE_ALIAS.get(f, f)
    sfx = FEATURE_ROW_SUFFIX.get(f, '')
    routes = [[r] for r in ('mke2fs -O %s%s' % (f, sfx), 'tune2fs -O %s%s' % (f, sfx)) if _live(table, r)]
    if f in FLAG_ONLY:
        routes.append(['debugfs feature', 'e2p feature ' + f])
    if f in KERNEL_ROUTE:
        routes.append([KERNEL_ROUTE[f]])
    return routes


def req_rows(entry, table):
    """-> list of sub-entries {label, routes, feature, tool, tokens}; routes None = unmapped.
    None for kinds that are not date-checked (mount, case) and for an all-negated feature list."""
    if 'option' not in entry:
        return None
    key, val = entry['option'], str(entry.get('value', ''))
    if ':' not in key:
        return [dict(label=key, routes=None, feature=False, tool=None, tokens=[re.escape(key)])]

    def sub(label, routes, feature, tool, tokens):
        row_named = label in NAMED_FIELD and _live(table, NAMED_FIELD[label])
        if row_named and routes:
            routes = routes + [[NAMED_FIELD[label]]]
        return dict(label=label, routes=routes, feature=feature, tool=tool, tokens=tokens)

    tool, opt = key.split(':', 1)
    if tool == 'env':
        r = 'env ' + opt
        tl = 'resize2fs' if opt.startswith('RESIZE2FS') else 'mke2fs' if opt.startswith('MKE2FS') else 'e2fsck' if opt.startswith('E2FSCK') else None
        return [sub(r, [[r]] if _live(table, r) else None, False, tl, [re.escape(opt)])]
    if tool == 'mke2fs.conf':
        name = opt.split('/')[-1]
        r = 'mke2fs.conf ' + name
        return [sub(r, [[r]] if _live(table, r) else None, False, 'mke2fs', [re.escape(name)])]
    t = TOOL_OF.get(tool)
    if not t:
        return [dict(label=key, routes=None, feature=False, tool=None, tokens=[re.escape(key)])]
    if opt == '-O':
        out = []
        for f in [x.strip() for x in val.split(',') if x.strip()]:
            if f.startswith('^'):
                continue   # clearing a feature is not limited by the feature's own first release
            f = FEATURE_ALIAS.get(f, f)
            toks = [re.escape(x) for x in FEATURE_TOKENS.get(f, [f])]
            out.append(sub('%s -O %s' % (t, f), feature_routes(table, f) or None, True, t, toks))
        return out or None
    if opt in ('-E', '-J') and t != 'e2fsck':
        out = []
        for part in [x.strip() for x in val.split(',') if x.strip()]:
            raw = part.split('=')[0].strip()
            name = E_ALIAS.get(raw, raw)
            row = '%s %s %s' % (t, opt, name)
            toks = sorted({re.escape(raw), re.escape(name), re.escape(name.replace('_', '-'))})
            if name == 'encoding_flags':
                toks += ['encoding', 'fname_encoding', 'fname_encoding_flags']
            routes = [[row]] if _live(table, row) else None
            if name == 'encoding_flags' and routes and _live(table, t + ' -E fname_encoding_flags'):
                routes = routes + [[t + ' -E fname_encoding_flags']]   # v1.45.0 spelling
            out.append(sub(row, routes, False, t, toks))
            if name == 'mount_opts':
                break   # the value of mount_opts is a comma list of mount options, not further -E options
        return out or None
    if t == 'e2fsck' and opt == '-E':
        row = 'e2fsck -E ' + val
        return [sub(row, [[row]] if _live(table, row) else None, False, t, [re.escape(val)])]
    if t == 'tune2fs' and opt == '-o':
        rows = ['tune2fs -o'] + (['tune2fs -o ' + val] if _live(table, 'tune2fs -o ' + val) else [])
        return [sub('tune2fs -o ' + val, [rows], False, t, [r'(?<![\w-])-o(?![\w-])', re.escape(val)])]
    row = 'fuse2fs' if t == 'fuse2fs' else '%s %s' % (t, opt)
    tok = re.escape(opt) if len(opt) > 2 else r'(?<![\w-])%s(?![\w-])' % re.escape(opt)
    return [sub(row, [[row]] if _live(table, row) else None, False, t, [tok])]


def requires_floor(rec, table):
    """-> (top, hits, unmapped) over every entry; hits are (Rel, 'label via row', sub); top is the latest or None."""
    hits, unmapped = [], []
    for q in rec.get('requires') or []:
        subs = req_rows(q, table)
        if not subs:
            continue
        for s in subs:
            got = _best(table, s['routes']) if s['routes'] else None
            if got is None:
                unmapped.append('%s=%s (%s)' % (q.get('option'), q.get('value'), s['label']))
            else:
                hits.append((got[0], '%s via %s' % (s['label'], got[1]), s))
    top = max(hits, key=lambda x: x[0].key()) if hits else None
    return top, hits, unmapped


def writer_tools(w):
    text = (w.get('writer') or '').split('(')[0].lower()
    ts = {t for t in WRITER_TOOLS if re.search(r'\b%s\b' % t, text)}
    if re.search(r'\bdriver\b|\bkernel\b|\bjbd2\b|\bext[34]\b', text):
        ts.add('kernel')
    return ts


def applies(sub, w):
    """does the requires sub-entry bind writer entry w?  A feature binds a writer that names it, and a writer of another tool
    that gives no route of its own (empty option); any other option binds only a writer of its tool that names it."""
    text = '%s %s' % ((w.get('writer') or '').split('(')[0], w.get('option') or '')   # a parenthesis describes, it does not name an option
    named = any(re.search(r'(?<![A-Za-z0-9_])(?:%s)(?![A-Za-z0-9_])' % t, text, re.I) for t in sub['tokens'])
    tools = writer_tools(w)
    if sub['feature']:
        if named:
            return True
        return not (w.get('option') or '').strip() and sub['tool'] not in tools
    if sub['tool'] and tools and sub['tool'] not in tools:
        return False
    return named


def case_floors(rec):
    """-> (hits, unmapped) of the `requires` entries of kind case: a hit is (Rel of the case's since, 'case ID via since', None).
    A prerequisite form binds every writer entry.  A pre-cut-off since is no floor."""
    hits, unmapped = [], []
    for q in rec.get('requires') or []:
        if 'case' not in q:
            continue
        cid = q['case']
        s = CASE_SINCE.get(cid)
        rel = Rel(s) if s else None
        if rel is None or not rel.ok:
            unmapped.append('case=%s (%s)' % (cid, 'case not found in the catalog or extra files' if rel is None else rel.problem))
        elif not rel.is_pre():
            hits.append((rel, 'case %s via since' % cid, None))
    return hits, unmapped


def writer_floors(rec, table):
    """per written_by entry: (Rel or None, [labels]) the latest release its applicable requires entries need"""
    top_hits = requires_floor(rec, table)[1]
    chits = case_floors(rec)[0]
    out = []
    for w in rec.get('written_by') or []:
        mine = [h for h in top_hits if applies(h[2], w)] + chits
        if mine:
            top = max(mine, key=lambda h: h[0].key())
            out.append((top[0], top[1], mine))
        else:
            out.append((None, None, []))
    return out


# ---- release strings --------------------------------------------------------------------------------
class Rel:
    def __init__(self, s):
        self.raw = s
        self.pre = False
        self.tree = None
        self.tag = None
        self.problem = None
        self.parse()

    def parse(self):
        s = self.raw
        if not isinstance(s, str) or not s.strip():
            self.problem = 'empty release string'
            return
        m = re.match(r'^(<= )?(e2fsprogs )?(v\d+(?:\.\d+)*(?:-\S+)?)$', s)
        if not m:
            self.problem = 'not a release form (%r)' % s
            return
        self.pre = bool(m.group(1))
        self.tag = m.group(3)
        self.tree = 'e2fsprogs' if (m.group(2) or self.tag.startswith('v1.')) else 'linux'
        if bool(m.group(2)) != (self.tree == 'e2fsprogs') or (self.tree == 'e2fsprogs' and not m.group(2)):
            if self.tree == 'e2fsprogs' and not m.group(2):
                self.problem = "e2fsprogs release without the 'e2fsprogs ' prefix (%r)" % s
        if re.search(r'-rc|WIP', self.tag, re.I):
            self.problem = '%s is a pre-release tag, not a release' % self.tag
        elif not G.is_release(self.tree, self.tag):
            self.problem = '%s is not a release tag of %s' % (self.tag, self.tree)
        elif self.pre and self.tag != G.cutoff_tag(self.tree):
            self.problem = "'<=' form must name the cut-off %s (%r)" % (G.cutoff_tag(self.tree), s)
        elif not self.pre and G.vkey(self.tag) < G.vkey(G.cutoff_tag(self.tree)):
            self.problem = 'precutoff-form:%s is before the cut-off; write <= %s%s' % (
                self.tag, G.TREES[self.tree]['prefix'], G.cutoff_tag(self.tree))

    @property
    def ok(self):
        return self.problem is None

    def key(self):
        """total order across trees: pre-cut-off first, then tag date, then version."""
        if self.pre or (self.ok and G.vkey(self.tag) <= G.vkey(G.cutoff_tag(self.tree))):
            return (0, 0, ())
        return (1, G.tag_info(self.tree).get(self.tag, 0), G.vkey(self.tag))

    def is_pre(self):
        return self.key()[0] == 0


def prob(rid, field, kind, detail):
    return '%s %s %s: %s' % (rid, field, kind, detail)


def kind_of(p):
    return p.split(' ', 3)[2].rstrip(':')


def check_rel(rid, field, s, out, allow_none=False):
    if s is None and allow_none:
        return None
    r = Rel(s)
    if r.problem:
        if r.problem.startswith('precutoff-form:'):
            out.append(prob(rid, field, 'precutoff-form', r.problem.split(':', 1)[1]))
        else:
            out.append(prob(rid, field, 'bad-release', r.problem))
    return r


SHA = re.compile(r'^([0-9a-f]{7,40})\b')


def guess_tree(at):
    a = at or ''
    if a.startswith('e2fsprogs') or a.startswith('E2FSPROGS') or a.startswith('PQ_') or re.match(r'^v1\.\d', a):
        return 'e2fsprogs'
    return 'linux'


def other(t):
    return 'linux' if t == 'e2fsprogs' else 'e2fsprogs'


def at_tag(at):
    return re.sub(r'^e2fsprogs ', '', at or '')


WARN_KINDS = {'from-too-late'}
TOOL_DIRS = {'mke2fs': ('misc/', 'lib/'), 'tune2fs': ('misc/', 'lib/'), 'e2fsck': ('e2fsck/', 'lib/'), 'resize2fs': ('resize/', 'lib/'),
             'debugfs': ('debugfs/', 'lib/'), 'fuse2fs': ('misc/fuse2fs', 'lib/'), 'e2undo': ('misc/', 'lib/'),
             'e4defrag': ('misc/', 'lib/'), 'e2image': ('misc/', 'lib/'), 'e2fsdroid': ('contrib/', 'misc/', 'lib/')}
_SRC_CACHE = {}


def _path_text(tree, tag, path):
    k = (tree, tag, path)
    if k not in _SRC_CACHE:
        rc, txt = G.git(tree, 'show', '%s:%s' % (tag, path))
        _SRC_CACHE[k] = re.sub(r'\s+', ' ', txt) if rc == 0 else None
    return _SRC_CACHE[k]


def too_late(rec, w, fr, table, floor):
    """Warning text when writer entry w (from fr) names only generic tools and a cited quote of fr's tree is already in the
    code before fr: precision is limited, so it is a warning.  None when no such source."""
    if floor is not None:
        return None
    rowsm = map_writer(w.get('writer') or '', w.get('option') or '', table)
    if not rowsm or any(r not in GENERIC for r in rowsm):
        return None
    # a plain writer: no option and no qualifier in parentheses (an option or a qualifier is what fixes the real start)
    if (w.get('option') or '').strip() or '(' in (w.get('writer') or ''):
        return None
    if any(Rel(table[r]).tree == fr.tree and Rel(table[r]).key() >= fr.key() for r in rowsm):
        return None     # the tool itself starts at from (fuse2fs v1.43): nothing earlier exists
    if raw_fields('%s %s' % (w.get('writer') or '', w.get('option') or '')):
        return None
    tree = fr.tree
    rel = G.releases(tree)
    if fr.tag not in rel or rel.index(fr.tag) == 0:
        return None
    prev = rel[rel.index(fr.tag) - 1]
    for i, s in enumerate(rec.get('source') or []):
        m = re.match(r'^\s*([^\s:]+):(\d+)', s.get('ref', ''))
        at, quote = at_tag(s.get('at')), re.sub(r'\s+', ' ', s.get('quote') or '').strip()
        if not m or not quote or SHA.match(s.get('ref', '')) or guess_tree(s.get('at')) != tree or at not in G.tag_info(tree):
            continue
        path = m.group(1)
        if path.startswith('catalog/') or not re.match(r'^[\w./+-]+\.c$', path):
            continue     # a header holds declarations and #defines: it shows no behaviour
        if tree == 'e2fsprogs':     # the code of another tool says nothing about this writer's start
            tools = writer_tools(w) & set(TOOL_DIRS)
            if not tools or not any(path.startswith(d) for t in tools for d in TOOL_DIRS[t]):
                continue
        if G.vkey(at) < G.vkey(fr.tag):
            return 'source[%d] %s is cited at %s, before from %s: the quote %r is already in the code (set from to the first release whose code holds it)' % (
                i, path, s.get('at'), fr.raw, quote[:50])
        txt = _path_text(tree, prev, path)
        if txt and quote in txt:
            return 'source[%d] %s at %s (the release before from %s) already contains the quote %r' % (i, path, prev, fr.raw, quote[:50])
    return None


def main():
    argv, catalog, extras = [], None, []
    it = iter(sys.argv[1:])
    for a in it:
        if a == '--catalog':
            catalog = next(it, None)
        elif a == '--extra':
            extras.append(next(it, None))
        else:
            argv.append(a)
    args = [a for a in argv if not a.startswith('--')]
    flags = {a for a in argv if a.startswith('--')}
    if not args:
        print(__doc__)
        return 2
    t0 = time.time()
    table = load_table()
    rows = [json.loads(l) for l in open(args[0], encoding='utf8') if l.strip()]
    if catalog is None and os.path.exists('catalog/ext4/cases.jsonl'):
        catalog = 'catalog/ext4/cases.jsonl'
    for path in [catalog] + extras + [args[0]]:
        if not path:
            continue
        with open(path, encoding='utf8') as f:
            for l in f:
                if l.strip():
                    c = json.loads(l)
                    if c.get('id') and c.get('since'):
                        CASE_SINCE[c['id']] = c['since']

    if '--map' in flags:
        seen = {}
        for r in rows:
            for w in r.get('written_by') or []:
                t = '%s | %s' % (w.get('writer'), w.get('option'))
                seen[t] = map_writer(w.get('writer') or '', w.get('option') or '', table)
        for t, m in sorted(seen.items()):
            print('%-80.80s => %s' % (t, m))
        return 0

    if '--requires-map' in flags:
        seen = {}
        for r in rows:
            for q in r.get('requires') or []:
                subs = req_rows(q, table)
                if subs is None:
                    if 'case' in q:
                        seen.setdefault('case | %s' % q['case'], set()).add(CASE_SINCE.get(q['case']) or 'UNMAPPED')
                        continue
                    k = '%s (not date-checked)' % ('mount' if 'mount' in q else q.get('option'))
                    seen.setdefault(k, set()).add('-')
                    continue
                for s in subs:
                    got = _best(table, s['routes']) if s['routes'] else None
                    seen.setdefault('%s | %s' % (q.get('option'), q.get('value')), set()).add(
                        '%s via %s' % (got[0].raw, got[1]) if got else 'UNMAPPED')
        for k, v in sorted(seen.items()):
            print('%-70.70s => %s' % (k, '; '.join(sorted(v))))
        return 0

    # warm the commit cache in parallel
    todo = {}
    for r in rows:
        for s in r.get('source') or []:
            m = SHA.match(s.get('ref', ''))
            if m:
                todo[(guess_tree(s.get('at')), m.group(1))] = 1
                todo[(other(guess_tree(s.get('at'))), m.group(1))] = 1
    G.parallel(lambda ts: G.first_release(*ts), list(todo))
    G.save_cache()

    out = []
    for r in rows:
        rid = r['id']
        wb = r.get('written_by') or []
        status = r.get('status')
        # (b) release strings, (a) writer lower bound
        sincer = check_rel(rid, 'since', r.get('since'), out)
        froms = []
        for i, w in enumerate(wb):
            f = 'written_by[%d]' % i
            fr = check_rel(rid, f + '.from', w.get('from'), out)
            to = check_rel(rid, f + '.to', w.get('to'), out, allow_none=True)
            froms.append(fr)
            if fr and to and fr.ok and to.ok and fr.tree == to.tree and to.key() < fr.key():
                out.append(prob(rid, f + '.to', 'to-before-from', '%s is earlier than from %s' % (to.raw, fr.raw)))
            text = '%s %s' % (w.get('writer') or '', w.get('option') or '')
            rowsm = map_writer(w.get('writer') or '', w.get('option') or '', table)
            if not rowsm:
                out.append(prob(rid, f + '.writer', 'writer-unmapped', repr((w.get('writer') or '')[:90])))
                continue
            frows = []
            for cmd, fld in raw_fields(text):
                row = field_row(cmd, fld, table)
                if row is None:
                    out.append(prob(rid, f + '.writer', 'writer-unmapped', 'raw-edit field %r of %s has no row in the writers table '
                                    '(no debugfs set_fields.c table of any release has it)' % (fld, cmd)))
                else:
                    frows.append((row, Rel(table[row])))
            if not (fr and fr.ok):
                continue
            for row, rel in frows:     # every named field must exist: the entry starts no earlier than the latest field row
                if rel.tree == fr.tree and fr.key() < rel.key():
                    out.append(prob(rid, f + '.from', 'from-before-writer', '%s is before %s first release %s (field row)' % (
                        fr.raw, row, rel.raw)))
            firsts = [(row, Rel(table[row])) for row in rowsm]
            tools = [x for x in firsts if not x[0].startswith('libext2fs')] or firsts
            same = [x for x in tools if x[1].tree == fr.tree]
            if not same:
                out.append(prob(rid, f + '.from', 'from-tree', '%s but the writer maps to %s' % (
                    fr.raw, ', '.join('%s (%s)' % (n, t.raw) for n, t in tools))))
                continue
            low = min(same, key=lambda x: x[1].key())
            if fr.key() < low[1].key():
                out.append(prob(rid, f + '.from', 'from-before-writer', '%s is before %s first release %s (%s)' % (
                    fr.raw, low[0], low[1].raw, 'min over ' + ', '.join(n for n, _ in same) if len(same) > 1 else 'table')))
        # (c) since = earliest effective from: a writer entry starts no earlier than the first release that can meet the
        #     `requires` entries that bind it (since-before-requires, from-before-requires)
        goodfroms = [x for x in froms if x and x.ok]
        if status != 'retired':
            for u in sorted(set(requires_floor(r, table)[2] + case_floors(r)[1])):
                out.append(prob(rid, 'requires', 'requires-unmapped', u))
        if not wb:
            if status != 'reader-only':
                out.append(prob(rid, 'written_by', 'since-no-writers', 'status %s has no written_by' % status))
        elif status == 'retired':
            pass  # a retired record's since is not kept in step with its writers
        elif goodfroms and sincer and sincer.ok and len(goodfroms) == len(wb):
            effs = []
            for i, (fr, (rel, why, _m)) in enumerate(zip(goodfroms, writer_floors(r, table))):
                if rel and fr.key() < rel.key():
                    effs.append((rel.key(), rel.raw, rel, why))
                    if rel.tree == fr.tree:
                        out.append(prob(rid, 'written_by[%d].from' % i, 'from-before-requires', '%s is before %s = %s' % (
                            fr.raw, why, rel.raw)))
                else:
                    effs.append((fr.key(), fr.raw, None, None))
            mk = min(e[0] for e in effs)
            grp = [e for e in effs if e[0] == mk]
            okay = sincer.is_pre() if mk[0] == 0 else any(e[1] == sincer.raw for e in grp)
            if not okay:
                late = sorted({'%s = %s' % (e[3], e[2].raw) for e in grp if e[2]})
                if late and sincer.key() < mk:
                    out.append(prob(rid, 'since', 'since-before-requires', 'since %s is before %s' % (sincer.raw, '; '.join(late))))
                else:
                    out.append(prob(rid, 'since', 'since-mismatch', 'since %s, earliest written_by.from is %s' % (
                        sincer.raw, ' / '.join(sorted({e[1] for e in grp})))))
        # (d) commits in source
        for i, s in enumerate(r.get('source') or []):
            m = SHA.match(s.get('ref', ''))
            if not m:
                continue
            f = 'source[%d]' % i
            sha, at = m.group(1), s.get('at')
            gt = guess_tree(at)
            tree = gt
            full = G.resolve(gt, sha)
            if not full:
                full = G.resolve(other(gt), sha)
                if full:
                    out.append(prob(rid, f, 'commit-tree', '%s is in %s but at %r names %s' % (sha, other(gt), at, gt)))
                    tree = other(gt)
                else:
                    out.append(prob(rid, f, 'commit-not-found', '%s in neither tree' % sha))
                    continue
            first, prev = G.first_release(tree, full)
            tag = at_tag(at)
            if tag not in G.tag_info(tree):
                out.append(prob(rid, f + '.at', 'bad-release', '%r is not a tag of %s' % (at, tree)))
                continue
            if first is None:
                out.append(prob(rid, f, 'commit-unreleased', '%s is in no release tag; at says %s' % (sha, at)))
                continue
            if not G.is_ancestor(tree, full, tag):
                out.append(prob(rid, f, 'commit-not-in-at', '%s is not in %s; first release %s' % (
                    sha, at, G.fmt_release(tree, first))))
                continue
            pre_first = G.vkey(first) <= G.vkey(G.cutoff_tag(tree))
            if pre_first:
                # before the cut-off the first release is not tracked: at is any tag at or before the cut-off
                tv = G.vkey(tag) if re.match(r'^v\d', tag) else ()
                if tv and tv > G.vkey(G.cutoff_tag(tree)):
                    out.append(prob(rid, f, 'commit-not-first', '%s predates the cut-off (release %s) but at is %s' % (
                        sha, first, at)))
            elif tag != first:
                out.append(prob(rid, f, 'commit-not-first', '%s first appears in %s, at says %s' % (sha, first, at)))
        # (c2) from-too-late (warning): the cited code of the writer's tree already holds the form before `from`
        # Off by default: all 15 catalog warnings traced on 2026-12-06 were false (review/cases-gates-v2). Use --too-late to see them.
        if status != 'retired' and '--too-late' in flags:
            for i, w in enumerate(wb):
                fr = froms[i] if i < len(froms) else None
                if fr and fr.ok and not fr.is_pre():
                    msg = too_late(r, w, fr, table, (writer_floors(r, table)[i][0] if wb else None))
                    if msg:
                        out.append(prob(rid, 'written_by[%d].from' % i, 'from-too-late', msg))
        # (e) optional: cut-off search
        if '--cutoff-search' in flags and sincer and sincer.ok and not sincer.is_pre():
            ct = G.cutoff_tag(sincer.tree)
            if not any(x.get('tree') == sincer.tree and x.get('at') == ct for x in r.get('searched') or []):
                out.append(prob(rid, 'searched', 'no-cutoff-search', 'since %s, no searched entry at %s' % (sincer.raw, ct)))
    G.save_cache()
    for line in out:
        print(line)
    if '--summary' in flags:
        from collections import Counter
        c = Counter(kind_of(l) for l in out)
        print('# %d lines, %.1fs: %s' % (len(out), time.time() - t0, dict(c)), file=sys.stderr)
    return 1 if [l for l in out if kind_of(l) not in WARN_KINDS] else 0


if __name__ == '__main__':
    sys.exit(main())
