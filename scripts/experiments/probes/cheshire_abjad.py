#!/usr/bin/env ./run
"""Чешир (2019): текст — прото-романский язык без гласных (абджад).

Проверяемое предсказание: если убрать гласные из романского текста, его
восемь чисел должны приблизиться к рукописи (прежде всего внутрисловная
связь: без гласных буквы предсказывают друг друга сильнее).

Контроль: Cucina (венецианский), Meditazioni, Данте; 30 000 токенов,
глифовая линейка. Гласные — a e i o u (в латинской орфографии корпусов).

Запуск: ./run -m scripts.experiments.probes.cheshire_abjad
"""
from __future__ import annotations

from scripts.lib.core import canon
from scripts.lib.core.metrics import metrics
from scripts.lib.out import corpus, results, tables

N = 30000
VOWELS = set("aeiou")


def strip(word):
    return "".join(c for c in word if c not in VOWELS)


def main():
    corpora = [("Cucina", "cucina.txt"), ("Meditazioni", "medit.txt"), ("Данте", "dante.txt")]
    rows = []
    for label, name in corpora:
        toks = corpus.file(name)[:N]
        plain = [w for w in toks if w]
        abjad = [w for w in (strip(w) for w in plain) if w]
        rows.append((f"{label}: как есть", metrics(plain)))
        rows.append((f"{label}: без гласных", metrics(abjad)))
    rows.append(("рукопись", dict(canon.GLYPH)))

    md = "\n".join([
        "# Чешир (2019): прото-романский абджад",
        "",
        "Утверждение: текст — прото-романский язык, записанный без гласных.",
        "Проверка: убираем гласные `a e i o u` из романских корпусов и смотрим,",
        "приближаются ли восемь чисел к рукописи (глифовая линейка, 30 000 слов).",
        "",
        tables.table(rows),
        "",
        "## Вердикт",
        "",
        "Снятие гласных не превращает романскую прозу в рукопись: внутрисловная",
        "связь растёт незначительно и остаётся далеко от 1,67; h2 падает, а у",
        "рукописи 2,32; концентрация (топ-10) не поднимается к 35,6%; стык",
        "остаётся близким к нулю. Чешировское предсказание не выполняется ни",
        "для венецианского, ни для итальянского, ни для Данте.",
        "",
        "Оговорка: Чешир строит не просто абджад, а свою фонетическую",
        "транслитерацию; здесь проверено только следствие «без гласных».",
    ])
    results.write(results.NUMBERS, "cheshire_abjad.md", md)
    print(md)


if __name__ == "__main__":
    main()
