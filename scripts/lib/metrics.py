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
"""Три способа шифровать и замер: какой ближе к рукописи.

1. Гомофоническая замена: буква -> один из четырёх слогов; пробел по счёту.
2. Силлабарий: слог латинского текста -> один слог-шифр; пробел после слога.
3. Полиалфавит: код буквы зависит от позиции (сдвиг алфавита по кругу).

Плюс вариант «без удвоения»: удвоенные буквы схлопываются до одной.

Замер тот же, что на рукописи: типы, гапакс, длина, h2, продолжения,
топ-10 биграмм, MI внутри слова, MI на стыке.
"""
import math, random, collections
import syllables as S

# Пересчитано baseline.py (одна выгрузка, одна функция метрик).
try:
    from canon import EVA as REF          # единственный источник (scripts/lib/canon.py)
except ImportError:                        # скрипт запущен из чужого каталога
    REF = dict(types=7045, hapax=68.0, length=4.98, h2=2.32,
               succ=8.23, top10=35.6, within=1.67, boundary=0.164)

POOL = ["chet", "chedy", "chol", "chor", "daiin", "dar", "dal", "dan",
        "okaiin", "okal", "okeol", "okar", "qokaiin", "qokeol", "qokar",
        "shol", "shedy", "shaiin", "otaiin", "otedy", "otol", "ar", "or",
        "al", "dy", "ol", "aiin", "iin", "ey", "ai", "ee", "ok", "qo",
        "dai", "te", "ko", "ke", "po", "py", "lo", "lp", "ry", "ro"]
AL = "abcdefghilmnopqrstuvx"


def norm(t):
    t = t.lower().replace("v", "u").replace("j", "i")
    return "".join(c for c in t if c in AL)


def collapse(t):
    out = []
    for c in t:
        if not out or out[-1] != c:
            out.append(c)
    return "".join(out)


def enc_homophone(text, H, space=2, seed=1):
    rnd = random.Random(seed)
    toks, cur = [], []
    for ch in text:
        cur.append(H[ch][rnd.randrange(4)])
        if len(cur) >= rnd.choice((1, space)):
            toks.append("".join(cur))
            cur = []
    if cur:
        toks.append("".join(cur))
    return toks


def enc_syllabary(text, table, seed=1):
    rnd = random.Random(seed)
    out = []
    for w in text.split():
        for s in S.syllabify(w):
            out.append(rnd.choice(table.get(s, ["daiin"])))
    return out


