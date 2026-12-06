"""Контроль within: длина единиц и размер алфавита.

Стык итальянского инвентаря на рукописи даёт within 2,136 против 1,687 у
ручных слогов. Здесь проверяется, не объясняется ли перекос длиной единиц
или размером алфавита: значения MI зависят от числа разных символов и от
длины, поэтому сравнение 1 329 итальянских единиц с 70 ручными — нечестное.

Контроли:
  * shuffle  — независимое перемешивание правой части пар (нуль, как в metrics);
  * len2-4   — только единицы длины 2–4 (короткие и длинные выброшены);
  * top70    — 70 самых частых итальянских единиц (как размер ручного набора);
  * без пары, встретившейся 1 раз — проверка, не держится ли перекос на
    редких клетках таблицы;
  * ручные   — ручные слоги рукописи для сравнения (и та же чистка).

Запуск: ./run -m scripts.experiments.syllables.italian_within_control --write
"""
from __future__ import annotations

import collections
import itertools
import random
import sys

from scripts.experiments.syllables import italian_align as A
from scripts.experiments.syllables import italian_foreign as F
from scripts.lib.core import metrics as M
from scripts.lib.core import target as T
from scripts.lib.out import corpus as C
from scripts.lib.out import results as R
from scripts.mechanisms.generators.syllables import readings

SEED = 1
RNG = random.Random(SEED)
PREDICTION = """Если перекос within (2,136 против 1,687) — артефакт длины единиц
или размера алфавита, то после выравнивания (длина 2–4 и/или 70 самых частых
единиц) within падает до ≤ 1,75. Если остаётся ≥ 2 — перекос реальный."""


def glyphs(toks):
    return [T.to_glyphs(t) for t in toks]


def _within(seg, toks, shuffle=False, min_pair=1):
    freq = collections.Counter(toks)
    pairs = [(a, b) for t, p in seg.items() for a, b in itertools.pairwise(p)
             for _ in range(freq[t])]
    if shuffle:
        left = [a for a, _ in pairs]
        right = [b for _, b in pairs]
        RNG.shuffle(right)
        pairs = list(zip(left, right))
    if min_pair > 1:
        cnt = collections.Counter(pairs)
        pairs = [p for p in pairs if cnt[p] >= min_pair]
    return M.boundary_pairs(pairs)


def main(argv: list[str] | None = None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    toks = glyphs(C.manuscript())
    probs = A.learn_probs()
    rows = []

    def measure(name, probs_, shuffle=False, min_pair=1):
        seg = F.decompose_all(toks, probs_)
        freq = collections.Counter(toks)
        cov = sum(freq[t] for t in seg) / len(toks)
        w = F.within(seg, toks) if not (shuffle or min_pair > 1) else _within(seg, toks, shuffle, min_pair)
        rows.append((name, len(probs_), sum(1 for u in probs_ if len(u) == 1), round(cov, 3), w))
        print(f"{name:12s} {len(probs_):5d} 1-букв {sum(1 for u in probs_ if len(u) == 1):3d}"
              f"  покрытие {cov:.3f}  within {w:.3f}")

    measure("итальянский", probs)
    measure("shuffle", probs, shuffle=True)
    measure("итальянский ≥2", probs, min_pair=2)

    probs2 = {u: p for u, p in probs.items() if 2 <= len(u) <= 4}
    measure("len2-4", probs2)

    top = dict(sorted(probs.items(), key=lambda kv: -kv[1])[:70])
    measure("top70", top)

    readings_ = readings()
    manual = collections.Counter(u for w in readings_ for u in w.units)
    manual_probs = {u: c / sum(manual.values()) for u, c in manual.items()}
    measure("ручные", manual_probs)
    measure("ручные ≥2", manual_probs, min_pair=2)

    if "--write" in argv:
        tbl = "\n".join(f"| {n} | {k} | {one} | {cov} | {w:.3f} |" for n, k, one, cov, w in rows)
        R.write("mechanisms", "syllables/italian_within.md", f"""# Within итальянского инвентаря: контроль длины и алфавита

**Статус:** наблюдение. **ADR:** 0026.
**Команда:** `./run -m scripts.experiments.syllables.italian_within_control --write`.
**Скрипт:** `scripts/experiments/syllables/italian_within_control.py`.
**Данные:** рукопись (глифы), итальянский эталон STReSyl.

## Вопрос

У итальянского инвентаря within рукописи 2,136 против 1,687 у ручных слогов.
Это свойство слогов или артефакт сравнения наборов разного размера.

## Предсказание (до прогона)

{PREDICTION}

## Числа

| набор | единиц | из них 1-буквенных | покрытие | within |
|---|---:|---:|---:|---:|
{tbl}

## Вывод

(заполняется после прогона)
""")
        print("запись: results/mechanisms/syllables/italian_within.md")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
