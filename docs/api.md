# API

Every call with its types and what the compiler has proved about it. For a stranger who has the README and nothing else.

## Who calls what

A state is a plain value: `GCounter`, `PnCounter`, `LwwRegister<T>`, `LwwMap<K, V>`, `OrSet<T>` or `List<T>`. Edits go through a `Replica`, which pairs a state with
the id of its site, so `OrSet::new().add(5)` finds no method `add`. `merge` also works on a bare state, through the trait `Merge`.

| Type | Make | Edit (on a `Replica`) | Read |
|---|---|---|---|
| `GCounter` | `new()`, `from_counts(BTreeMap<u64, u64>) -> GCounter` | `increment(by: u64) -> Result<(), Overflow>`, `change() -> GCounter` | `value() -> u128`, `counts() -> &BTreeMap<u64, u64>` |
| `PnCounter` | `new()`, `from_parts(added: GCounter, taken: GCounter) -> PnCounter` | `increment(by)`, `decrement(by)`, both `Result<(), Overflow>`, `change() -> PnCounter` | `value() -> i128`, `added() -> &GCounter`, `taken() -> &GCounter` |
| `LwwRegister<T>` | `new()`, `from_written(Option<Written<T>>) -> LwwRegister<T>` | `write(value: T, now: u64) -> Result<(), Overflow>` | `value() -> Option<&T>`, `written() -> &Option<Written<T>>` |
| `LwwMap<K, V>` | `new()`, `from_bytes(..)` | `set(key: K, value: V, now: u64)`, `remove(key: K, now: u64)`, both `Result<LwwMap<K, V>, Overflow>` | `get(&K) -> Option<&V>`, `entries() -> &BTreeMap<K, Written<Option<V>>>`, `newest_time() -> Option<u64>`, `changed_by(&LwwMap<K, V>) -> Vec<&K>` |
| `OrSet<T>` | `new()`, `from_parts(BTreeSet<Entry<T>>, BTreeMap<u64, u64>) -> Option<OrSet<T>>` | `add(value: T) -> Result<(), Overflow>`, `remove(&T) -> bool` | `contains(&T) -> bool`, `values() -> Vec<&T>`, `entries() -> &BTreeSet<Entry<T>>`, `context() -> &BTreeMap<u64, u64>` |
| `List<T>` | `new()`, `from_bytes(..)` | `insert(index: usize, value: T)`, `set(index: usize, value: T)`, `move_to(from: usize, to: usize)`, `remove(index: usize)`, all `Result<List<T>, EditError>` | `items() -> Vec<Item<T>>`, `len() -> usize`, `get(usize) -> Option<&T>`, `id_at(usize) -> Option<Dot>`, `index_of(Dot) -> Option<usize>` |
| `Replica<S>` | `claim(id: u64, state: S) -> Replica<S>` | `merge(&mut self, other: &S)` | `id() -> u64`, `state() -> &S` |

`T`, `K` and `V` are `u8`, `u16`, `u32`, `u64`, `i64`, `bool`, `char`, `String`, `Dot`, a pair of such types, or a type of your own that is `Element` (see below). With `Element` alone you
can edit, merge and read. To save or send bytes, your type also needs `Pack`. An `Option` is `Pack` but no `Element`, so it can be a part of what you save and not a `T`, `K` or `V`. All types are `Clone` and `PartialEq`.
None has `Debug` or `Display`: print what you read. The proof of `==` is `same_sets` and its siblings in
[`examples/restore`](../examples/restore/src/lib.rt).

- The getters lend, and `from_counts`, `from_parts` and `from_written` take ownership. To rebuild from what you read, `.clone()` it. `from_bytes` only
  borrows its slice.
- A function that prints or uses files is `#[unconfined]`, as `main` in [`examples/hello`](../examples/hello/src/main.rt) is, unless you prove what it writes,
  as [`examples/sites`](../examples/sites/src/main.rt) does.
