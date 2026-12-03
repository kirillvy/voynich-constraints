#!/usr/bin/env python3
"""Таблица путей v2: короткие слоги (1-2 знака), ветвление, вход по последней букве."""
import random, collections, math, statistics as st, importlib.util, sys
import inventory as _inv  # единый инвентарь
from repo import find_file as _repo  # пути к файлам scripts/
import tables as T  # эталон и таблицы
spec=importlib.util.spec_from_file_location("w", _repo("wheel_final.py"))
w=importlib.util.module_from_spec(spec); spec.loader.exec_module(w)

SYL = _inv.SYL_PATH
R0=random.Random(4); SYL=sorted(set(SYL)); R0.shuffle(SYL)
RC = _inv.RC
AR = _inv.ARROWS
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
