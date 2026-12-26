# One document between saves

Use a Document when a site has a file and sends whole states. Keep
Replica for small changes or a program that does its own checks.

| What went wrong | Rule | What you pay |
|---|---|---|
| A late delete erased a new line. Another map replaced a title. Signed bytes read as unsigned. | Give the document, generation and schema a number each. Check all three and the kind of message before reading the state. | Agree on three u64s, including order and clock policy in the schema. Change generation when rebuilding. Upgrade both ends. |
| Two copies spent one count. | Start empty or open a whole local checkpoint under a fresh writer. Refuse its last writer. | Allocate a new id at every start. Lock from read to replacement. Counters and sets keep old ids. |
| A restored laptop lost its only copy of a font choice. | Open only a known latest checkpoint or supply a whole packet known to cover the missing work. | Keep independent evidence. Stop if neither is available. A file cannot prove its own age. |
| A crash forgot an invisible removal. A failed save slipped into the next edit. | Creation, opening, edits and receives give checkpoint bytes and a pending handle. Only after durable replacement call saved to get back a Document. | Save the whole state even for an invisible change. Reopen on uncertain writes. The store must tell the truth. |
| The last change lacked a removal. A clock missed two deletes. | Send whole packets. After a crash send again from disk. | More bytes. Keep a source until each intended peer has saved the join. |

There is no queue to clear, so no batch numbers or receipt API. No
writer handover or in-place reset. The program still knows which
command was meant, which clock to trust and which edits to make.
Automerge Repo handles storage and sync too. Like Yjs and Loro we
keep writer identity separate from document identity.
