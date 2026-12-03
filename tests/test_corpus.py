#!/usr/bin/env python3
"""Инварианты загрузчика: одни и те же токены из любого каталога, понятные ошибки.

Смысл: после переездов скриптов и переписывания путей числа молча расходились.
Тест ловит три вещи: одинаковый результат из разных cwd, отсутствие «тихого» пустого
корпуса и сообщение с подсказкой, если файла нет.
"""
import os
import subprocess
import sys
import unittest

_repo = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_sys_path = _repo  # корень репозитория: пакет scripts выставит пути сам


class TestCorpus(unittest.TestCase):
    def test_manuscript_size(self):
        sys.path.insert(0, _sys_path)
        from scripts.lib.out import corpus
        toks = corpus.manuscript()
        self.assertEqual(len(toks), 34960, "канон: 34 960 токенов")
        self.assertEqual(len(set(toks)), 7045, "канон: 7 045 типов")

    def test_same_from_any_cwd(self):
        code = ("import sys; sys.path.insert(0, %r); from scripts.lib.out import corpus; "
                "print(len(corpus.manuscript()))" % _sys_path)
        a = subprocess.run([sys.executable, "-c", code], cwd=_repo,
                           capture_output=True, text=True).stdout.strip()
        b = subprocess.run([sys.executable, "-c", code], cwd="/tmp",
                           capture_output=True, text=True).stdout.strip()
        self.assertEqual(a, "34960")
        self.assertEqual(a, b, "результат не должен зависеть от cwd")

    def test_missing_file_has_hint(self):
        sys.path.insert(0, _sys_path)
        from scripts.lib.out import corpus
        with self.assertRaises(FileNotFoundError) as ctx:
            corpus.file("такого-файла-нет.txt")
        self.assertIn("fetch_all.py", str(ctx.exception))

    def test_corpora_are_distinct(self):
        sys.path.insert(0, _sys_path)
        from scripts.lib.out import corpus
        a = corpus.file("cucina.txt")[:500]
        b = corpus.file("martino_clean.txt")[:500]
        self.assertNotEqual(a, b, "два корпуса не должны быть одним файлом")


if __name__ == "__main__":
    unittest.main()
