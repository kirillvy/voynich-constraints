# --- path bootstrap: скрипты переехали в scripts/, общие модули в scripts/lib ---
import os as _os, sys as _sys
def _repo(name):
    import os as _o
    here = _o.path.dirname(_o.path.abspath(__file__))
    for d in ("lib", "mechanisms", "analysis", "experiments", "corpora"):
        q = _o.path.join(here, "..", d, name)
        if _o.path.exists(q): return q
    return name
_sys.path.insert(0, _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "..", "lib"))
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
open("data/emlap.txt", "w", encoding="utf-8").write(text)
print("файлов", len(files), "слов", len(text.split()), "символов", len(text))
