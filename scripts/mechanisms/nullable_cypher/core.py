"""Ядро шифра (core): как именно слог превращается в пару знаков.

Слой нулевых ядер — отдельно (null_core.py). Здесь только ядро:
- table    — прямая таблица слог → пара;
- word     — вариант пары зависит от слова;
- markov   — пара зависит от предыдущей пары (слабая память);
- rotate   — сдвиг по счётчику слова.

Запуск: ./run -m scripts.mechanisms.nullable_cypher.core
"""
from scripts.experiments.cribs.codes.schemes.word_cipher import latin_words
from scripts.lib.core import metrics as M
from scripts.lib.out import results as R
from scripts.lib.text import syllables as SY

PAIRS = ["ch", "sh", "qo", "da", "ai", "in", "ol", "or", "al", "ar",
         "ed", "ee", "eo", "ok", "ot", "dy", "cth", "ly"]
N = 30000


class Core:
    name = "base"
    def encode(self, words): raise NotImplementedError


class Table(Core):
    name = "table"
    def encode(self, words):
        return ["".join(PAIRS[sum(map(ord, s)) % len(PAIRS)] for s in SY.syllabify(w))
                for w in words]


class Word(Core):
    name = "word"
    def encode(self, words):
        return ["".join(PAIRS[(sum(map(ord, s)) + sum(map(ord, w))) % len(PAIRS)]
                        for s in SY.syllabify(w)) for w in words]


class Markov(Core):
    name = "markov"
    def encode(self, words):
        out = []
        for w in words:
            parts, prev = [], 0
            for s in SY.syllabify(w):
                code = PAIRS[(sum(map(ord, s)) + 13 * prev) % len(PAIRS)]
                parts.append(code)
                prev = ord(code[0])
            out.append("".join(parts))
        return out


class Rotate(Core):
    name = "rotate"
    def encode(self, words):
        out = []
        for i, w in enumerate(words):
            out.append("".join(PAIRS[(sum(map(ord, s)) + i) % len(PAIRS)]
                            for s in SY.syllabify(w)))
        return out


CORES = {c.name: c for c in (Table, Word, Markov, Rotate)}
KEYS = ("types", "hapax", "length", "h2", "succ", "top10", "within", "boundary")


def main():
    words = latin_words(N)
    md = ["# Ядро шифра: четыре варианта слогового отображения", "",
          "| ядро | " + " | ".join(KEYS) + " |", "|---|" + "---|" * len(KEYS)]
    for name, cls in CORES.items():
        m = M.metrics(cls().encode(words))
        md.append(f"| {name} | " + " | ".join(
            f"{m[k]:.3f}" if k != "types" else f"{m[k]}" for k in KEYS) + " |")
    R.write(R.MECHANISMS, "generators/nullable_cypher/core.md", "\n".join(md))
    print("\n".join(md))


if __name__ == "__main__":
    main()
