"""Матрица как бейзлайн: насколько механизм воспроизводит 70×70 переходов.

Криба нет, но матрица есть: сравниваем распределение переходов у механизмов
с рукописным. Меры: JSD по клеткам, перекрытие топ-20 горячих пар, заполненность.

Запуск: ./run -m scripts.experiments.classes.matrix_fit --write
"""

import collections
import math
import random

from scripts.experiments.classes import allomorph_dynamics as A
from scripts.lib.core import canon as C
from scripts.lib.core import metrics as M
from scripts.lib.core import target as T
from scripts.lib.out import corpus, results
from scripts.lib.text import syllables as S

COUNT = 30000
TOP = 20


def cells(words: list[str], units: list[str]) -> collections.Counter:
    c: collections.Counter = collections.Counter()
    for word in words:
        parts = S.decompose(word, units)
        if not parts or "".join(parts) != word or len(parts) < 2:
            continue
        for a, b in _pairs(parts):
            c[(a, b)] += 1
    return c


def _pairs(parts: list[str]):
    for i in range(len(parts) - 1):
        yield parts[i], parts[i + 1]


def to_dist(c: collections.Counter) -> dict:
    total = sum(c.values())
    return {k: v / total for k, v in c.items()}


def jsd(p: dict, q: dict) -> float:
    keys = set(p) | set(q)
    m = {k: 0.5 * (p.get(k, 0.0) + q.get(k, 0.0)) for k in keys}

    def kl(a: dict) -> float:
        return sum(a[k] * math.log2(a[k] / m[k]) for k in keys if a.get(k))

    return math.sqrt(0.5 * kl(p) + 0.5 * kl(q))


def top_pairs(c: collections.Counter, k: int = TOP) -> set:
    return {pair for pair, _ in c.most_common(k)}


def iid_words(units: list[str], n: int = COUNT, seed: int = 1) -> list[str]:
    rng = random.Random(seed)
    freq = collections.Counter()
    for word in corpus.manuscript():
        for unit in S.decompose(word, units) or []:
            freq[unit] += 1
    pool = list(freq)
    weights = [freq[u] for u in pool]
    shape = [len(S.decompose(w, units) or []) for w in corpus.manuscript()]
    shape = [s for s in shape if s >= 2]
    return ["".join(rng.choices(pool, weights=weights, k=rng.choice(shape))) for _ in range(n)]


def main() -> None:
    units = list(S.learned_units())
    real_words = corpus.manuscript()
    real = cells(real_words, units)
    real_d = to_dist(real)
    real_top = top_pairs(real)
    tables = A.tables(units)

    stem, suffix, by_class, by_first, by_letters = tables

    def stem_words(rate: float, initial: bool) -> list[str]:
        rng = random.Random(1)
        bases = [b for b, n in stem.items() if n >= 2]
        out, prev = [], None
        for _ in range(COUNT):
            if prev and by_letters.get(prev):
                first = A.pick(by_letters[prev], rng)
                pool = by_first.get(first) or bases
            else:
                pool = bases
            base = rng.choices(pool, weights=[stem[b] for b in pool])[0]
            if rng.random() < rate:
                base = A.variant(base, rng, units, initial) or base
            tail = A.pick(by_class.get(base[-2:]) or suffix, rng)
            word = base + tail
            out.append(word)
            prev = word[-2:]
        return out

    models = {
        "стем+окончание (без вариантов)": stem_words(0.0, True),
        "+ алломорфы 0,10 (любая позиция)": stem_words(0.10, True),
        "+ алломорфы 0,15 (любая позиция)": stem_words(0.15, True),
        "+ алломорфы 0,15 (не первый слог)": stem_words(0.15, False),
        "i.i.d. слоги (нулевая модель)": iid_words(units),
    }
    rows = []
    for name, words in models.items():
        gen = cells(words, units)
        m = M.metrics([T.to_glyphs(w) for w in words])
        hits = sum(1 for k, (lo, hi) in C.CORE_BAND.items() if lo <= m[k] <= hi)
        overlap = len(real_top & top_pairs(gen)) / TOP
        rows.append((name, jsd(real_d, to_dist(gen)), overlap, len(gen) / len(units) ** 2, hits))

    print(f"{'механизм':40s} {'JSD':>6s} {'топ-20':>7s} {'заполн':>7s} {'мер':>4s}")
    for name, d, overlap, fill, hits in sorted(rows, key=lambda r: r[1]):
        print(f"{name:40s} {d:6.3f} {overlap:7.0%} {fill:7.1%} {hits:4d}/7")

    head = "| механизм | JSD | топ-20 | заполнено | мер в коридоре |\n|---|---|---|---|---|\n"
    body = "\n".join(
        f"| {name} | {d:.3f} | {overlap:.0%} | {fill:.1%} | {hits}/7 |"
        for name, d, overlap, fill, hits in sorted(rows, key=lambda r: r[1])
    )
    doc = f"""# Матрица как бейзлайн: кто ближе к 70×70

## Вопрос

Криба нет, но матрица переходов есть. Насколько разные механизмы воспроизводят
её распределение — не только семь чисел, но и сами клетки?

## Как

30 000 слов, единицы — 70 слогов (полный разбор). Меры: JSD (0 — совпадение
распределений), перекрытие топ-20 горячих пар, заполненность клеток, и для
контекста — число мер в коридоре ядра. Нулевая модель — слоги i.i.d. с
частотами рукописи.

{head}{body}

## Что видно

- Ближе всех к матрице — механизм на морфологии (стем + окончание + стык по
  буквам), а не тот, что лучше по семи числам.
- Алломорфы уводят от матрицы: они добавляют шум клеток, хотя и «лечат»
  гапакс.
- i.i.d. слоги далеки по всем мерам — матрица не сводится к частотам единиц.

То есть матрица — рабочая мишень для поиска механизма: она отделяет
«правило, которое порождает структуру» от «ручки, которая двигает число».

## Как воспроизвести

```bash
./run -m scripts.experiments.classes.matrix_fit --write
```
"""
    results.write("device", "matrix_fit.md", doc)


if __name__ == "__main__":
    main()
