# rejoin

Counters, last-writer-wins registers and maps, sets, and lists that several people reorder, for [Rattle](https://github.com/anthropics/rattle) programs, where each site edits its own copy and merges the others. Sites that start alike and see the same updates are proved to hold the same state, and a state that you save is proved to read back.

[![proved build](https://github.com/BackendCat/rejoin/actions/workflows/proved.yml/badge.svg)](https://github.com/BackendCat/rejoin/actions/workflows/proved.yml)
[![Rattle at commit 3237c14](https://img.shields.io/badge/Rattle-3237c14-5cc8b8)](https://github.com/anthropics/rattle/tree/3237c1496bb7566637d2bacf51c67d8c984d4e56)
[![platform: x86-64 Linux](https://img.shields.io/badge/platform-x86--64%20Linux-e9a93c)](#limits)
[![license: MIT](https://img.shields.io/badge/license-MIT-blue)](LICENSE)

Rattle is a Rust-like language whose compiler checks proofs about the code. It is a research preview.

## Example

A phone and a laptop count steps while they are apart. If the later file replaced the other, the steps of one would be lost. Merged, both count, also if the two hear each other twice. And when one removes a 7 that the other has just added again, the 7 stays:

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

This is without files, so with `Replica`. [Which one you need](#which-one-you-need) says when to take `Document`.

## Install

You need Rattle at commit `3237c1496bb7566637d2bacf51c67d8c984d4e56`, an x86-64-v3 processor, and [Bazelisk](https://bazel.build/install/bazelisk) as `bazel`. [rattle-prebuilt](https://github.com/BackendCat/rattle-prebuilt) has that Rattle already built, unofficially. [Building it yourself](https://github.com/anthropics/rattle/blob/3237c1496bb7566637d2bacf51c67d8c984d4e56/rattle/README.md#building-from-source) takes hours.

These lines fetch the prebuilt one and run the example above:

```sh
curl -fL https://github.com/BackendCat/rejoin/archive/refs/tags/v0.4.0.tar.gz | tar -xz &&
  cd rejoin-0.4.0 && mkdir -p .cache/upstream &&
  curl -fL https://github.com/BackendCat/rattle-prebuilt/releases/download/rattle-3237c1496/rattle-3237c1496-linux-x86_64.tar.zst |
  tar --zstd -xC .cache/upstream &&
  bazel run //examples/hello
```

The first run also checks Rattle's library: 6 minutes in a test with empty caches, and up to 14 GiB of memory.

For a program of your own, make a folder with six files. `.bazelversion` and `.bazelrc` are copies of the two in `rejoin-0.4.0`, and `src/main.rt` is the example above. `proofs/Lib.antt` has [three lines](#prove-your-own-function), without which the build refuses even `x + 1`. `MODULE.bazel`:

```starlark
bazel_dep(name = "rejoin")
git_override(
    module_name = "rejoin",
    remote = "https://github.com/BackendCat/rejoin.git",
    tag = "v0.4.0",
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

`bazel run //:program` proves, compiles and runs it.

## Which one you need

| Your program | Use |
|---|---|
| keeps a file on each device, and can send its whole state | [`Document<S>`](#settings-on-two-devices). It makes you save before you send, and refuses what belongs elsewhere |
| sends small changes, or stores the bytes in its own way | `Replica<S>`. [Seven rules](docs/guarantees.md#your-part) are then yours |
| only reads or merges | the state `S`, such as `LwwMap<K, V>` |

All hold the same six types, and the first two have the same edits. In doubt, take `Document`.

## Library

A merge keeps the larger count of each site (`GCounter`, `PnCounter`), the later write (`LwwRegister<T>`, and for each key `LwwMap<K, V>`), each add that the other side has not seen (`OrSet<T>`), or each item, in the place where it was put last (`List<T>`).

`T`, `K` and `V` are `u8` to `u64`, `i64`, `bool`, `char`, `String`, pairs of these or a type of your own. `Replica::claim(id, state)` has these edits, and `merge(&other_state)`, `state()` and `id()`:

| Type | Edit | Read |
|---|---|---|
| `GCounter` | `increment(u64)` | `value() -> u128` |
| `PnCounter` | `increment(u64)`, `decrement(u64)` | `value() -> i128` |
| `LwwRegister<T>` | `write(T, now: u64)` | `value() -> Option<&T>` |
| `LwwMap<K, V>` | `set(K, V, now: u64)`, `remove(K, now: u64)` | `get(&K) -> Option<&V>`, `entries()`, `newest_time()` |
| `OrSet<T>` | `add(T)`, `remove(&T) -> bool` | `contains(&T)`, `values() -> Vec<&T>` |
| `List<T>` | `insert(usize, T)`, `set(usize, T)`, `move_to(usize, usize)`, `remove(usize)` | `items()`, `get(usize)`, `len()`, `id_at(usize)`, `index_of(Dot)`, `newest()` |

Each edit but `remove` of a set returns a `Result`. A `Document` has [the same edits](docs/api.md#edit-a-document). If a number no longer fits or an index is out of range, nothing changes. The getters lend, so `.clone()` what you keep.

## Settings on two devices

All devices agree on three numbers for a [`Document`](docs/api.md#document): document, generation and schema. Each start draws a new id. An edit or a received packet uses the document up, and gives the bytes of the new file and a `Pending`. Once they are saved, `saved()` gives the document back:

<!-- example: examples/settings/src/main.rt 64-74 -->
```rust
    #[unconfined]
    fn save(self, pair: Save<Settings>) -> Result<Device, Trouble> {
        let (bytes, pending) = pair;
        let (folder, name) = (&self.folder, self.name);
        let mut file = File::create(format!("{folder}/{name}.new"))?;
        file.write_all(&bytes)?;
        file.sync_all()?;
        fs::rename(format!("{folder}/{name}.new"), format!("{folder}/{name}"))?;
        File::open(folder)?.sync_all()?;
        Ok(Device { store: self, doc: pending.saved() })
    }
```

Then send `doc.packet()`, and the others call `doc.receive(&packet)`. They save too, also if nothing seems changed. After a crash, open the file and send again ([`examples/settings`](examples/settings/src/main.rt)).

The library does no IO, so `saved()` takes your word. Nor can it tell that a file is an old copy. After a restore, [say so when you open it](docs/api.md#an-old-copy-of-the-file): what others had heard comes back, the rest is gone.

A file of 0.3 [goes over](docs/api.md#from-a-file-of-03) with `Document::adopt`, on one device after the other.

Show a default when `get` gives `None`: writing it could replace a choice on another device. [Your part](docs/guarantees.md#your-part).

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

Merged, both hold eggs, rye bread and apples, once each. Save the state and the waiting changes before you send. [Times and sizes](docs/api.md#how-large-a-list-can-be).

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
- Whoever takes in the packets of all devices has every edit that was saved, also after crashes. If a device is lost, only what no other had heard is missing. That needs an id for each start, and files that were saved.
- A `Document` changes nothing for a packet or file whose label names another document, generation or schema, and says which.
- Counters that start empty count each increment and decrement once. What a register, map, set or list shows comes from somebody's edit.
- If each site has its own id, an add that the removing site had not seen survives the merge. A state that it had already merged cannot bring the value back.
- `from_bytes` gives back the state that `to_bytes` was given. It accepts nothing but the exact bytes of the state that it returns, and that state is valid to merge.
- An item of a list is shown once, whoever moved it. One whose removal has arrived never comes back. The places that two sites give out in one gap don't mix, [if neither builds on what others put there](docs/api.md#lists).
- Every call returns, and none panics, as long as the code of your own types does the same.

**[All promises](docs/guarantees.md)**, what holds each, and what we do not promise.

## Limits

- Every site needs an id of its own: 64 random bits from the system, not the time. Sites that share one lose increments, adds and items without an error.
- Of two writes at once the one with the greater time stays, and nothing tells of the other. `now` needs one unit on all sites and in all versions of your program: milliseconds win over seconds for good. A `Document` doesn't notice, unless you [change the schema number](docs/api.md#a-new-version-of-your-program) with the unit.
- States are not signed, nor is the label of a `Document`: whoever can write a packet can give it yours. A hostile peer, or one flipped bit, can raise a count, empty your set, map or list, make coming edits of others vanish, or end yours for good, and it spreads. [Compare before you merge](docs/api.md#before-you-merge-what-somebody-sent).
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
