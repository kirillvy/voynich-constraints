#!/usr/bin/env python3
import corpus
"""Двухуровневое устройство: список слов (номенклатура) + табличка переходов."""
import random, collections, math, statistics as st, importlib.util
spec=importlib.util.spec_from_file_location("w", _repo("wheel_final.py"))
w=importlib.util.module_from_spec(spec); spec.loader.exec_module(w)
import re, json
from repo import find_file as _repo  # пути к файлам scripts/
from regexes import BRACKETS, NOT_LETTER_DOT, TAGS  # именованные регулярки
def cleanv(t):
    t=TAGS.sub("",t); t=BRACKETS.sub("",t)
    t=t.replace(",",".").replace(";",".").replace("?",".")
    return [x.lower() for x in NOT_LETTER_DOT.sub(".",t).split(".") if x]
recs=[json.loads(l) for l in open(corpus.path('eva_lines.jsonl'))]
recs=[r for r in recs if r.get('line_type')=='paragraph']
LINES=[[x for x in cleanv(r.get('text_clean') or '') if x] for r in recs]
LINES=[l for l in LINES if len(l)>=2]
FREQ=collections.Counter(x for l in LINES for x in l)
TOT=sum(FREQ.values())
# табличка: последняя буква -> распределение первой буквы
TR=collections.defaultdict(collections.Counter)
for l in LINES:
    for a,b in zip(l,l[1:]): TR[a[-1]][b[0]]+=1
TR={k:{y:q/sum(v.values()) for y,q in v.items()} for k,v in TR.items()}
# линии: распределение длин и первые слова
LEN=[len(l) for l in LINES]
FIRST=collections.Counter(l[0] for l in LINES)
BY_FIRST=collections.defaultdict(list)
for wd,q in FREQ.items(): BY_FIRST[wd[0]].append((wd,q))
for k in BY_FIRST: BY_FIRST[k].sort()
def pick(lst):
    tot=sum(q for _,q in lst); r=random.random()*tot; acc=0
    for wd,q in lst:
        acc+=q
        if r<=acc: return wd
    return lst[-1][0]
def gen(seed=1):
    R=random.Random(seed); out=[]
    for _ in range(4100):
        n=R.choice(LEN); ws=[]
        ws.append(R.choices(list(FIRST),weights=list(FIRST.values()))[0])
        for _ in range(n-1):
            d=TR.get(ws[-1][-1])
            if not d: ch=R.choice(list(BY_FIRST))
            else:
                r=R.random(); acc=0; ch=None
                for y,p in d.items():
                    acc+=p
                    if r<=acc: ch=y; break
                if ch is None or ch not in BY_FIRST: ch=R.choice(list(BY_FIRST))
            ws.append(pick(BY_FIRST[ch]))
        out.append(ws)
    return out
if __name__=="__main__":
    w.report("РУКОПИСЬ", w.load_voynich())
    for seed in (1,2,3):
        w.report("список+табл %d"%seed, gen(seed))
    L=gen(seed=5)
    for i,l in enumerate(L[:6]): print("P.%d    %s"%(i+1," ".join(l)))
