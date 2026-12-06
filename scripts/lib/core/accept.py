"""Совместимость: приёмка переехала в `target.py` (единый источник чисел).

    from scripts.lib.core.accept import check      # работает как раньше
    ./run -m scripts.lib.core.accept файл.txt
"""
import os
import sys

from scripts.lib.core.target import CORE_BAND, SPREAD, check, dev, show, to_glyphs
from scripts.lib.out import corpus  # пути к данным

__all__ = ["CORE_BAND", "SPREAD", "check", "dev", "show", "to_glyphs"]

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print(__doc__)
        sys.exit(0)   # справка без аргументов — не ошибка
    try:
        toks = corpus.file(sys.argv[1])
    except FileNotFoundError:
        with open(sys.argv[1], encoding="utf-8") as f:
            toks = f.read().split()
    sys.exit(0 if show(os.path.basename(sys.argv[1]), toks)["ok"] else 2)
