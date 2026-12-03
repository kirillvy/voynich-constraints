#!/usr/bin/env python3
"""Единственный источник целевых чисел рукописи.

Здесь и только здесь живут: среднее, коридор и расчёт отклонения.
Любой скрипт, которому нужен «эталон рукописи», импортирует отсюда —
своих копий чисел в коде быть не должно (правило 1 из AGENTS.md).

    from scripts.lib.core.target import EVA, GLYPH, CORRIDOR, dev, report, check

    EVA["succ"]                     # 8.23 — среднее по полной рукописи в единицах EVA
    GLYPH["length"]                 # 4.456 — то же на глифах
    report(m, unit="eva")           # строки: значение, среднее, отклонение
    check(tokens)                   # приёмка по коридору (токены в EVA)

Запуск из корня репозитория:
    python3 scripts/lib/target.py путь/к/файлу.txt
"""
import os
import sys

from scripts.lib.core import metrics as C
from scripts.lib.core.canon import (  # noqa: F401
    CORRIDOR,
    EVA,
    FOR_CALIBRATION,
    GLYPH,
    HELD_OUT,
    MAP,
    NOT_IN_ACCEPTANCE,
)
from scripts.lib.out import corpus  # пути к данным


def to_glyphs(w):
    for a, b in MAP:
        w = w.replace(a, b)
    return w

def target(unit="eva"):
    """Средние: unit="eva" или "glyph"."""
    return EVA if unit == "eva" else GLYPH

def dev(value, key, unit="eva"):
    """Относительное отклонение от среднего (доля, не проценты)."""
    t = target(unit)[key]
    return (value - t) / t if t else 0.0

def devs(m, unit="eva"):
    """dict мерка → относительное отклонение."""
    return {k: dev(m[k], k, unit) for k in target(unit) if k in m}

def mean_dev(m, unit="eva", keys=None):
    """Среднее абсолютное отклонение по указанным мерам."""
    keys = keys or [k for k in target(unit) if k in m]
    if not keys:
        return 0.0
    return sum(abs(dev(m[k], k, unit)) for k in keys) / len(keys)

def report(m, unit="eva", corridor=False):
    """Строки отчёта: мерка, значение, среднее, отклонение, [коридор, вердикт]."""
    rows = []
    for k, t in target(unit).items():
        if k not in m:
            continue
        row = {"key": k, "value": m[k], "target": t, "dev": dev(m[k], k, unit)}
        if corridor and k in CORRIDOR:
            lo, hi = CORRIDOR[k]
            row.update(lo=lo, hi=hi, ok=(lo <= m[k] <= hi))
        rows.append(row)
    return rows

def check(toks, glyphs=True):
    """Приёмка механизма по коридору. toks — токены в EVA."""
    data = [to_glyphs(w) for w in toks] if glyphs else list(toks)
    m = C.metrics(data)
    rows, failed = [], []
    for k, (lo, hi) in CORRIDOR.items():
        ok = lo <= m[k] <= hi
        rows.append({"key": k, "value": m[k], "lo": lo, "hi": hi, "ok": ok})
        if not ok:
            failed.append(k)
    return {"rows": rows, "failed": failed, "ok": not failed, "metrics": m}

def show(name, toks, glyphs=True):
    r = check(toks, glyphs)
    print("=== {}: {} ===".format(name, "В КОРИДОРЕ" if r["ok"] else "ВНЕ КОРИДОРА"))
    for row in r["rows"]:
        print("  %-9s %7.3f   коридор %6.2f–%6.2f   %s"
              % (row["key"], row["value"], row["lo"], row["hi"], "ок" if row["ok"] else "НЕТ"))
    return r


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print(__doc__)
        sys.exit(0)   # справка без аргументов — не ошибка
    p = sys.argv[1]
    try:
        toks = corpus.file(p)          # известные корпуса: с чисткой шапок и нормой
    except Exception:
        toks = open(p, encoding="utf-8").read().split()
    r = show(os.path.basename(p), toks)
    sys.exit(0 if r["ok"] else 2)
