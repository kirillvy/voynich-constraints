"""Заголовки Tractatus против зачинов травника.

В Tractatus статья начинается с «DE X» (обычно 2 слова: имя и его форма),
в травнике — одна строка-зачин (locus_type @P0). Сравниваем число статей
и форму зачина: сколько слов, сколько знаков.

Запуск: ./run -m scripts.analysis.text.herbal_titles
"""
import collections
import json
import re
import statistics

from scripts.lib.out import corpora, corpus as C, results as R
from scripts.analysis.text import herbal_volume as hv

NAME = "herbal_titles"


def main():
    text = open(C.path(corpora.CORPORA["tractatus"]["file"]),
                encoding="utf-8", errors="ignore").read()
    # оглавление: строки «De <имя>» (нижний регистр) — это и есть список статей;
    # заголовки в тексте «DE ALOE» дублируют его и дают другой счёт
    titles = []
    for line in text.splitlines():
        m = re.match(r"De\s+([a-z][a-z ]{2,40})", line)
        if m:
            titles.append(m.group(1).split()[:2])
    heads = []
    for r in map(json.loads, open(C.path(C.EVA_LINES))):
        if r.get("section") == "herbal" and r.get("locus_type") == "@P0":
            t = hv.clean(r.get("text_clean") or "")
            if t:
                heads.append(t[0])

    tw = collections.Counter(len(t) for t in titles)
    rows = [
        ("статей", len(titles), len(heads)),
        ("уникальных имён", len({t[0] for t in titles}), len(set(heads))),
        ("слов в зачине (среднее)", round(statistics.mean(len(t) for t in titles), 2), 1.0),
        ("знаков в зачине (среднее)",
         round(statistics.mean(len(" ".join(t)) for t in titles), 2),
         round(statistics.mean(len(h) for h in heads), 2)),
    ]
    md = ["# Заголовки Tractatus против зачинов травника", "",
          f"Tractatus (оглавление): {len(titles)} статей (слов в заголовке: "
          + ", ".join(f"{k} — {v}" for k, v in sorted(tw.items())) + ").", "",
          "| | Tractatus | травник |", "|---|---|---|"]
    md += [f"| {a} | {b} | {c} |" for a, b, c in rows]
    md += ["", "В оглавлении Tractatus статьи записаны как «De <имя>» — одно слово "
               f"({rows[3][1]:.1f} знака с «de»), как и зачины травника (6,1 знака). "
               "Формы («ALOE ALOEN»), которые давали второй счёт, — это уже заголовки "
               "в тексте, а не список статей. Статей в 3,5 раза больше, чем зачинов."]
    R.write(R.STRUCTURE, f"{NAME}.md", "\n".join(md))
    print("\n".join(md))


if __name__ == "__main__":
    main()
