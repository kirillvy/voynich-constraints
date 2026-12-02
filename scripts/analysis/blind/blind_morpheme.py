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
# --- path bootstrap: скрипты переехали в scripts/, общие модули в scripts/lib ---
import os as _os, sys as _sys

def _scripts_root():
    _d = _os.path.dirname(_os.path.abspath(__file__))
    while _d != _os.path.dirname(_d) and not _os.path.isdir(_os.path.join(_d, "lib")):
        _d = _os.path.dirname(_d)
    return _d
_SCRIPTS = _scripts_root()
for _sub in ("lib", "mechanisms", "experiments", "corpora"):
    _sys.path.insert(0, _os.path.join(_SCRIPTS, _sub))
    for _d in ("wheels", "paths", "disks", "ciphers", "generators"):
        _p = _os.path.join(_SCRIPTS, _sub, _d)
        if _os.path.isdir(_p):
            _sys.path.insert(0, _p)
_sys.path.insert(0, _os.path.join(_SCRIPTS, "lib"))
_sys.path.insert(0, _os.path.join(_SCRIPTS, "mechanisms"))

import itertools
import metrics as C
import syllables as S
import morpheme as M

MAP = [("cth", "C"), ("ckh", "K"), ("cfh", "F"), ("cph", "P"), ("ch", "H"), ("sh", "S")]
TRAIN = ("types", "length", "within", "top10")
TEST = ("h2", "succ", "hapax", "boundary")
NAMES = {"types": "типы", "length": "длина", "within": "внутри", "top10": "топ-10",
         "h2": "h2", "succ": "продолж", "hapax": "гапакс", "boundary": "стык"}


def to_glyphs(w):
    for a, b in MAP:
        w = w.replace(a, b)
    return w


def load(path, limit=None):
    t = open(path, encoding="utf-8", errors="ignore").read()
    toks = [C.norm(w) for w in t.split() if C.norm(w)]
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
    src = load("data/cucina.txt") + load("data/martino_clean.txt")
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
    print("\n=== СВЯЗЬ ОБУЧАЮЩЕЙ И ТЕСТОВОЙ ===")
    for lo, hi in ((0, 0.05), (0.05, 0.10), (0.10, 0.20), (0.20, 9)):
        grp = [r for r in res if lo <= r[0] < hi]
        if grp:
            print("  обуч. ошибка %4.0f–%3.0f%%: конфигураций %3d, тестовая %.1f%% (лучшая %.1f%%)" % (
                100 * lo, 100 * hi, len(grp),
                100 * sum(r[1] for r in grp) / len(grp), 100 * min(r[1] for r in grp)))

    # перенос на чужие корпуса
    P, Sz, Mz, onset = best[2]
    print("\n=== ПЕРЕНОС ЛУЧШЕЙ КОНФИГУРАЦИИ ===")
    for name, path in (("Cucina", "data/cucina.txt"), ("Martino", "data/martino_clean.txt"),
                       ("Сумма", "data/summa_perfectionis.txt"), ("Плиний", "data/pliny.txt")):
        m, n = run(load(path), P, Sz, Mz, onset)
        tr = sum(rel(m[k], tgt[k]) for k in TRAIN) / len(TRAIN)
        te = sum(rel(m[k], tgt[k]) for k in TEST) / len(TEST)
        print("  %-8s токенов %5d  обуч %.1f%%  тест %.1f%%  | длина %.2f h2 %.2f продолж %.1f внутри %.2f стык %.3f" % (
            name, n, 100 * tr, 100 * te, m["length"], m["h2"], m["succ"], m["within"], m["boundary"]))
