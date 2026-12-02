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
"""Профиль связи ВНУТРИ строки по позициям: как слово k предсказывает k+1.

Для каждой позиции k (1,2,3,…) считается MI «последний глиф слова k → первый
глиф слова k+1», с выравниванием n по минимальному количеству пар и вычитанием
нуль-модели. Сравниваются рукопись, настоящий текст и две версии устройства.
"""
import json, collections, math, random, importlib.util

def mi(pairs):
    ca = collections.Counter(a for a, b in pairs); cb = collections.Counter(b for a, b in pairs)
    cab = collections.Counter(pairs); n = len(pairs); m = 0.0
    for (a, b), c in cab.items():
        p = c / n; m += p * math.log2(p / ((ca[a] / n) * (cb[b] / n)))
    return m

def corr(pairs, trials=8, seed=17):
    R = random.Random(seed); a = [x for x, _ in pairs]; b = [y for _, y in pairs]
    nulls = []
    for _ in range(trials):
        R.shuffle(b); nulls.append(mi(list(zip(a, b))))
    return mi(pairs) - sum(nulls) / len(nulls)

def profile(L, upto=8):
    by = collections.defaultdict(list)
    for l in L:
        for k in range(len(l) - 1):
            if k < upto: by[k + 1].append((l[k][-1], l[k + 1][0]))
    nmin = min(len(v) for k, v in by.items() if k <= upto and len(v) > 200)
    out = {}
    R = random.Random(3)
    for k, v in sorted(by.items()):
        if k > upto or len(v) <= 200: continue
        sub = [v[R.randrange(len(v))] for _ in range(nmin)]
        out[k] = (corr(sub), len(v), nmin)
    return out

lines = []
for ln in open(corpus.path("eva_lines.jsonl"), encoding="utf-8"):
    o = json.loads(ln)
    if o.get("line_type") != "paragraph": continue
    ws = [w for w in o["text_clean"].split(".") if w]
    if len(ws) >= 3: lines.append(ws)
print("рукопись:", " ".join("%d:%.3f" % (k, v[0]) for k, v in profile(lines).items()))

import re
w = [x.lower() for x in re.findall(r"[A-Za-z]+", open(corpus.path("cucina.txt"), encoding="utf-8").read())][:40000]
R = random.Random(5); it = []; i = 0
while i < len(w) - 8:
    k = R.choice([6, 7, 8, 9, 10]); it.append(w[i:i + k]); i += k
print("Cucina:  ", " ".join("%d:%.3f" % (k, v[0]) for k, v in profile(it).items()))

spec = importlib.util.spec_from_file_location("d", _repo("device.py"))
D = importlib.util.module_from_spec(spec); spec.loader.exec_module(D)
D.C_CLOSED = 200; D.RETURN = 0.30
for name, kw in (("устр тау=25", dict(reset=True, share=0.35, tau=25)),
                 ("устр без зат", dict(reset=True, share=0.35)),
                 ("устр без сбр", dict(reset=False, share=0.35))):
    L = D.gen(1, nlines=1500, **kw)
    print("%-11s" % name, " ".join("%d:%.3f" % (k, v[0]) for k, v in profile(L, upto=6).items()))
