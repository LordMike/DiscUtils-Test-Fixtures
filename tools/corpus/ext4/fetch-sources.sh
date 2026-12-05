#!/bin/sh
# Fetch the pinned ext4 sources (catalog/ext4/sources.json) into a durable cache.
# Cache: ${CORPUS_SRC:-$HOME/.cache/corpus-src}/<name-lowercased>/<tag>
# Idempotent: a source already present at the pinned commit is skipped.
# Needs git and python3. Runs in Git Bash and in WSL.
set -eu

here=$(cd "$(dirname "$0")" && pwd)
root=$(cd "$here/../../.." && pwd)
sources=${SOURCES_JSON:-$root/catalog/ext4/sources.json}
cache=${CORPUS_SRC:-$HOME/.cache/corpus-src}

# One line per distinct (name, repo, tag, commit); the doc source shares the linux checkout.
# Fields are tab separated; the last field is the comma-joined sparse paths of all sources for that checkout.
entries=$(python3 -I - "$sources" <<'PY'
import json, sys
data = json.load(open(sys.argv[1], encoding="utf-8"))
merged = {}
for s in data["sources"]:
    name = s["name"].lower()
    if s["kind"] == "doc":
        name = "linux"
    key = (name, s["repo"], s["tag"], s["commit"])
    merged.setdefault(key, [])
    for p in s["paths"]:
        if p not in merged[key]:
            merged[key].append(p)
for (name, repo, tag, commit), paths in merged.items():
    print("\t".join([name, repo, tag, commit, ",".join(paths)]))
PY
)

tab=$(printf '\t')
echo "$entries" | while IFS="$tab" read -r name repo tag commit paths; do
    dest="$cache/$name/$tag"
    if [ -d "$dest/.git" ]; then
        have=$(git -C "$dest" rev-parse "HEAD^{commit}" 2>/dev/null || echo none)
        if [ "$have" = "$commit" ]; then
            echo "ok: $name $tag already at $commit"
            continue
        fi
    fi
    mkdir -p "$cache/$name"
    if [ ! -d "$dest/.git" ]; then
        echo "clone: $name $tag from $repo"
        git -c core.autocrlf=false clone --filter=blob:none --no-checkout "$repo" "$dest"
    fi
    git -C "$dest" config core.autocrlf false
    git -C "$dest" fetch --tags --quiet origin
    resolved=$(git -C "$dest" rev-parse "refs/tags/$tag^{commit}")
    if [ "$resolved" != "$commit" ]; then
        echo "FAIL: $name $tag resolves to $resolved, sources.json pins $commit" >&2
        exit 1
    fi
    if [ "$name" = "linux" ]; then
        # sparse checkout: pinned paths plus fs/, include/, Documentation/filesystems/
        git -C "$dest" sparse-checkout init --no-cone
        {
            echo "$paths" | tr ',' '\n' | sed 's|^|/|'
            echo "/fs/"
            echo "/include/"
            echo "/Documentation/filesystems/"
        } | git -C "$dest" sparse-checkout set --no-cone --stdin
    fi
    git -C "$dest" -c advice.detachedHead=false checkout --quiet "$tag"
    have=$(git -C "$dest" rev-parse "HEAD^{commit}")
    if [ "$have" != "$commit" ]; then
        echo "FAIL: $name checked out $have, expected $commit" >&2
        exit 1
    fi
    echo "fetched: $name $tag at $commit"
done
