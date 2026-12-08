"""Золотые числа: канон воспроизводится с точностью до допуска.

Если тест падает — изменилась либо рукопись (не бывает), либо загрузчик/метрика.
Тогда это событие: сначала понять причину, потом обновить канон в docs/INDEX.md,
RESULTS.md и здесь ОДНИМ коммитом.
"""
import unittest

GOLD = {"types": 7104, "hapax": 67.948, "length": 4.947, "h2": 2.326, "succ": 8.213, "top10": 35.607, "within": 1.668, "boundary": 0.175}
TOL = {"types": 0, "hapax": 0.15, "length": 0.015, "h2": 0.015,
           "succ": 0.06, "top10": 0.15, "within": 0.01, "boundary": 0.004}


class TestCanonical(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from scripts.lib.core import metrics as C
        from scripts.lib.out import corpus
        cls.m = C.metrics(corpus.manuscript())

    def test_each_number(self):
        for k, want in GOLD.items():
            with self.subTest(metric=k):
                got = self.m[k]
                self.assertAlmostEqual(got, want, delta=TOL[k],
                                       msg=f"{k}: {got:.4f} вместо {want:.4f}")


if __name__ == "__main__":
    unittest.main()
