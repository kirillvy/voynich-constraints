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
"""Двухуровневое устройство: список слов (номенклатура) + табличка переходов на колене."""
import random, collections, math, statistics as st, importlib.util
import inventory as _inv  # единый инвентарь слогов
spec=importlib.util.spec_from_file_location("w", _repo("wheel_final.py"))
w=importlib.util.module_from_spec(spec); spec.loader.exec_module(w)

PRE=["","qo","o","y","ai","ot","ok","ol","ch","sh","d","s","a"]
CORE=["k","t","l","r","m","d","s","ch","sh","n","p"]
VOW = _inv.VOW
SUF=["","y","l","n","r","dy"]
def build_lexicon(n_lex=8000, seed=3):
    R=random.Random(seed); seen=set()
    while len(seen)<n_lex:
        L=max(3,min(12,int(R.gauss(5.0,1.8))))
        while True:
            w=""
            while len(w)<L: w+=R.choice(PRE)+R.choice(CORE)+R.choice(VOW)+R.choice(SUF)
            w=w[:L]
            if len(w)>=3: break
        seen.add(w)
    return sorted(seen)

# табличка переходов из рукописи: последняя буква -> первая буква следующего слова
def build_table():
    import re, json
    def cleanv(t):
        t=re.sub(r"<[^>]*>","",t); t=re.sub(r"\[[^\]]*\]","",t)
        t=t.replace(",",".").replace(";",".").replace("?",".")
        return [x.lower() for x in re.sub(r"[^a-zA-Z.]",".",t).split(".") if x]
    recs=[json.loads(l) for l in open(corpus.path('eva_lines.jsonl'))]
    recs=[r for r in recs if r.get('line_type')=='paragraph']
    lines=[[x for x in cleanv(r.get('text_clean') or '') if x] for r in recs]
    C=collections.Counter()
    for l in lines:
        for a,b in zip(l,l[1:]): C[(a[-1],b[0])]+=1
    lastchars=collections.Counter(a for (a,b),q in C.items() for _ in range(q))
    return C, lastchars

if __name__=="__main__":
    lex=build_lexicon()
    C,_=build_table()
    # группы по первой букве
    by_first=collections.defaultdict(list)
    for w_ in lex: by_first[w_[0]].append(w_)
    for k in by_first: by_first[k].sort()
    firsts=sorted(by_first)
    # матрица условных частот по первой букве
    M={}
    for a in set(x for x,y in C):
        tot=sum(q for (x,y),q in C.items() if x==a)
        M[a]={y:q/tot for (x,y),q in C.items() if x==a}
    def draw_next(prev, rank_pow=1.0):
        d=M.get(prev) or {f:1/len(firsts) for f in firsts}
        r=random.random(); acc=0
        for ch,p in d.items():
            acc+=p
            if r<=acc and ch in by_first: return ch
        return random.choice(firsts)
    def gen(nl=4100, seed=1):
        R=random.Random(seed); lines=[]; prev="a"
        for _ in range(nl):
            n=R.choice([4,5,6,7,7,8,8,9,9,10,11,12]); ws=[]
            for _ in range(n):
                ch=draw_next(prev)
                grp=by_first[ch]
                # выбор внутри группы: чем выше ранг, тем реже
                i=int(abs(R.gauss(0,0.55*len(grp))))%len(grp)
                wd=grp[i]; ws.append(wd); prev=wd[-1]
            lines.append(ws)
        return lines
    w.report("РУКОПИСЬ", w.load_voynich())
    for seed in (1,2):
        L=gen(seed=seed); w.report("два уровня %d"%seed, L)
