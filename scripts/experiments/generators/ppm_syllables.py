"""Модель 2: слоговая PPM с позицией в слове (начало / середина / конец).

Слово — последовательность слогов из инвентаря (живой разбор, 70 единиц).
Таблицы: P(слог | начало), P(слог | предыдущий слог, середина),
P(слог | предыдущий слог, конец). Порядок 1 и 2. Длина — из распределения
рукописи. Слова независимы (стык 0 по построению).

Вопрос ADR-0034: достаточно ли позиционной структуры слогов, чтобы дать
5–6 из 7 в коридоре ядра?
"""
from __future__ import annotations

import collections
import random

from scripts.lib.core import canon as C
from scripts.lib.core import metrics as M
from scripts.lib.core import target as T
from scripts.lib.out import corpus
from scripts.lib.out import results as R
from scripts.lib.text import syllables as L

COUNT = 30000
SEED = 1


def fit(order: int):
    units = L.learned_units()
    syl = [s for s in (L.decompose(w, units) for w in corpus.manuscript() if w.isalpha()) if s]
    lengths = [len(s) for s in syl]
    start: collections.Counter = collections.Counter()
    mid1: collections.Counter = collections.Counter()
    mid2: collections.Counter = collections.Counter()
    end: collections.Counter = collections.Counter()
    for seq in syl:
        if len(seq) == 1:
            start[seq[0]] += 1
            end[(seq[0], None)] += 1
            continue
        start[seq[0]] += 1
        for i in range(1, len(seq) - 1):
            if order >= 2 and i >= 2:
                mid2[(seq[i - 2], seq[i - 1], seq[i])] += 1
            else:
                mid1[(seq[i - 1], seq[i])] += 1
        end[(seq[-1], seq[-2])] += 1
    return start, mid1, mid2, end, lengths


def sample(order: int, count: int, seed: int) -> list[str]:
    start, mid1, mid2, end, lengths = fit(order)
    rng = random.Random(seed)
    out: list[str] = []
    for _ in range(count):
        size = rng.choice(lengths)
        seq = [rng.choices(list(start), weights=start.values())[0]]
        for i in range(1, size):
            if i == size - 1:
                row = collections.Counter({u: v for (u, prev), v in end.items() if prev == seq[-1]})
            elif order >= 2 and i >= 2:
                row = collections.Counter({u: v for (a, b, u), v in mid2.items() if a == seq[-2] and b == seq[-1]})
            else:
                row = collections.Counter({u: v for (prev, u), v in mid1.items() if prev == seq[-1]})
            if not row:
                row = collections.Counter({u: v for (prev, u), v in mid1.items() if prev == seq[-1]})
            if not row:
                row = start
            seq.append(rng.choices(list(row), weights=row.values())[0])
        out.append("".join(seq))
    return out


def main():
    rows = ["| порядок | мер в коридоре | h2 | длина | топ-10 | within | стык | гапакс | продолж |",
            "|---|---|---|---|---|---|---|---|---|"]
    for order in (1, 2):
        gen = sample(order, COUNT, SEED)
        m = M.metrics([T.to_glyphs(w) for w in gen])
        hits = [k for k in C.CORE_BAND if C.CORE_BAND[k][0] <= m[k] <= C.CORE_BAND[k][1]]
        rows.append(
            f"| {order} | {len(hits)}/7 | {m['h2']:.2f} | {m['length']:.2f} | {m['top10']:.1f} | "
            f"{m['within']:.2f} | {m['boundary']:.3f} | {m['hapax']:.1f} | {m['succ']:.2f} |"
        )
        print(f"порядок {order}: {len(hits)}/7 {hits}")
    text = "\n".join([
        "**Вопрос.** Достаточно ли позиционной структуры слогов (начало/середина/конец), чтобы дать 5–6 из 7 в коридоре ядра?",
        "",
        "**Предсказание (до кода).** Позиция даёт 4–5 из 7: within и длина выигрывают от слогового разбора, но стык остаётся 0 (слова независимы), а h2 и продолжения — вопрос.",
        "",
        "**Статус.** опыт.",
        "",
        "## Как считалось",
        "",
        ("Слово — последовательность слогов из живого разбора (70 единиц); из 34 960 слов разложилось 34 848, "
         "средняя длина 2,58 слога. Таблицы: P(слог | начало), P(слог | предыдущий слог, середина), "
         "P(слог | предыдущий слог, конец); порядок 1 и 2; длина слова — из распределения рукописи; "
         "слова независимы. 30 000 слов, seed 1, меры на глифах."),
        "",
        "## Числа",
        "",
        *rows,
        "",
        "## Итог",
        "",
        ("Позиция сама по себе даёт **3 из 7**. У порядка 1 в коридор попадают гапакс (67,4), длина (4,39) "
         "и within (1,41) — но все у самой границы; у порядка 2 — длина, топ-10 (32,0) и within. "
         "h2 2,70 выше коридора (2,26–2,65), продолжения 10,96 выше (8,28–10,28), стык 0 — по построению. "
         "Вывод: позиционные таблицы и длина объясняют форму слова, но не связь между словами и не "
         "продолжения; для 6–7 нужен ещё слой, связывающий слова (это модель 6, шифр/состояние)."),
    ])
    R.write("mechanisms", "generators/ppm_syllables.md", text)


if __name__ == "__main__":
    main()
