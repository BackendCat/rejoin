# Verification

What is proved about rejoin, what the proofs rest on, and how to run every check again.

## Theorems

The build proves that the code computes the definitions in `specs/`, and that every function returns and none panics. For a
function that calls the code of a type of yours (`Ord`, `Clone`, `Pack`), that holds if your code returns too. An
update whose number no longer fits returns `Overflow` and changes nothing (`ensures outcome` of `increment`, `decrement`,
`write`, `add`, `set` and `remove` of a map). An edit of a list can also be `OutOfRange`. A program can still run out of heap or stack. The statements below are lemmas in `specs/Lemmas/`,
about those definitions. Most are stated for valid states; `merge` hands its caller `valid` of both inputs (`are_valid`),
and the constructors `from_counts` and `from_parts` promise it of what they build. So does `entries()` and `context()` of an `OrSet` that a caller was given, so a caller does not prove it.

| Statement | Lemma or clause |
|---|---|
| Merging commutes, associates and is idempotent on valid states, for every type. | `laws` of `Merge` |
| Sites that have seen the same updates hold equal states, whatever the order, the repeats and the route. "The same" is said below. | `converges` |
| Each update of the library is such an update. A history takes merges as they are. | `increment-reaches`, `decrement-reaches`, `write-reaches`, `add-reaches`, `remove-reaches`; for a map, `merges` of `Writes` with `change-reaches`, and for a list `merges` of `Edits` with the same |
| Two sites that grow from one state, with no id on both sides, lose no increment: the merge holds the common total and both sides' increments. | `no-lost-increments`, `no-lost-updates` (`PnCounter`) |
| With one id on both sides, a counter keeps only the larger sum. | `shared-site-keeps-larger` |
| After an `add v` that returned `Ok`, a value is in the set exactly if it is `v` or was there. | `values-added`, `addition-spares` |
| After `remove v`, a value is in the set exactly if it was there and is not `v`. | `values-removed`, `removal-spares` |
| An add that one side holds and whose dot the other never saw is in the merge, and so is its value. If two sites share an id, or one was set back, a new add can have a dot that others have seen. | `unseen-add-wins`, `unseen-value-wins` |
| An add that a merge lacks because of a removal was held by the remover. | `removal-takes-seen` |
| `values()` of a set lists each value that it contains and no other, ascending, each once. | `are-values`, the clause of `values` |
| A state that the remover had already merged cannot bring the value back. | `removal-stays-merged` |
| A map after a `set` or `remove` that returned `Ok` is the map before, merged with the change. The key reads as written, every other key as before, and an error means that no later time fits. | `writes`, the clause `outcome` of `set` and `remove` |
| `changed_by` lists exactly the keys that read differently after the merge, ascending, each once. | `are-changed`, the clause of `changed_by` |
| A list after `insert`, `set`, `move_to` or `remove` that returned `Ok` reads as the old one with that edit at the index that the caller gave, and is the old one merged with the change. The change is the one of `specs/List.antt`, the index was in range, and the item of an `insert` has a new id of this site. | `inserts`, `sets`, `moves`, `removes`; the clauses `outcome`, with `Inserts`, `Sets`, `Moves` and `Removes` of `specs/List.antt` |
| `items()`, `len()`, `get`, `id_at` and `index_of` read one and the same list. | their clauses, all about `entries` |
| A list shows an item once, whoever moved it. An item with a value and a place that was not removed is shown. | `shown-once`, `living-is-shown` |
| An item that one side removed is in no merge with that side. | `removal-stays` |
| Once a site has seen a removal of an item, in a change or a state, no later state of it shows the item, whatever else it sees and by whatever route. | `removed-for-good` |
| The place of a new item is after its lower neighbour and before the higher one, whatever the two are. | `between-them` |
| Two sites insert and move items into one gap of a list, each in any order, next to the ends of the gap or to what it put there itself. Then all places of one site are before all places of the other. The two ends are the same for both, the numbers in them are at most the clock with which each starts, and neither hears of the other's items. It is about places: that two histories of edits give out such places is not a theorem. | `gaps-do-not-mix` |
| The `change()` of a counter, merged into any valid state, gives the larger of the two counts of this site and leaves the other sites' counts. | `share-brings`, the clause `brings` of `change` |
| A change counts as seen like a whole state does, so sites that have heard the same changes and states hold equal states. | `change-reaches` |
| Reading the saved places of a list gives the same places. | `reads-back`, the clauses of `shorten` and `lengthen` in `src/seats.rt` |
| A way that the places of a list share is saved once. | the clause of `shorten`, which gives `shorts` of `specs/Seats.antt`; `Holds`, `holds-one` and `none-behind-new` in `specs/Lemmas/Seats.antt`; `shared_once` and `branches_once` in `specs/Examples.antt`. It is what `shorts` says and not a theorem about the count of steps, and `reads-back` alone would allow every way to be spelled out |
| `from_bytes` of what `to_bytes` gave is that state. What it accepts is valid, and the input is exactly the bytes of what it returns, so each state has one byte string. | the clauses `back` and `accepts` of `Stored`; `written_and_read` and `received` in `examples/restore` |
| `==` on two states is true exactly if they are equal, for every type. | the clauses of `same_sets`, `same_registers`, `same_maps`, `same_lists`, `same_counters`, `same_pn_counters` in `examples/restore` |
| Two writes that tie in time, site and value are equal, so both sides keep the same one. | `written-exact` |

