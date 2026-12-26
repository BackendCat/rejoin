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

You need Rattle at commit `3237c1496bb7566637d2bacf51c67d8c984d4e56`, an x86-64-v3 processor, and [Bazelisk](https://bazel.build/install/bazelisk) as `bazel`. [rattle-prebuilt](https://github.com/BackendCat/rattle-prebuilt) has that Rattle already built, unofficially. [Building it yourself](https://github.com/anthropics/rattle/blob/3237c1496bb7566637d2bacf51c67d8c984d4e56/rattle/README.md#building-from-source) takes hours.

Make a folder with six files. `.bazelversion` and `.bazelrc` are copies of this repository's, and `src/main.rt` is the example above. `proofs/Lib.antt` has [three lines](#prove-your-own-function), without which the build refuses even `x + 1`. `MODULE.bazel`:

```starlark
bazel_dep(name = "rejoin")
git_override(
    module_name = "rejoin",
    remote = "https://github.com/BackendCat/rejoin.git",
    tag = "v0.3.2",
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
| `LwwMap<K, V>` | `set(K, V, now: u64)`, `remove(K, now: u64)` | `get(&K) -> Option<&V>`, `entries()`, `newest_time()` |
| `OrSet<T>` | `add(T)`, `remove(&T) -> bool` | `contains(&T)`, `values() -> Vec<&T>` |
| `List<T>` | `insert(usize, T)`, `set(usize, T)`, `move_to(usize, usize)`, `remove(usize)` | `items()`, `get(usize)`, `len()`, `id_at(usize)`, `index_of(Dot)`, `newest()` |

Each edit but `remove` of a set returns a `Result`. If a number no longer fits or an index is out of range, nothing changes. The getters lend, so `.clone()` what you keep.

## Settings on two devices

With `use rejoin::Stored`, every type has `to_bytes()` and `from_bytes(&[u8]) -> Option<Self>`.

- **Save** the whole state, `site.state().to_bytes()`, after each edit and each merge. After a restart, a device goes on from it.
- **Send** the change that an edit of a map or a list returns: a small state with that one edit. `change()` on the replica of a counter gives this site's own counts.

Follow the [commit and recovery rule](docs/guarantees.md#commit-and-recovery). Save first, then send. From [`examples/settings`](examples/settings/src/main.rt):

<!-- example: examples/settings/src/main.rt 100-106 -->
```rust
    /// Saves everything, and then gives the bytes to send, which hold this one write.
    #[unconfined]
    fn set(&mut self, key: &str, value: &str, now: u64) -> Result<Vec<u8>, Trouble> {
        let change = self.site.set(String::from(key), String::from(value), now)?;
        self.save()?;
        Ok(change.to_bytes())
    }
```

A change may arrive late, twice or out of order. It doesn't know the rest, so never restart from one. Send a whole state to a new device, after each start, and now and then: it brings what was in lost changes, if its site has seen them.

The other device reads both with `from_bytes`, which gives `None` for a message that was cut short, and merges them. `changed_by` lists the keys that will read differently, so call it before `merge`. Merge and save also if it lists none: a removal can arrive before its write.

Don't `set` a default, or a field that nobody changed: the later time wins, so a new device would replace everybody's settings. Show the default where `get` gives `None`.

A file can't tell that it is an old copy. If it comes from a backup, a disk image, a synced folder or another device, claim a new id, and merge another device's whole state before the first edit. Otherwise new edits can vanish. In a map a new id at each start costs nothing, [in other types it does](docs/api.md#after-a-restart-or-a-restore). [What else your program has to do](docs/guarantees.md#your-part).

The bytes have no checksum, aren't encrypted, and don't say what `K` and `V` are: read them as the type that wrote them. The first byte is the number of the [format](docs/format.md), and none changes under its number.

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

After merging each other's changes, both hold eggs, rye bread and apples, the apples once. Save the state and the waiting changes before you send. Join waiting changes with `merge`: together they are smaller. [Times and sizes](docs/api.md#how-large-a-list-can-be).

## Prove your own function

The `proofs/Lib.antt` of your program:

```antt
from RattleGenerated.Prelude use ThisTarget
mod proofs ⦃this_target : ThisTarget⦄ where
pub from Rattle.rejoin.specs.Lemmas.Auto use with_states as default_tactic
```

The build then proves that a function that merges both ways leaves equal states ([`examples/agree`](examples/agree/src/lib.rt)).

## Guarantees

The compiler proves the following in every proved build:

- Sites that started alike and have seen the same updates hold equal states, whatever the order, the repeats and the route.
- Merging commutes, associates and is idempotent.
- Each committed edit and receipt stays covered through every later step under the [recovery rule](docs/guarantees.md#commit-and-recovery).
- From empty, counters count each covered increment or decrement once. Displayed values in registers, maps, sets and lists have sources in actual edits.
- After an `add` that returned `Ok`, a set holds that value and what it held before. After `remove`, it holds the rest.
- If each site has its own id, an add that the removing site had not seen survives the merge. A state that it had already merged cannot bring the value back.
- `from_bytes` gives back the state that `to_bytes` was given. It accepts nothing but the exact bytes of the state that it returns, and that state is valid to merge.
- An item of a list is shown once, whoever moved it. One whose removal has arrived never comes back. The places that two sites give out in one gap don't mix, [if neither builds on what others put there](docs/api.md#lists).
- Every call returns, and none panics, as long as the code of your own types does the same.

**[All promises](docs/guarantees.md)**, what holds each, and what we do not promise.

## Limits

- Every site needs an id of its own: 64 random bits from the system, saved beside the state or drawn anew at each start. Sites that share one lose increments, adds and items without an error.
- Of two writes at once the one with the greater time stays, and nothing tells of the other. `now` needs one unit on all sites and in all versions of your program: milliseconds win over seconds for good. A clock far ahead wins until the others pass it.
- States are not signed. A hostile peer, or one flipped bit, can raise a count, empty your set, map or list, make coming edits of others vanish, or end yours for good, and it spreads. [Compare before you merge](docs/api.md#before-you-merge-what-somebody-sent).
- A list keeps a mark for each removed item, and can grow by moves alone: three items took 330 KB after 10,000 moves, and so did the next change. Don't rebuild it from its items: [a late message can delete a new one](docs/api.md#starting-afresh).
- A map keeps an entry for each key ever used.
- Registers and sets have only their whole state to send. Counters and sets keep every site's id for ever.
- There is no text type.
- Only x86-64 Linux, no phones.
- Running out of memory aborts the program.
- The Rattle compiler is not itself verified; its [threat model](https://github.com/anthropics/rattle/blob/3237c1496bb7566637d2bacf51c67d8c984d4e56/rattle/docs/THREAT_MODEL.md) lists what you trust.

## Documentation

- [`docs/api.md`](docs/api.md): every call, saving, your own types
- [`docs/verification.md`](docs/verification.md): every theorem, trusted base, checks
- [CHANGELOG](CHANGELOG.md), [CONTRIBUTING](CONTRIBUTING.md), [SECURITY](SECURITY.md)

## License

MIT, see [LICENSE](LICENSE). The files under `check/src/core` and `check/src/std` come from Rattle under Apache-2.0: [`check/LICENSE-rattle`](check/LICENSE-rattle).
