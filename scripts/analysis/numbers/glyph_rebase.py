#!/usr/bin/env python3
"""Пересчёт восьми чисел на глифах: ch/sh/cth/ckh/cfh/cph = один знак.

Печатает таблицу «рукопись (EVA) / рукопись (глифы) / устройство / корпуса»
и пишет results/numbers/glyph_rebase.md.
Запуск из корня репозитория: python3 scripts/analysis/glyph_rebase.py
"""
import os as _os

from scripts.lib.core import metrics as C
from scripts.lib.core.canon import MAP  # noqa: F401  (единственный источник)
from scripts.lib.core.target import to_glyphs
from scripts.lib.out import (
    corpora,  # единый реестр корпусов
    corpus,
    tables,  # единое оформление таблиц
)
from scripts.lib.out import device as D
from scripts.lib.out import report as rep  # вывод
from scripts.lib.out import results as R  # куда писать
from scripts.lib.text import syllables as S


def file_tokens(path):
    return corpus.file(path)



if __name__ == "__main__":
    toks = [w for p in S.load_manuscript().values() for w in p]
    gl = [to_glyphs(w) for w in toks]
    gen = D.gen(seed=1, nlines=4100, eps=0.0, mix=0.0, share=0.35, reset=False)
    dev = [x for line in gen for x in (line if isinstance(line, list) else [line])]
    rows = [("Войнич EVA", toks), ("Войнич глиф", gl),
            ("устройство EVA", dev), ("устройство глиф", [to_glyphs(w) for w in dev])]
    for name, key in corpora.pairs():
        rows.append((name, corpora.load(key)[:40000]))
    mrows, pres, exts = [], [], []
    for name, t in rows:
        m = C.metrics(t)
        A = len(set("".join(t)))
        mrows.append((name, m))
        pres.append((len(t),))
        exts.append(("%.1f×" % (m["top10"] / (10.0 / (A * A) * 100)),))
    head = tables.header(pre_head=("токен",), extra_head=("концентрация",))
    table = tables.table(mrows, pre_head=("токен",), extra_head=("концентрация",),
                         pres=pres, extras=exts)
    print(table)
    out = ("# Пересчёт восьми чисел на глифах\n\n"
           "`ch/sh/cth/ckh/cfh/cph` — один знак (31-знаковый алфавит вместо 26 EVA).\n"
           "«Концентрация» — доля топ-10 пар, делённая на равномерное ожидание 10/|A|².\n\n"
           + head + "\n" + table + "\n")
    _os.makedirs("results", exist_ok=True)
    R.write(R.NUMBERS, R.GLYPH, out)
    rep.note("\nзаписано results/numbers/glyph_rebase.md")
