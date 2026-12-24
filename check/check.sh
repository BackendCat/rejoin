#!/bin/bash
# Checks the specs and their lemmas with AnTT alone, then that each stand-in still says what upstream says.
# Usage: check/check.sh [flags of `antt check`]. ANTT_CHECK names a wrapper to use instead of `antt check`.
set -euo pipefail
cd "$(dirname "$0")"

upstream=../.cache/upstream

# The checker reads no linked folder, so the crate's place under `Rattle` is a real one with a link for each file.
rm -rf src/rejoin
mkdir src/rejoin
cp -rs "$(cd .. && pwd)/specs" src/rejoin/specs
mv src/rejoin/specs/Lib.antt src/rejoin/specs.antt
# The rule set names `auto`, which only the compiler's own library has; the proved build checks it.
rm src/rejoin/specs/Lemmas/Auto.antt
rm src/rejoin/specs/Lemmas.antt
grep -v '^pub mod Auto$' ../specs/Lemmas.antt > src/rejoin/specs/Lemmas.antt
${ANTT_CHECK:-$upstream/antt/target/release/antt check} src "$@"

./stand_ins.sh
