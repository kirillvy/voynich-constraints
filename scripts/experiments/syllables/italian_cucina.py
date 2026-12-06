"""Итальянский инвентарь на `cucina`: стык (ADR-0026, шаг 3).

Единицы, выученные на выровненном STReSyl (train-половина), применяются
к венецианскому рецептарию `cucina`: деление, слоговая таблица переходов,
стык на буквах против настоящего.

Запуск:
    ./run -m scripts.experiments.syllables.italian_cucina --write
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
from scripts.lib.out import results as R

KEY = "cucina"
PREDICTION = """С итальянским инвентарём стык `cucina` воспроизводится в пределах
|Δ| ≤ 0,03 — как рукописным (Δ +0,015) и лучше собственного набора прозы
(+0,034). Если перекос больше — итальянский эталон не переносится на
венецианский текст."""


def learn_probs() -> dict[str, float]:
    df = A.load_rows()
    gold: dict[str, list[str]] = {}
    for w, ph in zip(df["orth"], df["PhoneSyll"]):
        if w in gold:
            continue
        s = A.syllables(w, ph)
        if s:
            gold[w] = s
    cnt: collections.Counter[str] = collections.Counter()
    for w, s in gold.items():
        if A.index(w) < 50:
            cnt.update(s)
    total = float(sum(cnt.values()))
    probs = {u: (c + 0.1) / (total + 0.1 * len(cnt)) for u, c in cnt.items() if c >= 2}
    probs.update({c: 1e-4 for c in "abcdefghijklmnopqrstuvwxyz"})
    return probs


def main(argv: list[str] | None = None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    probs = learn_probs()
    toks = corpora.load(KEY)
    freq = collections.Counter(toks)
    seg = {}
    for t in freq:
        parts = J.decompose(t, probs)
        if parts:
            seg[t] = parts
    cov = sum(freq[t] for t in seg) / len(toks)
    lens, cross, inner, uni = S.build(seg, toks)
    gen = S.generate(len(toks), 1, lens, cross, inner, uni)
    real = M.metrics([T.to_glyphs(w) for w in toks])["boundary"]
    made = M.metrics([T.to_glyphs(w) for w in gen])["boundary"]
    print(f"единиц {len(probs)}; покрытие {cov:.1%}; стык {real:.3f} → {made:.3f} ({made - real:+.3f})")
    if "--write" in argv:
        R.write("mechanisms", "boundary/italian_cucina.md", f"""# Итальянский инвентарь на `cucina`: стык

**Статус:** наблюдение. **ADR:** 0026.
**Источник единиц:** `data/third_party/stresyl.zip` (Sulpizio, Spinelli, Burani 2017),
train-половина выровненных словоформ.
**Команда:** `./run -m scripts.experiments.syllables.italian_cucina --write`.
**Скрипт:** `scripts/experiments/syllables/italian_cucina.py`.

## Вопрос

Переносится ли итальянский слоговой инвентарь на венецианский рецептарий
и воспроизводит ли стык не хуже, чем собственный или рукописный набор.

## Предсказание (до прогона)

{PREDICTION}

## Числа

- единиц (итальянские слоги + буквы): {len(probs)}; покрытие `cucina`: {cov:.1%};
- стык: настоящий {real:.3f}, слоговая таблица {made:.3f}, Δ {made - real:+.3f}.

## Вывод

(заполняется после прогона)
""")
        print("запись: results/mechanisms/boundary/italian_cucina.md")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
