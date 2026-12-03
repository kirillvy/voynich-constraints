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
"""Шифр «колесо + ротор»: слог = начало + гласная + конец, слово = 1–2 слога.

Начало/гласная/конец берутся из классов, поэтому слово остаётся длиной ~5, а
сдвиг выбора варианта зависит от последних двух знаков предыдущего слова (ротор).
"""
import re, collections, importlib.util
def load(n,p):
    s=importlib.util.spec_from_file_location(n, _repo(p)); m=importlib.util.module_from_spec(s); s.loader.exec_module(m); return m
C=load("C","metrics.py")
V="aeiou"
ONS=["","k","t","d","q","ch","sh","l","r","s","m","n","p","ct"]
COD=["","y","n","l","r","m","s","d","dy","in","ol","ar","or"]
GL_O={"":["",""],"k":["k","t"],"t":["t","p"],"d":["d","s"],"q":["q","d"],"ch":["ch","c"],"sh":["sh","s"],
      "l":["l","r"],"r":["r","l"],"s":["s","sh"],"m":["m","n"],"n":["n","m"],"p":["p","b"],"ct":["ct","c"]}
GL_C={"":["",""],"y":["y","n"],"n":["n","y"],"l":["l","r"],"r":["r","l"],"m":["m","n"],"s":["s","y"],
      "d":["d","y"],"dy":["dy","y"],"in":["in","n"],"ol":["ol","l"],"ar":["ar","r"],"or":["or","r"]}
def onset_class(w):
    i=0
    while i<len(w) and w[i] not in V and i<2: i+=1
    o=w[:i]
    if not o: return ""
    if o.startswith(("ch","sh","ct")): return o[:2]
    return o[0]
def coda_class(w):
    i=len(w)
    while i>0 and w[i-1] not in V: i-=1
    c=w[i:]
    if not c: return ""
    if c in COD: return c
    if len(c)>=2 and c[:2] in COD: return c[:2]
    if c[0] in "dny lrms" .replace(" ",""): return c[0]
    return "y"
def syllabify(w):
    out,cur=[],""
    for ch in w:
        cur+=ch
        if ch in V: out.append(cur); cur=""
    if cur:
        if out: out[-1]+=cur
        else: out.append(cur)
    return out
def encode_word(w, shift, rng):
    sylls=syllabify(w.lower())[:2]
    if not sylls: return ""
    out=""
    for s in sylls:
        o=onset_class(s); c=coda_class(s); v=[x for x in s if x in V]
        if not v: continue
        oo=GL_O.get(o,[""])[(shift)%2] if o in GL_O else o
        cc=GL_C.get(c,[""])[(shift+1)%2] if c in GL_C else c
        out+=oo+v[0]+cc
    return out
def run(path, rotor=True):
    ws=[w for w in re.findall(r"[A-Za-z]+", open(path,encoding="utf-8").read())]
    out=[]; prev=""
    for w in ws[:40000]:
        sh=sum(ord(ch) for ch in prev[-2:])%2 if (rotor and prev) else 0
        e=encode_word(w, sh, None)
        if e: out.append(e); prev=e
    m=C.metrics(out)
    print("%-16s rotor=%d | типы %d гапакс %.0f%% длина %.2f h2 %.2f продолж %.1f топ-10 %.1f%% внутри %.2f стык %.3f"%(
        path.split("/")[-1],rotor,m["types"],m["hapax"],m["length"],m["h2"],m["succ"],m["top10"],m["within"],m["boundary"]))
if __name__=="__main__":
    print("рукопись        rotor - | типы 7045 гапакс 68% длина 4.98 h2 2.32 продолж 12.8 топ-10 35.6% внутри 1.67 стык 0.164")
    for p in ("data/cucina.txt","data/medit.txt","data/martino_clean.txt"):
        try:
            run(p,True); run(p,False)
        except FileNotFoundError: pass
