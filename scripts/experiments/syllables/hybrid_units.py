"""Компромиссный инвентарь: ручные единицы + парадигмальные (ADR-0025).

Вопрос: можно ли объединить точность ручных слогов и покрытие парадигмальных
единиц так, чтобы на отложенных разборах деление было лучше обоих по F1.

Ручные — 70 единиц из 237 выбранных разборов; парадигмальные — 261 единица
attested (ADR-0023). Деление — ДП, цена единицы = штраф (ручные дешевле) / длина.
Штраф выбирается на train-половине разборов, проверяется на test-половине.

Запуск:
    ./run -m scripts.experiments.syllables.hybrid_units --write
"""
from __future__ import annotations

import collections
import hashlib
import math
import re
import sys

from scripts.experiments.syllables import projection as J
from scripts.lib.out import corpus
from scripts.lib.out import results as R
from scripts.lib.text.syllables import learned_units

PENALTIES = (1.0, 1.5, 2.0, 3.0, 4.0, 6.0, 8.0, 12.0)
PREDICTION = """Гибрид с подобранным штрафом даёт на отложенной половине разборов
F1 не ниже обоих краёв (ручные ≈ 0,75, attested ≈ 0,69) и recall ≥ 0,8.
Если нет — ручные единицы задают потолок, а парадигмальные добавляют только
покрытие, но не точность."""


def split_index(i: int) -> int:
    return int(hashlib.md5(str(i).encode()).hexdigest(), 16) % 100


def boundaries(parts: list[str], total: int) -> set[int]:
    out: set[int] = set()
    pos = 0
    for u in parts[:-1]:
        pos += len(u)
        out.add(pos)
    return out


def segment(word: str, units: set[str], manual: set[str], penalty: float) -> list[str] | None:
    n = len(word)
    best = [math.inf] * (n + 1)
    back: list[tuple[int, str] | None] = [None] * (n + 1)
    best[0] = 0.0
    for i in range(1, n + 1):
        for j in range(max(0, i - 8), i):
            u = word[j:i]
            if u not in units or best[j] == math.inf:
                continue
            c = best[j] + (1.0 if u in manual else penalty) / len(u)
            if c < best[i]:
                best[i] = c
                back[i] = (j, u)
    if best[n] == math.inf:
        return None
    out: list[str] = []
    i = n
    while i > 0:
        j, u = back[i]
        out.append(u)
        i = j
    return out[::-1]


def measure(readings, units, manual, penalty) -> tuple[float, float, float]:
    hit = ours = man = 0
    for i, r in enumerate(readings):
        typ = _text(r)
        mb = _manual_bounds(r, typ)
        parts = segment(typ, units, manual, penalty)
        if not parts:
            continue
        ob = boundaries(parts, len(typ))
        hit += len(ob & mb)
        ours += len(ob)
        man += len(mb)
    p = hit / max(1, ours)
    r_ = hit / max(1, man)
    return p, r_, 2 * p * r_ / max(1e-9, p + r_)


def _text(r) -> str:
    from scripts.mechanisms.generators.syllables import Word
    return Word(r.units).text


def _manual_bounds(r, typ: str) -> set[int]:
    out: set[int] = set()
    pos = 0
    for u in r.units:
        pos += len(re.sub(r"\([kt]\)", "", u))
        out.add(pos)
    out.discard(len(typ))
    return out


def main(argv: list[str] | None = None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    from scripts.experiments.syllables import projection as _J
    rds = _J.readings() if hasattr(_J, "readings") else None
    if rds is None:
        from scripts.mechanisms.generators.syllables import readings
        rds = readings()
    man = learned_units()
    att = set(J.learn_units(collections.Counter(corpus.manuscript()), attested=True))
    letters = {c for t in corpus.manuscript() for c in t}
    units = man | att | letters
    train = [r for i, r in enumerate(rds) if split_index(i) < 50]
    test = [r for i, r in enumerate(rds) if split_index(i) >= 50]
    best = None
    for pen in PENALTIES:
        p, r, f = measure(train, units, man, pen)
        if best is None or f > best[2]:
            best = (pen, p, r, f)
    pen, _, _, _ = best
    rows = [("ручные + буквы", *measure(test, man | letters, man, 1.0)),
            ("attested + буквы", *measure(test, att | letters, set(), 1.0)),
            (f"гибрид (штраф {pen:g})", *measure(test, units, man, pen))]
    for name, p, r, f in rows:
        print(f"{name:22s} precision {p:.3f} recall {r:.3f} F1 {f:.3f}")
    if "--write" in argv:
        body = "\n".join(f"| {n} | {p:.3f} | {r:.3f} | {f:.3f} |" for n, p, r, f in rows)
        R.write("mechanisms", "generators/syllable_hybrid.md", f"""# Компромиссный инвентарь: ручные + парадигмальные единицы

**Статус:** наблюдение. **ADR:** 0025.
**Команда:** `./run -m scripts.experiments.syllables.hybrid_units --write`.
**Скрипт:** `scripts/experiments/syllables/hybrid_units.py`.

## Вопрос

Можно ли объединить ручные единицы (точность) и парадигмальные (покрытие)
так, чтобы на отложенных разборах деление было лучше обоих?

## Предсказание (до прогона)

{PREDICTION}

## Числа

train: {len(train)} разборов, test: {len(test)}; штраф на ручную единицу выбран
по train: {pen:g}.

| деление | precision | recall | F1 |
|---|---:|---:|---:|
{body}

## Вывод

(заполняется после прогона)
""")
        print("запись: results/mechanisms/generators/syllable_hybrid.md")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
