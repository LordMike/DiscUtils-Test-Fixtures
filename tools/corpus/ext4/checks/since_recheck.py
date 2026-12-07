#!/usr/bin/env python3
"""Recheck `since` and the commit citations of the ext4 catalog against the git history of the source trees.

Usage, from anywhere (Git Bash on Windows: ~/.venvs/corpus/Scripts/python):
    python tools/corpus/ext4/checks/since_recheck.py --src-root "${CORPUS_SRC:-$HOME/.cache/corpus-src}" --repo-root . \
        [--records catalog/ext4/cases.jsonl catalog/ext4/invariants.jsonl]

Needs Python 3.9 or later and git; source trees with full history as fetched by tools/corpus/ext4/fetch-sources.sh
(<src-root>/<name>/<tag>). Reads catalog/ext4/sources.json and checkpoints.json (default records: cases.jsonl and invariants.jsonl
of catalog/ext4; a missing one is an error).

For every citation in a record whose ref is a commit (`<sha> <subject>`):
  - the commit exists in a source tree that has the tag named in `at`
  - `git describe --contains --tags <sha>`, with `~N` / `^N` suffixes stripped and a `-rcN` or `-WIP...` tag mapped to its release,
    equals `at` (the first tag of a history, such as `v2.6.12-rc2`, is not mapped)
For every record that is not retired:
  - `since` equals the `from` of the first `written_by` range (a reader-only case with no ranges is exempt)
  - `since` written `<= X` is allowed when X is the cut-off of checkpoints.json or the first token of a history_from in
    sources.json (kernel: `<= v2.6.28`; other sources with their name: `<= e2fsprogs v1.41.0`); every cited commit must then be at
    or before X (`git merge-base --is-ancestor`)
  - `since` naming a release needs a commit citation whose `at` is that release, unless the record's `incomplete` list has an
    entry for `since` or `written_by`
Git is asked in bulk: one `git cat-file --batch-check` process per checkout for existence checks, and one
`git name-rev --peel-tag --name-only --tags` per checkout for all commits at once (what `describe --contains --tags` runs for one
commit), because on Windows a process per commit takes seconds under load and each describe walks the history again.
Prints `MISMATCH <id> <what>` per problem; exit 1 when any, or when an input or a source tree is missing. A commit it cannot place
is a mismatch, never skipped.
"""
import argparse
import json
import os
import re
import subprocess
import sys
from pathlib import Path

COMMIT = re.compile(r"^(?:commit\s+)?([0-9a-f]{7,40})(?:\s|$)")
SINCE_LE = re.compile(r"^<=\s*(?:(\S+)\s+)?(\S+)$")
SINCE_AT = re.compile(r"^(?:(\S+)\s+)?(\S+)$")
SUFFIX = re.compile(r"[~^].*$")
PRERELEASE = re.compile(r"-(?:rc\d+|WIP.*)$")


# Tags that are not releases are left out of the naming: WIP-*, *-WIP-*, debian*, archive/debian*, snapshots, `-tree`, `-dontuse`.
# Only release-shaped names are used: v1.2.3, v2.6.30-rc1 (mapped to its release), E2FSPROGS-1_26, 1.43.4.
NAME_REV_FILTER = ["--refs=v[0-9]*", "--refs=E2FSPROGS-*", "--refs=[0-9]*",
                   "--exclude=*WIP*", "--exclude=*-tree", "--exclude=*-dontuse", "--exclude=debian*", "--exclude=archive/*"]
RELEASE_TAG = re.compile(r"^(?:v\d+(?:\.\d+)*(?:-rc\d+)?|E2FSPROGS-\d+_\d+[A-Za-z]?|\d+(?:\.\d+)+)$")


class Fail(Exception):
    pass


def cache_name(source):
    if source.get("repo"):
        return source["repo"].rstrip("/").rsplit("/", 1)[-1].removesuffix(".git")
    return source["name"].lower()


def git(repo, *args):
    return subprocess.run(["git", "-C", str(repo), *args], capture_output=True)


