#!/usr/bin/env python3
"""Единая батарея: одна выгрузка рукописи, одна функция метрик, все корпуса.
Печатает таблицу, по которой сравниваются устройство и фоны.
Запуск: python3 baseline.py"""
import os
import corpus
from repo import find_file as _repo  # пути к файлам scripts/
import metrics as C

def man_tokens():
    return corpus.manuscript()

def file_tokens(p):
    return corpus.file(p)

import corpora  # единый реестр корпусов
import tables  # единое оформление таблиц
import record as rec  # типизированная запись

def run():
    """Собрать запись «все корпуса на одной линейке»."""
    rows = [("Войнич", man_tokens())]
    for name, key in corpora.pairs():
        rows.append((name, corpora.load(key)))
    out = []
    for name, toks in rows:
        m = C.metrics(toks)
        out.append(dict({"корпус": name, "токенов": len(toks)}, **m))
    return rec.make(
        "baseline",
        columns=[("корпус", "корпус", "%s"), ("токенов", "токенов", "%d")] + rec.METRIC_COLUMNS,
        rows=out,
        params={"линейка": "EVA", "источник": "data + третьи стороны"},
        notes=["числа считает metrics.metrics(); эталон — canon.EVA"],
        source="scripts/analysis/numbers/baseline.py")


if __name__ == "__main__":
    r = run()
    rec.save(r)
    rec.write_md(r, section=None, name='baseline')
    print(rec.render(r, md=False))
