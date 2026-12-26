# rejoin

State that several devices edit offline and merge later: counters, registers, maps, sets, and lists that people reorder. For [Rattle](https://github.com/anthropics/rattle) programs.<br>
Devices that have seen the same edits agree. If a crash cuts the next journal append, you can reopen the last complete save as long as the synced bytes survive.

To use it in your own Rattle project, copy the [complete example](docs/first-use.md) and build it. Before you move to a newer version, read [what can change](docs/guarantees.md#using-another-release).

[![proved build](https://github.com/BackendCat/rejoin/actions/workflows/proved.yml/badge.svg)](https://github.com/BackendCat/rejoin/actions/workflows/proved.yml)
[![Rattle at commit 3237c14](https://img.shields.io/badge/Rattle-3237c14-5cc8b8)](https://github.com/anthropics/rattle/tree/3237c1496bb7566637d2bacf51c67d8c984d4e56)
[![platform: x86-64 Linux](https://img.shields.io/badge/platform-x86--64%20Linux-e9a93c)](#limits)
[![license: MIT](https://img.shields.io/badge/license-MIT-blue)](LICENSE)

Rattle is a Rust-like language whose compiler checks proofs. It is a research preview.

> [!WARNING]
> Give each writer a distinct id. Sharing one can silently lose edits. Save every merge before acknowledging it. An old copy can look current. Files and packets from a `Document` have no checksum. Keep a separate record of the last save and a backup.

## Example

This example simulates a phone and a laptop on one x86-64 Linux computer. Each counts steps offline. If the later file replaced the other, the steps of one would be lost. Merged, both count. In the set example, the phone removes 7 before seeing the laptop add it again. The new 7 stays after the merge.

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

Start in an empty directory on Linux. You need an x86-64-v3 processor, Bash, Git, GCC, Python 3, curl, GNU tar, zstd, [Bazelisk](https://bazel.build/install/bazelisk) as `bazel`, and Rattle at commit `3237c1496bb7566637d2bacf51c67d8c984d4e56`. These lines fetch it [already built](https://github.com/BackendCat/rattle-prebuilt), unofficially, and run the example:

```sh
curl -fL https://github.com/BackendCat/rejoin/archive/refs/tags/v1.0.0.tar.gz | tar -xz &&
  cd rejoin-1.0.0 && mkdir -p .cache/upstream &&
  curl -fL https://github.com/BackendCat/rattle-prebuilt/releases/download/rattle-3237c1496/rattle-3237c1496-linux-x86_64.tar.zst |
  tar --zstd -xC .cache/upstream &&
  bazel run //examples/hello
```

The first run also checks Rattle's library: 6 minutes in a test, and up to 14 GiB of memory. [Building Rattle yourself](https://github.com/anthropics/rattle/blob/3237c1496bb7566637d2bacf51c67d8c984d4e56/rattle/README.md#building-from-source) takes hours.

Then set up [a program of your own](docs/api.md#a-program-of-your-own): six short files.

## Which one you need

| Your program | Use |
|---|---|
| keeps a file on each device and can send its whole state | `Document<S>`. It requires a save confirmation before sending and checks the document id, generation and schema |
| sends small changes, or stores bytes in its own way | `Replica<S>`, as above. [Seven rules](docs/guarantees.md#your-part) are then yours |

`S` is one of these, or a pair such as `(LwwRegister<String>, List<String>)`:

| State | Of two edits at once |
|---|---|
| `GCounter`, `PnCounter` | both count |
| `LwwRegister<T>`, `LwwMap<K, V>` | the higher timestamp wins for each key. A slow clock can lose the last human edit without warning |
| `OrSet<T>` | an add beats a removal that didn't know of it |
| `List<T>` | both lines stay, a moved one stands once, a removal is final |

## A note with a title, lines and tags

The example stores all three parts in one file and saves them together ([`examples/notes`](examples/notes/src/main.rt)):

<!-- example: examples/notes/src/main.rt 153-158 -->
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

`finish()` gives the bytes of the new file, and a `Pending`. Write and sync a temporary file in the same folder, rename it over the old file and sync the folder. Only then call `saved()` to get the document back. Send `packet()` after that. The others `receive` it and save too.

The example treats every folder as a copy of the same document. Exchange packets only between trusted copies of one note. Use different document ids for unrelated notes.

Use a private folder. Even showing a note replaces the file. `send` refuses its own store files but can overwrite another note. Choose a new packet path outside all note folders.

`notes FOLDER repair [PACKET]` refuses a missing note. Use `receive FILE` to start from a packet. For `Damaged`, repair saves `note.damaged` first. Move a previous copy aside. For `Cut`, even showing the note drops the short tail. If damage is possible, copy the journal before opening it.

For long notes, a [journal](docs/api.md#appending-saves) appends 300 bytes for a new line among 5,000, in place of 675 KB.

## Guarantees

Proved under the [storage and delivery assumptions](docs/guarantees.md):

- Devices that have seen the same edits are equal.
- Merging every current device state covers all saved edits. A later edit can still hide an earlier one.
- A `Document` rejects packets for another document, generation or schema without changing state.
- After one complete save, a nonempty partial append returns `Cut` with the previous file. If the entire append is missing there is no warning.
- With sufficient resources, every library call returns without panic if your own types do too.

Tests also check that a rejected packet with a complete foreign label reports that label.

[All promises, and what holds each](docs/guarantees.md)

## Limits

- Give a `Document` a fresh writer id at each start. Reserve ids [outside restored files](docs/stable.md). Random ids can collide. After a restore or a fork, give a `Replica` a fresh id too. Never run two writers on one file.
- Retry by merging the same state. Performing the edit again can count it twice. Keep the whole state, including deletion marks. A change alone can look like a complete state.
- The caller writes the file. The library trusts `saved()`. Nor can it tell that a file is an [old copy](docs/api.md#an-old-copy-of-the-file).
- Sync the file and, after replacement, its folder before showing "saved".
- A document file or packet has no checksum. One changed bit can turn 5 into 4 and spread to every device. Keep an independent record and a backup. Trust only known senders.
- `now` needs one unit everywhere: milliseconds always beat seconds.
- The state keeps records of removed lines, used keys and old ids. [Sizes](docs/api.md#how-large-a-list-can-be).
- No text type for typing together: take Yjs, Automerge or Loro for that.
- Only x86-64 Linux. Out of memory aborts.
- Rattle's compiler is [not verified](https://github.com/anthropics/rattle/blob/3237c1496bb7566637d2bacf51c67d8c984d4e56/rattle/docs/THREAT_MODEL.md).

## Documentation

- [What stays compatible in 1.x](docs/stable.md)
- [`docs/api.md`](docs/api.md): every call, saving, upgrading, your own types
- [`docs/guarantees.md`](docs/guarantees.md): promises, and your part
- [`docs/verification.md`](docs/verification.md): theorems and checks
- [CHANGELOG](CHANGELOG.md), [CONTRIBUTING](CONTRIBUTING.md), [SECURITY](SECURITY.md)

## License

MIT, see [LICENSE](LICENSE). `check/src/core` and `check/src/std` come from Rattle under Apache-2.0: [`check/LICENSE-rattle`](check/LICENSE-rattle).

AI agents (Claude and Codex) wrote the code, the proofs and the texts. [docs/guarantees.md](docs/guarantees.md) says what is proved, what is tested and what is trusted.
