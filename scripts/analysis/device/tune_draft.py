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
"""Подбор параметров устройства (список + табличка + очередь) под 8 чисел рукописи.
Генерация только из device/*.tsv, без обращения к тексту рукописи.
"""
import collections, json, math, random, sys


def load():
    lex = []
    for line in open("device/lexicon.tsv", encoding="utf-8"):
        p = line.rstrip("\n").split("\t")
        if len(p) < 3 or p[0] == "word":
            continue
        try:
            lex.append((p[0], int(p[1])))
        except ValueError:
            continue
    lex.sort(key=lambda x: -x[1])
    tr = collections.defaultdict(dict)
    for line in open("device/transitions.tsv", encoding="utf-8"):
        p = line.rstrip("\n").split("\t")
        if len(p) < 4 or p[0] == "last_glyph":
            continue
        try:
            tr[p[0]][p[1]] = float(p[3])
        except ValueError:
            pass
    lens = []
    for line in open("device/lengths.tsv", encoding="utf-8"):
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


def metrics(toks):
    flat = "".join(toks)
    n = len(toks)
    cnt = collections.Counter(toks)
    hap = sum(1 for c in cnt.values() if c == 1)
    pairs = collections.Counter(zip(flat, flat[1:]))
    single = collections.Counter(flat)
    tot = sum(pairs.values())
    h2 = 0.0
    for (a, b), c in pairs.items():
        h2 -= (c / tot) * math.log2(c / single[a])
    b = collections.Counter((w1[-1], w2[0]) for w1, w2 in zip(toks, toks[1:]))
    hb = 0.0
    tb = sum(b.values())
    for (x, y), c in b.items():
        hb -= (c / tb) * math.log2(c / single[x])
    def mi(counter, left, right, N):
        s = 0.0
        for (a, bb), c in counter.items():
            s += (c / N) * math.log2((c / N) / ((left[a] / N) * (right[bb] / N)))
        return s
    wi, wl, wr = collections.Counter(), collections.Counter(), collections.Counter()
    for w in toks:
        for a, b2 in zip(w, w[1:]):
            wi[(a, b2)] += 1; wl[a] += 1; wr[b2] += 1
    within = mi(wi, wl, wr, max(1, sum(wi.values())))
    bi, bl, br = collections.Counter(), collections.Counter(), collections.Counter()
    for w1, w2 in zip(toks, toks[1:]):
        bi[(w1[-1], w2[0])] += 1; bl[w1[-1]] += 1; br[w2[0]] += 1
    bound = mi(bi, bl, br, max(1, sum(bi.values())))
    top = sum(c for _, c in pairs.most_common(10)) / tot * 100
    return dict(types=len(cnt), hapax=100 * hap / len(cnt), length=len(flat) / n,
                h2=h2, succ=2 ** hb, top10=top, within=within, boundary=bound)


MS = dict(types=7121, hapax=68.0, length=4.98, h2=2.32, succ=12.78, top10=35.6, within=1.667, boundary=0.171)


def gen(lex, tr, lens, C=100, r=0.30, eps=0.0, ntok=35200, seed=1, maxlen=9):
    rnd = random.Random(seed)
    closed = lex[:C]
    openw = [w for w, _ in lex[C:]]
    by_first = collections.defaultdict(list)
    for w in openw:
        by_first[w[0]].append(w)
    queue = list(openw)
    rnd.shuffle(queue)
    pos = 0
    firsts = sorted(by_first)
    last = None
    out = []
    for _ in range(ntok):
        L = rnd.choices([l for l, _ in lens], [p for _, p in lens])[0]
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
    d = []
    for k, v in MS.items():
        dv = m[k]
        d.append(abs(dv - v) / max(1e-9, abs(v)))
    return sum(d) / len(d), max(d)


def main():
    lex, tr, lens = load()
    best = []
    grid = []
    for C in (60, 100, 150):
        for r in (0.15, 0.30, 0.45):
            for eps in (0.0, 0.10, 0.25):
                grid.append((C, r, eps))
    for C, r, eps in grid:
        toks = gen(lex, tr, lens, C=C, r=r, eps=eps)
        m = metrics(toks)
        s, mx = score(m)
        best.append((s, mx, C, r, eps, m))
        print("C=%-4d r=%.2f eps=%.2f | мср %.3f макс %.3f | типы %d гап %.0f%% дл %.2f h2 %.2f прод %.2f топ %.1f вн %.2f ст %.3f" % (
            C, r, eps, s, mx, m["types"], m["hapax"], m["length"], m["h2"], m["succ"], m["top10"], m["within"], m["boundary"]), flush=True)
    best.sort()
    print("\nлучшее:")
    for b in best[:3]:
        print("  мср %.3f макс %.3f при C=%d r=%.2f eps=%.2f" % (b[0], b[1], b[2], b[3], b[4]))
        print("   ", {k: round(v, 3) for k, v in b[5].items()})
    print(" рукопись:", MS)
    json.dump([{k: (v if not isinstance(v, dict) else v) for k, v in zip(("score", "max", "C", "r", "eps", "m"), b)} for b in best[:5]],
              open("results/raw/tune.json", "w"), ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
