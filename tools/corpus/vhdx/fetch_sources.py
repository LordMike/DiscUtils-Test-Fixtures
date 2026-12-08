#!/usr/bin/env python3
"""Fetch every source named in catalog/vhdx/sources.json into the source cache and record what was fetched.

Usage (from anywhere; paths are arguments with these defaults):
    python3 tools/corpus/vhdx/fetch_sources.py [--repo-root DIR] [--src DIR] [--files-tsv FILE] [--only NAME[,NAME...]]
        --repo-root  repository root holding catalog/vhdx/sources.json   (default: the root of the git checkout this script is in)
        --src        the source cache                                   (default: $CORPUS_SRC, else $HOME/.cache/corpus-src)
        --files-tsv  also write a TSV "source<TAB>version<TAB>path<TAB>lines" of every cached text file under a source's paths
        --only       fetch only the named sources (a source name as in sources.json)
        --sources    read and write this sources file instead of <repo-root>/catalog/vhdx/sources.json (for a trial entry kept elsewhere)
Usually run through tools/corpus/vhdx/fetch-sources.sh.

Needs Python 3.9 or later (standard library only; see tools/corpus/requirements.txt) and git, and network access to the hosts named
in sources.json. Runs on Windows (Git Bash or plain Python) and Linux. Nothing on the machine it runs on is read as a source.

What it does, by source kind:
  document with revisions A specification's published revisions and its errata are one source (conventions section 1): one entry with a
                           "revisions" list, oldest first, each revision or erratum with its own version, download, sha256 and paths.
                           Each is fetched like a document of its own format into <src>/<name>/<version>/ (the entry's name and title/url
                           fill what a revision leaves out; a revision of "kind": "errata" is an erratum). The entry's "paths" is the
                           union of the revisions' paths and is rewritten from them. A docx revision whose "version_check" is "cover"
                           states its version and date on the cover page; any other docx revision in its Revision Summary table.
  document, format docx    downloads the DOCX, converts it to UTF-8 text with docconv.py (numbered headings rebuilt from the DOCX
                           numbering definitions; one table row per line), writes <src>/<name>/<version>/<paths[0]>, and runs the
                           self-checks (section numbers against the document's own table of contents; table and row counts against
                           the DOCX XML; the revision stated in the document's Revision Summary against the version in sources.json)
  document, format html    fetches a learn.microsoft.com page and converts its main content the same way
  document, format text    downloads a plain-text document (an RFC from rfc-editor.org) and stores it as-is under a header block;
                           the sha256 is of the downloaded bytes (an RFC never changes)
  document, nuget-member   downloads a NuGet package and extracts one member as-is (virtdisk.h)
  document, html-pages     (learn-snapshots) every page in "pages" fetched and converted; file header carries ms.date / updated_at
  git                      sparse, blob-less clone of the repository at the pinned commit (paths = exactly the files used);
                           a missing commit is resolved from the branch head and written back. A release-tag source (tag differs
                           from commit, no branch) is cloned at the tag with full history into <src>/<name>/<tag>; its missing
                           commit is resolved from the tag and written back, and a recorded commit must equal what the tag resolves to
Then it writes back into sources.json the sha256 of each downloaded file, the resolved commit of each git source and the self-check
counts. Exits 1 if anything is missing, differs from a recorded sha256 / commit, or fails a self-check; it never substitutes a default.

Cached originals are kept in <src>/.downloads/ (not a source); a source whose converted text and recorded sha256 are already present is
not downloaded again.
"""
import argparse
import datetime
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import docconv  # noqa: E402

CONVERTER = "docconv.py v1"
UA = "corpus-fetch/1.0 (documentation text snapshots)"
TODAY = datetime.date.today().isoformat()
failures = []
notes = []
NETWORK_DOWN = []   # set after a connection-level failure: later downloads fail at once instead of waiting for their own timeouts


def fail(msg):
    failures.append(msg)
    print("FAIL: " + msg, file=sys.stderr)


def note(msg):
    notes.append(msg)
    print(msg)


