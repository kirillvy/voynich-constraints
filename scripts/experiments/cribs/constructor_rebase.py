"""Конструктор на разных текстах: насколько его статистика воспроизводит источник.

Сплит универсальный: первый знак — P, последний — E, середина — C. Таблицы
«последний знак предыдущего слова → P», «P → C», «C → E»; 6% вставок,
6% связь слов по последнему знаку. Сравниваем восемь мер источника и генерата.

Запуск: ./run -m scripts.experiments.cribs.constructor_rebase
"""
import collections
import random

from scripts.lib.out import corpus as C, results as R
from scripts.lib.core import metrics as M
from scripts.lib.out import tables as T

FIELDS = ["types", "hapax", "length", "h2", "succ", "top10", "within", "boundary"]
KEYS = [("Cucina", C.CUCINA), ("Tractatus", C.TRACTATUS), ("Meditazioni", C.MEDIT)]
N = 30000
SEED = 3


def words_of(key, n):
    text = open(C.path(key), encoding="utf-8", errors="replace").read().lower()
    out = []
    for w in text.split():
        w = "".join(ch for ch in w if "a" <= ch <= "z")
        if len(w) >= 2:
            out.append(w)
    return out[:n]


def split(w):
    return w[0], w[1:-1], w[-1] if len(w) >= 3 else w[1:]


def learn(toks):
    P, Cc, E = (collections.Counter() for _ in range(3))
    T1, T2, T3 = (collections.defaultdict(collections.Counter) for _ in range(3))
    prev = None
    for w in toks:
        p, c, e = split(w)
        P[p] += 1
        Cc[c] += 1
        E[e] += 1
        T1[p][c] += 1
        T2[(p, c)][e] += 1
        if prev:
            T3[prev][p] += 1
        prev = e
    return P, Cc, E, T1, T2, T3


def pick(cnt, rng):
    tot = sum(cnt.values())
    r = rng.random() * tot
    for k, v in cnt.items():
        r -= v
        if r <= 0:
            return k
    return next(iter(cnt))


def generate(P, Cc, E, T1, T2, T3, n, rng, ext=0.0, bound=0.0):
    out, prev = [], None
    while len(out) < n:
        p = pick(T3.get(prev) or P, rng)
        c = pick(T1.get(p) or Cc, rng)
        e = pick(T2.get((p, c)) or T2.get((p, "")) or E, rng)
        w = p + c + e
        if rng.random() < ext:
            pos = rng.randrange(1, len(w))
            w = w[:pos] + pick(Cc, rng) + w[pos:]
        if out and rng.random() < bound:
            w = prev + w
        out.append(w)
        prev = e
    return out


def main():
    rows = []
    for name, key in KEYS:
        toks = words_of(key, N)
        src = M.metrics(toks)
        base = M.metrics(generate(*learn(toks), N, random.Random(SEED)))
        full = M.metrics(generate(*learn(toks), N, random.Random(SEED), 0.06, 0.06))
        rows.append((name, src, base, full))
    head = "| текст | " + " | ".join(FIELDS) + " |"
    sep = "|---" * (len(FIELDS) + 1) + "|"
    lines = ["# Конструктор на разных текстах", "",
             f"Объём: {N} слов; таблицы по точным контекстам (P→C→E); «база» — без вставок, «+вставки» — 6% вставок и 6% связи слов.", ""]
    for name, src, base, full in rows:
        lines += [f"## {name}", "", head, sep]
        lines.append("| источник | " + " | ".join(
            f"{src[k]:.3f}" if k not in ("hapax", "length", "succ", "top10", "within") else
            f"{src[k]:.2f}" if k in ("length", "h2", "succ", "within") else f"{src[k]:.1f}"
            for k in FIELDS) + " |")
        lines.append("| база | " + " | ".join(
            f"{base[k]:.3f}" if k not in ("hapax", "length", "succ", "top10", "within") else
            f"{base[k]:.2f}" if k in ("length", "h2", "succ", "within") else f"{base[k]:.1f}"
            for k in FIELDS) + " |")
        lines.append("| +вставки | " + " | ".join(
            f"{full[k]:.3f}" if k not in ("hapax", "length", "succ", "top10", "within") else
            f"{full[k]:.2f}" if k in ("length", "h2", "succ", "within") else f"{full[k]:.1f}"
            for k in FIELDS) + " |")
        lines.append("")
    R.write(R.MECHANISMS, "constructor_rebase.md", "\n".join(lines))
    print("\n".join(lines))


if __name__ == "__main__":
    main()