class BatchCheck:
    """One `git cat-file --batch-check` process per checkout: does an object exist."""

    def __init__(self):
        self.procs = {}
        self.oids = {}

    def exists(self, repo, spec):
        if any(c.isspace() for c in spec):
            # The batch may cut a name at whitespace ("refs/tags/e2fsprogs v1.43"): ask such a name with its own process.
            return git(repo, "rev-parse", "-q", "--verify", spec).returncode == 0
        proc = self.procs.get(repo)
        if proc is None:
            proc = self.procs[repo] = subprocess.Popen(["git", "-C", str(repo), "cat-file", "--batch-check"],
                                                       stdin=subprocess.PIPE, stdout=subprocess.PIPE)
        proc.stdin.write(spec.encode("utf-8") + b"\n")
        proc.stdin.flush()
        header = proc.stdout.readline()
        if not header:
            raise Fail(f"git cat-file --batch-check stopped in {repo}")
        parts = header.split()
        found = len(parts) == 3 and parts[1] not in (b"missing", b"ambiguous")
        if found:
            self.oids[(repo, spec)] = parts[0].decode()
        return found


def name_revs(repo, shas):
    """`describe --contains --tags` for many commits in one history walk: {sha: name or None}."""
    names, shas = {}, sorted(shas)
    for start in range(0, len(shas), 400):
        chunk = shas[start:start + 400]
        run = git(repo, "name-rev", "--peel-tag", "--name-only", "--tags", *NAME_REV_FILTER, *chunk)
        lines = run.stdout.decode("utf-8", "replace").splitlines()
        if run.returncode != 0 or len(lines) != len(chunk):
            raise Fail(f"git name-rev failed in {repo}: {run.stderr.decode('utf-8', 'replace')[:120]}")
        for sha, text in zip(chunk, lines):
            text = text.strip()
            names[sha] = None if not text or text == "undefined" else text
    return names


def first_tag_containing(repo, sha):
    """Earliest release-shaped tag (by commit date) that contains sha, or None: the fallback for `git name-rev` without a name."""
    run = git(repo, "tag", "--contains", sha, "--format=%(refname:short)\t%(*committerdate:unix)\t%(committerdate:unix)")
    best = None
    for line in run.stdout.decode("utf-8", "replace").splitlines():
        name, peeled, own = (line.split("\t") + ["", ""])[:3]
        if not RELEASE_TAG.match(name):
            continue
        stamp = int(peeled or own or 0)
        if best is None or (stamp, name) < best[0]:
            best = ((stamp, name), name)
    return best[1] if best else None


