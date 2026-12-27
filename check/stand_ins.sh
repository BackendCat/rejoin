#!/bin/bash
# Checks that what stands in for upstream's files under `check/src/` still says what upstream says.
set -euo pipefail
unset CDPATH
cd "$(dirname "$0")/src"

upstream=../../.cache/upstream/rattle/library

files=0
links=0
declarations=0
for stand_in in $(find core std -name '*.antt'); do
  # A module that only names its children defines nothing.
  grep -qv '^pub mod [A-Za-z]*$' "$stand_in" || continue

  # A link to upstream's own file has nothing to compare. An edited copy in its place does.
  if [ "$stand_in" -ef "$upstream/$stand_in" ]; then
    links=$((links + 1))
    continue
  fi
  compared=$(awk -f ../stand_ins.awk "$upstream/$stand_in" "$stand_in") || { echo "refused: $stand_in" >&2; exit 1; }
  files=$((files + 1))
  declarations=$((declarations + compared))
done

[ "$declarations" -gt 0 ] || { echo "no stand-in was compared" >&2; exit 1; }
echo "stand-ins match upstream: $declarations declarations of $files files compared, $links linked"
