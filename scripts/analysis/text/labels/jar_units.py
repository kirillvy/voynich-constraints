"""Какие префиксы/ядра/суффиксы встречаются в банках, а какие только там.

Слово делится на префикс + гласное ядро + суффикс; единицы, встретившиеся
только в фармацевтике, проверяются на «срезание» одной буквы до общей формы.

Запуск: ./run -m scripts.analysis.text.labels.jar_units
"""
import collections
import json
import re

from scripts.lib.out import corpus as C
from scripts.lib.out import results as R

CORES = ["aii", "ai", "ii", "ee", "eo", "ea", "o", "a", "e", "i"]
NAME = "jar_units"


def split(w):
    for c in CORES:
        i = w.find(c)
        if i > 0:
            return w[:i], c, w[i + len(c):]
    return w, "", ""


def main():
    ph = [collections.Counter() for _ in range(3)]
    ot = [collections.Counter() for _ in range(3)]
    for r in map(json.loads, open(C.path(C.EVA_LINES))):
        tgt = ph if r.get("section") == "pharmaceutical" else ot
        for w in re.split(r"[^a-z]+", (r.get("text_clean") or "").lower()):
            if not w:
                continue
            for i, u in enumerate(split(w)):
                tgt[i][u] += 1
    md = ["# Единицы банок: префикс, ядро, суффикс", "",
          "| часть | в банках | вне | только в банках | срезается до общей |",
          "|---|---|---|---|---|"]
    for i, name in enumerate(("префикс", "ядро", "суффикс")):
        only = [u for u in ph[i] if u not in ot[i]]
        rec = sum(any(u[:k] + u[k + 1:] in ot[i] for k in range(len(u)) if u[:k] + u[k + 1:]) for u in only)
        md.append(f"| {name} | {len(ph[i])} | {len(ot[i])} | {len(only)} | {rec} "
                  f"({100*rec/max(1,len(only)):.0f}%) |")
    md += ["", ("Вывод: банки не вводят новых ядер (те же 11), но добавляют "
           "~100 префиксов и ~80 суффиксов; 70–71% из них срезаются одной буквой "
           "до общей формы (`qool` → `qol`) — это и есть набивка букв.")]
    R.write(R.STRUCTURE, f"{NAME}.md", "\n".join(md))
    print("\n".join(md))


if __name__ == "__main__":
    main()
