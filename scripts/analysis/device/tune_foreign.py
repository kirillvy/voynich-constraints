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
"""Проверка: зависит ли пригодность устройства от выбора корпуса-источника.
Устройство (список слов + таблица переходов + распределение длин строк) строится
из текста-источника, затем те же параметры перебора, что и в tune_grid.py.
"""
import collections, importlib.util, json, random, re, sys
import corpus

def load(name, path):
    spec = importlib.util.spec_from_file_location(name, _repo(path))
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m); return m

C = load("C", _repo("metrics.py"))

MS = dict(types=7045, hapax=68.0, length=4.98, h2=2.32,
          succ=12.78, top10=35.6, within=1.667, boundary=0.164)


def corpus_words(path):
    raw = open(corpus.path(path), encoding="utf-8").read()
    return [w.lower() for w in re.findall(r"[A-Za-z]+", raw)]


def build(words, lo=6, hi=12):
    lines, i = [], 0
    while i < len(words):
        k = lo + (i % (hi - lo + 1))
        lines.append(words[i:i + k]); i += k
    freq = collections.Counter(w for l in lines for w in l)
    lex = sorted(freq.items(), key=lambda x: -x[1])
    tr = collections.defaultdict(dict)
    raw = collections.defaultdict(collections.Counter)
    for l in lines:
        for a, b in zip(l, l[1:]):
            raw[a[-1]][b[0]] += 1
    for a, d in raw.items():
        s = sum(d.values())
        tr[a] = {b: v / s for b, v in d.items()}
    lens = [len(l) for l in lines]
    return lex, tr, lens


def gen(lex, tr, lens, Cc, r, eps, share, seed=1, nlines=4100):
    R = random.Random(seed)
    closed = [w for w, _ in lex[:Cc]]
    openq = [w for w, _ in lex[Cc:]]
    R.shuffle(openq)
    byf = collections.defaultdict(list)
    for w in openq:
        byf[w[0]].append(w)
    out, prev = [], "a"
    while len(out) < nlines:
        n = R.choice(lens); ws = []
        for _ in range(n):
            d = tr.get(prev); ch = None
            if d and R.random() >= eps:
                rr = R.random(); acc = 0.0
                for y, p in d.items():
                    acc += p
                    if rr <= acc: ch = y; break
            if ch is None:
                live = [k for k, v in byf.items() if v]
                if live:
                    ch = R.choices(live, weights=[len(byf[k]) for k in live])[0]
                else:
                    ch = R.choice(closed)[0]
            pool = [x for x in closed if x[0] == ch]
            if pool and R.random() < share:
                ws.append(R.choice(pool)); prev = ws[-1][-1]
            else:
                avail = byf.get(ch, [])
                if avail:
                    w = avail.pop(); ws.append(w); prev = w[-1]
                    if R.random() < r: byf[ch].append(w)
                else:
                    w = R.choice(pool or closed); ws.append(w); prev = w[-1]
        out.append(ws)
    return out


def score(m):
    d = {k: abs(m[k] - v) / abs(v) for k, v in MS.items()}
    return sum(d.values()) / len(d), max(d.values())


def main():
    sources = [("рукопись (device/*.tsv)", None), ("Cucina", "cucina.txt"),
               ("Martino", "martino_clean.txt"), ("Плиний", "pliny.txt")]
    rows = []
    for name, path in sources:
        if path is None:
            lex, tr, lens = [], collections.defaultdict(dict), []
            for line in open("device/lexicon.tsv", encoding="utf-8"):
                p = line.rstrip("\n").split("\t")
                if len(p) >= 3 and p[0] != "word":
                    lex.append((p[0], int(p[1])))
            lex.sort(key=lambda x: -x[1])
            for line in open("device/transitions.tsv", encoding="utf-8"):
                p = line.rstrip("\n").split("\t")
                if len(p) == 4 and p[0] != "last_glyph":
                    tr[p[0]][p[1]] = float(p[3])
            for line in open("device/lengths.tsv", encoding="utf-8"):
                p = line.rstrip("\n").split("\t")
                if len(p) == 2 and p[0] != "words_per_line":
                    lens += [int(p[0])] * int(p[1])
        else:
            lex, tr, lens = build(corpus_words(path))
        best = None
        for Cc in (100, 200):
            for r in (0.30,):
                for eps in (0.10,):
                    for share in (0.35, 0.55):
                        L = gen(lex, tr, lens, Cc, r, eps, share)
                        m = C.metrics([w for l in L for w in l])
                        s, mx = score(m)
                        if best is None or s < best[0]:
                            best = (s, mx, Cc, r, eps, share, m)
        s, mx, Cc, r, eps, share, m = best
        rows.append((name, len(lex), s, mx, m))
        print("%-22s типов в источнике %5d | мср %.3f макс %.3f | %d %.0f%% %.2f %.2f %.1f %.1f %.2f %.3f" % (
            name, len(lex), s, mx, m["types"], m["hapax"], m["length"], m["h2"],
            m["succ"], m["top10"], m["within"], m["boundary"]), flush=True)
    print("рукопись:                       7045 |           |     | 7045 68% 4.98 2.32 12.78 35.6 1.67 0.164")
    json.dump([dict(source=n, types=l, score=s, max=mx, m=m) for n, l, s, mx, m in rows],
              open("results/raw/tune_sources.json", "w"), ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
