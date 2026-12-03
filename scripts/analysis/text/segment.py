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
from canon import MAP  # noqa: F401  (единственный источник)
from target import to_glyphs  # noqa: F401
import corpus
"""Сегментация сплошного потока глифов по дереву-словарю (DP по лог-частотам).
Контроль — та же процедура на латыни."""
import json,re,collections,math,importlib.util
def load(n,p):
    s=importlib.util.spec_from_file_location(n, _repo(p)); m=importlib.util.module_from_spec(s); s.loader.exec_module(m); return m
def glyphs(t):
    t=t.lower(); out=[]; i=0
    while i<len(t):
        for a,b in MAP:
            if t.startswith(a,i): out.append(b); i+=len(a); break
        else: out.append(t[i]); i+=1
    return out
def cleanv(t):
    t=re.sub(r"<[^>]*>","",t); t=re.sub(r"\[[^\]]*\]","",t)
    t=t.replace(",",".").replace(";",".").replace("?",".")
    return [x.lower() for x in re.sub(r"[^a-zA-Z.]",".",t).split(".") if x]
def segment(stream, freq, maxlen):
    n=len(stream); NEG=-1e18
    dp=[NEG]*(n+1); back=[0]*(n+1); dp[0]=0.0
    for i in range(1,n+1):
        for L in range(1,min(maxlen,i)+1):
            w=stream[i-L:i]
            p=freq.get(w)
            if p is None:
                if L==1: lp=math.log(1e-8)
                else: continue
            else: lp=math.log(p)
            if dp[i-L]+lp>dp[i]:
                dp[i]=dp[i-L]+lp; back[i]=L
    out=[]; i=n
    while i>0:
        L=back[i]
        if L==0: L=1
        out.append(stream[i-L:i]); i-=L
    return out[::-1]
def run(name, lines, seed=0):
    pages=sorted(set(range(len(lines))))
    import random; R=random.Random(seed)
    test=set(R.sample(pages, max(1,len(pages)//5)))
    tr=[l for i,l in enumerate(lines) if i not in test]
    te=[l for i,l in enumerate(lines) if i in test]
    freq=collections.Counter(w for l in tr for w in l); tot=sum(freq.values())
    freq={w:c/tot for w,c in freq.items()}
    maxlen=max(len(w) for w in freq)
    gold=[w for l in te for w in l]
    stream="".join(gold)
    seg=segment(stream, freq, maxlen)
    # точность границ
    gb=set(); pos=0
    for w in gold: pos+=len(w); gb.add(pos)
    sb=set(); pos=0
    for w in seg: pos+=len(w); sb.add(pos)
    tp=len(gb&sb); prec=tp/max(1,len(sb)); rec=tp/max(1,len(gb)); f1=2*prec*rec/max(1e-9,prec+rec)
    # совпадение слов: сравниваем по стартовой позиции
    gp={}; pos=0
    for w in gold: gp[pos]=w; pos+=len(w)
    sp={}; pos=0
    for w in seg: sp[pos]=w; pos+=len(w)
    ok=sum(1 for p_,w in gp.items() if sp.get(p_)==w)
    print("%-12s токенов %6d  сегментов %6d  слов верно %.1f%%  границы P %.1f%% R %.1f%% F1 %.1f%%"%(
        name,len(gold),len(seg),100*ok/len(gold),100*prec,100*rec,100*f1))
if __name__=="__main__":
    recs=[json.loads(l) for l in open(corpus.path('eva_lines.jsonl'))]
    lines=[]
    for r in recs:
        if r.get('line_type')!='paragraph': continue
        toks=[w for w in cleanv(r.get('text_clean') or '') if w]
        if len(toks)>=2:
            lines.append([ "".join(glyphs(w)) for w in toks])
    run("рукопись", lines)
    raw=open(corpus.path('pliny.txt'),encoding='utf-8').read()
    wl=[w.lower() for w in re.findall(r"[A-Za-z]+",raw)]
    latin=[]
    for i in range(0,len(wl)-12,12):
        latin.append(wl[i:i+12])
    run("Плиний", latin)
