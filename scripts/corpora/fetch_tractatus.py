#!/usr/bin/env python3
import os as _os
from repo import SCRIPTS as _SCRIPTS, find_file as _repo  # пути к файлам scripts/
"""Скачивает латинский текст Tractatus de herbis (Egerton 747) с ancientlibrary.net.

Источник: https://ancientlibrary.net/anonymous-tractatus-de-herbis/1/ … /6/
Выдача: data/tractatus.txt — по строке на строку рукописи (слова из <span class="w">).
"""
import re, html, urllib.request, pathlib
import corpus  # пути к данным

OUT = pathlib.Path(corpus.path(corpus.TRACTATUS))

def fetch(n):
    url = f"https://ancientlibrary.net/anonymous-tractatus-de-herbis/{n}/"
    with urllib.request.urlopen(url, timeout=60) as r:
        return r.read().decode("utf-8", "ignore")

def lines_of(raw):
    out = []
    for m in re.finditer(r'(?s)<div class="line"[^>]*>(.*?)</div></div>', raw):
        ws = re.findall(r'(?s)<span class="w"[^>]*>(.*?)</span>', m.group(1))
        t = " ".join(html.unescape(re.sub(r"<[^>]+>", "", w)).strip() for w in ws if w.strip())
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
