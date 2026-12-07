"""Автономный слоговый генератор: таблицы, детерминизм, вид слов."""

from __future__ import annotations

import unittest

import voynich_syllables as V


class TestStandalone(unittest.TestCase):
    def test_tables_load_all_files(self):
        tb = V.Tables()
        self.assertEqual(len(tb.first), 64)
        self.assertGreater(len(tb.inner), 1500)
        self.assertGreater(len(tb.bound), 1500)
        self.assertGreater(len(tb.by_start), 60)
        self.assertTrue(tb.units())

    def test_deterministic_and_plain(self):
        a = V.generate(count=200, seed=7)
        b = V.generate(count=200, seed=7)
        self.assertEqual(a, b)
        self.assertEqual(len(a), 200)
        for word in a:
            self.assertTrue(word.isalpha() and word.islower(), word)

    def test_rare_words_are_nerved(self):
        tb = V.Tables()
        rare = [n for bag in tb.by_start.values() for n in bag.values() if n <= 10]
        self.assertTrue(rare)
        self.assertEqual(set(rare), {1})


if __name__ == "__main__":
    unittest.main()
