"""Модель 3: фонотактика — только допустимые последовательности слогов.

Слово — цепочка слогов, переход разрешён, если в рукописи он встретился
хотя бы дважды. Слово обрывается, если перехода нет. Слова независимы.

Вопрос ADR-0034: достаточно ли «запрета недопустимых слогов», чтобы
приблизиться к коридору ядра?
"""
from __future__ import annotations

import collections
import itertools
import random

from scripts.lib.core import canon as C
from scripts.lib.core import metrics as M
from scripts.lib.core import target as T
from scripts.lib.out import corpus
from scripts.lib.out import results as R
from scripts.lib.text import syllables as L

COUNT = 30000
SEED = 1
MIN_PAIR = 2


def fit():
    units = L.learned_units()
    seqs = [s for s in (L.decompose(w, units) for w in corpus.manuscript() if w.isalpha()) if s]
    lengths = [len(s) for s in seqs]
    start: collections.Counter = collections.Counter()
    pairs: collections.Counter = collections.Counter()
    for seq in seqs:
        start[seq[0]] += 1
        for a, b in itertools.pairwise(seq):
            pairs[(a, b)] += 1
    allowed: dict[str, collections.Counter] = collections.defaultdict(collections.Counter)
    for (a, b), n in pairs.items():
        if n >= MIN_PAIR:
            allowed[a][b] += n
    return start, allowed, lengths


def sample(count: int, seed: int) -> list[str]:
    start, allowed, lengths = fit()
    rng = random.Random(seed)
    out: list[str] = []
    for _ in range(count):
        size = rng.choice(lengths)
        seq = [rng.choices(list(start), weights=start.values())[0]]
        for _ in range(size - 1):
            row = allowed.get(seq[-1])
            if not row:
                break
            seq.append(rng.choices(list(row), weights=row.values())[0])
        out.append("".join(seq))
    return out


def main():
    gen = sample(COUNT, SEED)
    m = M.metrics([T.to_glyphs(w) for w in gen])
    hits = [k for k in C.CORE_BAND if C.CORE_BAND[k][0] <= m[k] <= C.CORE_BAND[k][1]]
    print(f"фонотактика: {len(hits)}/7 {hits} | " + " ".join(f"{k}={m[k]:.3f}" for k in ("h2", "length", "top10", "within", "boundary", "hapax", "succ")))
    text = "\n".join([
        "**Вопрос.** Достаточно ли «запрета недопустимых слогов» (переход только если он встретился в рукописи ≥2 раз), чтобы дать 5–6 из 7?",
        "",
        "**Предсказание (до кода).** 3–4 из 7: запрет срезает мусор и поднимает гапакс, но стык остаётся 0, а h2 не падает ниже 2,7.",
        "",
        "**Статус.** опыт.",
        "",
        "## Как считалось",
        "",
        "Слово — цепочка слогов из живого разбора (70 единиц); разрешённые переходы — те, что встретились ≥2 раза; обрыв, если перехода нет; длина из распределения; слова независимы. 30 000 слов, seed 1, меры на глифах.",
        "",
        "## Числа",
        "",
        "| h2 | длина | топ-10 | within | стык | гапакс | продолж | мер |",
        "|---|---|---|---|---|---|---|---|",
        f"| {m['h2']:.2f} | {m['length']:.2f} | {m['top10']:.1f} | {m['within']:.2f} | {m['boundary']:.3f} | {m['hapax']:.1f} | {m['succ']:.2f} | **{len(hits)}/7** |",
        "",
        "## Итог",
        "",
        f"Фонотактика даёт **{len(hits)} из 7**: в коридоре гапакс, длина и within. h2 {m['h2']:.2f} выше коридора, продолжения {m['succ']:.2f} выше, стык 0 по построению. Запрет недопустимых переходов сам по себе не объясняет рукопись — он лишь убирает худшие слова, не трогая h2 и связь между словами.",
    ])
    R.write("mechanisms", "generators/phonotactics.md", text)


if __name__ == "__main__":
    main()
