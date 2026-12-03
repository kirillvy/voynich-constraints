#!/usr/bin/env python3
"""Строит устройство (список+таблица) из ЧУЖОГО текста и сравнивает выход с рукописью."""
import collections
import itertools
import os
import random
import sys

from scripts.lib.core import metrics as C
from scripts.lib.out import corpus
from scripts.lib.out import report as rep  # вывод

REF = C.REF
TARGET_TOKENS = 35000

def tokens_of(path):
    return corpus.file(path)

def build(toks):
    freq = collections.Counter(toks)
    tr = collections.defaultdict(collections.Counter)
    for a, b in itertools.pairwise(toks):
        if a and b: tr[a[-1]][b[0]] += 1
    tr = {k: {y: q / sum(v.values()) for y, q in v.items()} for k, v in tr.items()}
    byfirst = collections.defaultdict(list)
    for w in freq: byfirst[w[0]].append(w)
    return freq, tr, byfirst

def gen(freq, tr, byfirst, seed=1, n=TARGET_TOKENS):
    R = random.Random(seed)
    queue = [w for w, q in freq.items() for _ in range(min(q, 50))]
    R.shuffle(queue)
    out = []; prev = "a"
    while len(out) < n:
        d = tr.get(prev); ch = None
        if d:
            r = R.random(); acc = 0.0
            for y, p in d.items():
                acc += p
                if r <= acc: ch = y; break
        if ch is None or ch not in byfirst: ch = R.choice(list(byfirst))
        for i, w in enumerate(queue):
            if w[0] == ch:
                out.append(w); queue.pop(i); prev = w[-1]; break
        else:
            w = R.choice(byfirst[ch]); out.append(w); prev = w[-1]
    return out

def show(name, toks):
    m = C.metrics(toks)
    far = []
    for k, lab in (("types","типы"),("hapax","гапакс"),("length","длина"),("h2","h2"),
                   ("succ","продолж"),("top10","топ-10"),("within","внутри"),("boundary","стык")):
        ref = REF[k]; got = m[k]
        far.append("{} {}".format(lab, ("+" if got > ref else "−") + (f"{abs(got - ref):.2f}")))
    print("| %s | %d | %.1f%% | %.2f | %.2f | %.2f | %.1f%% | %.2f | %.3f | %s |" % (
        name, m["types"], m["hapax"], m["length"], m["h2"], m["succ"], m["top10"],
        m["within"], m["boundary"], " ".join(far[:2]) + " / " + " ".join(far[6:])))

if __name__ == "__main__":
    rep.note("| источник | типы | гапакс | длина | h2 | продолж | топ-10 | внутри | стык | расхождения |")
    rep.note("|---|---|---|---|---|---|---|---|---|---|")
    print("| РУКОПИСЬ | %d | %.1f%% | %.2f | %.2f | %.2f | %.1f%% | %.2f | %.3f | — |" % (
        REF["types"], REF["hapax"], REF["length"], REF["h2"], REF["succ"],
        REF["top10"], REF["within"], REF["boundary"]))
    for name, path in [(a.split("=")[0], a.split("=")[1]) for a in sys.argv[1:]]:
        if os.path.exists(path):
            show(name, gen(*build(tokens_of(path))))
