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
"""Диск с неравномерной раздачей омофонов: подбор таблицы под словарь рукописи."""
import random, sys, collections, importlib.util
import inventory as _inv  # единый инвентарь слогов
spec = importlib.util.spec_from_file_location("w", _repo("wheel_final.py"))
w = importlib.util.module_from_spec(spec); spec.loader.exec_module(w)

PRE=["","qo","o","y","ai","a","ot","ok","ol","ch","sh","d","s"]
CORE=["k","t","p","l","r","m","d","s","ch","sh","n","q","c"]
VOW = _inv.VOW
SUF=["","dy","edy","aiin","iin","ol","or","ar","al","y","am","ey","l","n","s"]
rnd = random.Random(5)
pool = set()
while len(pool) < 260:
    pool.add(rnd.choice(PRE)+rnd.choice(CORE)+rnd.choice(VOW)+rnd.choice(SUF))
pool = sorted(pool)
rnd.shuffle(pool)
AL = "abcdefghilmnopqrstuvx"

FR={c:0 for c in AL}
txt = " ".join(l.strip() for l in open(corpus.path('pliny.txt'), errors='ignore') if l.strip())[:80000].lower()
for c in txt:
    if c in FR: FR[c]+=1
tot=sum(FR.values())

def table(kind, H=6):
    """kind: uniform | freq | tail"""
    T={}
    if kind=="uniform":
        for i,c in enumerate(AL): T[c]=[pool[(i*H+j)%len(pool)] for j in range(H)]
    elif kind=="freq":
        # частым буквам больше ячеек (как в реальной таблице)
        for i,c in enumerate(AL):
            h=max(2, round(H*(FR[c]/tot)/ (0.06/H*0.06) )) if tot else H
            h=min(len(pool), max(2,h))
            T[c]=[pool[(i*4+j)%len(pool)] for j in range(h)]
    elif kind=="tail":
        # частые буквы — мало ячеек, редкие — много (чтобы редкие давали хвост)
        for i,c in enumerate(AL):
            fr=FR[c]/max(1,tot)
            h=max(2, min(14, round(1.0/max(fr,1e-4))))
            T[c]=[pool[(i*7+j*3)%len(pool)] for j in range(h)]
    return T

def encode(src, T, rule="random", wl=(1,2), seed=3):
    R=random.Random(seed); out=[]; prev=""
    for word in src.split():
        L=R.randint(*wl); letters=[c for c in word if c in T][:L]
        ws=[]
        for c in letters:
            h=T[c]
            if rule=="cycle": k=0
            elif rule=="random": k=R.randrange(len(h))
            elif rule=="zipf": k=min(len(h)-1,int(R.expovariate(1.0)))
            elif rule=="context": k=(ord(prev)+ord(c))%len(h) if prev else R.randrange(len(h))
            ws.append(h[k]); prev=c
        if ws: out.append("".join(ws))
    return out

def lines_of(words,k=8):
    return [words[i:i+k] for i in range(0,len(words),k)]

if __name__=="__main__":
    words_src=txt
    print("Плиний: %d символов, словарь %d типов"%(len(words_src),len(set(words_src.split()))))
    w.report("РУКОПИСЬ", w.load_voynich())
    for kind in ("uniform","freq","tail"):
        for rule in ("random","zipf","context"):
            T=table(kind,6)
            words=encode(words_src,T,rule=rule)
            w.report("%s/%s"%(kind,rule), lines_of(words))
