# Security

## What counts

rejoin merges states that may come from other sites. A report is wanted for:

- two sites that have seen the same updates and hold different states, or a merge that is not commutative, associative or idempotent;
- a `Document` that takes a file or a packet whose label names another document, generation or schema;
- a call of the library that panics or does not return, or a crash of the program on some input;
- a theorem in `specs/Lemmas/` that is stated so that it is empty, or proved from an axiom;
- a build rule that turns proofs off without saying so.

Not a vulnerability, since the README says it: a hostile peer or a changed bit that gives a packet your label, raises a count, empties a set, a map or a list, makes coming edits
of a site vanish, or ends the edits of a site with a number at its maximum ([`docs/api.md`](docs/api.md#before-you-merge-what-somebody-sent) says what to compare before a merge), sites that share an id and
lose edits, and a program that runs out of memory. Nor is it one that a list of many megabytes takes long to compare or to merge with a copy that was read apart, since that time grows with the
square of the size: bound what you accept from others, to 1 MB for example, which takes up to 0.3 s ([`docs/api.md`](docs/api.md#saving-and-loading-a-state)). A problem in Rattle's compiler or in AnTT belongs to
[Rattle](https://github.com/anthropics/rattle).

## How to report

Use "Report a vulnerability" on the Security tab of the repository, which is private. Please do not open a public issue
before there is a fix. Say the version, the program or the clause, and what you saw.

Only the latest version is maintained.
