# API

Every call with its types and what the compiler has proved about it. For a stranger who has the README and nothing else.

## Who calls what

A state is a plain value: `GCounter`, `PnCounter`, `LwwRegister<T>`, `LwwMap<K, V>` or `OrSet<T>`. Edits go through a `Replica`, which pairs a state with
the id of its site, so `OrSet::new().add(5)` finds no method `add`. `merge` also works on a bare state, through the trait `Merge`.

| Type | Make | Edit (on a `Replica`) | Read |
|---|---|---|---|
| `GCounter` | `new()`, `from_counts(BTreeMap<u64, u64>) -> GCounter` | `increment(by: u64) -> Result<(), Overflow>`, `change() -> GCounter` | `value() -> u128`, `counts() -> &BTreeMap<u64, u64>` |
| `PnCounter` | `new()`, `from_parts(added: GCounter, taken: GCounter) -> PnCounter` | `increment(by)`, `decrement(by)`, both `Result<(), Overflow>`, `change() -> PnCounter` | `value() -> i128`, `added() -> &GCounter`, `taken() -> &GCounter` |
| `LwwRegister<T>` | `new()`, `from_written(Option<Written<T>>) -> LwwRegister<T>` | `write(value: T, now: u64) -> Result<(), Overflow>` | `value() -> Option<&T>`, `written() -> &Option<Written<T>>` |
| `LwwMap<K, V>` | `new()`, `from_bytes(..)` | `set(key: K, value: V, now: u64)`, `remove(key: K, now: u64)`, both `Result<LwwMap<K, V>, Overflow>` | `get(&K) -> Option<&V>`, `entries() -> &BTreeMap<K, Written<Option<V>>>`, `newest_time() -> Option<u64>`, `changed_by(&LwwMap<K, V>) -> Vec<&K>` |
| `OrSet<T>` | `new()`, `from_parts(BTreeSet<Entry<T>>, BTreeMap<u64, u64>) -> Option<OrSet<T>>` | `add(value: T) -> Result<(), Overflow>`, `remove(&T) -> bool` | `contains(&T) -> bool`, `values() -> Vec<&T>`, `entries() -> &BTreeSet<Entry<T>>`, `context() -> &BTreeMap<u64, u64>` |
| `Replica<S>` | `claim(id: u64, state: S) -> Replica<S>` | `merge(&mut self, other: &S)` | `id() -> u64`, `state() -> &S` |

`T`, `K` and `V` are `u8`, `u16`, `u32`, `u64`, `i64`, `bool`, `char`, `String`, `Dot`, a pair of such types, or a type of your own that is `Element` (see below). All types are `Clone` and `PartialEq`.
None has `Debug` or `Display`: print what you read. The proof of `==` is `same_sets` and its siblings in
[`examples/restore`](../examples/restore/src/lib.rt).

- The getters lend, and the `from_*` calls take ownership. To rebuild from what you read, `.clone()` it.
- `from_parts` of a set gives an `Option`: `None` if some entry's add is not in the context. That of `PnCounter` gives a value.
- `values()` gives each value once, where `entries()` has an entry for each add, so a value that two sites added appears twice.
- `Overflow` is a unit struct with `Debug`. An update whose number no longer fits returns it and changes nothing, so do not drop the
  `Result`: the compiler does not warn.

## Maps

A key of an `LwwMap` is a register of its own: the write with the later time wins, then the one with the higher site id, then the greater value. `set` and
`remove` write at `now`, or right after the last write of that key if the clock went back. They return the change, a map with that one entry. Merge it at the
other sites, or let them merge the whole state: both end the same.

- `remove` writes that the key has no value, so an older `set` that arrives later does not bring it back. The entry stays for ever, and `entries()` shows
  it with `value: None`. `get` gives `None` for it, as for a key that was never used.
- `changed_by(&other)` lists the keys whose `get` will differ after `merge(&other)`, ascending, each once. Call it before the merge. A newer write of an equal value
  isn't listed.
- A write from a clock far ahead wins until all clocks pass its time. `newest_time()` gives the largest time in a map: compare it with your clock
  before you merge what you received.
- `Overflow` concerns one key, the one whose last write has the time 2^64 - 1. The others go on.

For the other types, compare `value()` or `values()` before and after the merge.

## Saving and loading a state

With `use rejoin::Stored`, every type here has `to_bytes(&self) -> Vec<u8>` and `from_bytes(&[u8]) -> Option<Self>`. [`format.md`](format.md) has the bytes.

<!-- example: examples/restore/src/lib.rt 48-53 -->
```rattle
/// What was written reads back as the same state, for every type.
pub fn written_and_read<S: Stored>(state: &S) -> Option<S>
    ensures { result ≡ Some state.now }
{
    S::from_bytes(&state.to_bytes())
}
```

- What `from_bytes` accepts is a valid state, and the input is exactly its bytes. For anything else it returns `None`. It doesn't panic, and reserves no
  memory for a length that the input only claims.
- Read the bytes as the type that wrote them. They name `LwwMap`, but not `K` and `V`: a map of `u64` read as one of `i64` may be accepted.
- There is no checksum. A changed bit in a time or a count can give another valid state, so use one if your disk or network needs it.
- The id of the site is not in the bytes. Keep it beside them, and save a state before you send it: a site that comes back with its id and an older state
  makes updates that others take for ones that they have seen.
- To replace a file, write a new one and rename it, as [`examples/settings`](../examples/settings/src/main.rt) does. A file cut short is refused whole.

## Building a state from its parts

For a format of your own, send what the getters give you, and rebuild with the `from_*` calls. An `LwwMap` has none: use its bytes.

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
other.merge(one.state());` for `GCounter`, `PnCounter`, registers and sets of unsigned numbers or `String`, and maps in which
keys and values are both unsigned numbers or both `String`. With plain `auto`, the same functions
stop at open goals for counters and sets (`has goals that its tactic doesn't prove`). The rule set has the instances of `exchanged` and
`values-added` for these types. For another type, write the same line: `exchanged (set_lemmas.laws order exact)`.

Names of specs in your code are `Rattle.rejoin.specs...`, not `specs`, which in your crate is your own:

<!-- example: examples/restore/src/lib.rt 6-6 -->
```rattle
ghost { from Rattle.rejoin.specs.OrSet use IsValid };
```

[`examples/restore`](../examples/restore/src/lib.rt) uses `IsValid` in the `ensures` of a function that rebuilds a set. Every example here builds in the
proved build of this repository, and the check of the documents compares each block with its file.

## A type of your own

A register, a set or a map holds any `Element`: `Ord + Clone + ExactClone`, with the proof that values that tie in the order are equal. For a struct that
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

Without the proof of `exact`, the build stops: `this impl owes Element's exact ...; export impl-Element-for-Cell-exact from specs/Impls.antt, or from
proofs/Impls.antt if it is only a proof`. Claims about `contains` of such a set, such as "a value that was added is there", need a proof that
your order is total, which `auto` does not find; the library has them for numbers and `String` only.

## Mistakes

- A missing `ghost { from Rattle.rejoin.specs ... }`, or `specs.X` in its place, gives `... is not in scope`.
- A `proofs/Lib.antt` without the `default_tactic` line leaves every `ensures` of yours open.
- `one.merge(&two)` on replicas: `expected &GCounter, found &Replica<GCounter>`. Pass `two.state()`.
- Two sites with one id converge, but lose increments and adds. Give each site its own id.
