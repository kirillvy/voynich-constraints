#!/usr/bin/env python3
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
"""Скачивает латинский текст Tractatus de herbis (Egerton 747) с ancientlibrary.net.

Источник: https://ancientlibrary.net/anonymous-tractatus-de-herbis/1/ … /6/
Выдача: data/tractatus.txt — по строке на строку рукописи (слова из <span class="w">).
"""
import re, html, urllib.request, pathlib

OUT = pathlib.Path("data/tractatus.txt")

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
