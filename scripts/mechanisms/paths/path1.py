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
"""Колесо с таблицей путей: ячейки с жёсткими стрелками, слово = путь по таблице."""
import random, collections, math, statistics as st, importlib.util
spec=importlib.util.spec_from_file_location("w", _repo("wheel_final.py"))
w=importlib.util.module_from_spec(spec); spec.loader.exec_module(w)

ONS=["","qo","o","y","ai","ot","ok","ol","ch","sh","d","s","t"]
VOW=["e","o","a","i"]
COD=["","l","n","r","y","dy","s","m"]
R=random.Random(13)
POOL=set()
while len(POOL)<156: POOL.add(R.choice(ONS)+R.choice(VOW)+R.choice(COD))
POOL=sorted(POOL)
R.shuffle(POOL)

RC={"k":0,"t":1,"p":2,"l":3,"r":4,"m":5,"d":6,"s":7,"h":8,"n":9,"y":10,"e":11,"a":11,"o":11,"i":11}
ROWS=12; COLS=13
ARROWS=["→","↓","↗","↘","↑"]
def step(r,c,a):
    if a=="→": return r,(c+1)%COLS
    if a=="↓": return (r+1)%ROWS,c
    if a=="↗": return (r-1)%ROWS,(c+1)%COLS
    if a=="↘": return (r+1)%ROWS,(c+1)%COLS
    return (r-1)%ROWS,c
TABLE={}
for r in range(ROWS):
    for c in range(COLS):
        i=r*COLS+c
        TABLE[(r,c)]=(POOL[i%len(POOL)], ARROWS[(i*7+3)%5])

def gen_line(nwords, last):
    out=[]
    for _ in range(nwords):
        r=RC.get(last, R.randrange(ROWS)); c=0
        w=[]
        nsyl = 2 if R.random()<0.80 else (3 if R.random()<0.7 else 1)
        for _ in range(nsyl):
            syl,a=TABLE[(r,c)]; w.append(syl); last=syl[-1]
            r,c=step(r,c,a)
        out.append("".join(w))
    return out
def gen(nl=4100,seed=1):
    R.seed(seed); lines=[]; last="a"
    for _ in range(nl):
        n=R.choice([4,5,6,7,7,8,8,9,9,10,11,12])
        ws=gen_line(n,last); last=ws[-1][-1]; lines.append(ws)
    return lines

def show_table():
    print("   ТАБЛИЦА ПУТЕЙ  (строка = последняя буква предыдущего слога, столбец = позиция; стрелка = куда идти)")
    hdr="        "+"".join("%-6d"%c for c in range(COLS))
    print(hdr)
    for r in range(ROWS):
        cells=[]
        for c in range(COLS):
            syl,a=TABLE[(r,c)]
            cells.append("%-5s%s"%(syl[:5],a))
        print("  р%-2d  "%r+" ".join(cells))
show_table()
print()
w.report("РУКОПИСЬ", w.load_voynich())
for seed in (1,2,3):
    L=gen(seed=seed); w.report("путь %d"%seed, L)
