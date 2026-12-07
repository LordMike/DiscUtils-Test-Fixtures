#!/usr/bin/env python3
"""Source coverage of a catalog: every file under the `paths` of sources.json is cited, read, or set aside with a reason.

Usage, from anywhere (Git Bash on Windows: ~/.venvs/corpus/Scripts/python):
    python tools/corpus/common/coverage.py --fs <fs> [--src-root "${CORPUS_SRC:-$HOME/.cache/corpus-src}"] [--repo-root .] \
        [--read-list reads.txt] [--presort presort.tsv] [--report-out coverage.tsv] [--records cases.jsonl invariants.jsonl]

Ported from the ext4 run's tools/corpus/ext4/checks/coverage.py (SI-066); the block-I/O regex comes from the plug-in
(tools/corpus/<fs>/plugin.py, BLOCK_IO; without it bio_hits is 0). Existence checks at old tags go through one `git cat-file --batch`
per checkout instead of one `git cat-file -e` per citation (SI-057).
Needs Python 3.9 or later and git; source trees as fetched by tools/corpus/<fs>/fetch-sources.sh under
<src-root>/<name>/<tag> (name = last part of the repository URL). Document sources are read from <src-root>/<name>/<version>/.

Inputs (paths relative to --repo-root unless given):
  catalog/<fs>/sources.json        sources, their tag and `paths`
  --records                        case / invariant files whose citations count as `cited` (default catalog/<fs>/cases.jsonl and
                                   catalog/<fs>/invariants.jsonl; a missing default file is an error, name the files to change that)
  --read-list FILE                 lines `READ <tree>:<path> <full|ranges>` (built from the workers' log.md); other lines are ignored
  catalog/<fs>/sources-skipped.tsv header `tree<TAB>path<TAB>reason`; a path ending in `/` covers the directory
Each file under `paths` (listed by `git ls-tree -r --name-only <tag> -- <paths>`) is marked cited, read or skipped. Output on stdout:
`UNCOVERED <tree>:<path>` for files that are none of these, then citation problems (`CITATION ...`): a citation naming a directory,
a file outside `paths` (that exists at the pinned tag), or a file that is in no source at its release.
A historic citation is not a problem: its `at` equals no source tag/version and its path is absent (`git cat-file -e <pinned>:<path>` says so)
at the pinned tag of every source repository that has it at `at` (e.g. fs/ext3/xattr.c at v2.6.20). It is not counted as `cited`; the
count goes to stderr as `historic citations: <n> (files absent at the pinned tag)`. A git failure other than "path absent" aborts.
Warnings (stderr): READ lines and skipped rows that match no file. Exit 1 while any file is uncovered or any citation is wrong; never reports a path it could not list as empty.

--presort OUT writes, for each uncovered file, `tree<TAB>path<TAB>lines<TAB>anchor_hits<TAB>bio_hits`: uses of anchor symbols (the
`item` of every row of catalog/<fs>/anchors/*.tsv that is a C identifier) and of block I/O calls (plug-in BLOCK_IO). Files with
hits go to reading, the rest to triage-uncovered.py.
--report-out OUT writes `tree<TAB>path<TAB>status` for every file.
"""
import argparse
import json
import os
import re
import subprocess
import sys
from pathlib import Path

COMMIT = re.compile(r"^(?:commit\s+)?([0-9a-f]{7,40})(?:\s|$)")
REF = re.compile(r"^\s*([^\s:]+)(?::(\d+))?")
READ_LINE = re.compile(r"^READ\s+([^\s:]+):(\S+)")
sys.path.insert(0, str(Path(__file__).resolve().parent))
import gitrel  # noqa: E402
BIO = None   # set from the plug-in in main()
IDENT = re.compile(r"[A-Za-z_][A-Za-z0-9_]*")


Fail = gitrel.Fail
_BATCH = {}


def batch(repo):
    if str(repo) not in _BATCH:
        _BATCH[str(repo)] = gitrel.Batch(repo)
    return _BATCH[str(repo)]


def cache_name(source):
    if source.get("repo"):
        return source["repo"].rstrip("/").rsplit("/", 1)[-1].removesuffix(".git")
    return source["name"].lower()


