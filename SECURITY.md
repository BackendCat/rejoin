# Security

## What counts

rejoin merges states that may come from other sites. A report is wanted for:

- two sites that have seen the same updates and hold different states, or a merge that is not commutative, associative or idempotent;
- a call of the library that panics or does not return, or a crash of the program on some input;
- a theorem in `specs/Lemmas/` that is stated so that it is empty, or proved from an axiom;
- a build rule that turns proofs off without saying so.

Not a vulnerability, since the README says it: a hostile peer that sends a state that empties a set, sites that share an id and lose
increments, and a program that runs out of memory. A problem in Rattle's compiler or in AnTT belongs to
[Rattle](https://github.com/anthropics/rattle).

## How to report

Use "Report a vulnerability" on the Security tab of the repository, which is private. Please do not open a public issue
before there is a fix. Say the version, the program or the clause, and what you saw.

Only the latest version is maintained.
