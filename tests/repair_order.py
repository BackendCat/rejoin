"""Linux only. Pass absolute paths to the notes program and strace."""
from pathlib import Path
import subprocess
import sys
import tempfile

program, tracer = (str(Path(arg).resolve()) for arg in sys.argv[1:])
with tempfile.TemporaryDirectory() as tmp:
    folder = Path(tmp).resolve()
    subprocess.check_output([program, folder, "add", "title", "line", "tag"], timeout=10)
    with (folder / "note").open("ab") as f:
        f.write(bytes(16))
    log = folder / "trace"
    subprocess.check_output([
        tracer, "-y", "-e", "trace=fsync,fdatasync,rename,renameat,renameat2", "-o", log,
        program, folder, "repair",
    ], timeout=10)
    events = []
    for line in log.read_text().splitlines():
        if line.endswith("= 0"):
            if line.startswith(("fsync(", "fdatasync(")):
                events.append(Path(line.split("<", 1)[1].split(">", 1)[0]))
            if line.startswith("rename") and f'"{folder}/note"' in line:
                events.append("rename")
    assert events == [folder / "note.damaged", folder, folder / "note.new", "rename", folder], events
    print("copy, directory, replacement, rename, directory")
