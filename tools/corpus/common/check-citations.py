#!/usr/bin/env python3
"""Check every citation in a catalog file against the source trees, and rerun recorded negative searches.

Usage:
    python tools/corpus/common/check-citations.py catalog/<fs>/cases.jsonl catalog/<fs>/sources.json [--searched-sample N]

Needs Python 3.9 or later and git. Source trees are read from ${CORPUS_SRC:-$HOME/.cache/corpus-src}/<name>/<tag> (as fetched by
tools/corpus/<fs>/fetch-sources.sh); a tag without its own checkout is read with `git show <tag>:<path>` from any checkout of the
same source, which needs that checkout to have history (it may fetch missing blobs). Each checkout is read through one long-running
`git cat-file --batch` process instead of one git process per citation: on Windows starting a process can take seconds under load.

Run it from the repository root. Sources are git trees at a tag, or documents kept as text files under <name>/<version>/; a
citation of `catalog/<fs>/observations/...` is read from the repository.

For each citation ({"ref": "<path>:<line> ...", "at": "<tag or version>", "quote": "..."}) anywhere in a record, including the
`source` lists inside `driver` and `checker` entries, it checks that:
  - the file exists at that version in exactly one of the sources in sources.json (or in the repository, for observations);
  - the ref names a line;
  - the quote occurs within 5 lines of it (whitespace is normalised).
A citation whose ref is a commit ("1da177e4c3f4 ...") is checked for existence in a source's history instead.
For each `searched` entry ({"pattern", "tree", "at", "paths", "result": "no match"}) it reruns `git grep -E` (or a regular
expression search of a document's text files) and checks that it still finds nothing. With --searched-sample N only every Nth entry is rerun.

Exits 1 when anything is reported; it never treats a file it could not read as a pass.
"""
import json
import os
import re
import subprocess
import sys
from pathlib import Path

WINDOW = 5
REF = re.compile(r"^\s*([^\s:]+)(?::(\d+))?")
COMMIT = re.compile(r"^(?:commit\s+)?([0-9a-f]{7,40})(?:\s|$)")


def corpus_root():
    return Path(os.environ.get("CORPUS_SRC") or Path.home() / ".cache" / "corpus-src")


def cache_name(source):
    """Cache folder of a source: the repo's last path part for a git tree, else the source's name."""
    if source.get("repo"):
        return source["repo"].rstrip("/").rsplit("/", 1)[-1].removesuffix(".git")
    return source["name"].lower()


def norm(text):
    return re.sub(r"\s+", " ", text).strip()


class Batch:
    """One `git cat-file --batch` process per checkout, kept open for the whole run."""

    def __init__(self, repo):
        self.repo = repo
        self.proc =subprocess.Popen(["git", "-C", str(repo), "cat-file", "--batch"], stdin=subprocess.PIPE,
                                     stdout=subprocess.PIPE)

    def get(self, spec):
        """(bytes, type) of the object named by spec, or None when it does not exist."""
        if any(c.isspace() for c in spec):
            # The batch may cut a name at whitespace: read such a name with its own process.
            run = subprocess.run(["git", "-C", str(self.repo), "cat-file", "-p", spec], capture_output=True)
            kind = subprocess.run(["git", "-C", str(self.repo), "cat-file", "-t", spec], capture_output=True)
            return (run.stdout, kind.stdout.strip()) if run.returncode == 0 and kind.returncode == 0 else None
        self.proc.stdin.write(spec.encode("utf-8") + b"\n")
        self.proc.stdin.flush()
        header = self.proc.stdout.readline()
        if not header:
            raise RuntimeError(f"git cat-file --batch stopped while reading {spec}")
        parts = header.split()
        if len(parts) != 3 or parts[1] in (b"missing", b"ambiguous"):
            return None
        data = self.proc.stdout.read(int(parts[2]))
        self.proc.stdout.read(1)
        return data, parts[1]


class Trees:
    def __init__(self, sources):
        self.root = corpus_root()
        # The cache folder of a source is the last part of its repo URL without ".git" (linux, e2fsprogs), as fetch-sources.sh
        # writes it. Sources that share a repo (the kernel and its documentation) share one folder.
        self.names = sorted({cache_name(s) for s in sources if s.get("repo") or s.get("paths")})
        self.missing = [n for n in self.names if not (self.root / n).is_dir()]
        self.cache = {}
        self.batches = {}

    def batch(self, repo):
        if repo not in self.batches:
            self.batches[repo] = Batch(repo)
        return self.batches[repo]

    def has_commit(self, sha):
        key = ("commit", sha)
        if key not in self.cache:
            self.cache[key] = any(self.batch(repo).get(f"{sha}^{{commit}}") is not None
                                  for name in self.names for repo in self.checkouts(name))
        return self.cache[key]

    def checkouts(self, name):
        base = self.root / name
        if not base.is_dir():
            return []
        return [d for d in sorted(base.iterdir()) if (d / ".git").exists()]

    def read(self, name, tag, path):
        key = (name, tag, path)
        if key in self.cache:
            return self.cache[key]
        text = None
        direct = self.root / name / tag / path
        if direct.is_file():
            text = direct.read_text(encoding="utf-8", errors="replace")
        else:
            for repo in self.checkouts(name):
                got = self.batch(repo).get(f"{tag}:{path}")
                if got is not None and got[1] == b"blob":
                    text = got[0].decode("utf-8", errors="replace")
                    break
        self.cache[key] = text
        return text

    def grep(self, name, tag, pattern, paths):
        folder = self.root / name / tag
        if folder.is_dir() and not (folder / ".git").exists():
            # A document source: plain text files, searched directly.
            regex, hits = re.compile(pattern), []
            for rel in paths:
                target = folder / rel
                files = [target] if target.is_file() else sorted(p for p in target.rglob("*") if p.is_file())
                if not files:
                    return None, f"{target} does not exist"
                for path in files:
                    for number, line in enumerate(path.read_text(encoding="utf-8", errors="replace").splitlines(), 1):
                        if regex.search(line):
                            hits.append(f"{path.relative_to(folder)}:{number}:{line}")
            return bool(hits), chr(10).join(hits)
        for repo in self.checkouts(name):
            run = subprocess.run(["git", "-C", str(repo), "grep", "-n", "-E", pattern, tag, "--", *paths], capture_output=True)
            if run.returncode in (0, 1):
                return run.returncode == 0, run.stdout.decode("utf-8", errors="replace")
        return None, f"no checkout of {name} has tag {tag}"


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


