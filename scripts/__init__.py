"""Пакет scripts: один раз выставляет пути к lib/mechanisms/experiments/corpora.

Скрипты запускаются как модули:

    python3 -m scripts.analysis.numbers.baseline

Тогда этот файл выполняется до кода скрипта, и внутри достаточно обычных
`import metrics`, `import corpora` — без блока `_scripts_root()` в каждом файле.
"""
import os as _os
import sys as _sys

_ROOT = _os.path.dirname(_os.path.abspath(__file__))
SCRIPTS = _ROOT                      # каталог scripts/
REPO = _os.path.dirname(_ROOT)       # корень репозитория (там data/, results/, device/)

_SUBDIRS = ("lib", "mechanisms", "experiments", "corpora")

# внутренние подпапки scripts/lib: модули импортируются по короткому имени
_LIB = ("core", "text", "out", "cipher")
_GROUPS = ("wheels", "paths", "disks", "ciphers", "generators",
           "attacks", "cracking", "cribs", "schemes", "probes",
           "numbers", "device", "blind", "text", "annotations")

for _sub in _SUBDIRS:
    _p = _os.path.join(_ROOT, _sub)
    if not _os.path.isdir(_p):
        continue
    _sys.path.insert(0, _p)
    for _g in _GROUPS:
        _q = _os.path.join(_p, _g)
        if _os.path.isdir(_q):
            _sys.path.insert(0, _q)
    if _sub == "lib":
        for _g in _LIB:
            _q = _os.path.join(_p, _g)
            if _os.path.isdir(_q):
                _sys.path.insert(0, _q)

_sys.path.insert(0, _os.path.join(_ROOT, "lib"))
