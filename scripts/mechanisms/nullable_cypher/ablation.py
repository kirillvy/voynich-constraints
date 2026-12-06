"""Абляция: что двигает шифратор, что — слой нулевых ядер.

Четыре клетки: тождественный/слоговой шифратор × слой выкл/вкл.
Дельта показывает направление и величину эффекта каждой ручки.

Запуск: ./run -m scripts.mechanisms.nullable_cypher.ablation
"""
from scripts.experiments.cribs.codes.schemes.word_cipher import latin_words
from scripts.lib.core import canon as C
from scripts.lib.core import metrics as M
from scripts.lib.out import results as R
from scripts.mechanisms.nullable_cypher.cipher_base import Identity, SyllablePairs
from scripts.mechanisms.nullable_cypher.null_core import NullCore

N = 30000
KEYS = ("types", "hapax", "length", "h2", "succ", "top10", "within", "boundary")


def m_of(cipher, layer):
    words = cipher.encode(latin_words(N))
    return M.metrics(layer.apply(words) if layer else words)


def main():
    off = None
    on = NullCore()
    cells = {
        "тождественный, слой выкл": m_of(Identity(), off),
        "тождественный, слой вкл": m_of(Identity(), on),
        "слоговой, слой выкл": m_of(SyllablePairs(), off),
        "слоговой, слой вкл": m_of(SyllablePairs(), on),
    }
    a, b = cells["тождественный, слой выкл"], cells["тождественный, слой вкл"]
    c, d = cells["слоговой, слой выкл"], cells["слоговой, слой вкл"]

    def dh(x, y):
        return {k: y[k] - x[k] for k in KEYS}

    rows = []
    for k in KEYS:
        rows.append((k, a[k], b[k], c[k], d[k],
                     dh(a, b)[k], dh(c, d)[k], dh(a, c)[k]))
    md = ["# Абляция: шифратор против нулевых ядер", "",
          "| мера | тожд.выкл | тожд.вкл | слог.выкл | слог.вкл | Δ слоя | Δ слоя(слог) | Δ шифратора |",
          "|---|---|---|---|---|---|---|---|"]
    for k, v1, v2, v3, v4, dl, dl2, dc in rows:
        md.append(f"| {k} | {v1:.3f} | {v2:.3f} | {v3:.3f} | {v4:.3f} | "
                  f"{dl:+.3f} | {dl2:+.3f} | {dc:+.3f} |")
    md += ["", "канон: " + " ".join(f"{k}={C.EVA[k]:.3f}" for k in KEYS)]
    R.write(R.MECHANISMS, "generators/nullable_cypher/ablation.md", "\n".join(md))
    print("\n".join(md))


if __name__ == "__main__":
    main()