def check_commit(trees, rid, where, sha):
    if trees.has_commit(sha):
        return []
    return [f"{rid} {where}: commit {sha} not found in any source"]


def check_citation(trees, rid, where, cite):
    ref = str(cite.get("ref", "")).strip()
    sha = COMMIT.match(ref)
    if sha:
        return check_commit(trees, rid, where, sha.group(1))
    match = REF.match(ref)
    if not match:
        return [f"{rid} {where}: ref has no file path"]
    path, line = match.group(1), match.group(2)
    if path.startswith("catalog/"):
        # A committed observation (closed drivers): read from the repository, `at` is the OS build it was recorded on.
        local = Path(path)
        found = [("repository", local.read_text(encoding="utf-8", errors="replace"))] if local.is_file() else []
        if not found:
            return [f"{rid} {where}: {path} not found in the repository"]
    else:
        found = [(name, trees.read(name, cite["at"], path)) for name in trees.names]
    found = [(name, text) for name, text in found if text is not None]
    if not found:
        return [f"{rid} {where}: {path} not found at {cite['at']} in any source"]
    if len(found) > 1:
        return [f"{rid} {where}: {path} at {cite['at']} exists in several sources ({', '.join(n for n, _ in found)})"]
    if not line:
        return [f"{rid} {where}: ref names no line ({cite['ref'][:80]})"]
    quote = norm(cite.get("quote") or "")
    if not quote:
        return [f"{rid} {where}: no quote"]
    lines = found[0][1].splitlines()
    at = int(line) - 1
    window = norm(" ".join(lines[max(0, at - WINDOW):at + WINDOW + 1]))
    if quote in window:
        return []
    if quote in norm(" ".join(lines)):
        return [f"{rid} {where}: quote is in {path} but not near line {line}"]
    return [f"{rid} {where}: quote not in {path} at {cite['at']}: {quote[:80]}"]


def check_searched(trees, rid, index, entry):
    needed = ("pattern", "tree", "at", "paths", "result")
    if not all(entry.get(k) for k in needed):
        return [f"{rid} searched[{index}]: needs {', '.join(needed)}"]
    paths = entry["paths"] if isinstance(entry["paths"], list) else [entry["paths"]]
    hit, output = trees.grep(entry["tree"], entry["at"], entry["pattern"], paths)
    if hit is None:
        return [f"{rid} searched[{index}]: could not run: {output}"]
    if hit:
        first = output.splitlines()[0][:120]
        return [f"{rid} searched[{index}]: '{entry['pattern']}' now matches at {entry['at']}: {first}"]
    return []


def main():
    argv, sample = sys.argv[1:], 1
    if "--searched-sample" in argv:
        at = argv.index("--searched-sample")
        sample = max(1, int(argv[at + 1]))
        del argv[at:at + 2]
    args = [a for a in argv if not a.startswith("--")]
    if len(args) != 2:
        sys.exit(__doc__)
    catalog, sources_file = args[0], args[1]
    with open(sources_file, encoding="utf-8") as handle:
        sources = json.load(handle)
    sources = sources.get("sources", sources) if isinstance(sources, dict) else sources
    trees = Trees(sources)
    if trees.missing:
        sys.exit(f"no checkout under {trees.root} for: {', '.join(trees.missing)}; run fetch-sources.sh or set CORPUS_SRC")
    problems, cites, searches, seen_searched = [], 0, 0, 0
    with open(catalog, encoding="utf-8") as handle:
        for number, line in enumerate(handle, 1):
            if not line.strip():
                continue
            record = json.loads(line)
            rid = record.get("id", f"line {number}")
            for where, cite in citations(record):
                cites += 1
                problems.extend(check_citation(trees, rid, where, cite))
            for index, entry in enumerate(record.get("searched") or []):
                seen_searched += 1
                if seen_searched % sample == 0:
                    searches += 1
                    problems.extend(check_searched(trees, rid, index, entry))
    for problem in problems:
        print(problem)
    print(f"{cites} citation(s), {searches} search(es) rerun, {len(problems)} problem(s)", file=sys.stderr)
    sys.exit(1 if problems else 0)


if __name__ == "__main__":
    main()
