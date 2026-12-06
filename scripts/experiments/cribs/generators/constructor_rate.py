"""Сколько вставок нужно каждому тексту, чтобы попасть в свои типы и гапакс.

Точные таблицы P→C→E; вставка уникального знака в случайное место; свип доли.
Сравниваем долю, при которой типы и гапакс совпадают с источником.

Запуск: ./run -m scripts.experiments.cribs.generators.constructor_rate
"""
import collections
import json
import random
import re

from scripts.lib.core import metrics as M
from scripts.lib.out import corpus as C
from scripts.lib.out import results as R

SEED = 3
EXTS = (0.0, 0.04, 0.08, 0.10, 0.15, 0.20)


def herbal():
    out = []
    for r in map(json.loads, open(C.path(C.EVA_LINES))):
        if (r.get("section") or "") == "herbal":
            for w in re.split(r"[.\s,]+", r.get("text_clean") or ""):
                if len(w) >= 2:
                    out.append(w.lower())
    return out


def text(key):
    t = open(C.path(key), encoding="utf-8", errors="replace").read().lower()
    return [w for w in ("".join(ch for ch in x if "a" <= ch <= "z") for x in t.split()) if len(w) >= 2]


def split(w):
    return w[0], w[1:-1], w[-1] if len(w) >= 3 else w[1:]


def learn(toks):
    P, C, E = (collections.Counter() for _ in range(3))
    T1, T2, T3 = (collections.defaultdict(collections.Counter) for _ in range(3))
    prev = None
    for w in toks:
        p, c, e = split(w)
        P[p] += 1
        C[c] += 1
        E[e] += 1
        T1[p][c] += 1
        T2[(p, c)][e] += 1
        if prev:
            T3[prev][p] += 1
        prev = e
    return P, C, E, T1, T2, T3


def pick(cnt, rng):
    tot = sum(cnt.values())
    r = rng.random() * tot
    for k, v in cnt.items():
        r -= v
        if r <= 0:
            return k
    return next(iter(cnt))


def gen(P, C, E, T1, T2, T3, n, rng, ext):
    out, prev = [], None
    while len(out) < n:
        p = pick(T3.get(prev) or P, rng)
        c = pick(T1.get(p) or C, rng)
        e = pick(T2.get((p, c)) or E, rng)
        w = p + c + e
        if rng.random() < ext:
            pos = rng.randrange(1, len(w))
            w = w[:pos] + pick(C, rng) + w[pos:]
        out.append(w)
        prev = e
    return out


def main():
    texts = [("травник", herbal()), ("Cucina", text(C.CUCINA)),
             ("Tractatus", text(C.TRACTATUS)), ("Meditazioni", text(C.MEDIT))]
    lines = ["# Сколько вставок нужно тексту", "",
             "Таблицы по точным контекстам; доля вставок подбирается так, чтобы",
             "попасть в собственные типы и гапакс текста.", ""]
    for name, toks in texts:
        src = M.metrics(toks)
        lines += [f"## {name}", "",
                  f"Источник: {len(toks)} слов, типы {src['types']}, гапакс {src['hapax']:.1f}.", "",
                  "| вставки | типы | гапакс | длина | внутри |", "|---|---|---|---|---|"]
        best_t = best_h = None
        for ext in EXTS:
            m = M.metrics(gen(*learn(toks), len(toks), random.Random(SEED), ext))
            lines.append(f"| {ext:.2f} | {m['types']} | {m['hapax']:.1f} | {m['length']:.2f} | {m['within']:.2f} |")
            if best_t is None or abs(m["types"] - src["types"]) < abs(best_t[0] - src["types"]):
                best_t = (m["types"], ext)
            if best_h is None or abs(m["hapax"] - src["hapax"]) < abs(best_h[0] - src["hapax"]):
                best_h = (m["hapax"], ext)
        lines += ["", f"Типы совпадают при вставках ≈{best_t[1]:.2f}; гапакс — при ≈{best_h[1]:.2f}.", ""]
    R.write(R.MECHANISMS, "constructor_rate.md", "\n".join(lines))
    print("\n".join(lines))


if __name__ == "__main__":
    main()
