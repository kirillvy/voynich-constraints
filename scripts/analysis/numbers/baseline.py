#!/usr/bin/env python3
# --- path bootstrap: скрипты переехали в scripts/, общие модули в scripts/lib ---
import os as _os, sys as _sys

def _scripts_root():
    _d = _os.path.dirname(_os.path.abspath(__file__))
    while _d != _os.path.dirname(_d) and not _os.path.isdir(_os.path.join(_d, "lib")):
        _d = _os.path.dirname(_d)
    return _d
_SCRIPTS = _scripts_root()
def _repo(name):
    import os as _o
    here = _o.path.dirname(_o.path.abspath(__file__))
    for d in ("lib", "mechanisms", "analysis", "experiments", "corpora"):
        q = _o.path.join(_SCRIPTS, d, name)
        if _o.path.exists(q): return q
    return name
_sys.path.insert(0, _os.path.join(_SCRIPTS, "lib"))
"""Единая батарея: одна выгрузка рукописи, одна функция метрик, все корпуса.
Печатает таблицу, по которой сравниваются устройство и фоны.
Запуск: python3 baseline.py"""
import os
import metrics as C
S = __import__("syllables")

def man_tokens():
    pages = S.load_manuscript()
    return [w for p in pages.values() for w in p]

def file_tokens(p):
    t = open(p, encoding="utf-8", errors="ignore").read()
    for m in ("*** START OF", "INCOMINCIASI IL LIBRO DE LA COCINA"):
        i = t.find(m)
        if i >= 0: t = t[t.find("\n", i) + 1:]
    for m in ("*** END OF", "End of Project Gutenberg"):
        i = t.find(m)
        if i >= 0: t = t[:i]; break
    return [C.norm(w) for w in t.split() if C.norm(w)]

FILES = [("Tractatus", "data/tractatus.txt"), ("Cucina", "data/cucina.txt"),
         ("Dante", "data/dante.txt"), ("Плиний", "data/pliny.txt"),
         ("Cato+Caesar", "data/latin.txt"), ("Martino", "data/martino_clean.txt"),
         ("Frati", "data/frati.txt"), ("medit", "data/medit.txt"),
         ("medlat", "data/medlat.txt"), ("occit", "data/occit.txt")]

if __name__ == "__main__":
    rows = [("Войнич", man_tokens())]
    for name, f in FILES:
        if os.path.exists(f):
            rows.append((name, file_tokens(f)))
    print("| корпус | токенов | типов | гапакс | длина | h2 | продолж | топ-10 | внутри | стык |")
    print("|---|---|---|---|---|---|---|---|---|---|")
    for name, toks in rows:
        m = C.metrics(toks)
        print("| %s | %d | %d | %.1f%% | %.2f | %.2f | %.2f | %.1f%% | %.2f | %.3f |" % (
            name, len(toks), m["types"], m["hapax"], m["length"], m["h2"],
            m["succ"], m["top10"], m["within"], m["boundary"]))
