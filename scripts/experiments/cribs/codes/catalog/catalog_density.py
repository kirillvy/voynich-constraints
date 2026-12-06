"""Плотность каталога: Tractatus против травника.

Tractatus: 441 статья оглавления, 84 785 слов, 1500 строк.
Травник: 120 зачинов, 11 645 слов, 1640 строк, 128 страниц.
Сколько слов на статью, на строку, какую долю текста покрывает.

Запуск: ./run -m scripts.experiments.cribs.codes.catalog.catalog_density
"""
import json
import re

from scripts.analysis.text.labels import herbal_volume as hv
from scripts.lib.out import corpora
from scripts.lib.out import corpus as C
from scripts.lib.out import results as R

NAME = "catalog_density"


def main():
    text = open(C.path(corpora.CORPORA["tractatus"]["file"]),
                encoding="utf-8", errors="ignore").read()
    tw = len(re.findall(r"[a-zA-Z]+", text))
    len(text.splitlines())
    arts = len([1 for line in text.splitlines()
                if re.match(r"De\s+[a-z]", line)])
    hw, hl, hp, ha = 0, 0, set(), 0
    for r in map(json.loads, open(C.path(C.EVA_LINES))):
        if r.get("section") == "herbal":
            hl += 1
            hw += len(hv.clean(r.get("text_clean") or ""))
            hp.add((r.get("locus") or "").split(":")[0])
            raw = r.get("text_clean") or ""
            t = hv.clean(raw)
            if r.get("locus_type") == "@P0" and t and not (
                    t[0] == "c" and raw.startswith("c@")):
                ha += 1
    md = ["# Плотность каталога: Tractatus против травника", "",
          "| | Tractatus | травник | доля |", "|---|---|---|---|",
          f"| статей | {arts} | {ha} | {100*ha/arts:.0f}% |",
          f"| слов | {tw} | {hw} | {100*hw/tw:.0f}% |",
          f"| слов на статью | {tw/arts:.0f} | {hw/ha:.0f} | {100*(hw/ha)/(tw/arts):.0f}% |",
          "",
          ("Слова на строку не сравниваются: у Трактата «строка» — это перенос "
          "текстового файла, а не физическая строка списка; у рукописи 7,1 слова "
          "на физическую строку."),
          ("Травник покрывает около четверти статей Трактата и около "
          "шестой части его текста: статья вдвое короче. Это согласуется с "
          "сокращённым каталогом, а не с копией Трактата.")]
    R.write(R.STRUCTURE, f"{NAME}.md", "\n".join(md))
    print("\n".join(md))


if __name__ == "__main__":
    main()
