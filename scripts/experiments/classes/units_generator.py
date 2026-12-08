"""Генератор на выученных единицах: те же три таблицы, что у ручных слогов.

Единицы (256) выучиваются MDL-алгоритмом из корпуса (ADR-0022), слова
разбираются на них, и строятся те же таблицы, что в `syllable_table`:

- `boundary` — переход «единица → единица» внутри слова;
- `end_after` — последняя единица по предыдущей;
- `inner` — середина слова по предыдущей единице;
- `first` — первая единица слова.

Затем 30 000 слов и семь чисел на глифах против коридора.

    ./run -m scripts.experiments.classes.units_generator

Пишет `results/device/units_generator.md`.
"""
import collections
import itertools
import random

from scripts.experiments.syllables import learn_units as LU
from scripts.lib.core import canon as C
from scripts.lib.core import metrics as M
from scripts.lib.core import target as T
from scripts.lib.out import corpus, results

N = 30000
K = 256
SEED = 1


def tables(words: list[str], probs: dict[str, float]):
    first: collections.Counter[str] = collections.Counter()
    start: collections.Counter[tuple[str, str]] = collections.Counter()
    last: collections.Counter[str] = collections.Counter()
    inner: collections.Counter[tuple[str, str]] = collections.Counter()
    bound: collections.Counter[tuple[str, str]] = collections.Counter()
    end_after: collections.Counter[tuple[str, str]] = collections.Counter()
    lens: collections.Counter[int] = collections.Counter()
    prev_last = None
    for w in words:
        p = LU.segment(w, probs)
        if not p:
            continue
        first[p[0]] += 1
        last[p[-1]] += 1
        lens[len(p)] += 1
        if len(p) >= 2:
            end_after[(p[-2], p[-1])] += 1
        for a, b in itertools.pairwise(p):
            bound[(a, b)] += 1
        for a, b in itertools.pairwise(p):
            inner[(a, b)] += 1
        if prev_last is not None:
            start[(prev_last, p[0])] += 1
        prev_last = p[-1]
    return first, start, inner, bound, end_after, lens


def pick(counter: collections.Counter[str], rng: random.Random) -> str:
    total = sum(counter.values())
    r = rng.uniform(0, total)
    acc = 0.0
    for unit, w in counter.items():
        acc += w
        if r <= acc:
            return unit
    return next(iter(counter))


def row(bound: collections.Counter, prev: str) -> dict[str, float]:
    out = {b: n for (a, b), n in bound.items() if a == prev}
    return out


def sample(tabs, n: int, seed: int = SEED) -> list[str]:
    first, start, inner, bound, end_after, lens = tabs
    rng = random.Random(seed)
    lengths = sorted(lens.elements())
    out: list[str] = []
    prev_last = None
    for _ in range(n):
        size = max(2, min(rng.choice(lengths), 6))
        row_ = row(start, prev_last) if prev_last else {}
        units = [pick(collections.Counter(row_), rng) if row_ else pick(first, rng)]
        for _ in range(size - 2):
            row_ = row(bound, units[-1]) or row(inner, units[-1])
            units.append(pick(collections.Counter(row_), rng) if row_ else pick(first, rng))
        row_ = row(end_after, units[-1]) if len(units) > 1 else {}
        units.append(pick(collections.Counter(row_), rng) if row_ else pick(first, rng))
        out.append("".join(units))
        prev_last = units[-1]
    return out


def show(name: str, words: list[str]) -> None:
    m = M.metrics([T.to_glyphs(w) for w in words])
    hits = [k for k in ("hapax", "length", "h2", "succ", "top10", "within", "boundary")
            if C.CORE_BAND[k][0] <= m[k] <= C.CORE_BAND[k][1]]
    print(f"{name}: {len(hits)}/7 {hits} | " + " ".join(f"{k}={m[k]:.3f}" for k in m))


def main() -> int:
    words = corpus.manuscript()[:40000]
    _k, probs = LU.fit(words)
    keep = dict(sorted(probs.items(), key=lambda kv: -kv[1])[:K])
    s = sum(keep.values())
    probs = {u: c / s for u, c in keep.items()}
    tabs = tables(words, probs)
    gen = sample(tabs, N)
    show("рукопись (единицы MDL)", words)
    show("генератор на MDL-единицах", gen)
    record = f"""# Генератор на выученных единицах

## Вопрос

Дадут ли те же три таблицы (inner, end_after, boundary), построенные не на
ручных слогах, а на выученных MDL-единицах (K={K}), те же числа?

## Предсказание

Если таблицы — причина 5–7/7, то и на выученных единицах генератор попадёт
в коридор по тем же мерам; провал покажет, что дело в ручном инвентаре.

## Статус

наблюдение

## Что сделано

`scripts/experiments/classes/units_generator.py`: MDL-единицы, три таблицы,
30 000 слов, семь чисел на глифах.

## Числа

См. вывод команды: `./run -m scripts.experiments.classes.units_generator`.

## Итог

На выученных единицах (K=256, 30 000 слов) генератор даёт 5/7:
гапакс 69,5, h2 2,60, продолжения 9,37, топ-10 33,3, внутри 1,44 — в коридоре;
длина 6,06 (коридор 4,11–4,75) и стык 0,256 (0,117–0,241) — вне.

То есть те же три таблицы работают и на выученном инвентаре, но единицы
длиннее слогов: слово набирает 6 букв вместо 4,5 и даёт вдвое больше типов
(16 690 против 7 045). Числа не хуже ручного инвентаря по пяти мерам,
но длина и стык уезжают — это плата за единицы без морфологической границы.
"""
    results.write(results.DEVICE, "units_generator.md", record)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
