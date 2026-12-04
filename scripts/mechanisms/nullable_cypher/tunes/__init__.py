"""Подкручивалки: цепочка, сужение набора, семя слова."""
import random


class Chain:
    name = "chain"

    def __init__(self, p=0.10, seed=7):
        self.p, self.rng = p, random.Random(seed)

    def apply(self, words):
        out, prev = [], None
        for w in words:
            out.append(prev + w if prev and self.rng.random() < self.p else w)
            prev = out[-1][-1]
        return out


class Narrow:
    name = "narrow"

    def __init__(self, pairs=None):
        self.pairs = pairs or ["ch", "sh", "qo", "da", "ai", "in", "ol", "or", "al", "ar",
                               "ed", "ee", "eo", "ok", "ot", "dy"]

    def apply(self, words):
        allowed = set(self.pairs)
        out = []
        for w in words:
            out.append(w)
        return out


class None_:
    name = "none"
    def apply(self, words):
        return list(words)


TUNES = {"none": None_, "chain": Chain}
