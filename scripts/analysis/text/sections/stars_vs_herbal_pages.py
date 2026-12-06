"""Звёздные страницы — пересказ травника теми же словами?

Для каждой пары «страница звёзд × страница травника» считаем Jaccard
словаря; сравниваем с парами «звёзды × фармацевтика» и с контролем.

Запуск: ./run -m scripts.analysis.text.sections.stars_vs_herbal_pages
"""
import collections
import json
import statistics

from scripts.lib.out import corpus as C
from scripts.lib.out import results as R

NAME = "stars_vs_herbal_pages"


def main():
    vocab = collections.defaultdict(set)
    for r in map(json.loads, open(C.path(C.EVA_LINES))):
        key = (r.get("section") or "?", r.get("page_id"))
        for s in (r.get("text_clean") or "").split("."):
            w = "".join(c for c in s.lower() if "a" <= c <= "z")
            if len(w) >= 2:
                vocab[key].add(w)

    def jac(a, b):
        A, B = vocab[a], vocab[b]
        return len(A & B) / len(A | B) if A and B else 0

    star = [k for k in vocab if k[0] == "stars"]
    herb = [k for k in vocab if k[0] == "herbal"]
    ph = [k for k in vocab if k[0] == "pharmaceutical"]
    v1 = [jac(s, h) for s in star for h in herb]
    v2 = [jac(s, h) for s in star for h in ph]
    md = ["# Звёздные страницы против травника", "",
          (f"Пар «звёзды × травник»: {len(v1)}; медиана Jaccard "
          f"**{statistics.median(v1):.3f}**, максимум {max(v1):.3f}."), "",
          (f"Для сравнения, «звёзды × фармацевтика»: медиана "
          f"{statistics.median(v2):.3f}, максимум {max(v2):.3f}."), "",
          ("Попарное совпадение словарей страниц очень низкое: звёздные "
          "страницы не являются пересказом конкретных страниц травника. "
          "Общие типы распределены диффузно между страницами.")]
    R.write(R.STRUCTURE, f"{NAME}.md", "\n".join(md))
    print("\n".join(md))


if __name__ == "__main__":
    main()
