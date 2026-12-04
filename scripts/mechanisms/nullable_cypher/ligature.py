"""Лигатурный шифр: слог → пара, выбор по слову; нулевой слой 3%, без e.

Слог кодируется парой из набора лигатур; вариант пары зависит от слова
(счётчик-семя слова), поэтому одинаковые слоги в разных словах пишутся
по-разному. Сверху — нулевые ядра (маркер 3%) и цепочка 10%.

Запуск: ./run -m scripts.mechanisms.nullable_cypher.ligature
"""
from scripts.lib.core import canon as C, metrics as M
from scripts.lib.out import results as R
from scripts.lib.text import syllables as SY
from scripts.experiments.cribs.word_cipher import latin_words
from scripts.mechanisms.nullable_cypher.null_core import NullCore

PAIRS = ["ch", "sh", "qo", "da", "ai", "in", "ol", "or", "al", "ar",
         "ed", "ee", "eo", "ok", "ot", "dy", "cth", "ly"]
N = 30000


def encode(words):
    out = []
    for w in words:
        wh = sum(map(ord, w))
        out.append("".join(PAIRS[(sum(map(ord, s)) + wh) % len(PAIRS)]
                           for s in SY.syllabify(w)))
    return out


def main():
    enc = NullCore(p_null=0.03, p_e=0.0).apply(encode(latin_words(N)))
    m = M.metrics(enc)
    md = ["# Лигатурный шифр + нулевые ядра", "",
          "| мера | шифр | канон |", "|---|---|---|"]
    for k in ("types", "hapax", "length", "h2", "succ", "top10", "within", "boundary"):
        md.append(f"| {k} | {m[k]:.3f} | {C.EVA[k]:.3f} |")
    R.write(R.MECHANISMS, "nullable_cypher/ligature_tuned.md", "\n".join(md))
    print("\n".join(md))


if __name__ == "__main__":
    main()
