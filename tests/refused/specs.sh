#!/bin/bash
# Applies each patch of `specs/` to a copy, and passes only if the check refuses the declarations that the patch names.
# A refusal for another reason, such as a text that does not parse, fails here.
set -euo pipefail
unset CDPATH
cd "$(dirname "$0")/../.."

suite=$(mktemp -d)
trap 'rm -rf -- "$suite"' EXIT
failed=0
for patch in tests/refused/specs/*.patch; do
  work=$(mktemp -d "$suite/run_XXXXXXXX")
  mkdir "$work/.cache"
  ln -s "$(realpath .cache/upstream)" "$work/.cache/upstream"
  cp -r specs check antt-project.json "$work"
  markers=$(awk '/^Refused:/ { if (!/^Refused: [[:alnum:]_-]+( [[:alnum:]_-]+)*$/) exit 1; print substr($0,10); seen=1 }
                 END { if (!seen) exit 1 }' "$patch") || {
    echo "$patch: missing or invalid Refused: diagnostic" >&2
    exit 1
  }
  patch --forward --fuzz=0 --quiet -d "$work" -p1 < "$patch"

  if "$work/check/check.sh" --no-cache > "$work/log" 2>&1; then
    echo "accepted: $patch" >&2
    failed=1
    continue
  fi
  for name in $markers; do
    # AnTT names the declaration before some errors and after others.
    grep -qE "^src/.*(: in \`$name\`:|\(in \`$name\`\)$)" "$work/log" || { echo "$patch: \`$name\` was not refused" >&2; failed=1; }
  done
done
[ "$failed" = 0 ] && echo "every patch is refused where it says"
exit "$failed"
