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
"""Таблица путей v3: явные адреса переходов (12x12, по 7 путей из ячейки)."""
import random, collections, math, statistics as st, importlib.util
spec=importlib.util.spec_from_file_location("w", _repo("wheel_final.py"))
w=importlib.util.module_from_spec(spec); spec.loader.exec_module(w)
SYL=["qo","ok","ol","ot","ai","ch","sh","dy","ke","ko","ka","ki","te","to","ta","ti",
     "le","lo","la","li","re","ro","ra","ri","me","mo","ma","mi","de","do","da","di",
     "se","so","sa","si","ne","no","na","ni","pe","po","pa","pi","ed","od","ad","id",
     "ee","oo","aa","al","ar","or","an","in","en","on","ey","ay","oy","el","il","yl",
     "he","ha","ho","hi","qe","qy","qe","ok","ot","ol","doch","chor","sor","dol"]
R0=random.Random(4); SYL=sorted(set(SYL)); R0.shuffle(SYL)
RC={"k":0,"t":1,"p":2,"l":3,"r":4,"m":5,"d":6,"s":7,"h":8,"n":9,"y":10,"e":11,"a":11,"o":11,"i":11}
NR=12; NC=12; K=7
def build(seed=1):
    R=random.Random(seed); T={}
    for r in range(NR):
        for c in range(NC):
            i=r*NC+c
            T[(r,c)]=(SYL[i%len(SYL)], R.sample(range(NR),K))
    return T
def gen(T,nl=4100,seed=1,nsyl=(3,3,2)):
    R=random.Random(seed); lines=[]; last="a"
    for _ in range(nl):
        n=R.choice([4,5,6,7,7,8,8,9,9,10,11,12]); ws=[]
        for _ in range(n):
            r=RC.get(last,R.randrange(NR)); c=R.randrange(NC)
            part=[]
            for _ in range(R.choice(nsyl)):
                syl,tg=T[(r,c)]; part.append(syl); last=syl[-1]
                r=R.choice(tg); c=(c+1)%NC
            ws.append("".join(part))
        lines.append(ws)
    return lines
def show(T):
    print("     "+"".join("%-10d"%c for c in range(NC)))
    for r in range(NR):
        row=[]
        for c in range(NC):
            syl,tg=T[(r,c)]
            row.append("%-4s>%s"%(syl,".".join(str(x) for x in tg[:3])))
        print("р%-2d  "%r+"".join(row))
if __name__=="__main__":
    w.report("РУКОПИСЬ", w.load_voynich())
    for K2 in (5,7,9):
        for ns in ((3,3,2),(3,4,2)):
            T=build()
            T={k:(s,[x%NR for x in t[:K2]]) for k,(s,t) in T.items()}
            L=gen(T,seed=1,nsyl=ns)
            w.report("N=%d K=%d слог%s"%(len(T),K2,ns), L)
