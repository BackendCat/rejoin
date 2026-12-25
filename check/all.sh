#!/bin/bash
# Runs every check of the repository in order and prints a summary. A step whose tool is absent is skipped.
# Exit status: 0 if every step passed, 1 if one failed, 2 if none failed but some were skipped.
#
# Environment, all optional:
#   ANTT_CHECK    command that runs `antt check` (default: .cache/upstream/antt/target/release/antt check)
#   RATTLE_BUILD  command that proves and builds a Bazel label (default: bazel build)
#   RATTLE_TEST   command that runs a Bazel test label (default: bazel test)
#   RATTLE_RUN    command that builds and runs a Bazel label, with the program's arguments after `--` (default: bazel run)
#   MODULE        goes before each label, for a workspace that holds this repository as a module, such as @rejoin
#   ALLOW_SKIPS   if it is 1, skipped steps don't change the exit status
#   LOG_DIR       where each step's full output goes (default: a new temporary folder, kept only if a step fails)
# Without RATTLE_BUILD the proved steps need `bazel` and a compiler at .cache/upstream/rattle/build/rattle.
set -uo pipefail
cd "$(dirname "$0")/.."

upstream=.cache/upstream
# A build command of the caller's own brings its compiler.
compiler=${RATTLE_BUILD:-$upstream/rattle/build/rattle}
export ANTT_CHECK=${ANTT_CHECK:-$upstream/antt/target/release/antt check}
export RATTLE_BUILD=${RATTLE_BUILD:-bazel build --noshow_progress}
export MODULE=${MODULE:-}
test_command=${RATTLE_TEST:-bazel test}
run_command=${RATTLE_RUN:-bazel run --noshow_progress}
log_dir=${LOG_DIR:-$(mktemp -d)}
mkdir -p "$log_dir"

names=()
verdicts=()
failed=0
skipped=0

# Prints the first that is neither a command nor a path, or nothing.
absent() {
  local need
  for need; do
    command -v "${need%% *}" > /dev/null || [ -e "$need" ] || { echo "${need%% *} is missing"; return; }
  done
}

# A code block of a document that follows `<!-- example: PATH FIRST-LAST -->` is those lines of PATH.
examples_match() { # examples_match DOCUMENT..
  local document path range block
  for document; do
    grep -q '^<!-- example: ' "$document" || { echo "$document has no example"; return 1; }
    while read -r path range; do
      block=$(awk -v marker="<!-- example: $path $range -->" '
        $0 == marker { found = 1; next }
        found && /^```/ { if (inside) exit; inside = 1; next }
        found && inside { print }' "$document")
      [ -n "$block" ] && [ "$block" = "$(sed -n "${range/-/,}p" "$path")" ] \
        || { echo "an example in $document is not lines $range of $path"; return 1; }
    done < <(sed -n 's/^<!-- example: \(.*\) -->$/\1/p' "$document")
  done
}

# Each example that prints gives its `expected.txt`. The one that writes files refuses a folder that is there already.
examples_print() (
  work=$(mktemp -d)
  trap 'rm -rf "${work:?}"' EXIT
  for name in hello shopping sites settings; do
    $run_command "$MODULE//examples/$name:$name" -- "$work/files" > "$work/$name.txt" \
      || { echo "$name failed"; exit 1; }
    diff "examples/$name/expected.txt" "$work/$name.txt" || { echo "$name printed something else"; exit 1; }
  done
  echo "a file of someone else" > "$work/files/laptop"
  if $run_command "$MODULE//examples/settings:settings" -- "$work/files" > "$work/again.txt"; then
    echo "settings ended with 0 in a folder that it did not make"
    exit 1
  fi
  [ ! -s "$work/again.txt" ] && [ "$(cat "$work/files/laptop")" = "a file of someone else" ] \
    || { echo "settings went on in a folder that it did not make"; exit 1; }
  echo "hello, shopping, sites and settings print what they should, and settings leaves a folder of others alone"
)

# step NAME SKIP-REASON COMMAND...   (an empty reason runs the command)
step() {
  local name=$1 skip=$2 log started
  shift 2
  log="$log_dir/$(echo "$name" | tr -c 'A-Za-z0-9\n' '-').log"
  names+=("$name")
  echo
  echo "== $name"
  if [ -n "$skip" ]; then
    echo "skipped: $skip"
    verdicts+=("skipped")
    skipped=$((skipped + 1))
    return
  fi
  started=$SECONDS
  if "$@" > "$log" 2>&1; then
    tail -n 3 "$log" | sed 's/^/   /'
    echo "ok ($((SECONDS - started)) s)"
    verdicts+=("ok")
  else
    tail -n 25 "$log" | sed 's/^/   /'
    echo "FAILED ($((SECONDS - started)) s), full output: $log"
    verdicts+=("FAILED")
    failed=1
  fi
}

antt_skip=$(absent "$upstream" "$ANTT_CHECK")
proved_skip=$(absent "$RATTLE_BUILD" "$compiler")
tests_skip=$(absent "$test_command" "$compiler")

step "examples in the README and docs/ are lines of built files" "" examples_match README.md docs/api.md docs/format.md docs/verification.md
step "AnTT check of the specs, and the stand-ins against upstream" "$antt_skip" check/check.sh --no-cache
step "self-test: changed stand-ins are refused" "$(absent "$upstream")" tests/refused/stand_ins.sh
step "self-test: broken specs are refused" "$antt_skip" tests/refused/specs.sh
# The program that measures is built without proofs, and only to see that it still builds.
step "proved build of the crate and its examples" "$proved_skip" \
  $RATTLE_BUILD "$MODULE//:rejoin" "$MODULE//examples/agree:agree" "$MODULE//examples/element:element" "$MODULE//examples/exchange:exchange" "$MODULE//examples/hello:hello" "$MODULE//examples/restore:restore" \
  "$MODULE//examples/settings:settings" "$MODULE//examples/shopping:shopping" "$MODULE//examples/sites:sites" "$MODULE//bench/lists:lists"
step "the examples print what the documents say" "$(absent "$run_command" "$compiler")" examples_print
step "tests" "$tests_skip" $test_command "$MODULE//:test"
step "self-test: broken code is refused by the proved build" "$proved_skip" tests/refused/code.sh

echo
echo "== summary"
for index in "${!names[@]}"; do
  printf '%-9s %s\n' "${verdicts[$index]}" "${names[$index]}"
done
if [ "$failed" = 1 ]; then
  echo "logs kept in $log_dir"
  status=1
elif [ "$skipped" = 0 ] || [ "${ALLOW_SKIPS:-}" = 1 ]; then
  status=0
else
  status=2
fi
[ "$failed" = 1 ] || [ -n "${LOG_DIR:-}" ] || rm -rf "${log_dir:?}"
echo "$skipped of ${#names[@]} steps skipped, exit status $status"
exit "$status"
