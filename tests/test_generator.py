"""Генератор на слогах (ADR-0018): инвентарь, буфер, детерминизм, контроли.

Проверки держат то, что легко сломать молча: буферы не попадают в единицы,
seed повторяет выборку, длина не выходит из диапазона, контроли меняют
обучение, а не вывод.
"""
import re
import unittest
from typing import Any

from scripts.lib.text import inventory
from scripts.lib.text.syllables import learned_units
from scripts.mechanisms.generators import syllables as G
from scripts.mechanisms.generators.syllables.inventory import _training
from scripts.mechanisms.generators.syllables.model import _junction

UNIT = re.compile(r"^[a-z]+$")


class TestInventory(unittest.TestCase):
    def test_readings_strip_buffers(self):
        items = G.readings()
        self.assertGreater(len(items), 200)
        for t in items:
            self.assertTrue(t.units)
            for u in t.units:
                self.assertNotIn(u, G.BUFFERS)
                self.assertRegex(u, UNIT)

    def test_readings_have_buffers_only_on_junctions(self):
        for t in G.readings():
            for i in t.buffers:
                self.assertLess(i, len(t.units) - 1)

    def test_merged_buffer_keeps_one_syllable(self):
        # README: she·e(k)y — чтение she·ey (2 слога), а не she·e·y
        items = {t.type: t for t in G.readings()}
        self.assertEqual(items["cheeky"].units, ("che", "ey"))
        self.assertEqual(items["cheeky"].buffers, frozenset())
        self.assertEqual(items["ky"].units, ("y",))

    def test_articles_are_three_parts_at_most(self):
        items = G.articles()
        self.assertGreater(len(items), 200)
        for t in items:
            self.assertLessEqual(len(t.units), 3)
            for u in t.units:
                self.assertRegex(u, UNIT)

    def test_wheel_is_full_product(self):
        items = G.wheel()
        n = len(inventory.PRE_WHEEL) * len(inventory.CORE_WHEEL) * len(inventory.SUF_WHEEL)
        self.assertEqual(len(items), n)


class TestWord(unittest.TestCase):
    def test_surface_keeps_buffer_reading_drops_it(self):
        w = G.Word(("qo", "(k)", "a", "iin"))
        self.assertEqual(w.text, "qokaiin")
        self.assertEqual(w.reading, ("qo", "a", "iin"))
        self.assertEqual(w.split, "qo·(k)·a·iin")
        self.assertEqual(w.reading_split, "qo·a·iin")

    def test_embedded_buffer_is_one_syllable(self):
        w = G.Word(("she", "e(k)y"))
        self.assertEqual(w.text, "sheeky")
        self.assertEqual(w.reading, ("she", "ey"))
        self.assertEqual(w.reading_split, "she·ey")