- `from_parts` of a set gives an `Option`: `None` if some entry's add is not in the context. That of `PnCounter` gives a value.
- `values()` gives each value of the set once, ascending, where `entries()` has an entry for each add, so a value that two sites added appears twice.
- `Overflow` is a unit struct with `Debug`. A list has `EditError` instead. An update whose number no longer fits returns it and changes nothing, so do not drop the
  `Result`: the compiler does not warn.

## Maps

A key of an `LwwMap` is a register of its own: the write with the later time wins, then the one with the higher site id, then the greater value. `set` and
`remove` write at the later of `now` and one past the last write of that key, so a site's own write always follows what it has seen, also if two clocks show the
same number. They return the change, a map with that one entry, and any site may merge it.

- A change holds one key, and nothing about the others. A site that has the earlier writes needs no more. One that starts from nothing, or that missed a change,
  gets a whole state: `other.state()`, or its bytes. Send one now and then, since you may not notice a loss.
- A counter's `change()` holds only the counts of the site that made it. To pass on what a site heard from others, send its whole state.
- `remove` writes that the key has no value, so an older `set` that arrives later does not bring it back. The entry stays for ever, and `entries()` shows
  it with `value: None`. `get` gives `None` for it, as for a key that was never used.
- `changed_by(&other)` lists the keys whose `get` will differ after `merge(&other)`, ascending, each once. Call it before the merge. A newer write of an equal value
  isn't listed, nor a removal of a key that reads as absent. Merge also if the list is empty: the later time decides which write wins from then on.
- A write from a clock far ahead wins over writes of its key by sites that have not seen it, until their clocks pass its time. `newest_time()` gives the largest
  time in a map, of removals too: compare it with your clock before you merge what you received. Allow for some difference: clocks differ, and a second write of a
  key at one time gets the next number.
- `Overflow` concerns one key, the one whose last write has the time 2^64 - 1. The others go on.

For the other types, compare `value()`, `values()` or `items()` before and after the merge.

## Lists

A `List<T>` is a list that several sites edit and reorder: tasks, a playlist, the lines of an order. Each edit takes an index into what `items()` shows now, and
returns the change, a small list that any site may merge.

<!-- example: examples/shopping/src/main.rt 21-25 -->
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
  that waits for a user keeps the id, and asks `index_of(id)` when the user has chosen. It gives `None` if the item was removed in the meantime.
- Two sites move one item: it stands where the later move put it, and only there. Two sites `set` one item: the later value stays. "Later" is by a number that the list counts itself,
  one past the greatest that the site has seen, so there is no clock to pass in. At equal numbers the greater place wins for a move, and the higher site id for a value.
- A removal is final. It wins over every move and value that other sites give the item at the same time, and a later `insert` of the same value makes a new item.
- What several sites insert at one place all stays. The tests show that what each site writes there in one go, forwards or backwards, stays together. For whole lists that is not proved, only for the places of the items: `docs/verification.md`, "Histories".
- `EditError::OutOfRange` means that the index is not in the list, and `EditError::Overflow` that the list has used the number 2^64 - 1. Then nothing changes. `remove` never overflows.
- A list compares and merges like the other types, so what was said of changes of a map holds: a change that got lost comes with the next whole state, and a site is never restored
  from a change.

Every reader makes the whole list first. So call `items()` once to draw a list, and don't call `get` for each index. A list keeps every place that an `insert` or a `move_to` ever gave
out, and a mark for each removed item, because an older change could otherwise bring back what a later one took away.

Measured on one core of a laptop, with texts of 12 bytes:

