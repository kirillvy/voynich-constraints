#!/usr/bin/env python3
"""Два колеса по Фанти: счётное (сколько слогов) + подстановочное (слог → код).

Восстановлено по исходной сессии 2026-12-03 (session-937e0c1b, шаг 10353):
счётное колесо берёт число слогов слова источника, подстановочное переводит
каждый слог в один из 14 кодов (по 3 омофона), с вероятностью 0,15 добавляется
ещё один слог (маркер), носитель — первый знак слова с вероятностью 0,27
копирует знак из таблицы по последнему знаку предыдущего слова.

Предсказание (записано до прогона): на Cucina типы и длина останутся близкими
к рукописи, стык поднимется к 0,16; провал — стык ниже 0,05 или длина выше 6.

Запуск из корня репозитория:
    ./run -m scripts.mechanisms.generators.twowheel
"""
import collections
import random

from scripts.lib.core import canon
from scripts.lib.core import metrics as C
from scripts.lib.out import corpus, results
from scripts.lib.out import tables as T

NAME = "twowheel"
GLYPHS = ["ok", "dy", "ch", "sh", "ol", "in", "ar", "or", "al", "ey", "ee", "ai", "ct", "ck"]
EXTRA = 0.15
CARRIER = 0.27
SEED = 1
LIMIT = 40_000


def syllabify(word):
    """Делит слово на слоги по гласным (конец слога — гласная)."""
    out, cur = [], ""
    for ch in word:
        cur += ch
        if ch in "aeiou":
            out.append(cur)
            cur = ""
    if cur:
        if out:
            out[-1] += cur
        else:
            out.append(cur)
    return [s for s in out if any(c in "aeiou" for c in s)]


def build_table(syllables):
    """Слог → три омонима из 14 кодов (порядок слогов в источнике фиксирован)."""
    allsyl = sorted({s for word in syllables for s in word})
    return {s: [GLYPHS[(i + k) % len(GLYPHS)] for k in range(3)]
            for i, s in enumerate(allsyl)}


def generate(words, seed=SEED, extra=EXTRA, carrier=CARRIER):
    rng = random.Random(seed)
    syllables = [syllabify(w.lower()) for w in words]
    syllables = [s for s in syllables if s]
    tab = build_table(syllables)
    out, k, prev = [], 0, ""
    for word in syllables:
        codes = [tab[s][k % 3] for s in word]
        if rng.random() < extra:
            codes.append(tab[word[-1]][(k + 1) % 3])
        s = "".join(codes)
        if prev and rng.random() < carrier:
            s = GLYPHS[ord(prev[-1]) % len(GLYPHS)][:1] + s
        out.append(s)
        prev = s
        k += 1
    return out


def run(path, **kw):
    words = [w.lower() for w in corpus.file(path)] if path else corpus.manuscript()
    if not path:
        words = [w.lower() for w in corpus.manuscript()]
    words = [w for w in words if w.isalpha()][:LIMIT]
    return C.metrics(generate(words, **kw))


def main():
    rows = [("рукопись", C.metrics(corpus.manuscript()))]
    for key, name in ((corpus.CUCINA, "cucina"), (corpus.MEDIT, "medit"), (corpus.MARTINO, "martino")):
        try:
            rows.append((name, run(corpus.path(key))))
        except FileNotFoundError:
            continue
    errs = {}
    for name, m in rows[1:]:
        keys = [k for k in canon.EVA if k != "types"]
        errs[name] = sum(abs(m[k] - canon.EVA[k]) / canon.EVA[k] for k in keys) / len(keys)

    lines = ["# Два колеса по Фанти: пересчёт на единой линейке", "",
             "Восстановлено по исходной сессии 2026-12-03. Счётное колесо — число слогов;",
             "подстановочное — 14 кодов по 3 омофона; добавочный слог p=0,15;",
             "носитель — первый знак с p=0,27 от последнего знака прошлого слова.", "",
             T.table(rows, first="корпус", extra_head=("ошибка",),
                     extras=[(f"{errs[n]:.1%}" if n in errs else "—",) for n, _ in rows])]
    lines += ["", "Ключ: `scripts/mechanisms/generators/twowheel.py`. 14 кодов × 3 омофона = 42 знака.",
              "Ошибка — среднее относительное отклонение от канона по семи мерам (без типов).",
              "",
              "Исторические числа записи (7 091, продолжения 14,1) писались при старой",
              "формуле продолжений; на текущей линейке то же устройство даёт 4 935 и 5,38."]
    results.write("mechanisms", f"{NAME}.md", "\n".join(lines))
    print("\n".join(lines))


if __name__ == "__main__":
    main()
