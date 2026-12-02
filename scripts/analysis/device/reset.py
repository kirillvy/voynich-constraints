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
import corpus
"""Сброс таблицы переходов на начале строки: что меняется.

Сравниваются три генерации (без сброса, со сбросом, сброс + свободное первое
слово) и рукопись. Метрики — C.metrics; отдельно MI на стыке слов ВНУТРИ строки
и ЧЕРЕЗ границу строк, с поправкой на смещение маленькой выборки.
"""
import json, random, collections, math, importlib.util
spec = importlib.util.spec_from_file_location("c", _repo("metrics.py"))
C = importlib.util.module_from_spec(spec); spec.loader.exec_module(C)
spec = importlib.util.spec_from_file_location("d", _repo("device.py"))
D = importlib.util.module_from_spec(spec); spec.loader.exec_module(D)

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
    across=[(A[-1][-1],B[0][0]) for A,B in zip(L,L[1:])]
    R=random.Random(7)
    sub=[within[R.randrange(len(within))] for _ in range(len(across))]
    return corr(sub), corr(across)

MS=[ [w for w in json.loads(x)["text_clean"].split(".") if w]
     for x in open(corpus.path("eva_lines.jsonl"),encoding="utf-8")
     if json.loads(x).get("line_type")=="paragraph"]
MS=[l for l in MS if len(l)>=3]
print("рукопись: внутри %.3f | через строку %.3f" % split(MS))
for name, kw in (("без сброса", dict(reset=False)),
                 ("со сбросом", dict(reset=True)),
                 ("сброс, eps=0.10", dict(reset=True, eps=0.10))):
    L=D.gen(1, nlines=2000, **kw)
    m=C.metrics([w for l in L for w in l])
    got=(m.get("types"), m.get("hapax"), m.get("len"), m.get("h2"),
         m.get("succ"), m.get("top10"), m.get("within"), m.get("boundary"))
    w,a=split(L)
    print("%-18s внутри %.3f | через строку %.3f | типы %s гапакс %s длина %s h2 %s прод %s топ-10 %s внутри %s стык %s"%(
        (name,w,a)+tuple(round(x,3) if isinstance(x,float) else x for x in got)))