def git(repo, *args, data=None):
    return subprocess.run(["git", "-C", str(repo), *args], capture_output=True, input=data)


def find_repo(root, name, tag):
    base = Path(root) / name
    if not base.is_dir():
        raise Fail(f"no checkout directory {base}")
    dirs = sorted((d for d in base.iterdir() if (d / ".git").exists()), key=lambda d: d.name != tag)
    for repo in dirs:
        if git(repo, "rev-parse", "-q", "--verify", f"refs/tags/{tag}^{{commit}}").returncode == 0:
            return repo
    raise Fail(f"no checkout of {name} under {base} has tag {tag}")


class Tree:
    """The files of one source at its tag or version, restricted to its paths."""

    def __init__(self, root, source):
        self.name, self.kind = cache_name(source), source.get("kind", "git")
        self.version = source.get("tag") or source.get("version")
        if not self.version or not source.get("paths"):
            raise Fail(f"source {source.get('name')}: needs a tag or version and paths")
        self.paths = source["paths"]
        self.files = set()
        if self.kind == "git":
            self.repo = find_repo(root, self.name, self.version)
            for path in self.paths:
                run = git(self.repo, "ls-tree", "-r", "-z", "--name-only", self.version, "--", path)
                if run.returncode != 0:
                    raise Fail(f"{self.name}: git ls-tree failed for {path}: {run.stderr.decode('utf-8', 'replace').strip()}")
                found = [p for p in run.stdout.decode("utf-8", "replace").split("\0") if p]
                if not found:
                    raise Fail(f"{self.name}: path {path} lists no file at {self.version}")
                self.files.update(found)
        else:
            self.repo = None
            self.dir = Path(root) / self.name / self.version
            if not self.dir.is_dir():
                raise Fail(f"{self.dir}: not a directory")
            for path in self.paths:
                target = self.dir / path
                found = [target] if target.is_file() else sorted(p for p in target.rglob("*") if p.is_file())
                if not found:
                    raise Fail(f"{self.name}: path {path} lists no file in {self.dir}")
                self.files.update(p.relative_to(self.dir).as_posix() for p in found)

    def blobs(self, paths):
        """Yield (path, bytes) for each path, reading through one `git cat-file --batch` process."""
        if self.kind != "git":
            for p in paths:
                yield p, (self.dir / p).read_bytes()
            return
        proc = subprocess.Popen(["git", "-C", str(self.repo), "cat-file", "--batch"], stdin=subprocess.PIPE,
                                stdout=subprocess.PIPE)
        try:
            for p in paths:
                proc.stdin.write(f"{self.version}:{p}\n".encode("utf-8"))
                proc.stdin.flush()
                header = proc.stdout.readline().decode("utf-8", "replace").split()
                if len(header) != 3 or header[1] != "blob":
                    raise Fail(f"{self.name}: cannot read {p} at {self.version}: {' '.join(header)}")
                size = int(header[2])
                body = proc.stdout.read(size)
                proc.stdout.read(1)
                yield p, body
        finally:
            proc.stdin.close()
            proc.wait()


def citations(value, path=""):
    if isinstance(value, dict):
        if "ref" in value and "at" in value:
            yield path, value
        for key, item in value.items():
            if key != "searched":
                yield from citations(item, f"{path}.{key}" if path else key)
    elif isinstance(value, list):
        for index, item in enumerate(value):
            yield from citations(item, f"{path}[{index}]")


_HAS = {}
_REV = {}


def has_path(repo, rev, path):
    key = (str(repo), rev, path)
    if key not in _HAS:
        _HAS[key] = _has_path(repo, rev, path)
    return _HAS[key]


def _has_path(repo, rev, path):
    """True if `rev:path` exists in repo, False if the path is absent from that revision (the revision itself is checked first)."""
    return batch(repo).get(f"{rev}:{path}") is not None


