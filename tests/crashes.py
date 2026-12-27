#!/usr/bin/env python3
"""crashes.py PROGRAM HISTORIES SEED: runs `examples/notes` on two devices, and limits the size of each save.

A limit on the file size makes the kernel write the bytes before it, and then kill the program or refuse the rest, as a
full disk does. After each stop, a new start has to show every edit that was acknowledged, and besides those at most the
one that was stopped, never by half.
"""
import os, random, resource, shutil, signal, subprocess, sys, tempfile

starts = kills = kept = 0

def run(limit, full, *args):
    global starts
    starts += 1
    def pre():
        if full:
            signal.signal(signal.SIGXFSZ, signal.SIG_IGN)
        else:
            signal.signal(signal.SIGXFSZ, signal.SIG_DFL)
        resource.setrlimit(resource.RLIMIT_CORE, (1, 1))  # With 0, a program that handles dumps would still be started.
        if limit is not None:
            resource.setrlimit(resource.RLIMIT_FSIZE, (limit, limit))
    done = subprocess.run([program, *args], capture_output=True, text=True, preexec_fn=pre, timeout=10)
    return done.returncode, done.stdout, done.stderr

def lines(out):
    return {row[2:] for row in out.splitlines() if row.startswith("- ")}

def tags(out):
    return {row[2:] for row in out.splitlines() if row.startswith("+ ")}

def check(folder, acked, tried, why):
    global kept
    code, out, err = run(None, False, folder)
    assert code == 0, (why, code, err)
    shown = lines(out)
    assert acked <= shown <= acked | tried, (why, "lost", acked - shown, "extra", shown - acked - tried)
    assert {"t" + it for it in shown} == tags(out), (why, "half an edit")
    kept += shown != acked
    return out

def step(folder, acked, tried, args, rng, root):
    """Every cut of this step on a copy, then the step itself."""
    global kills
    trial = root + "/trial"
    before = ""
    if args:
        code, before, err = run(None, False, folder)
        assert code == 0, (args, err)
    # Keep a pristine copy. Run the unrestricted command first so a permanent
    # error fails immediately and we can compare each cut as soon as it happens.
    with tempfile.TemporaryDirectory(dir=root) as saved:
        shutil.copytree(folder, saved, dirs_exist_ok=True)
        code, out, err = run(None, False, folder, *args)
        assert code == 0, (args, err)
        expected = acked | tried
        assert lines(out) == expected and tags(out) == {"t" + it for it in expected}, (args, out)
        assert len(out.splitlines()) == 2 * len(expected) + bool(expected), (args, out)
        if args and args[0] == "add":
            assert out.startswith("# " + args[1] + "\n"), (args, out)

        # Allow room for a staged replacement and differences in journal deltas.
        size = os.path.getsize(folder + "/note")
        if os.path.exists(saved + "/note"):
            size += os.path.getsize(saved + "/note")
        for cut in range(2 * size + 1):
            if os.path.exists(trial):
                shutil.rmtree(trial)
            shutil.copytree(saved, trial)
            code, shown, err = run(cut, rng.random() < .5, trial, *args)
            if code == 0:
                assert shown == out, (args, cut, "wrong acknowledgement", shown, out)
                assert os.path.isfile(trial + "/note"), (args, cut, "missing journal")
                status, reopened, error = run(None, False, trial)
                assert status == 0 and reopened == out, (args, cut, "lost acknowledged save", reopened, out, error)
                return expected
            assert code in (1, -signal.SIGXFSZ), (args, cut, code, err)
            kills += 1
            displayed = None
            if rng.random() < .2:  # The start that recovers is stopped as well.
                limit = rng.randrange(cut + 200)
                status, display, error = run(limit, rng.random() < .5, trial)
                assert status in (0, 1, -signal.SIGXFSZ), (args, cut, "restart", limit, status, error)
                if status == 0:
                    displayed = display
            recovered = check(trial, acked, tried, (args, cut, err))
            if displayed is not None:
                assert displayed == recovered, (args, cut, "restart changed", displayed, recovered)
            assert recovered in (before, out), (args, cut, "partial save", recovered, before, out)
        raise AssertionError((args, "no successful cut", cut, err))

if __name__ == "__main__":
    program, count, seed = os.path.abspath(sys.argv[1]), int(sys.argv[2]), int(sys.argv[3])
    for history in range(seed, seed + count):
        rng = random.Random(history)
        root = tempfile.mkdtemp(dir="/dev/shm")
        have = {}
        for name in "ab":
            os.mkdir(f"{root}/{name}")
            have[name] = step(f"{root}/{name}", set(), set(), [], rng, root)
        for turn in range(3):
            name = rng.choice("ab")
            folder = f"{root}/{name}"
            if rng.random() < .7 or not have["a"] | have["b"]:
                line = f"{history}-{turn}" + "x" * rng.randrange(60)
                have[name] = step(folder, have[name], {line}, ["add", f"title {turn}", line, "t" + line], rng, root)
            else:
                other = "b" if name == "a" else "a"
                assert run(None, False, f"{root}/{other}", "send", root + "/packet")[0] == 0
                have[name] = step(folder, have[name], have[other], ["receive", root + "/packet"], rng, root)
        shutil.rmtree(root)
    print(f"histories {count} starts {starts} cuts {kills} cut saves that were whole all the same {kept}")
