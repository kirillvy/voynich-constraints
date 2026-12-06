"""Скачать еврейский корпус (ТаНаХ, OpenScriptures OSHB) для проверки гипотезы Кондрака.

Источник: https://github.com/openscriptures/morphhb (OSHB, WLC-текст), лицензия
CC BY 4.0. Текст без огласовок: остаются 22 буквы, конечные формы приводятся к
обычным (ך→כ, ם→מ, ן→נ, ף→פ, ץ→צ).

Пишет `data/third_party/tanach_hebrew.txt` (одно слово на строку) и печатает
sha256. Повторный запуск не перекачивает, если файл уже есть (--force — заново).

Запуск: ./run -m scripts.corpora.fetch_hebrew
"""
import hashlib
import sys
import urllib.request
from pathlib import Path
from xml.etree import ElementTree

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "data" / "third_party" / "tanach_hebrew.txt"
BASE = "https://raw.githubusercontent.com/openscriptures/morphhb/master/wlc/{}.xml"
BOOKS = ["Gen", "Exod", "Lev", "Num", "Deut", "Josh", "Judg", "1Sam", "2Sam", "1Kgs", "2Kgs", "Isa", "Jer", "Ezek", "Hos", "Joel", "Amos", "Obad", "Jonah", "Mic", "Nah", "Hab", "Zeph", "Hag", "Zech", "Mal", "Ps", "Prov", "Job", "Song", "Ruth", "Lam", "Eccl", "Esth", "Dan", "Ezra", "Neh", "1Chr", "2Chr"]
FINALS = {"ך": "כ", "ם": "מ", "ן": "נ", "ף": "פ", "ץ": "צ"}
NS = "{http://www.bibletechnologies.net/2003/OSIS/namespace}"


def clean(word):
    letters = []
    for ch in word:
        if "\u0591" <= ch <= "\u05c7":      # огласовки и знаки кантилляции
            continue
        if ch in FINALS:
            ch = FINALS[ch]
        if "\u05d0" <= ch <= "\u05ea":       # буквы иврита
            letters.append(ch)
    return "".join(letters)


def book_words(name):
    url = BASE.format(name)
    with urllib.request.urlopen(url, timeout=60) as r:
        root = ElementTree.fromstring(r.read())
    words = []
    for el in root.iter(NS + "w"):
        for text in el.itertext():
            w = clean(text)
            if w:
                words.append(w)
    return words


def main():
    if OUT.exists() and "--force" not in sys.argv:
        print(f"{OUT} уже есть ({OUT.stat().st_size} байт); --force — перекачать")
    else:
        all_words = []
        for i, name in enumerate(BOOKS, 1):
            words = book_words(name)
            all_words += words
            print(f"{i:2d}/{len(BOOKS)} {name}: {len(words)} слов")
        OUT.parent.mkdir(parents=True, exist_ok=True)
        OUT.write_text("\n".join(all_words) + "\n", encoding="utf-8")
    data = OUT.read_bytes()
    print(f"слов: {len(data.decode().split())}, sha256: {hashlib.sha256(data).hexdigest()}")


if __name__ == "__main__":
    main()