def git_tag(at):
    """The git tag a citation `at` names: a tool-prefixed spelling (`e2fsprogs v1.43`) is read as its tag (`v1.43`), and reported by the caller."""
    parts = str(at).split()
    return parts[-1] if len(parts) >= 2 else str(at)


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


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--src-root", required=True)
    ap.add_argument("--repo-root", required=True)
    ap.add_argument("--fs", default="ext4")
    ap.add_argument("--records", nargs="+")
    ap.add_argument("--dates-tools", default=None,
                    help="folder of check_dates.py (default: this script's own folder); its `requires` logic dates the since check")
    args = ap.parse_args()
    catalog = Path(args.repo_root) / "catalog" / args.fs
    data = json.loads((catalog / "sources.json").read_text(encoding="utf-8"))
    sources = [s for s in (data.get("sources", data) if isinstance(data, dict) else data) if s.get("repo")]
    checkpoints = json.loads((catalog / "checkpoints.json").read_text(encoding="utf-8"))

    prefix_of = {}
    repos = []   # (name, checkout dir)
    for s in sources:
        name = cache_name(s)
        prefix_of[name] = "" if s["name"] == "linux" else s["name"]
        base = Path(args.src_root) / name
        found = [d for d in sorted(base.iterdir()) if (d / ".git").exists()] if base.is_dir() else []
        if not found:
            raise Fail(f"no checkout under {base}")
        repos.extend((name, d) for d in found)
    allowed = set()
    for s in sources:
        name = s["name"]
        prefix = "" if name == "linux" else name
        cutoff = (checkpoints.get("cutoff") or {}).get(name)
        if not cutoff:
            raise Fail(f"checkpoints.json: no cutoff for {name}")
        allowed.add((prefix, cutoff))
        if s.get("history_from"):
            allowed.add((prefix, s["history_from"].split()[0]))

    history_tags = {s["history_from"].split()[0] for s in sources if s.get("history_from")}
    record_files = args.records or [str(catalog / "cases.jsonl"), str(catalog / "invariants.jsonl")]
    records = []
    for file in record_files:
        if not Path(file).is_file():
            raise Fail(f"{file}: file not found")
        for number, line in enumerate(Path(file).read_text(encoding="utf-8").splitlines(), 1):
            if line.strip():
                try:
                    records.append(json.loads(line))
                except json.JSONDecodeError as error:
                    raise Fail(f"{file}:{number}: not JSON ({error})")

    # check_dates.py reads CORPUS_SRC (gitrel) at import: point it at the same source view.
    os.environ["CORPUS_SRC"] = str(Path(args.src_root).resolve())
    tools = Path(args.dates_tools) if args.dates_tools else Path(__file__).resolve().parent
    if not (tools / "check_dates.py").is_file():
        raise Fail(f"{tools}/check_dates.py not found (--dates-tools)")
    sys.path.insert(0, str(tools.resolve()))
    global CD, CD_TABLE
    import check_dates as CD
    CD_TABLE = CD.load_table()
    # a `requires` entry of kind case is dated by that case's `since`: read the whole cases.jsonl, then the given records
    cases_file = catalog / "cases.jsonl"
    for source in ([cases_file] if cases_file.is_file() else []) + [Path(f) for f in record_files]:
        for line in source.read_text(encoding="utf-8").splitlines():
            if line.strip():
                rec = json.loads(line)
                if rec.get("id") and rec.get("since"):
                    CD.CASE_SINCE[rec["id"]] = rec["since"]

    cache = {}
    batch = BatchCheck()

    def locate(sha):
        if ("loc", sha) not in cache:
            cache[("loc", sha)] = [(n, d) for n, d in repos if batch.exists(d, f"{sha}^{{commit}}")]
        return cache[("loc", sha)]

    def release(repo, sha):
        key = ("rel", str(repo), sha)
        if key not in cache:
            text = named.get((repo, sha))
            if text is None and (repo, sha) not in named:
                text = name_revs(repo, [sha])[sha]
            if text is None:
                # name-rev gives up on a commit older than its date cut-off, which depends on the commits asked together; the tags that
                # contain the commit are listed instead, and the earliest release-shaped one by tag date is the first release.
                text = first_tag_containing(repo, sha)
            raw = SUFFIX.sub("", text) if text else None
            # A pre-release tag stands for its release, except the first tag of a history (`v2.6.12-rc2`), which is its own.
            cache[key] = None if raw is None else (raw if raw in history_tags else PRERELEASE.sub("", raw))
        return cache[key]

    def tag_commit(repo, tag):
        key = ("tc", str(repo), tag)
        if key not in cache:
            # `git name-rev` prints a pre-release tag cut to its release (`v1.41-WIP-0707` -> `v1.41`, `E2FSPROGS-1.28-WIP-0626` ->
            # `E2FSPROGS-1.28`), which is not always a tag name: try the tag, its `.0` release and its `_` spelling.
            cache[key] = None
            for name in (tag, tag + ".0", tag.replace(".", "_")):
                if has_tag(repo, name):
                    run = git(repo, "rev-parse", "-q", "--verify", f"refs/tags/{name}^{{commit}}")
                    cache[key] = run.stdout.decode().strip()
                    break
        return cache[key]

    def same_tag(repo, a, b):
        """Two tag names of one tree are the same release when they spell the same or point at one commit (v1.41 = v1.41.0 = E2FSPROGS-1_41_0)."""
        if a == b:
            return True
        ca = tag_commit(repo, a)
        return ca is not None and ca == tag_commit(repo, b)

    def name_rev_later(repo, sha, got, at):
        """`git name-rev` names the nearest tag, not the earliest: when the commit is an ancestor of the cited tag and the tag it named
        is not earlier than the cited one, the citation is not contradicted (e.g. a commit of a maintenance branch named v1.47.0
        although v1.46.6 holds it)."""
        if PRERELEASE.search(at):
            return False   # a -rc or WIP `at` is a spelling error of the record (rules: cite the release, skip -rc tags); do not excuse it
        cg, ca = tag_commit(repo, got), tag_commit(repo, at)
        if cg is None or ca is None or (repo, f"{sha}^{{commit}}") not in batch.oids:
            return False
        if batch.oids[(repo, f"{sha}^{{commit}}")] not in ancestors(repo, ca):
            return False
        stamp = lambda c: int(git(repo, "log", "-1", "--format=%ct", c).stdout.decode().strip() or 0)
        return stamp(cg) >= stamp(ca)

    def ancestors(repo, commit):
        key = ("anc", str(repo), commit)
        if key not in cache:
            run = git(repo, "rev-list", commit)
            if run.returncode != 0:
                raise Fail(f"git rev-list {commit} failed in {repo}")
            cache[key] = set(run.stdout.decode().split())
        return cache[key]

    def has_tag(repo, tag):
        key = ("tag", str(repo), tag)
        if key not in cache:
            cache[key] = batch.exists(repo, f"refs/tags/{tag}^{{commit}}")
        return cache[key]

    # Bulk pass: find the checkout each cited commit is read from (as the loop below picks it) and name all of them at once.
    wanted = {}
    for record in records:
        for _, cite in citations(record):
            match = COMMIT.match(str(cite.get("ref", "")).strip())
            if match:
                places = [d for _, d in locate(match.group(1)) if has_tag(d, git_tag(cite["at"]))]
                if places:
                    wanted.setdefault(places[0], set()).add(match.group(1))
    named = {}
    for repo, shas in wanted.items():
        named.update(((repo, sha), name) for sha, name in name_revs(repo, shas).items())

    def is_ancestor(repo, sha, tag):
        """`git merge-base --is-ancestor sha tag`, from one `git rev-list <tag>` per tag: on a history of 1.4 million commits without
        a commit-graph each merge-base walks to the root (minutes per call on a root commit)."""
        commit = tag_commit(repo, tag)
        if commit is None:
            raise Fail(f"{tag} is not a tag of {repo}")
        return batch.oids[(repo, f"{sha}^{{commit}}")] in ancestors(repo, commit)

    def release_rank(text):
        """Order of two `since`/`from` spellings: every `<= X` (at or before the cut-off) ranks first, the rest by the date of the tag."""
        text = text.strip()
        if text.startswith("<="):
            return (0, 0)
        m = SINCE_AT.match(text)
        tree = tree_of_prefix(m.group(1) or "") if m else "linux"
        repo = next((d for n, d in repos if n == tree), None)
        commit = tag_commit(repo, m.group(2)) if m and repo else None
        if commit is None:
            return None
        key = ("date", str(repo), commit)
        if key not in cache:
            cache[key] = int(git(repo, "log", "-1", "--format=%ct", commit).stdout.decode().strip() or 0)
        return (1, cache[key])

    def tree_of_prefix(prefix):
        return "linux" if prefix in ("", "linux") else next((n for n, p in prefix_of.items() if p == prefix), prefix)

    def effective_since_problem(record, since, ranges):
        """check_dates.py section (c), taken over by import (CD.Rel, CD.writer_floors): the effective start of every written_by entry is
        the later of its `from` and the release floor of the `requires` entries that bind it; `since` must be the earliest effective
        start (a `<=` form when that start is before the cut-off). Returns a message or None."""
        froms = [CD.Rel(r.get("from")) for r in ranges if isinstance(r, dict)]
        sincer = CD.Rel(since)
        if len(froms) != len(ranges) or not sincer.ok or not all(f.ok for f in froms):
            # a release string check_dates itself reports as malformed: keep the plain comparison with `from`
            plain = [r.get("from") for r in ranges if isinstance(r, dict)]
            if since not in plain:
                return f"since {since!r} differs from written_by[0].from {plain[0] if plain else None!r}"
            return None
        effs = []
        for fr, (rel, why, _m) in zip(froms, CD.writer_floors(record, CD_TABLE)):
            effs.append((rel.key(), rel.raw, why) if rel and fr.key() < rel.key() else (fr.key(), fr.raw, None))
        mk = min(e[0] for e in effs)
        grp = [e for e in effs if e[0] == mk]
        if sincer.is_pre() if mk[0] == 0 else any(e[1] == sincer.raw for e in grp):
            return None
        late = sorted({f"{e[2]} = {e[1]}" for e in grp if e[2]})
        if late and sincer.key() < mk:
            return f"since {since!r} is before {'; '.join(late)} (since-before-requires)"
        return f"since {since!r} is not the earliest effective written_by.from: {' / '.join(sorted({e[1] for e in grp}))}"

    problems = []
    for record in records:
        rid = record.get("id", "?")
        found_commits = []   # (sha, at, repo)
        for where, cite in citations(record):
            match = COMMIT.match(str(cite.get("ref", "")).strip())
            if not match:
                continue
            sha, at = match.group(1), cite["at"]
            if git_tag(at) != at:
                problems.append(f"MISMATCH {rid} {where}: at {at!r} is not a git tag name, the tag is {git_tag(at)!r} (the citation cannot be rerun as written)")
                at = git_tag(at)
            places = [(n, d) for n, d in locate(sha) if has_tag(d, at)]
            if not places:
                if locate(sha):
                    problems.append(f"MISMATCH {rid} {where}: commit {sha} exists, but no tree that has it has the tag {at}")
                else:
                    problems.append(f"MISMATCH {rid} {where}: commit {sha} is in no source tree")
                continue
            repo = places[0][1]
            got = release(repo, sha)
            if got is None:
                problems.append(f"MISMATCH {rid} {where}: git describe --contains finds no tag containing {sha}")
            elif not same_tag(repo, got, at) and not name_rev_later(repo, sha, got, at):
                problems.append(f"MISMATCH {rid} {where}: {sha} is first in {got}, citation says {at}")
            found_commits.append((sha, at, repo, places[0][0]))
        if record.get("status") == "retired":
            continue
        since = record.get("since")
        if since is None and all(isinstance(e, dict) and e.get("since") is None and e.get("action") == "not-detected"
                                 for e in (record.get("driver") or []) + (record.get("checker") or [])) \
                and (record.get("driver") or record.get("checker")):
            continue   # invariants: neither the driver nor the checker detects the rule, so `since` is null (_rules-invariants.md section 4)
        if not isinstance(since, str) or not since.strip():
            problems.append(f"MISMATCH {rid}: no since")
            continue
        ranges = record.get("written_by")
        if isinstance(ranges, list) and ranges:
            # `since` is the earliest effective `from` (_rules-cases.md section 2): a writer entry starts no earlier than the first release
            # that can meet its `requires` entries, so its effective start is the later of `from` and that floor (check_dates.py logic).
            problem = effective_since_problem(record, since, ranges)
            if problem:
                problems.append(f"MISMATCH {rid}: {problem}")
        elif record.get("status") != "reader-only" and "rule" not in record:
            problems.append(f"MISMATCH {rid}: no written_by range to compare since with")
        pending = any(isinstance(e, dict) and e.get("field") in ("since", "written_by") for e in record.get("incomplete") or [])
        le = SINCE_LE.match(since.strip())
        if le:
            prefix, tag = le.group(1) or "", le.group(2)
            if (prefix, tag) not in allowed:
                problems.append(f"MISMATCH {rid}: since {since!r} is neither the cut-off nor a history_from")
                continue
            for sha, at, repo, tree in found_commits:
                if tree != tree_of_prefix(prefix):
                    continue   # a `since` names one tree; a citation of the other tree is dated by that tree's own `since`/range
                if not has_tag(repo, tag):
                    problems.append(f"MISMATCH {rid}: {tag} is not a tag of the tree that holds {sha}")
                    continue
                if not is_ancestor(repo, sha, tag):
                    problems.append(f"MISMATCH {rid}: since {since!r} but cited commit {sha} (in {at}) is after {tag}")
        else:
            at_match = SINCE_AT.match(since.strip())
            tag = at_match.group(2) if at_match else since
            tree = tree_of_prefix(at_match.group(1) or "") if at_match else "linux"
            if not pending and not any(t == tree and same_tag(r, a, tag) for _, a, r, t in found_commits):
                problems.append(f"MISMATCH {rid}: since {since!r} has no commit citation at {tag}")
    for p in problems:
        print(p)
    print(f"{len(records)} record(s), {len(problems)} mismatch(es)", file=sys.stderr)
    sys.exit(1 if problems else 0)


if __name__ == "__main__":
    try:
        main()
    except Fail as error:
        print(f"error: {error}", file=sys.stderr)
        sys.exit(1)
