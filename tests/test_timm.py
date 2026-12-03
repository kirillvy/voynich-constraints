"""L2: порт Timm воспроизводит джар (детерминизм и побайтовое совпадение)."""
import os
import sys
import unittest

_here = os.path.dirname(os.path.abspath(__file__))
_repo = os.path.dirname(_here)
sys.path.insert(0, _repo)

from scripts.mechanisms.generators import timm  # noqa: E402


class TestTimmPort(unittest.TestCase):

    def test_deterministic(self):
        """Два прогона с одним seed дают одинаковый текст."""
        first = timm.generate(lines=20, seed=19)
        second = timm.generate(lines=20, seed=19)
        self.assertEqual(first, second)

    def test_matches_jar(self):
        """Весь текст совпадает с выводом джара (все 4300 строк)."""
        from scripts.lib.out import corpus
        try:
            path = corpus.path(corpus.TIMM)
        except Exception:
            path = ""
        if not os.path.exists(path):
            self.skipTest("нет data/third_party/timm_selfcitation.txt")
        jar = []
        with open(path, encoding="utf-8") as handle:
            for raw in handle:
                if raw.startswith("#"):
                    continue
                jar.append(raw.rstrip("\n"))
        port = timm.generate(lines=len(jar), seed=19)
        self.assertEqual(port, jar)

    def test_seed_changes_text(self):
        """Другой seed даёт другой текст (генератор не вырожден)."""
        self.assertNotEqual(timm.generate(lines=20, seed=19),
                            timm.generate(lines=20, seed=7))


if __name__ == "__main__":
    unittest.main()
