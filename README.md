# rejoin

Counters, last-writer-wins registers and maps, and an observed-remove set for [Rattle](https://github.com/anthropics/rattle) programs, where each site edits its own copy and merges the others. Sites that have seen the same updates are proved to hold the same state, and a state that you save is proved to read back.

[![Rattle at commit 3237c14](https://img.shields.io/badge/Rattle-3237c14-5cc8b8)](https://github.com/anthropics/rattle/tree/3237c1496bb7566637d2bacf51c67d8c984d4e56)
[![platform: x86-64 Linux](https://img.shields.io/badge/platform-x86--64%20Linux-e9a93c)](#limits)
[![license: MIT](https://img.shields.io/badge/license-MIT-blue)](LICENSE)

Rattle is a Rust-like language whose compiler checks proofs about the code. It is a research preview.

## Example

A phone and a laptop count and hear from each other twice, so nothing counts twice. The phone removes a value while the laptop adds it again, so the add survives:

<!-- example: examples/hello/src/main.rt 1-38 -->
```rust
#![targets("x86_64-linux")]

use rejoin::{GCounter, OrSet, Overflow, Replica};

fn sync(phone: &mut Replica<GCounter>, laptop: &mut Replica<GCounter>) {
    phone.merge(laptop.state());
    laptop.merge(phone.state());
}

fn steps() -> Result<(u128, u128), Overflow> {
    let mut phone = Replica::claim(1, GCounter::new());
    let mut laptop = Replica::claim(2, GCounter::new());
    phone.increment(5)?;
    laptop.increment(7)?;
    sync(&mut phone, &mut laptop);
    sync(&mut phone, &mut laptop);
    Ok((phone.state().value(), laptop.state().value()))
}

fn seven_is_kept() -> Result<bool, Overflow> {
    let mut phone = Replica::claim(1, OrSet::new());
    phone.add(7u64)?;
    let mut laptop = Replica::claim(2, phone.state().clone());
    phone.remove(&7);
    laptop.add(7)?;
    phone.merge(laptop.state());
    Ok(phone.state().contains(&7))
}

#[unconfined] // allows printing
fn main() {
    if let Ok((phone, laptop)) = steps() {
        println!("steps: {phone} and {laptop}");
    }
    if let Ok(kept) = seven_is_kept() {
        println!("7 is in the set: {kept}");
    }
}
```

It prints:

<!-- example: examples/hello/expected.txt 1-2 -->
```text
steps: 12 and 12
7 is in the set: true
```

## Install

You need Rattle at commit `3237c1496bb7566637d2bacf51c67d8c984d4e56`, a processor with AVX2, and [Bazelisk](https://bazel.build/install/bazelisk) as `bazel`. [rattle-prebuilt](https://github.com/BackendCat/rattle-prebuilt) has that Rattle already built, unofficially. [Building it yourself](https://github.com/anthropics/rattle/blob/3237c1496bb7566637d2bacf51c67d8c984d4e56/rattle/README.md#building-from-source) takes hours.

Then make a folder with five files. `.bazelversion` and `.bazelrc` are copies of this repository's, and `src/main.rt` is the example above. `MODULE.bazel`:

```starlark
bazel_dep(name = "rejoin")
git_override(
    module_name = "rejoin",
    remote = "https://github.com/BackendCat/rejoin.git",
    tag = "v0.2.0",
)

bazel_dep(name = "rattle")
local_path_override(
    module_name = "rattle",
    # the rattle/ folder in the checkout
    path = "/path/to/rattle/rattle",
)
```

`BUILD.bazel`:

```starlark
load("@rattle//bazel:rules.bzl", "rattle_binary")

rattle_binary(
    name = "program",
    deps = [
        "@rejoin//:rejoin",
        "@rattle//library/std",
    ],
)
```

`bazel run //:program` proves, compiles and runs it. The first run also checks Rattle's library: minutes, up to 14 GiB.

## Library

A merge keeps the larger count of each site (`GCounter`, `PnCounter`), the later write (`LwwRegister<T>`, and for each key `LwwMap<K, V>`), or each add that the other side has not seen (`OrSet<T>`).

`T`, `K` and `V` are `u8` to `u64`, `i64`, `bool`, `char`, `String`, pairs of these or a type of your own. Edits go through `Replica::claim(id, state)`, which has `merge(&other_state)`, `state()` and `id()`:

| Type | Edit | Read |
|---|---|---|
| `GCounter` | `increment(u64)` | `value() -> u128` |
| `PnCounter` | `increment(u64)`, `decrement(u64)` | `value() -> i128` |
| `LwwRegister<T>` | `write(T, now: u64)` | `value() -> Option<&T>` |
| `LwwMap<K, V>` | `set(K, V, now: u64)`, `remove(K, now: u64)` | `get(&K) -> Option<&V>`, `entries()` |
| `OrSet<T>` | `add(T)`, `remove(&T) -> bool` | `contains(&T)`, `values() -> Vec<&T>` |

Each edit but `remove` of a set returns a `Result` with `Overflow`: a number that no longer fits changes nothing. The getters lend and the `from_*` calls take ownership, so `.clone()` what you read. [`docs/api.md`](docs/api.md) has every call, saving and loading, and your own element type.

## Settings on two devices

An edit of a map returns the change, a small state with that one write. Send it instead of the whole map. It may arrive late, twice or out of order. If it gets lost, the next whole state brings it. `change()` on the replica of a counter gives this site's own counts in the same way.

`to_bytes()` and `from_bytes(&[u8]) -> Option<Self>` turn every type into bytes for a file or a message. From [`examples/settings`](examples/settings/src/main.rt), where a laptop comes back from its file and hears from a phone:

<!-- example: examples/settings/src/main.rt 56-70 -->
```rust
fn receive(site: &mut Replica<Settings>, bytes: &[u8]) {
    let Some(change) = Settings::from_bytes(bytes) else {
        println!("  refused {} bytes", bytes.len());
        return;
    };
    // A clock that is far ahead would win over every later write of the others, so a real program checks
    // `change.newest_time()` against its own clock here.
    for key in site.state().changed_by(&change) {
        match change.get(key) {
            Some(value) => println!("  {key} is now {value}"),
            None => println!("  {key} is gone"),
        }
    }
    site.merge(&change);
}
```

It prints, first for a removal and a new value, then for a message without its last byte:

<!-- example: examples/settings/expected.txt 2-5 -->
```text
  beta is gone
  theme is now dark
a message that lost its last byte:
  refused 50 bytes
```

`changed_by` lists the keys that will read differently, so call it before `merge`. The bytes are described in [`docs/format.md`](docs/format.md), and later versions will read them. They have no checksum, aren't encrypted, and don't say what `K` and `V` are: read them as the type that wrote them.

## Prove your own function

To prove something about code that merges, add `proofs/Lib.antt`:

```antt
from RattleGenerated.Prelude use ThisTarget
mod proofs ⦃this_target : ThisTarget⦄ where
pub from Rattle.rejoin.specs.Lemmas.Auto use with_states as default_tactic
```

Then a function that merges both ways can promise that both states are equal, and the build proves it for each type here, where plain `auto` stops at open goals ([`examples/agree`](examples/agree/src/lib.rt)). Name specs `Rattle.rejoin.specs`, not `specs`.

## Guarantees

The compiler proves the following in every proved build:

- Sites that have seen the same updates hold equal states, whatever the order, the repeats and the route.
- Merging is commutative, associative and idempotent for every type here.
- Two sites with different ids that count on from one state lose no increment.
- After `add`, a set holds that value and what it held before. After `remove`, it holds what it held before but that value.
- An add that the removing site had not seen survives the merge. A state that it had already merged cannot bring the value back.
- `from_bytes` gives back the state that `to_bytes` was given. It accepts nothing but the exact bytes of the state that it returns, so input that is cut short or goes on is refused, and whatever it accepts is a valid state to merge.
- `changed_by` lists exactly the keys whose value a merge changes, each once.
- A map after `set` or `remove` is the map before, merged with the change. The `change()` of a counter brings another site all that this one has counted.
- Every call returns, and none panics.

Tests compare counters, registers, sets and maps with a log of the updates. Details: [`docs/verification.md`](docs/verification.md).

## Limits

- Every site needs an id of its own. Sites that share one still converge, but can lose increments and adds. So can a site restored from an old backup: save a state before you send it, or come back under a new id.
- A site whose clock is far ahead wins over writes that have not seen its own, until their clocks pass it. Check `newest_time()` of a received map against your clock before you merge.
- A map keeps one entry for each key ever used, also after `remove`.
- Both ends have to be Rattle programs, or read `docs/format.md`.
- Registers and sets have no small change to send, only their whole state. Counters and sets keep every site's id for ever.
- A hostile peer can send a state that empties your set. Networking is yours.
- There are no lists or text. A type of your own needs a proof about its order.
- Running out of memory aborts the program.
- The Rattle compiler is not itself verified; its [threat model](https://github.com/anthropics/rattle/blob/3237c1496bb7566637d2bacf51c67d8c984d4e56/rattle/docs/THREAT_MODEL.md) lists what you trust.

## Documentation

- [`docs/api.md`](docs/api.md): every call with its types, saving and loading, your own element type
- [`docs/format.md`](docs/format.md): the bytes of each type, with an example
- [`docs/verification.md`](docs/verification.md): every theorem, trusted base, checks and how to repeat them
- [CHANGELOG](CHANGELOG.md), [CONTRIBUTING](CONTRIBUTING.md), [SECURITY](SECURITY.md)

## License

MIT, see [LICENSE](LICENSE). The files under `check/src/core` and `check/src/std` come from Rattle under Apache-2.0: [`check/LICENSE-rattle`](check/LICENSE-rattle).
