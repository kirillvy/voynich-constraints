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
"""Два колеса по Фанти: счётное (сколько слогов в слове) + подстановочное (слог → код).

Счётное колесо задаёт число слогов независимо от открытого текста; подстановочное
переводит слог в код, с омофонами по позиции колеса.
"""
import re, random, collections, importlib.util, sys
def load(n,p):
    s=importlib.util.spec_from_file_location(n, _repo(p)); m=importlib.util.module_from_spec(s); s.loader.exec_module(m); return m
C=load("C","metrics.py")
V="aeiou"
CODES=["ch","sh","ct","ck","ok","ot","qo","dy","ai","ol","in","ar","or","al","ey","ee"]
def syllables(w):
    out,cur=[],""
    for ch in w:
        cur+=ch
        if ch in V: out.append(cur); cur=""
    if cur:
        if out: out[-1]+=cur
        else: out.append(cur)
    return [s for s in out if any(c in V for c in s)]
def build_codes(syls, homophones=1):
    rng=random.Random(5); tab={}
    for i,s in enumerate(sorted(syls)):
        if homophones==1:
            tab[s]=[CODES[i%len(CODES)]+CODES[(i*3+1)%len(CODES)]]
        else:
            tab[s]=[CODES[(i+k)%len(CODES)]+CODES[(i*3+k+1)%len(CODES)] for k in range(homophones)]
    return tab
def run(path, count_mode="cycle", homophones=3, seed=1):
    txt=open(path,encoding="utf-8").read()
    words=[w.lower() for w in re.findall(r"[A-Za-z]+",txt)][:40000]
    syll_lists=[syllables(w) for w in words if syllables(w)]
    allsyl=sorted({s for ss in syll_lists for s in ss})
    tab=build_codes(allsyl,homophones)
    out=[]; k=0
    for ss in syll_lists:
        if count_mode=="cycle": n=[1,2,2,3][k%4]
        elif count_mode=="square": n=2
        else: n=len(ss)
        take=ss[:n] if len(ss)>=n else ss+[ss[-1]]*(n-len(ss))
        w="".join(tab[s][k%len(tab[s])] for s in take)
        out.append(w); k+=1
    m=C.metrics(out)
    return m
MAN={"types":7109,"hapax":68.0,"length":4.98,"h2":2.32,"succ":12.78,"top10":35.6,"within":1.67,"boundary":0.164}
print("%-10s %-7s %-3s | %6s %5s %6s %5s %6s %6s %5s %6s"%("корпус","счёт","омо","типы","гап%","длина","h2","прод","топ10","внут","стык"))
print("%-10s %-7s %-3s | %6d %5.0f %6.2f %5.2f %6.1f %5.1f %5.2f %6.3f"%("рукопись","-","-",7109,68.0,4.98,2.32,12.78,35.6,1.67,0.164))
for p in ("data/cucina.txt","data/medit.txt","data/martino_clean.txt"):
    for cm in ("cycle","plain","square"):
        for h in (1,3):
            try: m=run(p,cm,h)
            except FileNotFoundError: continue
            print("%-10s %-7s %-3d | %6d %5.0f %6.2f %5.2f %6.1f %5.1f %5.2f %6.3f"%(
                p.split("/")[-1][:10],cm,h,m["types"],m["hapax"],m["length"],m["h2"],m["succ"],m["top10"],m["within"],m["boundary"]))