Two sites have seen the same updates if they started from the same states and the same set of concrete states reached them: whole states
and changes that sites made, each with its own numbers. Two writes of one value at different times are two updates. A site that
starts from a state that the other never saw has seen more.

That `from_bytes` refuses input that is cut short or goes on is not in the clauses of `Stored` alone. They say that accepted input is the bytes of
the state. It follows for the six types from how they are built: `back` of `Pack` holds whatever follows a value, so one value's bytes are never the
beginning of another's, and `untagged` in `src/stored.rt` accepts only if nothing is left. This speaks of bytes that are missing
or added at the end. A changed count, length or flag in the middle can give the bytes of another state, and then it is accepted as that.

`Merge` carries `laws` as a ghost member, so an implementation without the proof does not pass the proved build. An
unproved build checks neither `laws` nor an element's `exact`. Convergence needs no unique ids. An increment that returned
`Overflow` was never made. `contains` promises `has_value`, and `add` and `remove` promise `added` and `removed` of
`specs/OrSet.antt`.

## Examples

The program in the README is `examples/hello`: it prints, so it is `#[unconfined]` and not proved beyond safety. `examples/sites` has the
same two cases, a counter that hears of the same state twice and a set where one site removes a value while another adds it again, with a
proof of what they hold. It prints one line and exits with 0 (`bazel run //examples/sites:sites`), and its proof says that the sites agree
and that it writes nothing but that line. `examples/agree` proves that two sites of each type agree after merging both ways, with only the
rule set `with_states` of `specs/Lemmas/Auto.antt`; `examples/element` is a type of your own that is an `Element` and `Pack`.
`examples/settings` writes files and prints, and `examples/shopping` prints, so like `hello` they are not proved beyond safety. `check/all.sh` runs `hello`, `shopping`, `sites` and `settings`
and compares what they print with `expected.txt`, and `settings` has to fail in a folder that it did not make.

`fits` in the clauses of `Pack` and `Stored` says what the model of a type leaves open: a count is a natural number there, and `fits` puts it
below 2^64. `to_bytes` promises it of every state that a program can hold, so a caller never has to prove it.

Anything that is `Merge` can be exchanged, and the proof comes with the trait:

<!-- example: examples/exchange/src/lib.rt 8-13 -->
```rattle
pub fn exchange<S: Merge>(one: &mut S, other: &mut S)
    ensures { one.new ≡ other.new }
{
    one.merge(other);
    other.merge(one);
}
```

`check/all.sh` fails if a block of code in the README or in `docs/` that names its file drifts from it. The workflow on GitHub leaves that comparison out, and with it the check of what
the examples print, the AnTT check and the broken definitions: run `check/all.sh` before a release.

## Histories

[`History.Run`](../specs/History.antt) starts every site at the same valid base.
Sites have natural number ids. A run has any finite number of steps. Each prefix is
itself a run. Each step commits one successful edit, publishes a batch, accepts
sent data or recovers a site. Routes, omissions, delay and duplication are free.
`online` admits any sent packet at any site. A cut can occur between any two steps.
Private work discarded before commit and calls that fail without changing state
need no step.

