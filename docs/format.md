# Format

What `to_bytes` writes and `from_bytes` reads.

A state is one byte that says what follows, and then its parts, with nothing between them and nothing after them.

| First byte | Type | Parts |
|---|---|---|
| 1 | `GCounter` | the map of counts |
| 2 | `PnCounter` | the map of what was added, then the map of what was taken |
| 3 | `LwwRegister<T>` | an option of a write of `T` |
| 4 | `OrSet<T>` | the set of entries, then the context, a map of counts |
| 5 | `LwwMap<K, V>` | a map from `K` to writes of an option of `V` |
| 6 | `List<T>` | the clock, a `u64`, then the map from items to slots of `T`, then the seats: a map from items to slots of places |
| 9 | `(A, B)` | byte length of the left state as a `u64`, then both complete states in order, each with its tag |

The first byte is the number of the format, and a format never changes under its number. `from_bytes` reads exactly the format of its type. If a type ever needs another one, that gets another number, and the old bytes get a call of their own.

| Part | Bytes |
|---|---|
| `u8`, `u16`, `u32`, `u64` | 1, 2, 4 or 8 bytes, the lowest first |
| `i64` | the `u64` with the same bits (two's complement) |
| `bool` | `0` or `1` |
| `char` | its number, as a `u32` |
| `String` | how many bytes it has, as a `u64`, and then those, in UTF-8 |
| option | `0`, or `1` and then the value |
| pair | the first, then the second |
| `Vec` | how many values it has, as a `u64`, and then those |
| write | the time and the site, each a `u64`, and then the value |
| dot, also the id of an item | the site and the count, each a `u64` |
| entry of a set | the value, and then its dot |
| slot | `0` if the item is removed, or `1` and then the write of its value or its place |
| place | the number of the way where it starts, a `u64`, and then a `Vec` of the steps after that |
| step | `0` for left or `1` for right, then the site and the time of the write that put the item there, each a `u64`, and then the item |
| map | how many entries it has, as a `u64`, and then each key with its value, the keys strictly ascending |
| set | how many values it has, as a `u64`, and then those, strictly ascending |
| map of counts | a map from sites to counts, both `u64` |

A type of your own that is `Pack` has the bytes that its impl gives it.

## Places that share a way

The place of an item is a way through a tree, from the root down: a list of steps. Many places start alike, so a state or a change writes each way once. The ways have numbers. The empty
one is 0. The others get 1, 2, 3 and so on while the seats are read in their order: each step after the start of a place makes the next way, which is the one before it and that step.

A place starts at the longest way on it that has a number at that moment, and then has the steps that are left. That can be none, if an earlier place went through this one. So a list has one
spelling. The numbers hold in this state or change alone: a reader needs nothing that it read elsewhere.

For example, let A, B and C be steps that end in the first, second and third item, by their ids. The first item has the place B A, the second B, and the third B C. The seats are then written as

| Seat | Starts at | Steps after it | Ways that get a number |
|---|---|---|---|
| first item, B A | 0 | B, A | B is 1, B A is 2 |
| second item, B | 1 | none | none |
| third item, B C | 1 | C | B C is 3 |

A seat has two times. The one of its write, before the place, decides which of two seats of an item stays: the later one. The ones in the steps say when each item was put there, and decide the
order of steps that start from one way. In a seat that an edit wrote, the last step has the site and the time of that write. A reader doesn't check that, and accepts a seat where they differ.

## Order

Ascending means by the `Ord` of the type, so that order is a part of the format, as the bytes are. It also decides ties: of two writes with one time and one site, the greater value stays.

| Type | Order |
|---|---|
| `u8`, `u16`, `u32`, `u64`, `i64` | as numbers, so -1 comes before 1, though its bytes are greater |
| `bool` | `false`, then `true` |
| `char` | by its number |
| `String` | byte by byte in UTF-8, and a text before each longer one that begins with it |
| pair | by the first, then by the second |
| dot | by site, then by count |
| entry of a set | by value, then by site, then by count |
| option, in a tie of a map's writes | a removal, then the values in their order |
| slot | writes by time, by site and by value, and then a removal |
| step | left, then right; right ones by site, by time and by item, the lowest first, and left ones by the same, the highest first |
| place | by the first step in which two places differ. If one goes on where the other ends, it comes before if its next step is left, and after if that is right |

A type of your own has to keep its order as it keeps its bytes. If the order is derived, that is the order of its fields. To change it, use a new type: [`api.md`](api.md#a-type-of-your-own).

## What is refused

`from_bytes` refuses everything else: another first byte, input that ends early or goes on, a key out of order or twice, any other byte for a `bool` or an option, a number that is no `char`, text that isn't UTF-8, and a set with an entry that its context doesn't cover. So one state has one byte string.

The context covers an entry if the entry's count is at most the count that the context has for its site, or 0 if it has none for that site. Two kinds of sets pass that no `add` makes. An entry with the count 0 is always covered, and a merge with a set that lacks it drops it. And two values may have the same dot. Both are valid states: merging them obeys the same laws.

The clock of a list is at least the count of each item that the list or a step names, the time of each write and the time of each step. Site ids, lengths and the numbers of ways are not
compared with it, so a list with the clock 0 can name sites and have ways. The last step of a place names the item that has
the place, so no two items have the same one. `from_bytes` refuses a list that breaks either rule, a place that starts at a number that no way has yet, and one that spells out a step though
the way with it has a number. An item may have a value and no place, or a place and no value: a change of a list is like
that. Such an item isn't shown. Other places are accepted, also those that no `insert` would choose, and a clock that is ahead of all numbers.

The bytes do not say what `T`, `K` and `V` are. A map of `u64` read as a map of `i64` may be accepted, with other values. They have no checksum either: a changed time or count can be the bytes of another state.

## Two examples

An `LwwMap<String, bool>` in which site 1 set `"dark"` to `true` at time 10, and site 2 removed `"wide"` at time 300. A test compares both examples with what `to_bytes` gives.

<!-- example: src/tests/bytes.rt 14-23 -->
```rust
    0x05, // an LwwMap
    0x02, 0, 0, 0, 0, 0, 0, 0, // two entries
    0x04, 0, 0, 0, 0, 0, 0, 0, 0x64, 0x61, 0x72, 0x6b, // a key of four bytes, "dark"
    0x0a, 0, 0, 0, 0, 0, 0, 0, // written at time 10
    0x01, 0, 0, 0, 0, 0, 0, 0, // by site 1
    0x01, 0x01, // Some, true
    0x04, 0, 0, 0, 0, 0, 0, 0, 0x77, 0x69, 0x64, 0x65, // "wide"
    0x2c, 0x01, 0, 0, 0, 0, 0, 0, // written at time 300
    0x02, 0, 0, 0, 0, 0, 0, 0, // by site 2
    0x00, // None: a removal
```

A `List<char>` in which site 2 put in `'m'` and `'n'`, and site 1 moved `'m'` behind `'n'` and then removed `'n'`.

<!-- example: src/tests/bytes.rt 28-50 -->
```rust
    0x06, // a List
    0x03, 0, 0, 0, 0, 0, 0, 0, // the clock: the greatest number is 3
    0x02, 0, 0, 0, 0, 0, 0, 0, // two items
    0x02, 0, 0, 0, 0, 0, 0, 0, 0x01, 0, 0, 0, 0, 0, 0, 0, // the one that site 2 made, with the count 1
    0x01, // it is kept
    0x01, 0, 0, 0, 0, 0, 0, 0, 0x02, 0, 0, 0, 0, 0, 0, 0, // its value was written at time 1, by site 2
    0x6d, 0, 0, 0, // "m"
    0x02, 0, 0, 0, 0, 0, 0, 0, 0x02, 0, 0, 0, 0, 0, 0, 0, // the one that site 2 made, with the count 2
    0x00, // it is removed
    0x02, 0, 0, 0, 0, 0, 0, 0, // the places of two items
    0x02, 0, 0, 0, 0, 0, 0, 0, 0x01, 0, 0, 0, 0, 0, 0, 0, // the item of site 2 with the count 1
    0x01, // it has a place
    0x03, 0, 0, 0, 0, 0, 0, 0, 0x01, 0, 0, 0, 0, 0, 0, 0, // since time 3, by site 1
    0, 0, 0, 0, 0, 0, 0, 0, // a place that starts at the way 0, which is empty
    0x02, 0, 0, 0, 0, 0, 0, 0, // and has two steps after it, which get the numbers 1 and 2
    0x01, // right
    0x02, 0, 0, 0, 0, 0, 0, 0, 0x02, 0, 0, 0, 0, 0, 0, 0, // put there by site 2 at time 2
    0x02, 0, 0, 0, 0, 0, 0, 0, 0x02, 0, 0, 0, 0, 0, 0, 0, // the item of site 2 with the count 2
    0x01, // right of that
    0x01, 0, 0, 0, 0, 0, 0, 0, 0x03, 0, 0, 0, 0, 0, 0, 0, // put there by site 1 at time 3
    0x02, 0, 0, 0, 0, 0, 0, 0, 0x01, 0, 0, 0, 0, 0, 0, 0, // the item of site 2 with the count 1
    0x02, 0, 0, 0, 0, 0, 0, 0, 0x02, 0, 0, 0, 0, 0, 0, 0, // the item of site 2 with the count 2
    0x00, // it has none, since it is removed
```

## Document

| First byte | Use | Rest |
|---|---|---|
| 7 | local checkpoint | document, generation, schema, writer, whole state |
| 8 | packet | document, generation, schema, writer, whole state |

The four numbers are u64s, lowest byte first. The state starts at byte
33 counting from zero. It includes its own format number as above.
There is no change to the bytes that Stored writes and reads.

Agree on the three scope numbers before opening a file or receiving a
packet. Give a new schema number to a different choice of types, order
or time unit, even when the bytes look alike. The writer identifies the
last session at the sending site. It says nothing about which earlier
edits the state includes. Reuse of an old writer anywhere can lose work.

A packet cannot stand in for a local file. Use an authenticated channel
and protect files from replacement. Changing one byte can give another
legal message, including one with a different scope.

## Journal

This optional local file wraps saves. It is separate from the bare state, document file and packet formats.
Select it explicitly. All integers here are unsigned 64-bit little endian. Every frame is as follows.

| Field | Bytes |
|---|---|
| Length twice | Size of the body in bytes, repeated immediately |
| Body | Tag 10 (one byte), offset of this frame from byte zero, zero or more commands, checksum |

Begin with an empty file image and checksum zero. The opening frame gives a checkpoint. Append one frame per
save. Concatenate the outputs of its commands to make the next image. All copies read the preceding image.
Each command starts with a source and a positive count.

- Source `2^64 - 1` means the next count bytes of the command stream are literal. Emit them.
- Any other source is an offset. Emit count bytes from there. Copy ranges must fit, ascend and never overlap.

For every byte of the body before its checksum, XOR it into the low byte of the running checksum, then multiply
by 1099511628211 modulo 2^64. Store the result and carry it to the next frame. Check both lengths, the tag,
offset, checksum and every command. A missing interior frame changes the next offset. Reordering or splicing
also disrupts the checksum chain. Collisions are possible. This is no defence against forgery.

A cut in a header or body is an explicit incomplete tail. Disagreement between lengths or any invalid complete
body stops recovery with a damage error. Never resynchronize by looking for a plausible next tag. Duplicating
the length catches a single damaged length before trusting it. Damage to both can look like a cut. Loss of
whole frames at the end is indistinguishable from an older file. Keep a separate record or another copy
if you must detect rollback. [How to recover](api.md#appending-saves).
