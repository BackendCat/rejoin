# rejoin

Replicated data types for Rattle: a grow-only counter, a counter that also goes down, a last-writer-wins register and an
observed-remove set. Several sites edit their own copy apart and merge states later, and a proof says what the merge does.

[![proved build](https://github.com/BackendCat/rejoin/actions/workflows/proved.yml/badge.svg)](https://github.com/BackendCat/rejoin/actions/workflows/proved.yml)

An unofficial library for Rattle at upstream commit `3237c1496bb7566637d2bacf51c67d8c984d4e56`, itself an unaudited research
preview.

## Use

Each site holds a `Replica`, which pairs a site id with a state. It is the only way to increment, write, add or remove; a
bare state can still be merged. This is the whole of `examples/sites`' counter part; the file is built and proved with the
crate, and `check/all.sh` fails if this text drifts from it.

<!-- example: examples/sites/src/main.rt 32-43 -->
```rattle
/// A repeated delivery counts nothing twice.
fn share_a_counter() -> Result<u128, Overflow>
    ensures { result ≡ Ok 12 }
{
    let mut one = Replica::claim(1, GCounter::new());
    let mut other = Replica::claim(2, GCounter::new());
    one.increment(5)?;
    other.increment(7)?;
    one.merge(other.state());
    one.merge(other.state());
    Ok(one.state().value())
}
```

Another function of that file does the same with a set, where one site removes a value while another adds it again. The
program prints one line and exits with 0 (`bazel run //examples/sites:sites`). Its proof says that the sites agree, and
that it writes nothing but that line.

Anything that is `Merge` can be exchanged, and the proof comes with the trait:

<!-- example: examples/exchange/src/lib.rt 8-13 -->
```rattle
pub fn exchange<S: Merge>(one: &mut S, other: &mut S)
    ensures { one.new ≡ other.new }
{
    one.merge(other);
    other.merge(one);
}
```

| Type | A merge keeps |
|---|---|
| `GCounter` | the larger count of each site |
| `PnCounter` | the same, for what was added and for what was taken |
| `LwwRegister<T>` | the later write; the site and then the value break a tie |
| `OrSet<T>` | every add that the other side has not seen, and drops what a removal saw |

In a crate with `#![dialect(Rust)]`, `BTreeMap` names another type, so `from_counts`
and `OrSet::from_parts` can't be called there: do that in a crate without the line.

## What is proved

The build proves that the code computes the definitions in `specs/`, and that every function returns and none panics. An
update whose number no longer fits returns `Overflow` and changes nothing (`ensures outcome` of `increment`, `decrement`,
`write` and `add`). A program can still run out of heap or stack. The statements below are lemmas in `specs/Lemmas/`,
about those definitions. Most are stated for valid states; `merge` hands its caller `valid` of both inputs (`are_valid`),
and the constructors `from_counts` and `from_parts` promise it of what they build, so a caller does not prove it.

| Promise | Lemma or clause |
|---|---|
| Merging commutes, associates and is idempotent on valid states, for every type. | `laws` of `Merge` |
| Sites that have seen the same updates hold equal states, whatever the order, the repeats and the route. | `converges` |
| Each update of the library is such an update. A history takes merges as they are. | `increment-reaches`, `decrement-reaches`, `write-reaches`, `add-reaches`, `remove-reaches` |
| Two sites that grow from one state, with no id on both sides, lose no increment: the merge holds the common total and both sides' increments. | `no-lost-increments`, `no-lost-updates` (`PnCounter`) |
| With one id on both sides, a counter keeps only the larger sum. | `shared-site-keeps-larger` |
| After `add v`, a value is in the set exactly if it is `v` or was there. | `values-added`, `addition-spares` |
| After `remove v`, a value is in the set exactly if it was there and is not `v`. | `values-removed`, `removal-spares` |
| An add that one side holds and the other never saw is in the merge, and so is its value. | `unseen-add-wins`, `unseen-value-wins` |
| An add that a merge lacks because of a removal was held by the remover. | `removal-takes-seen` |
| A state that the remover had already merged cannot bring the value back. | `removal-stays-merged` |
| `==` on two states is true exactly if they are equal, for every type. | the clauses of `same_sets`, `same_registers`, `same_counters`, `same_pn_counters` in `examples/restore` |
| Two writes that tie in time, site and value are equal, so both sides keep the same one. | `written-exact` |

`Merge` carries `laws` as a ghost member, so an implementation without the proof does not pass the proved build. An
unproved build checks neither `laws` nor an element's `exact`. Convergence needs no unique ids. An increment that returned
`Overflow` was never made. `contains` promises `has_value`, and `add` and `remove` promise `added` and `removed` of
`specs/OrSet.antt`.

Checks that the claims are not empty: ten planted bugs in the code and nine in the definitions are refused, each where
its patch says (`tests/refused/`). The examples are proved: `sites` has a verdict about what a set and a counter hold
after late and repeated deliveries, and `restore` shows that a caller gets the validity of a rebuilt set and the meaning of
`==` (its proofs take upstream's rule set `with_lists`).

## Only tested

- That a counter's value is the sum of all increments it has seen, and that a set holds exactly the values with a seen add
  that no seen removal observed, over arbitrary whole histories. Tested on every history of up to five steps with two
  sites and a few values (`check/src/history.antt`, in AnTT against a log of all updates), and on random histories of
  three to five sites against a log, in `src/tests/` (`counters_agree_with_the_log`, `registers_agree_with_the_log`,
  `sets_agree_with_the_log`, and `sites_that_share_an_id_still_converge`). The tests themselves are not proved.

## Not covered

- The network: loss, corruption, authenticity. A hostile peer can send a valid state that covers every add and so
  empties everyone's set for good.
- Delivery. Sites that never exchange states never agree.
- Clocks. The register's laws hold for any times. A site with its clock an hour ahead wins over the
  writes of sites that have not seen its write, until their clocks pass it; a site that has seen it writes a later time at
  once. A state that carries the largest time makes every later write return `Overflow`.
- Unique ids. Convergence does not need them; meaning does (lost increments, lost adds). `Replica::claim` says in its
  comment that no other site may use the id.
- Restarts. A site restored from an old backup that keeps its id reuses counts and dots. Its new updates can be
  lost, and so can older adds that other sites already hold. Save a state before you send it, or come back under a new id.
- Growth. Each id stays in a counter and in a set's context for ever. Entries go when they are removed.
- Serialization. The bytes are yours. `from_counts`, `from_parts` and `from_written` rebuild a state from its parts, and
  `OrSet::from_parts` returns `None` if some entry's dot is not covered by the context.
- Time and memory of any call. The costs under "Limits" are read off the code, not proved.

## Limits of this version

- State-based only. A merge takes a whole state; there are no delta states and no operations to replay.
- Costs in a set of n entries: `contains` takes O(log n), `add` and `remove` O(log n) for each entry of that value, and a
  merge reads both sets whole. The first three clone the value to look it up.
- A `Replica` of your own `Merge` type can only merge and be read. Edits need a method of this crate.
- An element type needs `Element`: `Ord + Clone + ExactClone`, plus a proved fact that values tied in its order are equal
  and that a clone equals its original. Without the first, two sites could each keep their own of two values that tie.
  It is implemented for `u8`, `u16`, `u32`, `u64` and `String`; for your own type, implement it and give `exact`.
  Functions also ask for `Drop`, since Rattle proves a drop total only if the element's is. `OrSet<T>` itself asks for
  `Ord + ExactClone`, because the proved build refuses the derived `Clone` without it.
- Counts and ids are `u64`; a counter's `value` is a `u128` (`PnCounter`: `i128`).

## What you trust

The machine and the Linux that a verdict speaks of are upstream's models, described in its `rattle/docs/THREAT_MODEL.md`.
The compiler is not verified: upstream's README says its executable links AnTT and is built without checking its own
proofs. The AnTT check also trusts AnTT's native numbers (`"native-extensions": ["nat"]` in `antt-project.json`), as every
project on `Prim.Native.Nat` does. The library has no `axiom` and no hole. `check/src/` holds copies of the few upstream
definitions that the specs import, since the whole files need the compiler's generated modules; the check refuses a copy
whose imports or whole declarations differ from upstream's. The proved build does not use them.

## Build and check

You provide:

- A Rattle compiler built from source at upstream commit `3237c1496bb7566637d2bacf51c67d8c984d4e56`, with its checkout
  linked as `.cache/upstream` here (`mkdir -p .cache && ln -s /path/to/checkout .cache/upstream`; the compiler is then
  `.cache/upstream/rattle/build/rattle`). Upstream's README gives four to six hours and 32 GiB of memory to bootstrap
  it. The compiler that we built from that commit has the sha256
  `f33002fbf311d44a0c1d4df229dbcbed5bdb06e401a992fb12f615fdc35747e0`.
- Bazelisk as `bazel` (the version is pinned in `.bazelversion`), x86-64 Linux with AVX2, and room for the proofs: the
  first proved build checks the library proofs of upstream's `std` and takes minutes, up to 14 GiB of memory and
  about 7 GB of disk.
- For the AnTT checks: `antt` built in the same checkout (`.cache/upstream/antt/target/release/antt`), or a command in
  `ANTT_CHECK`.
- Machine-specific Bazel options, such as where the output goes, in a `user.bazelrc` that is not tracked.

Everything at once; a step is skipped if its tool is missing, and then the exit status is 2:

```
check/all.sh
```

Its environment: `ANTT_CHECK` (the `antt check` command), `RATTLE_BUILD` and `RATTLE_TEST` (commands that build and test
a label; the defaults are `bazel build` and `bazel test`), `MODULE` (a prefix such as `@rejoin` when another Bazel workspace
holds this repository as a module), `ALLOW_SKIPS` (1 lets a run with skipped steps exit with 0), `LOG_DIR`.

By step:

```
check/check.sh --no-cache      # the specs, their lemmas, every short history, the stand-ins against upstream
tests/refused/stand_ins.sh     # changed stand-ins, which the comparison has to refuse
tests/refused/specs.sh         # broken definitions, which the check has to refuse
bazel build //:rejoin //examples/...   # the proofs
bazel test //:test             # the tests, which are not proved themselves
tests/refused/code.sh          # broken code, which the proved build has to refuse
```

To read what the library promises, read the clauses in `src/*.rt`, `specs/Semilattice.antt` and the definitions in
`specs/`. `specs/Lemmas/` and `proofs/` need no reading to use it.

## Licence

MIT, see `LICENSE`. The files with an Apache-2.0 header under `check/src/core` and `check/src/std` are parts of Rattle's own
specification files and stay under that licence; its text and Rattle's notice are in `check/LICENSE-rattle` and
`check/NOTICE-rattle`.
