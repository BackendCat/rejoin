#!/bin/bash
# Applies each patch of `code/` and `tests/` to a copy of the crate. The proved build has to refuse those of `code/`, and
# the tests have to fail for those of `tests/`, which no proof can see. Each time with every text that the patch names.
# The copy as it is has to pass both, or a refusal would say nothing.
# code.sh [PATCH...]: only these patches.
# RATTLE_BUILD and RATTLE_TEST are the commands for a label, and MODULE goes before the label if another workspace builds it.
set -euo pipefail
cd "$(dirname "$0")/../.."

build=${RATTLE_BUILD:-bazel build --noshow_progress}
test_command=${RATTLE_TEST:-bazel test}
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
  patch --quiet -d "$work" -p1 < "$patch"
  if passes "$(basename "$(dirname "$patch")")"; then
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
