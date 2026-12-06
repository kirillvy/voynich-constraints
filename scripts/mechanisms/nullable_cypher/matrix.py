"""Матрица комбинаций: глифы × шифр × нулевые ядра × тюн.

Запуск: ./run -m scripts.mechanisms.nullable_cypher.matrix
"""
from scripts.experiments.cribs.codes.schemes.word_cipher import latin_words
from scripts.lib.core import metrics as M
from scripts.lib.core.canon import CORE_BAND, EVA
from scripts.lib.out import results as R
from scripts.mechanisms.nullable_cypher.combinations import render

N = 12000
KEYS = ("hapax", "length", "h2", "succ", "top10", "within", "boundary")


def distance(m):
    d = 0.0
    for k in KEYS:
        lo, hi = CORE_BAND[k]
        v = m[k]
        if v < lo:
            d += (lo - v) / (hi - lo)
        elif v > hi:
            d += (v - hi) / (hi - lo)
    return d


def main():
    words = latin_words(N)
    rows = []
    for unit in ("letters", "ligatures", "syllables"):
        for cipher in ("table", "rotate", "markov"):
            for null in ("none", "marker", "drop"):
                enc = render(words, unit, cipher, null, "chain")
                m = M.metrics(enc)
                rows.append((distance(m), unit, cipher, null, m))
    rows.sort(key=lambda r: r[0])
    md = ["# Матрица: глифы × шифр × нулевые ядра (тюн: цепочка)", "",
          "канон: " + " ".join(f"{k}={EVA[k]}" for k in KEYS), "",
          "| расстояние | чтение | шифр | ядра | " + " | ".join(KEYS) + " |",
          "|---|---|---|---|" + "---|" * len(KEYS)]
    for d, u, c, n, m in rows[:15]:
        md.append(f"| {d:.2f} | {u} | {c} | {n} | " +
                  " | ".join(f"{m[k]:.2f}" for k in KEYS) + " |")
    R.write(R.MECHANISMS, "generators/nullable_cypher/matrix.md", "\n".join(md))
    print("\n".join(md))


if __name__ == "__main__":
    main()
