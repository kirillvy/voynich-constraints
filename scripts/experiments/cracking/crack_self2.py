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
"""Взлом своего шифра v2: частотная инициализация + отжиг + словарный бонус."""
import random, math, re, collections, importlib.util
spec = importlib.util.spec_from_file_location("d", _repo("decode.py"))
d = importlib.util.module_from_spec(spec); spec.loader.exec_module(d)
AL = d.AL
ITAL = "eaionlrtscdupmvghfbqz"   # частотный порядок итальянского
def norm(t): return [w for w in re.findall(r"[a-z]+", t.lower()) if len(w) > 2]

def build_lm(words):
    c = collections.defaultdict(collections.Counter)
    for w in words:
        s = "^" + w + "$"
        for a, b, x in zip(s, s[1:], s[2:]): c[(a, b)][x] += 1
    return {k: {x: (q + 0.1) / (sum(v.values()) + 2.7) for x, q in v.items()} for k, v in c.items()}

def greedy(tok, m):
    out = []; i = 0
    while i < len(tok):
        for L in (6, 5, 4, 3, 2, 1):
            if tok[i:i+L] in m: out.append(m[tok[i:i+L]]); i += L; break
        else: out.append("?"); i += 1
    return "".join(out)

def run(cipher, codes, lm, DICT, seed, iters=8000):
    R = random.Random(seed)
    freq = collections.Counter(cipher.replace(" ", "")[i:i+1] for i in range(0, 1))  # заглушка
    cnt = collections.Counter()
    toks = cipher.split()
    # частота кодов (жадно по известному инвентарю)
    for t in toks:
        i = 0
        while i < len(t):
            for L in (6, 5, 4, 3, 2, 1):
                if t[i:i+L] in codes: cnt[t[i:i+L]] += 1; i += L; break
            else: i += 1
    order = sorted(codes, key=lambda c: -cnt[c])
    m = {}
    for i, c in enumerate(order):
        m[c] = ITAL[(i // max(1, len(order)//len(AL))) % len(AL)]
    def full(): return "".join(greedy(t, m) for t in toks)
    def sc(s):
        v = 0.0
        for a, b, x in zip(s, s[1:], s[2:]):
            p = lm.get((a, b), {}).get(x)
            v += math.log(p) if p else math.log(0.1 / 27)
        return v / max(1, len(s))
    best = full(); bs = sc(best); cur, cs = best, bs
    keys = list(m); T0, T1 = 0.8, 0.01
    for it in range(iters):
        T = T0 * (T1 / T0) ** (it / iters)
        a, b = R.choice(keys), R.choice(keys)
        if a == b: continue
        m[a], m[b] = m[b], m[a]
        ns = sc(full())
        if ns > cs or R.random() < math.exp((ns - cs) / T):
            cs = ns
            if ns > bs: best = full(); bs = ns
        else: m[a], m[b] = m[b], m[a]
    return best, bs

if __name__ == "__main__":
    words = norm(open(corpus.path("martino_epub.txt"), encoding="utf-8").read())
    plain = " ".join(words[:700])
    lm = build_lm(words[:15000]); DICT = set(words)
    H = d.build_table(2)
    codes = [c for hs in H.values() for c in hs]
    cipher = d.encode(plain, H=H, mode="letter", seed=1)
    truth = "".join(ch for ch in plain if ch.isalpha())
    for seed in range(2):
        best, bs = run(cipher, set(codes), lm, DICT, seed)
        acc = sum(1 for a, b in zip(best, truth) if a == b) / max(1, min(len(best), len(truth)))
        hits = sum(1 for w in best.split() if w in DICT) if False else 0
        print("seed %d: %.1f%% букв, score %.3f" % (seed, 100*acc, bs))
        print("   ", best[:110])
