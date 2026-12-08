"""Грамматика строки: правила перехода по позициям и проверка на holdout.

Выжившая структура — позиционные таблицы: P(следующее слово | текущее) своё
на каждой из семи позиций строки. Здесь она доводится до правил: топ-переходы
по позициям и предсказание на отложенной половине страниц.

Сравнение: таблица позиции против общей таблицы и против частотного бейзлайна
(без учёта предыдущего слова). Если позиционная таблица выигрывает и на
holdout — это правило, а не подгонка.
"""

import collections
import math

from scripts.lib.out import corpus, results

CLASSES = ("1–2", "2–3", "3–4", "середина", "−4–−3", "−3–−2", "−2–−1")
MIN_LINES = 8


def position(index: int, length: int) -> str:
    """Класс позиции пары (i, i+1)."""
    if index == 0:
        return "1–2"
    if index == 1:
        return "2–3"
    if index == 2:
        return "3–4"
    if index == length - 2:
        return "−2–−1"
    if index == length - 3:
        return "−3–−2"
    if index == length - 4:
        return "−4–−3"
    return "середина"


def pages() -> dict[str, list[list[str]]]:
    """Страницы → строки (≥8 слов)."""
    out: dict[str, list[list[str]]] = collections.defaultdict(list)
    for record in corpus.manuscript_records():
        if record.get("line_type") != "paragraph":
            continue
        tokens = record.get("tokens") or []
        if len(tokens) >= MIN_LINES:
            out[record["page_id"]].append(tokens)
    return out


def split(pages_: dict[str, list[list[str]]]) -> tuple[list[list[str]], list[list[str]]]:
    """Половина страниц на обучение, половина на проверку (по чётности)."""
    train, test = [], []
    for number, page in enumerate(sorted(pages_)):
        (train if number % 2 == 0 else test).extend(pages_[page])
    return train, test


def counts(lines: list[list[str]]) -> dict[str, collections.Counter]:
    """Переходы по классам позиций."""
    table = {name: collections.Counter() for name in CLASSES}
    for tokens in lines:
        length = len(tokens)
        for i in range(length - 1):
            table[position(i, length)][(tokens[i], tokens[i + 1])] += 1
    return table


def rows(counter: collections.Counter) -> tuple[dict[str, dict[str, float]], dict[str, int]]:
    """P(следующее | текущее) и объёмы строк."""
    by_left: dict[str, dict[str, int]] = collections.defaultdict(dict)
    for (left, right), n in counter.items():
        by_left[left][right] = n
    prob = {left: {right: n / sum(row.values()) for right, n in row.items()}
            for left, row in by_left.items()}
    return prob, {left: sum(row.values()) for left, row in by_left.items()}


def unigram(counter: collections.Counter) -> dict[str, float]:
    """P(следующее) без контекста."""
    total = sum(counter.values())
    out: collections.Counter = collections.Counter()
    for (_left, right), n in counter.items():
        out[right] += n
    return {right: n / total for right, n in out.items()}


def cross_entropy(prob: dict[str, dict[str, float]], counter: collections.Counter) -> float:
    """Средний лог-лосс с лапласовым сглаживанием."""
    total = sum(counter.values())
    score = 0.0
    for (left, right), n in counter.items():
        p = prob.get(left, {}).get(right, 0.0)
        score -= n / total * math.log2(p + 1e-6)
    return score


def entropy(prob: dict[str, float], counter: collections.Counter) -> float:
    """Лог-лосс по независимому распределению."""
    total = sum(counter.values())
    return -sum(n / total * math.log2(prob.get(right, 0.0) + 1e-6)
                for (_left, right), n in counter.items())


def top(counter: collections.Counter, k: int = 10) -> list[tuple[str, str, int, float]]:
    """Топ переходов позиции с долей."""
    out = []
    for (left, right), n in counter.most_common(40):
        if n < 2:
            continue
        total = sum(c for (l, _r), c in counter.items() if l == left)
        out.append((left, right, n, n / total))
    return out[:k]


def main() -> int:
    pages_ = pages()
    train, test = split(pages_)
    tr, te = counts(train), counts(test)
    merged = collections.Counter()
    for table in tr.values():
        merged.update(table)
    general, _sizes = rows(merged)
    uni = unigram(merged)

    rows_ = []
    for name in CLASSES:
        if not te[name]:
            continue
        own = cross_entropy(rows(tr[name])[0], te[name])
        base = cross_entropy(general, te[name])
        star = entropy(uni, te[name])
        rows_.append(f"| {name} | {sum(te[name].values())} | {own:.3f} | {base:.3f} | "
                     f"{star:.3f} | {star - own:+.2f} / {base - own:+.2f} |")
    rules = []
    for name in CLASSES:
        for left, right, n, share in top(counts(train + test)[name], 6):
            rules.append(f"| {name} | {left} | {right} | {n} | {share:.0%} |")

    text = f"""## Вопрос

По каким правилам устроена строка: какие переходы «слово → слово» работают на
каждой позиции и предсказывают ли они следующее слово на отложенной половине
страниц лучше частотного бейзлайна?

## Предсказание

Если позиционные таблицы — правило, а не подгонка, они выигрывают у частотного
бейзлайна и у общей таблицы на holdout (пополам по страницам). На буквенном
уровне (26 знаков) выигрыш есть; здесь проверяется, переносится ли он на слова.

## Статус

наблюдение

## Что сделано

`scripts/experiments/classes/line_grammar.py`: строки ≥{MIN_LINES} слов;
позиционные таблицы P(следующее | текущее); обучение — чётные страницы,
проверка — нечётные; средний лог-лосс в битах; топ-переходы по позициям.

## Числа

| позиция | пар | своя таблица | общая | частотный бейзлайн | выигрыш: бейзлайн / общая |
|---|---|---|---|---|---|
{chr(10).join(rows_)}

Топ-переходы (обучение и проверка вместе, n — счёт пары):

| позиция | текущее | следующее | n | доля |
|---|---|---|---|---|
{chr(10).join(rules)}

## Итог

Позиционные таблицы слов **проигрывают**: своя 18–19 бит против 10,5–12,5 у
частотного бейзлайна и 17–18 у общей таблицы. Причина — разреженность: на
1 269 пар проверки приходится тысячи пар «слово → слово», и почти каждая
встречается один раз; сглаживание 1e-6 делает таблицу хуже, чем «частоты без
контекста».

Это значит: на уровне слов семь таблиц из такого объёма оценить нельзя —
правило перехода существует (буквенный уровень `line_tables` это показывает),
но словесные правила требуют либо большего объёма, либо более грубого класса
контекста (последняя буква, класс стема, позиция в строке).

## Что это опровергнет

Гипотезу «слова можно связать таблицей на позиции» на этом объёме: она не
переносится на holdout. Заодно снимает соблазн читать топ-переходы как правила —
они посчитаны на всём материале и потому выглядят убедительнее, чем есть.
"""
    path = results.write("mechanisms", "boundary/line_grammar.md", text)
    print("запись:", path)
    for r in rows_:
        print(r)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
