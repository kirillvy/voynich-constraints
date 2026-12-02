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
import re,json,collections,random,math,sys
names=set()
for line in open(corpus.path("simon_names.tsv"),encoding="utf-8"):
    p=line.rstrip("\n").split("\t")
    if len(p)<2 or p[0]=="modern": continue
    n=re.sub(r"[^a-z]","",p[1].lower())
    if 4<=len(n)<=14: names.add(n)
recs=[json.loads(l) for l in open(corpus.path("eva_lines.jsonl"))]
lab=[w for r in recs if r.get("line_type")=="label" for w in re.split(r"[.,\s<>]+",(r.get("text_clean") or "").lower()) if w]
freq=collections.Counter(w for w in lab if len(w)>=4)
letters=sorted({c for w in freq for c in w}); alpha="abcdefghijklmnopqrstuvwxyz"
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
    s=sc(m); T=3.0*(0.02/3.0)**(it/iters)
    if s>=cur or random.random()<math.exp((s-cur)/max(T,1e-9)):
        mp,cur=m,s
        if s>bs: bs,best=s,dict(m)
print("seed",seed,"лучший вес %.2f"%bs)
print(" ".join("%s->%s"%(k,v) for k,v in sorted(best.items())))
exact=0
for w,f in freq.items():
    d="".join(best.get(c,"") for c in w)
    if d in names: exact+=f
print("точных попаданий: %d токенов из %d"%(exact,sum(freq.values())))
