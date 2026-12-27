"""A recovered note must be either the old display or the entire new one."""
from pathlib import Path
import random
import sys
import tempfile
import unittest
from unittest.mock import patch

with patch.object(sys, "argv", ["crashes.py", "/unused", "0", "0"]):
    import crashes


class Recovery(unittest.TestCase):
    def trial(self, recovered, acknowledge_only=False, fail=False, restart=None):
        after = "# title 1\n- A\n- B\n+ tA\n+ tB\n"

        def run(limit, full, folder, *args):
            note = Path(folder) / "note"
            if restart and not args and limit is not None:
                return restart
            if limit == 0:
                note.write_text(recovered)
                return 1, "", "cut"
            if args:
                if fail and limit is not None:
                    if limit > 500:
                        raise RuntimeError("unbounded cuts")
                    return 1, "", "error"
                if limit is None or not acknowledge_only:
                    note.write_text(after)
                return 0, after, ""
            return 0, note.read_text() if note.exists() else "", ""

        with tempfile.TemporaryDirectory() as root, patch.object(crashes, "run", run):
            folder = Path(root) / "a"
            folder.mkdir()
            crashes.step(str(folder), set(), {"A", "B"}, ["receive", "packet"], random.Random(4 if restart else 9), root)

    def test_success_without_writing(self):
        with self.assertRaises(AssertionError):
            self.trial("", acknowledge_only=True)

    def test_interrupted_reopen(self):
        for reply in [(-6, "", "panic"), (0, "wrong", "")]:
            with self.subTest(reply=reply), self.assertRaises(AssertionError):
                self.trial("", restart=reply)
        self.trial("", restart=(0, "", ""))

    def test_real_status(self):
        with patch.object(crashes.subprocess, "run") as child:
            child.return_value.returncode = 1
            self.assertEqual(crashes.run(0, True, "trial")[0], 1)

    def test_permanent_failure(self):
        with self.assertRaisesRegex(AssertionError, "no successful cut"):
            self.trial("", fail=True)

    def test_whole_packet(self):
        self.trial("")
        self.trial("# title 1\n- A\n- B\n+ tA\n+ tB\n")
        for broken in ("- A\n- B\n+ tA\n+ tB\n",
                       "# title 1\n- A\n- A\n- B\n+ tA\n+ tB\n",
                       "# title 1\n- B\n- A\n+ tA\n+ tB\n",
                       "# title 1\n- A\n+ tA\n"):
            with self.subTest(broken=broken), self.assertRaises(AssertionError):
                self.trial(broken)


if __name__ == "__main__":
    unittest.main()
