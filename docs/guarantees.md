# What rejoin promises

*Proof*: AnTT checked the contract or lemma that is named, for every input, in a build with proofs. *Tests* are functions in
`src/tests.rt` and `src/tests/`. *Nothing*: we mean it, and no check of ours holds it.

The contracts say what each call gives, also when it has to give an error, so a library that refuses everything does not keep them.
What they say nothing about is time and memory. A *site* is one copy with an id of its own.

## From a saved file to a returning device

| Step | Check |
|---|---|
| Complete journal frames to file | Proved by `Journal::latest`. Success requires a nonempty sequence of complete frames with legal patches, offsets and checksums. No extra bytes. This checks the journal structure. The recovered file still needs `Document::open`. For the first complete tag-10 body with both 8-byte fields and a wrong offset or checksum after valid frames, `damaged` gives the prior file (empty at the start) and an error. This assumes the lengths frame the entire stream, even after the fault, apart from a possible short final header or body. |
| File to state | Proved by `Document::open` (`accepts`, `why`, `latest`). With the same scope and a fresh writer, reopening a saved file gives the same state. The writer in the next file changes. |
| Offline state plus peer packet to new file | Proved by `repaired`, `outcome` and [returned](../specs/Lemmas/Return.antt). Given a valid save, a peer packet in the same scope, a fresh writer and a successful open with `OldCopy`, the new file holds the join. For two reachable histories, joining any contribution from either into the result leaves it unchanged. |
| Bytes on disk and eventual delivery | Trust the store to save before acknowledging, keep a current copy and never reuse an id. Test cases include 4096 intervening edits and duplicate delivery. |

A change can turn one legal file into another. The test
`a_valid_change_needs_a_separate_record_to_detect_it` changes a five to a four.
A checksum can also match by accident. No time limit on a merge can
restore the only lost copy of an edit. Deletions and later assignments
can still hide earlier values.

## Promises

**Come together**

| Promise | Held by | Where |
|---|---|---|
| Copies that started alike and have seen the same edits show the same and are `==`, whatever the order, the repeats and the route | proof, tests with random histories | `agree`, `same-view`, `converges`, `laws` of `Merge`; `counters_agree_with_the_log` and its four siblings |
| From empty, a displayed register or map write, the value and place of a list item, and each present set value have actual sources | proof | `register-source`, `map-source`, `list-sources`, `added-somewhere` |
| After two copies merged each other, both are equal | proof | `exchanged`; `examples/agree` |
| A message that got lost does no harm: the next whole state of a copy that has seen it brings it | proof that a state holds all that went into it; tests | `seen-below`; `a_deep_list_is_right_after_a_repair` |
| The small change that an edit of a map or a list returns does the same as the whole state would, for whoever has seen the rest | proof, tests in any order, twice, and from nothing | `merges` of `Writes` and of `Edits`, `change-reaches`; `changes_alone_are_enough` |
| `change()` of a counter brings this site's counts, also those of changes that got lost | proof, tests | `share-brings`; `a_change_of_a_counter_brings_that_site_alone` |
| An old state, mine or another's, changes nothing that is newer here | proof, tests | `seen-below`; `an_older_state_does_not_bring_an_old_place_back`, `an_older_write_does_not_bring_a_removed_key_back`, `agreement_does_not_retire_old_messages` |

**Two edits of one thing**

