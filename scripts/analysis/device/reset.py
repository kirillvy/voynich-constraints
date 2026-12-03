#!/usr/bin/env python3
from scripts.lib.out import corpus

"""Сброс таблицы переходов на начале строки: что меняется.

Сравниваются три генерации (без сброса, со сбросом, сброс + свободное первое
слово) и рукопись. Метрики — C.metrics; отдельно MI на стыке слов ВНУТРИ строки
и ЧЕРЕЗ границу строк, с поправкой на смещение маленькой выборки.
"""
import collections
import itertools
import json
import math
import random

from scripts.lib.core import metrics as C
from scripts.lib.out import device as D
from scripts.lib.out import report as rep  # вывод


def mi(pairs):
    ca=collections.Counter(a for a,b in pairs); cb=collections.Counter(b for a,b in pairs)
    cab=collections.Counter(pairs); n=len(pairs); m=0.0
    for (a,b),k in cab.items():
        p=k/n; m+=p*math.log2(p/((ca[a]/n)*(cb[b]/n)))
    return m

def corr(pairs, seed=1, trials=12):
    R=random.Random(seed); a=[x for x,_ in pairs]; b=[y for _,y in pairs]
    nulls=[]
    for _ in range(trials):
        R.shuffle(b); nulls.append(mi(list(zip(a,b))))
    return mi(pairs)-sum(nulls)/len(nulls)

def split(L):
    within=[(l[i][-1],l[i+1][0]) for l in L for i in range(len(l)-1)]
    across=[(A[-1][-1],B[0][0]) for A,B in itertools.pairwise(L)]
    R=random.Random(7)
    sub=[within[R.randrange(len(within))] for _ in range(len(across))]
    return corr(sub), corr(across)

MS=[ [w for w in json.loads(x)["text_clean"].split(".") if w]
     for x in open(corpus.path(corpus.EVA_LINES),encoding="utf-8")
     if json.loads(x).get("line_type")=="paragraph"]
MS=[l for l in MS if len(l)>=3]
print("рукопись: внутри {:.3f} | через строку {:.3f}".format(*split(MS)))
for name, kw in (("без сброса", {"reset": False}),
                 ("со сбросом", {"reset": True}),
                 ("сброс, eps=0.10", {"reset": True, "eps": 0.10})):
    L=D.gen(1, nlines=2000, **kw)
    m=C.metrics([w for l in L for w in l])
    got=(m.get("types"), m.get("hapax"), m.get("len"), m.get("h2"),
         m.get("succ"), m.get("top10"), m.get("within"), m.get("boundary"))
    w,a=split(L)
    rep.note("%-18s внутри %.3f | через строку %.3f | типы %s гапакс %s длина %s h2 %s прод %s топ-10 %s внутри %s стык %s" % (
        (name, w, a) + tuple(round(x, 3) if isinstance(x, float) else x for x in got)))
