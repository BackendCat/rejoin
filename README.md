# rejoin

Counters, last-writer-wins registers and maps, sets, and lists that several people reorder, for [Rattle](https://github.com/anthropics/rattle) programs, where each site edits its own copy and merges the others. Sites that start alike and see the same updates are proved to hold the same state, and a state that you save is proved to read back.

[![proved build](https://github.com/BackendCat/rejoin/actions/workflows/proved.yml/badge.svg)](https://github.com/BackendCat/rejoin/actions/workflows/proved.yml)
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
    tag = "v0.3.0",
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

A merge keeps the larger count of each site (`GCounter`, `PnCounter`), the later write (`LwwRegister<T>`, and for each key `LwwMap<K, V>`), each add that the other side has not seen (`OrSet<T>`), or each item, in the place where it was put last (`List<T>`).

`T`, `K` and `V` are `u8` to `u64`, `i64`, `bool`, `char`, `String`, pairs of these or a type of your own. Edits go through `Replica::claim(id, state)`, which has `merge(&other_state)`, `state()` and `id()`:

| Type | Edit | Read |
|---|---|---|
| `GCounter` | `increment(u64)` | `value() -> u128` |
| `PnCounter` | `increment(u64)`, `decrement(u64)` | `value() -> i128` |
| `LwwRegister<T>` | `write(T, now: u64)` | `value() -> Option<&T>` |
| `LwwMap<K, V>` | `set(K, V, now: u64)`, `remove(K, now: u64)` | `get(&K) -> Option<&V>`, `entries()` |
| `OrSet<T>` | `add(T)`, `remove(&T) -> bool` | `contains(&T)`, `values() -> Vec<&T>` |
| `List<T>` | `insert(usize, T)`, `set(usize, T)`, `move_to(usize, usize)`, `remove(usize)` | `items()`, `get(usize)`, `len()`, `id_at(usize)`, `index_of(Dot)` |

Each edit but `remove` of a set returns a `Result`. If a number no longer fits or an index is out of range, nothing changes. The getters lend, so `.clone()` what you keep. [`docs/api.md`](docs/api.md) has every call, saving and loading, and your own element type.

## Settings on two devices

With `use rejoin::Stored`, every type has `to_bytes()` and `from_bytes(&[u8]) -> Option<Self>`. Use them to:

- **Save** the whole state, `site.state().to_bytes()`. After a restart, a device goes on from it.
- **Send** the change that an edit of a map or a list returns: a small state with that one edit. `change()` on the replica of a counter gives this site's own counts.

Save first, then send. From [`examples/settings`](examples/settings/src/main.rt), where a phone and a laptop share settings:

<!-- example: examples/settings/src/main.rt 75-81 -->
```rust
    /// Saves everything, and then gives the bytes to send, which hold this one write.
    #[unconfined]
    fn set(&mut self, key: &str, value: &str, now: u64) -> Result<Vec<u8>, Trouble> {
        let change = self.site.set(String::from(key), String::from(value), now)?;
        self.save()?;
        Ok(change.to_bytes())
    }
```

A change may arrive late, twice or out of order. It doesn't know the rest, so never restart from one. A new device gets a whole state first, and a later whole state brings what was in lost changes.

The other device reads both with `from_bytes`, which gives `None` for a message that was cut short, and merges them. `changed_by` lists the keys that will read differently, so call it before `merge`. Merge also if it lists none.

The first byte is the number of the format, and a format never changes under its number: [`docs/format.md`](docs/format.md). The bytes have no checksum, aren't encrypted, and don't say what `K` and `V` are: read them as the type that wrote them.

## A list that two people edit

Both have apples, milk and bread. One of them is in the shop without a signal ([`examples/shopping`](examples/shopping/src/main.rt)):

<!-- example: examples/shopping/src/main.rt 42-50 -->
```rust
    let from_home = [
        home.insert(2, String::from("eggs"))?,
        home.move_to(0, 3)?,
    ];
    let from_shop = [
        shop.move_to(0, 1)?,
        shop.remove(0)?,
        shop.set(1, String::from("rye bread"))?,
    ];
```

After merging each other's changes, both hold eggs, rye bread and apples, the apples once. `items()` gives each `id` and `value`. As with settings, save the state and the waiting changes before you send, and now and then send a whole state. Join waiting changes with `merge`: together they are smaller. [Times and sizes](docs/api.md#how-large-a-list-can-be).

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

- Sites that started alike and have seen the same updates hold equal states, whatever the order, the repeats and the route.
- Merging is commutative, associative and idempotent for every type.
- Two sites with different ids that count on from one state lose no increment.
- After an `add` that returned `Ok`, a set holds that value and what it held before. After `remove`, it holds the rest.
- If each site has its own id, an add that the removing site had not seen survives the merge. A state that it had already merged cannot bring the value back.
- `from_bytes` gives back the state that `to_bytes` was given. It accepts nothing but the exact bytes of the state that it returns, and that state is valid to merge.
- After an edit of a list that returned `Ok`, it reads as the old one with just that edit. An item is shown once, whoever moved it, and one whose removal has arrived is gone for good. The places that two sites give out in one gap don't mix, [if neither builds on what others put there](docs/api.md#lists).
- `changed_by` lists exactly the keys whose value a merge changes, each once.
- A map after a `set` or `remove` that returned `Ok` is the map before, merged with the change.
- Every call returns, and none panics, as long as the code of your own types does the same.

Tests compare every type with a log of the updates. Details: [`docs/verification.md`](docs/verification.md).

## Limits

- Every site needs an id of its own. Sites that share one still converge, but can lose increments, adds and items. So can a site restored from an old backup: come back under a new id, and merge a whole state from another site before you edit.
- A site whose clock is far ahead wins over writes that have not seen its own, until their clocks pass it. Check `newest_time()` of a received map against your clock before you merge.
- A map keeps one entry for each key ever used, also after `remove`.
- Both ends have to be Rattle programs, or read `docs/format.md`.
- Registers and sets have no small change, only their whole state. Counters and sets keep every site's id for ever.
- A hostile peer can empty your set or list. Networking is yours.
- A list keeps a mark for each removed item. 5,000 items took 0.7 MB on disk.
- There is no text type. A type of your own needs a proof about its order.
- Running out of memory aborts the program.
- The Rattle compiler is not itself verified; its [threat model](https://github.com/anthropics/rattle/blob/3237c1496bb7566637d2bacf51c67d8c984d4e56/rattle/docs/THREAT_MODEL.md) lists what you trust.

## Documentation

- [`docs/api.md`](docs/api.md): every call with its types, saving and loading, your own element type
- [`docs/format.md`](docs/format.md): the bytes of each type, with examples
- [`docs/verification.md`](docs/verification.md): every theorem, trusted base, checks and how to repeat them
- [CHANGELOG](CHANGELOG.md), [CONTRIBUTING](CONTRIBUTING.md), [SECURITY](SECURITY.md)

## License

MIT, see [LICENSE](LICENSE). The files under `check/src/core` and `check/src/std` come from Rattle under Apache-2.0: [`check/LICENSE-rattle`](check/LICENSE-rattle).
