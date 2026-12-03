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
"""Колесо v2: слот-таблица (префикс + корень + гласная + хвост), как в EVA,
плюс таблица переходов на стыке слов.

Отличия от v1:
  * нет пустого начала: слово всегда начинается со слота;
  * «qo», «o», «y», «ai» — префиксы, за ними обязательно согласный корень,
    поэтому не бывает «qooy»/«iiin», зато бывает «qokeedy»;
  * гласная и хвост — из узкого набора (2-3 варианта на слот), что поднимает
    связь внутри слова до уровня рукописи.

Запуск: python3 wheel_final.py
"""
import json, corpus, math, random, re, collections, statistics as st

EVA = "data/eva_lines.jsonl"
PRE = ["", "qo", "o", "y", "ai", "a", "ot", "ok", "ol", "ch", "sh", "d", "s"]
CORE = ["k", "t", "p", "l", "r", "m", "d", "s", "ch", "sh", "n", "q", "c"]
import inventory as _inv  # единый инвентарь слогов
VOW = _inv.VOW
SUF = ["", "dy", "edy", "aiin", "iin", "ol", "or", "ar", "al", "y", "am",
       "ey", "l", "n", "s"]
TABLE = {"r": "a", "s": "a", "o": "l", "l": "k", "d": "y", "t": "o"}
AVOID = {"y": "a"}

# ------------------------------------------------------------------ метрики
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

def mi(ps, nulls=3):
    n = len(ps)
    if not n:
        return 0.0
    ax = collections.Counter(a for a, b in ps)
    by = collections.Counter(b for a, b in ps)
    ab = collections.Counter(ps)
    real = sum(c / n * math.log2(c * n / (ax[a] * by[b]))
               for (a, b), c in ab.items())
    out = []
    for _ in range(nulls):
        ys = [b for a, b in ps]
        random.shuffle(ys)
        c = collections.Counter(zip([a for a, b in ps], ys))
        out.append(sum(q / n * math.log2(q * n / (ax[a] * by[b]))
                       for (a, b), q in c.items()))
    return real - st.mean(out)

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
    W = sum(n for n, h in hs) or 1
    succ = sum(n * 2 ** h for n, h in hs) / W
    tot = sum(bi.values())
    top = sum(q for _, q in bi.most_common(10)) / tot * 100
    bnd = mi([(a[-1], b[0]) for l in lines for a, b in zip(l, l[1:]) if a and b])
    inn = mi([(x, y) for l in lines for w in l for x, y in zip(w, w[1:])])
    print("%-16s типов %5d  гапакс %3.0f%%  длина %4.2f  продолж %4.2f  "
          "топ10 %3.0f%%  |  стык %+.3f  внутри %.2f"
          % (name, len(c),
             100 * sum(1 for w, q in c.items() if q == 1) / len(c),
             st.mean([len(w) for w in toks]), succ, top, bnd, inn))
    return dict(types=len(c), hapax=100*sum(1 for w, q in c.items() if q == 1)/len(c),
                length=st.mean([len(w) for w in toks]), succ=succ, top10=top,
                bnd=bnd, inn=inn)

# ------------------------------------------------------------------ генератор
def gen(n_lines=4100, skew=1.2, two=0.45, eps=0.20, seed=7):
    rnd = random.Random(seed)
    def w(seq):
        return [1.0 / (i + 1) ** skew for i in range(len(seq))]
    wp, wc, wv, ws = w(PRE), w(CORE), w(VOW), w(SUF)
    out = []
    for _ in range(n_lines):
        n = rnd.choice([4, 5, 6, 7, 7, 8, 8, 9, 9, 10, 11, 12])
        ws_line = []
        last = ""
        for _ in range(n):
            p = rnd.choices(PRE, wp)[0]
            if last and rnd.random() < eps and last in TABLE:
                p = TABLE[last]
            elif last and rnd.random() < eps and last in AVOID:
                p = rnd.choice([x for x in PRE if x[:1] != AVOID[last]])
            wrd = p + rnd.choices(CORE, wc)[0] + rnd.choices(VOW, wv)[0]
            wrd += rnd.choices(SUF, ws)[0]
            if rnd.random() < two:
                wrd += rnd.choices(CORE, wc)[0] + rnd.choices(VOW, wv)[0]
                wrd += rnd.choices(SUF, ws)[0]
            ws_line.append(wrd)
            last = wrd[-1]
        out.append(ws_line)
    return out

if __name__ == "__main__":
    random.seed(1)
    report("РУКОПИСЬ", load_voynich())
    for skew in (1.0, 1.2, 1.4):
        for two in (0.35, 0.45, 0.55):
            report("s%.1f t%.2f" % (skew, two), gen(skew=skew, two=two))
