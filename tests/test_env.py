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

    def test_repo_root(self):
        """Корень репозитория определяется из пакета, а не поиском по диску."""
        import os

        import scripts
        self.assertTrue(os.path.isdir(os.path.join(scripts.REPO, "scripts")))
        self.assertTrue(os.path.isfile(os.path.join(scripts.REPO, "AGENTS.md")))
        self.assertEqual(os.path.basename(scripts.SCRIPTS), "scripts")


if __name__ == "__main__":
    unittest.main()
