"""Разложение таблицы: смесь ли она нескольких перестановок.

Кандидат 3 из ADR-0036: каждый следующий слог получается из предыдущего
одним из k правил. Если так, строка должна иметь мало целей: сколько
перестановок — столько и целей. Меряем, сколько целей нужно строке, чтобы
набрать 90% и 95% массы.

Запуск: ./run -m scripts.experiments.classes.permutation_layers --write
"""

import sys

import numpy as np

from scripts.analysis.device.matrix_heatmap import load
from scripts.lib.out import results


def main(argv: list[str] | None = None) -> None:
    _units, m, _starts, _eow = load("")
    keep = m.sum(axis=1) > 0
    p = m[keep] / m.sum(axis=1)[keep][:, None]
    s = np.sort(p, axis=1)[:, ::-1]
    capture = {k: float(s[:, :k].sum() / len(s)) for k in (1, 2, 3, 5, 10, 20)}
    need90 = int(
        np.median([int(np.searchsorted(np.cumsum(row), 0.9) + 1) for row in s])
    )
    need95 = int(
        np.median([int(np.searchsorted(np.cumsum(row), 0.95) + 1) for row in s])
    )
    print("захват массы: " + ", ".join(f"top-{k} {v:.1%}" for k, v in capture.items()))
    print(f"целей на 90% массы: {need90}; на 95%: {need95}")

    if "--write" in sys.argv[1:]:
        table = "\n".join(f"| top-{k} | {v:.1%} |" for k, v in capture.items())
        doc = f"""# Разложение таблицы: перестановки или широкое распределение

## Вопрос

Кандидат 3 ADR-0036: является ли таблица переходов смесью k перестановок
(каждый следующий слог — одно из k правил)?

## Предсказание

Если да, то k мало (5–10) и top-k захватывает почти всю массу строки.

## Числа

| сколько первых целей строки | доля массы |
|---|---|
{table}

Целей на 90% массы строки: **{need90}**; на 95%: **{need95}**.

## Итог

Смесью нескольких перестановок таблица не является: чтобы набрать 90%
массы, строке нужно в среднем {need90} целей, а не 5–10. Правило «следующий
слог = одно из k преобразований» потребовало бы k≈{need90} и своих для
каждой строки — это уже не компактный механизм.

## Как воспроизвести

```bash
./run -m scripts.experiments.classes.permutation_layers --write
```
"""
        results.write("device", "permutation_layers.md", doc)


if __name__ == "__main__":
    main()
