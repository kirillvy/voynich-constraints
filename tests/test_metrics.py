#!/usr/bin/env python3
"""Единичные тесты метрик: синтетические тексты с известным ответом.

Смысл: проверить, что metrics() считает то, что мы думаем, а не то, что получилось.
Каждый тест строит крошечный текст, для которого ответ известен из теории.
"""
import os as _os
import sys as _sys
import unittest

_d = _os.path.dirname(_os.path.abspath(__file__))
_sys.path.insert(0, _os.path.join(_os.path.dirname(_d), "scripts", "lib"))
import metrics as C  # noqa: E402


class TestMetrics(unittest.TestCase):
    def test_keys(self):
        m = C.metrics(["daiin", "chol", "chol", "daiin"])
        for k in ("types", "hapax", "length", "h2", "succ", "top10", "within", "boundary"):
            self.assertIn(k, m)
            self.assertTrue(m[k] == m[k], "%s = NaN" % k)

    def test_no_information(self):
        # a->a всегда: нулевая неопределённость и нулевая связь
        # (текст большой, чтобы не ловить смещение оценки на границе слова)
        m = C.metrics(["aaa"] * 5000)
        self.assertAlmostEqual(m["h2"], 0.0, delta=1e-3)
        self.assertAlmostEqual(m["within"], 0.0, places=9)

    def test_two_cycle(self):
        # ababab...: следующая буква определена предыдущей
        m = C.metrics(["abababab"] * 1000)
        self.assertAlmostEqual(m["h2"], 0.0, delta=1e-3)

    def test_random_near_entropy(self):
        import random
        rnd = random.Random(5)
        letters = "abcdefghij"
        toks = ["".join(rnd.choice(letters) for _ in range(4)) for _ in range(4000)]
        m = C.metrics(toks)
        self.assertAlmostEqual(m["h2"], 3.3219, delta=0.08)   # log2(10)
        self.assertAlmostEqual(m["within"], 0.0, delta=0.05)  # буквы независимы

    def test_boundary_zero_when_independent(self):
        import random
        rnd = random.Random(7)
        toks = [rnd.choice("abcde") + "x" for _ in range(3000)]
        m = C.metrics(toks)
        self.assertAlmostEqual(m["boundary"], 0.0, delta=0.03)

    def test_boundary_positive_when_determined(self):
        # следующее слово всегда начинается с последней буквы предыдущего
        toks = ["ab", "ba"] * 3000
        m = C.metrics(toks)
        self.assertGreater(m["boundary"], 0.2)
        # ВНИМАНИЕ: метрика делит на число вхождений буквы во всём тексте, а не на
        # число вхождений в конце слова. Для такого цикла правильно 1,0, а формула
        # даёт 2,0. Это известное смещение (см. TESTING.md): тест фиксирует
        # поведение, чтобы исправление было осознанным, а не случайным.
        self.assertAlmostEqual(m["succ"], 2.0, delta=0.01)

    def test_hapax_and_types(self):
        m = C.metrics(["a", "a", "b"])
        self.assertEqual(m["types"], 2)
        self.assertAlmostEqual(m["hapax"], 50.0)      # из двух типов один одиночный
        self.assertAlmostEqual(m["length"], 1.0)

    def test_top10_range(self):
        m = C.metrics(["ab"] * 100 + ["cd"] * 100)
        self.assertGreaterEqual(m["top10"], 0.0)
        self.assertLessEqual(m["top10"], 100.0)


if __name__ == "__main__":
    unittest.main()
