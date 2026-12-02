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
import corpus
"""Собирает data/emlap.txt из корпуса EMLAP (Early Modern Latin Alchemical Prints).

Сам корпус в репозиторий не кладётся (37 МБ текста). Клонировать:
    git clone --depth 1 https://github.com/CCS-ZCU/EMLAP_ETL ../corpora/EMLAP_ETL
Затем:
    python3 build_emlap.py ../corpora/EMLAP_ETL
"""
import sys, glob, os

src = sys.argv[1] if len(sys.argv) > 1 else "../corpora/EMLAP_ETL"
files = sorted(glob.glob(os.path.join(src, "data/emlap_corpus_public/emlap_txts/*.txt")))
parts = [open(f, encoding="utf-8", errors="ignore").read() for f in files]
text = "\n".join(parts)
open(corpus.path("emlap.txt"), "w", encoding="utf-8").write(text)
print("файлов", len(files), "слов", len(text.split()), "символов", len(text))