| Promise | Held by | Where |
|---|---|---|
| Of two writes to a register or a key, the one with the later time stays, then the one of the higher id, on every copy | proof, tests | `written_cmp`, `written-exact`; `registers_agree_with_the_log`, `maps_agree_with_the_log` |
| My write wins over each one that I have seen, also if my clock went back or is behind | proof, tests | `write`, `set`, `remove` (`outcome`); `a_register_gives_the_value_of_its_last_write` |
| Counts that sites with different ids add at once all count | proof from empty for any number of sites, tests | `Sums.value`, `Sums.signed-value`, `no-lost-increments`, `no-lost-updates`; `counters_agree_with_the_log` |
| A value that one site adds to a set while another removes it stays | proof, if each site has its own id; tests | `unseen-value-wins`; `a_concurrent_add_wins_and_a_seen_one_goes` |
| An item that two sites move stands in one place | proof, tests | `shown-once`; `an_item_that_two_sites_move_lands_once` |
| An item that one site moves and another gives a new value has both | proof that place and value are merged apart, tests | `joined` in `specs/List.antt`; `a_move_and_a_new_value_at_once_are_both_kept` |
| The removal of an item wins over a move and a value of the same time | proof, tests | `removal-stays`; `a_removal_wins_over_a_move_and_a_new_value` |
| A copy that has heard of the removal of an item, in a change or a state, never shows it again, whatever arrives later and from whom | proof | `removed-for-good` |
| What two sites put into one gap doesn't mix, under the [conditions](api.md#lists) there | proof for the places, tests for what is shown | `gaps-do-not-mix`; `what_two_sites_write_into_one_gap_stays_together`, `what_two_sites_move_into_one_gap_stays_together` |

**Edit and read**

| Promise | Held by | Where |
|---|---|---|
| An edit that gives `Ok` does what was asked for, at the index or key that was given, and nothing else | proof | `outcome` of each edit; `spares`, `values-added`, `values-removed` |
| An edit that gives an error changes nothing, and the error says why | proof, tests | `outcome`; `an_edit_that_is_refused_changes_nothing`, `a_full_count_is_an_error_and_changes_nothing` |
| A value that is removed stays away until somebody adds it who had not seen the removal, or does so again | proof, tests | `removal-stays-merged`, `removal-takes-seen`; `sets_agree_with_the_log` |
| An item with a value and a place that nobody removed is shown, once | proof | `living-is-shown`, `shown-once` |
| The id of an item stays when it moves or changes, and `index_of` finds it, or gives `None` | proof, tests | `moves`, `sets`, `index_of`; `resolve_a_selection_again_after_a_merge` |
| `changed_by` lists each key that will read differently after the merge, and no other | proof, tests | `are-changed`; `changed_by_lists_the_keys_that_then_read_differently` |
| The value of a counter doesn't wrap round | proof | `value` (`fits`) |

**Save and send**

| Promise | Held by | Where |
|---|---|---|
| Every committed local change and every delivered contribution stays covered through all later steps, including recovery under the rule below | proof | `made-here`, `delivered`, `retained`, `grows` |
| A site that comes back from an older copy and the messages of others is as if nothing had happened exactly if they cover what it had saved last | proof | `covers-history`, `restore-iff`, `resume-iff`, `restart-iff` |
| `from_bytes(to_bytes())` is the same state, and goes on as it would have | proof, tests | `back` of `Stored`; `cut_and_altered_bytes_are_refused_or_read_as_what_they_say` |
| For the six built-in single states with built-in element encodings, a truncated encoding, extra bytes or a different state tag give `None` | proof (cut and longer: by how the types are built), tests with each cut | `accepts`, `untagged`; the same test, `is_written_as` |
| An accepted state is valid for merging. It need not come from an actual history | proof | `accepts` (`valid`) |
| Equal states with the same encoding of their elements have equal bytes | proof | `to_bytes` |
| Bare states from 0.2.0 on read back and save as the same bytes, and a Document takes them over. 0.1 had no bytes | tests with states that those versions wrote, and with fixed bytes for each type and order | `states_that_0_2_0_saved_are_read`, `states_that_0_3_0_saved_are_read`, and so on for each version, `a_file_and_a_packet_that_0_4_0_wrote_are_read`, `devices_go_over_from_0_3_one_after_the_other`, `the_bytes_of_counters_stay` and its siblings |

**In any program**

| Promise | Held by | Where |
|---|---|---|
| Library calls terminate without panic given sufficient resources and total implementations of your own types | proof | `#![total]` in `src/lib.rt` |
| Reading bytes reserves nothing for a length that they only claim | tests | `a_length_beyond_the_input_is_refused`, `a_small_file_stays_small_in_memory` |
| Nothing is printed, opened or sent | proof | `#![total]`, which allows no IO, and no function is `#[unconfined]` |

## Together

