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
"""Строит устройство (список+таблица) из ЧУЖОГО текста и сравнивает выход с рукописью."""
import sys, os, random, collections, re
import metrics as C

REF = C.REF
TARGET_TOKENS = 35000

def tokens_of(path):
    t = open(path, encoding="utf-8", errors="ignore").read()
    for m in ("*** START OF", "INCOMINCIASI IL LIBRO DE LA COCINA"):
        i = t.find(m)
        if i >= 0: t = t[t.find("\n", i) + 1:]
    for m in ("*** END OF", "End of Project Gutenberg"):
        i = t.find(m)
        if i >= 0: t = t[:i]; break
    return [C.norm(w) for w in t.split() if C.norm(w)]

def build(toks):
    freq = collections.Counter(toks)
    tr = collections.defaultdict(collections.Counter)
    for a, b in zip(toks, toks[1:]):
        if a and b: tr[a[-1]][b[0]] += 1
    tr = {k: {y: q / sum(v.values()) for y, q in v.items()} for k, v in tr.items()}
    byfirst = collections.defaultdict(list)
    for w, q in freq.items(): byfirst[w[0]].append(w)
    return freq, tr, byfirst

def gen(freq, tr, byfirst, seed=1, n=TARGET_TOKENS):
    R = random.Random(seed)
    queue = [w for w, q in freq.items() for _ in range(min(q, 50))]
    R.shuffle(queue)
    out = []; prev = "a"
    while len(out) < n:
        d = tr.get(prev); ch = None
        if d:
            r = R.random(); acc = 0.0
            for y, p in d.items():
                acc += p
                if r <= acc: ch = y; break
        if ch is None or ch not in byfirst: ch = R.choice(list(byfirst))
        for i, w in enumerate(queue):
            if w[0] == ch:
                out.append(w); queue.pop(i); prev = w[-1]; break
        else:
            w = R.choice(byfirst[ch]); out.append(w); prev = w[-1]
    return out

def show(name, toks):
    m = C.metrics(toks)
    far = []
    for k, lab in (("types","типы"),("hapax","гапакс"),("length","длина"),("h2","h2"),
                   ("succ","продолж"),("top10","топ-10"),("within","внутри"),("boundary","стык")):
        ref = REF[k]; got = m[k]
        far.append("%s %s" % (lab, ("+" if got > ref else "−") + ("%.2f" % abs(got - ref))))
    print("| %s | %d | %.1f%% | %.2f | %.2f | %.2f | %.1f%% | %.2f | %.3f | %s |" % (
        name, m["types"], m["hapax"], m["length"], m["h2"], m["succ"], m["top10"],
        m["within"], m["boundary"], " ".join(far[:2]) + " / " + " ".join(far[6:])))

if __name__ == "__main__":
    print("| источник | типы | гапакс | длина | h2 | продолж | топ-10 | внутри | стык | расхождения |")
    print("|---|---|---|---|---|---|---|---|---|---|")
    print("| РУКОПИСЬ | %d | %.1f%% | %.2f | %.2f | %.2f | %.1f%% | %.2f | %.3f | — |" % (
        REF["types"], REF["hapax"], REF["length"], REF["h2"], REF["succ"],
        REF["top10"], REF["within"], REF["boundary"]))
    for name, path in [(a.split("=")[0], a.split("=")[1]) for a in sys.argv[1:]]:
        if os.path.exists(path):
            show(name, gen(*build(tokens_of(path))))