def placeholder(v):
    return v is None or v == "" or (isinstance(v, str) and v.startswith("<") and v.endswith(">"))


def sha256_bytes(b):
    return hashlib.sha256(b).hexdigest()


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def http_get(url, dest=None, retries=3, timeout=180):
    """Download url; returns the bytes (and writes them to dest when given). Raises on any failure."""
    last = None
    if NETWORK_DOWN:
        raise RuntimeError("download of %s skipped: %s" % (url, NETWORK_DOWN[0]))
    for attempt in range(retries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=timeout) as r:
                if r.status != 200:
                    raise urllib.error.HTTPError(url, r.status, "status", r.headers, None)
                final = r.geturl()
                if dest is None:
                    return r.read(), final
                Path(dest).parent.mkdir(parents=True, exist_ok=True)
                tmp = str(dest) + ".part"
                with open(tmp, "wb") as f:
                    shutil.copyfileobj(r, f, 1 << 20)
                os.replace(tmp, dest)
                return None, final
        except urllib.error.HTTPError as e:
            last = e
            if e.code in (400, 401, 403, 404, 410):
                break
        except Exception as e:  # network down, timeout, DNS: retry, then fail
            last = e
        time.sleep(2 * (attempt + 1))
    if not isinstance(last, urllib.error.HTTPError):
        NETWORK_DOWN.append("network unreachable (%s)" % last)
    raise RuntimeError("download of %s failed: %s" % (url, last))


def replace_with_retry(tmp, dest):
    for i in range(20):
        try:
            os.replace(tmp, dest)
            return
        except PermissionError:
            time.sleep(0.5)
    os.replace(tmp, dest)


