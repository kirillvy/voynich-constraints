"""Слой нулевых ядер: маркер пустого ядра, фонетическая e, цепочка на стыке."""
import random


class NullCore:
    """Добавляет к словам маркеры «ядра нет» и связывает слова цепочкой.

    Параметры:
        p_null  — доля маркеров NULL (ядро отсутствует);
        null    — маркер внутри слова (ke);
        null_edge — маркер в начале/конце (ky);
        p_e     — доля фонетических `e` перед окончанием;
        p_chain — доля слов, начинающихся с последнего знака предыдущего.
    """

    def __init__(self, p_null=0.04, null="ke", null_edge="ky", p_e=0.015, p_chain=0.10, seed=3):
        self.p_null, self.null, self.null_edge = p_null, null, null_edge
        self.p_e, self.p_chain = p_e, p_chain
        self.rng = random.Random(seed)

    def apply(self, words):
        out, prev = [], None
        for w in words:
            parts, _marks = [], []
            for i, ch in enumerate(w):
                parts.append(ch)
                if self.rng.random() < self.p_null:
                    edge = (i == 0 or i == len(w) - 1)
                    parts.append(self.null_edge if edge else self.null)
                if self.rng.random() < self.p_e and i < len(w) - 1:
                    parts.append("e")
            b = "".join(parts)
            out.append(prev + b if prev and self.rng.random() < self.p_chain else b)
            prev = out[-1][-1]
        return out
