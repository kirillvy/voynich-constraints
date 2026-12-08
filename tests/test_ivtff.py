"""Тесты IVTFF-разбора."""

import unittest

from scripts.lib.text import ivtff


class TestIvtff(unittest.TestCase):
    def test_uncertain_takes_primary(self):
        self.assertEqual(ivtff.tokens("a[cth:oto]b.c"), ["acthb", "c"])

    def test_ligature_is_one_token(self):
        self.assertEqual(ivtff.tokens("x{a@132}y z"), ["xay", "z"])

    def test_tags_removed(self):
        self.assertEqual(ivtff.tokens("<%>fachys.ykal<$>"), ["fachys", "ykal"])

    def test_gap_dropped(self):
        self.assertEqual(ivtff.tokens("ab?.cd"), ["ab", "cd"])

    def test_counts(self):
        self.assertEqual(ivtff.counts("a[b:c]{d?}?"),
                         {"uncertain": 1, "ligature": 1, "gap": 2})
