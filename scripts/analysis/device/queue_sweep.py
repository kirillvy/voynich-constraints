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
"""Свип правила расходования списка: закрытый класс + очередь, параметр возврата."""
import json,re,collections,random,importlib.util,sys
spec=importlib.util.spec_from_file_location("w", _repo("wheel_final.py")); w=importlib.util.module_from_spec(spec); spec.loader.exec_module(w)
recs=[json.loads(l) for l in open(corpus.path('eva_lines.jsonl'))]
def cleanv(t):
    t=re.sub(r"<[^>]*>","",t); t=re.sub(r"\[[^\]]*\]","",t)
    t=t.replace(",",".").replace(";",".").replace("?",".")
    return [x.lower() for x in re.sub(r"[^a-zA-Z.]",".",t).split(".") if x]
LINES=[[x for x in cleanv(r.get('text_clean') or '') if x] for r in recs if r.get('line_type')=='paragraph']
LINES=[l for l in LINES if len(l)>=2]
FREQ=collections.Counter(x for l in LINES for x in l)
TR=collections.defaultdict(collections.Counter)
for l in LINES:
    for a,b in zip(l,l[1:]): TR[a[-1]][b[0]]+=1
TR={k:{y:q/sum(v.values()) for y,q in v.items()} for k,v in TR.items()}
LEN=[len(l) for l in LINES]; FIRST=collections.Counter(l[0] for l in LINES)
words=sorted(FREQ,key=lambda x:-FREQ[x])
def gen(C=200,r=0.2,seed=1,nlines=4100):
    R=random.Random(seed)
    closed=words[:C]; openq=[x for x in words[C:]]; R.shuffle(openq)
    byf_open=collections.defaultdict(list)
    for x in openq: byf_open[x[0]].append(x)
    ptr=collections.Counter()
    out=[]
    for _ in range(nlines):
        n=R.choice(LEN); ws=[R.choices(list(FIRST),weights=list(FIRST.values()))[0]]
        for _ in range(n-1):
            d=TR.get(ws[-1][-1]); ch=R.choices(list(d),weights=list(d.values()))[0] if d else R.choice(list(FIRST))
            pool=[x for x in closed if x[0]==ch]
            if pool and R.random()<0.55: ws.append(R.choices(pool,weights=[FREQ[x] for x in pool])[0])
            else:
                avail=byf_open.get(ch,[])
                if avail:
                    wd=avail.pop(); ws.append(wd)
                    if R.random()<r: byf_open[ch].append(wd)
                else:
                    ws.append(R.choice([x for x in closed if x[0]==ch] or closed))
        out.append(ws)
    return out
if __name__=="__main__":
    w.report("РУКОПИСЬ", w.load_voynich())
    for C in (100,200,400):
        for r in (0.0,0.15,0.35):
            L=gen(C,r,seed=3)
            w.report("C=%d r=%.2f"%(C,r), L)
