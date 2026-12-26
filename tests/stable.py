"""Use copies. Even a display commits a fresh writer."""
from pathlib import Path
import subprocess
import sys
import tempfile

notes, states = (Path(p).resolve(strict=True) for p in sys.argv[1:])
here = Path(__file__).parent
written = subprocess.check_output([states], timeout=10)
for release in ("v0_5_1", "v1_0_0"):
    assert written == (here.parent / f"src/tests/states/{release}.rt").read_bytes()
for tag in ["v0.5.0", "v0.5.1"]:
    files = here / "notes" / tag
    with tempfile.TemporaryDirectory() as work:
        a, b = Path(work) / "a", Path(work) / "b"
        a.mkdir()
        b.mkdir()
        (a / "note").write_bytes((files / "archive").read_bytes())
        def run(*args):
            return subprocess.check_output([notes, *args], timeout=10)
        want = b"# Title\n- Line\n+ Tag\n"
        assert run(a) == want
        # A journal can exist even when the first receive failed.
        wrong = Path(work) / "wrong"
        wrong.write_bytes(b"\x07")
        failed = subprocess.run([notes, b, "receive", wrong], capture_output=True, timeout=10)
        assert failed.returncode != 0 and b"Kind" in failed.stderr and b"journal" in failed.stderr
        assert wrong.read_bytes() == b"\x07"
        assert run(b, "receive", files / "message") == want
        assert run(b, "receive", files / "message") == want
        later = run(a, "add", "Next", "More", "Tag")
        assert later == b"# Next\n- Line\n- More\n+ Tag\n"
        packet = Path(work) / "update"
        run(a, "send", packet)
        assert run(b, "receive", packet) == run(b) == later
        print(tag, "note, duplicate packet, edit, restart passed")