An edit records the writer, the actual prior state and its contribution. Use
[`Edits`](../specs/Lemmas/Edits.antt) with `CounterHistory.Edit`, `CounterHistory.SignedEdit`,
`Write`, `MapEdit`, `SetHistory.Edit` or `ListEdit`. These lemmas show that the
contribution is valid and merging it gives the API result. Registers and sets
contribute the new state, maps and lists the returned change, counters the
writer's cumulative share. Whole states travel too. A batch can combine retained
contributions. Its history is the union of its inputs, with duplicates allowed.
The lists of contributions, sends and edits are proof records. The caller does
not have to store them.

- [`History.safe`](../specs/Lemmas/History.antt) derives `Reached` and a source
  for each contribution at every device and in every packet. `agree` and
  `same-view` compare arbitrary sites in any two runs with the same base and
  set of contributions, including local ones. Equality of views alone need not
  mean equality of states.
- `made-here`, `delivered` and `retained` show that after any continuation,
  merging an earlier contribution again changes nothing. `least` bounds the
  state by every valid upper bound on those inputs. `saved-before-send` shows
  that even a batch is covered at publication.
- From empty, [`Origins`](../specs/Lemmas/Origins.antt) traces each register or
  map write and separately the value and place of a displayed list item to
  actual edits. [`SetHistory.added-somewhere`](../specs/Lemmas/SetHistory.antt)
  follows a value through states that carried it to an add.
- From empty, [`Sums.value` and `signed-value`](../specs/Lemmas/Sums.antt)
  give the total and the two totals whose difference is the signed value.
  Sum over the edits once each. For each writer and direction, include a gain
  if the resulting count is at most the largest received for that writer and
  direction. `amount` identifies the gain with the argument to the call.
  A single later count can cover many earlier increments.