def enc_poly(text, tabs, k=3, seed=1):
    toks, cur = [], []
    for i, ch in enumerate(text):
        tab = tabs[(i // 4) % k]
        cur.append(tab[ch])
        if len(cur) >= 2:
            toks.append("".join(cur))
            cur = []
    if cur:
        toks.append("".join(cur))
    return toks


def metrics(toks):
    flat = "".join(toks)
    n = len(toks)
    cnt = collections.Counter(toks)
    hap = sum(1 for w, c in cnt.items() if c == 1)
    # h2 по всем соседним парам букв
    pairs = collections.Counter()
    for a, b in zip(flat, flat[1:]):
        pairs[(a, b)] += 1
    single = collections.Counter(flat)
    tot = sum(pairs.values())
    # знаменатель для P(b|a) — сколько раз a вообще имеет следующую букву
    # (последний символ текста пары не образует)
    den_h2 = collections.Counter(flat[:-1])
    h2 = 0.0
    for (a, b), c in pairs.items():
        p = c / tot
        h2 -= p * math.log2(c / den_h2[a])
    # условная энтропия H(первый глиф | последний глиф) — для 2^H («продолжений»)
    # и собственная MI на стыке (с поправкой на смещение малой выборки)
    b = collections.Counter()
    for w1, w2 in zip(toks, toks[1:]):
        b[(w1[-1], w2[0])] += 1
    tb = sum(b.values())
    # знаменатель для P(первая буква | последняя буква) — сколько СЛОВ кончается
    # на x, а не сколько раз x встречается во всём тексте (прежняя ошибка)
    ends = collections.Counter(w[-1] for w in toks[:-1])
    cond = 0.0
    for (x, y), c in b.items():
        cond -= (c / tb) * math.log2(c / ends[x])
    def _mi(counter, n):
        L = collections.Counter(); Rh = collections.Counter()
        for (x, y), c in counter.items():
            L[x] += c; Rh[y] += c
        v = 0.0
        for (x, y), c in counter.items():
            q = c / n
            v += q * math.log2(q / ((L[x] / n) * (Rh[y] / n)))
        return v
    # MI внутри слова и на стыке
    def mi(counter, left, right, N):
        s = 0.0
        for (a, bb), c in counter.items():
            pa, pb = left[a] / N, right[bb] / N
            p = c / N
            s += p * math.log2(p / (pa * pb))
        return s
    wi, wl, wr = collections.Counter(), collections.Counter(), collections.Counter()
    for w in toks:
        for a, b2 in zip(w, w[1:]):
            wi[(a, b2)] += 1
            wl[a] += 1
            wr[b2] += 1
    within = mi(wi, wl, wr, max(1, sum(wi.values())))
    bound = _mi(b, tb)
    if tb > 200:
        Rg = random.Random(17)
        a = [w1[-1] for w1, w2 in zip(toks, toks[1:])]
        c2 = [w2[0] for w1, w2 in zip(toks, toks[1:])]
        nulls = []
        for _ in range(6):
            Rg.shuffle(c2)
            nulls.append(_mi(collections.Counter(zip(a, c2)), tb))
        bound -= sum(nulls) / len(nulls)
    top = sum(c for _, c in pairs.most_common(10)) / tot * 100
    return dict(types=len(cnt), hapax=100 * hap / len(cnt), length=len(flat) / n,
                h2=h2, succ=2 ** cond, top10=top, within=within, boundary=bound)


def show(name, m):
    print("%-26s типы %5d  гапакс %4.0f%%  длина %4.2f  h2 %4.2f  продолж %4.2f  топ10 %4.1f%%  внутри %5.2f  стык %5.3f" % (
        name, m["types"], m["hapax"], m["length"], m["h2"], m["succ"], m["top10"], m["within"], m["boundary"]))


def main():
    text = collapse("") if False else None
    import os as _o
    _p = _o.path.join(_o.path.dirname(_o.path.dirname(_o.path.dirname(_o.path.abspath(__file__)))),
                      "data", "corpora", "cato.txt")
    raw = open(_p, encoding="utf-8").read()
    words = [norm(w) for w in raw.split() if norm(w)]
    plain = " ".join(words)
    letters = plain.replace(" ", "")
    print("проверка:", "(эталон)" , REF)
    print("%-26s типы %5d  гапакс %4.0f%%  длина %4.2f  h2 %4.2f  продолж %4.2f  топ10 %4.1f%%  внутри %5.2f  стык %5.3f" % (
        "РУКОПИСЬ", 7045, 68, 4.98, 2.32, 8.23, 36.0, 1.667, 0.164))

    H = {ch: POOL[(i * 4) % len(POOL):(i * 4) % len(POOL) + 4] for i, ch in enumerate(AL)}
    for ch in AL:
        if len(H[ch]) < 4:
            H[ch] = (H[ch] * 4)[:4]
    show("1 гомофоны", metrics(enc_homophone(letters, H)))
    show("1 гомофоны, без удвоения", metrics(enc_homophone(collapse(letters), H)))

    syl = collections.Counter()
    for w in words:
        for s in S.syllabify(w):
            syl[s] += 1
    top = [s for s, _ in syl.most_common(60)]
    table = {s: [top[i % 60], top[(i + 17) % 60]] for i, s in enumerate(top)}
    show("2 силлабарий", metrics(enc_syllabary(plain, table)))
    show("2 силлабарий, без удвоения", metrics(enc_syllabary(collapse(letters), table)))

    tabs = []
    for k in range(3):
        tabs.append({ch: POOL[(i + 7 * k) % len(POOL)] for i, ch in enumerate(AL)})
    show("3 полиалфавит", metrics(enc_poly(letters, tabs)))
    show("3 полиалфавит, без удвоения", metrics(enc_poly(collapse(letters), tabs)))


if __name__ == "__main__":
    main()
