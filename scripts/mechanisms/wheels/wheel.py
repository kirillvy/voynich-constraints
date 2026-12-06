"""Колесо Войнича: генератор текста средневековым устройством + батарея метрик.

Идея: три обода (начало / гласная / конец) и указатель, который на каждом шаге
проваливается в одну из корзин.  Слово = 1-2 слога.  Пробел = конец слова.

Сравнение с рукописью по шести числам, которые не зависят от языка-источника:
    типы, доля гапаксов, средняя длина, h2, продолжений на глиф, топ-10 биграмм,
    и MI на стыке слов (то, что отличает рукопись от любой прозы).

Запуск:  ./run -m scripts.mechanisms.wheels.wheel
"""
import collections
import json
import math
import random
import statistics as st

from scripts.lib.out import corpus
from scripts.lib.text import inventory as _inv  # единый инвентарь слогов

EVA = corpus.path(corpus.EVA_LINES)
ORDER = 5          # берём порядок 5 как сжатый компромисс
SEED = 1

# ---------------------------------------------------------------- корпус
def clean(tok):
    t = TAGS.sub("", tok)
    t = BRACKETS.sub("", t)
    t = t.replace(",", ".").replace(";", ".").replace("?", ".")
    return [w.lower() for w in NOT_LETTER_DOT.sub(".", t).split(".") if w]

def load_voynich():
    recs = [json.loads(l) for l in open(corpus.path(EVA))]
    recs = [r for r in recs if r.get("line_type") == "paragraph"]
    lines = [[w for w in clean(r.get("text_clean") or "") if w] for r in recs]
    return [l for l in lines if len(l) >= 2]

# ---------------------------------------------------------------- устройство
import itertools

from scripts.lib.text.regexes import (  # именованные регулярки
    BRACKETS,
    NOT_LETTER_DOT,
    TAGS,
)

ONS, VOW, COD = _inv.ONS_FULL[:18], _inv.VOW, _inv.COD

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
        for a, b in itertools.pairwise(l):
            if a and b:
                ps.append((a[-1], b[0]))
    return ps

def inside_pairs(lines):
    ps = []
    for l in lines:
        for w in l:
            ps.extend(itertools.pairwise(w))
    return ps

def report(name, lines):
    toks = list(lines) if lines and isinstance(lines[0], str) else [w for l in lines for w in l]
    collections.Counter(toks)
    cur = collections.Counter()
    bi = collections.Counter()
    for s in ["".join(l) for l in lines]:
        for a, b in itertools.pairwise(s):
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
    sum(n * 2 ** h for n, h in hs) / W
    tot = sum(bi.values())
    sum(q for _, q in bi.most_common(10)) / tot * 100
    from scripts.lib.core import metrics as _C  # единая линейка
    from scripts.lib.out import report as _rep  # вывод
    _rep.line(name, _C.metrics(toks))

if __name__ == "__main__":
    random.seed(SEED)
    report("РУКОПИСЬ", corpus.manuscript())
    for skew in (1.0, 1.5, 2.0):
        report(f"колесо {skew:.1f}", wheel(skew=skew))
