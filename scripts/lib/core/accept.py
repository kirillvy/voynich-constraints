#!/usr/bin/env python3
"""Совместимость: приёмка переехала в `target.py` (единый источник чисел).

    from accept import check      # работает как раньше
    python3 scripts/lib/accept.py файл.txt
"""
import os
import corpus  # пути к данным
import sys

_here = os.path.dirname(os.path.abspath(__file__))
if _here not in sys.path:
    sys.path.insert(0, _here)
from target import CORRIDOR, check, dev, show, to_glyphs  # noqa: F401,E402

__all__ = ["CORRIDOR", "check", "dev", "show", "to_glyphs"]

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print(__doc__)
        sys.exit(0)   # справка без аргументов — не ошибка
    try:
        toks = corpus.file(sys.argv[1])
    except Exception:
        toks = open(sys.argv[1], encoding="utf-8").read().split()
    sys.exit(0 if show(os.path.basename(sys.argv[1]), toks)["ok"] else 2)
