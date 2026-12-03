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

import sys
import corpus
from repo import find_file as _repo  # пути к файлам scripts/
import collections
import itertools
import metrics as C
import syllables as S
import device as D
from target import to_glyphs  # EVA -> глифы

TRAIN = ("types", "length", "within", "top10")
TEST = ("h2", "succ", "hapax", "boundary")
from tables import HEAD as NAMES  # единые подписи
import report as rep  # вывод
import record as rec  # типизированная запись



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
        src_toks = load(corpus.path(corpus.CUCINA)) + load(corpus.path(corpus.MARTINO))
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
    rows = []
    for k in TRAIN + TEST:
        rows.append({"метрика": NAMES[k], "рукопись": round(tgt[k], 3),
                     "устройство": round(best[3][k], 3),
                     "ошибка": round(100 * rel(best[3][k], tgt[k]), 1),
                     "режим": "обучение" if k in TRAIN else "ТЕСТ"})
    med = sorted(x[1] for x in res)[len(res) // 2]
    r = rec.make(
        "blind_device",
        columns=[("метрика", "метрика", "%s"), ("рукопись", "рукопись", "%.3f"),
                 ("устройство", "устройство", "%.3f"), ("ошибка", "ошибка %", "%.1f"),
                 ("режим", "режим", "%s")],
        rows=rows,
        params={"режим": label, "конфигураций": len(res),
                "лучшая": "C=%d r=%.2f eps=%.2f share=%.2f reset=%s" % best[2],
                "порог коридора": "PASS_MAX"},
        notes=["обучающая ошибка %.1f%%, тестовая %.1f%%" % (100 * best[0], 100 * best[1]),
               "медиана тестовой по всем конфигурациям %.1f%%" % (100 * med),
               "лучшая тестовая %.1f%%" % (100 * min(x[1] for x in res))],
        source="scripts/analysis/blind/blind_device.py")
    rec.save(r, section=None)
    rec.write_md(r, section=None)
    print(rec.render(r, md=False))
    for lo, hi in ((0, 0.05), (0.05, 0.10), (0.10, 0.20), (0.20, 9)):
        grp = [x for x in res if lo <= x[0] < hi]
        if grp:
            rep.note("обуч. %3.0f–%3.0f%%: конфигураций %2d, тестовая %.1f%% (лучшая %.1f%%)" % (
                100 * lo, 100 * hi, len(grp), 100 * sum(x[1] for x in grp) / len(grp),
                100 * min(x[1] for x in grp)))
