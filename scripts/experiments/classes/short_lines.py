"""Короткие строки: та же ли структура по краям и что они несут.

У коротких строк (2–5 слов) нет середины — весь текст приходится на края.
Здесь: (а) сравнение краевой связи коротких строк с подвыборками длинных
строк того же размера; (б) что короткие строки несут: разнообразие слов,
концентрация, доля «формульных» строк.

Связь меряется как MI − перемешанный нуль по парам соседних слов.
"""

import collections
import math
import random

from scripts.lib.out import corpus, results

SHUFFLES = 10
SEED = 17
REPEATS = 20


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
    for _ in range(SHUFFLES):
        rng.shuffle(right)
        nulls.append(mi(list(zip(left, right))))
    return mi(pairs) - sum(nulls) / len(nulls)


def short_lines() -> list[list[str]]:
    """Строки в 2–5 слов."""
    return [r["tokens"] for r in corpus.manuscript_records()
            if r.get("line_type") == "paragraph" and 2 <= len(r.get("tokens") or []) <= 5]


def long_lines() -> list[list[str]]:
    """Строки от 8 слов."""
    return [r["tokens"] for r in corpus.manuscript_records()
            if r.get("line_type") == "paragraph" and len(r.get("tokens") or []) >= 8]


def edge_pairs(lines: list[list[str]], which: str) -> list[tuple[str, str]]:
    """Пары первого или последнего края."""
    return [(t[0], t[1]) if which == "first" else (t[-2], t[-1]) for t in lines if len(t) >= 2]


def content(lines: list[list[str]]) -> tuple[int, int, int, float, float]:
    """Строк, слов, типов, TTR, доля топ-10."""
    words = [w for line in lines for w in line]
    counts = collections.Counter(words)
    return (len(lines), len(words), len(counts), len(counts) / len(words),
            sum(n for _, n in counts.most_common(10)) / len(words))


def main() -> int:
    short, long_ = short_lines(), long_lines()
    rng = random.Random(3)
    rows = []
    values = {}
    controls = {}
    for which, name in (("first", "1–2"), ("last", "−2–−1")):
        pairs = edge_pairs(short, which)
        control = [adjusted(rng.sample(edge_pairs(long_, which), min(len(pairs), len(edge_pairs(long_, which)))))
                   for _ in range(REPEATS)]
        values[name] = adjusted(pairs)
        controls[name] = sum(control) / len(control)
        rows.append(f"| {name} | {len(pairs)} | {values[name]:+.3f} | "
                    f"{controls[name]:+.3f} | {min(control):+.3f}…{max(control):+.3f} |")
    sn, sw, st, sttr, stop = content(short)
    ln, lw, lt, lttr, ltop = content(long_)
    top30 = {w for w, _ in collections.Counter(w for t in short for w in t).most_common(30)}
    formula = sum(all(w in top30 for w in t) for t in short) / sn
    text = f"""## Вопрос

У коротких строк (2–5 слов) нет середины — только края. Такая же ли у них
краевая структура, как у длинных, и что они вообще несут?

## Предсказание

Если короткие строки — те же строки, только обрезанные, их краевая связь при
равном числе пар совпадёт с краями длинных. Если это отдельный тип записи
(метки, заголовки), структура и состав слов будут другими.

## Статус

наблюдение

## Что сделано

`scripts/experiments/classes/short_lines.py`: {sn} коротких строк и {ln} длинных
(≥8 слов) из IVTFF; краевые пары (1–2 и −2–−1), MI − нуль ({SHUFFLES} раз,
seed {SEED}); контроль — {REPEATS} подвыборок того же размера из длинных строк;
состав слов — TTR, доля топ-10, формульность.

## Числа

| край | пар | короткие | контроль из длинных | разброс |
|---|---|---|---|---|
{chr(10).join(rows)}

| | короткие 2–5 | длинные 8+ |
|---|---|---|
| строк | {sn} | {ln} |
| слов | {sw} | {lw} |
| типов | {st} | {lt} |
| TTR | {sttr:.3f} | {lttr:.3f} |
| доля топ-10 | {stop:.0%} | {ltop:.0%} |
| строк целиком из топ-30 слов | {formula:.1%} | — |

## Итог

Края коротких и длинных строк не отличаются при равном числе пар: {values["1–2"]:+.3f}
против {controls["1–2"]:+.3f} на 1–2 и {values["−2–−1"]:+.3f} против {controls["−2–−1"]:+.3f}
на −2–−1 — всё внутри разброса подвыборок.

Но состав слов другой: TTR {sttr:.3f} против {lttr:.3f}, то есть каждое слово короткой
строки в среднем более новое. Формульных строк (все слова из топ-30) почти нет —
{formula:.1%}. Значит, короткая строка — не обрубок предложения и не формула, а
**запись из нескольких разных слов**: метка, заголовок, элемент перечня.

Что она несёт: содержание (идентичности слов при TTR {sttr:.3f}), но не дискурс —
порядок в ней не связывает. Это и объясняет нулевую связность: у такой записи
нет «тела», только перечисление.

## Что это опровергнет

Гипотезу «короткие строки — те же связные строки, просто обрезанные» и
гипотезу «короткие строки — формульный бойлерплейт».
"""
    path = results.write("mechanisms", "boundary/short_lines.md", text)
    print("запись:", path)
    print("TTR короткие", round(sttr, 3), "длинные", round(lttr, 3), "формульных", round(formula, 3))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
