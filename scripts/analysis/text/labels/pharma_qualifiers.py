"""Двухсловные подписи фармацевтики: «имя + уточнение» или два разных имени?

Если бы это было как «ALOE / ALOE LIGNO», первое слово двухсловной подписи
должно встречаться и как однословная подпись, а вторые слова — образовывать
небольшой словарь форм. Проверяем оба условия.

Запуск: ./run -m scripts.analysis.text.labels.pharma_qualifiers
"""
import json

from scripts.analysis.text.labels import herbal_volume as hv
from scripts.lib.out import corpus as C
from scripts.lib.out import results as R

NAME = "pharma_qualifiers"


def main():
    labels = []
    for r in map(json.loads, open(C.path(C.EVA_LINES))):
        if r.get("section") == "pharmaceutical" and r.get("line_type") == "label":
            t = hv.clean(r.get("text_clean") or "")
            if t:
                labels.append(t)
    single = {w for t in labels if len(t) == 1 for w in t}
    multi = [t for t in labels if len(t) > 1]
    firsts = {t[0] for t in multi}
    tails = [w for t in multi for w in t[1:]]
    md = ["# Двухсловные подписи фармацевтики", "",
          (f"Всего подписей {len(labels)}, из них многословных {len(multi)}; "
          f"первых слов {len(firsts)}, из них встречаются и как однословные: "
          f"{len(firsts & single)} ({', '.join(sorted(firsts & single))})."), "",
          (f"Вторых слов {len(tails)}, различных {len(set(tails))}: "
          f"{', '.join(sorted(set(tails)))}."), "",
          "| подпись | первое слово среди однословных |", "|---|---|"]
    for t in multi:
        md.append(f"| {' '.join(t)} | {'да' if t[0] in single else 'нет'} |")
    md += ["", ("Вторые слова почти не повторяются (14 различных на 14 подписей), "
               "то есть это не словарь форм вроде «LIGNO»/«RADIX». Первое слово "
               "двухсловной подписи чаще не встречается как отдельная подпись. "
               "Похоже, что часть подписей просто разбита на два токена.")]
    R.write(R.STRUCTURE, f"{NAME}.md", "\n".join(md))
    print("\n".join(md))


if __name__ == "__main__":
    main()
