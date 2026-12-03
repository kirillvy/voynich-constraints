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
"""Колесо + таблица переходов: генератор в духе XV века и проверка на семи числах.

Устройство:
  * КОЛЕСО  — три обода (начало / гласная / конец), указатель проваливается
              в корзину; слово = 1-2 слога.
  * ТАБЛИЦА — записанные правила «чем кончилось слово -> чем начинать
              следующее»: слабое предпочтение, а не жёсткая связь.

Цель: подобрать такие настройки, при которых все семь чисел совпадают
с рукописью одновременно (а не по одному).

Запуск: python3 wheel_table.py            # подбор + отчёт
        python3 wheel_table.py --gen 200   # сгенерировать строки
"""
import json, corpus, math, random, re, collections, statistics as st, sys

EVA = "data/eva_lines.jsonl"

ONS_FULL = ["ch", "sh", "qo", "d", "o", "s", "y", "ot", "ok", "ol", "ai", "q",
            "t", "p", "k", "l", "r", "m", "cth", "ckh", "dy", "in", "ar", "al"]
VOW = ["e", "o", "a", "i"]
COD = ["l", "n", "r", "y", "m", "s", ""]

# ------------------------------------------------------------- измерения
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

def boundary_pairs(lines):
    return [(a[-1], b[0]) for l in lines for a, b in zip(l, l[1:]) if a and b]

def inside_pairs(lines):
    return [(x, y) for l in lines for w in l for x, y in zip(w, w[1:])]

def metrics(lines):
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
    return dict(types=len(c),
                hapax=100 * sum(1 for w, q in c.items() if q == 1) / len(c),
                length=st.mean([len(w) for w in toks]),
                succ=succ, top10=top10,
                bnd=mi(boundary_pairs(lines)),
                inn=mi(inside_pairs(lines)))

# ------------------------------------------------------------- устройство
def wheel_lines(n_lines, ons, skew, two_syll, seed):
    rnd = random.Random(seed)
    wo = [1.0 / (i + 1) ** skew for i in range(len(ons))]
    wv = [1.0 / (i + 1) ** skew for i in range(len(VOW))]
    wc = [1.0 / (i + 1) ** skew for i in range(len(COD))]
    out = []
    for _ in range(n_lines):
        n = rnd.choice([4, 5, 6, 7, 7, 8, 8, 9, 9, 10, 11, 12])
        ws = []
        for _ in range(n):
            w = rnd.choices(ons, wo)[0] + rnd.choices(VOW, wv)[0]
            if rnd.random() < 0.55:
                w += rnd.choices(COD, wc)[0]
            if rnd.random() < two_syll:
                w += rnd.choices(ons, wo)[0] + rnd.choices(VOW, wv)[0]
                if rnd.random() < 0.55:
                    w += rnd.choices(COD, wc)[0]
            ws.append(w)
        out.append(ws)
    return out

# ------------------------------------------------------------- подбор колеса
TARGET = dict(types=7045, hapax=68.0, length=4.98, succ=8.23,
              top10=36.0, bnd=0.164, inn=1.667)

def dist(m):
    # нормированные отклонения по пяти числам, которые колесо вообще может задать
    return (abs(m["types"] - 7045) / 7045 + abs(m["hapax"] - 68) / 68
            + abs(m["length"] - 4.98) / 4.98 + abs(m["succ"] - 8.23) / 8.23
            + abs(m["top10"] - 36) / 36)

def search():
    best = []
    for n_on in (16, 20, 24):
        for skew in (0.8, 1.0, 1.2, 1.5, 1.8):
            for ts in (0.3, 0.5, 0.7):
                ons = ONS_FULL[:n_on]
                m = metrics(wheel_lines(4100, ons, skew, ts, seed=7))
                best.append((dist(m), n_on, skew, ts, m))
    best.sort(key=lambda x: x[0])
    return best

