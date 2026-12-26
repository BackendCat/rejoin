# One document between saves

Use Document for a file and whole packets. Keep Replica for small
changes or a program that does its own checks.

| Loss | Rule | Cost to the program |
|---|---|---|
| A late delete erased a new line. A different map replaced a title. Unsigned bytes read as -1. | Check document, generation, schema and packet kind before decoding. | Agree on three u64s. Include order and clock policy in the schema. Change generation on rebuild. Upgrade both ends. |
| Two copies spent one count. | Start empty or open a whole file under a fresh writer. Refuse its last writer. | Lock before reading. Allocate an id each start. Counters and sets keep old ids. |
| A restored laptop lost a font choice. | Ask whether the file is the latest or an old copy, and take a packet with an old copy. | Know where the file comes from. What only the lost disk had stays lost. |
| A new version found an old file unreadable, and started empty. | Say why bytes are refused, and which scope they name. | Handle three reasons. |
| Data of 0.3 had no way in but by its values. | Take over a bare state under a fresh writer. | Once for each device. |
| A crash forgot an invisible removal. A failed edit slipped into the next save. | Only saved returns a usable handle. | Replace the whole file after every change and receipt. Reopen after uncertain writes. The store must tell the truth. |
| The last change lacked a removal. One clock missed two deletes. | Send whole packets. Resend after a crash. | More bytes. Keep a source until peers save the join. |

No queue to clear, so no batch numbers or receipts. No writer handover
or in-place reset. Edits have the names that they have on Replica, so there is one
vocabulary for both. Automerge Repo also handles storage and sync. Like
Yjs and Loro we separate writer and document identity.