def write_text(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = str(path) + ".part"
    with open(tmp, "w", encoding="utf-8", newline="\n") as f:
        f.write(text)
    replace_with_retry(tmp, str(path))


def run_git(args, cwd=None, check=True):
    env = dict(os.environ, GIT_TERMINAL_PROMPT="0")
    p = subprocess.run(["git"] + args, cwd=cwd, capture_output=True, env=env)
    if check and p.returncode != 0:
        raise RuntimeError("git %s failed (%d): %s" % (" ".join(args[:3]), p.returncode, p.stderr.decode("utf-8", "replace").strip()))
    return p.stdout.decode("utf-8", "replace").strip()


def cache_name(source):
    if source.get("repo"):
        n = source["repo"].rstrip("/").rsplit("/", 1)[-1]
        return n[:-4] if n.endswith(".git") else n
    return source["name"].lower()


def header_block(title, url, download, version, date, sha, extra=None):
    lines = ["Title: " + title, "URL: " + url]
    if download:
        lines.append("Download: " + download)
    lines += ["Version: " + str(version), "Date: " + str(date), "SHA-256 of the downloaded file: " + sha, "Fetched: " + TODAY,
              "Converted by: " + CONVERTER]
    for k, v in (extra or []):
        lines.append("%s: %s" % (k, v))
    lines.append("----")
    return lines


def existing_header_value(path, key):
    if not path.is_file():
        return None
    with open(path, encoding="utf-8") as f:
        for _ in range(20):
            ln = f.readline()
            if ln.startswith(key + ": "):
                return ln[len(key) + 2:].strip()
            if ln.startswith("----"):
                break
    return None


# ---------------------------------------------------------------------------------------------------------------- docx

def revision_views(entry):
    """The documents of a source: one (view, target) per revision of an entry with "revisions", else (entry, entry).
    A view is the entry's fields overlaid with the revision's; the fetch functions fill the view and copy_back() stores
    the fields they filled in target."""
    if not entry.get("revisions"):
        return [(entry, entry)]
    base = {k: v for k, v in entry.items() if k not in ("revisions", "paths")}
    seen = set()
    out = []
    for rev in entry["revisions"]:
        if rev.get("version") in seen:
            raise ValueError("%s: revision %s listed twice" % (entry["name"], rev.get("version")))
        seen.add(rev.get("version"))
        out.append((dict(base, **rev), rev))
    return out


FILLED = ("sha256", "member_sha256", "date", "selfcheck", "commit", "tag")


def copy_back(view, target):
    if view is not target:
        for k in FILLED:
            if k in view:
                target[k] = view[k]


def sync_paths(entry):
    """The paths of an entry with revisions are the union of its revisions' paths, in order."""
    if entry.get("revisions"):
        paths = []
        for rev in entry["revisions"]:
            for p in rev["paths"]:
                if p not in paths:
                    paths.append(p)
        entry["paths"] = paths


def check_docx(entry, d, lines, raw_xml, out):
    """Self-checks of a converted DOCX. Returns a dict of counts; calls fail() for each disagreement."""
    name = "%s %s" % (entry["name"], entry["version"])
    res = {}
    raw_tables = len(re.findall(r"<w:tbl>", raw_xml))
    raw_rows = len(re.findall(r"<w:tr[ >]", raw_xml))
    text_tables, text_rows = docconv.count_markers(lines)
    res["tables"], res["table_rows"] = text_tables, text_rows
    if not (raw_tables == d.stats["tables"] == text_tables and raw_rows == d.stats["rows"] == text_rows):
        fail("%s: tables/rows: DOCX xml %d/%d, converter %d/%d, text %d/%d" % (name, raw_tables, raw_rows, d.stats["tables"],
                                                                              d.stats["rows"], text_tables, text_rows))
    raw_pics = len(re.findall(r"<w:drawing[ >]", raw_xml)) + len(re.findall(r"<w:object[ >]", raw_xml)) + len(re.findall(r"<w:pict[ >]", raw_xml))
    res["pictures"] = d.stats["pictures"]
    if raw_pics != d.stats["pictures"]:
        fail("%s: pictures: DOCX xml %d, converter %d" % (name, raw_pics, d.stats["pictures"]))
    # section numbers against the table of contents, count for count
    anchors = {}
    for label, text, names in d.headings:
        for n in names:
            anchors[n] = (label, text)
    toc = d.toc
    bad = 0
    for num, title, anchor in toc:
        h = anchors.get(anchor)
        if h is None or h[0] != num or h[1] != "%s %s" % (num, title):
            bad += 1
            fail("%s: TOC entry '%s %s' does not match the heading found by its anchor: %r" % (name, num, title, h))
    depth = max((n.count(".") + 1 for n, _, _ in toc), default=0)
    numbered = [h for h in d.headings if h[0] and h[0].count(".") + 1 <= depth]
    res["toc_entries"], res["numbered_headings_in_toc_depth"] = len(toc), len(numbered)
    if not toc:
        fail("%s: no table-of-contents entries found" % name)
    if len(numbered) != len(toc):
        fail("%s: %d TOC entries but %d numbered headings down to depth %d" % (name, len(toc), len(numbered), depth))
    seen = [h[0] for h in numbered]
    if len(set(seen)) != len(seen):
        fail("%s: duplicate section numbers in the converted text" % name)
    res["headings_total"] = len(d.headings)
    if d.unreadable_pictures:
        note("  %s: %d picture(s) with neither alt text nor a transcript: %s" % (name, len(d.unreadable_pictures),
                                                                              ", ".join(n or "?" for n, _ in d.unreadable_pictures)))
    res["pictures_without_text"] = [n for n, _ in d.unreadable_pictures]
    return res


def check_revision(entry, lines, res):
    """MS-VHDX: the last Revision Summary row names the revision and date of this very file."""
    name = "%s %s" % (entry["name"], entry["version"])
    rows = []
    for i, ln in enumerate(lines):
        if ln.startswith("Date | Revision History | Revision Class"):
            j = i + 1
            while j < len(lines) and re.match(r"^\d+/\d+/\d{4} \|", lines[j]):
                rows.append(lines[j].split(" | "))
                j += 1
            break
    if not rows:
        fail("%s: no Revision Summary table in the converted text" % name)
        return
    m, dd, y = rows[-1][0].split("/")
    iso = "%s-%02d-%02d" % (y, int(m), int(dd))
    rev = entry["version"].split("-")[0]
    res["revision_summary_rows"] = len(rows)
    res["revision_summary_last"] = " | ".join(rows[-1][:3])
    if iso != entry["date"] or rows[-1][1] != rev:
        fail("%s: the document's last Revision Summary row is %s but sources.json says %s %s" % (name, " | ".join(rows[-1][:3]), rev, entry["date"]))


def fetch_docx(src, entry, transcripts):
    name = entry["name"]
    folder = src / cache_name(entry) / str(entry["version"])
    out = folder / entry["paths"][0]
    dl = src / ".downloads" / cache_name(entry) / str(entry["version"]) / "document.docx"
    want = None if placeholder(entry.get("sha256")) else entry["sha256"]
    if out.is_file() and want and existing_header_value(out, "SHA-256 of the downloaded file") == want and \
            existing_header_value(out, "Converted by") == CONVERTER and not transcripts_changed(out, entry, transcripts):
        print("ok (cached) %s %s" % (name, entry["version"]))
        return
    if not (dl.is_file() and want and sha256_file(dl) == want):
        http_get(entry["download"], dl)
    sha = sha256_file(dl)
    if want and sha != want:
        fail("%s %s: downloaded sha256 %s differs from the recorded %s" % (name, entry["version"], sha, want))
        return
    entry["sha256"] = sha
    d, lines = docconv.docx_to_lines(str(dl), transcripts)
    raw_xml = zipfile.ZipFile(str(dl)).read("word/document.xml").decode("utf-8")
    res = check_docx(entry, d, lines, raw_xml, out)
    if entry.get("version_check") != "cover":
        check_revision(entry, lines, res)
    else:
        # the whitepaper states its own version and date on the cover
        text = "\n".join(lines[:12])
        m = re.search(r"Version (\d+\.\d+)\s*\n(\d{1,2})-([A-Za-z]+)-(\d{4})", text)
        if not m:
            fail("%s: version and date not found on the cover" % name)
        else:
            date = datetime.datetime.strptime("%s %s %s" % (m.group(2), m.group(3), m.group(4)), "%d %B %Y").date().isoformat()
            res["cover"] = "Version %s, %s" % (m.group(1), date)
            if placeholder(entry.get("date")):
                entry["date"] = date
            elif entry["date"] != date:
                fail("%s: cover date %s differs from sources.json date %s" % (name, date, entry["date"]))
            if "v" + m.group(1) != entry["version"] and m.group(1) != entry["version"].lstrip("v"):
                fail("%s: cover version %s differs from sources.json version %s" % (name, m.group(1), entry["version"]))
    used = sorted(d.used_transcripts)
    res["picture_transcripts_used"] = used
    res["transcripts_digest"] = transcripts_digest(transcripts)
    hdr = header_block(entry["title"], entry["url"], entry["download"], entry["version"], entry["date"], sha)
    write_text(out, "\n".join(hdr + lines) + "\n")
    entry["selfcheck"] = res
    print("converted %s %s: %s" % (name, entry["version"], json.dumps({k: v for k, v in res.items() if k != "pictures_without_text"})))


def transcripts_digest(transcripts):
    return sha256_bytes(json.dumps(transcripts, sort_keys=True).encode("utf-8"))


def transcripts_changed(out, entry, transcripts):
    """True when the file was converted with a different set of picture transcripts than sources.json holds now."""
    return (entry.get("selfcheck") or {}).get("transcripts_digest") != transcripts_digest(transcripts)


# ---------------------------------------------------------------------------------------------------------------- html

def learn_main(html_text):
    """The article part of a learn.microsoft.com page: from <main> to </main>."""
    i = html_text.find("<main")
    j = html_text.find("</main>")
    if i < 0 or j < 0:
        raise docconv.ConversionError("no <main> element")
    return html_text[i:j]


def meta_of(html_text):
    import html as htmllib
    meta = {}
    for m in re.finditer(r"<meta ([^>]*)>", html_text):
        a = dict(re.findall(r'(\S+?)="([^"]*)"', m.group(1)))
        if a.get("name"):
            meta[a["name"]] = htmllib.unescape(a.get("content", ""))
    t = re.search(r"<title>(.*?)</title>", html_text, re.S)
    meta["_title"] = htmllib.unescape(t.group(1)).strip() if t else ""
    return meta


def convert_learn_html(raw, requested_url, final_url, source_label, extra_header):
    """Returns (text, selfcheck dict, meta). Raises ConversionError."""
    page = raw.decode("utf-8")
    meta = meta_of(page)
    main = learn_main(page)
    # tables and rows counted in the raw main element, outside nav/aside/footer/button/form blocks
    stripped = re.sub(r"<(nav|aside|footer|form|script|style|template)\b.*?</\1>", "", main, flags=re.S)
    raw_tables = len(re.findall(r"<table[ >]", stripped))
    raw_rows = len(re.findall(r"<tr[ >]", stripped))
    p, lines = docconv.html_to_lines(main)
    text_tables, text_rows = docconv.count_markers(lines)
    if (raw_tables, raw_rows) != (text_tables, text_rows):
        raise docconv.ConversionError("tables/rows: html %d/%d, text %d/%d" % (raw_tables, raw_rows, text_tables, text_rows))
    if not lines:
        raise docconv.ConversionError("no text")
    return lines, {"tables": text_tables, "table_rows": text_rows, "lines": len(lines)}, meta


def fetch_html_document(src, entry):
    """A single learn page as a document source (the errata page)."""
    folder = src / cache_name(entry) / str(entry["version"])
    out = folder / entry["paths"][0]
    if out.is_file() and existing_header_value(out, "Converted by") == CONVERTER and not placeholder(entry.get("sha256")):
        print("ok (cached) %s %s" % (entry["name"], entry["version"]))
        return
    raw, final = http_get(entry["url"])
    sha = sha256_bytes(raw)
    lines, res, meta = convert_learn_html(raw, entry["url"], final, entry["name"], None)
    body = "\n".join(lines)
    m = re.search(r"Last updated on (\d{4}-\d{2}-\d{2})", body)
    if not m:
        fail("%s: no 'Last updated on <date>' line in the page" % entry["name"])
        return
    stated = entry["version"][len("errata-"):] if entry["version"].startswith("errata-") else entry["version"]
    if m.group(1) != stated:
        fail("%s: the page says last updated %s but sources.json version is %s" % (entry["name"], m.group(1), entry["version"]))
        return
    if not placeholder(entry.get("sha256")) and entry["sha256"] != sha:
        note("note: %s page bytes differ from the recorded sha256 (learn pages carry per-request markup); version %s still matches" %
             (entry["name"], entry["version"]))
    entry["sha256"] = sha
    entry["date"] = m.group(1)
    entry["selfcheck"] = res
    hdr = header_block(meta.get("_title") or entry["title"], final, None, entry["version"], entry["date"], sha,
                       [("ms.date", meta.get("ms.date", "")), ("updated_at", meta.get("updated_at", ""))])
    write_text(out, "\n".join(hdr + lines) + "\n")
    print("converted %s %s: %s" % (entry["name"], entry["version"], res))


def fetch_snapshots(src, entry):
    """learn-snapshots: one converted file per learn page that has no public repository."""
    if placeholder(entry.get("version")):
        entry["version"] = TODAY
    folder = src / cache_name(entry) / str(entry["version"])
    done = 0
    for page in entry["pages"]:
        out = folder / page["path"]
        if out.is_file() and existing_header_value(out, "Converted by") == CONVERTER and not placeholder(page.get("sha256")):
            done += 1
            continue
        try:
            raw, final = http_get(page["url"])
            sha = sha256_bytes(raw)
            lines, res, meta = convert_learn_html(raw, page["url"], final, entry["name"], None)
        except Exception as e:
            fail("%s: %s: %s" % (entry["name"], page["url"], e))
            continue
        if not placeholder(page.get("sha256")) and page["sha256"] != sha:
            note("note: %s differs from the recorded sha256 (the page was edited or carries per-request markup)" % page["url"])
        page.update({"final_url": final, "sha256": sha, "ms_date": meta.get("ms.date", ""), "updated_at": meta.get("updated_at", ""),
                     "selfcheck": res})
        hdr = header_block(meta.get("_title") or page["url"], final, None, entry["version"], page.get("updated_at") or page.get("ms_date") or "",
                           sha, [("Requested URL", page["url"]), ("ms.date", meta.get("ms.date", "")), ("updated_at", meta.get("updated_at", ""))])
        write_text(out, "\n".join(hdr + lines) + "\n")
        done += 1
    entry["paths"] = [p["path"] for p in entry["pages"]]
    print("snapshots %s %s: %d of %d pages present" % (entry["name"], entry["version"], done, len(entry["pages"])))


# ---------------------------------------------------------------------------------------------------------------- nuget, git

def fetch_nuget_member(src, entry):
    folder = src / cache_name(entry) / str(entry["version"])
    out = folder / entry["paths"][0]
    if out.is_file() and not placeholder(entry.get("member_sha256")) and sha256_file(out) == entry["member_sha256"] and not placeholder(entry.get("sha256")):
        print("ok (cached) %s %s" % (entry["name"], entry["version"]))
        return
    with tempfile.TemporaryDirectory(prefix="nupkg-", dir=str(src)) as tdir:
        pkg = Path(tdir) / "package.nupkg"
        http_get(entry["download"], pkg, timeout=600)
        sha = sha256_file(pkg)
        if not placeholder(entry.get("sha256")) and entry["sha256"] != sha:
            fail("%s: package sha256 %s differs from the recorded %s" % (entry["name"], sha, entry["sha256"]))
            return
        with zipfile.ZipFile(str(pkg)) as z:
            members = [n for n in z.namelist() if n == entry["member"]]
            if len(members) != 1:
                fail("%s: member %s not found in the package (%d matches)" % (entry["name"], entry["member"], len(members)))
                return
            data = z.read(entry["member"])
    entry["sha256"] = sha
    entry["member_sha256"] = sha256_bytes(data)
    folder.mkdir(parents=True, exist_ok=True)
    tmp = str(out) + ".part"
    with open(tmp, "wb") as f:
        f.write(data)
    replace_with_retry(tmp, str(out))
    print("extracted %s %s: %s (%d bytes)" % (entry["name"], entry["version"], entry["member"], len(data)))


def fetch_text_document(src, entry):
    """A plain-text document (an RFC): the downloaded bytes, UTF-8 decoded, under a header block."""
    folder = src / cache_name(entry) / str(entry["version"])
    out = folder / entry["paths"][0]
    if out.is_file() and existing_header_value(out, "Converted by") == CONVERTER and not placeholder(entry.get("sha256")):
        print("ok (cached) %s %s" % (entry["name"], entry["version"]))
        return
    raw, final = http_get(entry["download"])
    sha = sha256_bytes(raw)
    if not placeholder(entry.get("sha256")) and entry["sha256"] != sha:
        fail("%s: sha256 %s differs from the recorded %s" % (entry["name"], sha, entry["sha256"]))
        return
    text = raw.decode("utf-8").replace("\r\n", "\n").replace("\f", "")
    lines = text.split("\n")
    if not any(entry["title_check"] in ln for ln in lines):
        fail("%s: the text does not contain %r" % (entry["name"], entry["title_check"]))
        return
    entry["sha256"] = sha
    entry["selfcheck"] = {"lines": len(lines)}
    hdr = header_block(entry["title"], entry["url"], entry["download"], entry["version"], entry["date"], sha)
    write_text(out, "\n".join(hdr + lines).rstrip("\n") + "\n")
    print("converted %s %s: %d lines" % (entry["name"], entry["version"], len(lines)))


def patterns(paths):
    return ["/" + p.lstrip("/") for p in paths]


def fetch_git(src, entry):
    name = cache_name(entry)
    if placeholder(entry.get("commit")) and entry.get("branch") is None and not placeholder(entry.get("tag")):
        out = run_git(["ls-remote", entry["repo"], "refs/tags/" + entry["tag"] + "^{}", "refs/tags/" + entry["tag"]])
        lines = out.splitlines()
        peeled = [l for l in lines if l.endswith("^{}")]   # an annotated tag: the commit is the peeled line
        sha = (peeled or lines or [""])[0].split()[0] if (peeled or lines) else ""
        if not re.fullmatch(r"[0-9a-f]{40}", sha):
            fail("%s: cannot resolve tag %s of %s" % (entry["name"], entry["tag"], entry["repo"]))
            return
        entry["commit"] = sha
        note("resolved %s tag %s -> %s" % (entry["repo"], entry["tag"], sha))
    if placeholder(entry.get("commit")):
        out = run_git(["ls-remote", entry["repo"], "refs/heads/" + entry["branch"]])
        sha = out.split()[0] if out else ""
        if not re.fullmatch(r"[0-9a-f]{40}", sha):
            fail("%s: cannot resolve branch %s of %s" % (entry["name"], entry["branch"], entry["repo"]))
            return
        entry["commit"] = sha
        entry["tag"] = sha
        note("resolved %s %s -> %s" % (entry["repo"], entry["branch"], sha))
    release = entry.get("tag") != entry["commit"]   # a release-tag source: <src>/<name>/<tag>, cloned with full history (blob-less)
    if release and (placeholder(entry.get("tag")) or entry.get("branch")):
        fail("%s: a release tag source names the tag and no branch (tag %s)" % (entry["name"], entry.get("tag")))
        return
    dest = src / name / (entry["tag"] if release else entry["commit"])
    if not (dest / ".git").exists():
        dest.parent.mkdir(parents=True, exist_ok=True)
        if dest.exists():
            fail("%s: %s exists and is not a git checkout; not touching it" % (entry["name"], dest))
            return
        run_git(["-c", "core.autocrlf=false", "clone", "-q", "--filter=blob:none", "--no-checkout", "--sparse", "--branch",
                 entry["tag"] if release else entry["branch"], "--single-branch", entry["repo"], str(dest)])
        run_git(["config", "core.autocrlf", "false"], cwd=str(dest))
    if run_git(["cat-file", "-t", entry["commit"]], cwd=str(dest), check=False) != "commit":
        run_git(["fetch", "-q", "--filter=blob:none", "origin", entry["commit"]], cwd=str(dest))
    run_git(["sparse-checkout", "set", "--no-cone", "--"] + patterns(entry["paths"]), cwd=str(dest))
    if release and placeholder(entry.get("commit")) is False and run_git(["rev-parse", "--verify", "-q", entry["tag"] + "^{commit}"], cwd=str(dest), check=False) != entry["commit"]:
        fail("%s: tag %s does not resolve to the recorded commit %s" % (entry["name"], entry["tag"], entry["commit"]))
        return
    run_git(["checkout", "-q", "--detach", entry["commit"]], cwd=str(dest))
    head = run_git(["rev-parse", "HEAD"], cwd=str(dest))
    if head != entry["commit"]:
        fail("%s: checkout is at %s, not %s" % (entry["name"], head, entry["commit"]))
        return
    missing = [p for p in entry["paths"] if not (dest / p).exists()]
    if missing:
        fail("%s: %d path(s) missing at %s: %s" % (entry["name"], len(missing), entry["commit"][:12], ", ".join(missing[:5])))
        return
    print("git %s %s: %d paths ok" % (entry["name"], entry["commit"][:12], len(entry["paths"])))


# ---------------------------------------------------------------------------------------------------------------- driver

def save_sources(path, data):
    tmp = str(path) + ".part"
    with open(tmp, "w", encoding="utf-8", newline="\n") as f:
        json.dump(data, f, indent=1, ensure_ascii=False)
        f.write("\n")
    replace_with_retry(tmp, str(path))


def files_tsv(src, sources, dest):
    rows = []
    for s in sources:
        if s.get("kind") == "document-set":
            continue
        for v, _ in revision_views(s):
            base = src / cache_name(v) / ((v["tag"] if v["tag"] != v["commit"] else v["commit"]) if v["kind"] == "git" else str(v["version"]))
            for p in v["paths"]:
                target = base / p
                files = [target] if target.is_file() else sorted(x for x in target.rglob("*") if x.is_file() and ".git" not in x.relative_to(base).parts) if target.exists() else []
                if not files:
                    fail("files.tsv: %s %s: nothing under %s" % (v["name"], v.get("version") or v.get("commit"), p))
                for f in files:
                    data = f.read_bytes()
                    rows.append((v["name"], v.get("version") or v["commit"], f.relative_to(base).as_posix(), len(data.decode("utf-8", "replace").splitlines())))
    with open(dest, "w", encoding="utf-8", newline="\n") as f:
        for r in rows:
            f.write("%s\t%s\t%s\t%d\n" % r)
    print("wrote %d rows to %s" % (len(rows), dest))


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--repo-root", default=None)
    ap.add_argument("--src", default=None)
    ap.add_argument("--files-tsv", default=None)
    ap.add_argument("--only", default=None)
    ap.add_argument("--sources", default=None)
    a = ap.parse_args()
    if a.repo_root:
        root = Path(a.repo_root)
    else:
        root = Path(run_git(["rev-parse", "--show-toplevel"], cwd=str(Path(__file__).resolve().parent)))
    src = Path(a.src or os.environ.get("CORPUS_SRC") or Path.home() / ".cache" / "corpus-src")
    sj = Path(a.sources) if a.sources else root / "catalog" / "vhdx" / "sources.json"
    if not sj.is_file():
        print("no %s" % sj, file=sys.stderr)
        return 1
    data = json.loads(sj.read_text(encoding="utf-8"))
    src.mkdir(parents=True, exist_ok=True)
    transcripts = {k: v["text"] for k, v in (data.get("picture_transcripts") or {}).items()}
    only = set(a.only.split(",")) if a.only else None
    for entry in data["sources"]:
        if only and entry["name"] not in only:
            continue
        try:
            views = revision_views(entry)
        except Exception as e:
            fail("%s: %s" % (entry.get("name"), e))
            continue
        for view, target in views:
            kind, fmt = view.get("kind"), view.get("format")
            if kind == "errata":
                kind = "document"
            try:
                if kind == "git":
                    fetch_git(src, view)
                elif kind == "document" and fmt == "docx":
                    fetch_docx(src, view, transcripts)
                elif kind == "document" and fmt == "html":
                    fetch_html_document(src, view)
                elif kind == "document" and fmt == "text":
                    fetch_text_document(src, view)
                elif kind == "document" and fmt == "nuget-member":
                    fetch_nuget_member(src, view)
                elif kind == "document" and fmt == "html-pages":
                    fetch_snapshots(src, view)
                else:
                    fail("%s: unsupported source kind/format %s/%s (a placeholder entry must be replaced)" % (view.get("name"), kind, fmt))
            except Exception as e:
                fail("%s %s: %s" % (view.get("name"), view.get("version") or view.get("commit"), e))
            if kind == "git" and placeholder(view.get("commit")):
                fail("%s: commit not filled" % view["name"])
            if kind == "document" and fmt != "html-pages" and placeholder(view.get("sha256")):
                fail("%s %s: sha256 not filled" % (view["name"], view.get("version")))
            copy_back(view, target)
        sync_paths(entry)
    if not only:
        stale = [(e["name"], e.get("version")) for e in data["sources"] if e.get("kind") == "document-set"]
        if stale:
            fail("sources.json still holds document-set placeholders: %s" % stale)
    save_sources(sj, data)
    if a.files_tsv:
        files_tsv(src, [e for e in data["sources"] if not only or e["name"] in only], a.files_tsv)
    if failures:
        print("\n%d failure(s); exit 1" % len(failures), file=sys.stderr)
        return 1
    print("all sources present under %s" % src)
    return 0


if __name__ == "__main__":
    sys.exit(main())
