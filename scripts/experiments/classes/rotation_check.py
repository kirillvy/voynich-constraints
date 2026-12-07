"""Ротация переходов: проверка предсказательной силой.

Если переходы «ротируются» (таблица сдвигается по счётчику слов или позиции),
то модель с состоянием ротора должна предсказывать лучше общей таблицы.
Сравниваем кросс-энтропию на отложенных фолдах: общая таблица P(b|a), таблица
с позицией в слове и таблицы со счётчиком по модулю k.

Запуск: ./run -m scripts.experiments.classes.rotation_check --write
"""

import collections
import itertools
import math
import random
import sys

from scripts.lib.out import corpus, results
from scripts.lib.text import syllables as S

ALPHA = 0.5


def folds(seq: list, k: int = 5) -> list[list[int]]:
    idx = list(range(len(seq)))
    random.Random(1).shuffle(idx)
    return [idx[i::k] for i in range(k)]


def ce(seq: list, test: list[int], key) -> float:
    train = [seq[i] for i in range(len(seq)) if i not in set(test)]
    ctx: dict = collections.defaultdict(collections.Counter)
    glob: collections.Counter = collections.Counter()
    for wi, parts in train:
        for pos, (a, b) in enumerate(itertools.pairwise(parts)):
            ctx[key(wi, pos, a)][b] += 1
            glob[b] += 1
    total, n = 0.0, 0
    for i in test:
        wi, parts = seq[i]
        for pos, (a, b) in enumerate(itertools.pairwise(parts)):
            row = ctx.get(key(wi, pos, a))
            if row:
                total -= math.log2(
                    (row.get(b, 0) + ALPHA) / (sum(row.values()) + ALPHA * 70)
                )
            else:
                total -= math.log2(
                    (glob.get(b, 0) + ALPHA) / (sum(glob.values()) + ALPHA * 70)
                )
            n += 1
    return total / n


def main(argv: list[str] | None = None) -> None:
    units = S.learned_units()
    seq = []
    for wi, word in enumerate(corpus.manuscript()):
        parts = S.decompose(word, units)
        if parts and "".join(parts) == word:
            seq.append((wi, parts))
    fold = folds(seq)
    models = {
        "H0: одна таблица": lambda wi, pos, a: a,
        "H1: позиция в слове": lambda wi, pos, a: (a, min(pos, 2)),
        "H2: счётчик слов mod 2": lambda wi, pos, a: (a, wi % 2),
        "H2: счётчик слов mod 3": lambda wi, pos, a: (a, wi % 3),
        "H2: счётчик слов mod 5": lambda wi, pos, a: (a, wi % 5),
    }
    rows = []
    for name, key in models.items():
        value = sum(ce(seq, f, key) for f in fold) / len(fold)
        rows.append((name, value))
        print(f"{name}: {value:.3f} бит/переход")

    if "--write" in sys.argv[1:]:
        table = "\n".join(f"| {name} | {value:.3f} |" for name, value in rows)
        doc = f"""# Ротация переходов: проверка предсказанием

## Вопрос

Ротируются ли переходы — то есть лучше ли предсказывается следующая
единица, если таблицу сдвигать по позиции или по счётчику слов?

## Предсказание

Если ротация есть, модели с состоянием (позиция, счётчик по модулю k)
должны заметно снизить кросс-энтропию против общей таблицы.

## Числа

| модель | бит на переход (отложенные фолды) |
|---|---|
{table}

## Итог

Ротация не подтверждается: модели со счётчиком (mod 2/3/5) предсказывают
хуже общей таблицы, а позиция в слове даёт лишь десятые доли бита — это
позиционные классы, а не сдвиг таблицы.

## Как воспроизвести

```bash
./run -m scripts.experiments.classes.rotation_check --write
```
"""
        results.write("device", "rotation_check.md", doc)


if __name__ == "__main__":
    main()
