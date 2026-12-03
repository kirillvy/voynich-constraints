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
"""Две колонки-колеса (начало и конец) + средняя колонка из чужого языка."""
import json, collections, random, importlib.util
def load(n,p):
    s=importlib.util.spec_from_file_location(n, _repo(p)); m=importlib.util.module_from_spec(s); s.loader.exec_module(m); return m
C=load("C","metrics.py")
def ms_tokens():
    t=[]
    for line in open(corpus.path("eva_lines.jsonl"),encoding="utf-8"):
        d=json.loads(line)
        if d.get("line_type")!="paragraph": continue
        t += [w for w in d["text_clean"].replace("."," ").split() if w]
    return t
def middles(path):
    out=collections.Counter()
    for w in open(path,encoding="utf-8").read().lower().split():
        w="".join(ch for ch in w if ch.isalpha())
        if len(w)>=4: out[w[1:-1]]+=1
    return out
def run(src, n=35201, seed=5):
    rng=random.Random(seed)
    ms=collections.Counter(ms_tokens())
    ons=collections.Counter(w[0] for w in ms); ends=collections.Counter(w[-1] for w in ms)
    pairs=collections.Counter((w[0],w[-1]) for w in ms)
    pairs=collections.Counter({k:v for k,v in pairs.items() if v>=20})
    ons=[k for k,v in ons.items() for _ in range(v)]; ends=[k for k,v in ends.items() for _ in range(v)]
    pk=[k for k,v in pairs.items() for _ in range(v)]
    mid=middles(src)
    mid=[k for k,v in mid.items() for _ in range(min(v,3))]
    out=[]
    for _ in range(n):
        a,c=rng.choice(pk)
        m=rng.choice(mid)
        out.append(a+m+c)
    return C.metrics(out)
print("%-14s | %5s %4s %5s %4s %5s %5s %4s %5s"%("источник","типы","гап","дл","h2","прод","топ","вн","стык"))
print("%-14s | %5d %4.0f %5.2f %4.2f %5.1f %5.1f %4.2f %5.3f"%("рукопись",7045,68,4.98,2.32,12.8,35.6,1.67,0.164))
for src in ("data/cucina.txt","data/medit.txt","data/martino_clean.txt"):
    try: m=run(src)
    except FileNotFoundError: continue
    print("%-14s | %5d %4.0f %5.2f %4.2f %5.1f %5.1f %4.2f %5.3f"%(src.split("/")[-1][:14],m["types"],m["hapax"],m["length"],m["h2"],m["succ"],m["top10"],m["within"],m["boundary"]))
