"""C-source predicates for the writers table (Python 3.9+, stdlib only). Imported by the per-format plug-ins that build their
writers-table rows (tools/corpus/<fs>/plugin.py, WRITER_SPECS) and by build-writers-table.py: `quoted_in_fn`, `case_in_fn`, `in_mask`,
`literal`, `profile_key`, `getenv_call`, `all_of`, `Pred`, `func_body`, `nocomment`, `wordpat`.
A predicate is a function pred(rd) -> bool, where rd(path) returns the source text of that path at the revision being asked, or None.
"""
import re

def wordpat(tok):
    """git ERE matching tok as a whole token: \\b added at an end that is a word character, metacharacters escaped"""
    body = re.sub(r'([.\[\](){}*+?|^$\\])', r'\\\1', tok)
    return ('\\b' if re.match(r'\w', tok[0]) else '') + body + ('\\b' if re.match(r'\w', tok[-1]) else '')



_CMT = re.compile(r'/\*.*?\*/|//[^\n]*', re.S)


def nocomment(t):
    return _CMT.sub(' ', t)


def func_body(text, name):
    """text of the definition(s) of C function `name` (column-0 definition, up to the closing brace at column 0); '' if none"""
    lines, out, i = text.splitlines(), [], 0
    head = re.compile(r'^[A-Za-z_][^;]*\b%s\s*\(' % re.escape(name))
    while i < len(lines):
        if not head.match(lines[i]) or lines[i].rstrip().endswith(';'):
            i += 1
            continue
        j = i
        while j < len(lines) and not (lines[j].startswith('{') or lines[j].rstrip().endswith('{')):
            if lines[j].rstrip().endswith(';'):      # prototype
                j = None
                break
            j += 1
        if j is None or j >= len(lines):
            i += 1
            continue
        k = j + 1
        while k < len(lines) and not lines[k].startswith('}'):
            k += 1
        out.append('\n'.join(lines[i:k + 1]))
        i = k + 1
    return '\n'.join(out)


def array_body(text, name):
    return '\n'.join(m.group(1) for m in re.finditer(r'\b%s\s*\[[^\]]*\]\s*=\s*\{(.*?)\}\s*;' % re.escape(name), text, re.S))


def _scan(rd, files, fn_or_arr, what):
    """concatenated code (comments removed) of the function / array in the files, or of the whole files when fn is None"""
    out = []
    for f in files:
        t = rd(f)
        if t is None:
            continue
        t = nocomment(t)
        if fn_or_arr is None:
            out.append(t)
        elif what == 'fn':
            out.append(func_body(t, fn_or_arr))
        else:
            out.append(array_body(t, fn_or_arr))
    return '\n'.join(out)


def quoted_in_fn(names, files, fn):
    """the C string literal "name" (whole literal, so mount_opts never matches default_mount_opts) inside function fn"""
    names = [names] if isinstance(names, str) else names
    rx = re.compile('|'.join('"%s"' % re.escape(n) for n in names))
    return lambda rd: bool(rx.search(_scan(rd, files, fn, 'fn')))


def case_in_fn(letter, files, fn):
    rx = re.compile(r"\bcase\s+'%s'\s*:" % re.escape(letter))
    return lambda rd: bool(rx.search(_scan(rd, files, fn, 'fn')))


def in_mask(macros, file, arrays):
    macros = [macros] if isinstance(macros, str) else macros
    rx = re.compile(r'\b(?:%s)\b' % '|'.join(re.escape(m) for m in macros))
    return lambda rd: any(rx.search(_scan(rd, [file], a, 'arr')) for a in arrays)


def all_of(*ps):
    return lambda rd: all(p(rd) for p in ps)


class Pred:
    """a predicate plus what is needed to cite it: files it reads, a description, whole-word pickaxe patterns for >cutoff-free commit lookup"""
    def __init__(self, fn, files, desc, pick):
        self.fn, self.files, self.desc, self.pick = fn, files, desc, pick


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
