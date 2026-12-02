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
"""Шаг (1): таблица стыка, выведенная из самой рукописи на уровне кодов.
Свип λ — доля слов, у которых первый код выбирается по таблице.
Итог: стык вытягивается максимум до 0.070 при 0.206, а омофоны рушат внутри 1.66→1.09."""
import collections, random
import voynich_cipher_compare as C
import voynich_syllables as S

ms = [t for p in S.load_manuscript().values() for t in p]
cnt = collections.Counter(s for t in ms for s in S.syllabify(t))
BASE = [s for s, _ in cnt.most_common(30)]
pool2 = [s for s, _ in cnt.most_common() if len(s) == 2 and s not in BASE]
pool3 = [s for s, _ in cnt.most_common() if len(s) == 3 and s not in BASE]
VAR = {}
for i, s in enumerate(BASE):
    pool = pool2 if len(s) == 2 else pool3
    VAR[s] = [s, pool[(i * 7) % len(pool)], pool[(i * 7 + 23) % len(pool)]]
tab = collections.defaultdict(collections.Counter)
for t in ms:
    syl = S.syllabify(t)
    if syl:
        tab[syl[-1]][syl[0]] += 1
tot = {k: sum(v.values()) for k, v in tab.items()}

def pick(rnd, prev):
    if prev not in tab:
        return None
    r = rnd.random() * tot[prev]; acc = 0
    for s, c in tab[prev].items():
        acc += c
        if r <= acc:
            return s
    return None

if __name__ == "__main__":
    raw = (open("data/cato.txt", encoding="utf-8").read() + " " +
           open("data/latin.txt", encoding="utf-8").read())
    words = [C.norm(w) for w in raw.split() if C.norm(w)][:34960]

    def encode(lam, seed=5):
        rnd = random.Random(seed); out = []; prev = None
        for w in words:
            ws = []
            for k, s in enumerate(S.syllabify(w)):
                code = s if s in VAR else BASE[hash(s) % len(BASE)]
                alts = VAR[code]
                if k == 0 and prev is not None and lam > 0 and rnd.random() < lam:
                    want = pick(rnd, prev)
                    cand = [c for c in alts if want and c[0] == want[0]]
                    ws.append(rnd.choice(cand) if cand else rnd.choice(alts))
                else:
                    ws.append(rnd.choice(alts))
            out.append("".join(ws)); prev = ws[-1][-1] if ws else None
        return out

    C.show("РУКОПИСЬ", dict(types=7109, hapax=68, length=4.97, h2=1.878, succ=5.45,
                            top10=36.0, within=1.667, boundary=0.206))
    for lam in (0.0, 0.25, 0.5, 0.75, 1.0):
        C.show("λ=%.2f" % lam, C.metrics(encode(lam)))
