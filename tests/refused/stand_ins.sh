#!/bin/bash
# Changes a stand-in in a copy, and passes only if the comparison with upstream refuses it for what was changed.
set -euo pipefail
unset CDPATH
cd "$(dirname "$0")/../.."

cmp=core/specs/Traits/Cmp.antt
linked=std/specs/Lemmas/Ordered.antt
changed_greatest='s/^  greatest cmp x y = .*/  greatest cmp x y = cond (is_lt (some (cmp x y))) y x/'

suite=$(mktemp -d)
trap 'rm -rf -- "$suite"' EXIT
failed=0

# refuses MESSAGE FILE SED-SCRIPT
refuses() {
  work=$(mktemp -d "$suite/run_XXXXXXXX")
  mkdir "$work/.cache"
  ln -s "$(realpath .cache/upstream)" "$work/.cache/upstream"
  cp -r check "$work"
  # Without `--follow-symlinks` a link becomes an edited copy.
  sed -i "$3" "$work/check/src/$2"
  if "$work/check/stand_ins.sh" > "$work/log" 2>&1; then
    echo "accepted: $2 with $3" >&2
    failed=1
  elif ! grep -Fq -- "$1" "$work/log"; then
    echo "$2 with $3 was refused for another reason:" >&2
    cat "$work/log" >&2
    failed=1
  fi
}

refuses 'abbrev pub greatest' "$cmp" "$changed_greatest"
refuses 'abbrev pub greatest' "$cmp" "$changed_greatest; s/^from std.Path/pub &/"
refuses 'abbrev pub is_lt' "$cmp" '/^is_lt (some Equal)/d'
refuses 'pub record IsTotalOrder' "$cmp" '/^    pub congr/d'
refuses 'abbrev pub greatest' "$cmp" 's/^mod _ {A : Type 0} where/mod _ {A B : Type 0} where/'
refuses 'from native.Bool use leb' "$cmp" 's/^from native.Bool use ltb/from native.Bool use leb/'
refuses 'ours' "$cmp" '/^pub data Ordering/i ours : ℕ\nours = 0\n'
refuses 'nothing to compare' "$cmp" '/^pub data/,$d'
tree=std/specs/Collections/BTree.antt
refuses 'abbrev pub lookup' "$tree" '/^mod _ {K V /s/where$/where /; s/^  lookup query .* = .*/  lookup query (first ∷ rest) = none/'
refuses 'unfinished module header' "$tree" '/^mod _ {K V /s/where$/wher/'
refuses 'pub ours' "$linked" '$a \\npub ours : ℕ\nours = 0'

[ "$failed" = 0 ] && echo "every changed stand-in is refused"
exit "$failed"
