import collections
import json
import math
import random
import re

from scripts.lib.out import corpus
from scripts.lib.text import syllables as S
from scripts.lib.text.regexes import (  # именованные регулярки# именованные регулярки
    NOT_LOWER,
    PUNCT_SPACE_TAGS,
)


def sy(w): return S.syllabify(w)
names=set()
for line in open(corpus.path(corpus.SIMON_NAMES),encoding="utf-8"):
    p=line.rstrip("\n").split("\t")
    if len(p)<2 or p[0]=="modern": continue
    n=NOT_LOWER.sub("",p[1].lower())
    if 3<=len(n)<=14: names.add(n)
name_syl=collections.Counter(s for n in names for s in sy(n))
print("имён:",len(names),"| слогов в именах:",len(name_syl))
recs=[json.loads(l) for l in open(corpus.path(corpus.EVA_LINES))]
lab=[w for r in recs if r.get("line_type")=="label" for w in re.split(PUNCT_SPACE_TAGS,(r.get("text_clean") or "").lower()) if w]
freq=collections.Counter(w for w in lab if w and len(w)>=2)
code=collections.Counter(s for w in freq for s in sy(w))
print("подписей:",len(freq),"| слогов в подписях:",len(code))
inv=list(name_syl)
random.seed(3)
def decode(w,mp): return "".join(mp.get(s,"?") for s in sy(w))
def score(mp):
    t=0.0
    for w,f in freq.items():
        d=decode(w,mp)
        if d in names: t+=f
    return t
mp={c:random.choice(inv) for c in code}
base=[score({c:random.choice(inv) for c in code}) for _ in range(30)]
print("случайные: среднее %.1f, максимум %d"%(sum(base)/len(base),max(base)))
cur=score(mp); best=dict(mp); bs=cur
codes=list(code)
for it in range(800):
    m=dict(mp); c=random.choice(codes); m[c]=random.choice(inv)
    s=score(m); temp=2.0*(0.01/2.0)**(it/800)
    if s>=cur or random.random()<math.exp((s-cur)/max(temp,1e-9)):
        mp,cur=m,s
        if s>bs: bs,cur=s,s; best=dict(m)
print(f"отжиг: лучший вес {bs:.1f}")
hits=[(w,decode(w,best),f) for w,f in freq.items() if decode(w,best) in names]
print("попаданий типов:",len(hits),"токенов:",sum(f for _,_,f in hits),"из",sum(freq.values()))
for h in hits[:15]: print("  ",h)
