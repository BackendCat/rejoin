"""Protect both journals on repair. Run with the path to examples/notes/notes."""
import fcntl
from pathlib import Path
import resource
import subprocess
import sys
import tempfile

program = Path(sys.argv[1]).resolve()


def small_disk():
    resource.setrlimit(resource.RLIMIT_FSIZE, (16, 16))


with tempfile.TemporaryDirectory() as folder:
    root = Path(folder)
    note = root / "note"
    copy = root / "note.damaged"

    def run(*args, ok=True, limit=False, error=None, device=root):
        result = subprocess.run([program, device, *args], capture_output=True, timeout=10,
                                preexec_fn=small_disk if limit else None, umask=0o022)
        assert (result.returncode == 0) == ok, (args, result)
        if error:
            assert error in result.stderr, (args, result)
        return result.stdout

    def bad_arguments():
        for args in [("shwo",), ("show", "extra"), ("send",), ("receive",),
                     ("add", "title", "line"), ("add", "title", "two", "words", "tag"),
                     ("repair", "file", "extra")]:
            run(*args, ok=False)
        for name in ("note", "note.new", "note.damaged", "lock"):
            run("send", root / name, ok=False)
        run("receive", root / "absent", ok=False)

    bad_arguments()
    assert not list(root.iterdir())
    run("repair", ok=False)
    assert not note.exists()
    run("add", "title", "first", "tag")
    assert note.stat().st_mode & 0o077 == 0
    stale = root / "note.new"
    stale.write_bytes(b"old unfinished write")
    stale.chmod(0o644)
    short = note.read_bytes() + b"\x01"
    note.write_bytes(short)
    bad_arguments()
    packet = root / "packet"
    for reserved in (note, stale):
        packet.hardlink_to(reserved)
        run("send", packet, ok=False)
        assert packet.samefile(reserved)
        packet.unlink()
    assert note.read_bytes() == short
    assert stale.read_bytes() == b"old unfinished write"
    assert b"first" in run("show")
    assert note.stat().st_mode & 0o077 == 0
    base = note.read_bytes()
    # A busy lock must not erase a journal linked under the lock name.
    lock = root / "lock"
    lock.unlink()
    lock.hardlink_to(note)
    with lock.open("rb") as held:
        fcntl.flock(held, fcntl.LOCK_EX)
        run("show", ok=False)
        assert note.read_bytes() == base, (len(base), note.stat().st_size)
    lock.unlink()
    header = (24).to_bytes(8, "little") * 2
    for n in range(9, 16):
        raw = base + header[:n-1] + bytes([header[n-1] ^ 1])
        note.write_bytes(raw)
        run("show", ok=False, error=b"damaged")
        assert note.read_bytes() == raw and not copy.exists()
    # A partial matching header and a partial body remain recoverable.
    for tail in (bytes(15), header[:9], header[:15], header + bytes(23)):
        note.write_bytes(base + tail)
        assert b"first" in run("show", error=b"incomplete")
    sub = root / "other"
    sub.mkdir()
    for reserved in (stale, copy):
        run("send", reserved, ok=False)
        run("send", sub / ".." / reserved.name, ok=False)
        link = sub / "packet"
        link.symlink_to(reserved)
        run("send", link, ok=False)
        link.unlink()
        assert not reserved.exists()
        run("send", sub / reserved.name)
        assert (sub / reserved.name).stat().st_size > 0
    run("send", packet)
    assert packet.stat().st_mode & 0o077 == 0
    note.rename(root / "safe")
    run("repair", packet, ok=False)
    assert not note.exists()
    assert b"first" in run("receive", packet)
    run("repair", packet, "extra", ok=False)
    run("add", "title", "second", "tag")
    peer = root / "peer"
    peer.mkdir()
    run("receive", packet, device=peer)
    run("add", "title", "remote", "tag", device=peer)
    run("send", packet, device=peer)
    damaged = note.read_bytes() + bytes(16)
    note.write_bytes(damaged)
    run("show", ok=False)
    assert note.read_bytes() == damaged and not copy.exists()
    broken = root / "broken"
    broken.write_bytes(packet.read_bytes()[:9])
    run("repair", broken, ok=False, error=b"repair packet refused")
    assert note.read_bytes() == damaged and not copy.exists()
    run("repair", packet, ok=False, limit=True)
    assert note.read_bytes() == damaged
    copy.rename(root / "short")
    repaired = run("repair", packet, error=b"note.damaged. Edits may be missing")
    assert sorted(row for row in repaired.splitlines() if row.startswith(b"- ")) == [b"- first", b"- remote", b"- second"]
    assert repaired == run("show")
    assert copy.read_bytes() == damaged
    assert copy.stat().st_mode & 0o077 == 0
    run("send", note, ok=False)
    run("send", root / "lock", ok=False)
    alias = root / "alias"
    alias.hardlink_to(copy)
    run("send", alias, ok=False)
    assert copy.read_bytes() == damaged
    alias.unlink()
    alias.symlink_to(note)
    run("send", alias, ok=False)
    assert b"second" in run("show")
    packet.write_bytes(bytes(4096))
    run("send", packet)
    assert b"second" in run("receive", packet)
    before = note.read_bytes() + bytes(17)
    note.write_bytes(before)
    run("repair", ok=False)
    assert copy.read_bytes() == damaged and note.read_bytes() == before
    copy.rename(root / "previous")
    assert b"second" in run("repair", error=b"note.damaged. Edits may be missing")
    assert copy.read_bytes() == before
    print("read refusal, short copy, first repair, occupied name, retry passed")

    run("add", "title", "last", "tag", device=peer)
    raw = bytearray((peer / "note").read_bytes())
    raw[-1] ^= 1
    (peer / "note").write_bytes(raw)
    assert b"last" not in run("repair", device=peer, error=b"note.damaged. Edits may be missing")
    assert (peer / "note.damaged").read_bytes() == raw

    displays = set()
    for i, (line, tag) in enumerate([("x\n+ y", "z"), ("x", "y\n+ z"), (r"x\n+ y", "z")]):
        folder = root / str(i)
        folder.mkdir()
        shown = run("add", "T\r\n# T", line, tag, device=folder)
        assert shown == run("show", device=folder)
        assert shown.startswith(b"# T\\r\\n# T\n") and len(shown.splitlines()) == 3
        displays.add(shown)
    assert len(displays) == 3

    separators = "\v\f\x1c\x1d\x1e\x85\u2028\u2029"
    folder = root / "separators"
    folder.mkdir()
    shown = run("add", "T", separators + "+ tag", "tag", device=folder)
    assert shown.decode().splitlines() == [
        "# T", r"- \u{b}\u{c}\u{1c}\u{1d}\u{1e}\u{85}\u{2028}\u{2029}+ tag", "+ tag"
    ]
