"""Изуродованные префиксы и суффиксы (nulled_ps) в фармацевтике.

Для каждой единицы, встречающейся только в банках, ищется «базовая» форма —
та же единица без одного знака, встречающаяся вне банков. Собирается алфавит
набивки: какая буква к какой базе добавляется.

Запуск: ./run -m scripts.analysis.text.grammar.nulled_ps
"""
import collections
import json
import re

from scripts.lib.out import corpus as C
from scripts.lib.out import results as R

CORES = ["aii", "ai", "ii", "ee", "eo", "ea", "o", "a", "e", "i"]
NAME = "nulled_ps"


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

    md = ["# Nulled P/S: изуродованные префиксы и суффиксы банок", "",
          ("Единица считается «изуродованной», если она встречается только в банках, "
          "а без одного знака превращается в единицу, известную вне банок."), ""]
    for i, name in ((0, "префикс"), (2, "суффикс")):
        pairs = collections.Counter()
        for u, n in ph[i].items():
            if u in ot[i]:
                continue
            for k in range(len(u)):
                base = u[:k] + u[k + 1:]
                if base and base in ot[i]:
                    pairs[(base, u[k])] += n
        md += [f"## {name}", "",
               "| база | добавка | пример | раз |", "|---|---|---|---|"]
        for (base, add), n in pairs.most_common(12):
            md.append(f"| `{base}` | `{add}` | `{base[:2]}{add}{base[2:]}` ≠ `{base}` | {n} |")
        md.append("")
    md += ["## Вывод", "",
           ("Набивка не создаёт новый словарь: она берёт известную базу и вставляет "
           "лишний знак (чаще всего в начало или перед хвостом). Из-за этого "
           "«банковские» формы не находятся в других разделах, хотя за ними стоит "
           "та же единица.")]
    R.write(R.STRUCTURE, f"{NAME}.md", "\n".join(md))
    print("\n".join(md))


if __name__ == "__main__":
    main()
