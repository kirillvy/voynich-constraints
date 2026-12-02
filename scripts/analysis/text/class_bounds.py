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
"""Верхние границы для трёх классов шифра: слово, буква, слог (+ слова в начале строк)."""
import json, collections
V="aeiouy"
def syl(w): return max(1,sum(1 for ch in w if ch in V))
def load_ms():
    toks=[]; lines=[]
    for line in open(corpus.path("eva_lines.jsonl"),encoding="utf-8"):
        d=json.loads(line)
        if d.get("line_type")!="paragraph": continue
        ws=[w for w in d["text_clean"].replace("."," ").split() if w]
        if ws: toks+=ws; lines.append(ws)
    return toks, lines
def it(p):
    out=[]
    for w in open(p,encoding="utf-8").read().lower().split():
        w="".join(ch for ch in w if ch.isalpha())
        if len(w)>=2: out.append(w)
    return out
ms,lines=load_ms()
cnt=collections.Counter(ms)
print("=== СЛОВА В НАЧАЛЕ СТРОК ===")
first=[l[0] for l in lines]
fc=collections.Counter(first)
print("строк %d, разных первых слов %d (в корпусе %d)"%(len(first),len(fc),len(cnt)))
print("топ-10 доля: %.1f%%; топ-3: %s"%(100*sum(v for _,v in fc.most_common(10))/len(first), fc.most_common(3)))
print("длина первых слов %.2f, слогов %.2f (в корпусе %.2f/%.2f)"%(
    sum(len(w) for w in first)/len(first), sum(syl(w) for w in first)/len(first),
    sum(len(w)*c for w,c in cnt.items())/len(ms), sum(syl(w)*c for w,c in cnt.items())/len(ms)))
print("\n=== ГРАНИЦА БУКВЕННОГО ШИФРА: типы по длине ===")
for name,words in [("рукопись",ms),("Данте",it("/tmp/vms/dante.txt")),("Cucina",it("data/cucina.txt")),("medlat",it("data/medlat.txt"))]:
    c=collections.Counter(set(words)); by=collections.Counter(len(w) for w in c)
    print("%-10s типов %6d | %s"%(name,len(c)," ".join("%d:%d"%(k,by.get(k,0)) for k in range(1,9))))
print("\n=== ГРАНИЦА СЛОВЕСНОГО ШИФРА ===")
for name,words in [("рукопись",ms),("Данте",it("/tmp/vms/dante.txt")),("medlat",it("data/medlat.txt"))]:
    c=collections.Counter(words); n=len(words)
    print("%-10s токенов %6d типов %6d; топ-10 слов %.1f%%; топ-50 %.1f%%"%(name,n,len(c),
        100*sum(v for _,v in c.most_common(10))/n, 100*sum(v for _,v in c.most_common(50))/n))
