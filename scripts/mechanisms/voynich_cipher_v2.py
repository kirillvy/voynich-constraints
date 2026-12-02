# --- path bootstrap: скрипты переехали в scripts/, общие модули в scripts/lib ---
import os as _os, sys as _sys
def _repo(name):
    import os as _o
    here = _o.path.dirname(_o.path.abspath(__file__))
    for d in ("lib", "mechanisms", "analysis", "experiments", "corpora"):
        q = _o.path.join(here, "..", d, name)
        if _o.path.exists(q): return q
    return name
_sys.path.insert(0, _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "..", "lib"))
"""Омофоны той же длины + настоящая таблица стыка; латынь и рецептарий."""
import collections, random
import voynich_cipher_compare as C
import voynich_syllables as S

ms = [t for p in S.load_manuscript().values() for t in p]
cnt = collections.Counter(s for t in ms for s in S.syllabify(t))
TWO = [s for s, _ in cnt.most_common() if len(s) == 2]
THREE = [s for s, _ in cnt.most_common() if len(s) == 3]

TAB = collections.defaultdict(dict)
for line in open("device/transitions.tsv", encoding="utf-8"):
    p = line.rstrip("\n").split("\t")
    if len(p) < 4 or p[0] == "last_glyph":
        continue
    TAB[p[0]][p[1]] = float(p[3])

def pick(rnd, dist):
    r = rnd.random(); acc = 0
    for g, p in dist.items():
        acc += p
        if r <= acc:
            return g
    return next(iter(dist))

def encode(words, codes, homs=1, table=None, seed=11):
    rnd = random.Random(seed); tab = {}; out = []; prev = None
    for w in words:
        syl = S.syllabify(w); ws = []
        for k, s in enumerate(syl):
            if s not in tab:
                i = len(tab)
                tab[s] = [codes[(i + j * 37) % len(codes)] for j in range(homs)]
            if k == 0 and table and prev:
                g = pick(rnd, table.get(prev, {"o": 1.0}))
                cand = [c for c in tab[s] if c[0] == g] or [c for c in codes if c[0] == g]
                ws.append(rnd.choice(cand) if cand else rnd.choice(tab[s]))
            else:
                ws.append(rnd.choice(tab[s]))
        out.append("".join(ws)); prev = ws[-1][-1] if ws else None
    return out

if __name__ == "__main__":
    lat = [C.norm(w) for w in (open("data/cato.txt", encoding="utf-8").read() + " " +
           open("data/latin.txt", encoding="utf-8").read()).split() if C.norm(w)][:34960]
    it = [C.norm(w) for w in open("data/cucina.txt", encoding="utf-8").read().split() if C.norm(w)]
    C.show("РУКОПИСЬ", dict(types=7109, hapax=68, length=4.97, h2=1.878, succ=5.45,
                            top10=36.0, within=1.667, boundary=0.206))
    for name, ws in [("латынь", lat), ("рецептарий", it)]:
        print("--- %s (%d слов)" % (name, len(ws)))
        C.show("  2-значные %d кодов" % len(TWO), C.metrics(encode(ws, TWO)))
        C.show("  2-значные + 2 омофона", C.metrics(encode(ws, TWO, homs=2)))
        C.show("  2-значные + 2 омофона + таблица", C.metrics(encode(ws, TWO, homs=2, table=TAB)))
        C.show("  3-значные %d кодов" % len(THREE), C.metrics(encode(ws, THREE)))
        C.show("  3-значные + 2 омофона + таблица", C.metrics(encode(ws, THREE, homs=2, table=TAB)))
