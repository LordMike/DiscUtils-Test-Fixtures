"""Shared helpers for the corpus tools: plug-in loading, source trees, release tags, first release of a commit, batched pickaxe.

Imported by build-writers-table.py, coverage.py, triage-uncovered.py and follow-includes.py (all in this folder). Python 3.9 or later
and git. Not run on its own.

Batching (SI-057): git is never started once per record. Per checkout there is one long-running `git cat-file --batch` (file text,
sha resolution), one `git name-rev` per group of commits (first-release candidates), one `git rev-list <release> ^<previous release>`
per release a candidate names (to verify it: a commit in that range is in the release and not in the previous one, which is what
`git merge-base --is-ancestor` against both would say), and one `git log -p` per pickaxe question set: the history of the union of
the paths is read once and each needle is counted in the added and removed lines, which is what `git log -S<needle> --pickaxe-regex`
decides for needles that do not span lines.

Trees and release-tag patterns come from the per-format plug-in tools/corpus/<fs>/plugin.py (`TREES`, see load_plugin); the cut-off
of each tree comes from catalog/<fs>/checkpoints.json (`cutoff.<tree>`) when present, else from the plug-in.
"""
import importlib.util
import json
import os
import re
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
COMMIT = re.compile(r"^(?:commit\s+)?([0-9a-f]{7,40})(?:\s|$)")


class Fail(Exception):
    pass


