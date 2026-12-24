# Format

What `to_bytes` writes and `from_bytes` reads. Every later version of rejoin reads these bytes.

A state is one byte that says what follows, and then its parts, with nothing between them and nothing after them.

| First byte | Type | Parts |
|---|---|---|
| 1 | `GCounter` | the map of counts |
| 2 | `PnCounter` | the map of what was added, then the map of what was taken |
| 3 | `LwwRegister<T>` | an option of a write of `T` |
| 4 | `OrSet<T>` | the set of entries, then the context, a map of counts |
| 5 | `LwwMap<K, V>` | a map from `K` to writes of an option of `V` |

A type whose format changes gets a new number, and the old number stays readable.

| Part | Bytes |
|---|---|
| `u8`, `u16`, `u32`, `u64` | 1, 2, 4 or 8 bytes, the lowest first |
| `i64` | the `u64` with the same bits (two's complement) |
| `bool` | `0` or `1` |
| `char` | its number, as a `u32` |
| `String` | how many bytes it has, as a `u64`, and then those, in UTF-8 |
| option | `0`, or `1` and then the value |
| pair | the first, then the second |
| write | the time and the site, each a `u64`, and then the value |
| entry of a set | the value, and then its dot: the site and the count, each a `u64` |
| map | how many entries it has, as a `u64`, and then each key with its value, the keys strictly ascending |
| set | how many values it has, as a `u64`, and then those, strictly ascending |
| map of counts | a map from sites to counts, both `u64` |

Ascending means by the `Ord` of the key. Entries of a set go by value, then by site, then by count. A type of your own that is `Pack` has the bytes that its impl gives it.

`from_bytes` refuses everything else: another first byte, input that ends early or goes on, a key out of order or twice, any other byte for a `bool` or an option, a number that is no `char`, text that isn't UTF-8, and a set with an entry that its context doesn't cover. So one state has one byte string.

The bytes do not say what `T`, `K` and `V` are. A map of `u64` read as a map of `i64` may be accepted, with other values. They have no checksum either: a changed time or count can be the bytes of another state.

## An example

An `LwwMap<String, bool>` in which site 1 set `"dark"` to `true` at time 10, and site 2 removed `"wide"` at time 300. A test compares it with what `to_bytes` gives.

<!-- example: src/tests/bytes.rt 11-20 -->
```rust
    0x05, // an LwwMap, in the first version of its format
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
