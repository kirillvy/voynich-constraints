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
"""Взлом СВОЕГО шифра без ключа: инвентарь кодов известен, буквы — нет.
Проверяем, восстанавливается ли привязка «код → буква» отжигом по итальянской модели."""
import random, math, re, collections, importlib.util, sys
spec = importlib.util.spec_from_file_location("d", _repo("decode.py"))
d = importlib.util.module_from_spec(spec); spec.loader.exec_module(d)
AL = d.AL

def norm(t): return [w for w in re.findall(r"[a-z]+", t.lower()) if len(w) > 2]

def trigram_lm(words):
    c = collections.defaultdict(collections.Counter)
    for w in words:
        s = "^" + w + "$"
        for a, b, x in zip(s, s[1:], s[2:]): c[(a, b)][x] += 1
    lm = {}
    for k, v in c.items():
        tot = sum(v.values()) + 27 * 0.1
        lm[k] = {x: (q + 0.1) / tot for x, q in v.items()}
    return lm

def score(letters, lm):
    s = 0.0
    for a, b, x in zip(letters, letters[1:], letters[2:]):
        p = lm.get((a, b), {}).get(x)
        s += math.log(p) if p else math.log(0.1 / 27)
    return s

def greedy(tok, codes):
    out = []; i = 0
    while i < len(tok):
        for L in (6, 5, 4, 3, 2, 1):
            if tok[i:i+L] in codes: out.append(codes[tok[i:i+L]]); i += L; break
        else:
            out.append(tok[i]); i += 1
    return "".join(str(x) for x in out)

def attack(cipher, codes_list, lm, seed, iters=20000):
    R = random.Random(seed)
    m = {c: AL[i % len(AL)] for i, c in enumerate(codes_list)}   # код -> индекс буквы
    tokens = cipher.split()
    def full():
        return "".join(greedy(t, m) for t in tokens)
    best = full(); bs = score(best, lm)
    cur, cs = best, bs
    keys = list(m)
    T0, T1 = 3.0, 0.05
    for it in range(iters):
        T = T0 * (T1 / T0) ** (it / iters)
        a, b = R.choice(keys), R.choice(keys)
        if a == b: continue
        m[a], m[b] = m[b], m[a]
        nxt = full(); ns = score(nxt, lm)
        if ns > cs or R.random() < math.exp((ns - cs) / T):
            cur, cs = nxt, ns
            if ns > bs: best, bs = nxt, ns
        else:
            m[a], m[b] = m[b], m[a]
    return best, bs, m

if __name__ == "__main__":
    plain = " ".join(norm(open(corpus.path("martino_epub.txt"), encoding="utf-8").read()))[:3000]
    words = plain.split()
    lm = trigram_lm(norm(open(corpus.path("martino_epub.txt"), encoding="utf-8").read())[:20000])
    H = d.build_table(2); inv = d.inverse(H)
    codes_list = [c for hs in H.values() for c in hs]
    cipher = d.encode(plain, H=H, mode="letter", seed=1)
    truth = "".join(ch for ch in plain if ch.isalpha())
    print("шифротекста %d токенов, кодов %d" % (len(cipher.split()), len(codes_list)))
    for seed in range(3):
        best, bs, m = attack(cipher, codes_list, lm, seed, iters=6000)
        acc = sum(1 for a, b in zip(best, truth) if a == b) / max(1, min(len(best), len(truth)))
        print("seed %d: букв %d, совпало с оригиналом %.1f%%, score %.1f" % (seed, len(best), 100*acc, bs))
        print("   ", best[:120])
