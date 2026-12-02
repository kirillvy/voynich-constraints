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
"""Верхняя граница для слоговой подстановки: хватает ли итальянских слов по слогам."""
import json, collections, importlib.util
V="aeiouy"
def syl(w):
    n=0
    for ch in w:
        if ch in V: n+=1
    return max(1,n)
def ms():
    t=[]
    for line in open(corpus.path("eva_lines.jsonl"),encoding="utf-8"):
        d=json.loads(line)
        if d.get("line_type")!="paragraph": continue
        t += [w for w in d["text_clean"].replace("."," ").split() if w]
    return t
def it(p):
    out=[]
    for w in open(p,encoding="utf-8").read().lower().split():
        w="".join(ch for ch in w if ch.isalpha())
        if len(w)>=3: out.append(w)
    return out
for name,words in [("рукопись",ms()),("Cucina",it("data/cucina.txt")),("Martino",it("data/martino_clean.txt"))]:
    cnt=collections.Counter(words)
    by=collections.Counter(syl(w) for w in cnt)
    print("%-10s типов %5d; по слогам: %s"%(name,len(cnt),
          " ".join("%d:%d"%(k,v) for k,v in sorted(by.items()) if k<=5)))
# необходимое условие биекции: для каждого k типов рукописи <= типов итальянского
cms=collections.Counter(syl(w) for w in collections.Counter(ms()))
cit=collections.Counter(syl(w) for w in collections.Counter(it("data/cucina.txt")))
print("\nнеобходимое условие слоговой биекции (рукопись <= итал):")
ok=True
for k in sorted(set(cms)|set(cit)):
    if k>6: continue
    good=cms.get(k,0)<=cit.get(k,0)
    ok&=good
    print("  %d слога: рукопись %d, Cucina %d %s"%(k,cms.get(k,0),cit.get(k,0),"ок" if good else "НЕВОЗМОЖНО"))
print("\nвывод: биекция по слогам %s"%("возможна" if ok else "невозможна — у рукописи больше слов данной длины, чем есть в итальянском"))
