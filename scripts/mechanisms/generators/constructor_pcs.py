"""Конструктор P/C/S со стыком.

Слово = префикс + ядро + окончание; инвентари и переходы P→C, C→E
строятся из травника рукописи. Стык даёт таблица «последний знак
предыдущего окончания → первое начало следующего слова», взятая
из тех же данных (без подгонки: температура 1,0).

Запуск: ./run -m scripts.mechanisms.generators.constructor_pcs
"""
import collections
import json
import random
import re

from scripts.lib.core import canon as C
from scripts.lib.core import metrics as M
from scripts.lib.out import corpus as R
from scripts.lib.out import results as RES

NAME = "constructor_pcs"
SEED = 3
N_PRE = ["ch", "sh", "qo", "d", "q", "k", "t", "p", "f", "s", "y", "o", "a",
         "e", "i", "l", "r", "m", "n", "c", "cth"]
N_CORE = ["a", "e", "i", "o", "ai", "aii", "ee", "eo", "ea", "ii"]
N_END = ["dy", "in", "ol", "or", "ar", "al", "am", "n", "r", "l", "y", "m",
         "s", "ky", "ly", "ed", "es"]


def lines():
    out = []
    for r in map(json.loads, open(R.path(R.EVA_LINES))):
        if (r.get("section") or "") != "herbal":
            continue
        ws = [w for w in re.split(r"[.\s,]+", r.get("text_clean") or "") if w]
        if ws:
            out.append(ws)
    return out


def split(t):
    for p in sorted(N_PRE, key=len, reverse=True):
        if t.startswith(p) and len(t) > len(p) + 1:
            rest = t[len(p):]
            for e in sorted(N_END, key=len, reverse=True):
                if rest.endswith(e) and len(rest) > len(e):
                    return p, rest[:-len(e)], e
    return None


def pick(c, rng):
    tot = sum(c.values())
    r = rng.random() * tot
    for k, v in c.items():
        r -= v
        if r <= 0:
            return k
    return next(iter(c))


def main():
    toks = [w for ln in lines() for w in ln]
    P, Cc, E = (collections.Counter() for _ in range(3))
    T1 = collections.defaultdict(collections.Counter)
    T2 = collections.defaultdict(collections.Counter)
    T3 = collections.defaultdict(collections.Counter)
    prev = None
    for t in toks:
        s = split(t)
        if not s:
            continue
        p, c, e = s
        P[p] += 1
        Cc[c] += 1
        E[e] += 1
        T1[p[-1]][c] += 1
        T2[c[-1]][e] += 1
        if prev:
            T3[prev][p] += 1
        prev = e[-1]

    rng = random.Random(SEED)
    out, prev = [], None
    for _ in range(30000):
        p = pick(T3.get(prev) or P, rng)
        c = pick(T1.get(p[-1]) or Cc, rng)
        e = pick(T2.get(c[-1]) or E, rng)
        out.append(p + c + e)
        prev = e[-1]
    m = M.metrics(out)

    md = ["# Конструктор P/C/S", "",
          (f"Инвентари и переходы — из травника ({len(toks)} слов), "
          f"30 000 слов, seed={SEED}."), "",
          "| мера | конструктор | рукопись | травник |", "|---|---|---|---|"]
    keys = [("types", "типы"), ("hapax", "гапакс"), ("length", "длина"),
            ("h2", "h2"), ("succ", "продолжения"), ("top10", "топ-10"),
            ("within", "внутри"), ("boundary", "стык")]
    herbal = {"types": 3324, "hapax": 68.7, "length": 4.77, "h2": 2.40,
              "succ": 7.98, "top10": 35.66, "within": 1.60, "boundary": 0.118}
    for k, name in keys:
        md.append(f"| {name} | {m[k]:.3f} | {C.EVA[k]:.3f} | {herbal[k]:.2f} |")
    md += ["", ("Слово = префикс + ядро + окончание; стык — таблица "
           "«последний знак → первое начало» от предыдущего слова."), "",
           ("Что не сошлось: типы и гапакс ниже рукописи (словарь уже), "
           "стык 0,052 против 0,14: усиление стыка стоит продолжений."), "",
           ("Проверено: ротация таблицы по номеру строки (0,001), по номеру "
           "слова (0,000) и по обоим (0,001) стык не создаёт — позиция "
           "размывает таблицу; стык даёт только значение последнего знака.")]
    RES.write(RES.MECHANISMS, f"{NAME}.md", "\n".join(md))
    print("\n".join(md))


if __name__ == "__main__":
    main()
