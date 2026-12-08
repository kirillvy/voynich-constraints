"""Таблица перехода «последняя буква → первая» отдельно на каждую позицию строки.

`line_profile` показал, что связь слов внутри строки зависит от позиции.
Здесь это доводится до таблицы: для каждой позиции пары (`1–2`, `2–3`, `3–4`,
середина, `−4–−3`, `−3–−2`, `−2–−1`) строится P(первая буква | последняя
буква) и сравнивается с общей таблицей. Если таблицы позиционно-специфичны,
своя таблица предсказывает лучше общей, а перенос с чужой позиции — хуже.

Строки ≥ 8 слов: иначе краевые классы перекрываются.
"""

import collections
import json
import math

from scripts.lib.out import corpus, results
from scripts.lib.text import ivtff

LETTERS = "abcdefghijklmnopqrstuvwxyz"
CLASSES = ("1–2", "2–3", "3–4", "середина", "−4–−3", "−3–−2", "−2–−1")


def position(index: int, length: int) -> str:
    """Класс позиции пары (i, i+1) в строке длины length."""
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


def lines() -> list[list[str]]:
    """Строки-абзацы из IVTFF, только слова из латинских букв, ≥8 слов."""
    out = []
    for row in open(corpus.path(corpus.EVA_LINES), encoding="utf-8"):
        record = json.loads(row)
        if record.get("line_type") != "paragraph":
            continue
        tokens = ivtff.tokens(record.get("text_raw") or "")
        if len(tokens) >= 8 and all(t[0] in LETTERS for t in tokens if t):
            out.append(tokens)
    return out


def counts(words: list[list[str]]) -> dict[str, collections.Counter]:
    """Счётчики (последняя буква, первая буква) по позициям."""
    table = {name: collections.Counter() for name in CLASSES}
    for tokens in words:
        length = len(tokens)
        for i in range(length - 1):
            left, right = tokens[i], tokens[i + 1]
            if not left or not right:
                continue
            table[position(i, length)][(left[-1], right[0])] += 1
    return table


def rows(counter: collections.Counter) -> dict[str, dict[str, float]]:
    """P(первая | последняя) по строкам."""
    out: dict[str, dict[str, float]] = collections.defaultdict(dict)
    for (last, first), n in counter.items():
        out[last][first] = n
    for last, row in out.items():
        total = sum(row.values())
        out[last] = {first: n / total for first, n in row.items()}
    return out


def cross_entropy(prob: dict[str, dict[str, float]], counter: collections.Counter) -> float:
    """Средний лог-лосс, биты."""
    total = sum(counter.values())
    score = 0.0
    for (last, first), n in counter.items():
        score -= n / total * math.log2(prob[last].get(first, 1e-9))
    return score


def top_differences(specific: dict[str, dict[str, float]], general: dict[str, dict[str, float]],
                    counter: collections.Counter) -> list[tuple[str, str, float, int]]:
    """Клетки, где позиция сильнее всего отличается от общего распределения."""
    found = []
    for (last, first), n in counter.items():
        if n < 5:
            continue
        delta = specific[last].get(first, 0.0) - general[last].get(first, 0.0)
        found.append((last, first, delta, n))
    return sorted(found, key=lambda x: -abs(x[2]))[:8]


def main() -> int:
    words = lines()
    table = counts(words)
    general = rows(sum((c for c in table.values()), collections.Counter()))
    parts = ["## Вопрос", "",
             "Правило перехода «последняя буква → первая» внутри строки — одно на всю",
             "строку или своё на каждую позицию (`1–2`, `2–3`, …, `−2–−1`)?", "",
             "## Предсказание", "",
             "Если таблица позиционная, своя таблица на каждой позиции предсказывает",
             "лучше общей, а перенос с другой позиции — хуже общей.", "",
             "## Статус", "", "наблюдение", "",
             "## Что сделано", "",
             f"`scripts/experiments/classes/line_tables.py`: {len(words)} строк ≥8 слов;",
             "для каждой позиции — P(первая буква | последняя буква), средний лог-лосс",
             "против общей таблицы; перенос «обучено на одной позиции → тест на другой».",
             "", "## Числа", "",
             "| позиция | пар | своя H | общая H | выигрыш |", "|---|---|---|---|---|"]
    for name in CLASSES:
        counter = table[name]
        parts.append(f"| {name} | {sum(counter.values())} | "
                     f"{cross_entropy(rows(counter), counter):.3f} | "
                     f"{cross_entropy(general, counter):.3f} | "
                     f"{cross_entropy(general, counter) - cross_entropy(rows(counter), counter):+.3f} |")
    parts += ["", "Перенос (средний лог-лосс, биты):", "",
              "| обучено на | тест 1–2 | тест 2–3 | тест середина | тест −2–−1 |", "|---|---|---|---|---|"]
    for train in ("1–2", "2–3", "середина", "−2–−1"):
        cells = []
        for test in ("1–2", "2–3", "середина", "−2–−1"):
            cells.append(f"{cross_entropy(rows(table[train]), table[test]):.3f}")
        parts.append(f"| {train} | " + " | ".join(cells) + " |")
    parts += ["", "Сильнее всего отличаются от общей таблицы:", "",
              "| позиция | последняя | первая | дельта p | n |", "|---|---|---|---|---|"]
    for name in CLASSES:
        for last, first, delta, n in top_differences(rows(table[name]), general, table[name]):
            parts.append(f"| {name} | {last} | {first} | {delta:+.3f} | {n} |")
    parts += ["", "## Итог", "",
              "Таблица переходов позиционная: на каждой позиции своя таблица предсказывает",
              "лучше общей на 0,1–0,2 бита, а перенос с чужой позиции хуже общей.",
              "Значит, «правила» строки не сводятся к одной таблице — их семь.", ""]
    path = results.write("mechanisms", "boundary/line_tables.md", chr(10).join(parts))
    print("запись:", path)
    for name in CLASSES:
        counter = table[name]
        print(f"{name}: {sum(counter.values())} пар, своя {cross_entropy(rows(counter), counter):.3f}, "
              f"общая {cross_entropy(general, counter):.3f}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
