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
"""Перебор параметров устройства (список + табличка + очередь) под 8 чисел рукописи.
Использует тот же генератор, что device.py, и ту же функцию метрик,
что остальные скрипты.
"""
import importlib.util, json, sys

def load(name, path):
    spec = importlib.util.spec_from_file_location(name, _repo(path))
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m); return m

D = load("D", _repo("device.py"))
C = load("C", _repo("metrics.py"))

MS = dict(types=7121, hapax=68.0, length=4.98, h2=2.32,
          succ=12.78, top10=35.6, within=1.667, boundary=0.171)

def metrics(lines):
    return C.metrics([w for l in lines for w in l])

def score(m):
    d = {k: abs(m[k] - v) / abs(v) for k, v in MS.items()}
    return sum(d.values()) / len(d), max(d.values()), d

def main():
    rows = []
    grid = []
    for Cc in (60, 100, 150, 200):
        for r in (0.15, 0.30, 0.45, 0.60):
            for eps in (0.0, 0.10, 0.20):
                for share in (0.35, 0.55):
                    grid.append((Cc, r, eps, share))
    for Cc, r, eps, share in grid:
        D.C_CLOSED = Cc
        D.RETURN = r
        L = D.gen(1, eps=eps, share=share)
        m = metrics(L)
        s, mx, d = score(m)
        rows.append((s, mx, Cc, r, eps, share, m))
        print("C=%-4d r=%.2f eps=%.2f sh=%.2f | мср %.3f макс %.3f | %d %.0f%% %.2f %.2f %.1f %.1f %.2f %.3f" % (
            Cc, r, eps, share, s, mx, m["types"], m["hapax"], m["length"], m["h2"],
            m["succ"], m["top10"], m["within"], m["boundary"]), flush=True)
    rows.sort()
    print("\nЛУЧШИЕ:")
    for s, mx, Cc, r, eps, share, m in rows[:5]:
        print("мср %.3f макс %.3f  C=%d r=%.2f eps=%.2f share=%.2f" % (s, mx, Cc, r, eps, share))
        print("   ", {k: round(v, 3) for k, v in m.items()})
    print("рукопись:", MS)
    json.dump([dict(score=s, max=mx, C=Cc, r=r, eps=eps, share=share, m=m)
               for s, mx, Cc, r, eps, share, m in rows[:10]],
              open("results/raw/tune.json", "w"), ensure_ascii=False, indent=1)
    # отдельно: какие метрики остаются плохими у лучшего
    s, mx, Cc, r, eps, share, m = rows[0]
    print("\nошибки лучшей точки:")
    for k, v in MS.items():
        print("  %-9s %8.3f против %8.3f  (%+.1f%%)" % (k, m[k], v, 100 * (m[k] - v) / v))

if __name__ == "__main__":
    main()
