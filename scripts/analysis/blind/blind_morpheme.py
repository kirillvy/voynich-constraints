#!/usr/bin/env python3
"""Слепой тест механизма по протоколу docs/PROTOCOL.md.

Идея: настраивать механизм разрешено только на четырёх числах
(типы, длина, внутри, топ-10). Четыре других (h2, продолжений, гапакс, стык)
считаются тестовыми: их нельзя смотреть при выборе параметров.

Цель — рукопись, пересчитанная на глифах (31-знаковый алфавит).
Механизм морфемного кода строится из чужого текста (Cucina + Martino),
затем применяется к другим корпусам.

Запуск из корня: python3 scripts/analysis/blind_morpheme.py
"""

import itertools

from scripts.lib.core import metrics as C
from scripts.lib.core.target import to_glyphs  # глифовая линейка
from scripts.lib.out import corpus
from scripts.lib.text import syllables as S
from scripts.mechanisms.ciphers import morpheme as M

TRAIN = ("types", "length", "within", "top10")
TEST = ("h2", "succ", "hapax", "boundary")
from scripts.lib.out import report as rep  # вывод
from scripts.lib.out.tables import HEAD as NAMES  # единые подписи


def load(path, limit=None):
    toks = corpus.file(path)
    return toks[:limit] if limit else toks

def rel(a, b):
    return abs(a - b) / max(1e-9, abs(b))

def target():
    toks = [w for p in S.load_manuscript().values() for w in p]
    return C.metrics([to_glyphs(w) for w in toks])

def run(toks, P, Sz, Mz, onset):
    enc = M.encode_corpus(toks, P, Sz, Mz, onset)
    return C.metrics(enc), len(enc)


if __name__ == "__main__":
    tgt = target()
    src = load(corpus.path(corpus.CUCINA)) + load(corpus.path(corpus.MARTINO))
    print("источник настройки: Cucina+Martino, %d токенов" % len(src))
    print("цель (рукопись, глифы): " + " ".join("%s=%.3f" % (k, tgt[k]) for k in TRAIN + TEST))

    grid = list(itertools.product([0, 3, 5], [0, 3, 5], [8, 11, 14, 21], [False, True]))
    res = []
    for P, Sz, Mz, onset in grid:
        m, n = run(src, P, Sz, Mz, onset)
        if n < 15000:
            continue
        tr = sum(rel(m[k], tgt[k]) for k in TRAIN) / len(TRAIN)
        te = sum(rel(m[k], tgt[k]) for k in TEST) / len(TEST)
        res.append((tr, te, (P, Sz, Mz, onset), m, n))
    res.sort(key=lambda x: x[0])
    print("\nвсего конфигураций: %d" % len(res))
    best = res[0]
    print("\n=== ЛУЧШАЯ ПО ОБУЧАЮЩИМ (%s) ===" % (best[2],))
    print("обучающая ошибка %.1f%%, тестовая %.1f%%" % (100 * best[0], 100 * best[1]))
    for k in TRAIN + TEST:
        mark = "обуч" if k in TRAIN else "ТЕСТ"
        print("  %-10s %8.3f   рукопись %8.3f   ошибка %5.1f%%  [%s]" % (
            NAMES[k], best[3][k], tgt[k], 100 * rel(best[3][k], tgt[k]), mark))

    # связь обучающей и тестовой ошибки
    rep.note("\n=== СВЯЗЬ ОБУЧАЮЩЕЙ И ТЕСТОВОЙ ===")
    for lo, hi in ((0, 0.05), (0.05, 0.10), (0.10, 0.20), (0.20, 9)):
        grp = [r for r in res if lo <= r[0] < hi]
        if grp:
            print("  обуч. ошибка %4.0f–%3.0f%%: конфигураций %3d, тестовая %.1f%% (лучшая %.1f%%)" % (
                100 * lo, 100 * hi, len(grp),
                100 * sum(r[1] for r in grp) / len(grp), 100 * min(r[1] for r in grp)))

    # перенос на чужие корпуса
    P, Sz, Mz, onset = best[2]
    rep.note("\n=== ПЕРЕНОС ЛУЧШЕЙ КОНФИГУРАЦИИ ===")
    for name, path in (("Cucina", corpus.path(corpus.CUCINA)), ("Martino", corpus.path(corpus.MARTINO)),
                       ("Сумма", corpus.path(corpus.SUMMA)), ("Плиний", corpus.path(corpus.PLINY))):
        m, n = run(load(path), P, Sz, Mz, onset)
        tr = sum(rel(m[k], tgt[k]) for k in TRAIN) / len(TRAIN)
        te = sum(rel(m[k], tgt[k]) for k in TEST) / len(TEST)
        print("  %-8s токенов %5d  обуч %.1f%%  тест %.1f%%  | длина %.2f h2 %.2f продолж %.1f внутри %.2f стык %.3f" % (
            name, n, 100 * tr, 100 * te, m["length"], m["h2"], m["succ"], m["within"], m["boundary"]))