def load_plugin(fs):
    """tools/corpus/<fs>/plugin.py. Required: TREES = {tree: {"re": release-tag regex, "prefix": text written before a tag of the
    tree in a release string ("" for exactly one tree, the primary one), "cutoff": default cut-off tag}}. Optional per tree:
    "name_rev_refs" / "name_rev_exclude" (globs for `git name-rev`), "cache" (source-cache folder when it differs from the tree name).
    Every other name is optional; each tool's header lists the hooks it uses and their defaults."""
    path = HERE.parent / fs / "plugin.py"
    if not path.is_file():
        raise Fail(f"{path}: no plug-in for format {fs!r}")
    if str(HERE) not in sys.path:
        sys.path.insert(0, str(HERE))
    spec = importlib.util.spec_from_file_location(f"corpus_plugin_{fs}", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    trees = getattr(mod, "TREES", None)
    if not isinstance(trees, dict) or not trees:
        raise Fail(f"{path}: TREES missing")
    if sum(1 for c in trees.values() if c.get("prefix", "") == "") != 1:
        raise Fail(f"{path}: exactly one tree must have the empty prefix (the primary tree)")
    return mod


def corpus_root():
    return Path(os.environ.get("CORPUS_SRC") or Path.home() / ".cache" / "corpus-src")


def cache_name(source):
    if source.get("repo"):
        return source["repo"].rstrip("/").rsplit("/", 1)[-1].removesuffix(".git")
    return source["name"].lower()


def read_sources(catalog):
    data = json.loads((Path(catalog) / "sources.json").read_text(encoding="utf-8"))
    return data.get("sources", data) if isinstance(data, dict) else data


def run(repo, *args, data=None):
    return subprocess.run(["git", "-C", str(repo), *args], capture_output=True, input=data)


def vkey(tag):
    return tuple(int(x) for x in re.findall(r"\d+", tag or ""))


class Batch:
    """One `git cat-file --batch` process per checkout."""

    def __init__(self, repo):
        self.repo = repo
        self.proc = subprocess.Popen(["git", "-C", str(repo), "cat-file", "--batch"], stdin=subprocess.PIPE,
                                     stdout=subprocess.PIPE)

    def get(self, spec):
        """(bytes, type, oid) or None."""
        if any(c.isspace() for c in spec):
            p = run(self.repo, "rev-parse", "-q", "--verify", spec)
            if p.returncode:
                return None
            spec = p.stdout.decode().strip()
        self.proc.stdin.write(spec.encode("utf-8") + b"\n")
        self.proc.stdin.flush()
        header = self.proc.stdout.readline()
        if not header:
            raise Fail(f"git cat-file --batch stopped in {self.repo}")
        parts = header.split()
        if len(parts) != 3 or parts[1] in (b"missing", b"ambiguous"):
            return None
        data = self.proc.stdout.read(int(parts[2]))
        self.proc.stdout.read(1)
        return data, parts[1].decode(), parts[0].decode()

    def close(self):
        try:
            self.proc.stdin.close()
            self.proc.wait(timeout=10)
        except Exception:
            self.proc.kill()


class Git:
    """Release questions for the trees of one format."""
    vkey = staticmethod(vkey)

    def __init__(self, plugin, catalog=None, src_root=None):
        self.plugin = plugin
        self.root = Path(src_root) if src_root else corpus_root()
        self.trees = {t: dict(c) for t, c in plugin.TREES.items()}
        if catalog and (Path(catalog) / "checkpoints.json").is_file():
            cps = json.loads((Path(catalog) / "checkpoints.json").read_text(encoding="utf-8"))
            for t, c in (cps.get("cutoff") or {}).items():
                if t in self.trees and isinstance(c, str):
                    self.trees[t]["cutoff"] = c
        self._repo, self._batch, self._tags, self._ranges, self._first, self._text = {}, {}, {}, {}, {}, {}

    def repo(self, tree):
        if tree not in self._repo:
            base = self.root / self.trees[tree].get("cache", tree)
            dirs = sorted((d for d in base.iterdir() if (d / ".git").exists()), key=lambda d: d.name, reverse=True) \
                if base.is_dir() else []
            if not dirs:
                raise Fail(f"no git checkout under {base}")
            self._repo[tree] = dirs[0]
        return self._repo[tree]

    def batch(self, tree):
        if tree not in self._batch:
            self._batch[tree] = Batch(self.repo(tree))
        return self._batch[tree]

    def close(self):
        for b in self._batch.values():
            b.close()

    def git(self, tree, *args):
        p = run(self.repo(tree), *args)
        return p.returncode, p.stdout.decode("utf-8", "replace")

    def show(self, tree, rev, path):
        """text of rev:path, or None (cached)"""
        k = (tree, rev, path)
        if k not in self._text:
            got = self.batch(tree).get(f"{rev}:{path}")
            self._text[k] = got[0].decode("utf-8", "replace") if got and got[1] == "blob" else None
        return self._text[k]

    def resolve(self, tree, sha):
        got = self.batch(tree).get(f"{sha}^{{commit}}")
        return got[2] if got else None

    def tag_info(self, tree):
        """{tag: commit date unix}"""
        if tree not in self._tags:
            rc, out = self.git(tree, "for-each-ref", "refs/tags",
                               "--format=%(refname:short)\t%(committerdate:unix)\t%(*committerdate:unix)")
            if rc:
                raise Fail(f"git for-each-ref failed in {self.repo(tree)}")
            d = {}
            for line in out.splitlines():
                n, c, a = (line.split("\t") + ["", ""])[:3]
                d[n] = int(a or c or 0)
            self._tags[tree] = d
        return self._tags[tree]

    def releases(self, tree):
        rx = re.compile(self.trees[tree]["re"])
        return sorted((t for t in self.tag_info(tree) if rx.match(t)), key=vkey)

    def cutoff(self, tree):
        return self.trees[tree]["cutoff"]

    def fmt_release(self, tree, tag):
        """catalog string for a release tag; pre-cut-off tags collapse to '<= <prefix><cut-off>'"""
        if tag is None:
            return None
        p = self.trees[tree].get("prefix", "")
        if vkey(tag) <= vkey(self.cutoff(tree)):
            return "<= " + p + self.cutoff(tree)
        return p + tag

    def prev_release(self, tree, tag):
        rel = self.releases(tree)
        i = rel.index(tag)
        return rel[i - 1] if i else None

    def _range(self, tree, tag):
        """set of full shas in <tag> ^<previous release> (one rev-list per release)"""
        if (tree, tag) not in self._ranges:
            prev = self.prev_release(tree, tag)
            rc, out = self.git(tree, "rev-list", tag + "^{commit}", *(["^" + prev + "^{commit}"] if prev else []))
            if rc:
                raise Fail(f"git rev-list {tag} failed in {self.repo(tree)}")
            self._ranges[(tree, tag)] = set(out.split())
        return self._ranges[(tree, tag)]

    def first_releases(self, tree, shas):
        """{sha: (first release tag or None, previous release or None)}. Candidates from one `git name-rev` over the release tags;
        each is verified against `rev-list <release> ^<previous release>` and walked back while the commit is already in the
        previous release. A pre-cut-off release is kept as named (it collapses to '<= cut-off')."""
        want = [s for s in dict.fromkeys(shas) if s and (tree, s) not in self._first]
        full = {s: self.resolve(tree, s) for s in want}
        for s in want:
            if not full[s]:
                self._first[(tree, s)] = (None, None)
        todo = sorted({f for f in full.values() if f})
        ordered = self.releases(tree)
        rel = set(ordered)
        refs = [f"--refs={g}" for g in self.trees[tree].get("name_rev_refs", ["refs/tags/*"])]
        excl = [f"--exclude={g}" for g in self.trees[tree].get("name_rev_exclude", [])]
        named = {}
        for i in range(0, len(todo), 400):
            chunk = todo[i:i + 400]
            p = run(self.repo(tree), "name-rev", "--name-only", *refs, *excl, *chunk)
            lines = p.stdout.decode("utf-8", "replace").splitlines()
            if p.returncode or len(lines) != len(chunk):
                raise Fail(f"git name-rev failed in {self.repo(tree)}: {p.stderr.decode('utf-8', 'replace')[:200]}")
            for sha, name in zip(chunk, lines):
                name = re.sub(r"^tags/", "", re.sub(r"[~^].*$", "", name.strip()))
                named[sha] = None if name in ("", "undefined") else name
        cut = vkey(self.cutoff(tree))
        release_of = getattr(self.plugin, "release_of_tag", default_release_of_tag)
        for s in want:
            f = full[s]
            if not f:
                continue
            cand = named.get(f)
            if cand is not None and cand not in rel:
                cand = release_of(tree, cand, ordered)
            if cand is None:
                self._first[(tree, s)] = (None, None)
                continue
            if vkey(cand) > cut:
                i = ordered.index(cand)
                while i > 0 and vkey(ordered[i]) > cut and f not in self._range(tree, ordered[i]):
                    i -= 1
                cand = ordered[i]
            self._first[(tree, s)] = (cand, self.prev_release(tree, cand))
        return {s: self._first.get((tree, s), (None, None)) for s in shas}

    def log_info(self, tree, shas, fmt="%h %cs %s"):
        """{sha: formatted line} from one `git log --no-walk` process"""
        shas = [s for s in dict.fromkeys(shas) if s]
        if not shas:
            return {}
        rc, out = self.git(tree, "log", "--no-walk=unsorted", "--format=%H\t" + fmt, *shas)
        res = {}
        for line in out.splitlines():
            h, _, rest = line.partition("\t")
            res[h] = rest
        return {s: next((v for h, v in res.items() if h.startswith(s)), "") for s in shas}

    def pickaxe(self, tree, needles, paths, rng=None, regex=True, paths_of=None):
        """{needle: [full sha, ...] oldest first}: commits that change the number of matches of the needle in a file under paths.
        One `git log -p -U0` over the union of paths. needles is a list, or a dict {key: pattern}. A needle is a Python regex (regex=True) or a literal. paths_of (optional)
        limits a needle to its own paths ({needle: [path or directory/]}), so questions about different files share one process."""
        pats = needles if isinstance(needles, dict) else {n: n for n in needles}
        comp = {n: re.compile(p if regex else re.escape(p)) for n, p in pats.items()}
        paths_of = paths_of or {}

        def under(n, f):
            ps = paths_of.get(n)
            return ps is None or any(f == p or (p.endswith("/") and f.startswith(p)) or f.startswith(p.rstrip("/") + "/")
                                     for p in ps)
        out = {n: [] for n in needles}
        if not comp:
            return out
        anyrx = re.compile("|".join(f"(?:{c.pattern})" for c in comp.values()))
        args = ["log", "--reverse", "--no-renames", "--no-color", "-p", "-U0", "--format=%x01%H"] + ([rng] if rng else []) + \
               ["--"] + list(paths)
        proc = subprocess.Popen(["git", "-C", str(self.repo(tree)), *args], stdout=subprocess.PIPE)
        cur, counts, fname = None, {}, None

        def flush():
            for (n, f), (a, r) in counts.items():
                if a != r and under(n, f) and (not out[n] or out[n][-1] != cur):
                    out[n].append(cur)

        for raw in proc.stdout:
            line = raw.decode("utf-8", "replace").rstrip("\n")
            if line.startswith("\x01"):
                flush()
                cur, counts, fname = line[1:].strip(), {}, None
            elif line.startswith("diff --git "):
                fname = line.split(" b/", 1)[-1] if " b/" in line else line
            elif line.startswith("+++ ") or line.startswith("--- "):
                continue
            elif line[:1] in ("+", "-") and anyrx.search(line, 1):
                for n, c in comp.items():
                    k = len(c.findall(line, 1))
                    if k:
                        a, r = counts.get((n, fname), (0, 0))
                        counts[(n, fname)] = (a + k, r) if line[0] == "+" else (a, r + k)
        flush()
        if proc.wait():
            raise Fail(f"git log -p failed in {self.repo(tree)}")
        return out

    def added_files(self, tree, paths_by_key):
        """{key: [full sha oldest first]}: commits adding any of the key's paths; one `git log --diff-filter=A` per tree"""
        allp = sorted({p for ps in paths_by_key.values() for p in ps})
        rc, out = self.git(tree, "log", "--reverse", "--no-renames", "--diff-filter=A", "--name-only", "--format=%x01%H", "--", *allp)
        res = {k: [] for k in paths_by_key}
        cur = None
        for line in out.splitlines():
            if line.startswith("\x01"):
                cur = line[1:].strip()
            elif line.strip():
                for k, ps in paths_by_key.items():
                    if any(line == p or (p.endswith("/") and line.startswith(p)) for p in ps) and (not res[k] or res[k][-1] != cur):
                        res[k].append(cur)
        return res

    def commits_touching(self, tree, paths, rng):
        rc, out = self.git(tree, "log", "--topo-order", "--reverse", "--format=%H", rng, "--", *paths)
        return out.split()


def default_release_of_tag(tree, tag, releases):
    """A pre-release tag stands for its release (v6.1-rc3 -> v6.1); anything else is no release."""
    base = re.sub(r"-(?:rc\d+|WIP.*)$", "", tag)
    for cand in (base, base + ".0"):
        if cand in releases:
            return cand
    return None


def citations(value, path=""):
    """(where, citation) for every {"ref", "at"} object in a record, not inside `searched`."""
    if isinstance(value, dict):
        if "ref" in value and "at" in value:
            yield path, value
        for key, item in value.items():
            if key != "searched":
                yield from citations(item, f"{path}.{key}" if path else key)
    elif isinstance(value, list):
        for index, item in enumerate(value):
            yield from citations(item, f"{path}[{index}]")


def read_jsonl(path):
    out = []
    with open(path, encoding="utf-8") as fh:
        for n, line in enumerate(fh, 1):
            if line.strip():
                try:
                    out.append(json.loads(line))
                except json.JSONDecodeError as e:
                    raise Fail(f"{path}:{n}: not JSON ({e})")
    return out
