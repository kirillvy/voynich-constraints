"""Заголовки Tractatus против зачинов травника.

В Tractatus статья начинается с «DE X» (обычно 2 слова: имя и его форма),
в травнике — одна строка-зачин (locus_type @P0). Сравниваем число статей
и форму зачина: сколько слов, сколько знаков.

Запуск: ./run -m scripts.analysis.text.labels.herbal_titles
"""
import collections
import json
import re
import statistics

from scripts.analysis.text.labels import herbal_volume as hv
from scripts.lib.out import corpora
from scripts.lib.out import corpus as C
from scripts.lib.out import results as R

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
            raw = r.get("text_clean") or ""
            t = hv.clean(raw)
            # «c@216;…» — обрыв разметки: первый токен 'c', а не слово
            if t and not (t[0] == "c" and raw.startswith("c@")):
                heads.append(t[0])
    # подписи фармацевтики: строки-label, отдельные слова
    pharma = []
    for r in map(json.loads, open(C.path(C.EVA_LINES))):
        if r.get("section") == "pharmaceutical" and r.get("line_type") == "label":
            t = hv.clean(r.get("text_clean") or "")
            if t:
                pharma.extend(t)
    pmean = round(statistics.mean(len(h) for h in pharma), 2) if pharma else 0

    tw = collections.Counter(len(t) for t in titles)
    rows = [
        ("статей", len(titles), len(heads), len(pharma)),
        ("уникальных имён", len({t[0] for t in titles}), len(set(heads)), len(set(pharma))),
        ("слов в записи (среднее)", round(statistics.mean(len(t) for t in titles), 2), 1.0, 1.0),
        ("уникальных / статей",
         round(len({t[0] for t in titles}) / len(titles), 3),
         round(len(set(heads)) / len(heads), 3),
         round(len(set(pharma)) / len(pharma), 3)),
        ("знаков (среднее)",
         round(statistics.mean(len(" ".join(t)) for t in titles), 2),
         round(statistics.mean(len(h) for h in heads), 2), pmean),
    ]
    md = ["# Заголовки Tractatus против зачинов травника и подписей фармацевтики", "",
          f"Tractatus (оглавление): {len(titles)} статей (слов в заголовке: "
          + ", ".join(f"{k} — {v}" for k, v in sorted(tw.items())) + ").", "",
          "| | Tractatus | травник | фармацевтика |", "|---|---|---|---|"]
    md += [f"| {a} | {b} | {c} | {d} |" for a, b, c, d in rows]
    md += ["", ("В оглавлении Tractatus статьи записаны как «De <имя>» — одно слово "
               f"({rows[3][1]:.1f} знака с «de»), как и зачины травника (6,1 знака). "
               "Формы («ALOE ALOEN»), которые давали второй счёт, — это уже заголовки "
               "в тексте, а не список статей. Статей в 3,5 раза больше, чем зачинов.")]
    R.write(R.STRUCTURE, f"{NAME}.md", "\n".join(md))
    print("\n".join(md))


if __name__ == "__main__":
    main()
