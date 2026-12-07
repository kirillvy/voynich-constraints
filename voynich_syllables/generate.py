"""Сэмплер слогового генератора.

Модель: слово = цепочка слогов; начало слова и стык берутся из таблиц
(с утечкой `leak` в общее распределение начал), с вероятностью `chains`
слово берётся целиком из репертуара рукописи с тем же началом.
"""

from __future__ import annotations

import random

from .tables import Tables

LEAK = 0.0
CHAINS = 0.0


def pick(counter, rng: random.Random):
    """Случайный ключ по весам."""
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
    leak: float = LEAK,
    chains: float = CHAINS,
    shorten: float = 0.0,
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
            table = tables.row(tables.bound, prev)
            unit = pick(table, rng) if table else pick(tables.first, rng)

        if rng.random() >= chains and tables.by_start.get(unit):
            word = pick(tables.by_start[unit], rng)
            parts = decompose(word, tables.units())
            prev = parts[-1] if parts else word[-1:]
            out.append(word)
            continue

        size = pick(tables.lens, rng)
        if rng.random() < shorten:
            size = max(1, size - 1)
        parts = [unit]
        for _ in range(size - 1):
            table = tables.row(tables.inner, parts[-1])
            if not table:
                break
            parts.append(pick(table, rng))
        prev = parts[-1]
        out.append("".join(parts))
    return out


def decompose(word: str, units: list[str]) -> list[str]:
    """Слово в слоги: жадно, самый длинный слог сначала."""
    out: list[str] = []
    i = 0
    while i < len(word):
        for unit in units:
            if word.startswith(unit, i):
                out.append(unit)
                i += len(unit)
                break
        else:
            return []
    return out
