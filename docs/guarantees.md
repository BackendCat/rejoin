# What rejoin promises

These rows describe this checkout. The history proofs extend those in version 0.3.2. *Proof*: AnTT checked the contract or lemma that is named, for every input, in a build with proofs. *Tests* are functions in
`src/tests.rt` and `src/tests/`. *Nothing*: we mean it, and no check of ours holds it.

The contracts say what each call gives, also when it has to give an error, so a library that refuses everything does not keep them.
What they say nothing about is time and memory. A *site* is one copy with an id of its own.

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
| A site can resume from an older copy and genuine replay exactly when the result covers its last committed state | proof | `covers-history`, `restore-iff`, `resume-iff`, `restart-iff` |
| `from_bytes(to_bytes())` is the same state, and goes on as it would have | proof, tests | `back` of `Stored`; `cut_and_altered_bytes_are_refused_or_read_as_what_they_say` |
| Bytes that are cut short, go on, or are of another of the six types give `None` | proof (cut and longer: by how the types are built), tests with each cut | `accepts`, `untagged`; the same test, `is_written_as` |
| What is accepted can be merged, and all promises of merging hold for it | proof | `accepts` (`valid`) |
| Equal states have equal bytes, on every machine | proof | `to_bytes` |
| Bare states from 0.2.0, 0.3.0, 0.3.1 and 0.3.2 read back and save as the same bytes. You can keep editing them. 0.1 had no bytes | tests with states that those versions wrote, and with fixed bytes for each type and order | `states_that_0_2_0_saved_are_read`, `states_that_0_3_0_saved_are_read`, `states_that_0_3_1_saved_are_read`, `states_that_0_3_2_saved_are_read`, `the_bytes_of_counters_stay` and its siblings |

**In any program**

| Promise | Held by | Where |
|---|---|---|
| No input makes a call panic or run for ever. Not if memory runs out, and not if code of your own type does | proof | `#![total]` in `src/lib.rt` |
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

