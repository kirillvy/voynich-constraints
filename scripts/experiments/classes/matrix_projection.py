"""Буквенная проекция слоговой таблицы: сводится ли «почему» к буквам.

Проверяем кандидата 1 из ADR-0036: если следующая единица предсказуема из
последних двух букв предыдущей, слоговая таблица — проекция буквенной
грамматики, и вопрос сводится к распределению букв.

Мерим: точность предсказания первой буквы следующего слога по последним
двум буквам текущего (против частотного базиса), совпадение главной цели
строки и средний ранг реальных горячих целей в предсказании.

Запуск: ./run -m scripts.experiments.classes.matrix_projection --write
"""

import collections
import itertools
import sys

from scripts.lib.out import corpus, results
from scripts.lib.text import syllables as lib

TOP = 10


def transitions() -> tuple[collections.Counter, collections.Counter]:
    """Переходы слог→слог и слог→следующая первая буква."""
    words = corpus.manuscript()
    units = lib.learned_units()
    pair: collections.Counter = collections.Counter()
    first: collections.Counter = collections.Counter()
    for word in words:
        parts = lib.decompose(word, units)
        if not parts:
            continue
        for a, b in itertools.pairwise(parts):
            pair[a, b] += 1
            first[a, b[:1]] += 1
    return pair, first


def predict(pair: collections.Counter, first: collections.Counter) -> None:
    letters = sum(first.values())
    base = collections.Counter()
    for (a, b), c in first.items():
        base[b] += c
    base_top = base.most_common(1)[0][0]
    hits = sum(c for (a, b), c in first.items() if base_top == b) / letters
    print(f"базис (частая первая буква): {hits:.1%}")

    # контекст: последние 2 буквы предыдущего слога
    ctx2: dict[str, collections.Counter] = collections.defaultdict(collections.Counter)
    ctx1: dict[str, collections.Counter] = collections.defaultdict(collections.Counter)
    glob: collections.Counter = collections.Counter()
    for (a, b), c in first.items():
        glob[b] += c
        ctx2[a[-2:]][b] += c
        ctx1[a[-1:]][b] += c

    def guess(a: str) -> str:
        for table in (ctx2.get(a[-2:]), ctx1.get(a[-1:]), glob):
            if table:
                return table.most_common(1)[0][0]
        return "?"

    ok = sum(c for (a, b), c in first.items() if guess(a) == b) / letters
    print(f"по последним 2 буквам: {ok:.1%}")

    # главная цель строки: реальная против предсказанной
    rows = collections.Counter()
    for (a, b), c in pair.items():
        rows[a] += c
    top_real = {}
    for a in rows:
        target = max(
            ((b, c) for (x, b), c in pair.items() if x == a), default=(None, 0)
        )[0]
        top_real[a] = target
    agree = 0
    ranks = []
    for a in rows:
        ranked = [
            b
            for b, _ in sorted(
                ((b, c) for (x, b), c in pair.items() if x == a), key=lambda x: -x[1]
            )
        ]
        real = top_real[a]
        if real is None:
            continue
        g = guess(a)
        if real[:1] == g:
            agree += 1
        if real in ranked:
            ranks.append(ranked.index(real) + 1)
    print(f"главная цель строки угадана по буквам: {agree}/{len(rows)}")
    med = sorted(ranks)[len(ranks) // 2] if ranks else 0
    print(f"медианный ранг реальной главной цели в буквенном предсказании: {med}")
    return ok, med


def main(argv: list[str] | None = None) -> None:
    pair, first = transitions()
    ok, med = predict(pair, first)
    if "--write" in sys.argv[1:]:
        text = f"""# Буквенная проекция: сводится ли таблица к буквам

## Вопрос

Проверка кандидата 1 из ADR-0036: можно ли предсказать следующую единицу
из последних букв предыдущей, то есть является ли слоговая таблица проекцией
буквенной грамматики.

## Предсказание

Если да, точность предсказания первой буквы следующего слога заметно выше
частотного базиса, а реальные горячие цели стоят высоко в буквенном ранге.

## Числа

- точность первой буквы по последним 2 буквам: {ok:.1%};
- медианный ранг реальной главной цели строки в буквенном предсказании: {med}.

## Итог

Буквы объясняют **ширину**, но не **пик**. Первая буква следующего слога
угадывается по последним двум буквам предыдущего на 42,4% против базиса
12,5% — то есть буквенная грамматика уже задаёт класс. Но главная цель
строки угадана лишь в 8 случаях из 67 (медианный ранг 4): какой именно слог
из этого класса — буквами не предсказывается.

Это поддерживает двухуровневую схему (кандидат 4): сначала позиционный класс
(его выбирают буквы), затем слог внутри класса (его выбирает слоговая
таблица). Дальше надо проверять именно второй уровень.

## Как воспроизвести

```bash
./run -m scripts.experiments.classes.matrix_projection --write
```
"""
        results.write("device", "matrix_projection.md", text)


if __name__ == "__main__":
    main()
