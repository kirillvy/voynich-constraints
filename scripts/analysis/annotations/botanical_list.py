"""Починить botanical_list.json: имя и латинское название разъехались.

В трёхсловных таксонах общее имя попало в латынь: было
name="Diffuse", taxon="Knapweed Centaurea diffusa"; должно быть
name="Diffuse Knapweed", taxon="Centaurea diffusa". Восстанавливаем
по правилу: последние два слова — биномен, остальное — к имени.

Запуск: ./run -m scripts.analysis.annotations.botanical_list
"""
import json

from scripts.lib.out import corpus as C

PATH = C.path("botanical_list.json")


def main():
    items = json.load(open(PATH, encoding="utf-8"))
    changed = 0
    for r in items:
        words = r["taxon"].split()
        if len(words) > 2:
            r["name"] = (r["name"] + " " + " ".join(words[:-2])).strip()
            r["taxon"] = " ".join(words[-2:])
            changed += 1
    json.dump(items, open(PATH, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"исправлено записей: {changed}")
    for r in items:
        if len(r["taxon"].split()) != 2:
            print("не биномен:", r)


if __name__ == "__main__":
    main()
