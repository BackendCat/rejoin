# rejoin in 1.x

The 1.x releases keep `//:rejoin`, the [public types and calls](api.md),
their names, signatures and error cases, and the [byte formats](format.md).
This includes bare states, document files, packets and journals.
The following proof imports under `Rattle.rejoin.specs` also stay available:
`Lemmas.Auto.with_states`, `Lemmas.List.removed-for-good`,
`Lemmas.History.saved-before-send`, `Lemmas.History.restart-iff`,
`Journal.Written` and `Journal.prefix`. Rebuild with the stated Rattle pin.
Internal proof goals and example commands may change.

1. Agree on Scope before reading. Document identifies one logical
   object. Advance generation for a rebuild. Change schema for new
   types, comparison order or time unit. Stop old writers, gather all
   edits, rebuild once and distribute that copy. Reject delayed old
   packets. Use authenticated storage and transport. Labels cannot
   establish origin.
2. Lock a separate file before reading and hold the lock through the save. Reserve a fresh `u64` writer per
   session across all copies, including restores. For example, allocate
   disjoint ranges to devices and persist the next number outside their
   backups before use. Stop at exhaustion or loss of the allocator.
   Random ids have collision risk. UsedWriter catches only the file's
   last writer. Reuse can silently collapse two returns into one.
3. Keep the [format](format.md) and order. 0.1 has no byte codec.
   Read bare states from 0.2 onward with `Stored::from_bytes` and the original type.
   For a whole latest bare state use Document::adopt once. Never adopt
   a change. Retire bare senders. From 0.4, open files with tag 7 and
   receive packets with tag 8. Pairs use tag 9 from 0.5. Recover journals with
   Journal::latest before open. Use Recovery::Latest only with known
   continuity. Otherwise use OldCopy with a trusted current packet.
   Merge the other devices' packets before editing. Recovery is complete
   only if the file and the packets together cover the last save.
   Edits absent from every surviving copy are lost.
4. After open, adoption, every edit and every receive, durably save the
   returned file before saved(), sending or acknowledging. Sync a new
   file, rename and sync its directory. Start a fresh journal after
   restart. Sync each append. On write failure stop and reopen.

Keep rejected bytes. Refused::Kind, Scope and Damaged distinguish wrong
form, label and invalid bytes. OpenError separates File, Repair and
UsedWriter. journal::Error::Cut and Damaged carry the preceding
file, empty if no frame was read. Preserve the original before opening it. A short tail cannot prove
a crash. Custom Pack bytes, allocation and disk durability are yours.
