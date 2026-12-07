"""Модель 7: CV-шаблоны — согласный скелет, гласные вставляются по правилу.

Слово = согласный скелет (из рукописи) + гласные, вставленные после
согласного с вероятностью 0,6; гласная — из P(гласная | предыдущий
согласный). Слова независимы.

Вопрос ADR-0034: достаточно ли «алфавит = слоговые блоки CV» (то есть
рукопись — слоговое письмо), чтобы объяснить числа?
"""
from __future__ import annotations

import collections
import random

from scripts.lib.core import canon as C
from scripts.lib.core import metrics as M
from scripts.lib.core import target as T
from scripts.lib.out import corpus
from scripts.lib.out import results as R

COUNT = 30000
SEED = 1
VOWELS = "aeiouy"
INSERT = 0.6


def fit():
    words = [w for w in corpus.manuscript() if w.isalpha()]
    skeletons: list[str] = []
    for w in words:
        sk = "".join(ch for ch in w if ch not in VOWELS)
        if sk:
            skeletons.extend([sk] * min(1, 1))
    after: collections.Counter = collections.Counter()
    for w in words:
        prev = None
        for ch in w:
            if ch in VOWELS:
                if prev is not None:
                    after[(prev, ch)] += 1
            else:
                prev = ch
    return skeletons, after, VOWELS


def sample(count: int, seed: int) -> list[str]:
    skeletons, after, vowels = fit()
    rng = random.Random(seed)
    out: list[str] = []
    for _ in range(count):
        sk = rng.choice(skeletons)
        res: list[str] = []
        for i, ch in enumerate(sk):
            res.append(ch)
            if i < len(sk) - 1 and rng.random() < INSERT:
                row = collections.Counter({v: c for (p, v), c in after.items() if p == ch})
                if not row:
                    row = collections.Counter({v: 1 for v in vowels})
                res.append(rng.choices(list(row), weights=row.values())[0])
        out.append("".join(res))
    return out


def main():
    gen = sample(COUNT, SEED)
    m = M.metrics([T.to_glyphs(w) for w in gen])
    hits = [k for k in C.CORE_BAND if C.CORE_BAND[k][0] <= m[k] <= C.CORE_BAND[k][1]]
    print(f"CV: {len(hits)}/7 {hits} | " + " ".join(f"{k}={m[k]:.3f}" for k in ("h2", "length", "top10", "within", "boundary", "hapax", "succ")))
    text = "\n".join([
        "**Вопрос.** Достаточно ли «алфавит = слоговые блоки CV» (рукопись как слоговое письмо), чтобы объяснить числа?",
        "",
        "**Предсказание (до кода).** 1–2 из 7: скелет + вставки дают длину в коридоре, но within и h2 — мимо.",
        "",
        "**Статус.** опыт.",
        "",
        "## Как считалось",
        "",
        "Слово — согласный скелет из рукописи + гласные, вставленные после согласного с вероятностью 0,6; гласная — из P(гласная | предыдущий согласный). 30 000 слов, seed 1, меры на глифах.",
        "",
        "## Числа",
        "",
        "| h2 | длина | топ-10 | within | стык | гапакс | продолж | мер |",
        "|---|---|---|---|---|---|---|---|",
        f"| {m['h2']:.2f} | {m['length']:.2f} | {m['top10']:.1f} | {m['within']:.2f} | {m['boundary']:.3f} | {m['hapax']:.1f} | {m['succ']:.2f} | **{len(hits)}/7** |",
        "",
        "## Итог",
        "",
        f"CV-шаблоны дают **{len(hits)} из 7**. В коридор попадает только длина; h2 {m['h2']:.2f} высоко, within {m['within']:.2f} низко, гапакс {m['hapax']:.1f} вне, стык 0. Слоговое письмо с простыми CV само по себе не объясняет ни внутрисловную связь, ни h2.",
    ])
    R.write("mechanisms", "generators/cv_templates.md", text)


if __name__ == "__main__":
    main()