class TestGenerate(unittest.TestCase):
    def test_seed_repeats_and_changes(self):
        a = G.generate(G.Config(count=40, seed=7))
        b = G.generate(G.Config(count=40, seed=7))
        c = G.generate(G.Config(count=40, seed=8))
        self.assertEqual([w.text for w in a], [w.text for w in b])
        self.assertNotEqual([w.text for w in a], [w.text for w in c])

    def test_buffer_off_and_on(self):
        off = G.generate(G.Config(count=300, buffer=0))
        self.assertFalse(any(p in G.BUFFERS for w in off for p in w.parts))
        on = G.generate(G.Config(count=2000, buffer=1, seed=3))
        self.assertTrue(any(p in G.BUFFERS for w in on for p in w.parts))

    def test_length_stays_in_range(self):
        for lo, hi in ((2, 2), (3, 3), (2, 4)):
            words = G.generate(G.Config(count=200, length=(lo, hi), seed=1))
            self.assertTrue(all(lo <= len(w.reading) <= hi for w in words),
                            f"диапазон {lo}..{hi}")

    def test_units_come_from_the_model(self):
        allowed = {u for t in G.readings() for u in t.units}
        words = G.generate(G.Config(count=300))
        self.assertTrue(all(set(w.reading) <= allowed for w in words))

    def test_vocabulary_model_uses_its_parts(self):
        allowed = {u for t in G.articles() for u in t.units}
        words = G.generate(G.Config(model="vocabulary", count=200))
        self.assertTrue(all(set(w.reading) <= allowed for w in words))

    def test_learned_model_uses_decided_syllables(self):
        allowed = learned_units()
        self.assertIn("qo", allowed)
        self.assertTrue(any(u.endswith("y") for u in allowed))
        words = G.generate(G.Config(model="learned", count=200))
        self.assertTrue(words)
        self.assertTrue(all(set(w.reading) <= allowed for w in words))

    def test_wheel_model_uses_the_wheel(self):
        allowed = set(inventory.PRE_WHEEL) | set(inventory.CORE_WHEEL) | set(inventory.SUF_WHEEL)
        words = G.generate(G.Config(model="wheel", count=200))
        self.assertTrue(all(set(w.reading) <= allowed for w in words))

    def test_uniform_control_has_no_buffer(self):
        units = {u for t in G.readings() for u in t.units}
        words = G.generate(G.Config(control="uniform", count=200))
        self.assertTrue(all(set(w.reading) <= units for w in words))
        self.assertFalse(any(p in G.BUFFERS for w in words for p in w.parts))

    def test_shuffle_control_changes_the_chain(self):
        plain = G.generate(G.Config(count=100, seed=1))
        shuffled = G.generate(G.Config(count=100, control="shuffle", seed=1))
        self.assertNotEqual([w.text for w in plain], [w.text for w in shuffled])

    def test_weights_change_training_weights(self):
        tokens = [t.weight for t in _training(G.Config(weights="tokens"))]
        types = [t.weight for t in _training(G.Config(weights="types"))]
        self.assertNotEqual(tokens, types)
        self.assertTrue(all(w == 1 for w in types))


class TestConfig(unittest.TestCase):
    def test_bad_values_are_rejected(self):
        bad: list[dict[str, Any]] = [
            {"model": "nope"}, {"order": 2}, {"length": (3, 2)},
            {"length": (0, 2)}, {"buffer": 1.5}, {"kt": -0.1},
            {"control": "x"}, {"weights": "x"}, {"count": 0}]
        for kwargs in bad:
            with self.assertRaises(ValueError, msg=str(kwargs)):
                G.Config(**kwargs)


class TestJunction(unittest.TestCase):
    def test_rule_is_o_then_vowel_or_h(self):
        self.assertTrue(_junction("qo", "a"))
        self.assertTrue(_junction("o", "ch"))
        self.assertFalse(_junction("qo", "k"))
        self.assertFalse(_junction("dy", "a"))


class TestPassport(unittest.TestCase):
    def test_stats_and_sample(self):
        words = G.generate(G.Config(count=100, seed=1))
        s = G.stats(words)
        self.assertEqual(s["words"], 100)
        self.assertEqual(len(s["top"]), 10)
        self.assertGreater(s["length"], 0)
        text = G.sample_text(words, lines=2, per_line=5)
        self.assertEqual(len(text.splitlines()), 2)
        self.assertEqual(len(text.split()), 10)

    def test_profile_has_the_eight_measures(self):
        m = G.profile(G.generate(G.Config(count=200, seed=1)))
        self.assertEqual(set(m), {"types", "hapax", "length", "h2", "succ",
                                  "top10", "within", "boundary"})

    def test_glyph_profile_is_the_acceptance_ruler(self):
        # CORE_BAND задан на глифах: отчёт для приёмки считает по ним же.
        words = G.generate(G.Config(count=200, seed=1))
        eva = G.profile(words)
        glyph = G.glyph_profile(words)
        self.assertEqual(set(glyph), set(eva))
        self.assertLessEqual(glyph["length"], eva["length"])


if __name__ == "__main__":
    unittest.main()
