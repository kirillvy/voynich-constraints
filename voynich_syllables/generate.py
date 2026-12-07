"""Сэмплер: слово = цепочка слогов из матриц 70×70, без словаря-репертуара."""

from __future__ import annotations

import random

from .tables import Tables


def pick(counter, rng: random.Random):
    items = list(counter.items())
    r = rng.randrange(sum(counter.values()))
    for key, n in items:
        r -= n
        if r < 0:
            return key
    return items[-1][0]


def generate(
    tables: Tables | None = None,
    count: int = 1000,
    seed: int = 1,
    leak: float = 0.0,
) -> list[str]:
    """Поток из `count` слов."""
    tables = tables or Tables()
    rng = random.Random(seed)
    out: list[str] = []
    prev = None
    for _ in range(count):
        if prev is None or rng.random() < leak:
            unit = pick(tables.first, rng)
        else:
            row = tables.row(tables.bound, prev)
            unit = pick(row, rng) if row else pick(tables.first, rng)

        size = pick(tables.lens, rng)
        if size <= 2:
            row = tables.row(tables.start_end, unit)
            last = pick(row, rng) if row else unit
            out.append(unit + last)
            prev = last
            continue

        parts = [unit]
        for i in range(size - 1):
            last_step = i == size - 2
            row = tables.row(tables.end_after if last_step else tables.inner, parts[-1])
            if not row:
                row = tables.row(tables.start_end, parts[-1]) or {parts[-1]: 1}
            parts.append(pick(row, rng))
        out.append("".join(parts))
        prev = parts[-1]
    return out
