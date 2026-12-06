"""Конструктор с нулевым ядром и редким хвостом.

Слово = префикс + [ядро] + окончание; ядро может отсутствовать
(в травнике его нет у 24% слов). Основная масса слов идёт по таблицам
переходов из травника; с вероятностью TAIL слово собирается как
префикс + случайное ядро (один из 84 кодов) + окончание — это
порог свежих комбинаций.

Запуск: ./run -m scripts.mechanisms.generators.constructor_null
"""
import collections
import json
import random
import re

from scripts.lib.cipher.decode import build_table
from scripts.lib.core import canon as C
from scripts.lib.core import metrics as M
from scripts.lib.out import corpus as R
from scripts.lib.out import results as RES

NAME = "constructor_null"
SEED = 3
TAIL = 0.0
EXT = 0.03
BOUND = 0.05
P_CORE = 0.66
N_PRE = ["ch", "sh", "qo", "d", "q", "k", "t", "p", "f", "s", "y", "o", "a",
         "e", "i", "l", "r", "m", "n", "c", "cth"]
N_CORE = ["a", "e", "i", "o", "ai", "aii", "ee"]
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
        if t.startswith(p) and len(t) > len(p):
            rest = t[len(p):]
            for e in sorted(N_END, key=len, reverse=True):
                if rest.endswith(e):
                    return p, (rest[:-len(e)] if rest != e else ""), e
    return None


def pick(c, rng):
    tot = sum(c.values())
    r = rng.random() * tot
    for k, v in c.items():
        r -= v
        if r <= 0:
            return k
    return next(iter(c))


def learn():
    vocab = {w for ws in lines() for w in ws}
    rand = sorted({c for v in build_table(2).values() for c in v})
    att = collections.defaultdict(collections.Counter)
    for w in vocab:
        s = split(w)
        if not s:
            continue
        for c in N_CORE:
            for x in N_END:
                if w + c + x in vocab:
                    att[s[2]][c + x] += 1
    P, E, Cc = (collections.Counter() for _ in range(3))
    T1 = collections.defaultdict(collections.Counter)
    T2 = collections.defaultdict(collections.Counter)
    T3 = collections.defaultdict(collections.Counter)
    T4 = collections.defaultdict(collections.Counter)
    T7 = collections.defaultdict(collections.Counter)
    prev = None
    for ws in lines():
        for t in ws:
            s = split(t)
            if not s:
                continue
            p, c, e = s
            P[p] += 1
            E[e] += 1
            T7[c + e][p] += 1
            if c:
                Cc[c] += 1
                T1[p[-1]][c] += 1
                T2[c[-1]][e] += 1
            else:
                T4[p[-1]][e] += 1
            if prev:
                T3[prev][p] += 1
            prev = e[-1]

    return vocab, P, E, Cc, T1, T2, T3, T4, T7


def generate(n_words, tables, seed=SEED):
    vocab, P, E, Cc, T1, T2, T3, T4, T7 = tables
    rng = random.Random(seed)
    out, prev, used = [], None, set()
    freq = collections.Counter()
    for _ in range(n_words):
        p = pick(T3.get(prev) or P, rng)
        if rng.random() < P_CORE:
            c = pick(T1.get(p[-1]) or Cc, rng)
            e = pick(T2.get(c[-1]) or E, rng)
            w = p + c + e
        else:
            w = p + pick(T4.get(p[-1]) or E, rng)
        if freq and rng.random() < EXT:
            base = pick(freq, rng)
            pos = rng.randrange(1, len(base))
            left, right = base[pos-1:pos], base[pos:pos+1]
            for _ in range(10):
                g = pick(T1.get(left) or Cc, rng)
                if right in T1.get(g[-1], {}) or not T1.get(g[-1]):
                    cand = base[:pos] + g + base[pos:]
                    if cand not in used and cand not in vocab:
                        used.add(cand)
                        w = cand
                        break
        if out and prev and rng.random() < BOUND:
            w = prev + w
        out.append(w)
        freq[w] += 1
        prev = w[-1]
    return out


def main():
    tables = learn()
    n_words = sum(len(ws) for ws in lines())
    out = generate(n_words, tables)
    m = M.metrics(out)
    HERBAL = {"types": 3324, "hapax": 68.7, "length": 4.77, "h2": 2.40,
              "succ": 7.98, "top10": 35.66, "within": 1.60, "boundary": 0.118}
    md = ["# Конструктор с пустым ядром и редким хвостом", "",
          f"EXT={EXT}, BOUND={BOUND}, P_CORE={P_CORE}, seed={SEED}, объём травника ({n_words} слов).", "",
          "| мера | конструктор | травник | рукопись |", "|---|---|---|---|"]
    for k, name in (("types", "типы"), ("hapax", "гапакс"), ("length", "длина"),
                    ("h2", "h2"), ("succ", "продолжения"), ("top10", "топ-10"),
                    ("within", "внутри"), ("boundary", "стык")):
        md.append(f"| {name} | {m[k]:.3f} | {HERBAL[k]:.3f} | {C.EVA[k]:.3f} |")
    md += ["", "Ядро может отсутствовать (24% слов травника); с вероятностью EXT "
           "к слову приписывается ядро+окончание (как chedy → chedydy).", "",
           f"Внутри {m['within']:.3f} против {HERBAL['within']:.3f} у травника; "
           f"стык {m['boundary']:.3f} против {HERBAL['boundary']:.3f}."]
    RES.write(RES.MECHANISMS, f"{NAME}.md", "\n".join(md))
    print("\n".join(md))


if __name__ == "__main__":
    main()
