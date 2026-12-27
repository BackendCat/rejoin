#!/bin/bash
# Checks the specs and their lemmas with AnTT alone, then that each stand-in still says what upstream says.
# Usage: check/check.sh [flags of `antt check`]. ANTT_CHECK names a wrapper to use instead of `antt check`.
set -euo pipefail
unset CDPATH
cd "$(dirname "$0")"

upstream=../.cache/upstream

# The checker reads no linked folder, so the crate's place under `Rattle` is a real one with a link for each file.
mkdir -p src/rejoin
find src/rejoin -mindepth 1 -delete
cp -rs "$(cd .. && pwd)/specs" src/rejoin/specs
mv src/rejoin/specs/Lib.antt src/rejoin/specs.antt
# The rule set names `auto`, which only the compiler's own library has; the proved build checks it.
find src/rejoin/specs/Lemmas/Auto.antt -delete
sed -i '/^pub mod Auto$/d' src/rejoin/specs/Lemmas.antt
${ANTT_CHECK:-$upstream/antt/target/release/antt check} src "$@"

./stand_ins.sh
