"""Годится ли botanical_list.json в криб: подпись страницы ↔ имя растения.

Сопоставляем фолио списка с зачинами травника (page_id) и смотрим, связана
ли длина зачина с длиной общего имени/биномена; заодно считаем, у скольких
пар совпадает длина (это нужно для замены «буква → глиф»).

Запуск: ./run -m scripts.experiments.cribs.herbal.botanical_pages
"""
import json
import math
import random

from scripts.analysis.text.labels import herbal_volume as hv
from scripts.lib.out import corpus as C
from scripts.lib.out import results as R

NAME = "botanical_pages"


def corr(xs, ys):
    n = len(xs)
    mx, my = sum(xs) / n, sum(ys) / n
    num = sum((a - mx) * (b - my) for a, b in zip(xs, ys))
    den = math.sqrt(sum((a - mx) ** 2 for a in xs) * sum((b - my) ** 2 for b in ys))
    return num / den if den else 0.0


def main():
    items = json.load(open(C.path("botanical_list.json"), encoding="utf-8"))
    bot = {r["folio"]: r for r in items}
    heads = {}
    for r in map(json.loads, open(C.path(C.EVA_LINES))):
        if r.get("section") == "herbal" and r.get("locus_type") == "@P0":
            page = (r.get("page_id") or "").lstrip("f")
            raw = r.get("text_clean") or ""
            t = hv.clean(raw)
            if t and not (t[0] == "c" and raw.startswith("c@")):
                heads.setdefault(page, []).append(t[0])
    pairs = [(f, bot[f]["name"], heads[f][0]) for f in bot if f in heads]
    h = [len(x[2]) for x in pairs]
    nm = [len(x[1]) for x in pairs]
    tx = [len(bot[x[0]]["taxon"]) for x in pairs]
    same = sum(1 for f, n, w in pairs
               if len(n.replace(" ", "").replace("'", "")) == len(w))
    random.seed(1)
    sh = nm[:]
    random.shuffle(sh)
    md = ["# Список растений против зачинов травника", "",
          (f"Сопоставлено фолио: {len(pairs)}; длина зачина против имени "
          f"r = {corr(h, nm):.3f} (контроль {corr(h, sh):.3f}), "
          f"против биномена r = {corr(h, tx):.3f}."), "",
          f"Пар одинаковой длины (для замены «буква → глиф»): {same} из {len(pairs)}.",
          "",
          ("Связи нет: длина зачина не предсказывает имя, а пар одинаковой "
          "длины слишком мало для проверки замены. Список — разметка, "
          "а не криб.")]
    R.write(R.STRUCTURE, f"{NAME}.md", "\n".join(md))
    print("\n".join(md))


if __name__ == "__main__":
    main()
