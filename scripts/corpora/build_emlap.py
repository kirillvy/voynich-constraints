import os as _os
from repo import SCRIPTS as _SCRIPTS, find_file as _repo  # пути к файлам scripts/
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
open(corpus.path(corpus.EMLAP), "w", encoding="utf-8").write(text)
print("файлов", len(files), "слов", len(text.split()), "символов", len(text))
