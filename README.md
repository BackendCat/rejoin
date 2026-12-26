# rejoin

State that several devices edit offline and merge later: counters, registers, maps, sets, and lists that people reorder. For [Rattle](https://github.com/anthropics/rattle) programs.<br>
Proved: devices that have seen the same edits hold the same state, and what a device saved survives a crash.

[![proved build](https://github.com/BackendCat/rejoin/actions/workflows/proved.yml/badge.svg)](https://github.com/BackendCat/rejoin/actions/workflows/proved.yml)
[![Rattle at commit 3237c14](https://img.shields.io/badge/Rattle-3237c14-5cc8b8)](https://github.com/anthropics/rattle/tree/3237c1496bb7566637d2bacf51c67d8c984d4e56)
[![platform: x86-64 Linux](https://img.shields.io/badge/platform-x86--64%20Linux-e9a93c)](#limits)
[![license: MIT](https://img.shields.io/badge/license-MIT-blue)](LICENSE)

Rattle is a Rust-like language whose compiler checks proofs. It is a research preview.

## Example

A phone and a laptop count, and one of them removes a 7 that the other adds again:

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

<!-- example: examples/hello/expected.txt 1-2 -->
```text
steps: 12 and 12
7 is in the set: true
```

## Install

You need an x86-64-v3 processor, [Bazelisk](https://bazel.build/install/bazelisk) as `bazel`, and Rattle at commit `3237c1496bb7566637d2bacf51c67d8c984d4e56`: [already built](https://github.com/BackendCat/rattle-prebuilt), unofficially, or [built by you](https://github.com/anthropics/rattle/blob/3237c1496bb7566637d2bacf51c67d8c984d4e56/rattle/README.md#building-from-source) in some hours.

Make a folder with six files: `.bazelversion` and `.bazelrc` from this repository, the example as `src/main.rt`, and these three.

`MODULE.bazel`:

```starlark
bazel_dep(name = "rejoin")
git_override(
    module_name = "rejoin",
    remote = "https://github.com/BackendCat/rejoin.git",
    tag = "v0.5.0",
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

`proofs/Lib.antt`, without which the build refuses even `x + 1`:

```antt
from RattleGenerated.Prelude use ThisTarget
mod proofs ⦃this_target : ThisTarget⦄ where
pub from Rattle.rejoin.specs.Lemmas.Auto use with_states as default_tactic
```

`bazel run //:program` proves, compiles and runs it. The first run also checks Rattle's library: minutes, up to 14 GiB.

## Which one you need

| Your program | Use |
|---|---|
| keeps a file on each device and can send its whole state | `Document<S>`. It makes you save before you send, and refuses what belongs elsewhere |
| sends small changes, or stores bytes in its own way | `Replica<S>`, as above. [Seven rules](docs/guarantees.md#your-part) are then yours |

`S` is one of these, or a pair such as `(LwwRegister<String>, List<String>)`:

| State | Of two edits at once |
|---|---|
| `GCounter`, `PnCounter` | both count |
| `LwwRegister<T>`, `LwwMap<K, V>` | the later write stays, for each key. The other one is gone, and nobody is told |
| `OrSet<T>` | an add beats a removal that didn't know of it |
| `List<T>` | both lines stay, a moved one stands once, a removal is final |

## A note with a title, lines and tags

One file, and one save for edits that belong together ([`examples/notes`](examples/notes/src/main.rt)):

<!-- example: examples/notes/src/main.rt 138-143 -->
```rust
        let Ok(draft) = self.note.draft().left().write(String::from(title), now()) else { return Err(Trouble::Edit) };
        let lines = draft.up().right().left();
        let end = lines.view().len();
        let Ok(lines) = lines.insert(end, String::from(line)) else { return Err(Trouble::Edit) };
        let Ok(tags) = lines.up().right().add(String::from(tag)) else { return Err(Trouble::Edit) };
        self.store.append(self.journal, tags.up().up().finish())
```

> [!WARNING]
> Each part merges by its own rule. If two people rewrite the note at once, it ends with one title and the lines of both. Put what must win together into one value: `LwwRegister<(String, String)>`.

`finish()` gives the bytes of the new file, and a `Pending`. Replace the file, sync it, and call `saved()`: only that gives the document back. Then send `packet()`; the others `receive` it, and save too.

For long notes, a [journal](docs/api.md#appending-saves) appends 300 bytes for a new line among 5,000, in place of 675 KB.

## Guarantees

Proved in every build, for any number of devices, orders, repeats and crashes:

- Devices that have seen the same edits are equal.
- Whoever takes in the packets of all devices has every edit that was saved.
- A `Document` changes nothing for a packet of another document or version, and says which.
- What was written reads back. A journal that is cut in its last append gives the file before it.
- Every call returns, and none panics, if your own types do the same.

[All promises, and what holds each](docs/guarantees.md)

## Limits

- Each start of a program needs a new id: 64 random bits, not the time. Devices that share one lose edits without an error.
- The library does no IO, so `saved()` takes your word. Nor can it tell that a file is an [old copy](docs/api.md#an-old-copy-of-the-file).
- Packets are not signed. Take them only from devices that you trust.
- `now` needs one unit everywhere: milliseconds always beat seconds.
- Removed lines, used keys and old ids leave marks for ever. [Sizes](docs/api.md#how-large-a-list-can-be).
- No text type for typing together: take Yjs, Automerge or Loro for that.
- Only x86-64 Linux. Out of memory aborts.
- Rattle's compiler is [not verified](https://github.com/anthropics/rattle/blob/3237c1496bb7566637d2bacf51c67d8c984d4e56/rattle/docs/THREAT_MODEL.md).

## Documentation

- [`docs/api.md`](docs/api.md): every call, saving, upgrading, your own types
- [`docs/guarantees.md`](docs/guarantees.md): promises, and your part
- [`docs/verification.md`](docs/verification.md): theorems and checks
- [CHANGELOG](CHANGELOG.md), [CONTRIBUTING](CONTRIBUTING.md), [SECURITY](SECURITY.md)

## License

MIT, see [LICENSE](LICENSE). `check/src/core` and `check/src/std` come from Rattle under Apache-2.0: [`check/LICENSE-rattle`](check/LICENSE-rattle).
