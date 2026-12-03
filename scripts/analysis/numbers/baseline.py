#!/usr/bin/env python3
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
def _repo(name):
    import os as _o
    for _base, _dirs, _files in _o.walk(_SCRIPTS):
        if name in _files:
            return _o.path.join(_base, name)
    return name
_sys.path.insert(0, _os.path.join(_SCRIPTS, "lib"))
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
