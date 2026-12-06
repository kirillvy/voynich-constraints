"""Однороден ли within: разделы рукописи, окна MedLat, книги EMLAP (ADR-0026).

Стык по разделам рукописи разный (0,150…0,262), MedLat по окнам тоже. Если
within ведёт себя так же, корпусное число — смесь регистров, а не свойство
языка. Здесь within считается на трёх разрезах и на двух линейках:
буквы и слоги (ручные и итальянские).

Запуск:
    ./run -m scripts.experiments.syllables.within_heterogeneity --write
"""
from __future__ import annotations

import collections
import itertools
import math
import sys

from scripts.experiments.boundary import crossval as V
from scripts.experiments.boundary import sections as S
from scripts.experiments.syllables import italian_align as A
from scripts.experiments.syllables import italian_foreign as F
from scripts.lib.out import results as R
from scripts.lib.text.syllables import decompose

MIN_TOKENS = 1_500
EQUAL = 2_249
SEED = 1


def within_of(toks):
    """MI соседних букв внутри слов — та же формула, что metrics()."""
    wi, wl, wr = collections.Counter(), collections.Counter(), collections.Counter()
    for w in toks:
        for a, b in itertools.pairwise(w):
            wi[(a, b)] += 1
            wl[a] += 1
            wr[b] += 1
    n = max(1, sum(wi.values()))
    s = 0.0
    for (a, b), c in wi.items():
        p = c / n
        s += p * (c and math.log2(p / ((wl[a] / n) * (wr[b] / n))))
    return s


def within_units(toks, units):
    seg = {}
    for t in set(toks):
        parts = decompose(t, set(units))
        if parts and "".join(parts) == t:
            seg[t] = parts
    freq = collections.Counter(toks)
    return F.within(seg, toks), sum(freq[t] for t in seg) / len(toks), len(units)


def rows_for(name, toks, probs=None, manual=None):
    toks = toks[:EQUAL]
    wl = within_of(toks)
    if probs is None:
        print(f"{name:20s} {len(toks):5d} буквы {wl:.3f}")
        return (name, len(toks), wl, None)
    it, cov, _k = within_units(toks, probs)
    ma, mcov, _ = within_units(toks, manual)
    print(f"{name:20s} {len(toks):5d} буквы {wl:.3f}  итал {it:.3f} ({cov:.2f})  ручн {ma:.3f} ({mcov:.2f})")
    return (name, len(toks), wl, it, cov, ma, mcov)


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    probs = A.learn_probs()
    from scripts.mechanisms.generators.syllables import readings as R2
    manual_units = {u for r in R2() for u in r.units}

    rows = []
    sections = S.by_section()
    whole = [w for ws in sections.values() for w in ws]
    rows.append(rows_for("вся рукопись", whole, probs, manual_units))
    for name, ws in sorted(sections.items(), key=lambda kv: -len(kv[1])):
        if len(ws) >= MIN_TOKENS:
            rows.append(rows_for(name, ws, probs, manual_units))

    med = V.glyphs("medlat")
    for i in range(0, min(len(med), 5 * 5000), 5000):
        rows.append(rows_for(f"MedLat {i // 5000 + 1}", med[i:i + 5000]))

    print("книги EMLAP (5k):")
    import glob
    import os
    names = [os.path.basename(p) for p in sorted(glob.glob(os.path.join(V.EMLAP, "*.txt")))]
    for name in names[:8]:
        book = V.emlap_book(name)[:5000]
        rows.append(rows_for(f"EMLAP {name[:12]}", book))

    if "--write" in argv:
        tbl = "\n".join(
            (f"| {n} | {t} | {wl:.3f} | {it:.3f} | {cov:.2f} | {ma:.3f} | {mcov:.2f} |"
             if it is not None else f"| {n} | {t} | {wl:.3f} | — | — | — | — |")
            for n, t, wl, it, cov, ma, mcov in [r if len(r) == 7 else (*r, None, None, None) for r in rows])
        R.write("mechanisms", "syllables/within_heterogeneity.md", f"""# Однороден ли within

Числа по разрезам (глифы, равный объём {EQUAL} слов): буквы, итальянские
слоги, ручные слоги. Нуль-перемешивание и счёт пар — в `italian_within.md`.

| разрез | слов | буквы | итал. слоги | покрытие | ручные | покрытие |
|---|---|---|---|---|---|---|
{tbl}

## Вывод

Если within разрезов расходится сильнее шума, корпусное число 1,67 —
смесь регистров; сравнение с рукописью надо вести внутри раздела/труда.
""")
        print("записано")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
