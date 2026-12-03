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
"""Поиск таблицы омофонов, при которой диск воспроизводит словарь рукописи."""
import random, collections, math, statistics as st, importlib.util, itertools
import metrics as C  # единая линейка
import inventory as _inv  # единый инвентарь слогов
from canon import EVA as REF  # единственный источник
spec = importlib.util.spec_from_file_location("w", _repo("wheel_final.py"))
w = importlib.util.module_from_spec(spec); spec.loader.exec_module(w)

PRE=["","qo","o","y","ai","a","ot","ok","ol","ch","sh","d","s"]
CORE=["k","t","p","l","r","m","d","s","ch","sh","n","q","c"]
VOW = _inv.VOW
SUF=["","y","l","n","r","dy","in"]
AL="abcdefghilmnopqrstuvx"
src=" ".join(l.strip() for l in open(corpus.path('pliny.txt'), errors='ignore') if l.strip())[:70000].lower()
FR=collections.Counter(c for c in src if c in AL); tot=sum(FR.values())

def make_pool(n, seed):
    R=random.Random(seed); s=set()
    while len(s)<n:
        s.add(R.choice(PRE)+R.choice(CORE)+R.choice(VOW)+R.choice(SUF))
    return sorted(s)

def make_table(pool, alloc, H, seed):
    R=random.Random(seed); T={}
    for i,c in enumerate(AL):
        fr=FR[c]/max(1,tot)
        if alloc=="uniform": h=H
        elif alloc=="inv":   h=max(2,min(16,round(H*(0.03/max(fr,1e-4)))))
        elif alloc=="tail":  h=max(2,min(16,round(1.2/max(fr,1e-4)**0.7)))
        h=min(h,len(pool))
        T[c]=R.sample(pool,h) if h<len(pool) else list(pool)
    return T

def encode(inp,T,wl,seed):
    R=random.Random(seed); out=[]; prev=""
    for word in inp.split():
        L=R.randint(*wl)
        ws=[]
        for c in [c for c in word if c in T][:L]:
            h=T[c]; k=R.randrange(len(h)); ws.append(h[k]); prev=c
        if ws: out.append("".join(ws))
    return out

def metrics_of_lines(lines_or_toks):
    """Единая линейка: см. scripts/lib/metrics.py (своих формул не держим)."""
    xs = lines_or_toks
    if xs and isinstance(xs[0], list):
        xs = [w for l in xs for w in l]
    m = C.metrics(list(xs))
    m["bnd"], m["inn"], m["top"], m["inside"] = (m["boundary"], m["within"],
            m["top10"], m["within"])
    return m

def score(m):
    s=0
    s+=abs(m["types"]-REF["types"])/REF["types"]
    s+=abs(m["hapax"]-REF["hapax"])/REF["hapax"]
    s+=abs(m["length"]-REF["length"])/REF["length"]
    s+=abs(m["succ"]-REF["succ"])/REF["succ"]
    s+=abs(m["top"]-REF["top10"])/REF["top10"]
    s+=abs(m["boundary"]-REF["boundary"])/REF["boundary"]
    return s

best=[]
for n in (120,180,240):
    pool=make_pool(n,1)
    for alloc in ("uniform","inv","tail"):
        for H in (4,6,8,10):
            for wl in ((1,2),(1,1),(1,3)):
                T=make_table(pool,alloc,H,2)
                L=encode(src,T,wl,3)
                lines=[L[i:i+8] for i in range(0,len(L),8)]
                m=metrics_of_lines(lines); m["cfg"]=f"n{n}/{alloc}/H{H}/{wl}"
                best.append((score(m),m))
best.sort(key=lambda x:x[0])
for s,m in best[:8]:
    print("%.3f  %-22s типов %5d гапакс %3.0f%% длина %4.2f продолж %4.2f топ10 %3.0f%% стык %+.3f внутр %.2f"%(
        s,m["cfg"],m["types"],m["hapax"],m["length"],m["succ"],m["top"],m["boundary"],m["inside"]))
