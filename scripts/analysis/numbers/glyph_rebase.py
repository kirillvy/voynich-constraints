#!/usr/bin/env python3
"""Пересчёт восьми чисел на глифах: ch/sh/cth/ckh/cfh/cph = один знак.

Печатает таблицу «рукопись (EVA) / рукопись (глифы) / устройство / корпуса»
и пишет results/numbers/glyph_rebase.md.
Запуск из корня репозитория: python3 scripts/analysis/glyph_rebase.py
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

import collections
import metrics as C
import syllables as S
import device as D

MAP = [("cth", "C"), ("ckh", "K"), ("cfh", "F"), ("cph", "P"), ("ch", "H"), ("sh", "S")]
CORPORA = [("Martino", "data/martino_clean.txt"), ("Cucina", "data/cucina.txt"),
           ("Сумма", "data/summa_perfectionis.txt"), ("Плиний", "data/pliny.txt"),
           ("Данте", "data/dante.txt"), ("medit", "data/medit.txt")]


def to_glyphs(w):
    for a, b in MAP:
        w = w.replace(a, b)
    return w


def file_tokens(path):
    t = open(path, encoding="utf-8", errors="ignore").read()
    return [C.norm(w) for w in t.split() if C.norm(w)]


def row(name, toks):
    m = C.metrics(toks)
    A = len(set("".join(toks)))
    conc = m["top10"] / (10.0 / (A * A) * 100)
    return "| %s | %d | %d | %.1f%% | %.2f | %.2f | %.2f | %.1f%% | %.1f× | %.2f | %.3f |" % (
        name, len(toks), m["types"], m["hapax"], m["length"], m["h2"], m["succ"],
        m["top10"], conc, m["within"], m["boundary"])


if __name__ == "__main__":
    toks = [w for p in S.load_manuscript().values() for w in p]
    gl = [to_glyphs(w) for w in toks]
    gen = D.gen(seed=1, nlines=4100, eps=0.0, mix=0.0, share=0.35, reset=False)
    dev = [x for line in gen for x in (line if isinstance(line, list) else [line])]
    rows = [("Войнич EVA", toks), ("Войнич глиф", gl),
            ("устройство EVA", dev), ("устройство глиф", [to_glyphs(w) for w in dev])]
    for name, f in CORPORA:
        if _os.path.exists(f):
            t = file_tokens(f)[:40000]
            rows.append((name, t))
    head = ("| корпус | токен | типы | гапакс | длина | h2 | продолж | топ-10 | концентрация | внутри | стык |\n"
            "|---|---|---|---|---|---|---|---|---|---|---|")
    table = "\n".join([row(n, t) for n, t in rows])
    print(head)
    print(table)
    out = ("# Пересчёт восьми чисел на глифах\n\n"
           "`ch/sh/cth/ckh/cfh/cph` — один знак (31-знаковый алфавит вместо 26 EVA).\n"
           "«Концентрация» — доля топ-10 пар, делённая на равномерное ожидание 10/|A|².\n\n"
           + head + "\n" + table + "\n")
    _os.makedirs("results", exist_ok=True)
    open("results/numbers/glyph_rebase.md", "w", encoding="utf-8").write(out)
    print("\nзаписано results/numbers/glyph_rebase.md")
