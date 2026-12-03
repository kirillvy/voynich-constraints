#!/usr/bin/env python3
"""Таблица путей v3: явные адреса переходов (12x12, по 7 путей из ячейки)."""
import random, collections, math, statistics as st, importlib.util
import inventory as _inv  # единый инвентарь
from repo import find_file as _repo  # пути к файлам scripts/
import tables as T  # эталон и таблицы
spec=importlib.util.spec_from_file_location("w", _repo("wheel_final.py"))
w=importlib.util.module_from_spec(spec); spec.loader.exec_module(w)
SYL = _inv.SYL_PATH
R0=random.Random(4); SYL=sorted(set(SYL)); R0.shuffle(SYL)
RC = _inv.RC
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
