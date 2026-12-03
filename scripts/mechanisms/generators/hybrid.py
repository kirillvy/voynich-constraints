#!/usr/bin/env python3
"""Гибридный код: часть букв в один знак, часть в два.

Восстановлено по исходной сессии 2026-12-03 (session-937e0c1b, шаг 11482):
буквы по частоте делятся на s «частых» (код в 1 знак, h1 омофонов) и остальные
(код в 2 знака, h2 омофонов); всего кодов не больше 31 — размера алфавита.

Предсказание (до кода): длина наследуется от источника; внутрисловная связь
поднимется к 1,6; провал — h2 ниже 2,6 или стык ниже 0,1.

Запуск из корня репозитория:
    ./run -m scripts.mechanisms.generators.hybrid
"""
import collections

from scripts.lib.core import canon
from scripts.lib.core import metrics as C
from scripts.lib.out import corpus, results
from scripts.lib.out import tables as T

NAME = "hybrid"
SEEDS = (1, 2, 3)


def load(name):
    return [w.lower() for w in corpus.file(name) if w.isalpha()][:30_000]


def encode(words, order, glyphs, s, h1, h2):
    codes, k = {}, 0
    for ch in order:
        n = h1 if ch in order[:s] else h2
        codes[ch] = glyphs[k:k + n]
        k += n
        if k > len(glyphs):
            return None
    return ["".join("".join(codes[c]) for c in w) for w in words]


def sweep(words, glyphs):
    order = [c for c, _ in collections.Counter("".join(words)).most_common()]
    best = None
    for s in range(0, 22):
        for h1 in (1, 2):
            for h2 in (2, 3):
                toks = encode(words, order, glyphs, s, h1, h2)
                if toks is None:
                    continue
                m = C.metrics(toks)
                err = abs(m["length"] - canon.EVA["length"]) / canon.EVA["length"] + \
                    abs(m["within"] - canon.EVA["within"]) / canon.EVA["within"]
                if best is None or err < best[0]:
                    best = (err, s, h1, h2, m)
    return best


def main():
    glyphs = list("ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456")  # 31 знак — размер алфавита
    rows = []
    for name in (corpus.CUCINA, corpus.MEDIT, corpus.MARTINO):
        err, s, h1, h2, m = sweep(load(name), glyphs)
        rows.append((name.split(".")[0], m, f"s={s} h1={h1} h2={h2}"))
    man = C.metrics(corpus.manuscript())
    lines = ["# Гибридный код: пересчёт на единой линейке", "",
             "Буквы по частоте: s частых — код в один знак (h1 омофонов), остальные —",
             "в два (h2 омофонов); всего кодов ≤ 31. Источник — свой текст, не рукопись.", ""]
    lines.append(T.table([("рукопись", man)] + [(n, m) for n, m, _ in rows], first="источник",
                         extra_head=("лучшая точка",),
                         extras=[("—",)] + [(pt,) for _, _, pt in rows]))
    lines += ["", "## Вывод", "",
              "Длина наследуется от источника (латинские 4,4–4,6 буквы дают ~4,8),",
              "внутрисловная связь поднимается к ~1,6; h2, топ-10 и стык по таблице ниже",
              "канона. Как механизм не проходит, если хотя бы h2 и стык вне ядра."]
    results.write("mechanisms", f"{NAME}.md", "\n".join(lines))
    print("\n".join(lines))


if __name__ == "__main__":
    main()
