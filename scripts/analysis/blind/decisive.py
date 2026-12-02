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
"""Решающий тест: несёт ли порядок слов информацию о следующем слове.

Два объяснения дают разные предсказания:
  H1 (шифр прозы): грамматика задаёт порядок -> знание предыдущего слова
      уменьшает неопределённость следующего. Код информацию не стирает:
      он может добавить паразитную структуру, но не убрать исходную.
  H2 (каталог/список): единицы независимы -> порядок не предсказывает ничего.

Мера: выигрыш биграммной модели на отложенных строках при реальном порядке
против перемешанного внутри строки.
"""
import json, re, math, random, collections, importlib.util, sys

def voy_lines():
    out=[]
    for line in open(corpus.path("eva_lines.jsonl"),encoding="utf-8"):
        d=json.loads(line)
        if d.get("line_type")!="paragraph": continue
        ws=[w.strip(";:!?()[]") for w in re.split(r"[.\s]+", d["text_clean"])]
        ws=[w for w in ws if w]
        if len(ws)>=4: out.append(ws)
    return out

def txt_units(path, chunk=10, minlen=4):
    ls=[]
    for line in open(path,encoding="utf-8"):
        ws=[re.sub(r"[^a-z]","",w) for w in line.lower().split()]
        ws=[w for w in ws if len(w)>1]
        if len(ws)>=minlen: ls.append(ws)
    if len(ls)<200:
        allw=[w for l in ls for w in l]
        ls=[allw[i:i+chunk] for i in range(0,len(allw)-chunk,chunk)]
    return ls

def gain(lines, seed=5):
    r=random.Random(3); L=lines[:]; r.shuffle(L)
    k=int(0.8*len(L)); train,test=L[:k],L[k:]
    uni=collections.Counter(w for l in train for w in l)
    bi=collections.Counter(); pt=collections.Counter()
    for l in train:
        for i in range(len(l)-1):
            bi[(l[i],l[i+1])]+=1; pt[l[i]]+=1
    N=sum(uni.values()); V=len(uni)
    def logp(w,prev):
        pu=(uni.get(w,0)+0.5)/(N+0.5*(V+1))
        pb=(bi.get((prev,w),0)+0.5)/(pt.get(prev,0)+0.5*(V+1))
        return math.log2(0.7*pb+0.3*pu)
    def bits(sh):
        tot=0.0; n=0
        for l in test:
            X=l[:]
            if sh:
                random.Random(seed+len(l)).shuffle(X)
            prev=X[0] if X else None
            for w in (X[1:] if sh else X):
                tot+=-logp(w,prev); n+=1; prev=w
        return tot/max(n,1)
    return bits(True)-bits(False), sum(map(len,lines))

def main():
    spec=importlib.util.spec_from_file_location("d", _repo("decode.py"))
    D=importlib.util.module_from_spec(spec); spec.loader.exec_module(D)
    H=D.build_table(2)
    rows=[]
    for name,lines in [("Войнич",voy_lines()),
                       ("Латынь (Катон)",txt_units(corpus.path("latin.txt"))),
                       ("Плиний",txt_units(corpus.path("pliny.txt"))),
                       ("Рецептарий (ит.)",txt_units(corpus.path("cucina.txt")))]:
        g,n=gain(lines); rows.append((name,g,n))
    plain=txt_units(corpus.path("cucina.txt"))
    enc=[D.encode(" ".join(L),H=H,seed=7).split() for L in plain]
    g,n=gain(enc); rows.append(("рецептарий нашим шифром",g,n))
    print("%-26s %10s %8s"%("корпус","выигрыш","слов"))
    for name,g,n in rows:
        print("%-26s %8.2f бит %8d"%(name,g,n))
    with open("results/raw/decisive_test.txt","w") as fh:
        fh.write("# выигрыш порядка слов (бит/слово): реальный порядок против перемешанного\n")
        for name,g,n in rows:
            fh.write("%s\t%.3f\t%d\n"%(name,g,n))

if __name__=="__main__":
    main()
