import collections
import json
import math
import random
import re
import sys

from scripts.lib.out import corpus
from scripts.lib.text import inventory as I
from scripts.lib.text.regexes import (  # именованные регулярки
    NOT_LOWER,
    PUNCT_SPACE_TAGS,
)

names=set()
for line in open(corpus.path(corpus.SIMON_NAMES),encoding="utf-8"):
    p=line.rstrip("\n").split("\t")
    if len(p)<2 or p[0]=="modern": continue
    n=NOT_LOWER.sub("",p[1].lower())
    if 4<=len(n)<=14: names.add(n)
recs=[json.loads(l) for l in open(corpus.path(corpus.EVA_LINES))]
lab=[w for r in recs if r.get("line_type")=="label" for w in re.split(PUNCT_SPACE_TAGS,(r.get("text_clean") or "").lower()) if w]
freq=collections.Counter(w for w in lab if len(w)>=4)
letters=sorted({c for w in freq for c in w}); alpha=I.LETTERS
by_len=collections.defaultdict(list)
for n in names: by_len[len(n)].append(n)
def d1(a,b):
    if abs(len(a)-len(b))>1: return 9
    if len(a)==len(b): return sum(1 for x,y in zip(a,b) if x!=y)
    s,lg=(a,b) if len(a)<len(b) else (b,a); i=j=g=0
    while i<len(s) and j<len(lg):
        if s[i]==lg[j]: i+=1;j+=1
        else:
            g+=1;j+=1
            if g>1: return 9
    return g+(len(lg)-j)
def sc(mp):
    t=0.0
    for w,f in freq.items():
        d="".join(mp.get(c,"") for c in w)
        if not d: continue
        best=0.0
        if d in names: best=3.0
        else:
            for L in (len(d)-1,len(d),len(d)+1):
                for n in by_len.get(L,()):
                    x=d1(d,n)
                    if x==0: best=3.0; break
                    if x==1: best=max(best,1.5)
        t+=f*best
    return t
seed=int(sys.argv[1]) if len(sys.argv)>1 else 1
iters=int(sys.argv[2]) if len(sys.argv)>2 else 1500
random.seed(seed)
mp={c:random.choice(alpha) for c in letters}
cur=sc(mp); best=dict(mp); bs=cur
for it in range(iters):
    m=dict(mp); c=random.choice(letters); m[c]=random.choice(alpha)
    s=sc(m); temp=3.0*(0.02/3.0)**(it/iters)
    if s>=cur or random.random()<math.exp((s-cur)/max(temp,1e-9)):
        mp,cur=m,s
        if s>bs: bs,best=s,dict(m)
print("seed",seed,f"лучший вес {bs:.2f}")
print(" ".join(f"{k}->{v}" for k,v in sorted(best.items())))
exact=0
for w,f in freq.items():
    d="".join(best.get(c,"") for c in w)
    if d in names: exact+=f
print("точных попаданий: %d токенов из %d"%(exact,sum(freq.values())))
