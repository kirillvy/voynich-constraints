"""Подбор параметров устройства (список + табличка + очередь) под 8 чисел рукописи.
Генерация только из data/device_v1/*.tsv, без обращения к тексту рукописи.
"""
import collections
import json
import random

from scripts.lib.core import metrics as C  # единая линейка
from scripts.lib.out import device as _DEV  # имена файлов устройства
from scripts.lib.out import report as rep  # вывод
from scripts.lib.out import results as R  # куда писать


def load():
    lex = []
    for line in open(_DEV.path(_DEV.LEXICON), encoding="utf-8"):
        p = line.rstrip("\n").split("\t")
        if len(p) < 3 or p[0] == "word":
            continue
        try:
            lex.append((p[0], int(p[1])))
        except ValueError:
            continue
    lex.sort(key=lambda x: -x[1])
    tr = collections.defaultdict(dict)
    for line in open(_DEV.path(_DEV.TRANSITIONS), encoding="utf-8"):
        p = line.rstrip("\n").split("\t")
        if len(p) < 4 or p[0] == "last_glyph":
            continue
        try:
            tr[p[0]][p[1]] = float(p[3])
        except ValueError:
            pass
    lens = []
    for line in open(_DEV.path(_DEV.LENGTHS), encoding="utf-8"):
        p = line.rstrip("\n").split("\t")
        if len(p) < 2 or p[0] == "length":
            continue
        try:
            lens.append((int(p[0]), float(p[1])))
        except ValueError:
            pass
    tot = sum(v for _, v in lens)
    lens = [(l, v / tot) for l, v in lens]
    return lex, tr, lens

def metrics_of_lines(lines_or_toks):
    """Единая линейка: см. scripts/lib/metrics.py (своих формул не держим)."""
    xs = lines_or_toks
    if xs and isinstance(xs[0], list):
        xs = [w for l in xs for w in l]
    m = C.metrics(list(xs))
    m["bnd"], m["inn"] = m["boundary"], m["within"]
    return m

def gen(lex, tr, lens, C=100, r=0.30, eps=0.0, ntok=35200, seed=1, maxlen=9):
    rnd = random.Random(seed)
    closed = lex[:C]
    openw = [w for w, _ in lex[C:]]
    by_first = collections.defaultdict(list)
    for w in openw:
        by_first[w[0]].append(w)
    queue = list(openw)
    rnd.shuffle(queue)
    firsts = sorted(by_first)
    last = None
    out = []
    for _ in range(ntok):
        rnd.choices([l for l, _ in lens], [p for _, p in lens])[0]
        if last is None or last not in tr or rnd.random() < eps:
            g = rnd.choice(firsts)
        else:
            dist = tr[last]
            g = rnd.choices(list(dist), list(dist.values()))[0]
        pool = by_first.get(g) or by_first[rnd.choice(firsts)]
        w = pool[rnd.randrange(len(pool))] if rnd.random() > r else closed[rnd.randrange(len(closed))][0]
        if len(w) > maxlen:
            w = w[:maxlen]
        out.append(w)
        last = w[-1]
    return out

def score(m):
    from scripts.lib.core.canon import EVA as MS  # единственный источник
    d = []
    for k, v in MS.items():
        dv = m[k]
        d.append(abs(dv - v) / max(1e-9, abs(v)))
    return sum(d) / len(d), max(d)

def main():
    lex, tr, lens = load()
    best = []
    grid = []
    for nc in (60, 100, 150):
        for r in (0.15, 0.30, 0.45):
            for eps in (0.0, 0.10, 0.25):
                grid.append((nc, r, eps))
    for nc, r, eps in grid:
        toks = gen(lex, tr, lens, C=nc, r=r, eps=eps)
        m = metrics_of_lines(toks)
        s, mx = score(m)
        best.append((s, mx, nc, r, eps, m))
        print("C=%-4d r=%.2f eps=%.2f | мср %.3f макс %.3f | типы %d гап %.0f%% дл %.2f h2 %.2f прод %.2f топ %.1f вн %.2f ст %.3f" % (
            nc, r, eps, s, mx, m["types"], m["hapax"], m["length"], m["h2"], m["succ"], m["top10"], m["within"], m["boundary"]), flush=True)
    best.sort()
    rep.note("\nлучшее:")
    for b in best[:3]:
        print("  мср %.3f макс %.3f при C=%d r=%.2f eps=%.2f" % (b[0], b[1], b[2], b[3], b[4]))
        print("   ", {k: round(v, 3) for k, v in b[5].items()})
    from scripts.lib.core.canon import EVA as _EVA
    print(" рукопись:", _EVA)
    with open(R.raw_path(R.RAW_TUNE), "w", encoding="utf-8") as f:
        json.dump([{k: v for k, v in zip(("score", "max", "C", "r", "eps", "m"), b)} for b in best[:5]],
                  f, ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
