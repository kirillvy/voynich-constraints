"""Нулевые ядра: маркер, пропуск, фонетическая e."""
import random


class NullMarker:
    name = "marker"

    def __init__(self, p=0.03, mid="ke", edge="ky", seed=7):
        self.p, self.mid, self.edge, self.rng = p, mid, edge, random.Random(seed)

    def apply(self, words):
        out = []
        for w in words:
            parts = []
            for i, ch in enumerate(w):
                parts.append(ch)
                if self.rng.random() < self.p:
                    parts.append(self.edge if i in (0, len(w) - 1) else self.mid)
            out.append("".join(parts))
        return out


class Drop:
    name = "drop"

    def __init__(self, p=0.12, seed=7):
        self.p, self.rng = p, random.Random(seed)

    def apply(self, words):
        return [w[0] + w[2:] if len(w) > 2 and self.rng.random() < self.p else w
                for w in words]


class None_:
    name = "none"

    def apply(self, words):
        return list(words)


NULLS = {"none": None_, "marker": NullMarker, "drop": Drop}
