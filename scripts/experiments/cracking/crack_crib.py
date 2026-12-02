#!/usr/bin/env python3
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
"""Криб-атака на СВОЙ шифр: сколько нужно известных слов, чтобы прочитать остальное."""
import re, collections, importlib.util
spec = importlib.util.spec_from_file_location("d", _repo("decode.py"))
d = importlib.util.module_from_spec(spec); spec.loader.exec_module(d)
H = d.build_table(2); inv = d.inverse(H)
CODES = sorted(inv, key=len, reverse=True)
def enc_word(w): return "".join(H[ch][0] for ch in w)

def learn(crib_words):
    known = {}
    for w in crib_words:
        cw = enc_word(w); i = 0
        while i < len(cw):
            for c in CODES:
                if cw.startswith(c, i): known.setdefault(c, "?"); i += len(c); break
            else: i += 1
    return known

def align_fill(cw, w, known):
    n, m = len(cw), len(w)
    dp = [[None]*(m+1) for _ in range(n+1)]; dp[0][0] = True
    for i in range(n+1):
        for j in range(m+1):
            if not dp[i][j]: continue
            for c in CODES:
                if cw.startswith(c, i) and j < m and inv[c] == w[j]:
                    dp[i+len(c)][j+1] = True
    if not dp[n][m]: return None
    # восстанавливаем путь
    path=[]; i,j=n,m
    while i and j:
        for c in CODES:
            if i>=len(c) and cw[i-len(c):i]==c and inv[c]==w[j-1]:
                path.append((c,w[j-1])); i-=len(c); j-=1; break
        else: return None
    return path

def decode(cw, known, guess):
    out=[]; i=0; unk=0
    while i<len(cw):
        for c in CODES:
            if cw.startswith(c,i):
                ch = known.get(c) or guess
                if c not in known: unk+=1
                out.append(ch); i+=len(c); break
        else: out.append("?"); i+=1
    return "".join(out), unk

if __name__=="__main__":
    words=[w for w in re.findall(r"[a-z]+", open(corpus.path("martino_epub.txt"),encoding="utf-8").read().lower()) if len(w)>2 and all(ch in d.AL for ch in w)]
    freq=collections.Counter(ch for w in words[:5000] for ch in w)
    guess=freq.most_common(1)[0][0]
    print("%6s %8s %8s %8s"%("криб","кодов","букв","длина"))
    for n in (10, 30, 60, 120, 300):
        crib=words[:n]; known={}
        for w in crib:
            p=align_fill(enc_word(w), w, known)
            if p:
                for c,ch in p: known.setdefault(c,ch)
        test=words[n:n+300]
        ok=tot=0
        for w in test:
            s,_=decode(enc_word(w), known, guess)
            ok+=sum(1 for a,b in zip(s,w) if a==b); tot+=len(w)
        print("%6d %8d %8s %.1f%%"%(n,len(known),"",100*ok/max(1,tot)))
