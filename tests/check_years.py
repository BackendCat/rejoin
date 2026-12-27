"""Check release selection and the history model."""

import sys
import unittest
from unittest.mock import Mock, patch
import years
from years import Model


class Releases(unittest.TestCase):
    def test_supplied_program_and_older_releases(self):
        args = ["years.py", "1", "0", "/now", "0.5.0=/old", "0.4.0=/single", "0.3.2=/bare"]
        with patch.object(sys, "argv", args), patch.object(years, "Desk") as desk:
            self.assertEqual(years.main(), 0)
        self.assertEqual([call.args[0] for call in desk.call_args_list if call.args[1] == "note"],
                         ["/now", "/old"])
        self.assertEqual([call.args[0] for call in desk.call_args_list if call.args[1] == "set"],
                         ["/now", "/old", "/single", "/bare"])

    def test_final_exchange_uses_current_program(self):
        current, old = Mock(slot=0), Mock(slot=0)
        def answer(word, *args):
            return {"new": "ok f", "open": "ok f", "start": "aa", "append": "bb",
                    "packet": "08", "receive": "ok f", "saved": "0", "latest": "ok f", "crash": ""}[word]
        current.ask.side_effect = old.ask.side_effect = answer
        life = years.Life("count", {"current": current, "0.4.0": old})
        life.finish()
        old.ask.assert_not_called()
        self.assertTrue(current.ask.called)

    def test_repeated_version_is_an_error(self):
        args = ["years.py", "1", "0", "/now", "0.5.0=/a", "0.5.0=/b"]
        with patch.object(sys, "argv", args), patch.object(years, "Desk"), self.assertRaises(ValueError):
            years.main()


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
