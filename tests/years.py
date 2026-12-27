"""Random lives of devices that each keep a document in a file, beside a model that knows only who had seen what.

Devices crash on both sides of a save and inside an append to a journal, get old copies back, are copied, run another release, keep
bare states and send single changes, hear old packets late, twice or cut short, and have clocks that jump. After each step a device has to show
what the promises in docs/guarantees.md say for the edits that it has seen, and in the end all have to show the same.

python3 tests/years.py SEED LIVES PROGRAM [VERSION=PROGRAM ...]
PROGRAM is tests/years of this checkout. The others are the same source built with older releases, see tests/years/versions.awk."""

import random
import subprocess
import sys
from collections import Counter
from contextlib import ExitStack, contextmanager

LAST_TIME = 2**64 - 1
KINDS = ["count", "register", "map", "set", "list", "note"]
PARTS = {"note": ["map", "list", "count", "set"]}
stats = Counter()


def supports(version, minor):
    """Documents arrived in 0.4, multipart notes and journals in 0.5."""
    return version == "current" or tuple(map(int, version.split("."))) >= (0, minor)


class Desk:
    """A program that holds the documents of one kind in memory. Slots are never used twice, so it serves many lives."""

    def __init__(self, program, kind):
        self.process = subprocess.Popen([program, kind], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True)
        self.slot = 0

    def ask(self, *words):
        self.process.stdin.write(" ".join(map(str, words)) + "\n")
        self.process.stdin.flush()
        answer = self.process.stdout.readline()
        assert answer, ("the program ended", words)
        return answer.rstrip("\n")


class Model:
    """The edits of one life. Each part of the document has edits of its own; an edit is known by its number."""

    def __init__(self, kind):
        self.parts = PARTS.get(kind, [kind])
        self.edits, self.orders = [], {}

    def of(self, part, seen):
        return [self.edits[at] for at in sorted(seen) if self.edits[at]["part"] == part]

    def add(self, **edit):
        self.edits.append(edit)
        return len(self.edits) - 1

    def writes(self, seen, key=0, part="map"):
        return [edit for edit in self.of(part, seen) if edit["key"] == key]

    def entries(self, seen):
        """What is in a set: each add that nobody who had seen it removed."""
        edits = self.of("set", seen)
        gone = {at for edit in edits for at in edit["undoes"]}
        return {at: self.edits[at]["value"] for at in seen if self.edits[at]["part"] == "set" and self.edits[at]["does"] == "add" and at not in gone}

    def newest(self, seen):
        return max((edit.get("clock", edit["time"]) for edit in self.of("list", seen)), default=0)

    def items(self, seen):
        """Each living item with its value and the edit that gave it its place."""
        edits = self.of("list", seen)
        gone = {edit["item"] for edit in edits if edit["does"] == "cut"}
        found = {}
        for edit in edits:
            if edit["item"] in gone or edit["does"] == "cut":
                continue
            value, place = found.get(edit["item"], (None, None))
            rank = (edit["time"], edit["writer"])
            if edit["does"] in ("insert", "put"):
                value = max(value or ((-1, 0), 0), (rank, edit["value"]))
            if edit["does"] in ("insert", "move"):
                place = max(place or ((-1, 0), 0), (rank, edit["at"]))
            found[edit["item"]] = value, place
        return {item: (value[1], place[1]) for item, (value, place) in found.items() if value and place}

    def check(self, seen, shown):
        for part, text in zip(self.parts, shown.split("|"), strict=True):
            getattr(self, "check_" + part)(seen, text)

    def check_count(self, seen, text):
        assert int(text) == sum(edit["by"] for edit in self.of("count", seen)), "a count is wrong"

    def check_register(self, seen, text):
        writes = self.writes(seen, part="register")
        wanted = str(max(writes, key=lambda write: (write["time"], write["writer"]))["value"]) if writes else "-"
        assert text == wanted, f"the register has {text}, not {wanted}"

    def check_map(self, seen, text):
        shown = [tuple(map(int, word.split("="))) for word in text.split()[1:]]
        wanted = {}
        for key in {edit["key"] for edit in self.of("map", seen)}:
            last = max(self.writes(seen, key), key=lambda write: (write["time"], write["writer"]))
            if last["value"] is not None:
                wanted[key] = last["value"]
        assert shown == sorted(wanted.items()), f"the map has {shown}, not {wanted}"

    def check_set(self, seen, text):
        wanted = sorted(set(self.entries(seen).values()))
        assert list(map(int, text.split()[1:])) == wanted, f"the set has {text}, not {wanted}"

    def check_list(self, seen, text):
        shown = [(f"{site}:{count}", int(value)) for site, count, value in (word.split(":") for word in text.split()[1:])]
        items = self.items(seen)
        assert dict(shown) == {item: value for item, (value, _) in items.items()} and len(shown) == len(items), \
            f"the list has {shown}, not {items}"
        # Which of two items goes first depends on the last place of each and on nothing else, whoever looks and whatever came between.
        places = [items[item][1] for item, _ in shown]
        for at, one in enumerate(places):
            for other in places[at + 1:]:
                assert self.orders.setdefault((one, other), True), "two items changed their order though nobody moved them"
                assert self.orders.setdefault((other, one), False) is False, "two items changed their order though nobody moved them"


