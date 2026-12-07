"""Подпись на 1–2 слова: обратимость и префикс-свободность."""

import unittest

from scripts.mechanisms.generators import syllable_label as SL


class TestLabel(unittest.TestCase):
    def test_syllabary_is_prefix_free(self):
        units = SL.syllabary()
        self.assertEqual(len(units), 51)
        for a in units:
            for b in units:
                if a != b:
                    self.assertFalse(b.startswith(a), f"{a} — начало {b}")

    def test_roundtrip(self):
        for text in ("hello voynich", "good luck", "hi", "this is a test",
                     "we can sign the flower"):
            self.assertEqual(SL.decode(SL.encode(text)), text)

    def test_two_words_for_twelve_letters(self):
        words = SL.encode("hello voynich")
        self.assertEqual(len(words), 2)
        self.assertTrue(all(1 <= len(w) <= 14 for w in words))

    def test_words_are_legal_syllables(self):
        for text in ("hello voynich", "good luck"):
            for word in SL.encode(text):
                digits = SL._parse(word, SL.syllabary())
                self.assertEqual("".join(SL.syllabary()[d] for d in digits), word)

    def test_rejects_foreign_letters(self):
        with self.assertRaises(ValueError):
            SL.encode("привет")


if __name__ == "__main__":
    unittest.main()
