"""Общий старт тестов: корень репозитория в sys.path и пакет scripts.

Пакет `scripts` сам выставляет пути к lib/ (включая подпапки core/text/out/cipher),
mechanisms, experiments, corpora — поэтому тестам достаточно импортировать его.
"""
import os as _os
import sys as _sys

_ROOT = _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))
if _ROOT not in _sys.path:
    _sys.path.insert(0, _ROOT)
import scripts  # noqa: F401,E402  — выставляет пути
