"""Two copies of the refusal driver may share a checkout."""
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest


class Refusals(unittest.TestCase):
    def test_remove_scratch_on_early_exit(self):
        drivers = Path(__file__).parent / "refused"
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            suite = root / "tests/refused"
            suite.mkdir(parents=True)
            (root / "tmp").mkdir()
            (root / ".cache/upstream").mkdir(parents=True)
            for name in ["stand_ins.sh", "specs.sh"]:
                driver = suite / name
                shutil.copy(drivers / name, driver)
                # An incomplete checkout must fail, even before the checker starts.
                result = subprocess.run([driver], capture_output=True, timeout=10,
                                        env=dict(os.environ, TMPDIR=str(root / "tmp")))
                self.assertNotEqual(result.returncode, 0)
                self.assertIn(b"check", result.stderr)
                self.assertFalse(list((root / "tmp").iterdir()))

    def test_patch_needs_diagnostics(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            suite = root / "tests/refused"
            for name in ("tests/refused/code", "tests/refused/specs", ".cache/upstream",
                         "src", "specs", "proofs", "check"):
                (root / name).mkdir(parents=True)
            (root / "BUILD.bazel").touch()
            (root / "antt-project.json").write_text("{}")
            build = root / "build"
            build.write_text("#!/bin/bash\necho wanted\n! grep -qx two tests/refused/work/*/src/sample\n")
            build.chmod(0o755)
            check = root / "check/check.sh"
            check.write_text("#!/bin/bash\necho 'src/sample: in `wanted`:'\nexit 1\n")
            check.chmod(0o755)
            for kind, source in (("code", "src"), ("specs", "specs")):
                driver = suite / (kind + ".sh")
                shutil.copy(Path(__file__).parent / "refused" / driver.name, driver)
                (root / source / "sample").write_text("one\n")
                patch = suite / kind / "bad.patch"

                def run():
                    args = [driver, patch] if kind == "code" else [driver]
                    return subprocess.run(args, capture_output=True, timeout=10,
                                          env=dict(os.environ, RATTLE_BUILD=str(build),
                                                   RATTLE_TEST="/usr/bin/true", TMPDIR=folder))

                for marker in ("", "Refused: \n", "Refused:   \n"):
                    with self.subTest(kind=kind, marker=marker):
                        patch.write_text(marker + f"--- a/{source}/sample\n+++ b/{source}/sample\n"
                                         "@@ -1 +1 @@\n-one\n+two\n")
                        result = run()
                        self.assertNotEqual(result.returncode, 0)
                        self.assertIn(b"Refused:", result.stderr)

                patch.write_text(f"Refused: wanted\n--- a/{source}/sample\n+++ b/{source}/sample\n"
                                 "@@ -1,3 +1,3 @@\n before\n-one\n+two\n after\n")
                with self.subTest(kind=kind):
                    sample = root / source / "sample"
                    sample.write_text("before\none\nafter\n")
                    self.assertEqual(run().returncode, 0)
                    sample.write_text("stale\none\nafter\n")
                    self.assertNotEqual(run().returncode, 0)

    def test_clean_only_this_run(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            suite = root / "tests/refused"
            other = suite / "work/another"
            other.mkdir(parents=True)
            marker = other / "BUILD.bazel"
            marker.write_text("busy")
            for name in ("src", "specs", "proofs", "tmp"):
                (root / name).mkdir()
            (root / "BUILD.bazel").touch()
            driver = suite / "code.sh"
            shutil.copy(Path(__file__).parent / "refused/code.sh", driver)
            result = subprocess.run([driver], capture_output=True, text=True, timeout=10,
                                    env=dict(os.environ, RATTLE_BUILD="/usr/bin/false", TMPDIR=str(root / "tmp")))
            self.assertEqual(result.returncode, 1)
            self.assertIn("doesn't pass without a patch", result.stderr)
            self.assertEqual(list((suite / "work").iterdir()), [other])
            self.assertEqual(marker.read_text(), "busy")
            self.assertFalse(list((root / "tmp").iterdir()))


if __name__ == "__main__":
    unittest.main()
