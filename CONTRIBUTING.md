# Contributing

## Before a change

- Open an issue first for a change of a promise: a clause in `src/`, a definition in `specs/`, a theorem in `specs/Lemmas/` or
  `proofs/`. A weaker clause, or a precondition, breaks callers' proofs. A stronger clause breaks none.
- The README's list of guarantees is the list of what is proved. Do not add a sentence that no clause or test backs.

## Setting up

[docs/verification.md](docs/verification.md#running-the-checks) lists the tools: a Rattle compiler built at the pinned commit, and Bazel
through Bazelisk. Link your Rattle checkout as `.cache/upstream`, as that page says.

## Checks

```sh
check/all.sh
```

It compares the examples of the README and `docs/` with the files that they come from, checks the specs and lemmas with AnTT, proves and
builds the crate and its examples, runs the four that print and compares what they print with their `expected.txt`, runs the tests, and
plants the bugs, which the build must refuse. A step whose tool is missing is skipped and named; a change is ready
when no step fails and you say which were skipped.

## Rules

- A new function in `src/` gets its `requires` and `ensures`. The crate is `#![total]`: no `partial`, no `unproved`, no axiom.
- A new theorem is checked by AnTT with no hole (`?`) and no `axiom`.
- A change to the code needs a test in `src/tests.rt`: a proof does not show that the specification is what a user wants.
- A new planted bug is a patch in `tests/refused/code` that the proved build must refuse, or in `tests/refused/tests` if only a test can see it.
- A new promise gets a row in `docs/guarantees.md`, with what holds it. A row leaves or gets weaker only with a line in the changelog.
- Each release adds what it saves: `bazel run //tests/states > src/tests/states/vX_Y_Z.rt`, with a test in `src/tests/states.rt`. The files of
  earlier versions are never changed. A new type gets a state in `tests/states/src/main.rt`.
- If you change an example, change the document that shows it: `check/all.sh` compares them.
- A lemma that `auto` needs for callers goes into the rule set `specs/Lemmas/Auto.antt`, which `check/check.sh` leaves out of the
  AnTT-only check: the proved build of `examples/agree` checks it.
- Comments say why, not what. Text in code and documents is plain ASCII, except for AnTT's own symbols and real output.
- One change in one commit, with a one-line message that says what it does.
