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
"""Два компонента: маргинал начал из корпуса + слабый указатель (матрица стыка).

Матрица J(последний, первый) строится так, чтобы
  * строки = фактическое распределение последних глифов генератора,
  * столбцы = маргинал первых глифов корпуса,
  * MI ровно столько, сколько у рукописи (0.171).
Подбор — IPF по строкам/столбцам при фиксированной форме связи T (лог-шансы
таблицы переходов корпуса).
"""
import json,re,collections,random,math,importlib.util
import numpy as np
def load(n,p):
    s=importlib.util.spec_from_file_location(n, _repo(p)); m=importlib.util.module_from_spec(s); s.loader.exec_module(m); return m
C=load("c","metrics.py"); D=load("d","device.py")
recs=[json.loads(l) for l in open(corpus.path('eva_lines.jsonl'))]
def cleanv(t):
    t=re.sub(r"<[^>]*>","",t); t=re.sub(r"\[[^\]]*\]","",t)
    t=t.replace(",",".").replace(";",".").replace("?",".")
    return [x.lower() for x in re.sub(r"[^a-zA-Z.]",".",t).split(".") if x]
LINES=[[x for x in cleanv(r.get('text_clean') or '') if x] for r in recs if r.get('line_type')=='paragraph']
FIRST=collections.Counter(l[0][0] for l in LINES if l)
LAST=collections.Counter(l[-1][-1] for l in LINES if l)
BIG=collections.Counter((a[-1],b[0]) for l in LINES for a,b in zip(l,l[1:]))
G=string=sorted({g for w in FIRST for g in [w]}|{a for a,b in BIG}|{b for a,b in BIG})
G=sorted(set(G)|{a for a,b in BIG}|{b for a,b in BIG})
ix={g:i for i,g in enumerate(G)}; n=len(G)
marg=np.array([FIRST.get(g,0) for g in G],float); marg/=marg.sum()
rowt=np.array([LAST.get(g,0) for g in G],float); rowt/=rowt.sum()
Ptab=np.zeros((n,n))
for (a,b),q in BIG.items(): Ptab[ix[a],ix[b]]=q
Ptab=Ptab/np.maximum(Ptab.sum(1,keepdims=True),1e-12)
T=np.log((Ptab+1e-6)/(marg[None,:]+1e-9))
def ipf(theta,r,c,it=200):
    J=np.exp(theta*T)*np.outer(r,c)
    for _ in range(it):
        J*= (r/np.maximum(J.sum(1),1e-12))[:,None]
        J*= (c/np.maximum(J.sum(0),1e-12))[None,:]
    return J
def mi(J):
    P=J/J.sum(); pr=P.sum(1); pc=P.sum(0)
    return float(np.sum(P*np.log2(P/(pr[:,None]*pc[None,:]+1e-12)+1e-12)))
LEX=sorted([(r["word"],int(r["count"])) for r in D.load("device/lexicon.tsv")],key=lambda x:-x[1])
LENL=[int(r["words_per_line"]) for r in D.load("device/lengths.tsv") for _ in range(int(r["lines"]))]
def gen_from_choices(choices,seed=1,closed=100,ret=0.30):
    R=random.Random(seed)
    cl=[x for x,q in LEX[:closed]]; cw=dict(LEX)
    byf=collections.defaultdict(list)
    for x,q in LEX[closed:]: byf[x[0]].append(x)
    out=[]; prev="a"
    for _ in range(4100):
        k=R.choice(LENL); ws=[]
        for _ in range(k):
            for _try in range(20):
                ch=choices(prev)
                pool=[x for x in cl if x[0]==ch]
                av=byf.get(ch,[])
                if pool or av: break
            else:
                pool=[x for x in cl]; ch=R.choice(pool)[0]
            if pool and R.random()<0.55:
                wd=R.choices(pool,weights=[cw[x] for x in pool])[0]
            elif av:
                wd=av.pop()
                if R.random()<ret: byf[ch].append(wd)
            else:
                wd=R.choice(pool)
            ws.append(wd); prev=wd[-1]
        out.append(ws)
    return out
if __name__=="__main__":
    # фактическое распределение последних глифов генератора (eps=0)
    base=D.gen(1)
    lastc=collections.Counter(w[-1] for l in base for w in l); tot=sum(lastc.values())
    r=np.array([lastc.get(g,0)/tot for g in G],float)
    target_mi=0.171
    lo,hi=0.0,3.0
    for _ in range(40):
        mid=(lo+hi)/2; J=ipf(mid,r,marg)
        if mi(J)<target_mi: lo=mid
        else: hi=mid
    J=ipf((lo+hi)/2,r,marg)
    print("подобрано theta=%.3f, MI матрицы=%.3f"%( (lo+hi)/2, mi(J)))
    P=J/J.sum()
    rows={g:P[ix[g]] for g in G}
    def choices(prev):
        w=rows.get(prev)
        return G[int(np.random.choice(n,p=w/w.sum()))]
    for seed in (1,2):
        L=gen_from_choices(choices,seed)
        flat=[w for l in L for w in l]; m=C.metrics(flat)
        D.w.report("двухкомпонентное %d"%seed, L)
        m=C.metrics(flat)
        print("   C.metrics: типы %d гапакс %.1f%% длина %.2f h2 %.3f продолж %.2f топ10 %.1f%% внутри %.3f стык %.3f"%(m['types'],m['hapax'],m['length'],m['h2'],m['succ'],m['top10'],m['within'],m['boundary']))
