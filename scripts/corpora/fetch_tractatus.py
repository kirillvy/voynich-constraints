#!/usr/bin/env python3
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