- `resume-iff` and `restart-iff` prove the [recovery rule](#commit-and-recovery)
  at any cut, before assuming a legal restart. [`Rollback`](../specs/Lemmas/Rollback.antt)
  checks both failures and the repair. The mutation in
  `tests/refused/specs/history-rollback.patch` admits an uncovered restart
  and breaks the induction in `advance`.

The stronger set statement that precisely the seen adds unobserved by any seen
removal determine membership is still tested against an independent log.
`check/src/history.antt` checks short histories of sets and counters up to five
steps with two sites and a few values.

For lists, `gaps-do-not-mix` speaks of the places that two sites give out in one gap. That the merged list then shows two blocks is tested
(`what_two_sites_write_into_one_gap_stays_together`, `what_two_sites_move_into_one_gap_stays_together`, and `one_gap` in `specs/Examples.antt`). The premises matter:
[`api.md`](api.md#lists) has them, with two histories that break them. No check goes through every short history of lists.

All types are tested on random histories of three to five sites against a log, in `src/tests/` (`counters_agree_with_the_log`,
`registers_agree_with_the_log`, `sets_agree_with_the_log`, `maps_agree_with_the_log`, `lists_agree_with_the_log`). For a map the log also decides the time and the site of each key's
last write, and for a list which value and which place of each item wins. That log takes the places that the library gave out, and asks the library which of two comes first. The order of places and
the choice of a new one are checked apart from it: they are proved against `specs/Place.antt`, and `the_order_of_places_stays` and `specs/Examples.antt` have fixed cases. `changes_alone_are_enough` sends only the changes of maps and lists, also to a site that starts from the empty state, and compares with the log.
`sites_that_share_an_id_still_converge` compares the sites with each other and not with the log, since shared ids lose updates. The tests themselves
are not proved. `src/tests/bytes.rt` holds the bytes of a state of each type, of each kind of value and of the order of each key type, written
without `Pack`. For a list it also has bytes that spell a shared way in another way, which are refused, and a file of 1.6 MB whose places have 200 million steps if each
is spelled out. It cuts and mangles the bytes of random states: what is accepted has to give the same bytes again.
`src/tests/lifetime.rt` has short histories of what goes wrong between the calls: a list that is rebuilt while old messages are on their way, a merge that was not saved, an edit that is repeated. They show
what the library does then, and why `docs/guarantees.md` asks a program to avoid it.
`src/tests/years.rt` runs devices with a file each through random years: crashes on both sides of a save, old copies with a packet that need not cover them, and devices that
start with bare files of 0.3 and go over later. A model knows what each copy has seen, and every view has to agree with it.
[`tests/years.py`](../tests/years.py) does the same from outside, with a program over documents, journals and bare states, and with devices that run another release for a while.
Its model knows only which edits each device had seen. 1,152,000 lives with 0.5.0, 0.4.0 and 0.3.0 side by side broke no promise. A life that fails is cut down to the steps that
it needs. `tests/years/faults.py` plants seven faults that show only over time, and all are found.

`src/tests/states/` holds what each version since 0.2.0 saved, written by the program `tests/states` when built with that version. This version has to read it, go on from it and
save it as the same bytes.

### Commit and recovery

The exact form of rules 2 and 3 in [guarantees.md](guarantees.md#your-part). A state D covers C if merging C into D leaves D as it was, with all its clocks, counts and marks of removals.

- A site may show, acknowledge or send only what is part of a state that is on the disk.
- Let C be what a site had saved last, B an older copy of it, and R what others sent since, merged. Then D = merge(B, R) is exactly merge(C, R), as if nothing had happened, if and only if D covers C.
  Without R, only C itself will do.
- You don't have C when you need this. A file that reads well, or the answer of some peer, doesn't show that D covers it. What shows it is a log that survived, or a peer that is known to have received all.
- If D doesn't cover C, the site has to go on under a new id. It then counts as a new site that has heard B and R.

## Document histories

The [handle](../src/document.rt) owns one Replica. Its successful edits
consume it. A Pending has no send, view or edit method. Its only call
`saved` returns the exact next Document. Both the old handle and the
pending one are used up. This is how the type checker enforces the
order. The application tells the truth about durable replacement.

[Calls](../specs/Sessions.antt) describes one scope at commit boundaries.
A save counts at replacement, even when the process dies before reporting
success. A refused call, a read or a private candidate lost before
replacement leaves the same history. A crash can occur after any prefix.
The proofs use one slot per writer and keep retired slots for reasoning.
The program needs only its own latest file and a fresh id on restart.

- [Document](../specs/Lemmas/Document.antt) connects the contracts to the
  history. `Ready` identifies the file and returned handle with the
  same disk state. `sent` identifies the bytes that `receive` reads.
  [Effects](../specs/Lemmas/Effects.antt) gives each successful edit a
  valid contribution that joins to the new state. The handle sends
  only whole states.
- [Sessions](../specs/Lemmas/Sessions.antt) proves `once`, `unused`
  and `retired`. Given fresh allocations, each new writer starts with
  an untouched slot. The previous writer cannot edit again. `history`
  maps every prefix to a Run. A restart counts as a private transfer
  of the last file to the new writer. This extra logical packet needs
  no network send. A covered repair gives exactly what receiving
  before the crash and opening the latest file would give.
- `source` finds a current writer for each saved contribution.
  `settled` constructs the final exchange from sends and receives,
  in any order and with repeats. `merged-all` says the result covers
  every saved edit. It asks for every current writer, also one whose disk is lost. `merged-some` asks for
  none: whatever any copy in the exchange has seen is in the result.
  `uncovered` is the restore from an old copy whose packet need not cover the lost file. It counts as a new
  writer that hears two packets, since a copy put aside is a packet to oneself. So all of this goes on for everybody else. `after-exchange` and `both-after-exchange` in
  [SavedCounts](../specs/Lemmas/SavedCounts.antt) sum gains over the
  edit log for the unsigned counter and both sides of the signed one.
  [Restart](../specs/Lemmas/Restart.antt) checks five, crash before
  sending, two more under a fresh writer, duplicate delivery and seven.
- Several edits with one save are several `save` steps at one moment. No packet leaves in between, so it is a
  history like any other.
- `body` checks the role and all three scope fields before decoding
  the state. `receive.foreign` returns the exact old handle on mismatch,
  even for an arbitrary payload. `open` checks file and repair separately.
  `Why` says what each reason means: the scope that a refusal names is the one
  in the bytes, and `UsedWriter` is said only of a good file. `Damaged` promises
  no more than that the role fits.
- `adopt` gives what `latest` asks for, with the state of the old writer. That
  holds for a site that sent whole states. If it also sent small changes, its
  former life is a `Run` of the section above, and only the laws of merging
  carry over: the state is the same, so it merges as before.
  The [tests](../src/tests/document.rt) repeat the histories in lifetime
  and include wrong roles, forged messages, collisions and truncation.

## Pairs and journals

For pairs, validity is the conjunction of both predicates. `Pair.laws` proves closure, commutativity,
associativity and idempotence component by component. The `Merge` implementation uses that result.
The pair `Stored` contracts apply the two component contracts to disjoint, exact slices. `Pair.parts`
proves the split from the left length. Its length must fit in a `u64`, which the writer proves.
The state and document round trips compose at any depth.

A draft stores siblings outside the editable replica. Its contracts preserve the writer and every
sibling along the path. `unchanged` and `extend` in [Pair](../specs/Pair.antt) combine zero or more
leaf effects. `together` combines the two effects for the same writer. `finish` gives `New`, and
`commit` uses that and those effects with `Document.saved`. It produces a single event in `Calls`
and a single `Ready` file. `covered` projects `merged-all` onto both fields of the same final state.
All the generic crash, restart and old-copy theorems above apply with those pair laws. They depend
on the durability and exchange assumptions above. `upgrade` proves that adjoining the same valid
initial state to each old state preserves the old join. It does not convert a wire message.

The journal is proved from the calls that a program makes. [Journal](../specs/Journal.antt) says what bytes are: `Written raw end` holds if `raw` is a nonempty sequence of frames, each with changes that build the
next file from the one before, and `end` has the last file, the length and the checksum.

- `start` and `append` keep `Written`, and `end` has the file that you gave them.
- `latest` gives that file for all bytes that are `Written`. After such a sequence, a nonempty proper prefix of another frame gives `Cut` with the file before. Losing an entire append leaves no trace.
- [`after_a_crash`](../examples/restore/src/lib.rt) puts them together without a word about frames: whatever part of an append is on the disk, a program reads the new file, the old one, or `Cut` with the old one.

- Conversely, `accepts` requires a `Written` history for every success.
- `damaged` uses [DamagedAt](../specs/Integrity.antt). After zero or more
  valid steps, a tag-10 body with an offset and checksum returns the preceding
  file in `Damaged` if either field is wrong. `Stream` requires matching lengths
  throughout, including later frames. Only the last header (under 16 bytes)
  or body may be short. A later mismatched length pair falls outside this result.

The crash model keeps synced bytes intact and allows a prefix of the final append.
Tests also change individual bits in a middle frame, remove a frame, write zeros
and splice frames. A checksum can miss changes. A document file or packet has
no checksum at all.

[`tests/crashes.py`](../tests/crashes.py) runs [`examples/notes`](../examples/notes/src/main.rt) on two devices with real files, and stops it at every byte of each write, also while it recovers. It ran 200 histories with
448,000 stops before the release; no acknowledged edit was missing, and none was there by half. [Random histories](../src/tests/pair/crashes.rt) do the same in memory for two and three devices, with an upgrade in between, in each run of the tests.

## Outside the proofs

- Authenticity and corruption. A hostile peer can send a valid state that covers every add and so
  empties everyone's set for good.
- Eventual delivery. The proof allows a packet to be lost forever.
- Clocks. The laws of the register and the map hold for any times. A site with its clock an hour ahead wins over the
  writes of sites that have not seen its write, until their clocks pass it; a site that has seen it writes a later time at
  once: the later of its clock and one past the last write. At equal times the higher site id wins. A write with the largest time
  makes every later one return `Overflow`. In a map all this holds for each key by itself, and the other keys go on.
- Allocation of fresh ids. Document refuses the last writer in the
  file. It cannot see independent allocations on other devices.
- Storage and transport. The program locks, saves, acknowledges and
  retries. It has to know when a file is the latest or when a repair
  covers missing work. A fresh id does not establish either fact.
  [Recovery](api.md#after-a-restart-or-a-restore) applies to Replica too.
- Growth. Each id stays in a counter and in a set's context for ever, and each key in a map. Entries of a set go when they are removed. A list keeps a mark
  for each removed item.
- What the bytes mean. A Document checks the agreed schema number.
  It cannot check that your program chose the right number. Bare
  states carry no type name. Neither format has a checksum or signature. That `docs/format.md` says in words what
  `specs/Stored.antt` says in AnTT is checked by tests of fixed bytes, not proved. The proofs hold for any format in which each state has bytes of its own,
  so they would not notice a change of the format: those tests and the closed cases in `specs/Examples.antt` do.
- `Pack` for a type of your own: its proof is part of your build, not of this one. What an `unpack` of yours reserves or how long it takes is not
  checked. If it trusts a length that it reads, `from_bytes` does too.
- Time and memory of any call. The costs under "Scope and costs" are read off the code, not proved. `from_bytes` does not limit the
  input: a caller bounds the length of a message before it reads it into memory, and how many keys and sites it lets in.

## Scope and costs

- Each successful Document edit, receive or open serializes the whole
  new state. Each packet and file adds 33 bytes to that state. Each pair adds 9 bytes to its components.
  An append reads the old file and the new one once. `latest` builds the file of each frame anew, so its time grows
  with the number of frames times the size of the file: 50 ms for 3,500 appends to a note of 5,000 lines.
- State-based. A merge takes a state, whole or the small one that an edit of a map or a list and `change()` of a counter give. Registers and
  sets have only their whole state, and there are no operations to replay.
- The costs count comparisons and copies of keys and values. One of a `String` takes time in its length.
- Costs in a map of n keys: `get`, `set` and `remove` take O(log n). `merge` and `changed_by` look up each key of the other map, and `newest_time` reads
  the whole map. `to_bytes` and `from_bytes` take each entry once, and `from_bytes` inserts it into a tree.
- Costs in a list that knows n items, removed ones too: every reader and every edit sorts the places that are shown, with O(n log n) comparisons at most, and fewer if the order of the
  ids is nearly that of the list. Each step has a link that jumps far back, so a comparison takes O(log d) steps for places of up to d steps, if what they share is in memory once. For two places
  with equal ways in two copies it takes O(d). So `==`, and a merge of what both lists have, take the sum of the depths of all places if the two lists were read apart, which can grow with the square
  of the size. An edit also reads the way to one neighbour, d steps. `to_bytes` and `from_bytes` take each shared step once, with a look-up in a tree for it. A merge can leave copies
  of ways that the list has already. It shares all ways again when it took more steps in such copies than there were ways, so memory stays in proportion to the bytes. `docs/api.md` has measurements.
- Costs in a set of n entries: `contains` takes O(log n), `add` and `remove` O(log n) for each entry of that value, and a
  merge reads both sets whole. The first three clone the value to look it up.
- A `Replica` of your own `Merge` type can only merge and be read. Edits need a method of this crate.
- An element type needs `Element`: `Ord + Clone + ExactClone`, plus a proved fact that values tied in its order are equal
  and that a clone equals its original. Without the first, two sites could each keep their own of two values that tie.
  It is implemented for `u8`, `u16`, `u32`, `u64`, `i64`, `bool`, `char`, `String`, `Dot` and pairs; for your own type, implement it and give `exact`.
  Functions also ask for `Drop`, since Rattle proves a drop total only if the element's is. `OrSet<T>` itself asks for
  `Ord + ExactClone`, because the proved build refuses the derived `Clone` without it.
- Counts and ids are `u64`; a counter's `value` is a `u128` (`PnCounter`: `i128`).
- In a crate with `#![dialect(Rust)]`, `BTreeMap` names another type, so `from_counts` and `OrSet::from_parts` can't be
  called there: do that in a crate without the line.

## What the proofs rest on

rejoin is an unofficial library for Rattle at upstream commit `3237c1496bb7566637d2bacf51c67d8c984d4e56`, itself an
unaudited research preview.

The machine and the Linux that a verdict speaks of are upstream's models, described in its `rattle/docs/THREAT_MODEL.md`.
The compiler is not verified: upstream's README says its executable links AnTT and is built without checking its own
proofs. The AnTT check also trusts AnTT's native numbers (`"native-extensions": ["nat"]` in `antt-project.json`), as every
project on `Prim.Native.Nat` does. The library has no `axiom` and no hole. `check/src/` holds copies of the few upstream
definitions that the specs import, since the whole files need the compiler's generated modules; the check refuses a copy
whose imports or whole declarations differ from upstream's. The proved build does not use them.

## Planted bugs

Each patch in `tests/refused/` names the failure that the check expects.
Those under `code/` have to be refused by the proved build. Those under `tests/` change what no proof can see,
such as a checksum that nobody compares, and have to fail a test.
The four `code/pair-*.patch` files break the merge, the length, the tag and the writer of a pair. The `code/journal-*.patch`
files lose the last bytes of a change, copy too much, start the checksum anew, or take a cut for the end.
The twelve `code/document-*.patch` files drop a document or generation
check, save a packet as a file, reuse a writer, skip a repair or a
receipt, lose an increment, change a write time, count down as up, take
over a bare state under a wrong id, or give a wrong reason for a refusal. `specs/sessions-*.patch` let the writer from
before a restart go on, or leave a device out of the last exchange.

Some examples also have proofs. `sites` has a verdict about what a set and a counter hold after late and repeated deliveries, and
`restore` shows that a caller gets the validity of a rebuilt set and the meaning of `==` (its proofs take upstream's rule set
`with_lists`).

## Running the checks

You provide:

- A Rattle compiler built from source at upstream commit `3237c1496bb7566637d2bacf51c67d8c984d4e56`, with its checkout
  linked as `.cache/upstream` here (`mkdir -p .cache && ln -s /path/to/checkout .cache/upstream`; the compiler is then
  `.cache/upstream/rattle/build/rattle`). Upstream's README gives four to six hours and 32 GiB of memory to bootstrap
  it. The compiler that we built from that commit has the sha256
  `f33002fbf311d44a0c1d4df229dbcbed5bdb06e401a992fb12f615fdc35747e0`.
- Bazelisk as `bazel` (the version is pinned in `.bazelversion`), Linux on an x86-64-v3 processor, and room for the proofs: the
  first proved build checks the library proofs of upstream's `std` and takes minutes, up to 14 GiB of memory and
  about 7 GB of disk.
- For the AnTT checks: `antt` built in the same checkout (`.cache/upstream/antt/target/release/antt`), or a command in
  `ANTT_CHECK`.
- Machine-specific Bazel options, such as where the output goes, in a `user.bazelrc` that is not tracked.

Everything at once; a step is skipped if its tool is missing, and then the exit status is 2:

```
check/all.sh
```

Its environment: `ANTT_CHECK` (the `antt check` command), `RATTLE_BUILD`, `RATTLE_TEST` and `RATTLE_RUN` (commands that build, test and run
a label; the defaults are `bazel build`, `bazel test` and `bazel run`), `MODULE` (a prefix such as `@rejoin` when another Bazel workspace
holds this repository as a module), `ALLOW_SKIPS` (1 lets a run with skipped steps exit with 0), `LOG_DIR`.

By step:

```
check/check.sh --no-cache      # the specs, their lemmas, every short history, the stand-ins against upstream
tests/refused/stand_ins.sh     # changed stand-ins, which the comparison has to refuse
tests/refused/specs.sh         # broken definitions, which the check has to refuse
bazel build //:rejoin //examples/...   # the proofs
bazel run //examples/settings:settings -- /tmp/new-folder   # an example that prints; also hello, shopping and sites
bazel test //:test             # the tests, which are not proved themselves
tests/refused/code.sh          # broken code, which the proved build or the tests have to refuse
tests/crashes.py PROGRAM 20 1  # examples/notes, stopped at every byte that it writes: 20 histories from seed 1
tests/years.py 1 1000 PROGRAM  # tests/years with documents, journals and bare states: 1,000 lives from seed 1
```

To see what is proved, read the clauses in `src/*.rt`, `specs/Semilattice.antt` and the definitions in
`specs/`. `specs/Lemmas/` and `proofs/` need no reading to use it.
