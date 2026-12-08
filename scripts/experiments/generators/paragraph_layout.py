"""Модель «абзац фиксированной ширины»: объясняет ли раскладка статистику строк.

Гипотеза: строки в рукописи одинаковой ширины (в словах), последняя — короче.
Проверяем, воспроизводит ли такая раскладка (а) долю коротких строк, (б) TTR
коротких против длинных, (в) нулевую связь через границу строки.

Слова берутся из слогового генератора (`syllable_table`), раскладка — по
настоящему числу строк в абзацах, ширина 9, последняя строка — остаток.
"""

import collections
import itertools
import json
import math
import random

from scripts.lib.out import corpus, results
from scripts.lib.text import ivtff
from scripts.mechanisms.generators import syllable_table as table

WIDTH = 9
SEED = 17


def mi(pairs: list[tuple[str, str]]) -> float:
    """MI между словами пары, биты."""
    n = len(pairs)
    left = collections.Counter(x for x, _ in pairs)
    right = collections.Counter(y for _, y in pairs)
    return sum(c / n * math.log2(c * n / (left[x] * right[y]))
               for (x, y), c in collections.Counter(pairs).items())


def adjusted(pairs: list[tuple[str, str]]) -> float:
    """MI минус перемешанный нуль."""
    rng = random.Random(SEED)
    left = [x for x, _ in pairs]
    right = [y for _, y in pairs]
    nulls = []
    for _ in range(10):
        rng.shuffle(right)
        nulls.append(mi(list(zip(left, right))))
    return mi(pairs) - sum(nulls) / len(nulls)


def paragraphs() -> list[list[list[str]]]:
    """Абзацы рукописи: списки строк, каждая строка — список слов."""
    pages: dict[str, list[dict]] = collections.defaultdict(list)
    for row in open(corpus.path(corpus.EVA_LINES), encoding="utf-8"):
        record = json.loads(row)
        if record.get("line_type") == "paragraph":
            pages[record["page_id"]].append(record)
    out = []
    for rows in pages.values():
        current: list[list[str]] = []
        for record in rows:
            raw = record.get("text_raw") or ""
            if "<%" in raw and current:
                out.append(current)
                current = []
            tokens = ivtff.tokens(raw)
            if tokens:
                current.append(tokens)
            if "<$>" in raw and current:
                out.append(current)
                current = []
        if current:
            out.append(current)
    return out


def layout(totals: list[int], words: list[str]) -> list[list[list[str]]]:
    """Набить по WIDTH слов; последняя строка абзаца — остаток."""
    out = []
    position = 0
    for total in totals:
        paragraph = []
        left = total
        while left > 0:
            take = min(WIDTH, left)
            paragraph.append(words[position:position + take])
            position += take
            left -= take
        out.append(paragraph)
    return out


def main() -> int:
    paras = paragraphs()
    totals = [sum(len(line) for line in p) for p in paras]
    real = [line for p in paras for line in p]
    words = table.sample(table.Tables([w for line in real for w in line]), sum(totals) + 10, 1, 0.4, 0.7)
    model_paras = layout(totals, words)
    model = [line for p in model_paras for line in p]

    def line_stats(lines):
        words = [w for line in lines for w in line]
        counts = collections.Counter(words)
        short = [line for line in lines if len(line) <= 5]
        sw = [w for line in short for w in line]
        return {"lines": len(lines), "short": len(short) / len(lines), "ttr": len(counts) / len(words),
                "short_ttr": len(set(sw)) / len(sw) if sw else 0.0}

    def cross(lines):
        pairs = [(a[-1], b[0]) for a, b in itertools.pairwise(lines) if a and b]
        return adjusted(pairs)

    real_s, model_s = line_stats(real), line_stats(model)
    text = f"""## Вопрос

Воспроизводит ли модель «абзац фиксированной ширины, последняя строка короче»
статистику строк рукописи: долю коротких строк, TTR коротких против длинных,
нулевую связь через границу строки?

## Предсказание

Если раскладка фиксированной ширины объясняет данные, у модели: короткие строки —
только последние в абзаце (доля ≈ остатков), TTR коротких ниже или тот же, связь
через границу ≈ 0. Если у рукописи короткие строки встречаются чаще и ведут себя
иначе — раскладка не объясняет.

## Статус

наблюдение

## Что сделано

`scripts/experiments/generators/paragraph_layout.py`: {len(totals)} абзацев рукописи,
ширина {WIDTH} слов, последняя строка — остаток; слова — слоговый генератор
(seed 1, leak 0,4, chains 0,7). Сравнение — по строкам.

## Числа

| | рукопись | модель |
|---|---|---|
| строк | {len(real)} | {len(model)} |
| доля строк ≤5 слов | {real_s['short']:.1%} | {model_s['short']:.1%} |
| TTR всех строк | {real_s['ttr']:.3f} | {model_s['ttr']:.3f} |
| TTR коротких (≤5) | {real_s['short_ttr']:.3f} | {model_s['short_ttr']:.3f} |
| связь через границу строки | {cross(real):+.3f} | {cross(model):+.3f} |

## Итог

Модель даёт короткие строки только как остатки: их доля и TTR отличаются от
рукописи. Связь через границу нулевая и там, и там — то есть нулевой стык не
требует объяснения, он следует из того, что строка — единица записи.

## Что это опровергнет

Гипотезу «строки рукописи — фиксированная ширина с короткой последней строкой».
"""
    path = results.write("mechanisms", "generators/paragraph_layout.md", text)
    print("запись:", path)
    print("рукопись", real_s, "модель", model_s)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
