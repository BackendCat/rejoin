#!/bin/bash
# Applies each patch of `code/` and `tests/` to a copy of the crate. The proved build has to refuse those of `code/`, and
# the tests have to fail for those of `tests/`, which no proof can see. Each time with every text that the patch names.
# The copy as it is has to pass both, or a refusal would say nothing.
# code.sh [PATCH...]: only these patches.
# RATTLE_BUILD and RATTLE_TEST are the commands for a label, and MODULE goes before the label if another workspace builds it.
set -euo pipefail
unset CDPATH
cd "$(dirname "$0")/../.."

build=${RATTLE_BUILD:-bazel build --noshow_progress}
test_command=${RATTLE_TEST:-bazel test}
mkdir -p tests/refused/work
work=$(mktemp -d tests/refused/work/run_XXXXXXXX)
trap 'rm -rf -- "$work"' EXIT
log=$(mktemp)
trap 'rm -rf -- "$work"; rm -f -- "$log"' EXIT

copy() {
  find "$work" -mindepth 1 -delete
  cp -r src specs proofs BUILD.bazel "$work"
}

passes() { # passes code|tests
  case $1 in
    code) $build "${MODULE:-}//$work:rejoin" > "$log" 2>&1 ;;
    tests) $test_command --test_output=errors "${MODULE:-}//$work:test" > "$log" 2>&1 ;;
  esac
}

copy
for kind in code tests; do
  passes $kind || { cat "$log" >&2; echo "the crate doesn't pass without a patch" >&2; exit 1; }
done

[ $# != 0 ] || set -- tests/refused/code/*.patch tests/refused/tests/*.patch
failed=0
for patch; do
  copy
  markers=$(awk '/^Refused:/ { if (!/^Refused: [^[:space:]]/) exit 1; print substr($0,10); seen=1 }
                 END { if (!seen) exit 1 }' "$patch") || {
    echo "$patch: missing or invalid Refused: diagnostic" >&2
    exit 1
  }
  patch --forward --fuzz=0 --quiet -d "$work" -p1 < "$patch"
  if passes "$(basename "$(dirname "$patch")")"; then
    echo "accepted: $patch" >&2
    failed=1
    continue
  fi
  while read -r text; do
    grep -qF -- "$text" "$log" || { echo "$patch: refused, but not with: $text" >&2; failed=1; }
  done <<< "$markers"
done
[ "$failed" = 0 ] && echo "every patch is refused where it says"
exit "$failed"
