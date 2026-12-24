# rejoin

Replicated data types for Rattle: counters, a last-writer-wins register and an observed-remove set. Each site edits its own
copy and merges the states of others as they arrive. Sites that have seen the same updates are proved to hold the same state.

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

## Usage

rejoin is a Bazel module, fetched from GitHub. Rattle itself is a local checkout with its compiler built (see
[Building and testing](#building-and-testing)), and the path names the `rattle/` folder in it. In `MODULE.bazel`:

```python
bazel_dep(name = "rattle")
local_path_override(module_name = "rattle", path = "/path/to/rattle/rattle")

bazel_dep(name = "rejoin")
archive_override(
    module_name = "rejoin",
    strip_prefix = "rejoin-0.1.0",
    urls = ["https://github.com/BackendCat/rejoin/archive/refs/tags/v0.1.0.tar.gz"],
)
```

In `BUILD.bazel`:

```python
load("@rattle//bazel:rules.bzl", "rattle_binary")

rattle_binary(
    name = "program",
    deps = [
        "@rejoin//:rejoin",
        "@rattle//library/std",
    ],
)
```

Copy `.bazelversion` and `.bazelrc` from this repository. The function above goes into `src/main.rt`, with
`use rejoin::{GCounter, Overflow, Replica};` and a `main` that calls it. Rattle's default tactic proves its `ensures` once
`proofs/Lib.antt` turns it on:

```antt
from RattleGenerated.Prelude use ThisTarget
mod proofs ⦃this_target : ThisTarget⦄ where
pub from Rattle.core.specs.Lemmas.Auto use auto as default_tactic
```

`bazel run //:program` proves the program, compiles it and runs it. See [`examples/`](examples) for more.

## API

| Type | A merge keeps |
|---|---|
| `GCounter` | the larger count of each site |
| `PnCounter` | the same, for what was added and for what was taken |
| `LwwRegister<T>` | the later write; the site and then the value break a tie |
| `OrSet<T>` | every add that the other side has not seen, and drops what a removal saw |

A `Replica` pairs a state with the id of its site. Edits go through it, while `merge` also works on a bare state:

| Call | |
|---|---|
| `Replica::claim(id, state)` | starts editing a state as this site |
| `merge(&other)`, `state()` | takes in another site's state; reads this one |
| `increment(by)`, `decrement(by)` | for counters; only `PnCounter` goes down |
| `write(value, now)` | for registers, with this site's clock |
| `add(value)`, `remove(&value)` | for sets |

Read a state with `value()`, `written()` or `contains(&value)`. To store or send one, take it apart with `counts()`, `added()`,
`taken()`, `written()`, `entries()` and `context()`, and rebuild it with `from_counts`, `from_parts` or `from_written`.

## Guarantees

The compiler proves the following in every proved build:

- Sites that have seen the same updates hold equal states, whatever the order, the repeats and the route.
- Merging is commutative, associative and idempotent for every type here.
- When two sites with different ids count on from the same state, their merge has the increments of both.
- After `add`, a set holds that value and what it held before. After `remove`, it holds what it held before but that value.
- An add that the removing site had not seen survives the merge. A state that it had already merged cannot bring the value
  back.
- An update whose number no longer fits returns `Overflow` and changes nothing.
- Every call returns, and none panics.

Over whole histories, tests compare counters and sets with a log of the updates: every history of up to five steps with two
sites and a few values, and random ones with three to five sites. Details and how to re-check: [docs/verification.md](docs/verification.md).

## Limitations

- Every site needs an id of its own. Sites that share one still converge, but can lose increments and adds. So can a site
  restored from an old backup: save a state before you send it, or come back under a new id.
- A site whose clock is ahead wins over the writes of sites that have not seen its write, until their clocks pass it.
- A merge takes a whole state, and counters and sets keep the id of every site for ever.
- A hostile peer can send a state that empties everyone's set. Networking and its security are yours.
- Registers and sets hold `u8`, `u16`, `u32`, `u64` and `String`. Another type needs a proof about its order and its clone.
- Running out of memory or stack aborts the program.
- The proofs rely on Rattle's compiler, a research preview whose front end is not verified.

## Building and testing

The Rattle compiler has to be built from source, at commit `3237c1496bb7566637d2bacf51c67d8c984d4e56` of
https://github.com/anthropics/rattle. That takes three to six hours. Ours has the sha256
`f33002fbf311d44a0c1d4df229dbcbed5bdb06e401a992fb12f615fdc35747e0`. You also need x86-64 Linux with AVX2, Bazelisk, 14 GiB of
memory and 7 GB of disk.

```sh
mkdir -p .cache && ln -s /path/to/rattle .cache/upstream   # the folder that has rattle/ and antt/
bazel build //:rejoin //examples/...
bazel test //:test
check/all.sh                                               # everything, or what your machine has the tools for
```

The first proved build also proves Rattle's library and takes a few minutes.

## License

MIT, see [LICENSE](LICENSE). The files with an Apache-2.0 header under `check/src/core` and `check/src/std` come from Rattle and
stay under that license; see [`check/LICENSE-rattle`](check/LICENSE-rattle) and [`check/NOTICE-rattle`](check/NOTICE-rattle).