| Promise | Held by | Where |
|---|---|---|
| Copies that are saved, read back and merged in between are equal to ones that never were | proof | `back` with `converges` |
| A move or a value that arrives before its item is kept, and shows once the item is there | tests | `changes_alone_are_enough` |
| A removal of a key that arrives before the older write, and is saved, still wins over it after a restart | tests | `save_even_an_invisible_receive` |
| A site that comes back from an old copy under a new id, and merges a state that has seen its later edits, has them again | proof that a state holds all that went into it; the output of an example | `seen-below`; the end of `examples/settings` |
| Changes that wait can be merged into one, which does the same | proof, tests | `laws`; `a_deep_list_is_right_after_a_repair` |
| Copies whose ids collide still end up equal, though edits are lost | proof, tests | `converges` (no premise on ids); `sites_that_share_an_id_still_converge` |
| A key whose time is at the maximum stops that key alone, and a list whose clock is can still remove | proof, tests | `a_last_time_of_a_key_stops_that_key_alone`, `a_full_clock_of_a_list_is_an_error_and_changes_nothing` |

## A file per device

For a program that uses a [Document](api.md#document):

| Promise | Held by | Where |
|---|---|---|
| What `saved()` gives is what the bytes hold, and an edit does what the same edit of a `Replica` does | proof | `Staged`, `saved`, `outcome` of each edit; `Ready` |
| Merging packets covering all current writers includes every saved edit, even if a device had to reopen its latest save to send it | proof | `source`, `settled`, `merged-all` |
| A counter then holds each saved increment once | proof | `after-exchange`, `both-after-exchange` |
| If a device is lost, is off, or comes back from an old copy, only edits that no other copy has seen are missing | proof, tests with random years | `merged-some`, `uncovered`; `random_years_of_a_counter`, `random_years_of_a_list`, `an_uncovered_restore_loses_what_nobody_else_had` |
| Files and packets of the expected kind with a complete foreign label are refused. The tests check the reported label | proof of rejection, tests of the reason | `receive` and `open` (`foreign`, `file_scope`, `repair_scope`, `why`); `a_refusal_says_what_to_do_next` |
| A good file or packet with your label is never refused, but for the id of the file's last writer | proof | `receive` (`joins`), `open` (`latest`, `repaired`, `reuse`) |
| A pair of states merges and reads back as its parts do, also a pair of pairs | proof | `Pair.laws`, `Merge` and `Stored` in `src/pair.rt` |
| The edits of one draft are in one file and one packet: a single save or packet carries them together. Later merges can hide some parts | proof, tests | `Pair.together`, `commit`, `covered`; `two_sites`, `three_sites` |
| After any number of appends, a journal gives the last file, byte for byte | proof, tests | `Journal::start`, `append`, `latest` (`whole`); `any_file_follows_any_other` |
| A successful journal read has a frame for every byte, and those frames reconstruct the returned file | proof | `Journal::latest` (`accepts`), `Written`, `Step`, `Patch` and [Replay](../proofs/Replay.antt) |
| After at least one complete save, a nonempty proper prefix of the next append gives `Cut` and the preceding file. Zero bytes give that file without warning | proof, tests | `latest` (`cut`), `after_a_crash` in `examples/restore`; `tests/crashes.py` |
| In the tested journals a bit flip in a middle frame or a block of zeros gives an error and the preceding file | tests; the checksum has 64 bits and stops no forger | `damaged_middle_is_never_a_clean_end`, `a_block_of_zeros_is_never_a_clean_end` |

Rows two to four take for granted that you keep rules 1 to 3 below, and that every packet comes from `packet()`. A label is no signature: a forged packet with yours is
[taken](api.md#what-the-label-cant-do).

## What we rely on

### Your part

A Document holds rule 4 and the order in rule 2, if you tell the truth about saving. The rest is yours with both.

1. **Give each site an id of its own.** If two sites share one, increments, adds and items vanish. Reserve ids [outside backups](stable.md). With a Document use a new one at each start; with a `Replica` you may keep them beside
   the state. Concurrent starts can overwrite each other. Lock a separate, permanent file for the whole session before reading.
2. **Save the whole state after each edit and each merge. Only then send it, show it, or tell the sender that you have it.** Otherwise a crash takes back what others already count on.
   Save also if a merge changed nothing that you can see: a removal can arrive before the write that it removes.
3. **Go on only from the file that you saved last.** It can't tell you that it is an old copy, so assume one after a restore from a backup or a disk image, and if it comes from a synced folder or another
   device. Then [take a new id, and merge before you edit](api.md#after-a-restart-or-a-restore). In doubt, do so too. [The exact rule](verification.md#commit-and-recovery).
4. **Merge only states of the same document.** A bare state doesn't say which one it is of.
5. **Don't rebuild a state from its values**, not even when all sites show the same. A message that is still on its way can delete what is new, or bring back what was removed.
   If you have to, [make it a new document](api.md#starting-afresh).
6. **Use one clock for registers and maps.** `now` has the same unit and start on every site and in every version of your program. Of two writes at once the greater number stays, so
   milliseconds win over seconds, and a fast clock wins over somebody who wrote later. If you change the unit, [change the schema](api.md#a-new-version-of-your-program): nothing notices if you forget it.
7. **Write only what somebody changed.** A default that a new device sets, or a field that a form sets again, is the latest write, and wins over what others chose.

With several parts in one document, also:

- **Put into one value what has to win together.** Each part merges by its own rule, so a note can end with the title of one device and the lines of another. [Example](api.md#several-parts).
- **Use one draft for what belongs together.** Two saves can be parted by a crash.
- **Keep the order of the parts**, or take a new schema number. Two parts of the same type can trade places without an error.

With a journal, also:

- **Begin a new one at each start**, and after each write that failed. [Why](api.md#appending-saves).
- **Lock a file of its own**, not the journal: a new journal takes the place of the old file, and the lock would stay with that.
- **Sync before `saved()`**, as with a whole file. A journal that lost its last appends looks like an older one.

### The rest

- **Your transport and disk for each bit.** Bare states, checkpoints and network packets have no checksum. A changed bit can spread to every copy.
  The optional journal checks accidental changes to its frames. It provides no authentication or protection against rollback.
- **AnTT and Rattle's compiler.**

## What we do not promise

- **That the write which lost can be found.** Its value is gone from every copy, and nobody is told. If both matter, use a set, or a key for each site.
- **Safety from whoever may send you a state.** Neither a state nor the label of a Document is signed, and a state can speak for every site, yours too. It can empty a set, a map or a list, and make adds and
  items vanish that others have yet to send. With a number at its maximum it ends your increments, adds, writes, or all edits of a list but removals. Take states only from sites that you trust, and
  [compare before you merge](api.md#before-you-merge-what-somebody-sent).
- **That a removed text is gone from every disk.** It leaves the state, but old files and messages have it, and parts of places stay.
- **That states get smaller.** Each id stays in counters and sets, each key in a map, 34 bytes for each removed item of a list. A list can also [grow by moves alone](api.md#how-large-a-list-can-be).
  The only way back to a small one is [a new document](api.md#starting-afresh).
- **A bound on time or memory.** [Measured](api.md#how-large-a-list-can-be): a list is pleasant up to some thousand items. For strangers' lists take at most 1 MB.
- **That two moves that belong together win together**, or that a moved item keeps its index or neighbour after a merge.
- **That an edit which you repeat counts once.** A change can be merged twice, but a second `remove(0)` removes the next item. If you don't know whether an edit was saved, read the file first.
- **That a bare state says what it holds.** `None` doesn't tell a newer format from a broken file. A map of `u64` that is read as one of `i64` is accepted, with other values, and so is
  a state of another document. The label of a Document says so, as long as you choose its numbers well. For bare states, put one of your own in front.
- **That two spellings of one letter are one key.** Texts are compared byte by byte. Normalize them first.
- **A list on several threads.** `List` is not `Send`. Keep it on one thread and pass its bytes.
- **Text that is edited letter by letter, undo, and small changes for registers and sets.**

## Using another release

The [caller](first-use.md) pins v1.0.0. In 1.x the [public API, named proof imports and stored bytes](stable.md) stay compatible.
Rebuild your program and its proofs with the stated compiler. Keep the same scope and writer allocation when upgrading from 0.5.1. No conversion is needed.

If you copied the 0.5 notes example, replace it. Older versions could overwrite the note on `send` or report a repair without a note.
