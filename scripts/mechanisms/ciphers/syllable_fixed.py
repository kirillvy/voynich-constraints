"""Слоговой шифр «фиксированный набор + нулевое ядро + фонетическая e».

Модель: слово = префикс + [ядро] + окончание. Ядро может отсутствовать —
это кодируется маркером `ky` (реестр нулевых ядер). Редко перед окончанием
ставится фонетическая `e` (как в chkedy/chkeedy). На стыке слов — цепочка 10%.

Вход: латинский текст (Tractatus). Выход: EVA-подобные слова.
Запуск: ./run -m scripts.mechanisms.ciphers.syllable_fixed
"""
import random

from scripts.experiments.cribs.codes.schemes.word_cipher import latin_words
from scripts.lib.core import metrics as M
from scripts.lib.out import results as R
from scripts.lib.text import syllables as SY

PAIRS = ["ch", "sh", "qo", "da", "ai", "in", "ol", "or", "al", "ar",
         "ed", "ee", "eo", "ok", "ot", "dy", "cth", "ly", "ehy"]
NULL = "ky"
P_NULL, P_E, P_CHAIN = 0.04, 0.015, 0.10
N = 30000


def code_pair(s):
    return PAIRS[sum(ord(c) * (i + 1) for i, c in enumerate(s)) % len(PAIRS)]


def encode(words, seed=3):
    rng, out, prev = random.Random(seed), [], None
    for w in words:
        parts, syl = [], SY.syllabify(w)
        for i, s in enumerate(syl):
            parts.append(code_pair(s))
            if rng.random() < P_NULL:
                parts.append(NULL)
            if rng.random() < P_E and i < len(syl) - 1:
                parts.append("e")
        b = "".join(parts)
        out.append(prev + b if prev and rng.random() < P_CHAIN else b)
        prev = out[-1][-1]
    return out


def main():
    enc = encode(latin_words(N))
    m = M.metrics(enc)
    rows = [("типы", f"{m['types']}"), ("гапакс", f"{m['hapax']:.1f}"),
            ("длина", f"{m['length']:.2f}"), ("h2", f"{m['h2']:.2f}"),
            ("продолжения", f"{m['succ']:.2f}"), ("топ-10 пар", f"{m['top10']:.1f}"),
            ("внутри", f"{m['within']:.2f}"), ("стык", f"{m['boundary']:.3f}")]
    md = ["# Слоговой шифр: фиксированный набор + нулевое ядро", "",
          "Канон: 7 045 / 68,0 / 4,98 / 2,32 / 8,23 / 35,6 / 1,67 / 0,164.", "",
          "| мера | шифр |", "|---|---|"]
    md += [f"| {k} | {v} |" for k, v in rows]
    md += ["", "Обратимость: **нет**. Пар 19+маркер < 2 500 слогов;",
           "однозначное кодирование слога требует ≥3 знаков (25³ = 15 625).",
           "Это описание статистики, не шифр."]
    R.write(R.MECHANISMS, "generators/nullable_cypher/syllable_fixed.md", "\n".join(md))
    print("\n".join(md))


if __name__ == "__main__":
    main()
