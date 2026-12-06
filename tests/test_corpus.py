"""Инварианты загрузчика: одни и те же токены из любого каталога, понятные ошибки.

Смысл: после переездов скриптов и переписывания путей числа молча расходились.
Тест ловит три вещи: одинаковый результат из разных cwd, отсутствие «тихого» пустого
корпуса и сообщение с подсказкой, если файла нет.
"""
import os
import subprocess
import sys
import unittest

from scripts.lib.out import corpus

_repo = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


class TestCorpus(unittest.TestCase):
    def test_manuscript_size(self):
        toks = corpus.manuscript()
        self.assertEqual(len(toks), 34960, "канон: 34 960 токенов")
        self.assertEqual(len(set(toks)), 7045, "канон: 7 045 типов")

    def test_same_from_any_cwd(self):
        code = "from scripts.lib.out import corpus; print(len(corpus.manuscript()))"
        env = {**os.environ, "PYTHONPATH": _repo}
        a = subprocess.run([sys.executable, "-c", code], cwd=_repo, env=env,
                           capture_output=True, text=True, check=False).stdout.strip()
        b = subprocess.run([sys.executable, "-c", code], cwd="/tmp", env=env,
                           capture_output=True, text=True, check=False).stdout.strip()
        self.assertEqual(a, "34960")
        self.assertEqual(a, b, "результат не должен зависеть от cwd")

    def test_missing_file_has_hint(self):
        with self.assertRaises(FileNotFoundError) as ctx:
            corpus.file("такого-файла-нет.txt")
        self.assertIn("fetch_all", str(ctx.exception))

    def test_corpora_are_distinct(self):
        a = corpus.file("cucina.txt")[:500]
        b = corpus.file("martino_clean.txt")[:500]
        self.assertNotEqual(a, b, "два корпуса не должны быть одним файлом")


if __name__ == "__main__":
    unittest.main()
