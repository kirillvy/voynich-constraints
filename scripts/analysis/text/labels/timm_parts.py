"""Части слов по Тимму: лигатуры как единицы, начало и конец по разделам.

Тимм режет слово на лигатуры (`qo`, `cth`, `iin`, `dy` ...). Берём его же
список LIGATURES, считаем инвентарь групп и характерные начала/концы слов
по разделам (lift над остальными), сравниваем покрытие с 2-граммами.

Запуск: ./run -m scripts.analysis.text.labels.timm_parts
"""
import collections
import json

from scripts.analysis.text.labels import herbal_volume as hv
from scripts.lib.out import corpus as C
from scripts.lib.out import results as R
from scripts.mechanisms.generators.timm.constants import LIGATURES

NAME = "timm_parts"
ORDER = ["herbal", "pharmaceutical", "astronomical", "zodiac",
         "cosmological", "biological", "stars", "text_only"]
LIG = sorted(LIGATURES, key=len, reverse=True)


def seg(w):
    out, i = [], 0
    while i < len(w):
        for g in LIG:
            if w.startswith(g, i):
                out.append(g)
                i += len(g)
                break
        else:
            out.append(w[i])
            i += 1
    return out


def main():
    start = collections.defaultdict(collections.Counter)
    end = collections.defaultdict(collections.Counter)
    sec_tot = collections.Counter()
    all_groups = collections.Counter()
    for r in map(json.loads, open(C.path(C.EVA_LINES))):
        sec = r.get("section") or "?"
        for s in hv.clean(r.get("text_clean")):
            g = seg(s)
            sec_tot[sec] += 1
            all_groups.update(g)
            start[sec][g[0]] += 1
            end[sec][g[-1]] += 1
    N = sum(sec_tot.values())
    tot_s = collections.Counter()
    tot_e = collections.Counter()
    for sec in start:
        tot_s.update(start[sec])
        tot_e.update(end[sec])

    md = ["# Части слов по Тимму", "",
          f"Инвентарь групп: {len(all_groups)}; самых частых 10: "
          + ", ".join(f"`{g}`" for g, _ in all_groups.most_common(10)) + ".", "",
          "| раздел | начало слова | конец слова |", "|---|---|---|"]
    for sec in ORDER:
        cells = []
        for c in (start, end):
            top = c[sec].most_common(5)
            n = sec_tot[sec]
            cells.append(" · ".join(f"`{g}` {100*v/n:.0f}%" for g, v in top))
        md.append(f"| {sec} | {cells[0]} | {cells[1]} |")
    top_s = sum(v for _, v in tot_s.most_common(10))
    top_e = sum(v for _, v in tot_e.most_common(10))
    md += ["", (f"Топ-10 начал покрывают {100*top_s/N:.0f}% слов, "
               f"топ-10 концов — {100*top_e/N:.0f}% (по 2-граммам было 67% и 82%).")]
    R.write(R.STRUCTURE, f"{NAME}.md", "\n".join(md))
    print("\n".join(md))


if __name__ == "__main__":
    main()
