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
import json,re,random,math,collections
exec(open(_repo("section_gen.py")).read().split('SECT=')[0])
def train(lines,k=2):
    c=collections.Counter(); ctx=collections.Counter()
    for l in lines:
        s="§".join(l)
        for i in range(len(s)-k+1):
            c[s[i:i+k]]+=1
            if i: ctx[s[i:i+k-1]]+=1
    return c,ctx,k
def xent(model,lines,k=2):
    c,ctx,_=model; tot=0; n=0
    for l in lines:
        s="§".join(l)
        for i in range(len(s)-k+1):
            g=s[i:i+k]; p=(c[g]+0.1)/(ctx[s[i:i+k-1]]+0.1*1000) if i else 1/1000
            tot+=-math.log2(p); n+=1
    return tot/n
G={s:gen(BY[s],1) for s in ("herbal","pharmaceutical","stars","biological")}
M={s:BY[s] for s in ("herbal","pharmaceutical","stars","biological")}
print("перекрёстная энтропия, бит/символ, модель обучена на ботанике (k=2):")
for name,D in (("РУКОПИСЬ",M),("ГЕНЕРАТОР",G)):
    mtr=train(D["herbal"])
    row=" ".join("%s %.2f"%(s[:6],xent(mtr,D[s])) for s in ("herbal","pharmaceutical","stars","biological"))
    print("  %-10s %s"%(name,row))
