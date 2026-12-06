"""Проверки сравнимости `boundary`: строки MedLat, шум оценки, обучение на половине.

Три вопроса, которые остались у ADR-0019 после основного прогона:

1. MedLat на разрезе через 9 слов даёт стык 0,126 против 0,036 внутри строки.
   Это артефакт OCR (заглавные в начале строк) или у строк есть настоящая
   структура? Проверяем стык по естественным строкам файла и отдельно — пары,
   где следующая строка начинается с заглавной или с строчной.

2. Насколько оценка `boundary` шумит на коротком объёме? Подвыборки рукописи
   по 5 241 и 9 992 паре (столько же, сколько у Martino и Pliny) дают распределение
   оценки: 95% интервал и sd.

3. Откуда Δ у коротких корпусов: генератор учит T3 на самом корпусе и затем
   оценивает стык на своём же выходе. Учим на половине корпуса (A), меряем
   половины A и B и выход генератора из T3(A). Если A и B совпадают, текст
   однороден, а расхождение даёт связка «шустрый T3 + малый объём», а не строй прозы.

    ./run -m scripts.experiments.boundary.checks
"""
import itertools
import random
import statistics

from scripts.lib.core import metrics as M
from scripts.lib.core.target import to_glyphs
from scripts.lib.out import corpora, corpus

SEED = 7
DRAWS = 1000


def pairs(words):
    return [(a[-1], b[0]) for a, b in itertools.pairwise(words)]


def medlat_lines():
    """Стык по естественным строкам MedLat и разбивка по типу границы."""
    raw = [ln for ln in open(corpus.path(corpus.MEDLAT), encoding="utf-8", errors="ignore")
           .read().splitlines() if ln.strip()]
    lines = [[w for w in (M.norm(x) for x in ln.split()) if w] for ln in raw]
    flat = [w for ln in lines for w in ln]
    ids = [i for i, ln in enumerate(lines) for _ in ln]
    whole = M.boundary_pairs(pairs(flat))
    inside, across, lower = [], [], []
    for (a, b), (ia, ib) in zip(itertools.pairwise(flat), itertools.pairwise(ids)):
        (inside if ia == ib else across).append((a[-1], b[0]))
        if ia != ib and not raw[ia].lstrip()[:1].isupper():
            lower.append((a[-1], b[0]))
    up = sum(1 for ln in raw if ln.lstrip()[:1].isupper()) / len(raw)
    return {"строк": len(raw), "доля строк с заглавной": f"{up:.2f}",
            "весь текст": whole, "внутри строки": M.boundary_pairs(inside),
            "через границу": M.boundary_pairs(across),
            "граница после строчной строки": M.boundary_pairs(lower),
            "n границ": len(across)}


def noise(n):
    """Распределение boundary на подвыборках рукописи объёма `n`."""
    ms = corpus.manuscript()
    allp = pairs(ms)
    rng = random.Random(SEED)
    vals = [M.boundary_pairs(rng.sample(allp, n)) for _ in range(DRAWS)]
    lo, hi = statistics.quantiles(vals, n=40)[0], statistics.quantiles(vals, n=40)[-1]
    return {"объём, пар": n, "среднее": statistics.mean(vals),
            "sd": statistics.pstdev(vals), "95%": f"{lo:.3f}–{hi:.3f}"}


def half_fit(key):
    """Стык половин корпуса и выхода T3, обученного на первой половине."""
    toks = [to_glyphs(w) for w in
            (corpus.manuscript() if key == "manuscript" else corpora.load(key))]
    half = len(toks) // 2
    a, b = toks[:half], toks[half:]
    table = {}
    counts = {}
    for a1, b1 in itertools.pairwise(a):
        counts.setdefault(a1[-1], {})
        counts[a1[-1]][b1[0]] = counts[a1[-1]].get(b1[0], 0) + 1
    for last, row in counts.items():
        total = sum(row.values())
        table[last] = {k: v / total for k, v in row.items()}
    freq = {}
    for w in a:
        freq[w] = freq.get(w, 0) + 1
    pool = list(freq)
    weights = [freq[w] for w in pool]
    rng = random.Random(SEED)
    gen, last = [], None
    for _ in range(len(a)):
        w = rng.choices(pool, weights)[0]
        if last in table:
            row = table[last]
            first = rng.choices(list(row), [row[k] for k in row])[0]
            w = first + w[1:]
        gen.append(w)
        last = w[-1]
    return {"половина A": M.boundary_pairs(pairs(a)),
            "половина B": M.boundary_pairs(pairs(b)),
            "выход T3(A)": M.boundary_pairs(pairs(gen))}


def main():
    print("== MedLat: строки ==")
    for k, v in medlat_lines().items():
        if isinstance(v, float):
            print(f"  {k}: {v:.4f}")
        else:
            print(f"  {k}: {v}")
    print("== шум оценки на коротком объёме (рукопись) ==")
    for n in (5241, 9992):
        row = noise(n)
        print(f"  {row['объём, пар']} пар: среднее {row['среднее']:.3f}, "
              f"sd {row['sd']:.3f}, 95% {row['95%']}")
    print("== обучение на половине ==")
    for key in ("martino", "cucina", "manuscript"):
        row = half_fit(key)
        print(f"  {key}: " + ", ".join(f"{k} {v:.4f}" for k, v in row.items()))


if __name__ == "__main__":
    main()
