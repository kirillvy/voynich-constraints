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
"""Попытка расшифровки краёв: первый/последний знак = позиции колёс (23/24)."""
import json, collections
def it_words(p):
    out=[]
    for w in open(p,encoding="utf-8").read().lower().split():
        w="".join(ch for ch in w if ch.isalpha())
        if len(w)>=3: out.append(w)
    return out
def ms_words():
    t=[]
    for line in open(corpus.path("eva_lines.jsonl"),encoding="utf-8"):
        d=json.loads(line)
        if d.get("line_type")!="paragraph": continue
        t += [w for w in d["text_clean"].replace("."," ").split() if w]
    return t
ms=ms_words(); it=it_words("data/cucina.txt")
def dist(seq):
    c=collections.Counter(seq); n=sum(c.values())
    return {k:v/n for k,v in c.items()}
mi=dist(w[0] for w in ms); me=dist(w[-1] for w in ms)
ii=dist(w[0] for w in it); ie=dist(w[-1] for w in it)
print("начал: рукопись %d, итал %d; концов: %d, %d"%(len(mi),len(ii),len(me),len(ie)))
# жадное сопоставление по рангу частоты
def rank_map(src,dst):
    a=sorted(src,key=lambda k:-src[k]); b=sorted(dst,key=lambda k:-dst[k])
    return dict(zip(a,b))
OI=rank_map(mi,ii); EQ=rank_map(me,ie)
def order_match(a,b):
    sa=sorted(a,key=lambda k:-a[k]); sb=sorted(b,key=lambda k:-b[k])
    n=min(len(sa),len(sb)); pos={k:i/n for i,k in enumerate(sb)}
    worse=0; tot=0
    for i,k in enumerate(sa[:n]):
        if pos[b[i]]<pos[a[k]]: pass
    return
# монотонность соответствия: сравнить ранги
def spearman(a,b,m):
    xs=[a[k] for k in m if k in a]; ys=[b[m[k]] for k in m if k in b.values()]
    return
print("\nподстановка по рангу (первые 8):")
print("  начало:", [(k,v) for k,v in sorted(OI.items(),key=lambda x:-mi[x[0]])[:8]])
print("  конец: ", [(k,v) for k,v in sorted(EQ.items(),key=lambda x:-me[x[0]])[:8]])
# качество: доля массы, приходящая на правильно упорядоченные пары
def concord(src,dst,m):
    a=[k for k in src if k in m]; a.sort(key=lambda k:-src[k])
    b=[m[k] for k in a]
    inv=sum(1 for i in range(len(b)) for j in range(i+1,len(b)) if dst.get(b[i],0)<dst.get(b[j],0))
    return 1-inv/(len(b)*(len(b)-1)/2)
print("\nсогласованность рангов (1.0 = идеально):")
print("  начало %.3f, конец %.3f"%(concord(mi,ii,OI),concord(me,ie,EQ)))
# совместное: пары (начало, конец) в итальянском против рукописи после подстановки
pairs_ms=collections.Counter((w[0],w[-1]) for w in ms)
pairs_it=collections.Counter((w[0],w[-1]) for w in it)
tot_ms=sum(pairs_ms.values()); tot_it=sum(pairs_it.values())
kl=0.0
for (a,c),n in pairs_ms.items():
    p=n/tot_ms; q=pairs_it.get((OI.get(a,a),EQ.get(c,c)),1e-6)
    kl+=p*__import__("math").log2(p/q)
print("\nKL(пары рукопись → подставленные → итальянские пары) = %.2f бита"%kl)
print("топ-5 пар и как они читаются:", [(a,c,OI.get(a,'?'),EQ.get(c,'?')) for (a,c),n in pairs_ms.most_common(5)])
