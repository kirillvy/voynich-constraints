"""Сокращение Альмагеста: приближает ли объём его статистику к рукописи.

Тот же приём, что с Трактатом (там оставляли «факты» статьи): берём
Альмагест окнами 11,6 / 20 / 30 / 54 тыс. слов, считаем восемь чисел и
сравниваем со звёздами и травником рукописи.

Запуск: ./run -m scripts.analysis.numbers.almagest_cut
"""
import json

from scripts.lib.core import metrics as M
from scripts.lib.out import corpus as C
from scripts.lib.out import results as R

NAME = "almagest_cut"
SIZES = (11610, 20000, 30000, 54372)
KEYS = ("types", "hapax", "length", "h2", "succ", "top10", "within", "boundary")
TITLES = ("типы", "гапакс %", "длина", "h2", "продолж.", "топ-10 %",
          "внутри", "стык")


def manuscript(section):
    toks = []
    for line in open(C.path(C.EVA_LINES)):
        r = json.loads(line)
        if r.get("section") == section:
            toks += [w for w in (r.get("text_clean") or "").replace("-", "").split(".") if w]
    return toks


def main():
    lat = [w for w in open(C.path(C.ALMAGESTI)).read().lower().split() if w.isalpha()]
    rows = []
    for n in SIZES:
        m = M.metrics(lat[:n])
        rows.append((f"Альмагест, {n} слов", m))
    stars = M.metrics(manuscript("stars"))
    herb = M.metrics(manuscript("herbal"))
    rows.append((f"рукопись: звёзды, {len(manuscript('stars'))}", stars))
    rows.append((f"рукопись: травник, {len(manuscript('herbal'))}", herb))

    md = ["# Сокращение Альмагеста и профиль рукописи", "",
          "Альмагест взят окнами; сравнение со звёздами (астрономия) и",
          "травником. Если бы объём объяснял профиль, короткие окна",
          "приближались бы к рукописи.", "",
          "| текст | " + " | ".join(TITLES) + " |",
          "|---|" + "---|" * len(TITLES)]
    for name, m in rows:
        cells = []
        for k in KEYS:
            v = m[k]
            cells.append(f"{v:.2f}" if isinstance(v, float) else str(v))
        md.append(f"| {name} | " + " | ".join(cells) + " |")
    md += ["", "## Вывод", "",
           "Сокращение почти не двигает профиль: h2 остаётся 3,44–3,46",
           "на всех окнах, внутри — 0,74–0,78, тогда как у звёзд h2 2,26",
           "и внутри 1,78. Объём меняет словарь (типы, гапакс, топ-10), но не",
           "связь внутри слова. Значит «сократить, как Трактат» для",
           "астрономии не даёт сходства: совпадение с травником было по",
           "плотности (слов на статью), а не по статистике."]
    R.write(R.NUMBERS, f"{NAME}.md", "\n".join(md))
    print("\n".join(md))


if __name__ == "__main__":
    main()
