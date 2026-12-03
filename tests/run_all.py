#!/usr/bin/env python3
"""Запуск всех тестов: python3 tests/run_all.py

Уровни (см. TESTING.md):
  L1 — метрики на синтетике с известным ответом;
  L2 — золотые числа рукописи;
  L3 — инварианты загрузчика;
  L4 — груз: ни одного «open("data/...")» в скриптах.
"""
import os
import re
import sys
import unittest

_here = os.path.dirname(os.path.abspath(__file__))
_repo = os.path.dirname(_here)
sys.path.insert(0, _repo)


class TestNoHardcodedDataPaths(unittest.TestCase):
    """L4: скрипты не должны открывать data/ руками — только corpus.path()."""

    def test_scripts(self):
        bad = []
        scripts = os.path.join(_repo, "scripts")
        for base, _dirs, files in os.walk(scripts):
            for f in files:
                if not f.endswith(".py"):
                    continue
                p = os.path.join(base, f)
                src = open(p, encoding="utf-8", errors="ignore").read()
                for i, line in enumerate(src.splitlines(), 1):
                    if re.search(r'open\(\s*["\']data/', line):
                        bad.append("%s:%d" % (os.path.relpath(p, _repo), i))
        self.assertEqual(bad, [], "прямые пути к data/: {}".format(", ".join(bad[:5])))


def main():
    loader = unittest.TestLoader()
    suite = unittest.TestSuite()
    suite.addTests(loader.discover(_here, pattern="test_*.py", top_level_dir=_repo))
    suite.addTests(loader.loadTestsFromTestCase(TestNoHardcodedDataPaths))
    res = unittest.TextTestRunner(verbosity=2).run(suite)
    sys.exit(0 if res.wasSuccessful() else 1)


if __name__ == "__main__":
    main()
