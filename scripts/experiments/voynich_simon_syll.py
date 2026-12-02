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
import re,json,collections,random,math,importlib.util
spec=importlib.util.spec_from_file_location("s", _repo("voynich_syllables.py")); S=importlib.util.module_from_spec(spec); spec.loader.exec_module(S)
def sy(w): return S.syllabify(w)
names=set()
for line in open("data/simon_names.tsv",encoding="utf-8"):
    p=line.rstrip("\n").split("\t")
    if len(p)<2 or p[0]=="modern": continue
    n=re.sub(r"[^a-z]","",p[1].lower())
    if 3<=len(n)<=14: names.add(n)
name_syl=collections.Counter(s for n in names for s in sy(n))
print("имён:",len(names),"| слогов в именах:",len(name_syl))
recs=[json.loads(l) for l in open("data/eva_lines.jsonl")]
lab=[w for r in recs if r.get("line_type")=="label" for w in re.split(r"[.,\s<>]+",(r.get("text_clean") or "").lower()) if w]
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
    s=score(m); T=2.0*(0.01/2.0)**(it/800)
    if s>=cur or random.random()<math.exp((s-cur)/max(T,1e-9)):
        mp,cur=m,s
        if s>bs: bs,cur=s,s; best=dict(m)
print("отжиг: лучший вес %.1f"%bs)
hits=[(w,decode(w,best),f) for w,f in freq.items() if decode(w,best) in names]
print("попаданий типов:",len(hits),"токенов:",sum(f for _,_,f in hits),"из",sum(freq.values()))
for h in hits[:15]: print("  ",h)
