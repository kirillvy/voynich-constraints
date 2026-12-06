"""Стык по разделам рукописи: одно правило или разные.

Кросс-валидация показала, что половины рукописи предсказывают друг друга
с ошибкой −0,045/+0,073, т.е. текст неоднороден. Здесь это разложено по
разделам: для каждого раздела — стык в глифах и проверка «первая половина
учит, вторая проверяется» (и наоборот). Если у разделов разные значения,
правило на границе слов у них разное; если половины внутри раздела
расходятся, неоднородность есть и внутри раздела.

Запуск:
    ./run -m scripts.experiments.boundary.sections --write
"""
from __future__ import annotations

import json
import random
import sys
from collections import defaultdict

from scripts.analysis.text.labels import herbal_volume as hv
from scripts.experiments.boundary import crossval as V
from scripts.lib.core import metrics as M
from scripts.lib.core import target as T
from scripts.lib.out import corpus as C
from scripts.lib.out import results as R

MIN_TOKENS = 1_500
PREDICTION = """Половины внутри раздела предсказывают друг друга в пределах |Δ| ≤ 0,02
(раздел сам по себе однороден), а стык разделов различается сильнее, чем
шум, — значит правило границы слов у разделов своё."""


def by_section():
    out: dict[str, list[str]] = defaultdict(list)
    for r in map(json.loads, open(C.path(C.EVA_LINES))):
        toks = hv.clean(r.get("text_clean") or "")
        if not toks:
            continue
        words = toks.split() if isinstance(toks, str) else list(toks)
        out[r.get("section") or "?"].extend(T.to_glyphs(w) for w in words)
    return out


def main(argv: list[str] | None = None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    sections = by_section()
    whole = [w for ws in sections.values() for w in ws]
    rows = []
    for name, words in sorted(sections.items(), key=lambda kv: -len(kv[1])):
        if len(words) < MIN_TOKENS:
            continue
        real = M.boundary_pairs(V.pairs_of(words))
        h = len(words) // 2
        a, b = words[:h], words[h:]
        alphabet = {c for w in words for c in w}
        rng = random.Random(V.SEED)
        d1 = M.boundary_pairs(V.predict(V.table_of(a, alphabet), b, rng, V.pi_of(b))) - real
        d2 = M.boundary_pairs(V.predict(V.table_of(b, alphabet), a, rng, V.pi_of(a))) - real
        ins = M.boundary_pairs(V.predict(V.table_of(b, alphabet), b, rng, V.pi_of(b))) - real
        rows.append((name, len(words), real, d1, d2, ins))
        print(f"{name:15s} {len(words):6d} {real:.3f}  halves {d1:+.3f} {d2:+.3f}  ins {ins:+.3f}")
    all_real = M.boundary_pairs(V.pairs_of(whole))
    print(f"{'вся рукопись':15s} {len(whole):6d} {all_real:.3f}")

    if "--write" in argv:
        tbl = "\n".join(
            f"| {n} | {t} | {r:.3f} | {d1:+.3f} | {d2:+.3f} | {ins:+.3f} |"
            for n, t, r, d1, d2, ins in rows)
        R.write("mechanisms", "boundary/sections.md", f"""# Стык по разделам рукописи

**Статус:** наблюдение. **ADR:** 0026.
**Команда:** `./run -m scripts.experiments.boundary.sections --write`.
**Скрипт:** `scripts/experiments/boundary/sections.py`.
**Данные:** `data/eva_lines.jsonl` (разметка ZL, раздел на строке), глифы.

## Вопрос

Кросс-валидация показала, что половины рукописи предсказывают друг друга
с ошибкой −0,045/+0,073. Это неоднородность между разделами или внутри
каждого раздела тоже есть дрейф.

## Предсказание (до прогона)

{PREDICTION}

## Числа

| раздел | токенов | стык | Δ A→B | Δ B→A | in-sample |
|---|---:|---:|---:|---:|---:|
{tbl}
| вся рукопись | {len(whole)} | {all_real:.3f} | — | — | — |

## Вывод

(заполняется после прогона)
""")
        print("запись: results/mechanisms/boundary/sections.md")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
