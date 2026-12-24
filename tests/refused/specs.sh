#!/bin/bash
# Applies each patch of `specs/` to a copy, and passes only if the check refuses the declarations that the patch names.
# A refusal for another reason, such as a text that does not parse, fails here.
set -euo pipefail
cd "$(dirname "$0")/../.."

work=$(mktemp -d)
trap 'rm -rf "${work:?}"' EXIT
mkdir "$work/.cache"
ln -s "$(realpath .cache/upstream)" "$work/.cache/upstream"

failed=0
for patch in tests/refused/specs/*.patch; do
  rm -rf "${work:?}/specs" "${work:?}/check"
  cp -r specs check antt-project.json "$work"
  patch --quiet -d "$work" -p1 < "$patch"

  if "$work/check/check.sh" --no-cache > "$work/log" 2>&1; then
    echo "accepted: $patch" >&2
    failed=1
    continue
  fi
  for name in $(sed -n 's/^Refused: //p' "$patch"); do
    grep -q "^src/.*: in \`$name\`:" "$work/log" || { echo "$patch: \`$name\` was not refused" >&2; failed=1; }
  done
done
[ "$failed" = 0 ] && echo "every patch is refused where it says"
exit "$failed"
