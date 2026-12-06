"""Лигатурный шифр: слог → пара по слову; ядро пропускается в 15% слов.

Слог кодируется парой из набора лигатур; вариант пары зависит от слова
(счётчик-семя слова), поэтому одинаковые слоги в разных словах пишутся
по-разному. Сверху — нулевые ядра (маркер 3%) и цепочка 10%.

Запуск: ./run -m scripts.mechanisms.nullable_cypher.ligature
"""
from scripts.experiments.cribs.codes.schemes.word_cipher import latin_words
from scripts.lib.core import canon as C
from scripts.lib.core import metrics as M
from scripts.lib.out import results as R
from scripts.lib.text import syllables as SY
from scripts.mechanisms.nullable_cypher.null_core import NullCore

PAIRS = ["ch", "sh", "qo", "da", "ai", "in", "ol", "or", "al", "ar",
         "ed", "ee", "eo", "ok", "ot", "dy", "cth", "ly"]
N = 30000
DROP = 0.12


def encode(words, seed=3):
    import random
    rng = random.Random(seed)
    out = []
    for w in words:
        wh = sum(map(ord, w))
        syl = SY.syllabify(w)
        if len(syl) > 1 and rng.random() < DROP:
            syl = syl[:1] + syl[2:]
        parts, prev = [], 0
        for s in syl:
            code = PAIRS[(sum(map(ord, s)) + wh + 13 * prev) % len(PAIRS)]
            parts.append(code)
            prev = ord(code[0])
        out.append("".join(parts))
    return out


def main():
    enc = NullCore(p_null=0.03, p_e=0.0).apply(encode(latin_words(N)))
    m = M.metrics(enc)
    md = ["# Лигатурный шифр + нулевые ядра", "",
          "| мера | шифр | канон |", "|---|---|---|"]
    for k in ("types", "hapax", "length", "h2", "succ", "top10", "within", "boundary"):
        md.append(f"| {k} | {m[k]:.3f} | {C.EVA[k]:.3f} |")
    R.write(R.MECHANISMS, "generators/nullable_cypher/ligature_tuned.md", "\n".join(md))
    print("\n".join(md))


if __name__ == "__main__":
    main()