def show(tag, m):
    print("%-18s типов %5d  гапакс %3.0f%%  длина %4.2f  продолж %4.2f  "
          "топ10 %3.0f%%  |  стык %+.3f  внутри %.3f"
          % (tag, m["types"], m["hapax"], m["length"], m["succ"],
             m["top10"], m["bnd"], m["inn"]))

# ------------------------------------------------------------- таблица
# «чем кончилось -> чем начинать»: 8 правил, которые писец держит в голове.
# Взяты из перепредставленных пар рукописи (r->a 3.1x, s->a 4.9x, o->l 4.1x,
# l->k 1.9x, d->y 2.6x, o->t 2.2x, o->r 6.3x) и из отталкивания y->a (0.16x).
TABLE = {"r": "a", "s": "a", "o": "l", "l": "k", "d": "y", "t": "o"}
AVOID = {"y": "a"}          # после -y начинать на a- избегают

def wheel_with_table(n_lines, ons, skew, two_syll, eps, seed):
    rnd = random.Random(seed)
    wo = [1.0 / (i + 1) ** skew for i in range(len(ons))]
    wv = [1.0 / (i + 1) ** skew for i in range(len(VOW))]
    wc = [1.0 / (i + 1) ** skew for i in range(len(COD))]
    out = []
    for _ in range(n_lines):
        n = rnd.choice([4, 5, 6, 7, 7, 8, 8, 9, 9, 10, 11, 12])
        ws = []
        last = ""
        for _ in range(n):
            onset = rnd.choices(ons, wo)[0]
            if last and rnd.random() < eps and last in TABLE:
                onset = TABLE[last]
            elif last and rnd.random() < eps and last in AVOID:
                onset = rnd.choice([o for o in ons if o[0] != AVOID[last]])
            w = onset + rnd.choices(VOW, wv)[0]
            if rnd.random() < 0.55:
                w += rnd.choices(COD, wc)[0]
            if rnd.random() < two_syll:
                w += rnd.choices(ons, wo)[0] + rnd.choices(VOW, wv)[0]
                if rnd.random() < 0.55:
                    w += rnd.choices(COD, wc)[0]
            ws.append(w)
            last = w[-1]
        out.append(ws)
    return out

if __name__ == "__main__":
    random.seed(1)
    show("РУКОПИСЬ", metrics(load_voynich()))
    res = search()
    print("\nлучшие 5 конфигураций колеса:")
    for d, n_on, skew, ts, m in res[:5]:
        show("колесо %d/%.1f/%.1f" % (n_on, skew, ts), m)
    print("\nлучшее колесо + таблица (подбираем силу таблицы):")
    _, n_on, skew, ts, _ = res[0]
    ons = ONS_FULL[:n_on]
    for eps in (0.03, 0.06, 0.10, 0.15, 0.25):
        m = metrics(wheel_with_table(4100, ons, skew, ts, eps, seed=7))
        show("+таблица eps=%.2f" % eps, m)

    # тонкий подбор: ищем, где сходится максимум чисел сразу
    print("\nтонкий подбор (типы/гапакс/длина/продолж/топ10/стык):")
    best = []
    for n_on in (24, 28):
        for skew in (1.2, 1.3, 1.4, 1.5):
            for ts in (0.4, 0.5):
                for eps in (0.18, 0.22, 0.26):
                    ons = ONS_FULL[:n_on]
                    m = metrics(wheel_with_table(4100, ons, skew, ts, eps,
                                                 seed=13))
                    d = (abs(m["types"] - 7045) / 7045
                         + abs(m["hapax"] - 68) / 68
                         + abs(m["length"] - 4.98) / 4.98
                         + abs(m["succ"] - 8.23) / 8.23
                         + abs(m["top10"] - 36) / 36
                         + abs(m["bnd"] - 0.207) / 0.207)
                    best.append((d, n_on, skew, ts, eps, m))
    best.sort(key=lambda x: x[0])
    for d, n_on, skew, ts, eps, m in best[:4]:
        show("к%d с%.1f t%.1f e%.2f" % (n_on, skew, ts, eps), m)