With [Document](api.md#document), a site can crash just after saving
and before sending anything. Open the file under a new writer and
send its whole packet. A peer that merges all current copies covers
every saved edit. It can still show a later value or hide a removed
one. A counter includes each saved increment exactly once.

| Promise | Checked by |
|---|---|
| The file and the handle returned by `saved()` have the same state, scope and writer | `Staged`, `saved`, [Ready](../specs/Lemmas/Document.antt) |
| A file cannot replace a packet. A different document, generation or schema gives back the old handle unchanged. A foreign file or repair cannot open. | `receive.foreign`, `open.file_scope`, `open.repair_scope` |
| Open refuses the writer recorded in the file. Given fresh ids, no session reuses one, including after a crash | `open.reuse`, `once`, `unused`, `retired` |
| Each committed edit has a source among the current writers, including after a covered restore. A final exchange needs no retired writer. | [source, repaired, settled, merged-all](../specs/Lemmas/Sessions.antt), [after-exchange and both-after-exchange](../specs/Lemmas/SavedCounts.antt) |

These results assume a genuine history. The program gives each
session a fresh writer, protects the file and sends genuine packets.
It calls `saved()` only after durable replacement with the paired
bytes. It knows the file is current or supplies a covering repair.
A handle cannot establish those facts from bytes. See
[the history proof](verification.md#document-histories).

## What we rely on

### Your part

The history proofs rely on [commit and recovery](#commit-and-recovery).
With Replica, do all six yourself. Document checks scope and file roles,
keeps the writer fixed and requires a save decision. You still supply
fresh ids, exclusive storage, recovery evidence, clocks and intent.

1. **Give each site an id of its own.** If two sites share one, increments, adds and items vanish. Take 64 random bits from the system, and keep them beside the state or draw
   new ones at each start. A program that is started twice is two sites as well, and each writes over the file of the other: lock it.
2. **Save the whole state after each edit and each merge. Only then send it, show it, or tell the sender that you have it.** Otherwise a crash takes back what others already count on.
   Save also if a merge changed nothing that you can see: a removal can arrive before the write that it removes.
3. **On restart give Document a fresh id. With Replica keep the old id only with the latest file and exclusive use.** From an older file, the site would give out numbers again that others
   have seen, and new edits would be taken for old ones. The file can't tell you, so your program or its user has to assume an old copy
   after a restore from a backup or a disk image, and if the file comes from a synced folder or another device. Then [take a new id, and merge before you edit](api.md#after-a-restart-or-a-restore). In
   doubt, do so too.
4. **Don't rebuild a state from its values**, not even when all sites show the same. A message that is still on its way can delete what is new, or bring back what was removed.
   If you have to, [make it a new document](api.md#starting-afresh).
5. **Use one clock for registers and maps.** `now` has the same unit and start on every site and in every version of your program. Of two writes at once the greater number stays, so
   milliseconds win over seconds, and a fast clock wins over somebody who wrote later.
6. **Write only what somebody changed.** A default that a new device sets, or a field that a form sets again, is the latest write, and wins over what others chose.

### The rest

- **Your transport and disk for each bit.** There is no checksum. One changed bit can be another good state, and after a merge it spreads to all.
- **AnTT and Rattle's compiler.**

## Commit and recovery

A state D covers C if merging C into D leaves D exactly as it was.
This includes clocks, counts and evidence of removals. A later write can win
and a removal can hide an add. Coverage does not let you read back a losing value.

1. Keep the document, generation, site id and state together. Only one writer may
   use that id. Serialize edits and receipts from reading the state through commit.
   Exclude stale processes and restored copies. Accept only genuine states or
   changes of this document and generation.
2. Make each edit or receipt durable **before** reporting success, acknowledging
   delivery, sending or forwarding its effects. Save the whole state, or a
   checkpoint and enough durable records to rebuild it. Save receipts even when
   nothing on screen changed. A cut must leave a coherent commit. Discard private
   work that never committed. If a save is uncertain, recover before continuing.
3. Retry with the saved change or a covering state. Repeating an edit can do it
   twice. Keep pending messages if you need those exact bytes again.
4. Before resuming, establish that the recovered state covers the last commit C,
   including receipts. For an older checkpoint B covered by C and a repair R
   made by merging genuine messages, the precise test is

       D = merge(B, R)
       merge(C, D) == D

   This holds exactly when D equals `merge(C, R)`, the result without the crash.
   With no repair, B must equal C. The proof uses C to state the rule. It does
   not give you C back. Use evidence that survives the restore, such as a durable
   log through a known commit or a confirmed covering checkpoint. A readable file,
   the last outgoing change and a reply from an arbitrary peer give no such guarantee.
5. If you cannot establish continuity, stop that writer. Report the gap. For a
   separate writer, allocate a fresh id and recover as much as possible. A fresh id
   prevents reuse of the old numbers. It cannot replace missing work.

For example, one site increments by 5 and sends to a second site. Reopening
the second site on its empty backup loses a receipt. It shows 0 while the
first shows 5. Replaying the message before reopening repairs it. Reopening
the first site empty under its old id and adding 2 instead gives 5 after
merging with the second site. Both increments succeeded and the total should
be 7. Sending before saving and crashing in between leaves the same stale disk.

These are [proofs about histories](verification.md#histories). The library
does no disk or network IO. The caller must supply the commit boundaries.

## What we do not promise

- **That the write which lost can be found.** Its value is gone from every copy, and nobody is told. If both matter, use a set, or a key for each site.
- **Safety from whoever may send you a state.** A state is not signed, and can speak for every site, yours too. It can empty a set, a map or a list, and make adds and
  items vanish that others have yet to send. With a number at its maximum it ends your increments, adds, writes, or all edits of a list but removals. Take states only from sites that you trust, and
  [compare before you merge](api.md#before-you-merge-what-somebody-sent).
- **That a removed text is gone from every disk.** It leaves the state, but old files and messages have it, and parts of places stay.
- **That states get smaller.** Each id stays in counters and sets, each key in a map, 34 bytes for each removed item of a list. A list can also [grow by moves alone](api.md#how-large-a-list-can-be).
  The only way back to a small one is [a new document](api.md#starting-afresh).
- **A bound on time or memory.** [Measured](api.md#how-large-a-list-can-be): a list is pleasant up to some thousand items. For strangers' lists take at most 1 MB.
- **That two moves that belong together win together**, or that a moved item keeps its index or neighbour after a merge.
- **That an edit which you repeat counts once.** A change can be merged twice, but a second `remove(0)` removes the next item. If you don't know whether an edit was saved, read the file first.
- **That a bare state says what it holds.** `None` doesn't tell a newer format from a broken file. A map of `u64` that is read as one of `i64` is accepted, with other values, and so is
  a state of another document. Use Document with an agreed schema or put your own label on the bytes and check it first.
- **That two spellings of one letter are one key.** Texts are compared byte by byte. Normalize them first.
- **A list on several threads.** `List` is not `Send`. Keep it on one thread and pass its bytes.
- **Text that is edited letter by letter, undo, and small changes for registers and sets.**
