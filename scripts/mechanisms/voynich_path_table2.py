#!/usr/bin/env python3
# --- path bootstrap: скрипты переехали в scripts/, общие модули в scripts/lib ---
import os as _os, sys as _sys
def _repo(name):
    import os as _o
    here = _o.path.dirname(_o.path.abspath(__file__))
    for d in ("lib", "mechanisms", "analysis", "experiments", "corpora"):
        q = _o.path.join(here, "..", d, name)
        if _o.path.exists(q): return q
    return name
_sys.path.insert(0, _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "..", "lib"))
"""Таблица путей с ветвлением: у ячейки 2-3 стрелки, вход в случайный столбец."""
import random, collections, math, statistics as st, importlib.util
spec=importlib.util.spec_from_file_location("w", _repo("voynich_wheel_final.py"))
w=importlib.util.module_from_spec(spec); spec.loader.exec_module(w)
ONS=["","qo","o","y","ai","ot","ok","ol","ch","sh","d","s","t"]
VOW=["e","o","a","i"]
COD=["","l","n","r","y","dy","s","m"]
R=random.Random(13)
POOL=set()
while len(POOL)<156: POOL.add(R.choice(ONS)+R.choice(VOW)+R.choice(COD))
POOL=sorted(POOL); R.shuffle(POOL)
RC={"k":0,"t":1,"p":2,"l":3,"r":4,"m":5,"d":6,"s":7,"h":8,"n":9,"y":10,"e":11,"a":11,"o":11,"i":11}
ROWS=12; COLS=13
ARROWS=["→","↓","↗","↘","↑"]
def step(r,c,a):
    if a=="→": return r,(c+1)%COLS
    if a=="↓": return (r+1)%ROWS,c
    if a=="↗": return (r-1)%ROWS,(c+1)%COLS
    if a=="↘": return (r+1)%ROWS,(c+1)%COLS
    return (r-1)%ROWS,c
TABLE={}; OPTS={}
for r in range(ROWS):
    for c in range(COLS):
        i=r*COLS+c
        TABLE[(r,c)]=POOL[i%len(POOL)]
        OPTS[(r,c)]=[ARROWS[(i*3+k)%5] for k in range(3)]
def gen(nl=4100,seed=1,branch=3,startcol="rand",nsyl=(2,2,3)):
    R.seed(seed); lines=[]; last="a"
    for _ in range(nl):
        n=R.choice([4,5,6,7,7,8,8,9,9,10,11,12]); ws=[]
        for _ in range(n):
            r=RC.get(last,R.randrange(ROWS)); c=R.randrange(COLS) if startcol=="rand" else 0
            k=R.choice(nsyl); part=[]
            for _ in range(k):
                syl=TABLE[(r,c)]; part.append(syl); last=syl[-1]
                a=R.choice(OPTS[(r,c)][:branch]); r,c=step(r,c,a)
            ws.append("".join(part))
        lines.append(ws)
    return lines
w.report("РУКОПИСЬ", w.load_voynich())
for branch in (2,3):
    for sc in ("rand","zero"):
        L=gen(seed=2,branch=branch,startcol=sc)
        w.report("ветвь%d старт-%s"%(branch,sc), L)
