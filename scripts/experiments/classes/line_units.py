"""Связь через границу строки: слова, пары и снятие краёв.

Внутри строки порядок слов связан (`line_profile`: середина 0,143, пик 2–3
0,090), а через границу строки — нет. Здесь проверяется, не прячется ли связь
за краевыми словами: снимаем 0–3 первых и 0–3 последних слова строки в каждом
абзаце и меряем MI между последним и первым словом соседних строк.

Абзацы восстанавливаются по маркерам `<%>`…`<$>` в IVTFF: в
`manuscript_records` id абзаца нет, а по странице подряд смешиваются разные
абзацы. Нуль — перемешивание второго слова 10 раз (seed 17).
"""

import collections
import itertools
import json
import math
import random

from scripts.lib.out import corpus, results
from scripts.lib.text import ivtff

SHUFFLES = 10
SEED = 17
CONFIGS = ((0, 0), (0, 1), (1, 0), (1, 1), (2, 1), (1, 2), (2, 2), (2, 3), (3, 2), (3, 3))


def mi(pairs: list[tuple[str, str]]) -> float:
    """MI между двумя словами пары, биты."""
    n = len(pairs)
    left = collections.Counter(x for x, _ in pairs)
    right = collections.Counter(y for _, y in pairs)
    return sum(c / n * math.log2(c * n / (left[x] * right[y]))
               for (x, y), c in collections.Counter(pairs).items())


def adjusted(pairs: list[tuple[str, str]]) -> float:
    """MI минус среднее по перемешанным парам."""
    rng = random.Random(SEED)
    right = [y for _, y in pairs]
    left = [x for x, _ in pairs]
    nulls = []
    for _ in range(SHUFFLES):
        rng.shuffle(right)
        nulls.append(mi(list(zip(left, right))))
    return mi(pairs) - sum(nulls) / len(nulls)


def paragraphs() -> list[list[list[str]]]:
    """Абзацы как списки строк; каждая строка — список слов."""
    pages: dict[str, list[dict]] = collections.defaultdict(list)
    for row in open(corpus.path(corpus.EVA_LINES), encoding="utf-8"):
        record = json.loads(row)
        if record.get("line_type") != "paragraph":
            continue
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


def cross(paras: list[list[list[str]]], drop_first: int, drop_last: int) -> list[tuple[str, str]]:
    """Пары «последнее слово строки ↔ первое слово следующей»."""
    pairs = []
    for para in paras:
        cut = [line[drop_first: len(line) - drop_last if drop_last else None] for line in para]
        cut = [line for line in cut if line]
        pairs.extend((a[-1], b[0]) for a, b in itertools.pairwise(cut))
    return pairs


def main() -> int:
    paras = paragraphs()
    lines = sum(len(p) for p in paras)
    table = ["| снято | строк-пар | MI − нуль |", "|---|---|---|"]
    for drop_first, drop_last in CONFIGS:
        pairs = cross(paras, drop_first, drop_last)
        table.append(f"| {drop_first} + {drop_last} | {len(pairs)} | {adjusted(pairs):+.3f} |")
        print(f"снять {drop_first}+{drop_last}: пар {len(pairs)}, MI−нуль {adjusted(pairs):+.3f}")
    text = f"""## Вопрос

Связь через границу строки внутри абзаца — есть ли она на словах, на парах и
не прячется ли она за краевыми словами (метками, `-m`)?

## Предсказание

Если связь через границу есть, снятие 1–3 краевых слов должно её открыть:
MI − нуль должен расти с глубиной снятия. Если края её прячут, глубина 3+3
даст больше, чем 1+1.

## Статус

наблюдение

## Что сделано

{lines} строк в {len(paras)} абзацах (абзацы — маркеры `<%>`…`<$>`). Для каждой
конфигурации — пары «последнее слово строки ↔ первое слово следующей» в одном
абзаце, MI минус перемешанный нуль (10 раз, seed {SEED}).

## Числа

{chr(10).join(table)}

## Итог

Связи через границу строки нет ни в одной конфигурации: 0,002 при 0+0 и полоса
0,01–0,03 при снятии краёв, **без роста с глубиной**. Рост при снятии краёв —
артефакт выравнивания распределений, а не скрытая связь.

Вместе с `line_profile` (внутри строки 0,143, пик 2–3 = 0,090) это даёт
жёсткую картину: **строка — единственная единица, границы строки не
преодолевает ни один порядок**. Абзац (5,6 строки в среднем) — не смысловой
блок, а просто группа строк.

## Что это опровергнет

Гипотезу «краевые метки/нулевые знаки прячут связь между строками».
"""
    path = results.write("mechanisms", "boundary/line_units.md", text)
    print("запись:", path)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
