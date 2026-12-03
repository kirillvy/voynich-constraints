import corpus
"""Простейший шифр: один знак на слог (силлабарий, без омофонов, без позиционных правил).
Код = слог рукописи; соответствие — по рангу частоты: i-й итальянский слог -> i-й код.
"""
import collections, importlib.util, sys

def load(mod, path):
    spec = importlib.util.spec_from_file_location(mod, path)
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m); return m

S = load("S", _repo("syllables.py"))
C = load("C", _repo("metrics.py"))

ms = [w for w in S.load_manuscript() if w]
inv = collections.Counter()
for w in ms:
    inv.update(S.syllabify(w))
codes = [s for s, _ in inv.most_common()]

import re
from repo import find_file as _repo  # пути к файлам scripts/
from regexes import LETTER_RUN  # именованные регулярки
import report as rep  # вывод
raw = open(corpus.path(corpus.CUCINA), encoding="utf-8").read()
words = [w.lower() for w in LETTER_RUN.findall(raw)]

it_inv = collections.Counter()
for w in words:
    it_inv.update(S.syllabify(w))
it_syll = [s for s, _ in it_inv.most_common()]

rep.note("| N кодов | итальянских слогов покрыто | токенов | типов | гапакс | длина | h2 | внутри | топ-10 | стык |")
rep.note("|---|---|---|---|---|---|---|---|---|---|")
for N in (50, 150, 400, len(codes)):
    tab = {}
    for i, s in enumerate(it_syll):
        tab[s] = codes[i] if i < min(N,len(codes)) else codes[-1 - (i % max(1,len(codes)//20))]
    toks = ["".join(tab.get(s, codes[0]) for s in S.syllabify(w)) for w in words]
    m = C.metrics(toks)
    cov = sum(v for _, v in [(s, it_inv[s]) for s in it_syll[:N]]) / sum(it_inv.values())
    print("| %d | %.0f%% | %d | %d | %.0f%% | %.2f | %.2f | %.2f | %.1f%% | %.3f |" % (
        N, 100*cov, len(toks), m["types"], m["hapax"],
        m["length"], m["h2"], m["within"], m["top10"], m["boundary"]))