def homes_at(trees, root, at, path):
    """Names of the source repositories that have `path` at revision `at` (checkouts lacking the revision are skipped)."""
    found = set()
    for name in sorted({t.name for t in trees if t.kind == "git"}):
        base = Path(root) / name
        for repo in (d for d in sorted(base.iterdir()) if (d / ".git").exists()):
            if (str(repo), at) not in _REV:
                _REV[(str(repo), at)] = batch(repo).get(f"{at}^{{commit}}") is not None
            if not _REV[(str(repo), at)]:
                continue
            if has_path(repo, at, path):
                found.add(name)
    return found


def is_historic(trees, root, at, path):
    """A citation at a release no source pins, of a file that is absent at the pinned tag of every source repository holding it."""
    if any(t.version == at for t in trees):
        return False
    names = homes_at(trees, root, at, path)
    if not names:
        return False
    return not any(has_path(t.repo, t.version, path) for t in trees if t.name in names)


def exists_at(trees, root, at, path):
    return bool(homes_at(trees, root, at, path))

def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--src-root", default=str(gitrel.corpus_root()))
    ap.add_argument("--repo-root", default=".")
    ap.add_argument("--fs", required=True)
    ap.add_argument("--read-list")
    ap.add_argument("--presort")
    ap.add_argument("--report-out")
    ap.add_argument("--records", nargs="+")
    args = ap.parse_args()
    global BIO
    plugin = gitrel.load_plugin(args.fs)
    BIO = re.compile(getattr(plugin, "BLOCK_IO", r"(?!x)x"))
    repo_root = Path(args.repo_root)
    catalog = repo_root / "catalog" / args.fs

    with open(catalog / "sources.json", encoding="utf-8") as handle:
        data = json.load(handle)
    sources = [s for s in (data.get("sources", data) if isinstance(data, dict) else data) if s.get("paths")]
    trees = [Tree(args.src_root, s) for s in sources]
    by_name = {t.name: t for t in trees}
    if len(by_name) != len(trees):
        raise Fail("two sources share one cache folder; coverage keys files by tree name")

    dirs = set()
    for t in trees:
        for f in t.files:
            parts = f.split("/")
            for i in range(1, len(parts)):
                dirs.add("/".join(parts[:i]))
    record_files = args.records or [str(catalog / "cases.jsonl"), str(catalog / "invariants.jsonl")]
    problems, cited, historic = [], set(), 0
    for file in record_files:
        if not Path(file).is_file():
            raise Fail(f"{file}: file not found")
        with open(file, encoding="utf-8") as handle:
            for number, line in enumerate(handle, 1):
                if not line.strip():
                    continue
                record = json.loads(line)
                rid = record.get("id", f"{file}:{number}")
                for where, cite in citations(record):
                    ref = str(cite.get("ref", "")).strip()
                    if COMMIT.match(ref):
                        continue
                    match = REF.match(ref)
                    if not match:
                        problems.append(f"CITATION {rid} {where}: ref names no path: {ref[:60]}")
                        continue
                    path = match.group(1)
                    if path.startswith("catalog/"):
                        continue
                    at = cite["at"]
                    is_dir = path.endswith("/") or path in dirs
                    if is_dir and not any(path in t.files for t in trees):
                        problems.append(f"CITATION {rid} {where}: names a directory, not a file: {path}")
                        continue
                    homes = [t for t in trees if path in t.files]
                    if len(homes) > 1:
                        homes = [t for t in homes if t.version == at] or homes
                    if len(homes) == 1:
                        cited.add((homes[0].name, path))
                    elif len(homes) > 1:
                        problems.append(f"CITATION {rid} {where}: {path} is in several sources")
                    elif is_historic(trees, args.src_root, at, path):
                        historic += 1
                    elif exists_at(trees, args.src_root, at, path):
                        problems.append(f"CITATION {rid} {where}: {path} is outside the paths of sources.json")
                    else:
                        problems.append(f"CITATION {rid} {where}: {path} is in no source at {at}")

    read = set()
    if args.read_list:
        if not Path(args.read_list).is_file():
            raise Fail(f"{args.read_list}: file not found")
        for line in open(args.read_list, encoding="utf-8"):
            match = READ_LINE.match(line.strip())
            if match:
                key = (match.group(1), match.group(2))
                if key[0] in by_name and key[1] in by_name[key[0]].files:
                    read.add(key)
                else:
                    print(f"warning: READ {key[0]}:{key[1]} matches no file under the source paths", file=sys.stderr)

    skipped_rows = []
    skipped_file = catalog / "sources-skipped.tsv"
    if skipped_file.is_file():
        lines = skipped_file.read_text(encoding="utf-8").splitlines()
        if not lines or lines[0].split("\t") != ["tree", "path", "reason"]:
            raise Fail(f"{skipped_file}: first line must be `tree<TAB>path<TAB>reason`")
        for number, line in enumerate(lines[1:], 2):
            if not line.strip():
                continue
            cols = line.split("\t")
            if len(cols) < 3 or not cols[2].strip():
                raise Fail(f"{skipped_file}:{number}: needs tree, path and a reason")
            skipped_rows.append((cols[0], cols[1]))
    used_rows = set()

    def skipped(tree, path):
        for row in skipped_rows:
            if row[0] == tree and (path == row[1] or (row[1].endswith("/") and path.startswith(row[1]))):
                used_rows.add(row)
                return True
        return False

    status = {}
    for t in trees:
        for f in sorted(t.files):
            marks = [m for m, hit in (("cited", (t.name, f) in cited), ("read", (t.name, f) in read), ("skipped", skipped(t.name, f)))
                     if hit]
            status[(t.name, f)] = ",".join(marks) or "uncovered"
    for row in skipped_rows:
        if row not in used_rows:
            print(f"warning: sources-skipped.tsv row {row[0]}:{row[1]} matches no file", file=sys.stderr)

    uncovered = [k for k, v in status.items() if v == "uncovered"]
    for tree, path in uncovered:
        print(f"UNCOVERED {tree}:{path}")
    for p in problems:
        print(p)
    print(f"historic citations: {historic} (files absent at the pinned tag)", file=sys.stderr)
    counts = {m: sum(1 for v in status.values() if m in v.split(",")) for m in ("cited", "read", "skipped")}
    print(f"{len(status)} file(s): {counts['cited']} cited, {counts['read']} read, {counts['skipped']} skipped, "
          f"{len(uncovered)} uncovered; {len(problems)} citation problem(s)", file=sys.stderr)

    if args.report_out:
        Path(args.report_out).write_text("tree\tpath\tstatus\n" + "".join(f"{k[0]}\t{k[1]}\t{v}\n" for k, v in status.items()),
                                         encoding="utf-8", newline="\n")
    if args.presort:
        symbols = set()
        anchor_files = sorted((catalog / "anchors").glob("*.tsv"))
        if not anchor_files:
            raise Fail(f"{catalog / 'anchors'}: no anchor lists to count symbols from")
        for file in anchor_files:
            lines = file.read_text(encoding="utf-8").splitlines()
            if not lines or lines[0].split("\t")[0] != "item":
                raise Fail(f"{file}: first column must be `item`")
            for line in lines[1:]:
                item = line.split("\t")[0].split("|")[0]
                if IDENT.fullmatch(item):
                    symbols.add(item)
        rows = []
        for t in trees:
            wanted = sorted(p for (n, p) in uncovered if n == t.name)
            for path, body in t.blobs(wanted):
                text = body.decode("utf-8", "replace")
                rows.append((t.name, path, str(text.count("\n") + (0 if text.endswith("\n") or not text else 1)),
                             str(sum(1 for tok in IDENT.findall(text) if tok in symbols)), str(len(BIO.findall(text)))))
        Path(args.presort).write_text("tree\tpath\tlines\tanchor_hits\tbio_hits\n" + "".join("\t".join(r) + "\n" for r in rows),
                                      encoding="utf-8", newline="\n")
        print(f"presort of {len(rows)} uncovered file(s) written to {args.presort} ({len(symbols)} anchor symbols)", file=sys.stderr)
    sys.exit(1 if uncovered or problems else 0)


if __name__ == "__main__":
    try:
        main()
    except Fail as error:
        print(f"error: {error}", file=sys.stderr)
        sys.exit(1)
