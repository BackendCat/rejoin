# API

Every call with its types and what the compiler has proved about it. For a stranger who has the README and nothing else.

## A program of your own

Make a folder with six files. `src/main.rt` is your program, such as the [example](../README.md#example), and `.bazelversion` and `.bazelrc` are copies of those in this repository. The other three:

`MODULE.bazel`, with the path of the Rattle that you fetched or built:

```starlark
bazel_dep(name = "rejoin")
git_override(
    module_name = "rejoin",
    remote = "https://github.com/BackendCat/rejoin.git",
    tag = "v0.5.1",
)

bazel_dep(name = "rattle")
local_path_override(
    module_name = "rattle",
    # the rattle/ folder in the checkout, such as rejoin-0.5.1/.cache/upstream/rattle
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

`bazel run //:program` proves, compiles and runs it.

## Who calls what

A state is a plain value: `GCounter`, `PnCounter`, `LwwRegister<T>`, `LwwMap<K, V>`, `OrSet<T>` or `List<T>`. It has no method that edits: you edit
through a [`Document`](#document), which keeps a file for it, or through a `Replica`, which pairs a state with
the id of its site, so `OrSet::new().add(5)` finds no method `add`. `merge` also works on a bare state, through the trait `Merge`.

| Type | Make | Edit (on a `Replica`; on a `Document`, [the same names](#edit-a-document)) | Read |
|---|---|---|---|
| `GCounter` | `new()`, `from_counts(BTreeMap<u64, u64>) -> GCounter` | `increment(by: u64) -> Result<(), Overflow>`, `change() -> GCounter` | `value() -> u128`, `counts() -> &BTreeMap<u64, u64>` |
| `PnCounter` | `new()`, `from_parts(added: GCounter, taken: GCounter) -> PnCounter` | `increment(by)`, `decrement(by)`, both `Result<(), Overflow>`, `change() -> PnCounter` | `value() -> i128`, `added() -> &GCounter`, `taken() -> &GCounter` |
| `LwwRegister<T>` | `new()`, `from_written(Option<Written<T>>) -> LwwRegister<T>` | `write(value: T, now: u64) -> Result<(), Overflow>` | `value() -> Option<&T>`, `written() -> &Option<Written<T>>` |
| `LwwMap<K, V>` | `new()`, `from_bytes(..)` | `set(key: K, value: V, now: u64)`, `remove(key: K, now: u64)`, both `Result<LwwMap<K, V>, Overflow>` | `get(&K) -> Option<&V>`, `entries() -> &BTreeMap<K, Written<Option<V>>>`, `newest_time() -> Option<u64>`, `changed_by(&LwwMap<K, V>) -> Vec<&K>` |
| `OrSet<T>` | `new()`, `from_parts(BTreeSet<Entry<T>>, BTreeMap<u64, u64>) -> Option<OrSet<T>>` | `add(value: T) -> Result<(), Overflow>`, `remove(&T) -> bool` | `contains(&T) -> bool`, `values() -> Vec<&T>`, `entries() -> &BTreeSet<Entry<T>>`, `context() -> &BTreeMap<u64, u64>` |
| `List<T>` | `new()`, `from_bytes(..)` | `insert(index: usize, value: T)`, `set(index: usize, value: T)`, `move_to(from: usize, to: usize)`, `remove(index: usize)`, all `Result<List<T>, EditError>` | `items() -> Vec<Item<T>>`, `len() -> usize`, `get(usize) -> Option<&T>`, `id_at(usize) -> Option<Dot>`, `index_of(Dot) -> Option<usize>`, `newest() -> u64` |
| `Replica<S>` | `claim(id: u64, state: S) -> Replica<S>` | `merge(&mut self, other: &S)` | `id() -> u64`, `state() -> &S` |

`T`, `K` and `V` are `u8`, `u16`, `u32`, `u64`, `i64`, `bool`, `char`, `String`, `Dot`, a pair of such types, or a type of your own that is `Element` (see below). With `Element` alone you
can edit, merge and read. A function of yours that is generic over it needs `T: Element + Drop`, since the proof that a call returns covers what is dropped. To save or send bytes, your
type also needs `Pack`. An `Option` is `Pack` but no `Element`, so it can be a part of what you save and not a `T`, `K` or `V`. All six states are `Clone` and `PartialEq`; a `Replica` and an `Item` are neither.
None has `Debug` or `Display`: print what you read. The proof of `==` is `same_sets` and its siblings in
[`examples/restore`](../examples/restore/src/lib.rt).

- The getters lend, and `from_counts`, `from_parts` and `from_written` take ownership. To rebuild from what you read, `.clone()` it. `from_bytes` only
  borrows its slice.
- A function that prints or uses files is `#[unconfined]`, as `main` in [`examples/hello`](../examples/hello/src/main.rt) is, unless you prove what it writes,
  as [`examples/sites`](../examples/sites/src/main.rt) does.
- `from_parts` of a set gives an `Option`: `None` if some entry's add is not in the context. That of `PnCounter` gives a value.
- `values()` gives each value of the set once, ascending, where `entries()` has an entry for each add, so a value that two sites added appears twice.
- A `List` is not `Send`, since its places share memory by `Rc`. The compiler refuses to give one to another thread: keep it on one, and send its bytes. The other five types can go.
- `String` compares byte by byte, so a letter that is spelled in two ways in Unicode makes two keys or two values. Normalize texts first.
- `Overflow` is a unit struct with `Debug`. A list has `EditError` instead. An update whose number no longer fits returns it and changes nothing, so do not drop the
  `Result`: the compiler does not warn.

## Document

A `Document<S>` holds a state or [several parts](#several-parts) with one file. It is for a program that keeps a file on each device and can send the whole state after a change. It
takes nothing whose label is that of another document, and gives itself back only when you say that the file is saved. For small messages,
or if you store and label the bytes yourself, use a `Replica`. Both hold the same six types, with the same edits and the same rules for which edit wins.

`Scope { document, generation, schema }` is the label: three `u64` that your program chooses.

| Number | Give another one | If you forget it |
|---|---|---|
| `document` | to each document | two documents run into one |
| `generation` | [when you rebuild](#starting-afresh) a document from its values | an old message deletes new items, or brings back removed ones |
| `schema` | [when a type, its order or its bytes change, or the unit of `now`](#a-new-version-of-your-program) | values are read as something else, or the greater unit wins for good. Nothing tells you |

### Start and save

1. Lock the file, before you read it and for as long as you have the document.
2. Draw a new id for this start: 64 random bits from the system. Don't take the time: two devices that start in the same moment would share it, and lose edits without an error. If you count the ids
   yourself, never go back.
3. Start in one of three ways:

   | You have | Call |
   |---|---|
   | nothing yet | `Document::<S>::new(scope, id) -> Save<S>` |
   | the file of this device | `Document::<S>::open(scope, id, &file, recovery) -> Result<Save<S>, OpenError>` |
   | a bare state, such as [a file of 0.3](#from-a-file-of-03) | `Document::adopt(scope, id, state) -> Save<S>` |

   `recovery` is `Recovery::Latest`, or [`Recovery::OldCopy(&packet)`](#an-old-copy-of-the-file) if the file could be older than what this device saved last.
4. A `Save<S>` is a pair, `(bytes, pending)`. Replace the file with the bytes, so that it survives a loss of power, and call `pending.saved()`. That gives the document. Do so at the start, and after each edit and each packet.

`saved()` is your word. The library does no IO, so it can't notice if you call it without having saved. If the save fails, drop `pending`, and open the file again. It can hold the state from before or the new
one, so look before you make the edit again: a second `remove(0)` removes the next item.

### If it is refused

`open` and `receive` change nothing then, and say why:

| `Refused` | What it is | What to do |
|---|---|---|
| `Scope(found)` | a good file or packet of another document, generation or schema, namely `found` | keep the file. A greater generation or schema in a packet tells that the others have gone on: update, and take over the new document |
| `Kind` | a packet in place of a file, a file in place of a packet, a bare state, or nothing at all | look which bytes you gave. A device that still runs 0.3 sends such packets |
| `Damaged` | cannot decode under this label. A one-bit change can also decode as a different valid document without any error | a packet: have it sent again. A file: take the backup, [as an old copy](#an-old-copy-of-the-file) |

`open` gives an `OpenError`: `File(why)`, `Repair(why)` if the file is good and the packet isn't, or `UsedWriter` if the id is that of the last writer in the file. Then draw another one.
Never answer an error of `open` with `new`: the next save would replace the file by an empty one.

### Read, send and receive

- `view() -> &S` lends the saved state. After a merge, look up a selected list item by its id, since its index can have changed.
- `packet() -> Vec<u8>` is the whole state, for other devices. Send it after a save, and again after each start: a crash can come between saving and sending.
- `receive(&packet) -> Result<Save<S>, (Document<S>, Refused)>` merges. Save also if nothing changed that you can see, and only then tell the sender that you have it: a removal can arrive before the write that it
  removes. If the packet is refused, you get the document back.
- `peek(&packet) -> Result<S, Refused>` reads the state in a packet and merges nothing, so that you can [compare first](#before-you-merge-what-somebody-sent), or list with `changed_by` what will change.

### Edit a document

The edits are those of a `Replica`, by the same names and arguments. Each uses the document up, and gives a `Save<S>` in place of the change:

| Type | Edit | If it is refused |
|---|---|---|
| `GCounter` | `increment(by)` | `Err(doc)` |
| `PnCounter` | `increment(by)`, `decrement(by)` | `Err(doc)` |
| `LwwRegister<T>` | `write(value, now)` | `Err(doc)` |
| `LwwMap<K, V>` | `set(key, value, now)`, `remove(key, now)` | `Err(doc)` |
| `OrSet<T>` | `add(value)`, `remove(&value)` | `Err(doc)`. `remove` can't fail, and gives the `Save` itself |
| `List<T>` | `insert(index, value)`, `set(index, value)`, `move_to(from, to)`, `remove(index)` | `Err((doc, reason))`, with an `EditError` |

Each edit writes the whole file: 0.7 MB for [a list of 5,000 items](#how-large-a-list-can-be), unless you [append what changed](#appending-saves). If you edit as fast as somebody types, use a `Replica`.

If several edits belong together, save them once. `doc.draft()` has the same edits, each gives the draft back, and `finish()` gives the `Save`:

```rust
let save = doc.draft().insert(0, String::from("eggs"))?.move_to(3, 1)?.finish();
```

A crash then leaves all of these edits or none. A failed edit of a draft drops it with its document, unlike an edit of the document itself. So check first what can fail, such as an index with `draft.view()`. After a
failure, open the file again: it has none of the draft's edits.

`doc` is the document as it was. The value that you gave is dropped, so clone it before if you need it again. To keep a document in a struct, let the struct's methods take `self` and give it back, as `Device` in
[`examples/settings`](../examples/settings/src/main.rt) does: an edit can't move the document out of a `&mut self`.

### Several parts

A pair `(A, B)` of states is a state too, and a part can be a pair again. Begin with `Document::adopt(scope, fresh, empty)`, where `empty` holds the `new()` of each part. The
[README](../README.md#a-note-with-a-title-lines-and-tags) has an example, and [`examples/notes`](../examples/notes/src/main.rt) the whole program.

**Each part merges by its own rule, and nothing ties them together.** One save holds all parts, so a crash never leaves half of your edit. A merge can: if a phone writes the title "Shopping" with a list of food
while a laptop writes "Packing" with a list of clothes, both end with one of the titles and with the lines of both. No error says so. If two values make sense only together, such as an amount and its currency,
put them into one value: `LwwRegister<(u64, String)>`. Then one of the two writes wins as a whole. If people should see that both wrote, keep both, in an `OrSet` or a `List`.

A [draft](#edit-a-document) edits several parts with one save:

| Call on a draft | Does |
|---|---|
| `left()`, `right()` | goes down to a part, which then has its own edits |
| `up()` | goes back to the pair |
| `view()` | reads the part as it is now, with the edits so far |
| `finish()`, at the top | gives the `Save`: one file and one packet for all edits |

**To add a part** to a program that people use, take a new schema number, and put the old state beside the new part: `type Next = (Note, OrSet<u64>)`. Each device opens its file with the old scope and type,
saves what `open` gives, and adopts `(doc.view().clone(), OrSet::new())` with the new scope and a new id. Replace the file, and don't go back to the old one after an edit. Devices can go over one after the other. Until the last one has, updated and older devices refuse each
other's packets with `Scope`, and lose nothing by it. This works because the old part stays as it is, with all its ids and removals, and the new part begins empty everywhere. For other changes, see
[a new version of your program](#a-new-version-of-your-program).

### Appending saves

A save writes the whole file. If that is too much for each edit, a `rejoin::journal::Journal` appends what changed: 300 bytes for a new line in a note of 5,000 lines, in place of 675 KB. It takes the file of any
`Save`, with one part or several. It saves writing, not computing: your program still builds the whole file for each save, and keeps a copy of the last one. With a sync, a save took 4 ms in place of 9 for 5,000 lines, and gained nothing for 100,000. Packets stay as they are.

| Call | Gives |
|---|---|
| `Journal::start(file) -> (Vec<u8>, Journal)` | a new journal with this one file, to put in place of the old one |
| `journal.append(file) -> (Vec<u8>, Journal)` | the bytes to append |
| `Journal::latest(&bytes) -> Result<Vec<u8>, Error>` | the last file in a journal |

From `examples/notes`, with the lock, the order of the calls, and a new journal once the old one is twice as long as the file:

<!-- example: examples/notes/src/main.rt 77-109 -->
```rust
    /// A new journal, in place of the one that is there.
    #[unconfined]
    fn start(self, save: Save<Note>) -> Result<Device, Trouble> {
        let (file, pending) = save;
        let (bytes, journal) = Journal::start(file);
        let folder = &self.folder;
        // A crash can leave a staging file created with wider permissions.
        let stage = format!("{folder}/note.new");
        if fs::exists(&stage)? {
            fs::remove_file(&stage)?;
        }
        let mut out = OpenOptions::new().write(true).create_new(true).mode(0o600).open(&stage)?;
        out.write_all(&bytes)?;
        out.sync_all()?;
        fs::rename(stage, format!("{folder}/note"))?;
        File::open(folder)?.sync_all()?;
        Ok(Device { store: self, journal, note: pending.saved() })
    }

    /// If this fails, nothing is left to edit or to append with: start the program again.
    #[unconfined]
    fn append(self, journal: Journal, save: Save<Note>) -> Result<Device, Trouble> {
        let path = format!("{}/note", self.folder);
        if fs::metadata(&path)?.len() > 2 * save.0.len() as u64 {
            return self.start(save);
        }
        let (file, pending) = save;
        let (bytes, journal) = journal.append(file);
        let mut out = OpenOptions::new().append(true).open(&path)?;
        out.write_all(&bytes)?;
        out.sync_all()?;
        Ok(Device { store: self, journal, note: pending.saved() })
    }
```

And at the start of the program:

<!-- example: examples/notes/src/main.rt 125-147 -->
```rust
        let bytes = fs::read(&path)?;
        let file = match Journal::latest(&bytes) {
            Ok(file) => file,
            Err(Error::Cut(file)) => {
                eprintln!("incomplete journal tail, using the preceding save");
                file
            }
            Err(Error::Damaged(file)) => {
                if !repair {
                    return Err(Trouble::Damaged);
                }
                let mut copy = OpenOptions::new().write(true).create_new(true).mode(0o600)
                    .open(format!("{folder}/note.damaged"))?;
                copy.write_all(&bytes)?;
                copy.sync_all()?;
                File::open(folder)?.sync_all()?;
                file
            }
        };
        match Document::<Note>::open(SCOPE, new_id()?, &file, recovery) {
            Ok(save) => store.start(save),
            Err(why) => Err(Trouble::CannotOpen(why)),
        }
```

- **Begin a new journal at each start.** There is no call that goes on with one from the disk. After a failed `sync`, Linux can show bytes that never reached the disk, and what you append behind them is lost with them.
- **`Error::Cut(file)`**: the last append ends too early, as after a crash. `file` is the state before it. That save was never acknowledged, unless the disk lost what it had synced.
- **`Error::Damaged(file)`**: something else is wrong, and saves behind it may be lost. `file` is the last good one. Keep the damaged journal, and open `file` as an [old copy](#an-old-copy-of-the-file), with a
  packet of another device. If no other device has the document, `Recovery::Latest` opens it. After a good frame, even one to fifteen zero bytes count as a short header (`Cut`). Sixteen zero bytes give an invalid empty body (`Damaged`). An empty journal and a file of `Document` give `Damaged` with an empty file.
  The notes example creates and syncs `note.damaged` and syncs the folder before replacing `note`.
  If that name is taken, repair stops. Keep both files. Move the earlier copy aside before retrying.
  After a failed write the copy may be short. Before going back to 0.5.0 move it aside. Its repair command overwrites that name.
  All folders in this example use the same document id, generation and schema. Exchange packets only between copies of the same document.
  In 0.5.1, `send` can overwrite the note and its repair copy. A missing note can make `repair` succeed without recovering anything. Use `receive FILE` in a new folder.
  Keep packets outside all journal folders. Use a fresh packet name. In the current source, `send` replaces its destination. It refuses the current note, lock and recovery copy, even under another name. It also refuses dangling links and reserves `note.new` and `note.damaged` in that folder even when absent. Use a private folder. Even a read replaces the note. The example requests mode `0600` for the new note, repair copy and new packets.
  An existing packet keeps its permissions. For 0.5.1 or earlier set `umask 077` or even a read can make a private note readable by others. In the current source, repair stops if the note is missing. Other commands start with an empty note.
- **If a write fails**, drop everything and start again. The edit may be there or not.
- **One program at a time.** Hold a lock on a file of its own while you use the journal. Two programs that append to one journal damage it.
- A journal that lost whole appends at its end looks like a shorter journal. As with any file, it can't tell that it is an old copy.
- It keeps what you deleted until the next `start`.

[Its bytes](format.md#journal), and [what is proved](verification.md#pairs-and-journals).

### An old copy of the file

A file that comes from a backup, a disk image, a synced folder or another device can be older than what this device saved last, and it can't tell. Open it with `Recovery::OldCopy(&packet)` and a whole packet of
another device. Take in the packets of the others too, before the first edit.

- If the others had received all that this device saved, everything is back.
- If not, what this device saved after its last send is gone, and no merge brings it back. Nothing else is lost. You can seldom know which it was, so say it to the person who uses the program.
- If nobody can be reached yet, show the file, and wait with edits. A write to a register, a map or a list could get an earlier time than one that the file has forgotten, and lose to it.

With `Recovery::Latest` in place of it you get no error. The document then lacks edits until the others send them again.

### From a file of 0.3

`open` refuses a bare state with `Kind`. Take it over once, with a new id, and save the result:

```rust
let pair = Document::adopt(scope, id, Settings::from_bytes(&old_file)?);
```

Devices can go over one after the other. Until the last one has, an updated one and an old one refuse each other's messages. Nothing is lost by that: each keeps its edits, and sends them once both are updated.
Send whole packets then. 0.3 can't read the new file, so keep a copy of the old one until you are sure of the update. Don't go back to it after an edit.

Give `adopt` the state that the device saved last, never a change or a message: those lack removals.

### A new version of your program

For an extra part beside an intact old state, use [the additive upgrade](#several-parts).

If a type, its order, its bytes or the unit of `now` changes, take a new schema number, and [start afresh](#starting-afresh): one device opens the old file with the old scope and type, and writes the values into a
`Document::new` with the new schema and the next generation. The others start with `new` in the new scope, and receive its packet. `one_device_rebuilds_for_a_new_schema` in
[`src/tests/document.rt`](../src/tests/document.rt) does it. Don't let each device convert its own file: a list would then hold each item twice.

### What the label can't do

- It is no signature. Whoever can write a packet can write any label, also yours, over a state of another document. A Document takes it. So take packets only over a channel that shows who sent them.
- It says nothing about what your program means. Two versions that count `now` in seconds and in milliseconds under one schema number merge without an error, and the milliseconds win for good.
- It names the last writer, and nothing checks that nobody else has that id.

## Maps

A key of an `LwwMap` is a register of its own: the write with the later time wins, then the one with the higher site id, then the greater value. `set` and
`remove` write at the later of `now` and one past the last write of that key, so a site's own write always follows what it has seen, also if two clocks show the
same number. They return the change, a map with that one entry, and any site may merge it.

- Of two writes that did not know of each other, the earlier is gone from every copy after the merges, and nobody is told. If both matter, give each site a key of its own, or use
  a set.
- `set` is a write also if the value stays the same. A new device that sets its defaults, or a form that sets every field, writes later than the others did, and so replaces what they chose. Set only what
  somebody changed, and show a default where `get` gives `None`.
- `now` needs the same unit and the same start on all sites, and in all versions of your program. Of two writes that did not know of each other, the one in milliseconds wins over the one in
  seconds, and so does your new version over the old one, if it changed the unit.
- "Later" means the greater number. Somebody whose clock is behind can write last and still lose.

- A change holds one key, and nothing about the others. A site that has the earlier writes needs no more. One that starts from nothing, or that missed a change,
  gets a whole state: `other.state()`, or its bytes. Send one after each start and now and then: a crash can come between saving and sending, and you may not notice a loss.
- A counter's `change()` holds only the counts of the site that made it. To pass on what a site heard from others, send its whole state.
- `remove` writes that the key has no value, so an older `set` that arrives later does not bring it back. The entry stays for ever, and `entries()` shows
  it with `value: None`. `get` gives `None` for it, as for a key that was never used.
- `changed_by(&other)` lists the keys whose `get` will differ after `merge(&other)`, ascending, each once. Call it before the merge. A newer write of an equal value
  isn't listed, nor a removal of a key that reads as absent. Merge also if the list is empty: the later time decides which write wins from then on.
- A write from a clock far ahead wins over writes of its key by sites that have not seen it, until their clocks pass its time. `newest_time()` gives the largest
  time in a map, of removals too: compare it with your clock before you merge what you received. Allow for some difference: clocks differ, and a second write of a
  key at one time gets the next number.
- `Overflow` concerns one key, the one whose last write has the time 2^64 - 1. The others go on.

For the other types, compare what they show before and after the merge. A list lends its items, so keep copies:

<!-- example: examples/shopping/src/main.rt 21-28 -->
```rattle
/// What a screen shows. Compare it before and after a merge to know whether to draw the list again.
fn shown(list: &Shopping) -> Vec<(Dot, String)> {
    let mut shown = Vec::new();
    for item in list.items() {
        shown.push((item.id, item.value.clone()));
    }
    shown
}
```

## Lists

A `List<T>` is a list that several sites edit and reorder: tasks, a playlist, the lines of an order. Each edit takes an index into what `items()` shows now, and
returns the change, a small list that any site may merge.

<!-- example: examples/shopping/src/main.rt 33-37 -->
```rattle
    let mut home = Replica::claim(1, Shopping::new());
    for name in ["apples", "milk", "bread"] {
        let end = home.state().len();
        home.insert(end, String::from(name))?;
    }
```

- `insert(index, value)` puts the item before the one at `index`, or at the end if `index` is the length. `move_to(from, to)` takes the item out and puts it at `to` of
  the list that is left, so `to` is where it stands afterwards.
- An `Item` has an `id`, a `Dot`, and `value`, a reference. The id stays when the item moves or gets another value. Between two edits a merge can shift every index, so a screen
  that waits for a user keeps the id, and asks `index_of(id)` when the user has chosen. It gives `None` if the item isn't shown now: it was removed, or its insert hasn't arrived.
- A change can be merged twice, but an edit that is made twice is two edits: a second `remove(0)` removes the next item. So if a crash leaves you in doubt, read the file and look for the id before you
  try again.
- Two sites move one item: it stands where the later move put it, and only there. Two sites `set` one item: the later value stays. "Later" is by a number that the list counts itself,
  one past the greatest that the site has seen in any state or change, so there is no clock to pass in. At equal numbers the higher site id wins.
- One site moves an item and another one gives it a new value: both are kept.
- `move_to(i, i)` changes nothing and gives an empty change, so a drag that ends where it began doesn't undo another site's move. `set` to the value that is there already is an edit,
  and can win over another site's new value: skip it if you don't mean that.
- A removal is final. It wins over every move and value that other sites give the item at the same time, and a later `insert` of the same value makes a new item.
- A move wins a place, and not an index or a neighbour. So after a merge the item can stand at another index than the one that the move gave it, and two sites that show the same list can show
  another one once they merge. From A B C D, site 1 calls `move_to(0, 1)` and `move_to(2, 3)`, and site 2 `move_to(3, 2)` and `move_to(1, 0)`. Both show B A D C, and merged it is B D A C: A and
  D both went before the old place of C, and C has gone from there. Two moves that belong together, such as a swap, are two edits, and one of them can lose. So merge also if the two lists read
  the same, and compare again afterwards.
- What several sites insert or move into one gap all stays, and what two of them put there doesn't mix: all of the one comes before all of the other, in whatever order each works. That holds if
  both start with the same two places around the gap (the start or the end of the list may be one), and each puts every item next to those two or to what it put there itself. For a move, count
  the neighbours after the item is taken out.
- It ends when one of them hears of an item that somebody else put there. If a third site has 31 in the gap, and site 1 merges that and puts 12 between it and its own 11, then the 21 and 22 of
  site 2 can land between 12 and 11. It also says nothing about an item that both move: site 1 moves 9 and 8 into the gap, site 2 moves 7 and 9 there, and merged it reads 9 7 8, since the later
  move of 9 counts.
- `EditError::OutOfRange` means that the index is not in the list, and `EditError::Overflow` that the list has seen the number 2^64 - 1. Then nothing changes. `OutOfRange` goes first, and `move_to(i, i)` and `remove` never overflow.
  That number can come from a list that shows nothing, so a hostile peer can end all edits but removals. `newest()` tells it.
- `newest()` doesn't tell whether a message has arrived. A removal takes no number of its own, so two lists can have the same `newest()` although one of them lacks a removal.
- A list compares and merges like the other types, so what was said of changes of a map holds: save the state, and the changes that wait, before you send one. A change that got lost comes
  with the next whole state of a site that has seen it, so send one now and then, and never restore a site from a change.
- Changes that wait for a signal can be joined: keep one list of them, `waiting.merge(&change)`, and send that. Any site may merge it, once or twice, before or after others. A change alone spells
  out the whole way to its place, and joined ones share it: 1,000 moves of three items made offline are 16.6 MB one by one, and 33 KB joined. Save `waiting` together with the state. Keep what you
  sent until the other side says that it has saved it, and collect later changes in a new list.

Every reader makes the whole list first. So call `items()` once to draw a list, and don't call `get` for each index. A list keeps a mark for each removed item, because an older change could
otherwise bring it back. Only the latest place of each item competes. Parts of older ones can remain on the way to other items, also after a removal, so don't take an item's old position for
erased.

### How large a list can be

Measured on one core of a laptop by [`bench/lists`](../bench/lists/src/main.rt), optimized (`o3 = True`), with texts of 12 bytes and every change merged at once. A time is the mean of 20 rounds.
The insert is one into the middle by a site that has not written before. The change is the longest that one edit gave, and the memory is that of a state that was read from its bytes:

| Edits | Items | `items()` | One insert | Bytes of the state | Longest change | Memory |
|---|---|---|---|---|---|---|
| one site, each item behind the last | 1,000 | 0.02 ms | 0.03 ms | 135 KB | 160 | 0.27 MB |
| | 5,000 | 0.12 ms | 0.15 ms | 675 KB | 160 | 1.4 MB |
| two sites in turns, at the end | 5,000 | 0.16 ms | 0.18 ms | 675 KB | 193 | 1.4 MB |
| the same, before the last item | 5,000 | 0.45 ms | 0.45 ms | 675 KB | 259 | 1.4 MB |
| the same, on top | 5,000 | 0.16 ms | 0.21 ms | 675 KB | 226 | 1.4 MB |
| three sites, anywhere, as many moves as items | 1,000 | 0.5 ms | 0.5 ms | 147 KB | 853 | 0.30 MB |
| | 5,000 | 3 ms | 3 ms | 738 KB | 1,183 | 1.5 MB |
| two sites in turns, in the exact middle | 1,000 | 0.04 ms | 0.05 ms | 135 KB | 33 KB | 0.26 MB |
| a queue with one writer: a job goes in at index 1, and the first one is put off by `move_to(0, 1)`, 1,000 times | 1,002 | 0.08 ms | 0.08 ms | 168 KB | 66 KB | 0.36 MB |
| 2,000 moves to random places, two sites in turns | 10 | under 0.01 ms | under 0.01 ms | 2 KB | 701 | under 0.01 MB |
| the last and the first of three to the middle, in turns, 1,000 moves | 3 | under 0.01 ms | under 0.01 ms | 33 KB | 33 KB | 0.10 MB |
| 10,000 of them | 3 | under 0.01 ms | under 0.01 ms | 330 KB | 330 KB | 1.0 MB |

So a list is pleasant up to some thousand items. A place is a way through a tree. A state writes each step of the ways once, however many items stand behind it, and a list that was read has
it in memory once. A merge can leave several copies, until they are as many as the steps of the list. Then all ways are shared again. Steps that lead to no item any more are left out.

The bytes of a list are 25, and 82 and the value for each item (90 and the text for a `String`), 34 for each removed item, and 33 for each step. Most rows have about one step for each item. But
moves add steps too: the last row has 10,001 of them for three items.

What costs time depends on the edits. Items that were put in all over the list part near the root, and `items()` follows links in memory to find where: that is the slowest row. Deep places are cheap
to compare as long as they are shared. `==`, and a merge with a list that has the same items, are slower if the two were read apart: for 4,000 items that all went into the exact middle, 27 ms, and
four times that for twice the items. A copy that was made with `clone` takes well under 0.1 ms.

What can still be long is the change of one edit, since it spells out the whole way to its place, 33 bytes for a step. If each edit goes between the last two that were
put there, that way gets longer with every edit. The rows with a change of 33 KB or more have such a history, and one writer is enough for it. Join changes that wait, as
[above](#lists), and they share their ways too. That costs little: 4,000 moves join in 1 ms. If more waits than the whole state has bytes, send the state.

## Saving and loading a state

This section is about bare states and `Replica`. A [Document](#document) gives you the bytes of its file and of its packets, with their label.

`Stored` is a trait. With `use rejoin::Stored`, every type here has `to_bytes(&self) -> Vec<u8>` and `from_bytes(&[u8]) -> Option<Self>`. [`format.md`](format.md) has the bytes.

```rust
use rejoin::{LwwMap, Replica, Stored};
use std::string::String;

type Settings = LwwMap<String, String>;
```

A change and a whole state have the same type and go through the same two calls, but they serve two purposes:

| | What | When |
|---|---|---|
| Save | the whole state, `site.state().to_bytes()` | after each edit and each merge, before you send or show anything, or tell the sender that you have it |
| Send | the change, `site.set(key, value, now)?.to_bytes()` or `site.change().to_bytes()` | after it is saved |

- Never restore a site from a change. Nothing in the bytes tells them apart, and what is missing comes back wrong: a site that forgot a removal
  takes the older value again when it arrives late.
- Save also after a merge that changes nothing that you can see. It can have brought a removal that is here before the write that it removes.
- If `from_bytes` gives `None` for a message, nothing of it was taken. Tell the sender, or at least don't say that it arrived, so that it is sent again.
- No part of the bytes says which site wrote them, though its id can be in them many times. Nor do they list who wrote: an id can be missing there though its site has written. Keep the id beside the file, and never choose a new one by
  looking at which are absent.
- After a restart, go on only from the last file. From an older one, see [below](#after-a-restart-or-a-restore). [The exact rule](verification.md#commit-and-recovery).
- The [settings example](../examples/settings/src/main.rt) writes, syncs and renames a file, and syncs the folder.

<!-- example: examples/restore/src/lib.rt 60-65 -->
```rattle
    one == other
}

/// What was written reads back as the same state, for every type.
pub fn written_and_read<S: Stored>(state: &S) -> Option<S>
    ensures { result ≡ Some state.now }
```

- What `from_bytes` accepts is a valid state, and the input is exactly its bytes. For anything else it returns `None`. With the types of this crate it always
  returns, doesn't panic, and reserves no memory for a length that the input only claims. With a type of your own, that also rests on your `Pack`.
- Bound the length of a file or a message before you read it into memory. A long input that is right is read whole, and what is in it can stay in your state for ever. Reading takes memory in
  proportion to the input: about 12 times its length in our measurements, for the worst lists that we could build. That is no proved bound, so leave room, and the values of a type of your own come on top.
- For lists from somebody you don't trust, 1 MB is a good bound. Reading, showing, saving and editing the worst lists that we could build take time in proportion to their size. But `==` and `merge`
  with a list that has the same places, read apart, grow with the square: 1 MB takes up to 0.3 s, 3 MB took 3 s, and 12 MB half a minute. So a peer that sends a large list twice can keep you busy.
- Read the bytes as the type that wrote them. They name `LwwMap`, but not `K` and `V`: a map of `u64` read as one of `i64` may be accepted.
- There is no checksum. A changed bit in a time or a count can give another valid state, which spreads with every merge: one bit made 9,223,372,036,854,775,813 of a count of 5.
  Use one if your disk or network needs it.
- `None` can mean a file that was cut short, one of another type, or one by a newer version of this crate, if that has another format. To tell them apart, write a number of your own in
  front.

### After a restart or a restore

A [Document](#an-old-copy-of-the-file) gets a new id at each start. With a `Replica`, you may go on under the old id if nobody else uses it and the file is the last one that this site saved.

`from_bytes` can't check that, since an old copy is a good state too. So your program, or the person who uses it, has to assume an old copy in these cases:

- the file or the whole disk was restored from a backup or an image;
- the file lies in a folder that another program keeps in sync, which can put an older version there;
- the file was copied to another device. Then the first device may still go on under the old id.

Under the old id, a counter that others know as 15 and that went back to 10 would read 12 after `increment(2)`, and 15 again after the next merge: the 2 are lost. Do this instead:

1. Claim a new id. If you keep ids, save it beside the state.
2. Before the first edit, merge a whole state of another site, or of several if they have heard different things. That brings back all that this site had sent and they had merged. A write to a
   register or a map, and a `set` or `move_to` in a list, needs this step also under a new id: made to the old state, it can get an earlier time than a write that the state has forgotten, and lose to it.
   A new id keeps increments, adds and inserts apart from the old ones.
3. What only the lost file had is gone, and no merge brings it back. Say it to the person who uses the program.

An id that lies beside the state is restored and copied with it. So a program can also draw a new id at each start, and keep none. You still need steps 2 and 3 for an old file. A new id costs this much.

| Type | What a new id at each start costs |
|---|---|
| `LwwRegister`, `LwwMap` | nothing |
| `GCounter`, `OrSet` | 16 bytes for ever for each id that edited, and twice that for a `PnCounter` that went up and down. `change()` of a counter has only the counts of the new id, so send the whole state once after a start |
| `List` | no bytes. But what you put into one gap before and after a start counts as put there by two sites, so items of a third can land between |

[`examples/settings`](../examples/settings/src/main.rt) does so, and `Device::laptop` with `Recovery::OldCopy` shows step 2. It also locks its file: a program that is started twice would write over
what it saved itself.

## Starting afresh

A state remembers what was removed, and so it grows. If all sites show the same, it is tempting to make a new state from the values and to forget the rest. But an old message can still be on its
way, or wait in a queue, in a backup or on a phone that is switched off. Merged into the new state, it does harm. If a site counts its items from 1 again, the old removal of its first item
deletes the new first item. If it takes a new id, an old insert brings back an item that was removed, and an old counter is added to the new one. `agreement_does_not_retire_old_messages` in
[`src/tests/lifetime.rt`](../src/tests/lifetime.rt) shows both for a list.

So keep the state as it is while such a message can arrive. If it gets too large, start a new document:

1. With a [Document](#document), raise `generation` in its scope: it then refuses what belongs to the old one. Without, put a mark of your own, such as four letters, and a number in front of every file and message: the *generation* of the document. Merge only what has the same generation as your state. What has no mark is of the oldest one. A number alone can't be told from the first byte of a state, which is a small number too.
2. Let all sites stop editing and exchange what they have. Edits of a site that you can't reach now can't be merged later: somebody has to make them again by hand.
3. One site makes the new state from the values, and saves it with the next generation. The others take over this state. If each made its own, every item of a list would be there twice.
4. Forget the ids of items that you kept elsewhere, such as the selected one. An old id can be that of another item now.

## Before you merge what somebody sent

A state can speak for every site, also for yours, and a merge has no way back. With a Document, `peek` gives you the state of a packet to compare. So take states only from sites that you trust, or from a channel that signs them. What a
wrong one can do, and what to look at first:

| Type | What a wrong state can do | Compare before the merge |
|---|---|---|
| `GCounter`, `PnCounter` | make a count as large as it likes. With your count at 2^64 - 1, each `increment` is `Overflow` | `counts()`, for `PnCounter` of `added()` and `taken()`: yours must not be above the one in your state, and another's not above what it can have counted |
| `LwwRegister` | win until your clock passes its time, or replace the value with a time that looks right. At 2^64 - 1, each `write` is `Overflow` | the `time` in `written()` with your clock, and its value with yours |
| `LwwMap` | the same for each key, or remove them all | `newest_time()` with your clock. `changed_by` shows which keys will read differently, also when the time looks right |
| `OrSet` | remove every value, by naming all adds as seen, and make the coming adds of any site vanish. With your count at 2^64 - 1, each `add` is `Overflow` | `context()`: your count must not be above the one in your state, and another's not above what it can have added: adds up to that number count as seen and removed. That values are removed looks like an honest removal |
| `List` | remove every item, and some that others are just inserting. With the clock at 2^64 - 1, only `remove` works | `newest()` with that of your list: it grows by one at most for each edit that somebody made. That items are removed looks like an honest removal |

If an honest state has a higher count for your id than your own state, then your file is an old copy, or somebody else uses your id: claim a new one. A lower or equal count doesn't show that your file is the last one, since the others may not have heard of your last edits.

## Building a state from its parts

For a format of your own, send what the getters give you, and rebuild with the `from_*` calls. An `LwwMap` and a `List` have none: use their bytes.

| Type | Parts |
|---|---|
| `GCounter` | the map of site id to count |
| `PnCounter` | two `GCounter`s |
| `LwwRegister<T>` | `Option<Written<T>>` with `Written { time: u64, site: u64, value: T }` |
| `OrSet<T>` | `BTreeSet<Entry<T>>` with `Entry { value: T, dot: Dot }` and `Dot { site: u64, count: u64 }`, and the context map |

<!-- example: examples/restore/src/lib.rt 19-22 -->
```rattle
    OrSet::from_parts(entries, context)
}

/// The parts of a set go out as they are read, and come back through `from_parts`.
```

A state that you read from a peer or a disk may be wrong. `from_counts`, `from_parts` of a counter and `from_written` accept any parts. `OrSet::from_parts`
refuses an entry whose add the context does not cover. States from `entries()` and `context()` are proved valid, so for them it returns `Some`.

Read all parts from the same state, and save them together. Entries that are older than their context are accepted, and then each value that was added in between counts as removed, on every site that merges it.

## Proving something about your own function

Rattle's default tactic `auto` proves a function's `ensures` if a file `proofs/Lib.antt` turns it on. The rule set of this crate adds what
`auto` lacks to see that two sites that merge each other agree:

```antt
from RattleGenerated.Prelude use ThisTarget
mod proofs ⦃this_target : ThisTarget⦄ where
pub from Rattle.rejoin.specs.Lemmas.Auto use with_states as default_tactic
```

With it, [`examples/agree`](../examples/agree/src/lib.rt) proves `one.new.state ≡ other.new.state` after `one.merge(other.state());
other.merge(one.state());` for `GCounter`, `PnCounter`, registers, sets and lists of unsigned numbers or `String`, and maps in which
keys and values are both unsigned numbers or both `String`. With plain `auto`, the same functions
stop at open goals for counters, sets and lists (`has goals that its tactic doesn't prove`). The rule set has the instances of `exchanged` and
`values-added` for these types. For another type, write the same line: `exchanged (set_lemmas.laws order exact)`.

Names of specs in your code are `Rattle.rejoin.specs...`, not `specs`, which in your crate is your own:

<!-- example: examples/restore/src/lib.rt 6-6 -->
```rattle
ghost { from Rattle.rejoin.specs.OrSet use IsValid };
```

[`examples/restore`](../examples/restore/src/lib.rt) uses `IsValid` in the `ensures` of a function that rebuilds a set. Every example here builds in the
proved build of this repository, and `check/all.sh` compares each block that names its file with that file.

## A type of your own

A register, a set, a map or a list holds any `Element`: `Ord + Clone + ExactClone`, with the proof that values that tie in the order are equal. For a struct that
derives its order, it is two empty impls and one proof in `proofs/Impls.antt`:

<!-- example: examples/element/src/lib.rt 14-22 -->
```rattle
#[derive(Clone, Copy, Drop, PartialEq, Eq, PartialOrd, Ord)]
pub struct Cell {
    pub row: u16,
    pub column: u16,
}

impl ExactClone for Cell {}

impl Element for Cell {}
```

<!-- example: examples/element/proofs/Impls.antt 1-8 -->
```antt
from Rattle.core.specs.Traits.Cmp use Equal, and_then, nat_cmp
from Rattle.element.crate.declarations use Cell-Value as Cell
from std.Path use ◌≡◌

-- Two cells that tie in the derived order are equal: it compares the fields one after the other.
pub impl-Element-for-Cell-exact : (x y : Cell)
    → and_then (nat_cmp x.row y.row) (and_then (nat_cmp x.column y.column) Equal) ≡ Equal → x ≡ y
impl-Element-for-Cell-exact x y tie = grind
```

To save states that hold it, say what its bytes are. `fits` is what each value obeys, and the default tactic `with_states` proves the rest:

<!-- example: examples/element/src/lib.rt 24-38 -->
```rattle
impl Pack for Cell {
    ghost fits = { λ it. (it.row < 2 ^ 16) × (it.column < 2 ^ 16) };
    ghost bytes = { λ it. little_endian 2 it.row ++ little_endian 2 it.column };

    fn pack(&self, to: &mut Vec<u8>) {
        self.row.pack(to);
        self.column.pack(to);
    }

    fn unpack(from: &[u8]) -> Option<(Cell, &[u8])> {
        let (row, rest) = u16::unpack(from)?;
        let (column, rest) = u16::unpack(rest)?;
        Some((Cell { row, column }, rest))
    }
}
```

Read the fields one after the other, each with a `let`, or the tactic leaves goals.

The order of the type is a part of the format, as its bytes are. Keys and the values of a set are written ascending by `Ord`, and a tie goes to the greater value. So if you swap
the two fields of `Cell`, whose order is derived, a saved map with two keys may no longer load, and two sites with the two versions may keep different values.
To change the order or the bytes, make a new type, read the old states with the old one, and write what they hold with the new one, before sites
exchange states of the new type.

Without the proof of `exact`, the build stops: `this impl owes Element's exact ...; export impl-Element-for-Cell-exact from specs/Impls.antt, or from
proofs/Impls.antt if it is only a proof`. Claims about `contains` of such a set, such as "a value that was added is there", need a proof that
your order is total, which `auto` does not find; the library has them for numbers and `String` only.

## Mistakes

- A missing `ghost { from Rattle.rejoin.specs ... }`, or `specs.X` in its place, gives `... is not in scope`.
- A `proofs/Lib.antt` without the `default_tactic` line leaves every `ensures` of yours open.
- `one.merge(&two)` on replicas: `expected &GCounter, found &Replica<GCounter>`. Pass `two.state()`.
- Two sites with one id converge, but lose increments, adds and items. An id that counts the installs, or is 1 in every new one, does that. Draw 64 random bits from the system: `new_id` in
  [`examples/settings`](../examples/settings/src/main.rt) does.
- ``has no method `to_bytes` in scope``, ``has no member `from_bytes` ``: `use rejoin::Stored` is missing.
