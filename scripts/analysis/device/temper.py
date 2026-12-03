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
"""Темперированная таблица переходов: маргинал держим, силу связи крутим.
w(ch|prev) ∝ marg(ch) * (p(ch|prev)/marg(ch))**beta
beta=1 -> исходная таблица, beta=0 -> независимые начала (MI=0)."""
import json,re,collections,random,importlib.util,math
def load(n,p):
    s=importlib.util.spec_from_file_location(n, _repo(p)); m=importlib.util.module_from_spec(s); s.loader.exec_module(m); return m
w=load("w","wheel_final.py"); C=load("c","metrics.py"); D=load("d","device.py")
recs=[json.loads(l) for l in open(corpus.path('eva_lines.jsonl'))]
def cleanv(t):
    t=re.sub(r"<[^>]*>","",t); t=re.sub(r"\[[^\]]*\]","",t)
    t=t.replace(",",".").replace(";",".").replace("?",".")
    return [x.lower() for x in re.sub(r"[^a-zA-Z.]",".",t).split(".") if x]
LINES=[[x for x in cleanv(r.get('text_clean') or '') if x] for r in recs if r.get('line_type')=='paragraph']
FIRST=collections.Counter(l[0][0] for l in LINES if l)
marg={k:v/sum(FIRST.values()) for k,v in FIRST.items()}
TR=collections.defaultdict(collections.Counter)
for l in LINES:
    for a,b in zip(l,l[1:]): TR[a[-1]][b[0]]+=1
TR={k:{y:q/sum(v.values()) for y,q in v.items()} for k,v in TR.items()}
LEN=[len(l) for l in LINES]
LEX=[(r["word"],int(r["count"])) for r in D.load("device/lexicon.tsv")]
LEX.sort(key=lambda x:-x[1])
C_CLOSED=100; RETURN=0.30
def gen(beta,seed=1,nlines=4100):
    R=random.Random(seed)
    closed=[x for x,q in LEX[:C_CLOSED]]
    byf_open=collections.defaultdict(list)
    for x,q in LEX[C_CLOSED:]: byf_open[x[0]].append(x)
    R.shuffle(list(byf_open.values()))
    cw=dict(LEX)
    letters=list(marg)
    def choose(prev):
        d=TR.get(prev,{})
        if not d: return R.choices(letters,weights=[marg[k] for k in letters])[0]
        ws=[]
        for ch in letters:
            p=d.get(ch,0.0)
            if p<=0: ws.append(0.0); continue
            ws.append(marg[ch]*((p/marg[ch])**beta))
        s=sum(ws)
        if s<=0: return R.choices(letters,weights=[marg[k] for k in letters])[0]
        return R.choices(letters,weights=ws)[0]
    out=[]; prev="a"
    for _ in range(nlines):
        n=R.choice(LEN); ws=[]
        for _ in range(n):
            ch=choose(prev)
            pool=[x for x in closed if x[0]==ch]
            if pool and R.random()<0.55:
                wd=R.choices(pool,weights=[cw[x] for x in pool])[0]
            else:
                av=byf_open.get(ch,[])
                if av:
                    wd=av.pop()
                    if R.random()<RETURN: byf_open[ch].append(wd)
                else: wd=R.choice(pool or closed)
            ws.append(wd); prev=wd[-1]
        out.append(ws)
    return out
if __name__=="__main__":
    print("рукопись    типы 7045 гапакс 68.0% длина 4.98 продолж 12.78 топ10 35.6% внутри 1.667 стык 0.171")
    for beta in (0.2,0.35,0.5,0.7,0.85,1.0):
        L=gen(beta); flat=[w for l in L for w in l]; m=C.metrics(flat)
        print("beta=%.2f   типы %d гапакс %.1f%% длина %.2f продолж %.2f топ10 %.1f%% внутри %.3f стык %.3f"%(beta,m['types'],m['hapax'],m['length'],m['succ'],m['top10'],m['within'],m['boundary']))