| List | Items | One insert | `items()` | Bytes of the state | Bytes of a change |
|---|---|---|---|---|---|
| one site, each item behind the last | 1,000 | 0.1 ms | 0.1 ms | 110 KB | 150 |
| | 5,000 | 0.6 ms | 0.6 ms | 550 KB | 150 |
| two sites that add behind each other in turns | 1,000 | 0.1 ms | 0.1 ms | 110 KB | 150 |
| | 5,000 | 0.6 ms | 0.6 ms | 550 KB | 150 |
| the same, each item on top | 5,000 | 0.6 ms | 0.6 ms | 670 KB | 150 |
| three sites, anywhere, each item moved once | 1,000 | 0.4 ms | 0.4 ms | 540 KB | 300 |
| | 5,000 | 3 ms | 3 ms | 3.3 MB | 500 |

So a list is pleasant up to some thousand items. In memory, 5,000 items that two sites added in turns take 0.85 MB. A place has 25 bytes for each step on the way to it in the tree. It has
one to three if sites add at one spot, in turns or not, and about ten in the last row, where each of the 5,000 items goes anywhere. One habit makes places long: two sites that in
turns put every item into the exact middle of the list. After 1,000 such items a place has up to 1,000 steps, an insert takes 4 ms, and the state has 13 MB.

## Saving and loading a state

`Stored` is a trait. With `use rejoin::Stored`, every type here has `to_bytes(&self) -> Vec<u8>` and `from_bytes(&[u8]) -> Option<Self>`. [`format.md`](format.md) has the bytes.

```rust
use rejoin::{LwwMap, Replica, Stored};
use std::string::String;

type Settings = LwwMap<String, String>;
```

A change and a whole state have the same type and go through the same two calls, but they serve two purposes:

| | What | When |
|---|---|---|
| Save | the whole state, `site.state().to_bytes()` | after an edit, and before the change goes out |
| Send | the change, `site.set(key, value, now)?.to_bytes()` or `site.change().to_bytes()` | after it is saved |

- Never restore a site from a change. Nothing in the bytes tells them apart, and what is missing comes back wrong: a site that forgot a removal
  takes the older value again when it arrives late.
- The site's own id is not in the bytes, though the ids of all writers are. Keep it beside the file.
- If the newest state is lost, an older one is not enough under the old id: the site would use counts and dots again that others have seen, and its new updates would be taken for
  old ones. Claim a new id, and merge a whole state of another site before you edit.
- To replace a file, write a new one, sync it and rename it, as [`examples/settings`](../examples/settings/src/main.rt) does. A file cut short is refused whole.

<!-- example: examples/restore/src/lib.rt 60-65 -->
```rattle
/// What was written reads back as the same state, for every type.
pub fn written_and_read<S: Stored>(state: &S) -> Option<S>
    ensures { result ≡ Some state.now }
{
    S::from_bytes(&state.to_bytes())
}
```

- What `from_bytes` accepts is a valid state, and the input is exactly its bytes. For anything else it returns `None`. With the types of this crate it always
  returns, doesn't panic, and reserves no memory for a length that the input only claims. With a type of your own, that also rests on your `Pack`.
- Bound the length of a file or a message before you read it into memory. A long input that is right is read whole, and every key and every site id in it stays in your state for ever.
- Read the bytes as the type that wrote them. They name `LwwMap`, but not `K` and `V`: a map of `u64` read as one of `i64` may be accepted.
- There is no checksum. A changed bit in a time or a count can give another valid state, so use one if your disk or network needs it.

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
/// The parts of a set go out as they are read, and come back through `from_parts`.
pub fn save_and_load<T: Element + Drop>(set: &OrSet<T>) -> Option<OrSet<T>> {
    OrSet::from_parts(set.entries().clone(), set.context().clone())
}
```

A state that you read from a peer or a disk may be wrong. `from_counts`, `from_parts` of a counter and `from_written` accept any parts. `OrSet::from_parts`
refuses an entry whose add the context does not cover. States from `entries()` and `context()` are proved valid, so for them it returns `Some`.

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
proved build of this repository, and the check of the documents compares each block with its file.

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
- Two sites with one id converge, but lose increments and adds. Give each site its own id.
- ``has no method `to_bytes` in scope``, ``has no member `from_bytes` ``: `use rejoin::Stored` is missing.
