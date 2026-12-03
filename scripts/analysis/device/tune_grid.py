"""Перебор параметров устройства (список + табличка + очередь) под 8 чисел рукописи.
Использует тот же генератор, что device.py, и ту же функцию метрик,
что остальные скрипты.
"""
import importlib.util, json, sys
from repo import find_file as _repo  # пути к файлам scripts/

def load(name, path):
    spec = importlib.util.spec_from_file_location(name, _repo(path))
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m); return m

D = load("D", _repo("device.py"))
C = load("C", _repo("metrics.py"))

from canon import EVA as MS  # единственный источник
import results as R  # куда писать
import report as rep  # вывод
def metrics_of_lines(lines):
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
        m = metrics_of_lines(L)
        s, mx, d = score(m)
        rows.append((s, mx, Cc, r, eps, share, m))
        print("C=%-4d r=%.2f eps=%.2f sh=%.2f | мср %.3f макс %.3f | %d %.0f%% %.2f %.2f %.1f %.1f %.2f %.3f" % (
            Cc, r, eps, share, s, mx, m["types"], m["hapax"], m["length"], m["h2"],
            m["succ"], m["top10"], m["within"], m["boundary"]), flush=True)
    rows.sort()
    rep.note("\nЛУЧШИЕ:")
    for s, mx, Cc, r, eps, share, m in rows[:5]:
        print("мср %.3f макс %.3f  C=%d r=%.2f eps=%.2f share=%.2f" % (s, mx, Cc, r, eps, share))
        print("   ", {k: round(v, 3) for k, v in m.items()})
    print("рукопись:", MS)
    json.dump([dict(score=s, max=mx, C=Cc, r=r, eps=eps, share=share, m=m)
               for s, mx, Cc, r, eps, share, m in rows[:10]],
              open(R.raw_path(R.RAW_TUNE), "w"), ensure_ascii=False, indent=1)
    # отдельно: какие метрики остаются плохими у лучшего
    s, mx, Cc, r, eps, share, m = rows[0]
    rep.note("\nошибки лучшей точки:")
    for k, v in MS.items():
        print("  %-9s %8.3f против %8.3f  (%+.1f%%)" % (k, m[k], v, 100 * (m[k] - v) / v))

if __name__ == "__main__":
    main()
