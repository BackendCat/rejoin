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
