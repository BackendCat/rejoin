"""Check that the history oracle rejects malformed map displays."""

import unittest
from years import Model


class Display(unittest.TestCase):
    def test_unique_keys_in_order(self):
        model = Model("map")
        seen = {model.add(part="map", key=i, time=1, writer=1, value=i + 1) for i in range(2)}
        model.check_map(seen, "m 0=1 1=2")
        for text in ("m 0=9 0=1 1=2", "m 1=2 0=1"):
            with self.subTest(text=text), self.assertRaises(AssertionError):
                model.check_map(seen, text)


if __name__ == "__main__":
    unittest.main()
