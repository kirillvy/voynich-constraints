"""Скачать тирольский и среднenверхненемецкий тексты (Bibliotheca Augustana).

Пишет data/third_party/oswald_tyrol.txt и data/third_party/mhg_parzival.txt.
Файлы не публикуются (data/third_party/ в .gitignore), но без них не
запускается `scripts.experiments.classes.german`.

Запуск из корня:

    ./run -m scripts.corpora.german

Сеть: tha.de (bibliotheca Augustana, зеркало hs-augsburg.de).
"""

import html
import os
import re
import unicodedata
import urllib.request

from scripts import REPO

WOL = "https://www.tha.de/~harsch/germanica/Chronologie/15Jh/Wolkenstein/"
PA = "https://www.tha.de/~harsch/germanica/Chronologie/13Jh/Wolfram/"


def fetch(url):
    with urllib.request.urlopen(url, timeout=30) as f:
        return f.read().decode("utf-8", "replace")


def clean(text):
    text = (text.replace("\u017f", "s").replace("\u1e9b", "s").replace("\u00df", "ss")
            .replace("\u00e6", "ae").replace("\u0153", "oe"))
    text = unicodedata.normalize("NFD", text)
    return "".join(c for c in text if not unicodedata.combining(c))


def page_text(s):
    marker = '<div class="contentus">'
    i = s.find(marker)
    s = s[i + len(marker):] if i >= 0 else s
    for pat in (r"<h4>.*?</h4>", r"<h6>.*?</h6>", r'<span class="f_canus">.*?</span>',
                r"<p[^>]*>\(\s*HS.*?</p>", r"<h1>.*?</h1>"):
        s = re.sub(pat, " ", s, flags=re.DOTALL)
    s = re.sub(r"<div[^>]*>", "\n", s)
    s = re.sub(r"<br\s*/?>", "\n", s)
    s = re.sub(r"</(p|h2|h3|h4|td|tr|div)>", "\n", s)
    s = re.sub("<[^>]+>", " ", s)
    return html.unescape(s)


def build(pages):
    text = clean("\n".join(page_text(fetch(url)) for url in pages))
    lines = [ln.strip() for ln in text.splitlines()]
    lines = [ln for ln in lines if ln and not re.match(r"^[IVXLC0-9\s\.\)\(]+$", ln)]
    lines = [ln for ln in lines if not re.search(r"bibliotheca|augustana|^buch\b", ln, re.IGNORECASE)]
    return "\n".join(lines)


def main():
    third = os.path.join(REPO, "data", "third_party")
    os.makedirs(third, exist_ok=True)
    for name, base, pages, out in (
        ("oswald", WOL, [f"wol_b{i:03d}.html" for i in range(1, 32)], "oswald_tyrol.txt"),
        ("parzival", PA, [f"wol_pa{i:02d}.html" for i in range(1, 17)], "mhg_parzival.txt"),
    ):
        text = build([base + p for p in pages])
        path = os.path.join(third, out)
        open(path, "w", encoding="utf-8").write(text)
        print(f"{name}: {path} — {len(text.split())} слов")


if __name__ == "__main__":
    main()
