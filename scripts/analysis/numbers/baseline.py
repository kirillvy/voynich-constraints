#!/usr/bin/env python3
import os as _os
from repo import SCRIPTS as _SCRIPTS, find_file as _repo  # пути к файлам scripts/
"""Единая батарея: одна выгрузка рукописи, одна функция метрик, все корпуса.
Печатает таблицу, по которой сравниваются устройство и фоны.
Запуск: python3 baseline.py"""
import os
import metrics as C
import corpus

def man_tokens():
    return corpus.manuscript()

def file_tokens(p):
    return corpus.file(p)

import corpora  # единый реестр корпусов
import tables  # единое оформление таблиц

if __name__ == "__main__":
    rows = [("Войнич", man_tokens())]
    for name, key in corpora.pairs():
        rows.append((name, corpora.load(key)))
    mrows = [(name, C.metrics(toks)) for name, toks in rows]
    tables.show(mrows, pre_head=("токенов",),
                pres=[(len(toks),) for _n, toks in rows])
