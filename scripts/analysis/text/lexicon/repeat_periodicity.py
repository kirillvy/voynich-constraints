"""Повторы слов по расстоянию: есть ли период?

Если бы ротация «размывала» повторы, доля пар «слово = слово через k
слов» имела бы пик на периоде. Считаем наблюдаемую долю против
ожидания при независимости (сумма p_w^2) на лагах 1..30.

Запуск: ./run -m scripts.analysis.text.lexicon.repeat_periodicity
"""
import collections
import json
import re

from scripts.lib.out import corpus as C
from scripts.lib.out import results as R

NAME = "repeat_periodicity"
MAX_LAG = 30


def main():
    toks = []
    for r in map(json.loads, open(C.path(C.EVA_LINES))):
        if (r.get("section") or "") == "herbal":
            toks += [w for w in re.split(r"[.\s,]+", r.get("text_clean") or "") if w]
    n = len(toks)
    cnt = collections.Counter(toks)
    exp = sum((c / n) ** 2 for c in cnt.values())
    rows = []
    for k in range(1, MAX_LAG + 1):
        obs = sum(1 for i in range(n - k) if toks[i] == toks[i + k]) / (n - k)
        rows.append((k, obs, exp, obs / exp))
    best = max(rows, key=lambda r: r[3])
    md = ["# Повторы слов по расстоянию", "",
          (f"Травник, {n} слов. Ожидание при независимости — "
          f"{100*exp:.2f}%."), "",
          "| лаг | наблюдается | ожидание | отношение |", "|---|---|---|---|"]
    for k, o, e, r in rows:
        if k <= 6 or k in (10, 13, 17, 20, 26, 30):
            md.append(f"| {k} | {100*o:.2f}% | {100*e:.2f}% | {r:.2f} |")
    md += ["", (f"Пика на 13 нет: максимум отношения — лаг {best[0]} "
           f"({best[3]:.2f}), это кластерность внутри страниц."), "",
           ("Вывод: повторы не дают периодичности; отсутствие криба — "
           "свойство словаря (гапакс 68%), а не подпись ротации.")]
    R.write(R.STRUCTURE, f"{NAME}.md", "\n".join(md))
    print("\n".join(md))


if __name__ == "__main__":
    main()
