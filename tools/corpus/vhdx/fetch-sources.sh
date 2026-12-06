#!/bin/sh
# Fetch every source of catalog/vhdx/sources.json into the source cache ($CORPUS_SRC, default $HOME/.cache/corpus-src).
#
# Usage: sh tools/corpus/vhdx/fetch-sources.sh [fetch_sources.py options, e.g. --only ms-vhdx --files-tsv FILE]
# Needs: POSIX sh, git, Python 3.9 or later (python3 or python on PATH; standard library only), network access.
# Runs in Git Bash on Windows and on Linux. Exits non-zero when any source is missing or fails its self-check.
set -eu
here=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
py=""
for c in python3 python; do
  if command -v "$c" >/dev/null 2>&1 && "$c" -c 'import sys; sys.exit(0 if sys.version_info >= (3, 9) else 1)' >/dev/null 2>&1; then
    py=$c
    break
  fi
done
if [ -z "$py" ]; then
  echo "fetch-sources.sh: Python 3.9 or later not found on PATH" >&2
  exit 1
fi
exec "$py" -I "$here/fetch_sources.py" "$@"
