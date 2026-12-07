"""Shared git helpers for the date gates: release tag lists, first release containing a commit, cached.

Release = mainline tag v<major>.<minor>[.<patch>] for linux, v1.<minor>[.<patch>] for e2fsprogs.
-rc, WIP, debian and snapshot tags are not releases.
"""
import json, os, re, subprocess, threading, sys
from concurrent.futures import ThreadPoolExecutor

SRC = os.environ.get('CORPUS_SRC') or os.path.join(os.path.expanduser('~'), '.cache', 'corpus-src')
HERE = os.path.dirname(os.path.abspath(__file__))
CACHE_DIR = os.path.normpath(os.path.join(HERE, '..', 'review', 'gates', 'tmp'))
CACHE_FILE = os.path.join(CACHE_DIR, 'gitcache.json')

TREES = {
    'linux': {'re': r'^v\d+\.\d+(\.\d+)?$', 'cutoff': 'v2.6.28', 'prefix': ''},
    'e2fsprogs': {'re': r'^v1\.\d+(\.\d+)?$', 'cutoff': 'v1.41.0', 'prefix': 'e2fsprogs '},
}
_lock = threading.Lock()
_cache = {}
_dirty = False


def load_cache():
    global _cache
    if os.path.exists(CACHE_FILE):
        with open(CACHE_FILE, encoding='utf8') as f:
            _cache = json.load(f)


def save_cache():
    global _dirty
    if not _dirty:
        return
    os.makedirs(CACHE_DIR, exist_ok=True)
    with _lock:
        tmp = CACHE_FILE + '.new'
        with open(tmp, 'w', encoding='utf8') as f:
            json.dump(_cache, f, indent=0, sort_keys=True)
        os.replace(tmp, CACHE_FILE)
        _dirty = False


def _put(k, v):
    global _dirty
    with _lock:
        _cache[k] = v
        _dirty = True


def repo(tree):
    base = os.path.join(SRC, tree)
    for d in sorted(os.listdir(base), reverse=True):
        if os.path.exists(os.path.join(base, d, '.git')):
            return os.path.join(base, d)
    raise SystemExit('no git checkout under ' + base)


def git(tree, *args, check=False):
    p = subprocess.run(['git', '-C', repo(tree)] + list(args), capture_output=True, text=True,
                       encoding='utf8', errors='replace')
    if check and p.returncode:
        raise RuntimeError(p.stderr)
    return p.returncode, p.stdout


def vkey(tag):
    return tuple(int(x) for x in re.findall(r'\d+', tag))


def tag_info(tree):
    """{tag: commit date unix} for every tag, cached."""
    k = 'tags|' + tree
    if k not in _cache:
        rc, out = git(tree, 'for-each-ref', 'refs/tags',
                      '--format=%(refname:short)\t%(committerdate:unix)\t%(*committerdate:unix)', check=True)
        d = {}
        for line in out.splitlines():
            n, c, a = (line.split('\t') + ['', ''])[:3]
            d[n] = int(a or c or 0)
        _put(k, d)
    return _cache[k]


def releases(tree):
    """version-sorted release tags of the tree."""
    rx = re.compile(TREES[tree]['re'])
    return sorted((t for t in tag_info(tree) if rx.match(t)), key=vkey)


def cutoff_tag(tree):
    return TREES[tree]['cutoff']


def is_release(tree, tag):
    return bool(re.match(TREES[tree]['re'], tag)) and tag in tag_info(tree)


def resolve(tree, sha):
    """full sha of a commit, or None."""
    k = 'rev|%s|%s' % (tree, sha)
    if k not in _cache:
        rc, out = git(tree, 'rev-parse', '--verify', '--quiet', sha + '^{commit}')
        _put(k, out.strip() if rc == 0 else '')
    return _cache[k] or None


def is_ancestor(tree, sha, tag):
    k = 'anc|%s|%s|%s' % (tree, sha, tag)
    if k not in _cache:
        rc, _ = git(tree, 'merge-base', '--is-ancestor', sha, tag + '^{commit}')
        _put(k, rc == 0)
    return _cache[k]


def containing_releases(tree, sha):
    k = 'cont|%s|%s' % (tree, sha)
    if k not in _cache:
        rc, out = git(tree, 'tag', '--contains', sha)
        rel = set(releases(tree))
        _put(k, sorted((t for t in out.split() if t in rel), key=vkey))
    return _cache[k]


def first_release(tree, sha):
    """(tag or None, previous release tag or None) for the commit; verified with merge-base --is-ancestor.
    tag None means in no release."""
    k = 'first|%s|%s' % (tree, sha)
    if k not in _cache:
        full = resolve(tree, sha)
        res = [None, None]
        if full:
            c = containing_releases(tree, full)
            if c:
                t = c[0]
                assert is_ancestor(tree, full, t)
                rel = releases(tree)
                i = rel.index(t)
                prev = rel[i - 1] if i else None
                if prev:
                    assert not is_ancestor(tree, full, prev), (sha, prev)
                res = [t, prev]
        _put(k, res)
    return tuple(_cache[k])


def fmt_release(tree, tag):
    """catalog string for a release tag; pre-cut-off tags collapse to '<= cut-off'."""
    if tag is None:
        return None
    if vkey(tag) <= vkey(cutoff_tag(tree)):
        return '<= ' + TREES[tree]['prefix'] + cutoff_tag(tree)
    return TREES[tree]['prefix'] + tag


def parallel(fn, items, workers=8):
    with ThreadPoolExecutor(workers) as ex:
        return list(ex.map(fn, items))


load_cache()
