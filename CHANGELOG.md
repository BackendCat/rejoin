# Changelog

## 0.1.1

- `OrSet::entries()` and `OrSet::context()` now promise `IsValid` of the set, so a set that you were given can be rebuilt with
  `from_parts`, which returns `Some`.
- New calls: `LwwRegister::value() -> Option<&T>`, `OrSet::values() -> Vec<&T>` (each value once) and `Replica::id()`.
- New rule set `with_states` in `Rattle.rejoin.specs.Lemmas.Auto`: `auto` plus the proofs that two sites that merge each other
  agree, for counters, registers and sets of numbers or `String`, and that an added value is in the set.
- New examples: `examples/agree` (the rule set), `examples/element` (an element type of your own) and `examples/hello` (the program of
  the README); `examples/restore` also saves and loads a set.
- New `docs/api.md` with every call, its types, saving and loading, and the first mistakes. The README follows the layout of the
  README standard. Added `CONTRIBUTING.md` and `SECURITY.md`.

## 0.1.0

First public version.
