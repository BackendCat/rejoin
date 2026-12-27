# Changelog

## 1.0.1 - Unreleased

The guide explains insert behavior and the conditions behind the timings. The recovery tests check their inputs more closely.

## 1.0.0 - 2026-12-26

The [1.x contract](docs/stable.md) keeps the public calls, types, error cases,
named proof imports and byte formats. Rebuild with the new pin. No migration
is needed from 0.5.1. Tests reopen earlier files and replay packets.

In the 0.5 notes example, sending to the note could destroy the journal.
Repair could report success on a missing note and ignore a supplied packet.
Replace copied examples when upgrading.

Repair stops if the note is missing. Use `receive FILE` to start from a packet.
It also refuses extra arguments. A short tail warning describes the bytes seen. Refusals warn that opening the note can replace its journal.
The notes example requests mode `0600` for new notes, recovery copies and new packets. An existing packet keeps its mode.
Send refuses the current note, lock, staging file and recovery copy as destinations. It refuses dangling links. Use a separate packet file.
Set `umask 077` before returning to 0.5.1 or earlier. Even showing a note replaces the file.
New proofs account for all accepted journal bytes and the prior file at a bad offset or checksum in a correctly framed stream.

## 0.5.1 - 2026-12-26

The notes example stops before replacing a damaged journal if it cannot save a fresh recovery copy.
It syncs the copy and the directory first. The library and the file format stay the same.
Move `note.damaged` aside before going back. The 0.5.0 repair command overwrites it.

## 0.5.0 (2026-12-26)

All calls of 0.4 stay, and so do the bytes of states, files and packets. You need not change anything.

- New: a pair of states is a state, so one Document can hold a title, lines and tags. `Document::draft` edits several parts with one save: after a crash or an exchange all edits of a draft are there, or none.
  Each part still merges by its own rule. `docs/api.md` says what that means for a title and its text.
- New: `journal::Journal` appends what changed to a local file, in place of writing the whole file for each save. Proved: after any number of appends it gives the last file, and if the last one is cut at any
  byte, the file before it. A program begins a new journal at each start.
- `examples/notes` is a note of three parts with a journal and a lock, and repairs a damaged journal with a packet of another device. `tests/crashes.py` stops it at every byte that it writes.
- `docs/api.md` says how to add a part to a program that people use. The README is shorter.
- Fourteen new planted bugs. Four of them are in `tests/refused/tests`, and a test has to find them, since no proof can.

## 0.4.0 (2026-12-26)

All calls of 0.3 and the bytes of the six types stay as they are. If you have a program on `Replica`, you need not change it.

- New: `Document<S>`, one state with its file, for all six types. An edit or a received packet gives the bytes of the new file and a `Pending`, and only `Pending::saved()` gives the document back. So a program can't
  edit or send again before it says that it has saved. The edits have the names that they have on a `Replica`.
- Files and packets of a Document have a label: document, generation, schema and the last writer. What names another document, generation or schema is refused, and `Refused` and `OpenError` say why. The label is
  no signature.
- `Document::adopt` takes over a state that 0.3 saved. A device with 0.4's Document and one that still sends bare states refuse each other until both are updated, and lose nothing by it.
- `Recovery::OldCopy` opens a file from a backup together with a packet of another device.
- Proved for any number of devices and any history of edits, saves, packets, crashes and restarts: whoever takes in the packets of all devices has every edit that was saved, also if a device crashed before it
  sent. If a device is lost or comes back from an old copy, only what no other copy had seen is missing. Counters count each edit once.
- `examples/settings` uses a Document. `docs/api.md` says what to do with a file of 0.3, with an old copy, and when a new version of your program changes its types or the unit of its times.
- Tests play the losses of `src/tests/lifetime.rt` again through a Document, and run devices through random years against a model. Fifteen new planted bugs.

## 0.3.2 (2026-12-26)

- `docs/guarantees.md` said that you can make a new list from the values once all sites have the same. That was wrong: a message that is still on its way can delete a new item, or bring back a
  removed one. `docs/api.md` now says when a new list is safe, and how to start one.
- The documents say to save after each merge too, also if nothing that you show has changed. Before, they only said it of edits, and a removal could be forgotten.
- They say that a file can't tell that it is an old copy, when your program has to assume it, and how it then comes back under a new id.
- `examples/settings` printed what it had received before that was saved, and took a message that it had refused for a success. Both are repaired. At its end, the laptop comes back from a backup.
- `examples/settings` had fixed ids, and said that a program has to keep them. Now it draws a new one at each start, so an old or copied file brings back none. It locks its file against a second start, and a
  crash in the first start no longer leaves an empty file that it can neither open nor replace.
- The documents say what a new id at each start costs, that a write to an old copy of a map can lose under a new id too if you don't merge first, and that a new device which sets its defaults replaces what
  the others chose.
- The comment at `List::newest()` said that each edit takes a number. A removal takes none, so the number doesn't tell whether a message arrived.
- `docs/guarantees.md` said that bytes of a wrong type always give `None`. A map of `u64` that is read as one of `i64` is accepted.
- README's recipe for a new project left out `proofs/Lib.antt`. Without it, the build refused a program at its first `x + 1`.
- Eleven new tests in `src/tests/lifetime.rt` show what goes wrong if a program does otherwise. Tests also read what 0.3.1 saved.

No call, clause or byte of 0.3.1 changed.

## 0.3.1 (2026-12-25)

