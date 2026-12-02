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
import json,re,random,math,collections,statistics as st
exec(open(_repo("section_gen.py")).read().split('SECT=')[0])  # переиспользуем функции

def u_section_onset(pairs):   # pairs: (onset3, section)
    n=len(pairs); H=entropy(collections.Counter(s for _,s in pairs))
    by=collections.defaultdict(collections.Counter)
    for o,s in pairs: by[o][s]+=1
    Hc=sum(sum(v.values())/n*entropy(v) for v in by.values())
    return H, Hc, H-Hc

man=[(w[:3],s) for s,lines in BY.items() for l in lines for w in l]
print("РУКОПИСЬ        H(section)=%.2f  H(section|onset)=%.2f  U=%.3f  (n=%d)"%(*u_section_onset(man),len(man)))

# генератор по разделам
gen_all=[]
for s,lines in BY.items():
    gen_all += [(w[:3],s) for l in gen(lines,1) for w in l]
print("ГЕН по разделам H(section)=%.2f  H(section|onset)=%.2f  U=%.3f  (n=%d)"%(*u_section_onset(gen_all),len(gen_all)))

# ОДИН общий список на все разделы
allines=[l for s in BY for l in BY[s]]
shared=[]
for l in gen(allines,2): shared.append(l)
# раздаём строки по разделам в той же пропорции
sizes=[len(BY[s]) for s in BY]; names=list(BY)
out=[]; i=0
for s,k in zip(names,sizes):
    for l in shared[i:i+k]: out.append((w[:3],s) for w in l) if False else out.extend([(w[:3],s) for w in l])
    i+=k
print("ГЕН общий список H(section)=%.2f  H(section|onset)=%.2f  U=%.3f  (n=%d)"%(*u_section_onset(out),len(out)))
