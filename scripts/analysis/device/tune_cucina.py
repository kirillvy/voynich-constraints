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
"""Можно ли подогнать параметры так, чтобы машина из Cucina дала метрики рукописи?"""
import collections, importlib.util, json, random, re, sys


def imp(name, path):
    spec = importlib.util.spec_from_file_location(name, _repo(path))
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m); return m


C = imp("C", "metrics.py")
T = imp("T", "tune_foreign.py")

MS = {"types": 7121, "hapax": 68.0, "length": 4.98, "h2": 2.32,
      "succ": 12.78, "top10": 35.6, "within": 1.667, "boundary": 0.171}


def corpus(path):
    raw = open(path, encoding="utf-8").read()
    w = [x.lower() for x in re.findall(r"[A-Za-z]+", raw)]
    L, i = [], 0
    while i < len(w):
        k = 6 + (i % 7); L.append(w[i:i + k]); i += k
    return L


def build(lines):
    lex = collections.Counter(w for l in lines for w in l)
    lex_sorted = [(w, c) for w, c in lex.most_common()]
    trr = collections.defaultdict(collections.Counter)
    for l in lines:
        for a, b in zip(l, l[1:]):
            trr[a[-1]][b[0]] += 1
    tr = {a: {b: v / sum(d.values()) for b, v in d.items()} for a, d in trr.items()}
    return lex_sorted, tr, [len(l) for l in lines]


def score(m):
    d = {k: abs(m[k] - v) / abs(v) for k, v in MS.items()}
    return sum(d.values()) / len(d), max(d.values())


def main():
    src = sys.argv[1] if len(sys.argv) > 1 else "data/cucina.txt"
    lex, tr, lens = build(corpus(src))
    best = []
    for Cc in (100, 200):
        for r in (0.30, 0.60):
            for eps in (0.0, 0.10, 0.25):
                for share in (0.35, 0.55):
                    L = T.gen(lex, tr, lens, Cc, r, eps, share)
                    m = C.metrics([w for l in L for w in l])
                    s, mx = score(m)
                    best.append((s, mx, Cc, r, eps, share, m))
    best.sort(key=lambda x: x[0])
    print("источник:", src, "| типов:", len(lex))
    print("лучшие 5 точек:")
    for s, mx, Cc, r, eps, sh, m in best[:5]:
        print("  C=%3d r=%.2f eps=%.2f share=%.2f | мср %.3f макс %.3f | типы %d гап %.1f длина %.2f h2 %.2f прод %.1f топ %.1f внутр %.2f стык %.3f" % (
            Cc, r, eps, sh, s, mx, m["types"], m["hapax"], m["length"], m["h2"], m["succ"], m["top10"], m["within"], m["boundary"]))
    print("рукопись:                        | 7121 68.0 4.98 2.32 12.8 35.6 1.67 0.171")
    json.dump([dict(Cc=Cc, r=r, eps=e, share=sh, score=s, max=mx, m=m) for s, mx, Cc, r, e, sh, m in best[:10]],
              open("results/raw/tune_cucina.json", "w"), ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
