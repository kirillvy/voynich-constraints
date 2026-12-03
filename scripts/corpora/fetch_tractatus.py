#!/usr/bin/env python3
"""Скачивает латинский текст Tractatus de herbis (Egerton 747) с ancientlibrary.net.

Источник: https://ancientlibrary.net/anonymous-tractatus-de-herbis/1/ … /6/
Выдача: data/tractatus.txt — по строке на строку рукописи (слова из <span class="w">).
"""
import html
import pathlib
import re
import urllib.request

from scripts.lib.out import corpus  # пути к данным
from scripts.lib.text.regexes import TAGS  # именованные регулярки

OUT = pathlib.Path(corpus.path(corpus.TRACTATUS))

def fetch(n):
    url = f"https://ancientlibrary.net/anonymous-tractatus-de-herbis/{n}/"
    with urllib.request.urlopen(url, timeout=60) as r:
        return r.read().decode("utf-8", "ignore")

def lines_of(raw):
    out = []
    for m in re.finditer(r'(?s)<div class="line"[^>]*>(.*?)</div></div>', raw):
        ws = re.findall(r'(?s)<span class="w"[^>]*>(.*?)</span>', m.group(1))
        t = " ".join(html.unescape(TAGS.sub("", w)).strip() for w in ws if w.strip())
        if t:
            out.append(t)
    return out

def main():
    lines = []
    for n in range(1, 7):
        lines += lines_of(fetch(n))
        print(f"page {n}: {len(lines)} строк")
    OUT.parent.mkdir(exist_ok=True)
    OUT.write_text("\n".join(lines), encoding="utf-8")
    print(f"→ {OUT} ({len(lines)} строк, {sum(len(l.split()) for l in lines)} слов)")

if __name__ == "__main__":
    main()
