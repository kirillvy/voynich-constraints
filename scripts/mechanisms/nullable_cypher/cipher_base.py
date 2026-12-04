"""Интерфейс шифратора: чёрный ящик «слово → EVA-слово»."""
import random

from scripts.lib.text import syllables as SY

PAIRS = ["ch", "sh", "qo", "da", "ai", "in", "ol", "or", "al", "ar",
         "ed", "ee", "eo", "ok", "ot", "dy", "cth", "ly", "ehy"]


class Cipher:
    """Базовый: закодировать последовательность слов."""
    name = "base"

    def encode(self, words):
        raise NotImplementedError


class Identity(Cipher):
    """Тождественный: слово остаётся как есть (для тестов слоя)."""
    name = "identity"

    def encode(self, words):
        return list(words)


class SyllablePairs(Cipher):
    """Слог → пара из фиксированного набора (как syllable_fixed)."""
    name = "syllable_pairs"

    def __init__(self, pairs=None):
        self.pairs = list(pairs or PAIRS)

    def encode(self, words):
        out = []
        for w in words:
            out.append("".join(
                self.pairs[sum(ord(c) * (i + 1) for i, c in enumerate(s)) % len(self.pairs)]
                for s in SY.syllabify(w)))
        return out


CIPHERS = {c.name: c for c in (Identity, SyllablePairs)}
