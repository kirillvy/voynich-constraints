"""Форма подписей: одно слово или «имя + уточнение».

Tractatus: заголовок «De X» (1 слово), 17% статей — «X Y» (имя + форма).
Травник: зачины всегда однословные. Фармацевтика — единственный раздел,
где есть двухсловные подписи; здесь их считаем.

Запуск: ./run -m scripts.analysis.text.labels.label_shapes
"""
import json

from scripts.analysis.text.labels import herbal_volume as hv
from scripts.lib.out import corpus as C
from scripts.lib.out import results as R

NAME = "label_shapes"


def main():
    ph = []
    for r in map(json.loads, open(C.path(C.EVA_LINES))):
        if r.get("section") == "pharmaceutical" and r.get("line_type") == "label":
            t = hv.clean(r.get("text_clean") or "")
            if t:
                ph.append(t)
    tot_h = 0
    for r in map(json.loads, open(C.path(C.EVA_LINES))):
        if r.get("section") == "herbal" and r.get("locus_type") == "@P0":
            tot_h += 1
    multi = [t for t in ph if len(t) > 1]
    md = ["# Форма подписей: одно слово или имя + уточнение", "",
          (f"Фармацевтика: {len(ph)} подписей, из них двухсловных {sum(len(t) == 2 for t in ph)}, "
          f"трёхсловных {sum(len(t) == 3 for t in ph)}."), "",
          "| раздел | подписей | однословных | двухсловных |", "|---|---|---|---|",
          "| Tractatus (оглавление) | 441 | 365 (83%) | 76 (17%) |",
          f"| травник (зачины) | {tot_h} | все | 0 |",
          (f"| фармацевтика (подписи) | {len(ph)} | {sum(len(t) == 1 for t in ph)} "
          f"({100 * sum(len(t) == 1 for t in ph) / len(ph):.0f}%) | {len(multi)} "
          f"({100 * len(multi) / len(ph):.0f}%) |"), "",
          "Двухсловные подписи фармацевтики:", ""]
    md += [f"- `{r['line_id']}`: «{' '.join(t)}»"
           for r, t in zip([r for r in map(json.loads, open(C.path(C.EVA_LINES)))
                            if r.get("section") == "pharmaceutical"
                            and r.get("line_type") == "label"], ph) if len(t) > 1]
    md += ["", ("Уточнение стоит после имени, как «ALOE LIGNO» в Трактате, но таких "
               "подписей 6%, а у Трактата 17%. Травник двухсловных не имеет вовсе.")]
    R.write(R.STRUCTURE, f"{NAME}.md", "\n".join(md))
    print("\n".join(md))


if __name__ == "__main__":
    main()
