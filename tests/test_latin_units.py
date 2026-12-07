"""Латинские 64 единицы: размер, буквы/единицу, разбор."""

import unittest

from scripts.experiments.generators import latin_units as LU


class TestLatinUnits(unittest.TestCase):
    def test_units_size_and_shapes(self):
        units = LU.build_units()
        self.assertEqual(len(units), 64)
        self.assertTrue(all(1 <= len(u) <= 3 for u in units))

    def test_compression_at_64(self):
        units = LU.build_units()
        words = LU.latin_words()
        seg = [u for w in words for u in LU._segment_or_singles(w, units)]
        self.assertAlmostEqual(sum(map(len, seg)) / len(seg), 1.42, places=2)

    def test_segment_greedy(self):
        units = LU.build_units()
        seg = LU._segment_or_singles("aqua", units)
        self.assertEqual("".join(seg), "aqua")


if __name__ == "__main__":
    unittest.main()
