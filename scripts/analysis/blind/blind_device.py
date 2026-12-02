#!/usr/bin/env python3
"""Слепой тест устройства «список + таблица» по протоколу docs/PROTOCOL.md.

Используется настоящее устройство (scripts/lib/device.py): словарь,
таблица переходов, закрытый класс, очередь. Параметры: C_CLOSED, RETURN, eps,
share, reset. Настройка только на четырёх числах (типы, длина, внутри, топ-10);
тестовые четыре (h2, продолжений, гапакс, стык) держатся закрытыми.

Режимы:
  self  — устройство собрано из рукописи (описание);
  blind — устройство собрано из Cucina+Martino (порождение).

Запуск из корня: python3 scripts/analysis/blind_device.py [self|blind]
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

import sys
import collections
import itertools
import metrics as C
import corpus
import syllables as S
import device as D

MAP = [("cth", "C"), ("ckh", "K"), ("cfh", "F"), ("cph", "P"), ("ch", "H"), ("sh", "S")]
TRAIN = ("types", "length", "within", "top10")
TEST = ("h2", "succ", "hapax", "boundary")
NAMES = {"types": "типы", "length": "длина", "within": "внутри", "top10": "топ-10",
         "h2": "h2", "succ": "продолж", "hapax": "гапакс", "boundary": "стык"}


def to_glyphs(w):
    for a, b in MAP:
        w = w.replace(a, b)
    return w


def load(path):
    return corpus.file(path)


def set_source(lines):
    lex = collections.Counter(w for ln in lines for w in ln)
    tr = collections.defaultdict(collections.Counter)
    last = collections.Counter()
    for ln in lines:
        for a, b in zip(ln, ln[1:]):
            tr[a[-1]][b[0]] += 1
            last[a[-1]] += 1
    D.LEX = [(w, c) for w, c in lex.items()]
    D.TR = {x: {y: c / last[x] for y, c in d.items()} for x, d in tr.items()}
    D.LEN = [len(ln) for ln in lines]


def rel(a, b):
    return abs(a - b) / max(1e-9, abs(b))


if __name__ == "__main__":
    mode = (sys.argv[1] if len(sys.argv) > 1 else "blind").lower()
    man_pages = S.load_manuscript()
    man_lines = list(man_pages.values())
    man_toks = [w for p in man_pages.values() for w in p]
    tgt = C.metrics([to_glyphs(w) for w in man_toks])
    if mode == "self":
        src_lines = man_lines
        label = "устройство из рукописи"
    else:
        src_toks = load("data/cucina.txt") + load("data/martino_clean.txt")
        src_lines, cur = [], []
        for w in src_toks:
            cur.append(w)
            if len(cur) >= 8:
                src_lines.append(cur); cur = []
        if cur: src_lines.append(cur)
        label = "устройство из Cucina+Martino"
    print("%s: словарь %d слов, строк %d" % (label, len(set(w for ln in src_lines for w in ln)), len(src_lines)))
    print("цель (рукопись, глифы): " + " ".join("%s=%.3f" % (k, tgt[k]) for k in TRAIN + TEST))
    set_source(src_lines)

    res = []
    grid = list(itertools.product((60, 100, 200), (0.15, 0.30, 0.45), (0.0, 0.10), (0.35, 0.55), (False, True)))
    for i, (c, r, e, sh, rs) in enumerate(grid, 1):
        print("  [%d/%d] C=%d r=%.2f eps=%.2f share=%.2f reset=%s" % (
            i, len(grid), c, r, e, sh, rs), flush=True)
        D.C_CLOSED, D.RETURN = c, r
        out = D.gen(seed=3, nlines=4100, eps=e, mix=0.0, share=sh, reset=rs)
        toks = [w for ln in out for w in ln]
        m = C.metrics([to_glyphs(w) for w in toks])
        tr = sum(rel(m[k], tgt[k]) for k in TRAIN) / len(TRAIN)
        te = sum(rel(m[k], tgt[k]) for k in TEST) / len(TEST)
        res.append((tr, te, (c, r, e, sh, rs), m))
    res.sort(key=lambda x: x[0])
    best = res[0]
    print("\nконфигураций: %d" % len(res))
    print("=== ЛУЧШАЯ ПО ОБУЧАЮЩИМ: C=%d r=%.2f eps=%.2f share=%.2f reset=%s ===" % best[2])
    print("обучающая ошибка %.1f%%, тестовая %.1f%%" % (100 * best[0], 100 * best[1]))
    for k in TRAIN + TEST:
        print("  %-10s %8.3f   рукопись %8.3f   ошибка %5.1f%%  [%s]" % (
            NAMES[k], best[3][k], tgt[k], 100 * rel(best[3][k], tgt[k]),
            "обуч" if k in TRAIN else "ТЕСТ"))
    print("\n=== СВЯЗЬ ОБУЧАЮЩЕЙ И ТЕСТОВОЙ ===")
    for lo, hi in ((0, 0.05), (0.05, 0.10), (0.10, 0.20), (0.20, 9)):
        grp = [x for x in res if lo <= x[0] < hi]
        if grp:
            print("  обуч. %3.0f–%3.0f%%: конфигураций %2d, тестовая %.1f%% (лучшая %.1f%%)" % (
                100 * lo, 100 * hi, len(grp), 100 * sum(x[1] for x in grp) / len(grp),
                100 * min(x[1] for x in grp)))
