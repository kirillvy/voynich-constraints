"""Окружение: единый python и зависимости (правило линии «инструмент»)."""
import sys
import unittest


class TestEnv(unittest.TestCase):
    def test_python_version(self):
        self.assertGreaterEqual(sys.version_info[:2], (3, 11),
                                "проект рассчитан на python >= 3.11")

    def test_running_in_venv(self):
        self.assertNotEqual(sys.prefix, sys.base_prefix,
                            "запускайте через ./run (python из .venv), а не системный")

    def test_dependencies(self):
        import numpy  # noqa: F401
        import pandas  # noqa: F401

    def test_find_file_is_unique(self):
        import repo
        idx = repo._index()
        dup = {k: v for k, v in idx.items() if len(v) > 1}
        self.assertEqual(dup, {}, "в scripts/ есть файлы с одинаковыми именами")


if __name__ == "__main__":
    unittest.main()
