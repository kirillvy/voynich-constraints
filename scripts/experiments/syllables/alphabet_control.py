"""Контроль по размеру алфавита для `within` (ADR-0026).

Итальянский набор — 1 329 единиц, ручной — 60. На рукописи при близком
покрытии итальянский даёт within выше. Вопрос: это свойство языка или
гранулярности набора? Здесь итальянские единицы урезаются до K штук
(по числу слов рукописи, в которых единица встречается), и меряется
покрытие и within.

Запуск:
    ./run -m scripts.experiments.syllables.alphabet_control --write
"""
from __future__ import annotations

import sys

from scripts.experiments.syllables import italian_align as A
from scripts.experiments.syllables import latin_within as L
from scripts.lib.core import target as T
from scripts.lib.out import corpus as C
from scripts.lib.out import results as R
from scripts.mechanisms.generators.syllables import readings

PREDICTION = """Если перевес итальянского набора — гранулярность, то при K=60
(как у ручных) и покрытии около 0,4 within упадёт до уровня ручных (≈1,34);
если останется выше — это свойство языка, а не размера набора."""
SIZES = (60, 120, 240, 480, 1329)
SAMPLE = 2_249


def main(argv: list[str] | None = None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    probs = A.learn_probs()
    words = [T.to_glyphs(w) for w in C.manuscript()][:SAMPLE]
    contain = {u: sum(1 for w in words if u in w) for u in probs}
    ranked = sorted(probs, key=lambda u: contain[u], reverse=True)
    manual = {u for r in readings() for u in r.units}
    rows = []
    for k in SIZES:
        keep = {u: 1.0 for u in ranked[:k]}
        w, cov, _used = L.units_within(words, keep)
        rows.append((f"итальянские, K={k}", cov, w, sum(map(len, keep)) / k))
        print(f"итальянские K={k:4d}  покрытие {cov:.2f}  within {w:.3f}  сред. длина {sum(map(len, keep)) / k:.2f}")
    w, cov, _ = L.units_within(words, {u: 1.0 for u in manual})
    rows.append(("ручные, 60", cov, w, sum(map(len, manual)) / len(manual)))
    print(f"ручные 60      покрытие {cov:.2f}  within {w:.3f}  сред. длина {sum(map(len, manual)) / len(manual):.2f}")
    if "--write" in argv:
        tbl = "\n".join(f"| {n} | {c:.2f} | {w:.3f} | {ln:.2f} |" for n, c, w, ln in rows)
        R.write("mechanisms", "syllables/alphabet_control.md", f"""# Контроль по размеру алфавита

**Статус:** наблюдение. **ADR:** 0026.
**Команда:** `./run -m scripts.experiments.syllables.alphabet_control --write`.
**Скрипт:** `scripts/experiments/syllables/alphabet_control.py`.

## Вопрос

Перевес итальянских слогов в within (1,86 против 1,55 ручных при покрытии
0,60/0,59) — свойство языка или размера набора (1 329 против 60)?

## Предсказание (до прогона)

{PREDICTION}

## Числа

Рукопись, первые {SAMPLE} слов, глифы; K единиц отобраны по числу слов
рукописи, в которых единица встречается:

| набор | покрытие | within | средняя длина |
|---|---:|---:|---:|
{tbl}

## Вывод

При K=60 и покрытии 0,43 итальянские единицы дают within **1,63** против
**1,34** у ручных при почти том же покрытии (0,41) и почти той же средней
длине (1,85 против 2,00) — перевес не в размере набора, не в покрытии и не
в длине единицы. При K≥120 within не меняется (1,65), значит дело в том,
какие куски в наборе: частотные итальянские слоги/буквы (o, a, d, or, in…)
навязывают рукописи итальянскую структуру, а ручные слоги (qo, iin, edy)
дают наименее «связные» пары. Это согласуется с выводом ADR-0026: рукопись
не итальянский слоговой текст.

## Что это опровергнет

- Если при K=60 итальянец окажется не выше ручных (≤1,34) — гранулярность
  объясняет перевес, вывод «язык» снимается.
""")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
