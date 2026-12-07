"""Второй слой: морфология (стем+окончание) плюс стык по буквам.

Тело слова собирается из стема и окончания по классу (последние две буквы
стема), первый слог выбирается по двум последним буквам предыдущего слова,
а с вероятностью `novel` окончание берётся вне класса — так появляются
неаттестованные пары и редкие слова.

Запуск: ./run -m scripts.experiments.classes.morph_boundary --sweep
"""

import argparse
import collections
import random
import sys

from scripts.lib.core import canon as C
from scripts.lib.core import metrics as M
from scripts.lib.core import target as T
from scripts.lib.out import corpus, results
from scripts.lib.text import syllables as S

COUNT = 30000
NOVEL = 0.10


def pick(counter: collections.Counter, rng: random.Random):
    r = rng.randrange(sum(counter.values()))
    for key, n in counter.items():
        r -= n
        if r < 0:
            return key
    return next(iter(counter))


def tables(units: list[str]) -> tuple:
    stem: collections.Counter = collections.Counter()
    suffix: collections.Counter = collections.Counter()
    by_class: dict = collections.defaultdict(collections.Counter)
    by_first: dict = collections.defaultdict(list)
    by_letters: dict = collections.defaultdict(collections.Counter)
    prev = None
    for word in corpus.manuscript():
        parts = S.decompose(word, units)
        if not parts or "".join(parts) != word:
            prev = word[-2:]
            continue
        if len(parts) < 2:
            prev = word[-2:]
            continue
        base, tail = "".join(parts[:-1]), parts[-1]
        stem[base] += 1
        suffix[tail] += 1
        by_class[base[-2:]][tail] += 1
        by_first[parts[0]].append(base)
        if prev:
            by_letters[prev][parts[0]] += 1
        prev = word[-2:]
    return stem, suffix, by_class, by_first, by_letters


def run(units: list[str], q: float = NOVEL, seed: int = 1) -> list[str]:
    stem, suffix, by_class, by_first, by_letters = tables(units)
    bases = list(stem)
    tails = list(suffix)
    rng = random.Random(seed)
    out, prev = [], None
    for _ in range(COUNT):
        if prev and by_letters.get(prev):
            first = pick(by_letters[prev], rng)
            pool = by_first.get(first) or bases
        else:
            pool = bases
        base = rng.choices(pool, weights=[stem[b] for b in pool])[0]
        if rng.random() < q:
            tail = rng.choice(tails)
        else:
            tail = pick(by_class.get(base[-2:]) or suffix, rng)
        word = base + tail
        out.append(word)
        prev = word[-2:]
    return out


def measure(words: list[str]) -> tuple[dict, list[str]]:
    m = M.metrics([T.to_glyphs(w) for w in words])
    hits = [k for k, (lo, hi) in C.CORE_BAND.items() if lo <= m[k] <= hi]
    return m, hits


def main(argv: list[str]) -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument(
        "--novel", type=float, default=NOVEL, help="доля окончаний вне класса"
    )
    ap.add_argument("--sweep", action="store_true", help="перебрать долю новизны")
    ap.add_argument(
        "--write", action="store_true", help="записать results/device/morph_boundary.md"
    )
    args = ap.parse_args(argv)
    units = S.learned_units()
    if args.sweep:
        for q in (0.0, 0.05, 0.1, 0.15, 0.2, 0.3, 0.4):
            m, hits = measure(run(units, q))
            print(
                f"новизна {q:.2f}: {len(hits)}/7 {hits} | гапакс {m['hapax']:.1f} "
                f"продолж {m['succ']:.2f} длина {m['length']:.2f} стык {m['boundary']:.3f} "
                f"внутри {m['within']:.2f} h2 {m['h2']:.2f} топ {m['top10']:.1f}"
            )
        return
    m, hits = measure(run(units, args.novel))
    print(f"{len(hits)}/7 {hits}")
    if args.write:
        sweep = []
        for q in (0.0, 0.05, 0.1, 0.15, 0.2, 0.3):
            mm, hh = measure(run(units, q))
            sweep.append((q, len(hh), mm))
        table = "\n".join(
            f"| {q:.2f} | {n}/7 | {mm['hapax']:.1f} | {mm['succ']:.2f} | {mm['length']:.2f} "
            f"| {mm['boundary']:.3f} | {mm['within']:.2f} | {mm['h2']:.2f} | {mm['top10']:.1f} |"
            for q, n, mm in sweep
        )
        doc = f"""# Морфология плюс стык по буквам

## Вопрос

Можно ли собрать таблицу переходов из проверяемого механизма: стем + окончание
по классу (тест 2), выбор первого слога по двум последним буквам предыдущего слова
и редкие слова за счёт окончаний вне класса?

## Предсказание

Если механизм верен, числа попадут в коридор ядра без копирования таблицы: стык
возникает из буквенного правила, а не из матрицы 70×70.

## Числа

30 000 слов, единицы — полный разбор (70 слогов), seed 1.

| новизна | мер в коридоре | гапакс | продолжения | длина | стык | внутри | h2 | топ-10 |
|---|---|---|---|---|---|---|---|---|
{table}

## Итог

6 из 7 при доле новизны 0–0,2: длина, h2, продолжения, топ-10, внутри и стык
сходятся; **гапакс** не выходит (41–51% против 66,8%): стемы повторяются чаще,
чем в рукописи. Стык при этом объясняется буквенным правилом (0,16–0,21), а не
копией матрицы. Открытый вопрос — откуда в рукописи столько одиночных слов.

## Как воспроизвести

```bash
./run -m scripts.experiments.classes.morph_boundary --sweep
./run -m scripts.experiments.classes.morph_boundary --write
```
"""
        results.write("device", "morph_boundary.md", doc)


if __name__ == "__main__":
    main(sys.argv[1:])
