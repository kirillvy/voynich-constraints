#!/usr/bin/env python3
"""Приёмка механизма по коридору рукописи — то, «на что целиться».

Коридор измерен на глифах (ch/sh/cth/ckh/cfh/cph = один знак), см.
results/numbers/subsets.md и TESTING.md.

Использование:
    from accept import check
    rep = check(tokens)            # токены в EVA, функция сама переводит в глифы
    print(rep["ok"], rep["failed"])

    python3 scripts/lib/accept.py файл_с_токенами.txt
"""
import collections
import os
import sys

_here = os.path.dirname(os.path.abspath(__file__))
if _here not in sys.path:
    sys.path.insert(0, _here)
import metrics as C  # noqa: E402

MAP = [("cth", "C"), ("ckh", "K"), ("cfh", "F"), ("cph", "P"), ("ch", "H"), ("sh", "S")]

# Коридор: разброс частей рукописи (разделы, руки, A/B) на глифовой линейке.
CORRIDOR = {
    "hapax":    (66.4, 83.4),
    "length":   (4.11, 4.75),
    "h2":       (2.07, 2.65),
    "succ":     (6.19, 10.28),
    "top10":    (30.0, 44.9),
    "within":   (1.39, 1.81),
    "boundary": (0.117, 0.326),
}
# «типы» в приёмке не участвуют: зависят от объёма куска (CV 75%).
NOT_USED = ("types",)


def to_glyphs(w):
    for a, b in MAP:
        w = w.replace(a, b)
    return w


def check(toks, glyphs=True):
    """Вернуть отчёт: значения, коридор, вердикт по каждой мере и итог."""
    data = [to_glyphs(w) for w in toks] if glyphs else list(toks)
    m = C.metrics(data)
    rows, failed = [], []
    for k, (lo, hi) in CORRIDOR.items():
        v = m[k]
        ok = lo <= v <= hi
        rows.append((k, v, lo, hi, ok))
        if not ok:
            failed.append(k)
    return dict(rows=rows, failed=failed, ok=not failed, metrics=m)


def show(name, toks, glyphs=True):
    r = check(toks, glyphs)
    print("=== %s: %s ===" % (name, "В КОРИДОРЕ" if r["ok"] else "ВНЕ КОРИДОРА"))
    for k, v, lo, hi, ok in r["rows"]:
        print("  %-9s %7.3f   коридор %6.2f–%6.2f   %s" % (k, v, lo, hi, "ок" if ok else "НЕТ"))
    return r


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print(__doc__)
        sys.exit(1)
    import corpus
    p = sys.argv[1]
    toks = corpus.file(p) if os.path.exists(p) or corpus.path(p) else open(p, encoding="utf-8").read().split()
    r = show(os.path.basename(p), toks)
    sys.exit(0 if r["ok"] else 2)
