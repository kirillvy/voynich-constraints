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
"""Проверка: упорядочена ли таблица по инициалу (алфавитный порядок названий).

Если код названия начинается со знака, зависящего от первой буквы латинского
названия, то слова одного ряда/списка должны группироваться по первому знаку,
а последовательность первых знаков — монотонно идти по алфавиту (или в обратном
порядке, что и есть контроль).
"""
import json, random, statistics, collections
import importlib.util
def load(n,p):
    s=importlib.util.spec_from_file_location(n, _repo(p)); m=importlib.util.module_from_spec(s); s.loader.exec_module(m); return m
C=load("C","metrics.py")

def first_glyph(w):
    for g in ("cth","ckh","cfh","cph","ch","sh"):
        if w.startswith(g): return g
    return w[0]

def tokens():
    out=[]
    for line in open(corpus.path("eva_lines.jsonl"),encoding="utf-8"):
        d=json.loads(line)
        if d.get("line_type")!="paragraph": continue
        out.append((d["page_id"], [w for w in d["text_clean"].replace("."," ").split() if w]))
    return out

def runs(seq):
    r=1
    for a,b in zip(seq,seq[1:]):
        if a!=b: r+=1
    return r

def spearman(x,y):
    def rank(v):
        s=sorted(range(len(v)),key=lambda i:v[i]); r=[0]*len(v)
        for k,i in enumerate(s): r[i]=k
        return r
    rx,ry=rank(x),rank(y); n=len(x)
    mx,my=statistics.mean(rx),statistics.mean(ry)
    num=sum((a-mx)*(b-my) for a,b in zip(rx,ry))
    den=(sum((a-mx)**2 for a in rx)*sum((b-my)**2 for b in ry))**.5
    return num/den if den else 0.0

def test(groups, label, nperm=1000, seed=3):
    rng=random.Random(seed)
    # порядок знаков по частоте в корпусе (алфавитный порядок нам неизвестен — берём ранг частоты)
    freq=collections.Counter(g for seq in groups for g in seq)
    order={g:i for i,(g,_) in enumerate(freq.most_common())}
    obs_runs=sum(runs(s) for s in groups)
    obs_same=sum(1 for s in groups for a,b in zip(s,s[1:]) if a==b)
    obs_rho=[spearman([order[g] for g in s], list(range(len(s)))) for s in groups if len(s)>2]
    null_runs=[]; null_same=[]; null_rho=[]
    flat=[(i,g) for i,s in enumerate(groups) for g in s]
    for _ in range(nperm):
        rng.shuffle(flat)
        new=[[] for _ in groups]
        for i,g in flat: new[i].append(g)
        null_runs.append(sum(runs(s) for s in new))
        null_same.append(sum(1 for s in new for a,b in zip(s,s[1:]) if a==b))
        null_rho += [spearman([order[g] for g in s], list(range(len(s)))) for s in new if len(s)>2]
    print("== %s: групп %d, элементов %d, знаков %d"%(label,len(groups),sum(map(len,groups)),len(freq)))
    print("   одинаковых соседних: %d (нуль %.1f ± %.1f, p=%.3f)"%(
        obs_same, statistics.mean(null_same), statistics.stdev(null_same),
        (sum(1 for x in null_same if x>=obs_same)+1)/(nperm+1)))
    print("   серий: %d (нуль %.1f ± %.1f)"%(obs_runs, statistics.mean(null_runs), statistics.stdev(null_runs)))
    print("   сдвиг вперёд по алфавиту: ρ=%.3f (нуль %.3f ± %.3f)"%(
        statistics.mean(obs_rho) if obs_rho else 0,
        statistics.mean(null_rho), statistics.stdev(null_rho)))

if __name__=="__main__":
    pages=collections.defaultdict(list)
    for page,ws in tokens():
        for w in ws: pages[page].append(first_glyph(w))
    groups=[s for s in pages.values() if len(s)>=3]
    test(groups[:200],"все слова по страницам")
    # контроль: обратный порядок внутри групп
    rev=[list(reversed(s)) for s in groups[:200]]
    test(rev,"те же группы, обратный порядок")
