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
"""Таблица путей v2: короткие слоги (1-2 знака), ветвление, вход по последней букве."""
import random, collections, math, statistics as st, importlib.util, sys
spec=importlib.util.spec_from_file_location("w", _repo("wheel_final.py"))
w=importlib.util.module_from_spec(spec); spec.loader.exec_module(w)

SYL=["qo","ok","ol","ot","ai","ch","sh","dy","ke","ko","ka","ki","te","to","ta","ti",
     "le","lo","la","li","re","ro","ra","ri","me","mo","ma","mi","de","do","da","di",
     "se","so","sa","si","ne","no","na","ni","pe","po","pa","pi","ed","od","ad","id",
     "ee","oo","aa","al","ar","or","an","in","en","on","ey","ay","oy","el","il","yl",
     "ke","ta","pa","da","sa","ka","te","pe","de","se","me","ne","le","re","he"]
R0=random.Random(4); SYL=sorted(set(SYL)); R0.shuffle(SYL)
RC={"k":0,"t":1,"p":2,"l":3,"r":4,"m":5,"d":6,"s":7,"h":8,"n":9,"y":10,"e":11,"a":11,"o":11,"i":11}
AR=["→","↓","↗","↘","↑"]
def step(r,c,a,nr,nc):
    if a=="→": return r,(c+1)%nc
    if a=="↓": return (r+1)%nr,c
    if a=="↗": return (r-1)%nr,(c+1)%nc
    if a=="↘": return (r+1)%nr,(c+1)%nc
    return (r-1)%nr,c
def build(nr,nc,seed=1):
    R=random.Random(seed); T={}
    for r in range(nr):
        for c in range(nc):
            i=r*nc+c; T[(r,c)]=(SYL[i%len(SYL)], [AR[(i*3+k)%5] for k in range(4)])
    return T
def gen(nl=4100,T=None,nr=12,nc=16,seed=1,nsyl=(3,3,2),branch=4):
    R=random.Random(seed); R0=random.Random(seed+1); lines=[]; last="a"
    for _ in range(nl):
        n=R.choice([4,5,6,7,7,8,8,9,9,10,11,12]); ws=[]
        for _ in range(n):
            r=RC.get(last,R.randrange(nr)); c=R.randrange(nc)
            part=[]
            for _ in range(R.choice(nsyl)):
                syl,ops=T[(r,c)]; part.append(syl); last=syl[-1]
                r,c=step(r,c,R.choice(ops[:branch]),nr,nc)
            ws.append("".join(part))
        lines.append(ws)
    return lines
def table_text(T,nr,nc):
    out=[]
    for r in range(nr):
        out.append("|".join("%-3s%s"%(T[(r,c)][0],T[(r,c)][1][0]) for c in range(nc)))
    return "\n".join(out)
if __name__=="__main__":
    w.report("РУКОПИСЬ", w.load_voynich())
    for nr,nc,br,ns in ((12,16,4,(3,3,2)),(12,20,6,(3,3,2)),(12,20,6,(2,3,3))):
        T=build(nr,nc); L=gen(T=T,nr=nr,nc=nc,seed=1,branch=br,nsyl=ns)
        w.report("сетка %dx%d ветвь%d слог%s"%(nr,nc,br,ns), L)
