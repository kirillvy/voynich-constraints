"""Пакет scripts.

Всё внутри импортируется полными путями (`from scripts.lib.out import corpus`),
поэтому никаких правок `sys.path` не нужно: пакет находится от корня репозитория.
"""
import os as _os

SCRIPTS = _os.path.dirname(_os.path.abspath(__file__))   # каталог scripts/
REPO = _os.path.dirname(SCRIPTS)                          # корень репозитория
