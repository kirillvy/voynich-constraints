"""Скачать/собрать чужие корпуса в data/third_party/.

В git их нет (см. data/SOURCES.md): лицензии разные. Скрипт качает то, что качается
автоматически, и печатает список того, что нужно положить руками.

Запуск: ./run -m scripts.corpora.fetch_all [имя ...]
"""
import html
import os
import re
import sys
import urllib.request

from scripts.lib.text.regexes import DOTALL_TAGS  # именованные регулярки

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT = os.path.join(ROOT, "data", "third_party")
UA = {"User-Agent": "Mozilla/5.0 (VoynichResearch)"}

def get(url, timeout=60):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read().decode("utf-8", "ignore")

def save(name, text):
    os.makedirs(OUT, exist_ok=True)
    p = os.path.join(OUT, name)
    with open(p, "w", encoding="utf-8") as f:
        f.write(text)
    print("  -> %s (%d КБ)" % (name, len(text) // 1024))

def gutenberg(num, name):
    for url in ("https://www.gutenberg.org/files/%d/%d-0.txt" % (num, num),
                "https://gutenberg.pglaf.org/%s/%s/%d-0.txt" % (str(num)[:-3] or "0", str(num)[:1], num)):
        try:
            t = get(url)
            if len(t) > 10000:
                return save(name, t)
        except (urllib.error.URLError, OSError, ValueError) as e:
            print(f"  {url}: {e}")
    print("  НЕ СКАЧАЛОСЬ:", name)

def martino():
    url = ("https://raw.githubusercontent.com/ConstiDami/Libro-de-Arte-Coquinaria/"
           "refs/heads/main/final%20transcriptions/librodeartecoquinaria.txt")
    save("martino_clean.txt", get(url))

def frati():
    t = get("https://www.uni-giessen.de/de/fbz/fb05/germanistik/absprache/sprachverwendung/gloning/tx/frati.htm")
    t = re.sub(r"(?is)<(script|style).*?</\1>", " ", t)
    t = DOTALL_TAGS.sub(" ", t)
    save("frati.txt", html.unescape(t))

def lipsum():
    save("lorem.txt", get("https://www.lipsum.com/feed/plain?start=yes&amount=60"))

def tractatus():
    out = []
    for i in range(1, 7):
        t = get("https://ancientlibrary.net/anonymous-tractatus-de-herbis/%d/" % i)
        t = DOTALL_TAGS.sub(" ", t)
        out.append(html.unescape(t))
    save("tractatus.txt", "\n".join(out))

JOBS = {"dante.txt": lambda: gutenberg(1000, "dante.txt"),
        "cucina.txt": lambda: gutenberg(33954, "cucina.txt"),
        "martino_clean.txt": martino,
        "frati.txt": frati,
        "lorem.txt": lipsum,
        "tractatus.txt": tractatus}

MANUAL = """
Руками (лицензия/размер не позволяют качать автоматически):

  eva_lines.jsonl   ZL-транслитерация с voynich.nu (Zandbergen), разбор в jsonl
  pliny.txt         Plinius, Naturalis historia (уточнить источник)
  cato.txt          Cato, De agri cultura
  latin.txt         Caesar, Bellum Gallicum
  antidot.txt       латинский антидотарий, поток букв без пробелов
  emlap.txt         EMLAP: parquet + сборка scripts/corpora/build_emlap.py
  emlap_early.txt   то же, только тексты <= 1540
  martino.txt       издание Martino (EPUB), не свободно
  martino_epub.txt  то же
  summa_perfectionis.txt  издание Summa perfectionis (PDF), не свободно

Подробности — data/SOURCES.md
"""

def main(argv):
    want = argv[1:] or list(JOBS)
    for name in want:
        if name not in JOBS:
            print("нет автоматической загрузки для", name)
            continue
        p = os.path.join(OUT, name)
        if os.path.exists(p) and os.path.getsize(p) > 1000:
            print("уже есть:", name)
            continue
        print("качаю", name)
        try:
            JOBS[name]()
        except (OSError, ValueError, KeyError, RuntimeError) as e:
            print("  ошибка:", e)
    print(MANUAL)


if __name__ == "__main__":
    main(sys.argv)
