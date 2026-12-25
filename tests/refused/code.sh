#!/bin/bash
# Applies each patch of `code/` to a copy of the crate, and passes only if the proved build refuses it with every
# text that the patch names. The copy as it is has to build, or a refusal would say nothing.
# RATTLE_BUILD is the command that builds a label, and MODULE goes before the label if another workspace builds it.
set -euo pipefail
cd "$(dirname "$0")/../.."

build=${RATTLE_BUILD:-bazel build --noshow_progress}
work=tests/refused/work
log=$(mktemp)

# What a test leaves here would be a package of this workspace.
clear_work() {
  mkdir -p tests/refused/work
  find tests/refused/work -mindepth 1 -delete
}
trap clear_work EXIT

copy() {
  clear_work
  cp -r src specs proofs BUILD.bazel "$work"
}

builds() { $build "${MODULE:-}//$work:rejoin" > "$log" 2>&1; }

copy
builds || { cat "$log" >&2; echo "the crate doesn't build without a patch" >&2; exit 1; }

failed=0
for patch in tests/refused/code/*.patch; do
  copy
  patch --quiet -d "$work" -p1 < "$patch"
  if builds; then
    echo "accepted: $patch" >&2
    failed=1
    continue
  fi
  while read -r text; do
    grep -qF -- "$text" "$log" || { echo "$patch: refused, but not with: $text" >&2; failed=1; }
  done < <(sed -n 's/^Refused: //p' "$patch")
done
[ "$failed" = 0 ] && echo "every patch is refused where it says"
exit "$failed"
