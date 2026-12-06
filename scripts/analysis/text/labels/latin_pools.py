"""Пул латинских слов: общие (в нескольких жанрах) и уникальные жанру.

Собираем справочник для криба: какие слова есть везде, какие только в
медицине / астрономии / алхимии, с частотами. 6 текстов по 30 000 токенов.

Запуск: ./run -m scripts.analysis.text.labels.latin_pools
"""
import collections

from scripts.lib.out import corpora
from scripts.lib.out import results as R

NAME = "latin_pools"
GENRE = {"tractatus": "медицина", "medlat": "медицина",
         "manilius": "астрономия", "almagesti": "астрономия",
         "emlap": "алхимия", "summa": "алхимия"}
G = ("медицина", "астрономия", "алхимия")


def main():
    per = collections.defaultdict(collections.Counter)
    tot = collections.Counter()
    for key, g in GENRE.items():
        for w in corpora.sample(key, 30000, seed=1):
            per[w][g] += 1
            tot[g] += 1
    rate = lambda w, g: 1000 * per[w][g] / tot[g]
    common = [w for w in per if len(per[w]) == 3]
    shared = [w for w in per if len(per[w]) == 2]
    unique = {g: [w for w in per if len(per[w]) == 1 and g in per[w]] for g in G}
    tok = lambda ws: sum(sum(per[w].values()) for w in ws)

    md = ["# Пул латинских слов для криба", "",
          "6 текстов по 30 000 токенов: медицина (Tractatus, Медлатынь),",
          "астрономия (Манилий, Альмагест), алхимия (EMLAP, Summa).", "",
          (f"Общих для всех трёх жанров: **{len(common)}** "
          f"({100*tok(common)/sum(tot.values()):.0f}% текста)."),
          f"В двух жанрах: {len(shared)}.",
          "Уникальных: " + ", ".join(f"{g} {len(unique[g])}" for g in G) + ".", "",
          "## Общие (все три жанра), топ-40", "",
          "| слово | на 1000: мед / астр / алх |", "|---|---|"]
    for w in sorted(common, key=lambda w: -sum(per[w].values()))[:40]:
        md.append(f"| `{w}` | " + " / ".join(f"{rate(w, g):.1f}" for g in G) + " |")
    for g in G:
        top = sorted(unique[g], key=lambda w: -per[w][g])[:20]
        md += ["", f"## Уникальные: {g} ({len(unique[g])} слов), топ-20", "",
               "| слово | в жанре |", "|---|---|"]
        for w in top:
            md.append(f"| `{w}` | {per[w][g]} |")
    md += ["", "## Как использовать", "",
           "Для раздела рукописи берётся соответствующий жанр: травник и",
           "фармацевтика → медицина, звёзды/астрономия/космология → астрономия.",
           "Кандидаты — слова из пула с подходящей частотой; общий пул —",
           "слова, которые должны встречаться в любом разделе.",
           "Ограничения на пул уже проверены: частота+жанр оставляют 0–4",
           "кандидата (`results/structure/labels/crib_pool.md`)."]
    R.write(R.STRUCTURE, f"{NAME}.md", "\n".join(md))
    print("\n".join(md[:16]))


if __name__ == "__main__":
    main()
