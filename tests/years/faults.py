"""Faults that show only over time. `python3 tests/years/faults.py NUMBER FOLDER` plants one in a copy of this repository, whose
program tests/years then has to fail tests/years.py. The first four are in the library, which the copy builds without its proofs. The
others are in the program around it, where no proof looks."""

import sys
from pathlib import Path

PROGRAM = "tests/years/src/main.rt"
FAULTS = [
    # A device forgets which adds it knows of beyond those that it still shows. An old packet brings a removed value back.
    ("src/or_set.rt", "        counts::merge_counts(&mut self.context, &other.context);\n", ""),
    # A list doesn't take over the clock of others. After a restore, an edit loses against one that it has seen.
    ("src/list.rt", "        self.clock = self.clock.max(other.clock);\n", ""),
    # A write takes the time of a clock that went back.
    ("src/lww_map.rt", "                now.max(next)\n", "                let _ = next;\n                now\n"),
    # A start goes on with the id of the last writer. Two copies of a file count as one device.
    ("src/document.rt", "site: Replica::claim(fresh, state) };\n        match recovery", "site: Replica::claim(writer, state) };\n        match recovery"),
    # The program doesn't save what it can't see. A removal that came before its write is gone at the next start.
    (PROGRAM, "                match doc.receive(&unhex(words[2])) {\n                    Ok(save) => self.waits(slot, save),",
     "                let before = doc.view().show();\n                let mut old = doc.packet();\n                old[0] = 7;\n"
     "                match doc.receive(&unhex(words[2])) {\n                    Ok(save) => {\n"
     "                        let seen = Document::<S>::open(HERE, 0, &save.0, Recovery::Latest).unwrap().1.saved();\n"
     "                        let bytes = if seen.view().show() == before { old } else { save.0 };\n"
     "                        self.waits(slot, (bytes, save.1))\n                    }"),
    # An old copy is opened as if it were the last one, and the packet that repairs it is forgotten.
    (PROGRAM, "Recovery::OldCopy(&unhex(words[4]))", "Recovery::Latest"),
    # The journal goes on from the file that it began with.
    ("src/journal.rt", "        (raw, Self { file, bytes, chain })", "        let file = if self.file.is_empty() { file } else { self.file };\n        (raw, Self { file, bytes, chain })"),
]

if __name__ == "__main__":
    number, folder = int(sys.argv[1]), Path(sys.argv[2])
    name, right, wrong = FAULTS[number]
    source = (folder / name).read_text()
    assert source.count(right) == 1, f"fault {number} fits {source.count(right)} times"
    (folder / name).write_text(source.replace(right, wrong))
    for build in (folder / "BUILD.bazel", folder / "tests/years/BUILD.bazel"):
        text = build.read_text()
        for rule in ("rattle_library(\n", "rattle_binary(\n"):
            text = text.replace(rule, rule + "    proved = False,\n")
        build.write_text(text)
    print(number, name)
