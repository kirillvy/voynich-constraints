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
"""Колесо Войнича: генератор текста средневековым устройством + батарея метрик.

Идея: три обода (начало / гласная / конец) и указатель, который на каждом шаге
проваливается в одну из корзин.  Слово = 1-2 слога.  Пробел = конец слова.

Сравнение с рукописью по шести числам, которые не зависят от языка-источника:
    типы, доля гапаксов, средняя длина, h2, продолжений на глиф, топ-10 биграмм,
    и MI на стыке слов (то, что отличает рукопись от любой прозы).

Запуск:  python3 wheel.py
"""
import json, corpus, math, random, re, collections, statistics as st

EVA = "data/eva_lines.jsonl"
ORDER = 5          # берём порядок 5 как сжатый компромисс
SEED = 1

# ---------------------------------------------------------------- корпус
def clean(tok):
    t = re.sub(r"<[^>]*>", "", tok)
    t = re.sub(r"\[[^\]]*\]", "", t)
    t = t.replace(",", ".").replace(";", ".").replace("?", ".")
    return [w.lower() for w in re.sub(r"[^a-zA-Z.]", ".", t).split(".") if w]

def load_voynich():
    recs = [json.loads(l) for l in open(corpus.path(EVA))]
    recs = [r for r in recs if r.get("line_type") == "paragraph"]
    lines = [[w for w in clean(r.get("text_clean") or "") if w] for r in recs]
    return [l for l in lines if len(l) >= 2]

# ---------------------------------------------------------------- устройство
ONS = ["ch", "sh", "qo", "d", "o", "s", "y", "ot", "ok", "ol", "ai", "q",
       "t", "p", "k", "l", "r", "m"]
VOW = ["e", "o", "a", "i"]
COD = ["l", "n", "r", "y", "m", "s", ""]

def wheel(n_lines=4100, on=ONS, vow=VOW, cod=COD, skew=1.5, two_syll=0.5,
          seed=SEED):
    rnd = random.Random(seed)
    w_on = [1.0 / (i + 1) ** skew for i in range(len(on))]
    w_vow = [1.0 / (i + 1) ** skew for i in range(len(vow))]
    w_cod = [1.0 / (i + 1) ** skew for i in range(len(cod))]
    out = []
    for _ in range(n_lines):
        n = rnd.choice([4, 5, 6, 7, 7, 8, 8, 9, 9, 10, 11, 12])
        ws = []
        for _ in range(n):
            w = rnd.choices(on, w_on)[0] + rnd.choices(vow, w_vow)[0]
            if rnd.random() < 0.55:
                w += rnd.choices(cod, w_cod)[0]
            if rnd.random() < two_syll:
                w += rnd.choices(on, w_on)[0] + rnd.choices(vow, w_vow)[0]
                if rnd.random() < 0.55:
                    w += rnd.choices(cod, w_cod)[0]
            ws.append(w)
        out.append(ws)
    return out

# ---------------------------------------------------------------- метрики
def mi(ps):
    """MI(a; b) с поправкой на перемешивание (та же выборка, 5 нулей)."""
    n = len(ps)
    if not n:
        return 0.0
    ax = collections.Counter(a for a, b in ps)
    by = collections.Counter(b for a, b in ps)
    ab = collections.Counter(ps)
    real = sum(c / n * math.log2(c * n / (ax[a] * by[b]))
               for (a, b), c in ab.items())
    nulls = []
    for _ in range(5):
        ys = [b for a, b in ps]
        random.shuffle(ys)
        nulls.append(sum(c / n * math.log2(c * n / (ax[a] * by[b]))
                         for (a, b), c in collections.Counter(
                             zip([a for a, b in ps], ys)).items()))
    return real - st.mean(nulls)

def pairs_of(lines):
    """пары (последний символ, первый символ) на стыке слов."""
    ps = []
    for l in lines:
        for a, b in zip(l, l[1:]):
            if a and b:
                ps.append((a[-1], b[0]))
    return ps

def inside_pairs(lines):
    ps = []
    for l in lines:
        for w in l:
            ps.extend(zip(w, w[1:]))
    return ps

def report(name, lines):
    toks = [w for l in lines for w in l]
    c = collections.Counter(toks)
    cur = collections.Counter()
    bi = collections.Counter()
    for s in ["".join(l) for l in lines]:
        for a, b in zip(s, s[1:]):
            cur[a] += 1
            bi[(a, b)] += 1
    hs = []
    for g, n in cur.items():
        if n < 200:
            continue
        row = [q for (a, b), q in bi.items() if a == g]
        ss = sum(row)
        hs.append((n, -sum(q / ss * math.log2(q / ss) for q in row)))
    W = sum(n for n, h in hs)
    succ = sum(n * 2 ** h for n, h in hs) / W
    tot = sum(bi.values())
    top10 = sum(q for _, q in bi.most_common(10)) / tot * 100
    print("%-12s типов %5d  гапакс %3.0f%%  длина %4.2f  "
          "продолж %4.2f  топ10 %3.0f%%  |  стык %.3f  внутри %.3f"
          % (name, len(c),
             100 * sum(1 for w, q in c.items() if q == 1) / len(c),
             st.mean([len(w) for w in toks]), succ, top10,
             mi(pairs_of(lines)), mi(inside_pairs(lines))))

if __name__ == "__main__":
    random.seed(SEED)
    report("РУКОПИСЬ", load_voynich())
    for skew in (1.0, 1.5, 2.0):
        report("колесо %.1f" % skew, wheel(skew=skew))
