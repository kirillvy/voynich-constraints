"""Гипотеза тем: что за общее ядро и держится ли тема на страницах.

Две проверки после `section_predictive.md`:
1. Ядро — слова, встречающиеся в ≥2 разделах. Если это служебная лексика,
   они должны быть короче, чаще и давать большую долю токенов; однораздельные —
   длиннее и реже.
2. Тема держится не только на разделе, но и на страницах: соседние страницы
   одного раздела должны быть лексически ближе, чем далёкие страницы того же раздела
   (косинус мешков слов). Блочность разделов по порядку страниц — определение,
   поэтому не считается.
"""
from __future__ import annotations

import collections
import math
import random

from notebooks.core import records as R
from scripts.lib.core import target as T
from scripts.lib.out import results as RR

FAR = 30  # минимальная дистанция «далёких» страниц


def main():
    rows = [r for r in R.records() if r["line_type"] == "paragraph" and r["tokens"]]
    order: list[str] = []
    for r in rows:
        if not order or order[-1] != r["page_id"]:
            order.append(r["page_id"])
    bags: dict[str, collections.Counter] = collections.defaultdict(collections.Counter)
    section: dict[str, str] = {}
    for r in rows:
        bags[r["page_id"]].update(r["tokens"])
        section[r["page_id"]] = r["section"]

    per: dict[str, collections.Counter] = collections.defaultdict(collections.Counter)
    for r in rows:
        per[r["section"]].update(r["tokens"])
    seen_in: dict[str, set[str]] = collections.defaultdict(set)
    total: collections.Counter = collections.Counter()
    for sec, counts in per.items():
        for word in counts:
            seen_in[word].add(sec)
            total[word] += counts[word]
    core = {w for w, secs in seen_in.items() if len(secs) >= 2}
    own = {w for w, secs in seen_in.items() if len(secs) == 1}
    n_tokens = sum(total.values())

    def profile(words: set[str]):
        lengths = [len(T.to_glyphs(w)) for w in words]
        freqs = sorted(total[w] for w in words)
        return (len(words), sum(lengths) / len(lengths), sum(freqs) / len(freqs), freqs[len(freqs) // 2])

    size, length, freq, median = profile(core)
    size_own, length_own, freq_own, median_own = profile(own)
    core_tokens = sum(total[w] for w in core) / n_tokens

    def cosine(a: collections.Counter, b: collections.Counter) -> float:
        na = math.sqrt(sum(v * v for v in a.values()))
        nb = math.sqrt(sum(v * v for v in b.values()))
        if not na * nb:
            return 0.0
        return sum(a.get(w, 0) * b.get(w, 0) for w in set(a) | set(b)) / (na * nb)

    near, far, cross = [], [], []
    for i, page in enumerate(order[:-1]):
        nxt = order[i + 1]
        value = cosine(bags[page], bags[nxt])
        (near if section[page] == section[nxt] else cross).append(value)
    rng = random.Random(1)
    index = {p: i for i, p in enumerate(order)}
    for _ in range(3000):
        a, b = rng.sample(order, 2)
        if section[a] == section[b] and abs(index[a] - index[b]) > FAR:
            far.append(cosine(bags[a], bags[b]))

    def mean(values):
        return sum(values) / len(values) if values else float("nan")

    text = "\n".join([
        "**Вопрос.** Что за общее ядро из 1 747 типов — служебная лексика или тематические слова? И держится ли тема на страницах, а не только на разделе?",
        "",
        "**Предсказание (до кода).** Ядро — короткие и частые слова, на них большая доля токенов; однораздельные — длиннее и реже, почти все гапакс. Соседние страницы одного раздела лексически ближе далёких того же раздела (косинус выше).",
        "",
        "**Статус.** опыт.",
        "",
        "## Как считалось",
        "",
        "Ядро — типы в ≥2 разделах; профиль: длина в глифах, средняя и медианная частота, доля токенов. Страницы — по порядку записей (`R.records()`), косинус мешков слов; «далёкие» — пары того же раздела с дистанцией >30 страниц.",
        "",
        "## Числа",
        "",
        "| | типов | длина | средняя частота | медиана | доля токенов |",
        "|---|---|---|---|---|---|",
        f"| общее ядро (≥2 раздела) | {size} | {length:.2f} | {freq:.1f} | {median:.0f} | {core_tokens:.1%} |",
        f"| однораздельные | {size_own} | {length_own:.2f} | {freq_own:.1f} | {median_own:.0f} | {1 - core_tokens:.1%} |",
        "",
        (f"Косинус мешков слов: соседние страницы одного раздела **{mean(near):.3f}** (n = {len(near)}); "
         f"далёкие того же раздела **{mean(far):.3f}** (n = {len(far)}); соседние разных разделов {mean(cross):.3f} "
         f"(n = {len(cross)}; у границы разделов)."),
        "",
        "## Итог",
        "",
        (f"Ядро — служебный слой: {size} типов (четверть словаря) дают {core_tokens:.1%} токенов, "
         f"они короче ({length:.2f} против {length_own:.2f}) и в разы чаще (медиана {median:.0f} против {median_own:.0f}). "
         "Однораздельные — длинные одноразовые слова, то есть гапакс. Значит, различие разделов — "
         "не различие «языков», а надстройка над общим ядром. "
         f"Тема при этом держится и на страницах: соседние страницы раздела ближе ({mean(near):.3f}) далёких ({mean(far):.3f}); "
         "тема дрейфует по ходу раздела, а не перемешана. Это то, чего у модели 5 не было: "
         "она брала раздел целиком, без страничного дрейфа."),
    ])
    RR.write("mechanisms", "generators/section_core.md", text)
    print(f"ядро {size} типов, {core_tokens:.1%} токенов; соседние {mean(near):.3f} / далёкие {mean(far):.3f}")


if __name__ == "__main__":
    main()
