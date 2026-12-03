#!/usr/bin/env python3
"""Золотые числа: канон воспроизводится с точностью до допуска.

Если тест падает — изменилась либо рукопись (не бывает), либо загрузчик/метрика.
Тогда это событие: сначала понять причину, потом обновить канон в docs/INDEX.md,
RESULTS.md и здесь ОДНИМ коммитом.
"""
import os
import sys
import unittest

_repo = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(_repo, "scripts", "lib"))

GOLD = dict(types=7045, hapax=68.0, length=4.98, h2=2.32,
            succ=12.78, top10=35.6, within=1.67, boundary=0.164)
TOL = dict(types=0, hapax=0.15, length=0.015, h2=0.015,
           succ=0.06, top10=0.15, within=0.01, boundary=0.004)


class TestCanonical(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import corpus
        import metrics as C
        cls.m = C.metrics(corpus.manuscript())

    def test_each_number(self):
        for k, want in GOLD.items():
            with self.subTest(metric=k):
                got = self.m[k]
                self.assertAlmostEqual(got, want, delta=TOL[k],
                                       msg="%s: %.4f вместо %.4f" % (k, got, want))


if __name__ == "__main__":
    unittest.main()
