"""Отдельный инвентарь k/t-конверсий."""
import unittest

from notebooks.dictionary import conversions as C
from notebooks.dictionary.ambiguity import remove_decision, save_decision


class TestConversions(unittest.TestCase):
    def test_otoky_is_o_o_y(self):
        got = C.convert("otoky")
        self.assertEqual(got["reading"], "ooy")
        self.assertEqual(got["segments"], ["o", "o", "y"])
        self.assertEqual(got["removed"], ["t", "k"])

    def test_qotchedy_removes_t(self):
        got = C.convert("qotchedy")
        self.assertEqual(got["segments"], ["qo", "che", "dy"])
        self.assertEqual(got["removed"], ["t"])

    def test_qokaly_uses_decision(self):
        got = C.convert("qokaly")
        self.assertEqual(got["segments"], ["qo", "a", "ly"])
        self.assertEqual(got["removed"], ["k"])

    def test_okeeo_keeps_ee(self):
        got = C.convert("okeeo")
        self.assertEqual(got["segments"], ["o", "ee", "o"])

    def test_null_marker_roundtrip(self):
        try:
            save_decision("tetst", ("te", "(t)", "st"))
            self.assertEqual(C.convert("tetst")["segments"], ["te", "st"])
        finally:
            remove_decision("tetst")

    def test_unknown_null_marker_rejected(self):
        with self.assertRaises(ValueError):
            save_decision("testnull2", ("(x)", "y"))

    def test_ky_is_buffer_before_y(self):
        self.assertEqual(C.convert("sheeky")["segments"], ["she", "ey"])
        self.assertEqual(C.convert("qoky")["segments"], ["qo", "y"])
        self.assertEqual(C.convert("cheky")["segments"], ["che", "y"])

    def test_stats_and_rows(self):
        st = C.stats()
        self.assertGreater(st["words"], 1000)
        self.assertGreater(st["tokens"], st["words"])
        self.assertIn("k", st["removed"])
        self.assertTrue(any(r["kind"] == "label" for r in C.rows()))


if __name__ == "__main__":
    unittest.main()
