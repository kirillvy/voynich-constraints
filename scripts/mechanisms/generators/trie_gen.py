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
from canon import MAP  # noqa: F401  (единственный источник)
from target import to_glyphs  # noqa: F401
import corpus
"""Генератор-дерево: слово — путь по префиксному дереву рукописи (глифы ZL).
Корень берётся таблицей стыка (шум eps), дальше ветви выбираются по весам,
остановка — по доле токенов, кончающихся в узле."""
import json,re,collections,random,importlib.util
def load(n,p):
    s=importlib.util.spec_from_file_location(n, _repo(p)); m=importlib.util.module_from_spec(s); s.loader.exec_module(m); return m
C=load("c","metrics.py"); D=load("d","device.py")
def glyphs(t):
    t=t.lower(); out=[]; i=0
    while i<len(t):
        for a,b in MAP:
            if t.startswith(a,i): out.append(b); i+=len(a); break
        else: out.append(t[i]); i+=1
    return out
recs=[json.loads(l) for l in open(corpus.path('eva_lines.jsonl'))]
def cleanv(t):
    t=re.sub(r"<[^>]*>","",t); t=re.sub(r"\[[^\]]*\]","",t)
    t=t.replace(",",".").replace(";",".").replace("?",".")
    return [x.lower() for x in re.sub(r"[^a-zA-Z.]",".",t).split(".") if x]
L=[[x for x in cleanv(r.get('text_clean') or '') if x] for r in recs if r.get('line_type')=='paragraph']
tok=[glyphs(w) for l in L for w in l]
CNT=collections.Counter(tuple(w) for w in tok)
class N:
    __slots__=("term","desc","kids")
    def __init__(self): self.term=0; self.desc=0; self.kids={}
ROOT=N()
for w,c in CNT.items():
    node=ROOT; node.desc+=c
    for g in w:
        node=node.kids.get(g)
        if node is None:
            node=N(); 
            # переустановить: нужно знать родителя
        node=node
# аккуратная сборка через рекурсивный проход
ROOT=N()
for w,c in CNT.items():
    node=ROOT
    for g in w:
        if g not in node.kids: node.kids[g]=N()
        node=node.kids[g]; node.desc+=c
    node.term+=c
TR=collections.defaultdict(dict)
for l in L:
    for a,b in zip(l,l[1:]): TR[a[-1]][b[0]]=TR[a[-1]].get(b[0],0)+1
TR={k:{y:q/sum(v.values()) for y,q in v.items()} for k,v in TR.items()}
LENL=[len(l) for l in L]
WLEN=[len(w) for w in tok]
def walk(R,first,target,alpha=1.0):
    for _ in range(8):
        node=ROOT; out=[]; g=first; dead=False
        while len(out)<target:
            if g not in node.kids: dead=True; break
            node=node.kids[g]; out.append(g)
            if len(out)>=target: break
            if not node.kids: dead=True; break
            labs=list(node.kids)
            wts=[max(1e-9,node.kids[k].desc)**alpha for k in labs]
            g=R.choices(labs,weights=wts)[0]
        if not dead: return out
    return out
def gen(seed=1,eps=0.0,nlines=4100,alpha=1.0):
    R=random.Random(seed); out=[]; prev="a"
    for _ in range(nlines):
        k=R.choice(LENL); ws=[]
        for _ in range(k):
            d=TR.get(prev)
            if d and R.random()>=eps:
                labs=list(d); wts=list(d.values()); ch=R.choices(labs,weights=wts)[0]
            else:
                ch=R.choice(list(ROOT.kids))
            w=walk(R,ch,R.choice(WLEN),alpha=alpha)
            if not w: w=[ch]
            ws.append("".join(w)); prev=w[-1]
        out.append(ws)
    return out
if __name__=="__main__":
    print("рукопись  типы 7045 гапакс 68.0% длина 4.98 h2 2.32 продолж 8.23 топ10 35.6% внутри 1.667 стык 0.171")
    for alpha in (0.0,0.3,0.5,0.7,1.0):
        Lg=gen(1,0.1,alpha=alpha); flat=[w for l in Lg for w in l]; m=C.metrics(flat)
        print("alpha=%.1f типы %d гапакс %.1f%% длина %.2f h2 %.3f продолж %.2f топ10 %.1f%% внутри %.3f стык %.3f"%(
            alpha,m['types'],m['hapax'],m['length'],m['h2'],m['succ'],m['top10'],m['within'],m['boundary']))
