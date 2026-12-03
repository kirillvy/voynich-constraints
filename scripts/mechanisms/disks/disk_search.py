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
"""Поиск таблицы омофонов, при которой диск воспроизводит словарь рукописи."""
import random, collections, math, statistics as st, importlib.util, itertools
spec = importlib.util.spec_from_file_location("w", _repo("wheel_final.py"))
w = importlib.util.module_from_spec(spec); spec.loader.exec_module(w)

PRE=["","qo","o","y","ai","a","ot","ok","ol","ch","sh","d","s"]
CORE=["k","t","p","l","r","m","d","s","ch","sh","n","q","c"]
VOW=["e","o","a","i"]
SUF=["","y","l","n","r","dy","in"]
AL="abcdefghilmnopqrstuvx"
src=" ".join(l.strip() for l in open(corpus.path('pliny.txt'), errors='ignore') if l.strip())[:70000].lower()
FR=collections.Counter(c for c in src if c in AL); tot=sum(FR.values())

def make_pool(n, seed):
    R=random.Random(seed); s=set()
    while len(s)<n:
        s.add(R.choice(PRE)+R.choice(CORE)+R.choice(VOW)+R.choice(SUF))
    return sorted(s)

def make_table(pool, alloc, H, seed):
    R=random.Random(seed); T={}
    for i,c in enumerate(AL):
        fr=FR[c]/max(1,tot)
        if alloc=="uniform": h=H
        elif alloc=="inv":   h=max(2,min(16,round(H*(0.03/max(fr,1e-4)))))
        elif alloc=="tail":  h=max(2,min(16,round(1.2/max(fr,1e-4)**0.7)))
        h=min(h,len(pool))
        T[c]=R.sample(pool,h) if h<len(pool) else list(pool)
    return T

def encode(inp,T,wl,seed):
    R=random.Random(seed); out=[]; prev=""
    for word in inp.split():
        L=R.randint(*wl)
        ws=[]
        for c in [c for c in word if c in T][:L]:
            h=T[c]; k=R.randrange(len(h)); ws.append(h[k]); prev=c
        if ws: out.append("".join(ws))
    return out

def metrics(lines):
    toks=[x for l in lines for x in l]; c=collections.Counter(toks)
    cur=collections.Counter(); bi=collections.Counter()
    for s in ["".join(l) for l in lines]:
        for a,b in zip(s,s[1:]): cur[a]+=1; bi[(a,b)]+=1
    hs=[]
    for g,n in cur.items():
        if n<200: continue
        row=[q for (aa,bb),q in bi.items() if aa==g]; ss=sum(row)
        hs.append((n,-sum(q/ss*math.log2(q/ss) for q in row)))
    W=sum(n for n,h in hs); succ=sum(n*2**h for n,h in hs)/W
    tot_b=sum(bi.values()); top=sum(q for _,q in bi.most_common(10))/tot_b*100
    def mi_at(ia,ib):
        ps=[]
        for l in lines:
            for a,b in zip(l,l[1:]):
                try: ps.append((a[ia] if ia>=0 else a[len(a)+ia], b[ib] if ib>=0 else b[len(b)+ib]))
                except IndexError: pass
        if not ps: return 0
        n=len(ps); ax=collections.Counter(x for x,y in ps); by=collections.Counter(y for x,y in ps); ab=collections.Counter(ps)
        r=sum(q/n*math.log2(q*n/(ax[x]*by[y])) for (x,y),q in ab.items())
        xs=[x for x,y in ps]; ys=[y for x,y in ps]; nl=[]
        R2=random.Random(1)
        for _ in range(2):
            yy=ys[:]; R2.shuffle(yy); nl.append(sum(q/n*math.log2(q*n/(ax[x]*by[y])) for (x,y),q in collections.Counter(zip(xs,yy)).items()))
        return r-st.mean(nl)
    return dict(types=len(c), hapax=100*sum(1 for x,q in c.items() if q==1)/len(c),
                length=st.mean([len(x) for x in toks]), h2=None, succ=succ, top=top,
                boundary=mi_at(-1,0), inside=mi_at(0,0))

from canon import EVA as _C  # единственный источник (scripts/lib/canon.py)
REF = dict(types=_C['types'], hapax=_C['hapax'], length=_C['length'], succ=_C['succ'],
           top=_C['top10'], boundary=_C['boundary'], inside=_C['within'])
def score(m):
    s=0
    s+=abs(m["types"]-REF["types"])/REF["types"]
    s+=abs(m["hapax"]-REF["hapax"])/REF["hapax"]
    s+=abs(m["length"]-REF["length"])/REF["length"]
    s+=abs(m["succ"]-REF["succ"])/REF["succ"]
    s+=abs(m["top"]-REF["top"])/REF["top"]
    s+=abs(m["boundary"]-REF["boundary"])/REF["boundary"]
    return s

best=[]
for n in (120,180,240):
    pool=make_pool(n,1)
    for alloc in ("uniform","inv","tail"):
        for H in (4,6,8,10):
            for wl in ((1,2),(1,1),(1,3)):
                T=make_table(pool,alloc,H,2)
                L=encode(src,T,wl,3)
                lines=[L[i:i+8] for i in range(0,len(L),8)]
                m=metrics(lines); m["cfg"]=f"n{n}/{alloc}/H{H}/{wl}"
                best.append((score(m),m))
best.sort(key=lambda x:x[0])
for s,m in best[:8]:
    print("%.3f  %-22s типов %5d гапакс %3.0f%% длина %4.2f продолж %4.2f топ10 %3.0f%% стык %+.3f внутр %.2f"%(
        s,m["cfg"],m["types"],m["hapax"],m["length"],m["succ"],m["top"],m["boundary"],m["inside"]))
