"""Стык на первом порядке: устройство детерминировано и не выходит за словарь."""
import unittest

from scripts.experiments.boundary.transfer import Device

WORDS = ["qo", "aiin", "dal", "kchy", "s", "olkal"] * 10


class TestDevice(unittest.TestCase):
    def test_words_come_from_the_corpus(self):
        out = Device(WORDS).generate(200, seed=3)
        self.assertEqual(len(out), 200)
        self.assertTrue(set(out) <= set(WORDS))

    def test_seed_repeats_and_changes(self):
        dev = Device(WORDS)
        self.assertEqual(dev.generate(100, seed=1), dev.generate(100, seed=1))
        self.assertNotEqual(dev.generate(100, seed=1), dev.generate(100, seed=2))

    def test_iid_control_has_no_last_letter_conditioning(self):
        dev = Device(WORDS)
        iid = dev.generate(500, seed=1, order=False)
        table = dev.generate(500, seed=1, order=True)
        self.assertNotEqual(iid, table)


if __name__ == "__main__":
    unittest.main()
