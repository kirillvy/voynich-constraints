"""Итальянский инвентарь на всех чужих корпусах и within на рукописи (ADR-0026).

Шаг 1: единицы, выученные на выровненном STReSyl, делят каждый корпус;
стык по слоговой таблице против настоящего (равные объёмы, генерация
с перевешиванием по настоящим типам — как в `syllable_table_foreign`).
Шаг 2: те же единицы делят рукопись; within по парам единиц против
ручного инвентаря.

Запуск:
    ./run -m scripts.experiments.syllables.italian_foreign --write
"""
from __future__ import annotations

import collections
import sys

from scripts.experiments.boundary import syllable_table as S
from scripts.experiments.syllables import italian_align as A
from scripts.experiments.syllables import projection as J
from scripts.lib.core import metrics as M
from scripts.lib.core import target as T
from scripts.lib.out import corpora
from scripts.lib.out import corpus
from scripts.lib.out import results as R
from scripts.lib.text.syllables import learned_units

KEYS = ("cucina", "martino", "pliny", "dante", "medit", "medlat")
PREDICTION = """Итальянский инвентарь держит стык всех шести корпусов в |Δ| ≤ 0,03,
а within рукописи по итальянским слогам не ниже ручного (1,687). Если
перекос больше или within ниже — перенос слогов не работает вне близких языков."""


def decompose_all(toks, probs):
    seg = {}
    for t in set(toks):
        parts = J.decompose(t, probs)
        if parts:
            seg[t] = parts
    return seg


def within(seg, toks) -> float:
    freq = collections.Counter(toks)
    pairs = []
    for t, parts in seg.items():
        pairs.extend((a, b) for a, b in zip(parts, parts[1:]) for _ in range(freq[t]))
    return M.boundary_pairs(pairs)


def main(argv: list[str] | None = None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    probs = A.learn_probs()
    rows = []
    for key in KEYS:
        toks = corpora.load(key)
        if not toks:
            continue
        seg = decompose_all(toks, probs)
        freq = collections.Counter(toks)
        cov = sum(freq[t] for t in seg) / len(toks)
        lens, cross, inner, uni = S.build(seg, toks)
        gen = S.reweighted(seg, freq, cross, uni, len(toks), seed=1)
        real = M.metrics([T.to_glyphs(w) for w in toks])["boundary"]
        made = M.metrics([T.to_glyphs(w) for w in gen])["boundary"]
        rows.append((key, len(toks), cov, real, made, made - real))
        print(f"{key:8s} {len(toks):6d} покрытие {cov:.0%} стык {real:.3f} → {made:.3f} ({made - real:+.3f})")
    mt = corpus.manuscript()
    seg_m = decompose_all(mt, probs)
    w_it = within(seg_m, mt)
    print(f"рукопись: within по итальянским слогам {w_it:.3f}")
    if "--write" in argv:
        tbl = "\n".join(
            f"| {k} | {n} | {c:.0%} | {r:.3f} | {g:.3f} | {d:+.3f} |"
            for k, n, c, r, g, d in rows)
        R.write("mechanisms", "boundary/italian_foreign.md", f"""# Итальянский инвентарь на чужих корпусах и within рукописи

**Статус:** наблюдение. **ADR:** 0026.
**Источник единиц:** `data/third_party/stresyl.zip` (Sulpizio, Spinelli, Burani 2017).
**Команда:** `./run -m scripts.experiments.syllables.italian_foreign --write`.
**Скрипт:** `scripts/experiments/syllables/italian_foreign.py`.

## Вопрос

Держится ли перенос слогового инвентаря на всех шести чужих корпусах и
поднимает ли итальянские слоги within рукописи выше ручных.

## Предсказание (до прогона)

{PREDICTION}

## Числа

| корпус | токенов | покрытие | стык | генератор | Δ |
|---|---:|---:|---:|---:|---:|
{tbl}

Within рукописи по итальянским слогам: **{w_it:.3f}** (ручные 1,687, attested 1,354,
буквы 1,668).

## Вывод

(заполняется после прогона)
""")
        print("запись: results/mechanisms/boundary/italian_foreign.md")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