class Device:
    def __init__(self):
        self.version = None       # which release runs, or None if none does
        self.slot = 0
        self.disk = None          # (form, bytes in hex, seen): a file of a document, a journal, or a bare state
        self.seen = frozenset()   # what the open document has
        self.shown = ""
        self.writer = 0


class Life:
    def __init__(self, kind, desks):
        self.kind, self.desks, self.model = kind, desks, Model(kind)
        self.fresh, self.now = 0, 1000
        self.devices = [Device() for _ in range(4)]
        self.packets, self.copies = [], []

    def draw(self):
        # Ids don't grow with time, as with random ones. Odd numbers have an inverse, so no two are the same.
        self.fresh += 1
        return self.fresh * 0x9E3779B97F4A7C15 % 2**64

    def ask(self, device, word, *more):
        return self.desks[device.version].ask(word, device.slot, *more)

    # Files

    def save(self, device, answer, seen, luck, anew=False):
        """The program replaces the file, or appends to the journal, and may stop before, between or after. True if it goes on."""
        assert answer.startswith("ok "), answer
        file = answer[3:]
        journals = supports(device.version, 5) and (luck >> 8) % 2 if anew else device.disk[0] == "journal"
        if journals:
            if anew or (luck >> 9) % 8 == 0:
                form = "journal", self.ask(device, "start", file)
            else:
                more = self.ask(device, "append", file)
                form = "journal", device.disk[1] + more
        else:
            form = "file", file
        fate = luck % 16
        if fate == 0:
            stats["stopped before"] += 1
        elif fate == 1 and journals and not anew and form[1] != device.disk[1] and form[1].startswith(device.disk[1]):
            # Only a part of what was appended is there.
            length = len(form[1]) - len(device.disk[1])
            kept = (luck >> 12) % (length // 2) * 2
            before = self.ask(device, "latest", device.disk[1])
            device.disk = "journal", device.disk[1] + form[1][len(device.disk[1]):][:kept], device.disk[2]
            after = self.ask(device, "latest", device.disk[1])
            assert after.split()[1] == before.split()[1] and after.split()[0] == ("cut" if kept else "ok"), "a cut append is read wrongly"
            stats["cut inside"] += 1
        else:
            device.disk = *form, frozenset(seen)
        if fate <= 2:
            self.ask(device, "crash")
            device.version = None
            stats["stopped"] += 1
            return False
        device.seen = frozenset(seen)
        device.shown = self.ask(device, "saved")
        self.model.check(device.seen, device.shown)
        return True

    def start(self, device, luck, packet=None, final=False):
        """A program begins, with another id, and as whatever release is there."""
        if device.version:
            self.ask(device, "crash")
        minor = 5 if device.disk and device.disk[0] == "journal" else 4
        names = [name for name in self.desks if supports(name, minor)]
        device.version = names[0] if final else names[luck % len(names)]
        self.desks[device.version].slot += 1
        device.slot, device.writer = self.desks[device.version].slot, self.draw()
        luck >>= 3
        if device.disk is None:
            return self.save(device, self.ask(device, "new", device.writer), (), luck, anew=True)
        form, file, seen = device.disk
        if form == "bare":
            stats["went over from 0.3"] += 1
            return self.save(device, self.ask(device, "adopt", device.writer, file), seen, luck, anew=True)
        if form == "journal":
            state, file = self.ask(device, "latest", file).split()
            assert state in ("ok", "cut"), state
        if packet:
            other, theirs = packet
            answer = self.ask(device, "recover", device.writer, file, other)
            seen = seen | theirs
            stats["recovered"] += 1
        else:
            answer = self.ask(device, "open", device.writer, file)
        return self.save(device, answer, seen, luck, anew=True)

    # Edits

    def edit_of(self, part, device, seen, shown, a, b, does):
        """An edit in words for the program, and as the model has it. None if there is nothing to edit."""
        add = lambda **edit: self.model.add(part=part, writer=device.writer, **edit)
        if part == "count":
            draw = b % 40
            by = 2**63 if draw == 2 else LAST_TIME if draw and draw % 5 == 0 else a % 9
            by = by if does % 3 else -by
            mine = [edit["by"] for edit in self.model.of("count", seen) if edit["writer"] == device.writer and edit["does"] == ("more" if does % 3 else "less")]
            words = ["more" if does % 3 else "less", abs(by)]
            return words, None if abs(sum(mine) + by) > LAST_TIME else add(by=by, does=words[0])
        now = max(0, self.now + [0, 0, 5, -500, 10**6][a % 5]) if a % 97 else LAST_TIME
        if part in ("register", "map"):
            key = b % 3 if part == "map" else 0
            value = None if part == "map" and does % 3 == 0 else (a >> 8) % 100
            last = max((write["time"] for write in self.model.writes(seen, key, part)), default=-1)
            words = ["write"] if part == "register" else ["set", key] if value is not None else ["unset", key]
            words += [value, now] if value is not None else [now]
            if last == LAST_TIME:
                return words, None
            return words, add(key=key, value=value, time=max(now, last + 1))
        if part == "set":
            value = a % 5
            entries = self.model.entries(seen)
            same = [at for at, other in entries.items() if other == value]
            if does % 2:
                # This log tracks membership. Keep all adds until a removal sees them,
                # even though the set stores just the latest observed replacement.
                return ["add", value], add(does="add", value=value, undoes=[])
            return ["remove", value], add(does="remove", undoes=same)
        # A list.
        items = shown.split()[1:]
        time = self.model.newest(seen) + 1
        what = ["insert", "insert", "insert", "put", "move", "move", "cut"][does % 7] if items else "insert"
        if what == "insert":
            at = a % (len(items) + 1)
            return ["insert", at, b % 100], add(does="insert", item="", value=b % 100, time=time, at=len(self.model.edits), index=at)
        at = a % len(items)
        item = items[at].rsplit(":", 1)[0]
        if what == "put":
            return ["put", at, b % 100], add(does="put", item=item, value=b % 100, time=time)
        if what == "cut":
            return ["cut", at], add(does="cut", item=item, time=0, clock=time - 1)
        to = b % len(items)
        if to == at:
            return ["move", at, to], add(does="still", item=item, time=0)
        return ["move", at, to], add(does="move", item=item, time=time, at=len(self.model.edits), index=to)

    def expected(self, items, edit):
        """The list right after an edit of this device."""
        items = list(items)
        names = [word.rsplit(":", 1)[0] for word in items]
        if edit["does"] == "insert":
            items.insert(edit["index"], None)
        elif edit["does"] == "put":
            items[names.index(edit["item"])] = f"{edit['item']}:{edit['value']}"
        elif edit["does"] == "cut":
            del items[names.index(edit["item"])]
        elif edit["does"] == "move":
            items.insert(edit["index"], items.pop(names.index(edit["item"])))
        return items

    def edit(self, device, a, b, does, luck):
        if self.kind == "note":
            # A draft edits one or two parts, each once: a second edit of a list would need its view in between.
            parts = [PARTS["note"][does % 4], PARTS["note"][(does >> 2) % 4]]
            parts = parts[:1] if (does >> 4) % 2 or parts[0] == parts[1] else parts
        else:
            parts = [self.kind]
        words, seen, last = [], set(device.seen), None
        before = dict(zip(self.model.parts, device.shown.split("|")))
        refused = False
        for part in parts:
            some, at = self.edit_of(part, device, device.seen, before[part], a, b, does >> 5)
            words += ["/", *some] if words else some
            if at is None:
                refused = True
                continue
            seen.add(at)
            if part == "list":
                last = self.model.edits[at]
        answer = self.ask(device, "edit", *words)
        if refused:
            assert answer == "no edit", (words, "is past the end of the numbers and was not refused")
            stats["refused"] += 1
            device.version = None
            return
        stats["edits"] += len(parts)
        if last and last["does"] == "insert":
            # Only the program can name the new item. The next dot of this writer is its first free one.
            last["item"] = self.next_dot(device)
        went_on = self.save(device, answer, seen, luck)
        if went_on and last:
            shown = dict(zip(self.model.parts, device.shown.split("|")))["list"].split()[1:]
            wanted = self.expected(before["list"].split()[1:], last)
            assert len(wanted) == len(shown) and all(one in (None, other) for one, other in zip(wanted, shown)), \
                f"{words} made {shown} of {before['list']}"

    def next_dot(self, device):
        """An insert takes the number that the list counts next, so its id is the writer and that number."""
        return f"{device.writer}:{self.model.newest(device.seen) + 1}"

    # Steps. Each has four random numbers, so that a life stays a life if some of its steps are taken out.

    def step(self, name, a, b, c, luck):
        device = self.devices[a % 4]
        self.now += c % 50
        if c % 60 == 7:
            self.now = max(0, self.now + [-900, 10**5, -10**5][b % 3])
        if device.disk and device.disk[0] == "bare" and not device.version:
            return self.step_bare(device, name, b, c, luck)
        if name == "bare" and device.disk is None and not device.version and self.kind != "note":
            device.disk, device.writer = ("bare", "-", frozenset()), self.draw()
            return
        if name == "start" or not device.version:
            self.start(device, luck)
            if not device.version:
                return
        if name == "edit":
            self.edit(device, b, c, luck >> 24, luck)
        elif name == "send":
            self.packets.append((self.ask(device, "packet"), device.seen))
            if device.disk[0] == "journal" and c % 4 == 0:
                self.damage(self.desks[device.version], device.disk[1], b, luck)
        elif name == "copy":
            self.copies.append(device.disk)
        elif name == "restore" and self.copies:
            device.disk = self.copies[b % len(self.copies)]
            if device.disk[0] == "bare":
                self.ask(device, "crash")
                device.version, device.writer = None, self.draw()
                return
            packets = [packet for packet in self.packets if packet[0][:2] >= "07"]
            stats["restored"] += 1
            self.start(device, luck, packets[c % len(packets)] if packets and c % 3 else None)
        elif name == "clone":
            other = self.devices[b % 4]
            if other is not device and other.version:
                self.ask(other, "crash")
                other.version = None
            if other is not device:
                other.disk = device.disk
                stats["cloned"] += 1
        elif name == "hear" and self.packets:
            self.hear(device, self.packets[-1 - (b % len(self.packets) if c % 2 else b % min(4, len(self.packets)))], c, luck)

    def hear(self, device, packet, c, luck):
        text, theirs = packet
        if c % 16 == 1:
            answer = self.ask(device, "receive", text[:2 * (c % (len(text) // 2))])
            assert answer.startswith("no "), "a packet that is cut short was taken"
            stats["cut packets"] += 1
        answer = self.ask(device, "receive", text)
        if answer.startswith("no "):
            assert text[:2] < "07" and "Kind" in answer, answer
            return
        stats["heard"] += 1
        self.save(device, answer, device.seen | theirs, luck)

    def damage(self, desk, journal, b, luck):
        """One byte goes bad. The journal has to say so, and to give what was saved last before that place."""
        ends, raw = [0], bytes.fromhex(journal)
        while ends[-1] < len(raw):
            ends.append(ends[-1] + 16 + int.from_bytes(raw[ends[-1]:][:8], "little"))
        at = b % len(raw)
        bad = raw[:at] + bytes([raw[at] ^ (luck % 255 + 1)]) + raw[at + 1:]
        good = max(end for end in ends if end <= at)
        before = desk.ask("latest", 0, raw[:good].hex()).split(" ")[1]
        state, file = desk.ask("latest", 0, bad.hex()).split(" ")
        assert state in ("cut", "damaged") and file == before, f"a bad byte at {at} of a journal gives {state}"
        stats["damaged journals"] += 1

    def step_bare(self, device, name, b, c, luck):
        """A device that keeps bare states and sends changes or whole states, by any release. It has one id until an old copy comes back."""
        form, state, seen = device.disk
        desk = self.desks[list(self.desks)[b % len(self.desks)]]
        if name == "start" and b % 3 == 0:
            if state != "-":
                self.start(device, luck)
        elif name == "edit" and self.kind != "note":
            shown = desk.ask("bare", device.writer, state).split(" ", 3)[3]
            words, at = self.edit_of(self.kind, device, seen, shown, b, c, luck >> 29)
            answer = desk.ask("bare", device.writer, state, *words)
            if at is None:
                assert answer == "no edit", (words, "was not refused")
                return
            if self.kind == "list" and self.model.edits[at]["does"] == "insert":
                self.model.edits[at]["item"] = f"{device.writer}:{self.model.newest(seen) + 1}"
            change = self.keep_bare(device, answer, seen | {at})
            if change and luck % 3:
                # The change of a counter has all that this writer counted, the others have this one edit.
                mine = [n for n in seen if self.model.edits[n]["writer"] == device.writer] if self.kind == "count" else []
                self.packets.append((change, frozenset([at, *mine])))
            stats["bare edits"] += 1
        elif name == "send" and state != "-":
            self.packets.append((state, seen))
        elif name == "copy" and state != "-":
            self.copies.append(device.disk)
        elif name == "restore" and self.copies and self.copies[b % len(self.copies)][0] == "bare":
            device.disk, device.writer = self.copies[b % len(self.copies)], self.draw()
        elif name == "hear" and self.packets:
            text, theirs = self.packets[b % len(self.packets)]
            answer = desk.ask("join", device.writer, state, text)
            if answer == "no bare state":
                assert text[:2] >= "07", "a bare state can't be read"
            else:
                self.keep_bare(device, answer, seen | theirs)
                stats["bare joins"] += 1

    def keep_bare(self, device, answer, seen):
        _, state, change, shown = answer.split(" ", 3)
        self.model.check(seen, shown)
        device.disk = "bare", state, frozenset(seen)
        return change

    def finish(self):
        """All get this release, meet, and nobody crashes any more."""
        calm = 2**48 - 1
        for device in self.devices:
            if device.disk and device.disk[1] == "-":
                device.disk = None
            for _ in range(2):
                self.start(device, calm, final=True)
        everything = frozenset().union(*(device.seen for device in self.devices))
        packets = [(self.ask(device, "packet"), device.seen) for device in self.devices]
        for device in self.devices:
            for packet in packets:
                self.hear(device, packet, 0, calm)
            assert device.seen == everything
        assert len({device.shown for device in self.devices}) == 1, "they met and show different things"
        for device in self.devices:
            self.ask(device, "crash")


WEIGHTS = {"edit": 9, "hear": 7, "send": 5, "start": 2, "copy": 1, "restore": 1, "clone": 0.5, "bare": 2.5}


def steps_of(seed):
    chance = random.Random(seed)
    names = chance.choices(list(WEIGHTS), list(WEIGHTS.values()), k=chance.choice([12, 40, 40, 120]))
    return [(name, *(chance.getrandbits(48) for _ in range(4))) for name in names]


def play(kind, desks, steps):
    life = Life(kind, desks)
    for step in steps:
        life.step(*step)
    life.finish()
    return life


def shortest(kind, programs, steps):
    """Takes out steps as long as the life still ends badly."""
    def fails(some):
        try:
            with ExitStack() as stack:
                play(kind, open_desks(programs, kind, stack), some)
        except AssertionError as problem:
            return str(problem) or "failed"
        return None

    size = len(steps) // 2
    while size:
        at = 0
        while at < len(steps):
            fewer = steps[:at] + steps[at + size:]
            if fails(fewer):
                steps = fewer
            else:
                at += size
        size //= 2
    return steps, fails(steps)


@contextmanager
def running(program, kind):
    desk = Desk(program, kind)
    with desk.process:
        yield desk
    if desk.process.returncode:
        raise RuntimeError(f"{program} ({kind}) exited with {desk.process.returncode}")


def open_desks(programs, kind, stack):
    if kind == "note":
        programs = {v: path for v, path in programs.items() if supports(v, 5)}
    return {v: stack.enter_context(running(path, kind)) for v, path in programs.items()}


def main():
    first, lives = int(sys.argv[1]), int(sys.argv[2])
    programs = {}
    for index, word in enumerate(sys.argv[3:]):
        if index == 0 and "=" not in word:
            version, path = "current", word
        else:
            version, path = word.split("=", 1)
        if version in programs:
            raise ValueError(f"duplicate release {version}")
        programs[version] = path
    if not any(supports(v, 4) for v in programs):
        raise ValueError("need a program with Document support (0.4 or later)")
    kinds = [kind for kind in KINDS if kind != "note" or any(supports(v, 5) for v in programs)]
    with ExitStack() as stack:
        desks = {kind: open_desks(programs, kind, stack) for kind in kinds}
        for seed in range(first, first + lives):
            kind = kinds[seed % len(kinds)]
            steps = steps_of(seed)
            try:
                play(kind, desks[kind], steps)
            except AssertionError as problem:
                steps, last = shortest(kind, programs, steps)
                print(f"seed {seed}, a {kind}: {problem}\nshortest: {last}", *steps, sep="\n  ")
                return 1
            stats[f"lives of a {kind}"] += 1
    print(f"{lives} lives from seed {first}:", ", ".join(f"{count} {what}" for what, count in sorted(stats.items())))
    return 0


if __name__ == "__main__":
    sys.exit(main())
