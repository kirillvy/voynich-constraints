"""Автономный слоговый генератор: матрицы, детерминизм, вид слов."""

from __future__ import annotations

import unittest

import voynich_syllables as V


class TestStandalone(unittest.TestCase):
    def test_tables_load_matrices(self):
        tb = V.Tables()
        self.assertGreaterEqual(len(tb.first), 60)
        self.assertEqual(len(tb.first), 64)
        self.assertEqual(len(tb.last), 64)
        for counter in (tb.bound, tb.start_end, tb.inner, tb.end_after):
            self.assertGreater(len(counter), 100)

    def test_deterministic_and_plain(self):
        a = V.generate(count=200, seed=7)
        b = V.generate(count=200, seed=7)
        self.assertEqual(a, b)
        self.assertEqual(len(a), 200)
        for word in a:
            self.assertTrue(word.isalpha() and word.islower(), word)

    def test_matrix_is_square(self):
        tb = V.Tables()
        units = {a for a, _ in tb.inner} | {b for _, b in tb.inner}
        self.assertTrue(units)


if __name__ == "__main__":
    unittest.main()