- New `List::newest()`: the greatest number that a list has seen. Compare it before you merge a list from elsewhere: one at 2^64 - 1 ends all edits but removals.
- Proved: once a site has heard of the removal of an item, it never shows the item again, whatever arrives later (`removed-for-good`). Before, that was proved for one merge.
- The documents say what can be lost without an error, and how to avoid it: how to choose an id, that `now` needs one unit everywhere, that nobody hears of the write that lost, that a list can
  grow by moves alone, and what a wrong or hostile state can do to each type, with what to compare before a merge.
- The comments at `Item` and `id_at` said that no other item ever gets an id. That needs ids that are not shared, and no site that went back to an older state. They say so now.
- `docs/guarantees.md` lists what is promised, what holds it, and what is not promised.
- Tests read what 0.2.0 and 0.3.0 saved.
- `AVX2` in the documents is x86-64-v3 now, which is more. What the compiler makes always needed that.

No call, clause or byte of 0.3.0 changed. If a trait of yours gives `List` a method `newest`, `list.newest()` now calls the one of this crate.

## 0.3.0 (2026-12-25)

- New type `List<T>`, a list that several sites edit and reorder, for tasks, playlists and the lines of an order. `insert`, `set`, `move_to` and `remove` on its
  replica return the change. An item that two sites move lands once, and a removal is final. The places that two sites give out in one gap don't mix, under the conditions
  in `docs/api.md`, which also has times and sizes.
- `to_bytes()` and `from_bytes()` for it, with the first byte 6. What the places of a list share is written once. `Vec<T>` is `Pack`.
- The rule set `with_states` also covers lists of numbers and of `String`.
- New example `examples/shopping`: two people, one shopping list, one of them offline.

No call was removed or renamed, and no clause and no byte of 0.2 changed. But new names can meet yours:

- `List`, `Item` and `EditError` are new, and `use rejoin::*` would bring them in.
- `Vec<T>` is `Pack` now. If a trait of yours gives it a `pack` or `unpack` too, write `YourTrait::pack(&values, ..)`.
- A proof that uses `Rattle.rejoin.specs.Lemmas.Stored` has to change, since that now reads lists as well as maps: `NoMap`, `no-map` and `whole-map` are `NoList`,
  `no-list` and `whole-list`, and the field `rises` of `IsReading` is `is_valid`. `IsReading` and its lemmas take `Ascends cmp` where they took `cmp`, but `no-order` still takes `cmp`.
  `starts-reading` also wants that the empty list is valid (`tt` for a map). `reads-one` no longer takes the order, and wants that the list with the new entry is valid, where it took a bound on
  the last key. `git diff v0.2.0 v0.3.0 -- proofs/StoredMaps.antt` shows such a change.

## 0.2.0

- New type `LwwMap<K, V>`, a map that keeps the last write of each key, for settings, titles and flags. `set` and `remove` on its replica return the
  change, a small state to send in place of the whole map. `newest_time()` gives the largest time in it.
- `LwwMap::changed_by(&other)` lists the keys that will read differently after a merge.
- `to_bytes()` and `from_bytes()` for all five types, through the new trait `Stored`. `docs/format.md` describes the bytes. What a state holds is
  `Pack`: numbers, `bool`, `char`, `String`, `Dot`, `Option`, pairs, and a type of your own if you implement it.
- `Replica<GCounter>` and `Replica<PnCounter>` have `change()`: this site's own counts, as a state to send.
- `Element` for `bool`, `char`, `i64`, `Dot` and pairs.
- `OrSet::values()` now promises each value of the set, ascending, each once.
- The rule set `with_states` also covers maps, and `Pack` for a type of your own.
- New example `examples/settings`: two devices, one offline, with files and messages. `examples/element` also saves its type, and
  `examples/restore` promises that what was written reads back.

Nothing was removed or renamed, and no clause of 0.1 changed. But new names can meet yours:

- The replica of a counter has a method `change`. If a trait of yours has one for the same type, `site.change()` now calls the one of this crate, and the
  compiler says nothing if the types fit. It returns this site's own counts only. Write `YourTrait::change(&site)`.
  From 0.1.0, the same holds for `value` of a register, `values` of a set and `id` of a replica, which came with 0.1.1.
- `Stored` and `Pack` are new traits. After `use rejoin::*` a method of yours that is called `to_bytes`, `from_bytes`, `pack` or `unpack` can become
  ambiguous. Import by name: `use rejoin::{GCounter, Replica};`.
- `bool`, `char`, `i64`, `Dot` and pairs are `Element` now. A trait that you implement for every `T: Element` then has them too, and a method that
  they already had from another trait of yours becomes ambiguous.

## 0.1.1

- `OrSet::entries()` and `OrSet::context()` now promise `IsValid` of the set, so a set that you were given can be rebuilt with
  `from_parts`, which returns `Some`.
- New calls: `LwwRegister::value() -> Option<&T>`, `OrSet::values() -> Vec<&T>` (each value once) and `Replica::id()`.
- New rule set `with_states` in `Rattle.rejoin.specs.Lemmas.Auto`: `auto` plus the proofs that two sites that merge each other
  agree, for counters, registers and sets of numbers or `String`, and that an added value is in the set.
- New examples: `examples/agree` (the rule set), `examples/element` (an element type of your own) and `examples/hello` (the program of
  the README); `examples/restore` also saves and loads a set.
- New `docs/api.md` with every call, its types, saving and loading, and the first mistakes. The README follows the layout of the
  README standard. Added `CONTRIBUTING.md` and `SECURITY.md`.

## 0.1.0

First public version.
