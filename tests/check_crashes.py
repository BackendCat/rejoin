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
    def trial(self, recovered):
        after = "# title 1\n- A\n- B\n+ tA\n+ tB\n"

        def run(limit, full, folder, *args):
            if limit == 0:
                return 1, "", "cut"
            if args:
                return 0, after, ""
            return 0, recovered if Path(folder).name == "trial" else "", ""

        with tempfile.TemporaryDirectory() as root, patch.object(crashes, "run", run):
            folder = Path(root) / "a"
            folder.mkdir()
            crashes.step(str(folder), set(), {"A", "B"}, ["receive", "packet"], random.Random(9), root)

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
