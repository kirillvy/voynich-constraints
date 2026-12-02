#!/usr/bin/env python3
"""Единая батарея: одна выгрузка рукописи, одна функция метрик, все корпуса.
Печатает таблицу, по которой сравниваются устройство и фоны.
Запуск: python3 voynich_baseline.py"""
import os
from importlib.machinery import SourceFileLoader
C = SourceFileLoader("C", "voynich_cipher_compare.py").load_module()
S = SourceFileLoader("S", "voynich_syllables.py").load_module()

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
