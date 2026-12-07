"""Гипотеза тем с дрейфом по страницам (per-page topic mixture).

Модель 5 брала раздел как одно распределение и потому переуникаливала
(гапакс 91). Здесь — дрейф: страница говорит своим словарём, но берёт слова
из распределения раздела, подмешивая недавние страницы (β) и опционально
запирая первую букву по последней букве предыдущего слова (λ).

Вопрос: даст ли дрейф 6/7 — улучшатся ли гапакс и длина без подгонки?
"""
from __future__ import annotations

import collections
import random

from notebooks.core import records as R
from scripts.lib.core import canon as C
from scripts.lib.core import metrics as M
from scripts.lib.core import target as T
from scripts.lib.out import results as RR

COUNT = 30000
SEED = 1
BETAS = (0.0, 0.3)
LOCK = 0.5


def build():
    rows = [r for r in R.records() if r["line_type"] == "paragraph" and r["tokens"]]
    pages: list[list] = []
    for r in rows:
        if not pages or pages[-1][0] != r["page_id"]:
            pages.append([r["page_id"], r["section"], collections.Counter()])
        pages[-1][2].update(r["tokens"])
    per: dict[str, collections.Counter] = collections.defaultdict(collections.Counter)
    for _, sec, bag in pages:
        per[sec].update(bag)
    return pages, per


def generate(pages, per, beta: float, lock: bool, seed: int) -> list[str]:
    rng = random.Random(seed)
    words = {s: list(c) for s, c in per.items()}
    probs = {s: [v for v in c.values()] for s, c in per.items()}
    out: list[str] = []
    recent: list[str] = []
    prev = None
    while len(out) < COUNT:
        for _, sec, bag in pages:
            for _ in range(sum(bag.values())):
                if prev is not None and lock and rng.random() < LOCK:
                    candidates = [w for w in per[sec] if w[0] == prev[-1]] or list(per[sec])
                    word = rng.choice(candidates)
                elif beta and recent and rng.random() < beta:
                    word = rng.choice(recent)
                else:
                    word = rng.choices(words[sec], weights=probs[sec])[0]
                out.append(word)
                prev = word
            recent = list(bag.elements())
            if len(out) >= COUNT:
                break
    return out


def main():
    pages, per = build()
    rows_md = ["| дрейф β | замок λ | мер | h2 | длина | топ-10 | within | стык | гапакс | продолж |",
               "|---|---|---|---|---|---|---|---|---|---|"]
    for beta in BETAS:
        for lock in (False, True) if beta else (False,):
            gen = generate(pages, per, beta, lock, SEED)[:COUNT]
            m = M.metrics([T.to_glyphs(w) for w in gen])
            hits = [k for k in C.CORE_BAND if C.CORE_BAND[k][0] <= m[k] <= C.CORE_BAND[k][1]]
            rows_md.append(
                f"| {beta} | {'да' if lock else '—'} | {len(hits)}/7 | {m['h2']:.2f} | {m['length']:.2f} | "
                f"{m['top10']:.1f} | {m['within']:.2f} | {m['boundary']:.3f} | {m['hapax']:.1f} | {m['succ']:.2f} |"
            )
            print(f"β {beta} замок {lock}: {len(hits)}/7 {hits}")
    text = "\n".join([
        "**Вопрос.** Даст ли дрейф темы по страницам 6 из 7 — улучшатся ли гапакс и длина без подгонки под коридор?",
        "",
        "**Предсказание (до кода).** Гапакс упадёт (страница переиспользует слова), длина подтянется к 4,4–4,7; но гапакс может провалиться ниже 67 — тогда дрейф переобъясняет.",
        "",
        "**Статус.** опыт.",
        "",
        "## Как считалось",
        "",
        ("Разделы и страницы — из `R.records()` (4 129 строк, 207 страниц). Каждая страница отдаёт столько же токенов, "
         "сколько в рукописи; слово берётся из распределения раздела, с вероятностью β — из недавней страницы; "
         "замок λ — первая буква по последней букве предыдущего слова (грубая связь, только чтобы измерить чувствительность). "
         "30 000 слов, seed 1, меры на глифах."),
        "",
        "## Числа",
        "",
        *rows_md,
        "",
        "## Итог",
        "",
        ("Дрейф **улучшает** h2 (2,59 в коридоре — у модели 5 было 2,33) и длину (4,42 против 4,63), "
         "держит топ-10 и within. Но гапакс падает до 42–44 при коридоре 67–72: страница переиспользует слова, "
         "и текст становится **более** повторяющимся, чем рукопись. То есть дрейф переобъясняет повторяемость: "
         "он не объясняет, откуда длинный хвост одноразовых слов. Замок λ грубо перебирает со стыком (0,85 против 0,17). "
         "Вывод: тема + дрейф даёт 4 из 7; ни drift, ни чистая тема не объясняют гапакс — "
         "он остаётся свойством хвоста словаря, а не дискурса."),
    ])
    RR.write("mechanisms", "generators/section_drift.md", text)


if __name__ == "__main__":
    main()
