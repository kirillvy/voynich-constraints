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
"""Генератор по разделам: у каждого раздела свои список слов и табличка переходов.
Проверяем, воспроизводится ли привязка лексики к разделу (U(section|stem)=0.276)."""
import json, re, random, math, collections, statistics as st

def clean(t):
    t=re.sub(r"<[^>]*>","",t); t=re.sub(r"\[[^\]]*\]","",t)
    t=t.replace(",",".").replace(";",".").replace("?",".")
    return [x.lower() for x in re.sub(r"[^a-zA-Z.]",".",t).split(".") if x]

recs=[json.loads(l) for l in open(corpus.path('eva_lines.jsonl'))]
recs=[r for r in recs if r.get('line_type')=='paragraph']
BY=collections.defaultdict(list)
for r in recs:
    l=[x for x in clean(r.get('text_clean') or '') if x]
    if len(l)>=2: BY[r.get('section')].append(l)

def entropy(c):
    n=sum(c.values())
    return -sum(q/n*math.log2(q/n) for q in c.values() if q)
def cond_entropy(pairs):
    by=collections.defaultdict(collections.Counter)
    for a,b in pairs: by[a][b]+=1
    n=len(pairs)
    return sum(sum(v.values())/n*entropy(v) for v in by.values()), len(by)

def stats(lines):
    V=[x for l in lines for x in l]; N=len(V)
    c=collections.Counter(V)
    lens=[len(x) for x in V]
    # стык и внутри
    bp=[(a[-1],b[0]) for l in lines for a,b in zip(l,l[1:])]
    ip=[(a[i],a[i+1]) for l in lines for a in l for i in range(len(a)-1)]
    def mi(pairs):
        if not pairs: return 0.0
        joint=collections.Counter(pairs); A=collections.Counter(a for a,_ in pairs); B=collections.Counter(b for _,b in pairs); n=len(pairs)
        return sum(q/n*math.log2(q*n/(A[a]*B[b])) for (a,b),q in joint.items())
    return dict(N=N,V=len(c),hap=100*sum(1 for x in set(V) if c[x]==1)/max(1,len(c)),
                ml=st.mean(lens), h2=(cond_entropy([(a[i],a[i+1]) for a in V for i in range(len(a)-1)])[0]),
                succ=2**cond_entropy([(a[i],a[i+1]) for a in V for i in range(len(a)-1)])[0],
                top10=100*sum(q for _,q in c.most_common(10))/max(1,N),
                bmi=mi(bp), imi=mi(ip))

def build(lines):
    c=collections.Counter(x for l in lines for x in l)
    tr=collections.defaultdict(collections.Counter)
    for l in lines:
        for a,b in zip(l,l[1:]): tr[a[-1]][b[0]]+=1
    tr={k:{y:q/sum(v.values()) for y,q in v.items()} for k,v in tr.items()}
    LEN=[len(l) for l in lines]
    return c,tr,LEN

def gen(lines, seed, nlines=None):
    R=random.Random(seed); c,tr,LEN=build(lines)
    byfirst=collections.defaultdict(list)
    for w in c: byfirst[w[0]].append(w)
    queue=[w for w,q in c.items() for _ in range(q)]; R.shuffle(queue)
    out=[]; prev="a"
    nlines=nlines or len(lines)
    while len(out)<nlines:
        n=R.choice(LEN); ws=[]
        for _ in range(n):
            d=tr.get(prev); ch=None
            if d:
                r=R.random(); acc=0
                for y,p in d.items():
                    acc+=p
                    if r<=acc: ch=y; break
            if ch is None: ch=R.choice(list(byfirst))
            for i,wd in enumerate(queue):
                if wd[0]==ch: ws.append(wd); queue.pop(i); prev=wd[-1]; break
            else:
                wd=R.choice(byfirst[ch]); ws.append(wd); prev=wd[-1]
        out.append(ws)
    return out

SECT=["herbal","pharmaceutical","biological","stars","text_only","cosmological"]
print("%-14s %5s %6s %5s %5s %6s %6s | %6s %6s"%("раздел","N","типы","гап%","длин","прод","стык","типыг","стыкг"))
for s in SECT:
    lines=BY[s]; g=gen(lines,1)
    a=stats(lines); b=stats(g)
    print("%-14s %5d %6d %5.0f %5.2f %5.1f %6.3f | %6d %6.3f"%(s,a['N'],a['V'],a['hap'],a['ml'],a['succ'],a['bmi'],b['V'],b['bmi']))
